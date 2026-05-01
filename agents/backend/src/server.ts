import * as http from 'http';
import * as path from 'path';
import * as fs from 'fs';
import * as os from 'os';
import * as crypto from 'crypto';
import { execFileSync, execFile } from 'child_process';
import { promisify } from 'util';
import * as dotenv from 'dotenv';

const execFileAsync = promisify(execFile);
import { Orchestrator } from './orchestrator';
import { SendUpdate, MigrationPlan, StoredJob, JobResult } from './types';
import { runPlanningAgent } from './agents/PlanningAgent';
import { runCodingAgentForFile } from './agents/CodingAgent';
import { runBuilderAgent } from './agents/BuilderAgent';
import { runTestingAgent } from './agents/TestingAgent';
import { runConversationAgent, classifyIntent } from './agents/ConversationAgent';

for (const candidate of [
  path.join(__dirname, '..', '.env'),
  path.join(__dirname, '..', '.env.local'),
  path.join(__dirname, '..', '..', '.env'),
  path.join(__dirname, '..', '..', '.env.local'),
  path.join(process.cwd(), '.env'),
]) {
  dotenv.config({ path: candidate, override: false });
}

const PORT = parseInt(process.env.PORT ?? '8000', 10);
const HOST = process.env.HOST ?? '0.0.0.0';
const API_KEY = process.env.SERVER_API_KEY;

if (!API_KEY) {
  console.warn('[Construct] WARNING: SERVER_API_KEY is not set — all requests are unauthenticated. Set SERVER_API_KEY in your .env for production.');
}

// ── Auth ──────────────────────────────────────────────────────────────────────

function requireApiKey(req: http.IncomingMessage, res: http.ServerResponse): boolean {
  if (!API_KEY) return true; // dev mode: no key configured
  const key = req.headers['x-api-key'];
  if (!key || key !== API_KEY) {
    cors(res);
    res.writeHead(401, { 'Content-Type': 'application/json' });
    res.end(JSON.stringify({ error: 'Unauthorized: provide your API key in the X-API-Key header' }));
    return false;
  }
  return true;
}

// ── Job store ─────────────────────────────────────────────────────────────────

const JOB_TTL_MS = 2 * 60 * 60 * 1000; // 2 hours
const jobs = new Map<string, StoredJob>();
const jobWaiters = new Map<string, Set<() => void>>();

setInterval(() => {
  const now = Date.now();
  for (const [id, job] of jobs) {
    if (now > job.expiresAt) {
      if (job.status === 'running') job.controller.abort();
      jobs.delete(id);
      jobWaiters.delete(id);
    }
  }
}, 10 * 60 * 1000).unref();

function createJob(): StoredJob {
  const id = crypto.randomUUID();
  const now = Date.now();
  const job: StoredJob = {
    id,
    status: 'running',
    events: [],
    files: {},
    result: null,
    createdAt: now,
    expiresAt: now + JOB_TTL_MS,
    controller: new AbortController(),
  };
  jobs.set(id, job);
  jobWaiters.set(id, new Set());
  return job;
}

function pushEvent(job: StoredJob, type: string, payload: object): void {
  job.events.push({ seq: job.events.length, type, payload });
  const waiters = jobWaiters.get(job.id);
  if (waiters) for (const fn of waiters) fn();
}

function makeJobOnUpdate(job: StoredJob): SendUpdate {
  return (update: any) => {
    const { type, content, data } = update;

    // Auto-resolve interactive gates — headless mode
    if (type === 'awaitApproval') {
      pushEvent(job, 'awaitApproval', { type, autoApproved: true });
      if (typeof update.resolve === 'function') update.resolve(true);
      return;
    }
    if (type === 'awaitFileReview') {
      pushEvent(job, 'awaitFileReview', { type, autoApproved: true });
      if (typeof update.resolve === 'function') update.resolve(true);
      return;
    }
    if (type === 'awaitForkChoice') {
      pushEvent(job, 'awaitForkChoice', { type, autoApproved: false });
      if (typeof update.resolve === 'function') update.resolve(false);
      return;
    }

    // Intercept file_content — store in job.files, emit file_synced instead
    if (type === 'file_content' && data) {
      const { targetPath, code } = data as { targetPath: string; code: string };
      job.files[targetPath] = code;
      pushEvent(job, 'file_synced', {
        type: 'file_synced',
        path: targetPath,
        size: Buffer.byteLength(code, 'utf8'),
      });
      return;
    }

    pushEvent(job, type, { type, content, ...(data ? { data } : {}) });
  };
}

function buildJobResult(job: StoredJob): JobResult {
  const doneEvent = job.events.find(e => e.type === 'done');
  const summary = doneEvent ? (doneEvent.payload as any).content ?? null : null;

  const deployedUrl = job.events
    .filter(e => e.type === 'status')
    .map(e => ((e.payload as any).content ?? '') as string)
    .flatMap(c => c.match(/https?:\/\/\S+/) ?? [])
    .find(Boolean) ?? null;

  return {
    status: job.status === 'done' ? 'success' : 'failure',
    deployed_url: deployedUrl,
    repository_path: null,
    summary,
    error: job.status === 'error'
      ? ((job.events.find(e => e.type === 'error')?.payload as any)?.content ?? 'Unknown error')
      : null,
  };
}

// ── Upload store (zip → VFS) ───────────────────────────────────────────────────

const UPLOAD_TTL_MS = 30 * 60 * 1000;
const uploads = new Map<string, { files: Record<string, string>; expiresAt: number }>();

setInterval(() => {
  const now = Date.now();
  for (const [id] of uploads) {
    if (now > uploads.get(id)!.expiresAt) uploads.delete(id);
  }
}, 5 * 60 * 1000).unref();

function extractZip(buffer: Buffer): Record<string, string> {
  const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), 'construct-upload-'));
  const zipPath = path.join(tmpDir, 'upload.zip');
  try {
    fs.writeFileSync(zipPath, buffer);
    execFileSync('unzip', ['-q', '-o', zipPath, '-d', tmpDir], { stdio: 'pipe' });

    const files: Record<string, string> = {};
    const walk = (dir: string, rel: string) => {
      for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
        if (entry.name === 'upload.zip') continue;
        const full = path.join(dir, entry.name);
        const relPath = rel ? `${rel}/${entry.name}` : entry.name;
        if (entry.isDirectory()) {
          walk(full, relPath);
        } else {
          try { files[relPath] = fs.readFileSync(full, 'utf8'); } catch { /* skip binary */ }
        }
      }
    };
    walk(tmpDir, '');
    return files;
  } finally {
    fs.rmSync(tmpDir, { recursive: true, force: true });
  }
}

// ── Read a directory into an in-memory files map ─────────────────────────────

const DIR_SKIP = new Set([
  'node_modules', '.git', '__pycache__', 'dist', 'build', 'out', '.next',
  'venv', '.venv', 'env', 'target', 'coverage', 'migrated',
]);
const TEXT_EXTS = new Set([
  '.py', '.js', '.ts', '.jsx', '.tsx', '.mjs', '.cjs',
  '.java', '.kt', '.scala', '.go', '.rb', '.php', '.cs', '.cpp', '.c', '.h',
  '.html', '.css', '.scss', '.json', '.yaml', '.yml', '.toml', '.xml',
  '.md', '.txt', '.sh', '.bash', '.sql', '.graphql', '.proto',
  '.cob', '.cbl', '.cpy', '.cobol',
]);

function readDirToMap(dir: string): Record<string, string> {
  const files: Record<string, string> = {};
  const walk = (d: string, rel: string) => {
    for (const e of fs.readdirSync(d, { withFileTypes: true })) {
      if (e.name.startsWith('.') || DIR_SKIP.has(e.name)) continue;
      const full = path.join(d, e.name);
      const r = rel ? `${rel}/${e.name}` : e.name;
      if (e.isDirectory()) walk(full, r);
      else if (TEXT_EXTS.has(path.extname(e.name).toLowerCase())) {
        try { files[r] = fs.readFileSync(full, 'utf8'); } catch { }
      }
    }
  };
  walk(dir, '');
  return files;
}

// ── Fetch external doc (spec_doc / supporting_docs) ───────────────────────────

async function fetchDoc(urlOrPath: string): Promise<string> {
  if (urlOrPath.startsWith('http://') || urlOrPath.startsWith('https://')) {
    const res = await fetch(urlOrPath);
    if (!res.ok) throw new Error(`HTTP ${res.status} fetching ${urlOrPath}`);
    return await res.text();
  }
  return fs.readFileSync(urlOrPath, 'utf8');
}

async function buildExtraContext(specDoc?: string, supportingDocs?: string[]): Promise<string | undefined> {
  const parts: string[] = [];
  if (specDoc) {
    try { parts.push(`### Specification document\n${await fetchDoc(specDoc)}`); } catch { /* skip */ }
  }
  for (const doc of supportingDocs ?? []) {
    try { parts.push(`### Supporting document: ${doc}\n${await fetchDoc(doc)}`); } catch { /* skip */ }
  }
  return parts.length > 0 ? parts.join('\n\n') : undefined;
}

// ── Shared HTTP helpers ───────────────────────────────────────────────────────

function cors(res: http.ServerResponse): void {
  res.setHeader('Access-Control-Allow-Origin', '*');
  res.setHeader('Access-Control-Allow-Methods', 'GET, POST, DELETE, OPTIONS');
  res.setHeader('Access-Control-Allow-Headers', 'Content-Type, X-API-Key');
}

async function readBody(req: http.IncomingMessage): Promise<Buffer> {
  return new Promise((resolve, reject) => {
    const chunks: Buffer[] = [];
    let total = 0;
    const MAX = 50 * 1024 * 1024;
    req.on('data', (chunk: Buffer) => {
      total += chunk.length;
      if (total > MAX) { reject(new Error('Request body too large (max 50 MB)')); return; }
      chunks.push(chunk);
    });
    req.on('end', () => resolve(Buffer.concat(chunks)));
    req.on('error', reject);
  });
}

async function readJsonBody<T>(req: http.IncomingMessage): Promise<T> {
  const buf = await readBody(req);
  return JSON.parse(buf.toString('utf8')) as T;
}

function sseEvent(res: http.ServerResponse, type: string, payload: object): void {
  res.write(`event: ${type}\ndata: ${JSON.stringify(payload)}\n\n`);
}

function startSse(res: http.ServerResponse, req: http.IncomingMessage): AbortController {
  cors(res);
  res.writeHead(200, {
    'Content-Type': 'text/event-stream',
    'Cache-Control': 'no-cache',
    Connection: 'keep-alive',
  });
  const ac = new AbortController();
  req.on('close', () => ac.abort());
  return ac;
}

function json(res: http.ServerResponse, status: number, body: object): void {
  cors(res);
  res.writeHead(status, { 'Content-Type': 'application/json' });
  res.end(JSON.stringify(body));
}

// ── GET /health ───────────────────────────────────────────────────────────────

function handleHealth(res: http.ServerResponse): void {
  json(res, 200, {
    status: 'ok',
    extension: 'construct-migrator',
    version: '0.0.1',
    timestamp: new Date().toISOString(),
    auth: API_KEY ? 'required' : 'disabled (dev mode)',
  });
}

// ── POST /upload ──────────────────────────────────────────────────────────────
// Accepts a zip file (raw binary body or base64 JSON) and extracts it to VFS.
// Returns an uploadId the caller can pass as source_code.zip_path in POST /jobs.

async function handleUpload(req: http.IncomingMessage, res: http.ServerResponse): Promise<void> {
  const contentType = req.headers['content-type'] ?? '';
  let buffer: Buffer;

  if (contentType.includes('application/json')) {
    let body: { zip?: string };
    try { body = JSON.parse((await readBody(req)).toString('utf8')); }
    catch (err) { json(res, 400, { error: String(err) }); return; }
    if (!body.zip) { json(res, 400, { error: 'Missing: zip (base64-encoded zip file content)' }); return; }
    buffer = Buffer.from(body.zip, 'base64');
  } else {
    // Raw binary body (Content-Type: application/zip or application/octet-stream)
    buffer = await readBody(req);
  }

  let files: Record<string, string>;
  try { files = extractZip(buffer); }
  catch (err) { json(res, 422, { error: `Could not extract zip: ${String(err)}` }); return; }

  const uploadId = crypto.randomUUID();
  uploads.set(uploadId, { files, expiresAt: Date.now() + UPLOAD_TTL_MS });

  json(res, 200, { uploadId, fileCount: Object.keys(files).length });
}

// ── DELETE /upload/:id ────────────────────────────────────────────────────────

function handleDeleteUpload(_req: http.IncomingMessage, res: http.ServerResponse, uploadId: string): void {
  const existed = uploads.delete(uploadId);
  cors(res);
  res.writeHead(existed ? 204 : 404);
  res.end();
}

// ── POST /jobs ────────────────────────────────────────────────────────────────

async function handleCreateJob(req: http.IncomingMessage, res: http.ServerResponse): Promise<void> {
  type Body = {
    // External team schema
    prompt?: string;
    task_type?: string;
    source_code?: {
      github_url?: string;
      zip_path?: string;
      workspace_path?: string;
    };
    spec_doc?: string;
    supporting_docs?: string[];
    // Backwards-compat
    files?: Record<string, string>;
    workspacePath?: string;
    githubToken?: string;
  };

  let body: Body;
  try { body = await readJsonBody<Body>(req); }
  catch (err) { json(res, 400, { error: String(err) }); return; }

  if (!body.prompt) { json(res, 400, { error: 'Missing required field: prompt' }); return; }

  // Resolve source files and workspace path
  let files: Record<string, string> | undefined;
  let workspacePath = body.workspacePath ?? process.cwd();
  let prompt = body.prompt;

  const src = body.source_code;
  if (src?.github_url) {
    // Embed GitHub URL in prompt — orchestrator's ConversationAgent handles cloning
    if (!prompt.includes(src.github_url)) prompt = `${src.github_url} — ${prompt}`;
  } else if (src?.zip_path) {
    // Could be an uploadId from POST /upload, or a path on the server's disk
    const upload = uploads.get(src.zip_path);
    if (upload) {
      files = upload.files;
      // Upload kept for the rest of its TTL so a single uploadId can drive /plan + /code.
      // Callers can DELETE /upload/:id to evict early.
    } else if (fs.existsSync(src.zip_path)) {
      try { files = extractZip(fs.readFileSync(src.zip_path)); }
      catch (err) { json(res, 422, { error: `Could not read zip: ${String(err)}` }); return; }
    } else {
      json(res, 404, { error: `zip_path not found: ${src.zip_path}` }); return;
    }
  } else if (src?.workspace_path) {
    workspacePath = src.workspace_path;
  } else if (body.files) {
    files = body.files;
  }

  // Fetch spec_doc / supporting_docs and build extra context for the planning agent
  const extraContext = await buildExtraContext(body.spec_doc, body.supporting_docs);
  const isGreenfield = body.task_type === 'greenfield';
  const isBrownfield = body.task_type === 'brownfield';

  const job = createJob();
  const onUpdate = makeJobOnUpdate(job);
  const orchestrator = new Orchestrator();

  // Run migration in background — job store holds state for reconnection
  orchestrator.run(prompt, workspacePath, onUpdate, job.controller.signal, body.githubToken, files, true, extraContext, isGreenfield, isBrownfield)
    .then(() => {
      job.status = job.events.some(e => e.type === 'error') ? 'error' : 'done';
      job.result = buildJobResult(job);
      pushEvent(job, 'result', { type: 'result', data: job.result });
    })
    .catch((err) => {
      job.status = 'error';
      job.result = {
        status: 'failure',
        deployed_url: null,
        repository_path: null,
        summary: null,
        error: String(err),
      };
      pushEvent(job, 'result', { type: 'result', data: job.result });
    });

  json(res, 202, {
    jobId: job.id,
    streamUrl: `/jobs/${job.id}/stream`,
    filesUrl: `/jobs/${job.id}/files`,
  });
}

// ── GET /jobs/:id/stream ──────────────────────────────────────────────────────

async function handleJobStream(
  req: http.IncomingMessage,
  res: http.ServerResponse,
  jobId: string,
  url: URL,
): Promise<void> {
  const job = jobs.get(jobId);
  if (!job) { json(res, 404, { error: 'Job not found or expired' }); return; }
  if (job.status === 'cancelled') { json(res, 410, { error: 'Job was cancelled' }); return; }

  const cursor = Math.max(0, parseInt(url.searchParams.get('cursor') ?? '0', 10));

  cors(res);
  res.writeHead(200, {
    'Content-Type': 'text/event-stream',
    'Cache-Control': 'no-cache',
    Connection: 'keep-alive',
  });

  // Replay missed events from cursor
  for (let i = cursor; i < job.events.length; i++) {
    const ev = job.events[i];
    res.write(`id: ${ev.seq}\nevent: ${ev.type}\ndata: ${JSON.stringify(ev.payload)}\n\n`);
  }

  if (job.status !== 'running') { res.end(); return; }

  // Live streaming — register a waiter that flushes new events
  const waiters = jobWaiters.get(jobId)!;
  let lastSent = job.events.length - 1;

  const flush = () => {
    for (let i = lastSent + 1; i < job.events.length; i++) {
      const ev = job.events[i];
      res.write(`id: ${ev.seq}\nevent: ${ev.type}\ndata: ${JSON.stringify(ev.payload)}\n\n`);
      lastSent = i;
    }
    if (job.status !== 'running') {
      waiters.delete(flush);
      res.end();
    }
  };

  waiters.add(flush);
  req.on('close', () => waiters.delete(flush));
}

// ── GET /jobs/:id ─────────────────────────────────────────────────────────────

function handleJobStatus(_req: http.IncomingMessage, res: http.ServerResponse, jobId: string): void {
  const job = jobs.get(jobId);
  if (!job) { json(res, 404, { error: 'Job not found or expired' }); return; }
  json(res, 200, {
    jobId: job.id,
    status: job.status,
    createdAt: new Date(job.createdAt).toISOString(),
    expiresAt: new Date(job.expiresAt).toISOString(),
    fileCount: Object.keys(job.files).length,
    result: job.result,
  });
}

// ── GET /jobs/:id/files ───────────────────────────────────────────────────────

function handleJobFiles(_req: http.IncomingMessage, res: http.ServerResponse, jobId: string): void {
  const job = jobs.get(jobId);
  if (!job) { json(res, 404, { error: 'Job not found or expired' }); return; }
  const list = Object.entries(job.files).map(([p, code]) => ({
    path: p,
    size: Buffer.byteLength(code, 'utf8'),
  }));
  json(res, 200, list);
}

// ── GET /jobs/:id/files/* ─────────────────────────────────────────────────────

function handleJobFile(
  _req: http.IncomingMessage,
  res: http.ServerResponse,
  jobId: string,
  filePath: string,
): void {
  const job = jobs.get(jobId);
  if (!job) { json(res, 404, { error: 'Job not found or expired' }); return; }
  const code = job.files[filePath];
  if (code === undefined) { json(res, 404, { error: `File not found: ${filePath}` }); return; }
  cors(res);
  res.writeHead(200, { 'Content-Type': 'text/plain; charset=utf-8' });
  res.end(code);
}

// ── DELETE /jobs/:id ──────────────────────────────────────────────────────────

function handleDeleteJob(_req: http.IncomingMessage, res: http.ServerResponse, jobId: string): void {
  const job = jobs.get(jobId);
  if (!job) { json(res, 404, { error: 'Job not found or expired' }); return; }
  job.controller.abort();
  job.status = 'cancelled';
  pushEvent(job, 'cancelled', { type: 'cancelled', content: 'Job was cancelled.' });
  jobs.delete(jobId);
  jobWaiters.delete(jobId);
  cors(res);
  res.writeHead(204);
  res.end();
}

// ── POST /migrate ─────────────────────────────────────────────────────────────
// SSE stream. Emits thinking/status events in real time so the caller sees
// progress, then closes with a final "result" event containing all generated
// files. Use curl -N to disable output buffering.

async function handleMigrate(req: http.IncomingMessage, res: http.ServerResponse): Promise<void> {
  type Body = {
    prompt?: string;
    task_type?: string;
    source_code?: { github_url?: string; zip_path?: string; workspace_path?: string };
    spec_doc?: string;
    supporting_docs?: string[];
    files?: Record<string, string>;
    githubToken?: string;
  };

  let body: Body;
  try { body = await readJsonBody<Body>(req); }
  catch (err) { json(res, 400, { error: String(err) }); return; }
  if (!body.prompt) { json(res, 400, { error: 'Missing required field: prompt' }); return; }

  const isGreenfield = body.task_type === 'greenfield';
  const isBrownfield = body.task_type === 'brownfield';
  let prompt = body.prompt;

  // Resolve all source inputs into an in-memory files map.
  let inputFiles: Record<string, string>;

  const src = body.source_code;
  if (src?.github_url) {
    const dest = path.join(os.tmpdir(), `construct-clone-${crypto.randomUUID()}`);
    try {
      await execFileAsync('git', ['clone', '--depth', '1', src.github_url, dest]);
    } catch (err) {
      json(res, 422, { error: `Failed to clone repository: ${String(err)}` }); return;
    }
    inputFiles = readDirToMap(dest);
    try { fs.rmSync(dest, { recursive: true, force: true }); } catch { }
    if (prompt.includes(src.github_url)) {
      prompt = prompt.replace(src.github_url, '').trim() || prompt;
    }
  } else if (src?.zip_path) {
    const upload = uploads.get(src.zip_path);
    if (upload) {
      inputFiles = upload.files;
    } else if (fs.existsSync(src.zip_path)) {
      try { inputFiles = extractZip(fs.readFileSync(src.zip_path)); }
      catch (err) { json(res, 422, { error: `Could not read zip: ${String(err)}` }); return; }
    } else {
      json(res, 404, { error: `zip_path not found: ${src.zip_path}` }); return;
    }
  } else if (src?.workspace_path) {
    try { inputFiles = readDirToMap(src.workspace_path); }
    catch (err) { json(res, 422, { error: `Could not read workspace: ${String(err)}` }); return; }
  } else if (body.files) {
    inputFiles = body.files;
  } else {
    inputFiles = {};
  }

  const extraContext = await buildExtraContext(body.spec_doc, body.supporting_docs);

  // Start SSE stream
  cors(res);
  res.writeHead(200, {
    'Content-Type': 'text/event-stream',
    'Cache-Control': 'no-cache',
    'Connection': 'keep-alive',
  });

  const outputFiles: Record<string, string> = {};
  let summary: string | null = null;
  let errorMsg: string | null = null;
  let hasError = false;

  const ac = new AbortController();
  const timeoutId = setTimeout(() => ac.abort(), 600_000);
  req.on('close', () => { clearTimeout(timeoutId); ac.abort(); });

  const onUpdate: SendUpdate = (update: any) => {
    const { type, content, data } = update;

    if (type === 'file_content' && data) {
      // Store file, emit lightweight progress event
      const { targetPath, code } = data as { targetPath: string; code: string };
      outputFiles[targetPath] = code;
      res.write(`data: ${JSON.stringify({ type: 'file_generated', path: targetPath })}\n\n`);
      return;
    }
    if (type === 'done') {
      summary = typeof content === 'string' ? content : null;
      return; // emitted as part of final result event
    }
    if (type === 'error') {
      hasError = true;
      errorMsg = typeof content === 'string' ? content : 'Unknown error';
    }

    // Auto-resolve interactive gates
    if (type === 'awaitApproval'   && typeof update.resolve === 'function') { update.resolve(true);  return; }
    if (type === 'awaitFileReview' && typeof update.resolve === 'function') { update.resolve(true);  return; }
    if (type === 'awaitForkChoice' && typeof update.resolve === 'function') { update.resolve(false); return; }

    // Forward thinking / status / error / plan events to the caller
    if (['thinking', 'status', 'error', 'plan', 'test_result', 'build_output'].includes(type)) {
      res.write(`data: ${JSON.stringify({ type, content, ...(data ? { data } : {}) })}\n\n`);
    }
  };

  const orchestrator = new Orchestrator();
  try {
    await orchestrator.run(prompt, process.cwd(), onUpdate, ac.signal, body.githubToken, inputFiles, true, extraContext, isGreenfield, isBrownfield);
  } catch (err) {
    hasError = true;
    errorMsg = ac.signal.aborted ? 'Request timed out or was cancelled' : String(err);
  } finally {
    clearTimeout(timeoutId);
  }

  // Final event — status + all generated files
  res.write(`data: ${JSON.stringify({
    type: 'result',
    status: hasError ? 'failure' : 'success',
    files: outputFiles,
    summary,
    error: errorMsg,
  })}\n\n`);
  res.end();
}

// ── Source-input resolution shared by /plan, /code, /migrate ─────────────────

type SourceBody = {
  source_code?: { github_url?: string; zip_path?: string; workspace_path?: string };
  files?: Record<string, string>;
};

async function resolveSourceFiles(body: SourceBody): Promise<
  { ok: true; files: Record<string, string> } |
  { ok: false; status: number; error: string }
> {
  const src = body.source_code;
  if (src?.github_url) {
    const dest = path.join(os.tmpdir(), `construct-clone-${crypto.randomUUID()}`);
    try { await execFileAsync('git', ['clone', '--depth', '1', src.github_url, dest]); }
    catch (err) { return { ok: false, status: 422, error: `Failed to clone repository: ${String(err)}` }; }
    const files = readDirToMap(dest);
    try { fs.rmSync(dest, { recursive: true, force: true }); } catch { }
    return { ok: true, files };
  }
  if (src?.zip_path) {
    const upload = uploads.get(src.zip_path);
    if (upload) return { ok: true, files: upload.files };
    if (fs.existsSync(src.zip_path)) {
      try { return { ok: true, files: extractZip(fs.readFileSync(src.zip_path)) }; }
      catch (err) { return { ok: false, status: 422, error: `Could not read zip: ${String(err)}` }; }
    }
    return { ok: false, status: 404, error: `zip_path not found: ${src.zip_path}` };
  }
  if (src?.workspace_path) {
    try { return { ok: true, files: readDirToMap(src.workspace_path) }; }
    catch (err) { return { ok: false, status: 422, error: `Could not read workspace: ${String(err)}` }; }
  }
  if (body.files) return { ok: true, files: body.files };
  return { ok: true, files: {} };
}

// ── POST /plan ────────────────────────────────────────────────────────────────

async function handlePlan(req: http.IncomingMessage, res: http.ServerResponse): Promise<void> {
  type Body = SourceBody & {
    prompt?: string;
    task_type?: string;
    spec_doc?: string;
    supporting_docs?: string[];
    workspacePath?: string;
  };

  let body: Body;
  try { body = await readJsonBody<Body>(req); }
  catch (err) { json(res, 400, { error: String(err) }); return; }
  if (!body.prompt) { json(res, 400, { error: 'Missing required field: prompt' }); return; }

  const mode: 'migration' | 'greenfield' | 'brownfield' =
    body.task_type === 'greenfield' ? 'greenfield' :
    body.task_type === 'brownfield' ? 'brownfield' : 'migration';

  let inputFiles: Record<string, string> = {};
  if (mode !== 'greenfield') {
    const resolved = await resolveSourceFiles(body);
    if (!resolved.ok) { json(res, resolved.status, { error: resolved.error }); return; }
    inputFiles = resolved.files;
  }

  const extraContext = await buildExtraContext(body.spec_doc, body.supporting_docs);

  const ac = startSse(res, req);
  const onUpdate: SendUpdate = (u: any) =>
    sseEvent(res, u.type, { type: u.type, content: u.content, ...(u.data ? { data: u.data } : {}) });

  try {
    const result = await runPlanningAgent(
      body.prompt,
      body.workspacePath ?? process.cwd(),
      onUpdate,
      ac.signal,
      inputFiles,
      extraContext,
      mode,
    );
    sseEvent(res, 'result', {
      type: 'result',
      status: 'success',
      plan: result.plan,
      markdown: result.markdown,
      specFiles: result.specFiles ?? {},
    });
  } catch (err) {
    sseEvent(res, 'result', { type: 'result', status: 'failure', error: String(err) });
  }
  sseEvent(res, 'stream_end', { type: 'stream_end' });
  res.end();
}

// ── POST /code ────────────────────────────────────────────────────────────────

async function handleCode(req: http.IncomingMessage, res: http.ServerResponse): Promise<void> {
  type Body = SourceBody & {
    plan?: MigrationPlan;
    specFiles?: Record<string, string>;
    workspacePath?: string;
    concurrency?: number;
  };

  let body: Body;
  try { body = await readJsonBody<Body>(req); }
  catch (err) { json(res, 400, { error: String(err) }); return; }
  if (!body.plan) { json(res, 400, { error: 'Missing required field: plan' }); return; }
  if (!Array.isArray(body.plan.files)) { json(res, 400, { error: 'plan.files must be an array' }); return; }

  const resolved = await resolveSourceFiles(body);
  if (!resolved.ok) { json(res, resolved.status, { error: resolved.error }); return; }
  const sourceFiles = resolved.files;
  const specFiles = body.specFiles ?? {};
  const vfs: Record<string, string> = { ...sourceFiles, ...specFiles };

  const concurrency = Math.max(1, Math.min(8, body.concurrency ?? 3));
  const workspaceRoot = body.workspacePath ?? process.cwd();

  const ac = startSse(res, req);
  const onUpdate: SendUpdate = (u: any) =>
    sseEvent(res, u.type, { type: u.type, content: u.content, ...(u.data ? { data: u.data } : {}) });

  const outputFiles: Record<string, string> = {};
  const skipped: string[] = [];
  const errors: Array<{ path: string; error: string }> = [];

  const queue = [...body.plan.files];
  const workers: Promise<void>[] = [];
  for (let w = 0; w < concurrency; w++) {
    workers.push((async () => {
      while (queue.length > 0) {
        if (ac.signal.aborted) return;
        const file = queue.shift();
        if (!file) return;
        if (outputFiles[file.targetPath]) continue;
        if ((file.action ?? 'convert') === 'copy' && file.sourcePath) {
          const content = sourceFiles[file.sourcePath];
          if (content === undefined) { skipped.push(file.targetPath); continue; }
          outputFiles[file.targetPath] = content;
          sseEvent(res, 'file_generated', {
            type: 'file_generated',
            path: file.targetPath,
            size: Buffer.byteLength(content, 'utf8'),
          });
          continue;
        }
        try {
          const generated = await runCodingAgentForFile(
            body.plan!,
            file,
            workspaceRoot,
            onUpdate,
            undefined,
            ac.signal,
            vfs,
          );
          for (const g of generated) {
            if (outputFiles[g.targetPath]) continue;
            outputFiles[g.targetPath] = g.code;
            sseEvent(res, 'file_generated', {
              type: 'file_generated',
              path: g.targetPath,
              size: Buffer.byteLength(g.code, 'utf8'),
            });
          }
        } catch (err) {
          errors.push({ path: file.targetPath, error: String(err) });
          sseEvent(res, 'error', { type: 'error', content: String(err), path: file.targetPath });
        }
      }
    })());
  }

  await Promise.all(workers);

  const generatedCount = Object.keys(outputFiles).length;
  const status = generatedCount > 0 ? 'success' : 'failure';
  sseEvent(res, 'result', {
    type: 'result',
    status,
    files: outputFiles,
    skipped,
    errors,
    ...(status === 'failure' && errors.length > 0 ? { error: errors[0].error } : {}),
  });
  sseEvent(res, 'stream_end', { type: 'stream_end' });
  res.end();
}

// ── POST /code/mock ───────────────────────────────────────────────────────────
// Mirrors the SSE shape of /code but never calls the LLM and never touches the
// filesystem. Lets curl/Postman exercise the pipeline without burning tokens
// and without needing a workspacePath.

const MOCK_PY_BANKING = `def check_balance(balance):
    print(f"Current Balance: \${balance:.2f}")

def deposit_amount(balance):
    amount = float(input("Enter amount to deposit: "))
    balance += amount
    print("Deposit successful.")
    return balance

def withdraw_amount(balance):
    amount = float(input("Enter amount to withdraw: "))
    if amount > balance:
        print("Insufficient funds!")
    else:
        balance -= amount
        print("Withdrawal successful.")
    return balance

def main():
    balance = 1000.00

    while True:
        print("-----------------------------")
        print(" SIMPLE BANKING SYSTEM")
        print("-----------------------------")
        print("1. Check Balance")
        print("2. Deposit")
        print("3. Withdraw")
        print("4. Exit")

        choice = input("Enter your choice: ").strip()

        if choice == "1":
            check_balance(balance)
        elif choice == "2":
            balance = deposit_amount(balance)
        elif choice == "3":
            balance = withdraw_amount(balance)
        elif choice == "4":
            break
        else:
            print("Invalid choice!")

    print("Thank you for using the system.")

if __name__ == "__main__":
    main()
`;

function mockCodeForFile(targetPath: string, sourcePath?: string, description?: string): string {
  const ext = (targetPath.split('.').pop() ?? '').toLowerCase();
  const banner = `[mock] generated for ${targetPath}` + (sourcePath ? ` from ${sourcePath}` : '');
  const desc = description ? ` — ${description}` : '';

  switch (ext) {
    case 'py':
      return `# ${banner}${desc}\n${MOCK_PY_BANKING}`;
    case 'ts':
    case 'tsx':
      return `// ${banner}${desc}\nexport function main(): void {\n  console.log("hello from ${targetPath}");\n}\n`;
    case 'js':
    case 'jsx':
    case 'mjs':
      return `// ${banner}${desc}\nexport function main() {\n  console.log("hello from ${targetPath}");\n}\n`;
    case 'java':
      return `// ${banner}${desc}\npublic class Main {\n    public static void main(String[] args) {\n        System.out.println("hello from ${targetPath}");\n    }\n}\n`;
    case 'go':
      return `// ${banner}${desc}\npackage main\n\nimport "fmt"\n\nfunc main() { fmt.Println("hello from ${targetPath}") }\n`;
    case 'json':
      return JSON.stringify({ mock: true, path: targetPath, source: sourcePath ?? null, description: description ?? null }, null, 2) + '\n';
    case 'md':
      return `# ${targetPath}\n\n_${banner}${desc}_\n`;
    case 'yml':
    case 'yaml':
      return `# ${banner}${desc}\nmock: true\npath: ${targetPath}\n`;
    case 'sh':
    case 'bash':
      return `#!/usr/bin/env bash\n# ${banner}${desc}\necho "hello from ${targetPath}"\n`;
    default:
      return `# ${banner}${desc}\n# (no template for .${ext} — add one in mockCodeForFile if needed)\n`;
  }
}

async function handleCodeMock(req: http.IncomingMessage, res: http.ServerResponse): Promise<void> {
  type Body = {
    plan?: MigrationPlan;
    files?: Record<string, string>;
    delayMs?: number;
    fail?: boolean;
    failPaths?: string[];
  };

  let body: Body;
  try { body = await readJsonBody<Body>(req); }
  catch (err) { json(res, 400, { error: String(err) }); return; }
  if (!body.plan) { json(res, 400, { error: 'Missing required field: plan' }); return; }
  if (!Array.isArray(body.plan.files)) { json(res, 400, { error: 'plan.files must be an array' }); return; }

  const planFiles = body.plan.files;
  const sourceFiles = body.files ?? {};
  const perFileDelay = Math.min(
    Math.max(0, body.delayMs ?? 0),
    Math.floor(5_000 / Math.max(1, planFiles.length)),
  );
  const failPaths = new Set(body.fail ? (body.failPaths ?? (planFiles[0] ? [planFiles[0].targetPath] : [])) : []);

  const ac = startSse(res, req);
  sseEvent(res, 'status', { type: 'status', content: `Generating ${planFiles.length} file(s)… (mock)` });

  const outputFiles: Record<string, string> = {};
  const skipped: string[] = [];
  const errors: Array<{ path: string; error: string }> = [];

  for (const file of planFiles) {
    if (ac.signal.aborted) break;
    if (perFileDelay > 0) await new Promise(r => setTimeout(r, perFileDelay));

    if (failPaths.has(file.targetPath)) {
      const errMsg = '[mock] simulated failure for ' + file.targetPath;
      errors.push({ path: file.targetPath, error: errMsg });
      sseEvent(res, 'error', { type: 'error', content: errMsg, path: file.targetPath });
      continue;
    }

    let code: string;
    if ((file.action ?? 'convert') === 'copy' && file.sourcePath) {
      const existing = sourceFiles[file.sourcePath];
      code = existing !== undefined
        ? existing
        : `# [mock] copy of ${file.sourcePath} (source not provided in request body)\n`;
    } else {
      code = mockCodeForFile(file.targetPath, file.sourcePath, file.description);
    }

    outputFiles[file.targetPath] = code;
    sseEvent(res, 'file_generated', {
      type: 'file_generated',
      path: file.targetPath,
      size: Buffer.byteLength(code, 'utf8'),
    });
  }

  const generatedCount = Object.keys(outputFiles).length;
  const status = (errors.length > 0 || generatedCount === 0) ? 'failure' : 'success';

  sseEvent(res, 'result', {
    type: 'result',
    status,
    mock: true,
    files: outputFiles,
    skipped,
    errors,
    ...(status === 'failure' && errors.length > 0 ? { error: errors[0].error } : {}),
  });
  sseEvent(res, 'stream_end', { type: 'stream_end' });
  res.end();
}

// ── POST /build/mock ──────────────────────────────────────────────────────────

async function handleBuildMock(req: http.IncomingMessage, res: http.ServerResponse): Promise<void> {
  let body: { plan?: MigrationPlan; files?: Record<string, string>; delayMs?: number };
  try { body = await readJsonBody(req); }
  catch (err) { json(res, 400, { error: String(err) }); return; }
  if (!body.plan) { json(res, 400, { error: 'Missing required field: plan' }); return; }

  const buildCommand = body.plan.buildCommand ?? '(no build command in plan)';
  const runCommand = body.plan.runCommand ?? '(no run command in plan)';
  const delay = Math.max(0, Math.min(10_000, body.delayMs ?? 0));

  startSse(res, req);
  sseEvent(res, 'status', { type: 'status', content: 'Brewing with Docker… (mock)' });

  if (delay > 0) await new Promise(r => setTimeout(r, delay));

  const output = `[mock] $ ${buildCommand}\n[mock] Build succeeded.\n`;
  sseEvent(res, 'build_output', { type: 'build_output', content: output });

  const logContent =
    `# Build Log (mock)\n\n` +
    `- **Status:** success\n` +
    `- **Build command:** \`${buildCommand}\`\n` +
    `- **Run command:** \`${runCommand}\`\n` +
    `- **Deployed URL:** http://localhost:8080\n` +
    `- **Duration:** 0.0s\n\n` +
    `## Output\n\n` +
    '```\n' +
    output +
    '```\n';

  sseEvent(res, 'result', {
    type: 'result',
    status: 'success',
    succeeded: true,
    mock: true,
    deployedUrl: 'http://localhost:8080',
    buildCommand,
    runCommand,
    logs: '[mock] Build succeeded in 0.0s\n',
    logFile: { path: 'migrated/logs/build.md', content: logContent },
  });
  sseEvent(res, 'stream_end', { type: 'stream_end' });
  res.end();
}

// ── POST /test/mock ───────────────────────────────────────────────────────────

async function handleTestMock(req: http.IncomingMessage, res: http.ServerResponse): Promise<void> {
  let body: { plan?: MigrationPlan; files?: Record<string, string>; delayMs?: number; fail?: boolean };
  try { body = await readJsonBody(req); }
  catch (err) { json(res, 400, { error: String(err) }); return; }
  if (!body.plan) { json(res, 400, { error: 'Missing required field: plan' }); return; }

  const delay = Math.max(0, Math.min(10_000, body.delayMs ?? 0));
  const shouldFail = body.fail === true;

  startSse(res, req);
  sseEvent(res, 'status', { type: 'status', content: 'Deliberating on the deployed system… (mock)' });

  if (delay > 0) await new Promise(r => setTimeout(r, delay));

  const tests = shouldFail
    ? [
        { name: 'GET /healthz returns 200',    status: 'pass' },
        { name: 'POST /items creates an item', status: 'fail', error: '[mock] expected 201, got 500' },
        { name: 'GET /items lists items',      status: 'pass' },
      ]
    : [
        { name: 'GET /healthz returns 200',    status: 'pass' },
        { name: 'POST /items creates an item', status: 'pass' },
        { name: 'GET /items lists items',      status: 'pass' },
      ];
  const passedCount = tests.filter(t => t.status === 'pass').length;
  const summary = shouldFail
    ? `[mock] ${tests.length - passedCount}/${tests.length} tests failed.`
    : `[mock] All ${tests.length} tests passed.`;

  sseEvent(res, 'test_result', {
    type: 'test_result',
    content: shouldFail ? `[mock] ${passedCount}/${tests.length} tests passed` : `[mock] ${tests.length}/${tests.length} tests passed`,
  });

  const tableHeader = shouldFail
    ? '| Test | Status | Error |\n|---|---|---|\n'
    : '| Test | Status |\n|---|---|\n';
  const tableRows = tests.map(t => shouldFail
    ? `| ${t.name} | ${t.status} | ${(t as any).error ?? '—'} |`
    : `| ${t.name} | ${t.status} |`
  ).join('\n');

  const logContent =
    `# Test Log (mock)\n\n` +
    `- **Status:** ${shouldFail ? 'failure' : 'success'}\n` +
    `- **Passed:** ${passedCount}/${tests.length}\n` +
    `- **Duration:** 0.0s\n\n` +
    `## Results\n\n` +
    tableHeader + tableRows + '\n';

  sseEvent(res, 'result', {
    type: 'result',
    status: shouldFail ? 'failure' : 'success',
    passed: !shouldFail,
    mock: true,
    summary,
    tests,
    logFile: { path: 'migrated/logs/test.md', content: logContent },
  });
  sseEvent(res, 'stream_end', { type: 'stream_end' });
  res.end();
}

// ── POST /chat ─────────────────────────────────────────────────────────────────

async function handleChat(req: http.IncomingMessage, res: http.ServerResponse): Promise<void> {
  let body: { prompt?: string; workspacePath?: string };
  try { body = JSON.parse((await readBody(req)).toString('utf8')); }
  catch (err) { json(res, 400, { error: String(err) }); return; }
  if (!body.prompt) { json(res, 400, { error: 'Missing: prompt' }); return; }

  const ac = startSse(res, req);
  const onUpdate: SendUpdate = (u: any) =>
    sseEvent(res, u.type, { type: u.type, content: u.content, ...(u.data ? { data: u.data } : {}) });

  try {
    onUpdate({ type: 'thinking', content: 'Understanding your request' } as any);
    const { intent, confidence } = await classifyIntent(body.prompt, []);
    if (intent === 'migration' && confidence >= 0.8) {
      sseEvent(res, 'result', { type: 'result', data: { intent: 'migration' } });
    } else {
      const reply = await runConversationAgent(body.prompt, body.workspacePath, onUpdate, [], ac.signal);
      sseEvent(res, 'result', { type: 'result', data: { intent: 'conversation', reply } });
    }
  } catch (err) {
    sseEvent(res, 'error', { type: 'error', content: String(err) });
  }
  sseEvent(res, 'stream_end', { type: 'stream_end' });
  res.end();
}

// ── POST /build ───────────────────────────────────────────────────────────────

async function handleBuild(req: http.IncomingMessage, res: http.ServerResponse): Promise<void> {
  let body: { plan?: MigrationPlan; workspacePath?: string };
  try { body = JSON.parse((await readBody(req)).toString('utf8')); }
  catch (err) { json(res, 400, { error: String(err) }); return; }
  if (!body.plan) { json(res, 400, { error: 'Missing: plan' }); return; }

  startSse(res, req);
  const onUpdate: SendUpdate = (u: any) =>
    sseEvent(res, u.type, { type: u.type, content: u.content, ...(u.data ? { data: u.data } : {}) });

  try {
    await runBuilderAgent(body.plan, body.workspacePath ?? process.cwd(), onUpdate);
    sseEvent(res, 'result', { type: 'result', data: { succeeded: true } });
  } catch (err) {
    sseEvent(res, 'result', { type: 'result', data: { succeeded: false, error: String(err) } });
  }
  sseEvent(res, 'stream_end', { type: 'stream_end' });
  res.end();
}

// ── POST /test ────────────────────────────────────────────────────────────────

async function handleTest(req: http.IncomingMessage, res: http.ServerResponse): Promise<void> {
  let body: { plan?: MigrationPlan; workspacePath?: string };
  try { body = JSON.parse((await readBody(req)).toString('utf8')); }
  catch (err) { json(res, 400, { error: String(err) }); return; }
  if (!body.plan) { json(res, 400, { error: 'Missing: plan' }); return; }

  startSse(res, req);
  const onUpdate: SendUpdate = (u: any) =>
    sseEvent(res, u.type, { type: u.type, content: u.content, ...(u.data ? { data: u.data } : {}) });

  try {
    const result = await runTestingAgent(body.plan, body.workspacePath ?? process.cwd(), onUpdate);
    sseEvent(res, 'result', { type: 'result', data: result });
  } catch (err) {
    sseEvent(res, 'error', { type: 'error', content: String(err) });
  }
  sseEvent(res, 'stream_end', { type: 'stream_end' });
  res.end();
}

// ── Router ────────────────────────────────────────────────────────────────────

const server = http.createServer(async (req, res) => {
  if (req.method === 'OPTIONS') { cors(res); res.writeHead(204); res.end(); return; }

  const urlObj = new URL(req.url ?? '/', `http://${req.headers.host ?? 'localhost'}`);
  const segments = urlObj.pathname.split('/').filter(Boolean);

  // Request log — printed to stdout so docker logs captures every incoming call.
  console.log(`[${new Date().toISOString()}] ${req.method} ${urlObj.pathname}`);

  // Health — no auth required
  if (req.method === 'GET' && segments[0] === 'health') { handleHealth(res); return; }

  // All other endpoints require auth
  if (!requireApiKey(req, res)) return;

  // POST /upload, DELETE /upload/:id
  if (segments[0] === 'upload') {
    if (req.method === 'POST' && !segments[1]) { await handleUpload(req, res); return; }
    if (req.method === 'DELETE' && segments[1]) { handleDeleteUpload(req, res, segments[1]); return; }
  }

  // /jobs/* routes
  if (segments[0] === 'jobs') {
    if (!segments[1]) {
      if (req.method === 'POST') { await handleCreateJob(req, res); return; }
    } else {
      const jobId = segments[1];
      if (!segments[2]) {
        if (req.method === 'GET')    { handleJobStatus(req, res, jobId); return; }
        if (req.method === 'DELETE') { handleDeleteJob(req, res, jobId); return; }
      } else if (segments[2] === 'stream' && req.method === 'GET') {
        await handleJobStream(req, res, jobId, urlObj); return;
      } else if (segments[2] === 'files' && req.method === 'GET') {
        if (!segments[3]) { handleJobFiles(req, res, jobId); return; }
        const filePath = segments.slice(3).join('/');
        handleJobFile(req, res, jobId, filePath); return;
      }
    }
  }

  // Stage endpoints — mock variants must precede their bare counterparts so the more-specific path wins.
  if (req.method === 'POST' && segments[0] === 'migrate') { await handleMigrate(req, res); return; }
  if (req.method === 'POST' && segments[0] === 'plan')    { await handlePlan(req, res); return; }
  if (req.method === 'POST' && segments[0] === 'chat')    { await handleChat(req, res); return; }
  if (req.method === 'POST' && segments[0] === 'code'  && segments[1] === 'mock') { await handleCodeMock(req, res); return; }
  if (req.method === 'POST' && segments[0] === 'build' && segments[1] === 'mock') { await handleBuildMock(req, res); return; }
  if (req.method === 'POST' && segments[0] === 'test'  && segments[1] === 'mock') { await handleTestMock(req, res); return; }
  if (req.method === 'POST' && segments[0] === 'code')    { await handleCode(req, res); return; }
  if (req.method === 'POST' && segments[0] === 'build')   { await handleBuild(req, res); return; }
  if (req.method === 'POST' && segments[0] === 'test')    { await handleTest(req, res); return; }

  json(res, 404, { error: 'Not found' });
});

server.listen(PORT, HOST, () => {
  console.log(`[Construct backend] listening on http://${HOST}:${PORT}`);
  if (!API_KEY) console.warn('[Construct backend] Auth is DISABLED — set SERVER_API_KEY to secure the server');
});

server.on('error', (err: NodeJS.ErrnoException) => {
  if (err.code === 'EADDRINUSE') {
    console.error(`[Construct backend] Port ${PORT} already in use`);
  } else {
    console.error(`[Construct backend] Server error:`, err);
  }
  process.exit(1);
});
