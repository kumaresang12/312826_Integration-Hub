export interface MigrationFile {
  sourcePath: string;
  targetPath: string;
  description: string;
  action?: 'convert' | 'copy';
  sourceCode?: string;
}

export interface MigrationPlan {
  sourceLanguage: string;
  targetLanguage: string;
  framework?: string;
  deployMode: 'none' | 'build-only' | 'run-locally' | 'deploy';
  buildCommand?: string;
  runCommand?: string;
  files: MigrationFile[];
  steps: string[];
}

export interface GeneratedFile {
  targetPath: string;
  code: string;
}

export interface TestResult {
  passed: boolean;
  errors: string;
}

export interface AgentUpdate {
  type:
    | 'token'
    | 'status'
    | 'thinking'
    | 'plan'
    | 'file_written'
    | 'file_content'  // emitted in remote mode — carries { targetPath, code } for the caller to write locally
    | 'test_result'
    | 'build_output'
    | 'error'
    | 'done'
    | 'chat';
  content: string;
  data?: unknown;
}

export type SendUpdate = (update: AgentUpdate) => void;

// ── Job API ───────────────────────────────────────────────────────────────────

export type JobStatus = 'running' | 'done' | 'error' | 'cancelled';

export interface JobEvent {
  seq: number;
  type: string;
  payload: object;
}

export interface JobResult {
  status: 'success' | 'failure';
  deployed_url: string | null;
  repository_path: string | null;
  summary: string | null;
  error: string | null;
}

export interface StoredJob {
  id: string;
  status: JobStatus;
  events: JobEvent[];
  files: Record<string, string>;
  result: JobResult | null;
  createdAt: number;
  expiresAt: number;
  controller: AbortController;
}

// ── Tool use ─────────────────────────────────────────────────────────────────

// The shape of a tool definition handed to Claude in the API call.
// Claude reads the name + description to decide when to call it,
// and uses input_schema to know what arguments to pass.
export interface ToolDefinition {
  name: string;
  description: string;
  input_schema: {
    type: 'object';
    properties: Record<string, { type: string; description: string }>;
    required: string[];
  };
}

// What Claude sends back when it wants to call a tool.
// id is used to match the result back to the call when you reply.
export interface ToolCall {
  id: string;
  name: string;
  input: Record<string, unknown>;
}

// What you send back to Claude after executing a tool.
// tool_use_id must match the id from the ToolCall so Claude knows which call this answers.
export interface ToolResult {
  tool_use_id: string;
  content: string;
}
