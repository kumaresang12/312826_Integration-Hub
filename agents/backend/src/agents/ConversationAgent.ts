import Anthropic from '@anthropic-ai/sdk';
import * as path from 'path';
import { execFile } from 'child_process';
import { promisify } from 'util';
import { SendUpdate } from '../types';
import { TOOL_DEFINITIONS, executeTool } from './tools';
import { createAnthropicClient, LITELLM_MODEL } from './anthropicClient';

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

export async function runConversationAgent(
  userPrompt: string,
  workspaceRoot: string | undefined,
  onUpdate: SendUpdate,
  history: Anthropic.MessageParam[] = [],
  signal?: AbortSignal,
  cloneInfo?: { url: string; clonedPath: string }
): Promise<string> {
  const client = createAnthropicClient();
  const hasWorkspace = !!workspaceRoot;

  let projectContext = '';
  if (hasWorkspace) {
    let fileTree = '';
    try {
      fileTree = await executeTool({ id: 'conv-scan', name: 'list_directory', input: { path: '.' } }, workspaceRoot!);
    } catch { }

    const MIN_README_LENGTH = 100;
    let readme = '';
    for (const name of ['README.md', 'readme.md', 'Readme.md']) {
      try {
        readme = await executeTool({ id: 'conv-readme', name: 'read_file', input: { path: name } }, workspaceRoot!);
        if (readme.length >= MIN_README_LENGTH) break;
      } catch { }
    }

    let packageJson = '';
    if (readme.length < MIN_README_LENGTH) {
      try {
        packageJson = await executeTool({ id: 'conv-pkg', name: 'read_file', input: { path: 'package.json' } }, workspaceRoot!);
      } catch { }
    }

    let migrationPlan = '';
    try {
      migrationPlan = await executeTool({ id: 'conv-plan', name: 'read_file', input: { path: 'migrated/MIGRATION_PLAN.md' } }, workspaceRoot!);
    } catch { }

    let migrationLog = '';
    try {
      migrationLog = await executeTool({ id: 'conv-log', name: 'read_file', input: { path: 'migrated/.construct-migration-log.md' } }, workspaceRoot!);
    } catch { }

    projectContext = [
      readme && `README:\n${readme}`,
      packageJson && `package.json:\n${packageJson}`,
      fileTree && `File tree:\n${fileTree}`,
      migrationPlan && `Migration plan:\n${migrationPlan}`,
      migrationLog && `Migration log:\n${migrationLog}`,
    ].filter(Boolean).join('\n\n');
  }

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
        if (!hasWorkspace) {
          result = 'Error: no workspace is open. There are no project files to read. Answer the user generically.';
        } else {
          try { result = await executeTool({ id: block.id, name: block.name, input }, workspaceRoot!); }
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
