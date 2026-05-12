#!/usr/bin/env node
// Reference remote-client harness for the RPC-style /plan, /code, /chat
// endpoints. Connects to the backend over SSE, executes tool_request events
// against a local directory (or shell), and posts the results back.
//
// Usage:
//   ts-node remote-client.ts --endpoint /plan --root ./fixtures/sample --prompt "migrate to python"
//   ts-node remote-client.ts --endpoint /code --root ./fixtures/sample --plan ./plan.json
//   ts-node remote-client.ts --endpoint /chat --root ./fixtures/sample --prompt "what does this do?"

import * as fs from 'fs';
import * as path from 'path';
import { spawn } from 'child_process';
import {
  SCAN_IGNORE,
  PRESCAN_SKIP_DIRS,
  isTestFile,
  isNoisyFile,
} from '../src/agents/sharedFilters';

interface Args {
  endpoint: string;       // /plan | /code | /chat
  root: string;
  prompt?: string;
  plan?: string;          // path to plan.json (for /code)
  specFiles?: string;     // path to specFiles.json (for /code)
  base: string;           // backend base URL
  apiKey?: string;
  taskType?: string;      // greenfield | brownfield | (default migration)
  allowRunCommand: boolean;
  out?: string;           // directory to persist file_generated outputs to
}

function parseArgs(): Args {
  const a = process.argv.slice(2);
  const flag = (name: string): string | undefined => {
    const i = a.indexOf(`--${name}`);
    return i >= 0 ? a[i + 1] : undefined;
  };
  return {
    endpoint: flag('endpoint') ?? '/plan',
    root: path.resolve(flag('root') ?? process.cwd()),
    prompt: flag('prompt'),
    plan: flag('plan'),
    specFiles: flag('spec-files'),
    base: flag('base') ?? `http://${process.env.HOST ?? '127.0.0.1'}:${process.env.PORT ?? '8000'}`,
    apiKey: flag('api-key') ?? process.env.SERVER_API_KEY,
    taskType: flag('task-type'),
    allowRunCommand: a.includes('--allow-run-command'),
    out: flag('out'),
  };
}

// ── Local tool implementations ───────────────────────────────────────────────

function safeJoin(root: string, rel: string): string {
  const target = path.resolve(root, rel.replace(/^\/+/, ''));
  if (!target.startsWith(root)) throw new Error(`Path escapes root: ${rel}`);
  return target;
}

function listDirectory(root: string, rel: string): string {
  const dir = safeJoin(root, rel === '.' ? '' : rel);
  const entries = fs.readdirSync(dir, { withFileTypes: true });
  const lines = entries
    .filter(e => !SCAN_IGNORE.has(e.name) && !e.name.startsWith('.'))
    .map(e => e.isDirectory() ? `[dir]  ${e.name}` : `[file] ${e.name}`);
  return lines.length > 0 ? lines.join('\n') : '(empty directory)';
}

function searchFiles(root: string, pattern: string): string {
  const needle = pattern.toLowerCase();
  const out: string[] = [];
  function walk(dir: string, prefix: string): void {
    let entries: fs.Dirent[];
    try { entries = fs.readdirSync(dir, { withFileTypes: true }); } catch { return; }
    for (const e of entries) {
      if (SCAN_IGNORE.has(e.name) || e.name.startsWith('.')) continue;
      const rel = prefix ? `${prefix}/${e.name}` : e.name;
      if (e.isDirectory()) walk(path.join(dir, e.name), rel);
      else if (rel.toLowerCase().includes(needle)) out.push(rel);
    }
  }
  walk(root, '');
  return out.length > 0 ? out.join('\n') : 'No matching files found.';
}

function getFileTree(root: string): string {
  const out: string[] = [];
  function walk(dir: string, prefix: string): void {
    let entries: fs.Dirent[];
    try { entries = fs.readdirSync(dir, { withFileTypes: true }); } catch { return; }
    for (const e of entries) {
      if (e.name.startsWith('.')) continue;
      const rel = prefix ? `${prefix}/${e.name}` : e.name;
      if (e.isDirectory()) {
        if (PRESCAN_SKIP_DIRS.has(e.name.toLowerCase())) continue;
        walk(path.join(dir, e.name), rel);
      } else if (!isTestFile(e.name) && !isNoisyFile(e.name)) {
        out.push(rel);
      }
    }
  }
  walk(root, '');
  return out.join('\n') || '(no source files found)';
}

function readFile(root: string, rel: string): string {
  return fs.readFileSync(safeJoin(root, rel), 'utf8');
}

function runCommand(root: string, command: string, allow: boolean): Promise<string> {
  if (!allow) return Promise.resolve('Error: run_command is not allowed by this client. Re-run with --allow-run-command.');
  return new Promise((resolve) => {
    const proc = spawn(command, { cwd: root, shell: true });
    let output = '';
    proc.stdout.on('data', (d: Buffer) => (output += d.toString()));
    proc.stderr.on('data', (d: Buffer) => (output += d.toString()));
    proc.on('close', (code) => resolve(output.trim() || `Command exited with code ${code}`));
    proc.on('error', (err) => resolve(`Error: ${err.message}`));
  });
}

async function dispatchTool(args: Args, name: string, params: Record<string, unknown>): Promise<{ ok: true; result: string } | { ok: false; error: string }> {
  try {
    switch (name) {
      case 'read_file':       return { ok: true, result: readFile(args.root, String(params.path ?? '')) };
      case 'list_directory':  return { ok: true, result: listDirectory(args.root, String(params.path ?? '.')) };
      case 'search_files':    return { ok: true, result: searchFiles(args.root, String(params.pattern ?? '')) };
      case 'get_file_tree':   return { ok: true, result: getFileTree(args.root) };
      case 'run_command':     return { ok: true, result: await runCommand(args.root, String(params.command ?? ''), args.allowRunCommand) };
      default:                return { ok: false, error: `Unknown tool: ${name}` };
    }
  } catch (err) {
    return { ok: false, error: String(err) };
  }
}

// ── SSE plumbing ─────────────────────────────────────────────────────────────

interface SseEvent { event: string; data: string }

// fetch().body is a Web ReadableStream<Uint8Array> in modern Node. Decode
// chunks with TextDecoder — Uint8Array.toString() returns a comma-joined
// byte list, not text, which silently breaks SSE framing.
async function* readSseStream(body: ReadableStream<Uint8Array>): AsyncGenerator<SseEvent> {
  const reader = body.getReader();
  const decoder = new TextDecoder('utf-8');
  let buffer = '';
  while (true) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    let idx: number;
    while ((idx = buffer.indexOf('\n\n')) >= 0) {
      const raw = buffer.slice(0, idx);
      buffer = buffer.slice(idx + 2);
      const lines = raw.split('\n');
      let event = 'message';
      const dataLines: string[] = [];
      for (const line of lines) {
        if (line.startsWith('event: ')) event = line.slice(7);
        else if (line.startsWith('data: ')) dataLines.push(line.slice(6));
      }
      yield { event, data: dataLines.join('\n') };
    }
  }
}

async function postToolResponse(args: Args, sessionId: string, token: string, requestId: string, result: { ok: true; result: string } | { ok: false; error: string }): Promise<void> {
  const url = `${args.base}/sessions/${sessionId}/tool-response`;
  await fetch(url, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'X-Session-Token': token,
      ...(args.apiKey ? { 'X-API-Key': args.apiKey } : {}),
    },
    body: JSON.stringify({ requestId, ...result }),
  });
}

async function buildBody(args: Args): Promise<Record<string, unknown>> {
  if (args.endpoint === '/plan') {
    return { prompt: args.prompt ?? '', task_type: args.taskType };
  }
  if (args.endpoint === '/code') {
    if (!args.plan) throw new Error('--plan <plan.json> is required for /code');
    const plan = JSON.parse(fs.readFileSync(args.plan, 'utf8'));
    const specFiles = args.specFiles ? JSON.parse(fs.readFileSync(args.specFiles, 'utf8')) : {};
    return { plan, specFiles, allowRunCommand: args.allowRunCommand };
  }
  if (args.endpoint === '/chat') {
    return { prompt: args.prompt ?? '', hasWorkspace: true };
  }
  throw new Error(`Unsupported endpoint: ${args.endpoint}`);
}

async function main(): Promise<void> {
  const args = parseArgs();
  if (!fs.existsSync(args.root) || !fs.statSync(args.root).isDirectory()) {
    throw new Error(`--root does not exist or is not a directory: ${args.root}`);
  }
  console.log(`[client] connecting ${args.base}${args.endpoint}  root=${args.root}`);

  const body = await buildBody(args);
  const res = await fetch(`${args.base}${args.endpoint}`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'Accept': 'text/event-stream',
      ...(args.apiKey ? { 'X-API-Key': args.apiKey } : {}),
    },
    body: JSON.stringify(body),
  });
  if (!res.ok || !res.body) {
    const text = await res.text();
    throw new Error(`HTTP ${res.status}: ${text}`);
  }

  let sessionId = '';
  let token = '';
  const generated: Record<string, string> = {};

  for await (const ev of readSseStream(res.body as ReadableStream<Uint8Array>)) {
    let payload: any = {};
    try { payload = JSON.parse(ev.data); } catch { /* non-JSON event */ }

    if (ev.event === 'session') {
      sessionId = payload.sessionId;
      token = payload.sessionToken;
      console.log(`[client] session=${sessionId}`);
      continue;
    }

    if (ev.event === 'tool_request') {
      const { requestId, name, args: toolArgs } = payload as { requestId: string; name: string; args: Record<string, unknown> };
      console.log(`[client] → ${name}(${JSON.stringify(toolArgs)})`);
      const result = await dispatchTool(args, name, toolArgs);
      await postToolResponse(args, sessionId, token, requestId, result);
      continue;
    }

    if (ev.event === 'file_generated') {
      const { path: p, size } = payload;
      console.log(`[client] file: ${p} (${size} bytes)`);
      continue;
    }

    if (ev.event === 'result') {
      console.log(`[client] result status=${payload.status ?? 'unknown'}`);
      if (args.out) {
        const outDir = path.resolve(args.out);
        fs.mkdirSync(outDir, { recursive: true });

        // /plan result: write plan.json (and any spec files the planner produced)
        if (payload.plan) {
          fs.writeFileSync(path.join(outDir, 'plan.json'), JSON.stringify(payload.plan, null, 2), 'utf8');
          console.log(`[client] wrote plan.json to ${outDir}`);
        }
        if (payload.markdown) {
          fs.writeFileSync(path.join(outDir, 'plan.md'), payload.markdown, 'utf8');
        }
        if (payload.specFiles) {
          for (const [p, content] of Object.entries(payload.specFiles as Record<string, string>)) {
            const target = path.join(outDir, p);
            fs.mkdirSync(path.dirname(target), { recursive: true });
            fs.writeFileSync(target, content, 'utf8');
          }
          fs.writeFileSync(
            path.join(outDir, 'specFiles.json'),
            JSON.stringify(payload.specFiles, null, 2),
            'utf8',
          );
        }

        // /code result: write generated files
        if (payload.files) {
          for (const [p, content] of Object.entries(payload.files as Record<string, string>)) {
            const target = path.join(outDir, p);
            fs.mkdirSync(path.dirname(target), { recursive: true });
            fs.writeFileSync(target, content, 'utf8');
            generated[p] = content;
          }
          console.log(`[client] wrote ${Object.keys(generated).length} files to ${outDir}`);
        }
      }
      if (payload.error) console.error(`[client] error: ${payload.error}`);
      continue;
    }

    if (ev.event === 'stream_end') break;
    if (ev.event === 'error') console.error(`[client] error: ${payload.content ?? ev.data}`);
    else console.log(`[${ev.event}] ${ev.data.slice(0, 200)}`);
  }
}

main().catch((err) => { console.error(err); process.exit(1); });
