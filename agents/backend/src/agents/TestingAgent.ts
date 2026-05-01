import * as fs from 'fs';
import * as path from 'path';
import Anthropic from '@anthropic-ai/sdk';
import { spawn } from 'child_process';
import { MigrationPlan, TestResult, SendUpdate, ToolCall } from '../types';
import { TOOL_DEFINITIONS, executeTool } from './tools';
import { createAnthropicClient, LITELLM_MODEL } from './anthropicClient';

const TESTER_TOOLS = TOOL_DEFINITIONS.filter((t) =>
  ['read_file', 'list_directory', 'write_file', 'run_command'].includes(t.name)
);

const MAX_ROUNDS = 20;

function loadSkill(relativePath: string): string {
  const fullPath = path.join(__dirname, 'skills', relativePath);
  return fs.readFileSync(fullPath, 'utf8');
}

// Docker layer download/extraction progress lines — sha256 hashes with byte counts.
// These are pure noise: useless to the user in the UI and wasteful as tool_result
// tokens sent back to Claude. Everything else (build steps, warnings, errors) is kept.
function isDockerProgressNoise(line: string): boolean {
  return /^#\d+ sha256:[a-f0-9]/.test(line) ||
         /^#\d+ extracting sha256:[a-f0-9]/i.test(line);
}

function runCommandStreaming(
  cmd: string,
  cwd: string,
  onUpdate: SendUpdate
): Promise<string> {
  return new Promise((resolve) => {
    const proc = spawn(cmd, { cwd, shell: true });
    const kept: string[] = [];

    const relay = (d: Buffer) => {
      d.toString()
        .split('\n')
        .filter(Boolean)
        .forEach((line) => {
          if (isDockerProgressNoise(line)) return;
          kept.push(line);
          onUpdate({ type: 'test_line' as any, content: line } as any);
        });
    };

    proc.stdout.on('data', relay);
    proc.stderr.on('data', relay);
    proc.on('close', (code) => {
      const output = kept.join('\n');
      // Always append exit code when non-zero so the model knows the command failed.
      if (code !== null && code !== 0) {
        resolve(output ? `${output}\n[exit code: ${code}]` : `exit code ${code}`);
      } else {
        resolve(output || `exit code ${code}`);
      }
    });
    proc.on('error', (err) => resolve(`Error: ${err.message}`));
  });
}

function parseResult(text: string): TestResult {
  const resultMatch = text.match(/RESULT:\s*(PASSED|FAILED)/i);
  const reasonMatch = text.match(/REASON:\s*(.+)/i);

  if (!resultMatch) {
    // Agent finished without the structured marker — treat as pass if no obvious failure
    const hasError = /error|failed|exception/i.test(text);
    return { passed: !hasError, errors: hasError ? text : '' };
  }

  const passed = resultMatch[1].toUpperCase() === 'PASSED';
  return {
    passed,
    errors: passed ? '' : (reasonMatch?.[1] ?? 'Tests failed. See output above.'),
  };
}

// Cross-check the model's parsed verdict against the raw test runner output.
// If the model says "passed" but the actual output contains failure patterns,
// override to failed and return the full test output as the error context so
// the coding agent has everything it needs to fix the problem.
function reconcileResult(
  parsed: TestResult,
  testOutputs: string[],
  failureRe: RegExp
): TestResult {
  if (testOutputs.length === 0) return parsed;

  const combined = testOutputs.join('\n\n');
  const hasFailure = failureRe.test(combined);

  if (hasFailure) {
    // Actual failures detected — always report as failed with full output.
    return { passed: false, errors: combined };
  }

  // No failures in raw output — trust the model's verdict but enrich errors
  // with full output if it was already reporting a failure.
  if (!parsed.passed) {
    return { passed: false, errors: combined };
  }

  return parsed;
}

export async function runTestingAgent(
  plan: MigrationPlan,
  workspaceRoot: string,
  onUpdate: SendUpdate
): Promise<TestResult> {
  const client = createAnthropicClient();

  const systemPrompt = loadSkill('testing.md');

  // Load the test spec written by the planning agent, if it exists.
  const testSpecPath = path.join(workspaceRoot, 'migrated', 'specs', 'test-spec.md');
  let testSpec = '';
  try { testSpec = fs.readFileSync(testSpecPath, 'utf8'); } catch { }

  const msgParts: string[] = [
    `Target language: ${plan.targetLanguage}${plan.framework ? ' + ' + plan.framework : ''}`,
    `Deploy mode: ${plan.deployMode}`,
    `Workspace root: ${workspaceRoot}`,
    '',
  ];
  if (testSpec) {
    msgParts.push('## Test Spec (from planning agent — use these exact test cases)');
    msgParts.push(testSpec);
    msgParts.push('');
  }
  msgParts.push('Verify the migrated application works correctly.');
  const userMessage = msgParts.join('\n');

  const messages: Anthropic.MessageParam[] = [
    { role: 'user', content: userMessage },
  ];

  let finalText = '';
  // Outputs from test runner commands (pytest, jest, etc.) accumulated across rounds.
  // Used to detect failures and provide full error context regardless of what the
  // model writes in its summary text.
  const testCommandOutputs: string[] = [];

  // Patterns that identify a test-runner command (not a docker ps / curl / sleep).
  const TEST_CMD_RE = /pytest|python.*-m\s+pytest|jest|npm\s+test|npx\s+jest|mvn\s+test|gradle.*test/i;
  // Patterns in raw output that indicate at least one test failed.
  const TEST_FAILURE_RE = /\d+\s+failed|\bFAILURES\b|AssertionError|\[exit code:\s*[1-9]/i;

  let testPassed = false;
  try {
    for (let round = 0; round < MAX_ROUNDS; round++) {
      const response = await client.messages.create({
        model: LITELLM_MODEL,
        max_tokens: 4096,
        system: systemPrompt,
        tools: TESTER_TOOLS as Anthropic.Tool[],
        messages,
      });

      messages.push({ role: 'assistant', content: response.content });

      const textBlocks = response.content
        .filter((b): b is Anthropic.TextBlock => b.type === 'text')
        .map((b) => b.text)
        .join('\n');

      if (textBlocks) {
        finalText = textBlocks;
      }

      // Check for tool_use blocks in the content directly rather than relying on
      // stop_reason alone. When stop_reason is 'max_tokens', the response can still
      // contain tool_use blocks — if we skip processing them, the next API call
      // will fail with "tool_use ids found without tool_result blocks".
      const toolUseBlocks = response.content.filter(
        (b): b is Anthropic.ToolUseBlock => b.type === 'tool_use'
      );

      if (toolUseBlocks.length === 0) {
        // No tool calls — agent is done. Reconcile the model's summary against actual
        // test runner output so a hallucinated "RESULT: PASSED" can't slip through.
        const r = reconcileResult(parseResult(finalText), testCommandOutputs, TEST_FAILURE_RE);
        testPassed = r.passed;
        return r;
      }

      const toolResults: Anthropic.ToolResultBlockParam[] = [];

      for (const block of toolUseBlocks) {
        let result: string;

        if (block.name === 'run_command') {
          const cmd = (block.input as Record<string, unknown>)['command'] as string;
          const display = cmd.length > 80 ? cmd.slice(0, 80) + '…' : cmd;
          onUpdate({ type: 'thinking', content: `$ ${display}` });
          result = await runCommandStreaming(cmd, workspaceRoot, onUpdate);

          // Track test-runner outputs so we can validate the model's final verdict.
          if (TEST_CMD_RE.test(cmd)) {
            testCommandOutputs.push(`$ ${cmd}\n${result}`);
          }
        } else {
          const input = (block.input as Record<string, unknown>) ?? {};
          if (block.name === 'write_file') {
            onUpdate({ type: 'test_line' as any, content: `Writing: ${input['path'] ?? ''}` } as any);
          }
          const call: ToolCall = {
            id: block.id,
            name: block.name,
            input,
          };
          result = await executeTool(call, workspaceRoot);
        }

        toolResults.push({
          type: 'tool_result',
          tool_use_id: block.id,
          content: result,
        });
      }

      messages.push({ role: 'user', content: toolResults });
    }

    const r = reconcileResult(parseResult(finalText), testCommandOutputs, TEST_FAILURE_RE);
    testPassed = r.passed;
    return r;
  } finally {
    onUpdate({ type: 'test_output' as any, content: '', data: { passed: testPassed } } as any);
  }
}
