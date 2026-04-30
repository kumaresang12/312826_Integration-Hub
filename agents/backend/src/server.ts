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
import { SendUpdate, MigrationPlan, MigrationFile, StoredJob, JobResult } from './types';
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
      uploads.delete(src.zip_path); // consume upload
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
      uploads.delete(src.zip_path);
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

// ── POST /plan ────────────────────────────────────────────────────────────────

async function handlePlan(req: http.IncomingMessage, res: http.ServerResponse): Promise<void> {
  let body: { prompt?: string; workspacePath?: string; files?: Record<string, string> };
  try { body = JSON.parse((await readBody(req)).toString('utf8')); }
  catch (err) { json(res, 400, { error: String(err) }); return; }
  if (!body.prompt) { json(res, 400, { error: 'Missing: prompt' }); return; }

  const fileCount = body.files ? Object.keys(body.files).length : 0;
  console.log(`[/plan] prompt="${body.prompt}" files=${fileCount} workspacePath=${body.workspacePath ?? '(cwd)'}`);

  const ac = startSse(res, req);
  const onUpdate: SendUpdate = (u: any) => {
    console.log(`[/plan] event=${u.type}${u.content ? ` content="${u.content}"` : ''}`);
    sseEvent(res, u.type, { type: u.type, content: u.content, ...(u.data ? { data: u.data } : {}) });
  };

  try {
    const result = await runPlanningAgent(body.prompt, body.workspacePath ?? process.cwd(), onUpdate, ac.signal, body.files);
    console.log(`[/plan] done — sourceLanguage=${result?.plan?.sourceLanguage} targetLanguage=${result?.plan?.targetLanguage} files=${result?.plan?.files?.length ?? 0}`);
    sseEvent(res, 'result', { type: 'result', data: result });
  } catch (err) {
    console.error(`[/plan] error:`, err);
    sseEvent(res, 'error', { type: 'error', content: String(err) });
  }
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
      const reply = await runConversationAgent(body.prompt, body.workspacePath ?? process.cwd(), onUpdate, [], ac.signal);
      sseEvent(res, 'result', { type: 'result', data: { intent: 'conversation', reply } });
    }
  } catch (err) {
    sseEvent(res, 'error', { type: 'error', content: String(err) });
  }
  sseEvent(res, 'stream_end', { type: 'stream_end' });
  res.end();
}

// ── POST /convert ─────────────────────────────────────────────────────────────

async function handleConvert(req: http.IncomingMessage, res: http.ServerResponse): Promise<void> {
  let body: { plan?: MigrationPlan; file?: MigrationFile; workspacePath?: string; files?: Record<string, string> };
  try { body = JSON.parse((await readBody(req)).toString('utf8')); }
  catch (err) { json(res, 400, { error: String(err) }); return; }
  if (!body.plan || !body.file) { json(res, 400, { error: 'Missing: plan, file' }); return; }

  const ac = startSse(res, req);
  const onUpdate: SendUpdate = (u: any) =>
    sseEvent(res, u.type, { type: u.type, content: u.content, ...(u.data ? { data: u.data } : {}) });

  try {
    const generated = await runCodingAgentForFile(body.plan, body.file, body.workspacePath ?? process.cwd(), onUpdate, undefined, ac.signal, body.files);
    sseEvent(res, 'result', { type: 'result', data: generated });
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

  // Health — no auth required
  if (req.method === 'GET' && segments[0] === 'health') { handleHealth(res); return; }

  // All other endpoints require auth
  if (!requireApiKey(req, res)) return;

  // POST /upload
  if (req.method === 'POST' && segments[0] === 'upload') { await handleUpload(req, res); return; }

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

  // Legacy endpoints
  if (req.method === 'POST' && segments[0] === 'migrate') { await handleMigrate(req, res); return; }
  if (req.method === 'POST' && segments[0] === 'plan')    { await handlePlan(req, res); return; }
  if (req.method === 'POST' && segments[0] === 'chat')    { await handleChat(req, res); return; }
  if (req.method === 'POST' && segments[0] === 'convert') { await handleConvert(req, res); return; }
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
