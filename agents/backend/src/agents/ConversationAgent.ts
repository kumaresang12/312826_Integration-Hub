import Anthropic from '@anthropic-ai/sdk';
import * as path from 'path';
import { execFile } from 'child_process';
import { promisify } from 'util';
import { SendUpdate } from '../types';
import { TOOL_DEFINITIONS, executeToolRemote } from './tools';
import { createAnthropicClient, LITELLM_MODEL } from './anthropicClient';
import { RemoteSession } from './remoteSession';

const execFileAsync = promisify(execFile);

const GITHUB_URL_RE = /https:\/\/github\.com\/[\w.-]+\/[\w.-]+(?:\.git)?/i;

export function extractGitHubUrl(prompt: string): string | null {
  const match = prompt.match(GITHUB_URL_RE);
  return match ? match[0].replace(/\.git$/, '') : null;
}

export async function cloneGitHubRepo(
  url: string,
  workspaceRoot: string,
  onUpdate: SendUpdate
): Promise<string> {
  const repoName = url.split('/').pop() ?? 'repo';
  const cloneDest = path.join(workspaceRoot, repoName);
  onUpdate({ type: 'thinking', content: `Cloning repo...` });
  await execFileAsync('git', ['clone', url, cloneDest]);
  onUpdate({ type: 'thinking', content: `Clone complete` });
  return cloneDest;
}

const MAX_CONV_ROUNDS = 5;
const CONV_TOOL_NAMES = new Set(['read_file', 'list_directory', 'search_files']);
const CONV_TOOLS = TOOL_DEFINITIONS.filter(t => CONV_TOOL_NAMES.has(t.name));

const SYSTEM_PROMPT = `You are a helpful assistant embedded in Construct, an AI-powered tool that migrates codebases between programming languages and frameworks. Answer questions about the project, the tool's capabilities, or general software topics concisely and accurately. Do not produce migration plans or generated code — just answer conversationally.`;

const CLASSIFIER_SYSTEM = `Classify the user message as "migration" or "conversation".

"migration" — a direct command to migrate, convert, port, or transform code to a target. Must be imperative, not a question.
"conversation" — everything else: questions, hypotheticals, greetings, requests for information or opinion.

When in doubt, classify as "conversation".
Reply ONLY with JSON: {"intent":"migration","confidence":0.95}`;

export async function classifyIntent(
  userPrompt: string,
  history: Anthropic.MessageParam[] = []
): Promise<{ intent: 'migration' | 'conversation'; confidence: number }> {
  const client = createAnthropicClient();
  const response = await client.messages.create({
    model: LITELLM_MODEL,
    max_tokens: 64,
    temperature: 0,
    system: CLASSIFIER_SYSTEM,
    messages: [...history.slice(-6), { role: 'user', content: userPrompt }],
  });
  const text = response.content.find((b): b is Anthropic.TextBlock => b.type === 'text')?.text ?? '';
  console.log('[Construct] classifyIntent raw response:', text);
  try {
    const parsed = JSON.parse(text);
    const result = {
      intent: (parsed.intent === 'migration' ? 'migration' : 'conversation') as 'migration' | 'conversation',
      confidence: typeof parsed.confidence === 'number' ? parsed.confidence : 0.5,
    };
    console.log('[Construct] classifyIntent result:', result);
    return result;
  } catch {
    console.log('[Construct] classifyIntent JSON parse failed — falling back to conversation');
    return { intent: 'conversation', confidence: 0.5 };
  }
}

// Best-effort prelude: ask the client for a few project context files. Each
// fetch is allowed to fail silently — the agent will just have less context.
async function fetchProjectContext(session: RemoteSession): Promise<string> {
  const MIN_README_LENGTH = 100;

  const tryRead = async (p: string): Promise<string> => {
    try {
      const content = await session.requestTool('read_file', { path: p });
      if (content.startsWith('Error:') || content.includes('not found')) return '';
      return content;
    } catch { return ''; }
  };

  const tryList = async (): Promise<string> => {
    try { return await session.requestTool('list_directory', { path: '.' }); }
    catch { return ''; }
  };

  let readme = '';
  for (const name of ['README.md', 'readme.md', 'Readme.md']) {
    readme = await tryRead(name);
    if (readme.length >= MIN_README_LENGTH) break;
  }

  let packageJson = '';
  if (readme.length < MIN_README_LENGTH) packageJson = await tryRead('package.json');

  const [fileTree, migrationPlan, migrationLog] = await Promise.all([
    tryList(),
    tryRead('migrated/MIGRATION_PLAN.md'),
    tryRead('migrated/.construct-migration-log.md'),
  ]);

  return [
    readme && `README:\n${readme}`,
    packageJson && `package.json:\n${packageJson}`,
    fileTree && `File tree:\n${fileTree}`,
    migrationPlan && `Migration plan:\n${migrationPlan}`,
    migrationLog && `Migration log:\n${migrationLog}`,
  ].filter(Boolean).join('\n\n');
}

export async function runConversationAgent(
  userPrompt: string,
  session: RemoteSession | undefined,
  onUpdate: SendUpdate,
  history: Anthropic.MessageParam[] = [],
  signal?: AbortSignal,
  cloneInfo?: { url: string; clonedPath: string }
): Promise<string> {
  const client = createAnthropicClient();
  const hasWorkspace = !!session;

  const projectContext = session ? await fetchProjectContext(session) : '';

  const cloneNote = cloneInfo
    ? `[System note: The repository at ${cloneInfo.url} was already cloned to ${cloneInfo.clonedPath}. Do NOT tell the user to clone it manually.]`
    : '';

  const noWorkspaceNote = hasWorkspace
    ? ''
    : `[System note: No project is open. You have no access to any files. Answer the user's question generically. Do not claim to see, read, or infer anything about a project — there is no project context available.]`;

  const userContent = [cloneNote, noWorkspaceNote, projectContext && `Project context:\n${projectContext}`, `User: ${userPrompt}`]
    .filter(Boolean).join('\n\n');

  const messages: Anthropic.MessageParam[] = [
    ...history,
    { role: 'user', content: [{ type: 'text', text: userContent, cache_control: { type: 'ephemeral' } }] as any },
  ];

  for (let round = 0; round < MAX_CONV_ROUNDS; round++) {
    const response = await client.messages.create(
      {
        model: LITELLM_MODEL,
        max_tokens: 2048,
        temperature: 0,
        system: [{ type: 'text', text: SYSTEM_PROMPT, cache_control: { type: 'ephemeral' } }] as any,
        tools: CONV_TOOLS,
        messages,
      },
      { signal }
    );
    messages.push({ role: 'assistant', content: response.content });

    if (response.stop_reason === 'tool_use') {
      const toolResults: Anthropic.ToolResultBlockParam[] = [];
      for (const block of response.content) {
        if (block.type !== 'tool_use') continue;
        const input = block.input as Record<string, unknown>;
        const label =
          block.name === 'read_file'      ? `Reading ${input['path'] ?? ''}` :
          block.name === 'list_directory' ? `Exploring ${input['path'] ?? ''}` :
          block.name === 'search_files'   ? `Searching for ${input['pattern'] ?? ''}` :
          'Working…';
        onUpdate({ type: 'thinking', content: label });
        let result: string;
        if (!session) {
          result = 'Error: no workspace is open. There are no project files to read. Answer the user generically.';
        } else {
          try { result = await executeToolRemote({ id: block.id, name: block.name, input }, session); }
          catch (err) { result = `Error: ${String(err)}`; }
        }
        toolResults.push({ type: 'tool_result', tool_use_id: block.id, content: result });
      }
      messages.push({ role: 'user', content: toolResults });
      continue;
    }

    const text = response.content
      .filter((b): b is Anthropic.TextBlock => b.type === 'text')
      .map(b => b.text).join('');
    onUpdate({ type: 'token', content: text });
    onUpdate({ type: 'chat', content: '' });
    return text;
  }

  const fallback = '';
  onUpdate({ type: 'token', content: fallback });
  onUpdate({ type: 'chat', content: '' });
  return fallback;
}
