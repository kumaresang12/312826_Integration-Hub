import * as fs from 'fs';
import * as path from 'path';
import Anthropic from '@anthropic-ai/sdk';
import { MigrationPlan, MigrationFile, GeneratedFile, SendUpdate } from '../types';
import { TOOL_DEFINITIONS, executeTool, executeToolRemote, VirtualFS, createVirtualFS } from './tools';
import { createAnthropicClient, LITELLM_MODEL } from './anthropicClient';
import { RemoteSession } from './remoteSession';
import { cacheLastUserMessage } from './promptCache';
import {
  PRESCAN_SKIP_DIRS as SHARED_PRESCAN_SKIP_DIRS,
  isTestFile as sharedIsTestFile,
  isNoisyFile as sharedIsNoisyFile,
} from './sharedFilters';

// ── Tool sets ────────────────────────────────────────────────────────────────
const PLANNING_TOOL_NAMES = new Set(['read_file', 'analyze_file', 'write_file']);
const CODING_TOOL_NAMES = new Set(['read_file', 'search_files', 'write_file']);
const PLANNING_TOOLS = TOOL_DEFINITIONS.filter(t => PLANNING_TOOL_NAMES.has(t.name));
const CODING_TOOLS = TOOL_DEFINITIONS.filter(t => CODING_TOOL_NAMES.has(t.name));

// Greenfield has no client workspace to read from — only write_file is safe
// for planning. Coding gets read_file too so it can read back spec files
// (served from session.readCache, never RPC'd to the client).
const GREENFIELD_PLANNING_TOOLS = TOOL_DEFINITIONS.filter(t => t.name === 'write_file');
const GREENFIELD_CODING_TOOL_NAMES = new Set(['read_file', 'write_file']);
const GREENFIELD_CODING_TOOLS = TOOL_DEFINITIONS.filter(t => GREENFIELD_CODING_TOOL_NAMES.has(t.name));

const PLAN_MAX_TOOL_ROUNDS = 25;
const PLAN_FORCE_PLAN_ROUND = 20;
const PLAN_MAX_TOOLS_PER_ROUND = 5;

const CODE_MAX_TOOL_ROUNDS = 10;

// ── Skill loading ────────────────────────────────────────────────────────────
function loadSkill(relativePath: string): string {
  const fullPath = path.join(__dirname, 'skills', relativePath);
  return fs.readFileSync(fullPath, 'utf8');
}

function languageKey(lang: string | undefined | null): string | null {
  if (!lang) return null;
  const l = lang.toLowerCase();
  if (l.includes('cobol')) return 'cobol';
  if (l.includes('java')) return 'java';
  if (l.includes('python') || l.includes('fastapi') || l.includes('flask') || l.includes('django')) return 'python';
  return null;
}

function loadLanguageSkill(lang: string | undefined | null): string | null {
  const key = languageKey(lang);
  if (!key) return null;
  const fullPath = path.join(__dirname, 'skills', 'languages', `${key}.md`);
  if (!fs.existsSync(fullPath)) return null;
  return fs.readFileSync(fullPath, 'utf8');
}

function buildPlanSystemPrompt(lang: string | null, mode: 'migration' | 'greenfield' | 'brownfield'): string {
  if (mode === 'greenfield') return loadSkill('greenfield-planning.md');
  if (mode === 'brownfield') return loadSkill('brownfield-planning.md');
  const planningRules = loadSkill('planning.md');
  if (!lang) return planningRules;
  const langRules = loadSkill(`languages/${lang}.md`);
  return `${planningRules}\n\n${langRules}`;
}

function buildCodeSystemPrompt(plan: MigrationPlan): string {
  const parts: string[] = [
    loadSkill('coding.md'),
    loadSkill('database.md'),
  ];

  if (plan.sourceLanguage) {
    const sourceLang = loadLanguageSkill(plan.sourceLanguage);
    if (sourceLang) parts.push(sourceLang);
  }

  const targetKey = languageKey(plan.targetLanguage);
  const sourceKey = plan.sourceLanguage ? languageKey(plan.sourceLanguage) : null;
  if (targetKey && targetKey !== sourceKey) {
    const targetLang = loadLanguageSkill(plan.targetLanguage);
    if (targetLang) parts.push(targetLang);
  }

  return parts.join('\n\n---\n\n');
}

// ── File-tree scanning (plan mode) ───────────────────────────────────────────
const PRESCAN_SKIP_DIRS = SHARED_PRESCAN_SKIP_DIRS;
const isTestFile = sharedIsTestFile;
const isNoisyFile = sharedIsNoisyFile;

function buildFilteredFileTree(workspaceRoot: string): string {
  const results: string[] = [];

  function walk(dir: string, relPath: string): void {
    let entries: fs.Dirent[];
    try { entries = fs.readdirSync(dir, { withFileTypes: true }); } catch { return; }
    for (const entry of entries) {
      const name = entry.name;
      if (name.startsWith('.')) continue;
      const rel = relPath ? `${relPath}/${name}` : name;
      if (entry.isDirectory()) {
        if (PRESCAN_SKIP_DIRS.has(name.toLowerCase())) continue;
        walk(path.join(dir, name), rel);
      } else {
        if (!isTestFile(name) && !isNoisyFile(name)) results.push(rel);
      }
    }
  }

  walk(workspaceRoot, '');
  return results.join('\n') || '(no source files found)';
}

function buildFilteredFileTreeFromVFS(files: Record<string, string>): string {
  const results = Object.keys(files).filter(p => {
    const parts = p.split('/');
    if (parts.some(part => PRESCAN_SKIP_DIRS.has(part.toLowerCase()))) return false;
    const name = parts[parts.length - 1];
    return !name.startsWith('.') && !isTestFile(name) && !isNoisyFile(name);
  });
  return results.join('\n') || '(no source files found)';
}

function detectLanguage(fileTree: string): { lang: string | null; label: string } {
  let java = 0, py = 0, cbl = 0, ts = 0, js = 0;
  for (const line of fileTree.split('\n')) {
    const ext = line.slice(line.lastIndexOf('.')).toLowerCase();
    if (ext === '.java') java++;
    else if (ext === '.py') py++;
    else if (ext === '.cbl' || ext === '.cob' || ext === '.cobol') cbl++;
    else if (ext === '.ts' || ext === '.tsx') ts++;
    else if (ext === '.js' || ext === '.jsx' || ext === '.mjs') js++;
  }
  if (cbl > 0) return { lang: 'cobol', label: `COBOL (${cbl} files)` };
  if (java > 0) return { lang: 'java',  label: `Java (${java} files)` };
  if (py > 0)   return { lang: 'python', label: `Python (${py} files)` };
  if (ts > 0 || js > 0) return { lang: null, label: `JavaScript/TypeScript (${ts + js} files)` };
  return { lang: null, label: 'Unknown' };
}

// ── JSON extraction (plan mode) ──────────────────────────────────────────────
function extractJSON(text: string): string {
  const fencedMatches = [...text.matchAll(/```(?:json)?\s*(\{[\s\S]*?\})\s*```/g)];
  if (fencedMatches.length > 0) {
    return fencedMatches[fencedMatches.length - 1][1];
  }

  let lastStart = -1;
  let lastEnd = -1;
  let depth = 0;
  let inString = false;
  let currentStart = -1;

  for (let i = 0; i < text.length; i++) {
    const ch = text[i];
    if (inString) {
      if (ch === '\\') { i++; }
      else if (ch === '"') { inString = false; }
      continue;
    }
    if (ch === '"') {
      inString = true;
    } else if (ch === '{') {
      if (depth === 0) { currentStart = i; }
      depth++;
    } else if (ch === '}') {
      depth--;
      if (depth === 0 && currentStart !== -1) {
        lastStart = currentStart;
        lastEnd = i;
        currentStart = -1;
      }
    }
  }

  if (lastStart !== -1) {
    return text.slice(lastStart, lastEnd + 1);
  }

  throw new Error('Planning agent returned no JSON object. Raw response:\n' + text);
}

// ── Public types ─────────────────────────────────────────────────────────────
export type CodegenMode = 'plan' | 'code';
export type PlanTaskMode = 'migration' | 'greenfield' | 'brownfield';

export interface PlanResult {
  mode: 'plan';
  plan: MigrationPlan;
  markdown: string;
  specFiles?: Record<string, string>;
}

export interface CodeResult {
  mode: 'code';
  files: GeneratedFile[];
}

export interface CodegenOptions {
  mode: CodegenMode;
  workspaceRoot: string;
  onUpdate: SendUpdate;
  signal?: AbortSignal;
  files?: Record<string, string>;
  session?: RemoteSession;

  // plan-mode inputs
  userPrompt?: string;
  planMode?: PlanTaskMode;
  extraContext?: string;

  // code-mode inputs
  plan?: MigrationPlan;
  file?: MigrationFile;
  priorErrors?: string;
  specFiles?: Record<string, string>;
}

// ── Entry point ──────────────────────────────────────────────────────────────
export async function runCodegenAgent(opts: CodegenOptions): Promise<PlanResult | CodeResult> {
  if (opts.mode === 'plan') return runPlanMode(opts);
  return runCodeMode(opts);
}

// ── Plan mode ────────────────────────────────────────────────────────────────
async function runPlanMode(opts: CodegenOptions): Promise<PlanResult> {
  const { workspaceRoot, onUpdate, signal, files, session, userPrompt, extraContext } = opts;
  const planMode: PlanTaskMode = opts.planMode ?? 'migration';

  if (!userPrompt) {
    throw new Error('runCodegenAgent: userPrompt is required in plan mode');
  }

  const client = createAnthropicClient();
  // Always create a VirtualFS when there is no RemoteSession so that write_file
  // calls during planning (spec files) are captured and returned in specFiles.
  // For greenfield there are no input files, so we seed it with an empty map.
  const vfs: VirtualFS | undefined = !session ? createVirtualFS(files ?? {}) : undefined;

  let lang: string | null = null;
  let firstMessage: string;

  if (planMode === 'greenfield') {
    onUpdate({ type: 'thinking', content: 'Designing project architecture' });
    firstMessage = [
      'This is a greenfield project — no existing source code. Design and build the project from scratch.',
      ...(extraContext ? ['', '## Additional specification / supporting documents', extraContext] : []),
      '',
      `User request: ${userPrompt}`,
    ].join('\n');
  } else {
    onUpdate({ type: 'thinking', content: 'Scanning repository structure' });
    let fileTree: string;
    if (session) {
      try { fileTree = await session.requestTool('get_file_tree', {}); }
      catch (err) {
        throw new Error(`Failed to fetch file tree from remote client: ${String(err)}`);
      }
    } else {
      fileTree = vfs
        ? buildFilteredFileTreeFromVFS(files!)
        : buildFilteredFileTree(workspaceRoot);
    }
    const { lang: detectedLang, label: langLabel } = detectLanguage(fileTree);
    lang = detectedLang;
    onUpdate({
      type: 'thinking',
      content: planMode === 'brownfield'
        ? `Detected ${langLabel} — planning changes`
        : `Detected ${langLabel} — building migration plan`,
    });
    firstMessage = [
      'Complete source file list (test directories and build output already excluded):',
      fileTree,
      '',
      `Detected source language: ${langLabel}`,
      '',
      'IMPORTANT: The full file list above is everything available. Do NOT call search_files or list_directory — all paths are already visible. Only call analyze_file on key architectural files, then write the four spec files.',
      ...(extraContext ? ['', '## Additional specification / supporting documents', extraContext] : []),
      '',
      `User request: ${userPrompt}`,
    ].join('\n');
  }

  const systemPrompt = buildPlanSystemPrompt(lang, planMode);
  const activeTools = planMode === 'greenfield' ? GREENFIELD_PLANNING_TOOLS : PLANNING_TOOLS;

  const messages: Anthropic.MessageParam[] = [
    { role: 'user', content: firstMessage },
  ];

  let finalTextBuffer = '';

  for (let round = 0; round < PLAN_MAX_TOOL_ROUNDS; round++) {
    cacheLastUserMessage(messages);
    const response = await client.messages.create({
      model: LITELLM_MODEL,
      max_tokens: 16384,
      temperature: 0,
      system: [{ type: 'text', text: systemPrompt, cache_control: { type: 'ephemeral' } }],
      tools: activeTools as Anthropic.Tool[],
      messages,
    }, { signal });

    const content: Anthropic.ContentBlock[] = JSON.parse(JSON.stringify(response.content));
    messages.push({ role: 'assistant', content });

    const toolUseBlocks = content.filter(
      (b): b is Anthropic.ToolUseBlock => b.type === 'tool_use'
    );

    if (response.stop_reason === 'max_tokens' && toolUseBlocks.length > 0) {
      onUpdate({ type: 'thinking', content: 'Creating migration plan' });
      const stubResults: Anthropic.ToolResultBlockParam[] = toolUseBlocks.map(b => ({
        type: 'tool_result' as const,
        tool_use_id: b.id,
        content: 'Truncated: response hit max_tokens.',
      }));
      messages.push({
        role: 'user',
        content: [
          ...stubResults,
          {
            type: 'text',
            text: 'Your previous response was cut off. Output ONLY the migration plan JSON object now — no explanation, no markdown prose, just the raw JSON starting with {.',
          },
        ],
      });
      continue;
    }

    if (toolUseBlocks.length > 0) {
      finalTextBuffer = '';
      const toolResults: Anthropic.ToolResultBlockParam[] = [];

      for (let i = 0; i < toolUseBlocks.length; i++) {
        const block = toolUseBlocks[i];

        if (i >= PLAN_MAX_TOOLS_PER_ROUND) {
          toolResults.push({
            type: 'tool_result',
            tool_use_id: block.id,
            content: 'Skipped: too many tool calls in one round, max 5 allowed',
          });
          continue;
        }

        const input = block.input as Record<string, unknown>;
        const filePath = String(input['path'] ?? '');
        const fileName = filePath.split('/').pop() ?? filePath;
        const label =
          block.name === 'analyze_file' ? `Analyzing ${fileName}` :
          block.name === 'read_file'    ? `Reading ${fileName}` :
          block.name === 'write_file'   ? `Writing spec: ${fileName}` :
          'Planning…';
        onUpdate({ type: 'thinking', content: label });

        let result: string;
        try {
          result = session
            ? await executeToolRemote({ id: block.id, name: block.name, input }, session)
            : await executeTool({ id: block.id, name: block.name, input }, workspaceRoot, vfs);
        } catch (err) {
          result = `Error: ${String(err)}`;
        }
        toolResults.push({ type: 'tool_result', tool_use_id: block.id, content: result });
      }

      if (round >= PLAN_FORCE_PLAN_ROUND) {
        messages.push({
          role: 'user',
          content: [
            ...toolResults,
            {
              type: 'text',
              text: 'IMPORTANT: You are running out of exploration rounds. Stop exploring now. Write the spec files using write_file and immediately output the final migration plan JSON. Do not call any more read or search tools.',
            },
          ],
        });
      } else {
        messages.push({ role: 'user', content: toolResults });
      }

      // Greenfield early exit: once PLAN.json is written all five required files
      // are done — break immediately so Claude cannot continue writing
      // implementation files before the approval gate.
      if (planMode === 'greenfield' && (session?.writes ?? vfs?.writes ?? {})['migrated/PLAN.json']) {
        break;
      }

      continue;
    }

    onUpdate({ type: 'thinking', content: 'Generating migration plan' });
    for (const b of content) {
      if (b.type === 'text') { finalTextBuffer += b.text; }
    }

    if (response.stop_reason === 'end_turn') {
      const writes = session?.writes ?? vfs?.writes ?? {};

      // Preferred path: Claude writes PLAN.json as a tool call — read it directly,
      // no text parsing required. Works for greenfield and any future mode that
      // adopts the file-based approach.
      const planJson = writes['migrated/PLAN.json'];
      if (planJson) {
        const plan = JSON.parse(planJson) as MigrationPlan;
        plan.deployMode = plan.deployMode ?? 'none';
        plan.files = plan.files ?? [];
        plan.steps = plan.steps ?? [];
        return { mode: 'plan', plan, markdown: finalTextBuffer, specFiles: writes };
      }

      // Fallback path (migration / brownfield): plan JSON is embedded in the
      // text response as a fenced code block.
      if (!finalTextBuffer) {
        throw new Error('Planning agent finished without returning a text response.');
      }
      const json = extractJSON(finalTextBuffer);
      const plan = JSON.parse(json) as MigrationPlan;
      plan.deployMode = plan.deployMode ?? 'none';
      plan.files = plan.files ?? [];
      plan.steps = plan.steps ?? [];
      return { mode: 'plan', plan, markdown: finalTextBuffer, specFiles: writes };
    }

    if (response.stop_reason === 'max_tokens') {
      onUpdate({ type: 'thinking', content: 'Creating migration plan' });
      messages.push({
        role: 'user',
        content: [{ type: 'text', text: 'Your previous response was cut off. Output ONLY the migration plan JSON object now — no explanation, no markdown prose, just the raw JSON starting with {.' }],
      });
      continue;
    }

    const writes = session?.writes ?? vfs?.writes ?? {};
    const planJson = writes['migrated/PLAN.json'];
    if (planJson) {
      const plan = JSON.parse(planJson) as MigrationPlan;
      plan.deployMode = plan.deployMode ?? 'none';
      plan.files = plan.files ?? [];
      plan.steps = plan.steps ?? [];
      return { mode: 'plan', plan, markdown: finalTextBuffer, specFiles: writes };
    }
    if (!finalTextBuffer) {
      throw new Error('Planning agent finished without returning a text response.');
    }
    const json = extractJSON(finalTextBuffer);
    const plan = JSON.parse(json) as MigrationPlan;
    plan.deployMode = plan.deployMode ?? 'none';
    plan.files = plan.files ?? [];
    plan.steps = plan.steps ?? [];
    return { mode: 'plan', plan, markdown: finalTextBuffer, specFiles: writes };
  }

  // Reached here via the greenfield early-exit break — PLAN.json was written
  // but the loop was broken before end_turn could be handled.
  const finalWrites = session?.writes ?? vfs?.writes ?? {};
  const finalPlanJson = finalWrites['migrated/PLAN.json'];
  if (finalPlanJson) {
    const plan = JSON.parse(finalPlanJson) as MigrationPlan;
    plan.deployMode = plan.deployMode ?? 'none';
    plan.files = plan.files ?? [];
    plan.steps = plan.steps ?? [];
    return { mode: 'plan', plan, markdown: finalTextBuffer, specFiles: finalWrites };
  }

  throw new Error(`Planning agent exceeded ${PLAN_MAX_TOOL_ROUNDS} tool call rounds without producing a plan.`);
}

// ── Code mode ────────────────────────────────────────────────────────────────
async function runCodeMode(opts: CodegenOptions): Promise<CodeResult> {
  const { workspaceRoot, onUpdate, signal, files, session, plan, file, priorErrors, specFiles } = opts;

  if (!plan) throw new Error('runCodegenAgent: plan is required in code mode');
  if (!file) throw new Error('runCodegenAgent: file is required in code mode');

  const client = createAnthropicClient();
  const vfs: VirtualFS | undefined = !session && files ? createVirtualFS(files) : undefined;
  const isGreenfield = !plan.sourceLanguage;
  const activeCodingTools = isGreenfield ? GREENFIELD_CODING_TOOLS : CODING_TOOLS;

  const systemPrompt = buildCodeSystemPrompt(plan);

  // Load the code-agent spec written by the planning agent, if it exists.
  let codeSpec = '';
  if (session) {
    codeSpec = specFiles?.['migrated/specs/code-agent-spec.md'] ?? '';
  } else if (vfs) {
    codeSpec = vfs.files['migrated/specs/code-agent-spec.md'] ?? '';
  } else {
    const codeSpecPath = path.join(workspaceRoot, 'migrated', 'specs', 'code-agent-spec.md');
    try { codeSpec = fs.readFileSync(codeSpecPath, 'utf8'); } catch { /* spec not yet written */ }
  }

  const taskLine = !plan.sourceLanguage
    ? `Build a new ${plan.targetLanguage}${plan.framework ? ' + ' + plan.framework : ''} project.`
    : plan.sourceLanguage === plan.targetLanguage
      ? `Modify the existing ${plan.targetLanguage}${plan.framework ? ' + ' + plan.framework : ''} codebase.`
      : `Convert from ${plan.sourceLanguage} to ${plan.targetLanguage}${plan.framework ? ' + ' + plan.framework : ''}.`;

  const lines = [
    taskLine,
    '',
    `Source file: ${file.sourcePath}`,
    `Target path: ${file.targetPath}`,
    `Description: ${file.description}`,
    '',
  ];

  if (codeSpec) {
    lines.push('## Code Generation Spec (from planning agent — follow this exactly)');
    lines.push(codeSpec);
    lines.push('');
  }

  if (file.sourcePath) {
    lines.push(`Start by calling read_file("${file.sourcePath}") to read the source code.`);
    lines.push(`Then read any related files you need, then call write_file("${file.targetPath}", <generated code>).`);
  } else {
    lines.push(`This is a new file with no source — generate the content from scratch.`);
    lines.push(`Call write_file("${file.targetPath}", <generated content>) directly without reading any file first.`);
  }

  if (priorErrors) {
    lines.push('');
    lines.push('## Fix the following errors from the previous attempt:');
    lines.push(priorErrors);
  }

  const messages: Anthropic.MessageParam[] = [
    { role: 'user', content: lines.join('\n') },
  ];

  const capturedFiles: GeneratedFile[] = [];

  for (let round = 0; round < CODE_MAX_TOOL_ROUNDS; round++) {
    if (round === 0) onUpdate({ type: 'status', content: 'Analyzing dependencies...' });
    if (round === 2 && capturedFiles.length === 0) onUpdate({ type: 'status', content: 'Still working...' });

    cacheLastUserMessage(messages);
    const stream = client.messages.stream({
      model: LITELLM_MODEL,
      max_tokens: 16384,
      system: [{ type: 'text', text: systemPrompt, cache_control: { type: 'ephemeral' } }] as any,
      tools: activeCodingTools as Anthropic.Tool[],
      messages,
    }, { signal });

    stream.on('text', (text) => {
      onUpdate({ type: 'token', content: text });
    });

    const response = await stream.finalMessage();

    const content: Anthropic.ContentBlock[] = JSON.parse(JSON.stringify(response.content));
    messages.push({ role: 'assistant', content });

    const toolUseBlocks = content.filter(
      (b): b is Anthropic.ToolUseBlock => b.type === 'tool_use'
    );

    if (toolUseBlocks.length > 0) {
      const toolResults: Anthropic.ToolResultBlockParam[] = [];

      for (const block of toolUseBlocks) {
        if (block.name === 'write_file') {
          // Intercept write_file — capture the content instead of writing to disk.
          const input = block.input as { path: string; content: string };
          if (typeof input.content !== 'string') {
            toolResults.push({
              type: 'tool_result',
              tool_use_id: block.id,
              content: 'Error: write_file requires a non-empty "content" parameter with the complete file content. Call write_file again with both "path" and "content" filled in.',
              is_error: true,
            });
          } else {
            const existing = capturedFiles.findIndex(f => f.targetPath === input.path);
            const entry = { targetPath: input.path, code: input.content };
            if (existing >= 0) capturedFiles[existing] = entry;
            else capturedFiles.push(entry);
            onUpdate({ type: 'status', content: 'Generating converted code...' });
            toolResults.push({
              type: 'tool_result',
              tool_use_id: block.id,
              content: 'File captured successfully.',
            });
          }
        } else {
          const result = session
            ? await executeToolRemote(
                { id: block.id, name: block.name, input: block.input as Record<string, unknown> },
                session,
              )
            : await executeTool(
                { id: block.id, name: block.name, input: block.input as Record<string, unknown> },
                workspaceRoot,
                vfs,
              );
          toolResults.push({
            type: 'tool_result',
            tool_use_id: block.id,
            content: result,
          });
        }
      }

      messages.push({ role: 'user', content: toolResults });

      // Return immediately once write_file has captured a file — prevents the model
      // from re-reading and re-writing the same file in a loop.
      if (capturedFiles.length > 0) return { mode: 'code', files: capturedFiles };
      continue;
    }

    if (response.stop_reason === 'end_turn') {
      if (capturedFiles.length > 0) return { mode: 'code', files: capturedFiles };
      throw new Error('Coding agent finished without calling write_file for: ' + file.targetPath);
    }

    if (response.stop_reason === 'max_tokens') {
      messages.push({ role: 'user', content: [{ type: 'text', text: 'Continue.' }] });
      continue;
    }
  }

  if (capturedFiles.length > 0) return { mode: 'code', files: capturedFiles };
  throw new Error(`Coding agent exceeded ${CODE_MAX_TOOL_ROUNDS} tool call rounds for: ${file.targetPath}`);
}
