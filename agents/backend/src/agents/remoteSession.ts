import * as crypto from 'crypto';
import * as http from 'http';

// Tool names the server may RPC into the client. The client must implement
// each one against its local filesystem / shell.
export type RemoteToolName =
  | 'read_file'
  | 'list_directory'
  | 'search_files'
  | 'get_file_tree'
  | 'run_command';

export const DEFAULT_TOOL_TIMEOUT_MS = parseInt(process.env.REMOTE_TOOL_TIMEOUT_MS ?? '60000', 10);
const SESSION_IDLE_TTL_MS = 30 * 60 * 1000;

interface PendingRequest {
  resolve: (result: string) => void;
  reject: (err: Error) => void;
  timer: NodeJS.Timeout;
}

export class RemoteSession {
  readonly id: string;
  readonly token: string;
  readonly writes: Record<string, string> = {};
  readonly readCache = new Map<string, string>();
  allowRunCommand = false;
  lastActivity: number;

  private res: http.ServerResponse;
  private pending = new Map<string, PendingRequest>();
  private aborted = false;
  private abortReason: string | null = null;

  constructor(res: http.ServerResponse) {
    this.id = crypto.randomUUID();
    this.token = crypto.randomBytes(24).toString('base64url');
    this.res = res;
    this.lastActivity = Date.now();
  }

  // Send the bootstrap event so the client knows where to POST tool responses.
  emitSessionEvent(toolResponseUrl: string): void {
    this.res.write(
      `event: session\ndata: ${JSON.stringify({
        sessionId: this.id,
        sessionToken: this.token,
        toolResponseUrl,
      })}\n\n`,
    );
  }

  // Server → client RPC. Emits `event: tool_request` with a fresh requestId
  // and returns a Promise that resolves when the client POSTs back.
  requestTool(name: RemoteToolName, args: Record<string, unknown>, timeoutMs = DEFAULT_TOOL_TIMEOUT_MS): Promise<string> {
    if (this.aborted) {
      return Promise.reject(new Error(`Session aborted: ${this.abortReason ?? 'unknown'}`));
    }

    const requestId = crypto.randomUUID();
    return new Promise<string>((resolve, reject) => {
      const timer = setTimeout(() => {
        if (this.pending.delete(requestId)) {
          reject(new Error(`Remote tool ${name} timed out after ${timeoutMs}ms`));
        }
      }, timeoutMs);
      timer.unref?.();

      this.pending.set(requestId, { resolve, reject, timer });
      try {
        const payload = JSON.stringify({ requestId, name, args });
        console.log(`[TOOL →] session=${this.id} requestId=${requestId} tool=${name} args=${JSON.stringify(args).slice(0, 120)}`);
        this.res.write(`event: tool_request\ndata: ${payload}\n\n`);
      } catch (err) {
        this.pending.delete(requestId);
        clearTimeout(timer);
        reject(err instanceof Error ? err : new Error(String(err)));
      }
    });
  }

  // Called by POST /sessions/:id/tool-response. Returns false if the requestId
  // is unknown (already timed out, or never issued).
  resolveTool(requestId: string, ok: boolean, result?: string, error?: string): boolean {
    const entry = this.pending.get(requestId);
    if (!entry) return false;
    this.pending.delete(requestId);
    clearTimeout(entry.timer);
    this.lastActivity = Date.now();
    if (ok) {
      const preview = (result ?? '').slice(0, 200) + ((result ?? '').length > 200 ? '…' : '');
      console.log(`[TOOL ✓] session=${this.id} requestId=${requestId}  result: ${preview}`);
      entry.resolve(result ?? '');
    } else {
      console.log(`[TOOL ✗] session=${this.id} requestId=${requestId}  error: ${error}`);
      entry.reject(new Error(error ?? 'Remote tool failed'));
    }
    return true;
  }

  abort(reason = 'session aborted'): void {
    if (this.aborted) return;
    this.aborted = true;
    this.abortReason = reason;
    for (const [, entry] of this.pending) {
      clearTimeout(entry.timer);
      entry.reject(new Error(reason));
    }
    this.pending.clear();
  }
}

// Process-wide registry. /plan, /code, /chat register on entry and unregister
// on completion; the POST /sessions/:id/tool-response handler looks up here.
const sessions = new Map<string, RemoteSession>();

export function registerSession(session: RemoteSession): void {
  sessions.set(session.id, session);
}

export function getSession(id: string): RemoteSession | undefined {
  return sessions.get(id);
}

export function unregisterSession(id: string): void {
  sessions.delete(id);
}

setInterval(() => {
  const cutoff = Date.now() - SESSION_IDLE_TTL_MS;
  for (const [id, session] of sessions) {
    if (session.lastActivity < cutoff) {
      session.abort('session idle TTL exceeded');
      sessions.delete(id);
    }
  }
}, 5 * 60 * 1000).unref();
