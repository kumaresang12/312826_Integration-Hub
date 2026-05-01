import * as fs from 'fs';
import * as path from 'path';
import Anthropic from '@anthropic-ai/sdk';
import { spawn } from 'child_process';
import { MigrationPlan, SendUpdate, ToolCall } from '../types';
import { TOOL_DEFINITIONS, executeTool } from './tools';
import { createAnthropicClient, LITELLM_MODEL } from './anthropicClient';

const BUILDER_TOOLS = TOOL_DEFINITIONS.filter((t) =>
  ['read_file', 'list_directory', 'write_file', 'run_command'].includes(t.name)
);

const MAX_ROUNDS = 25;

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

// Run a shell command, stream each meaningful line to the UI immediately via onLine,
// accumulate into allBuildLines for error context, and return the full output to Claude.
function runCommandStreaming(
  cmd: string,
  cwd: string,
  allBuildLines: string[],
  onLine?: (line: string) => void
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
          allBuildLines.push(line);
          onLine?.(line);
        });
    };

    proc.stdout.on('data', relay);
    proc.stderr.on('data', relay);
    proc.on('close', (code) => resolve(kept.join('\n') || `exit code ${code}`));
    proc.on('error', (err) => resolve(`Error: ${err.message}`));
  });
}

export async function runBuilderAgent(
  plan: MigrationPlan,
  workspaceRoot: string,
  onUpdate: SendUpdate
): Promise<void> {
  onUpdate({ type: 'status', content: '⚠️ Make sure Docker Desktop is running before this step.' });

  const client = createAnthropicClient();

  const systemPrompt = loadSkill('building.md');

  // Load the spec files written by the planning agent, if they exist.
  const specsDir = path.join(workspaceRoot, 'migrated', 'specs');
  let infraSpec = '';
  let deploymentSpec = '';
  try { infraSpec = fs.readFileSync(path.join(specsDir, 'infra-spec.md'), 'utf8'); } catch { }
  try { deploymentSpec = fs.readFileSync(path.join(specsDir, 'deployment-spec.md'), 'utf8'); } catch { }

  const msgParts: string[] = [
    `Target language: ${plan.targetLanguage}${plan.framework ? ' + ' + plan.framework : ''}`,
    `Deploy mode: ${plan.deployMode}`,
    `Workspace root: ${workspaceRoot}`,
    '',
  ];
  if (infraSpec) {
    msgParts.push('## Infrastructure Spec (from planning agent — follow this exactly)');
    msgParts.push(infraSpec);
    msgParts.push('');
  }
  if (deploymentSpec) {
    msgParts.push('## Deployment Spec (from planning agent — follow this exactly)');
    msgParts.push(deploymentSpec);
    msgParts.push('');
  }
  msgParts.push('The migrated files have been written to disk. Build and start the application now.');
  const userMessage = msgParts.join('\n');

  const messages: Anthropic.MessageParam[] = [
    { role: 'user', content: userMessage },
  ];

  // Accumulate all build command output across rounds so we can render it as a
  // single collapsible block in the chat UI once the build phase completes.
  const allBuildLines: string[] = [];
  let buildSucceeded = false;

  try {
    for (let round = 0; round < MAX_ROUNDS; round++) {
      const response = await client.messages.create({
        model: LITELLM_MODEL,
        max_tokens: 4096,
        system: systemPrompt,
        tools: BUILDER_TOOLS as Anthropic.Tool[],
        messages,
      });

      messages.push({ role: 'assistant', content: response.content });

      // Check for tool_use blocks in the content directly rather than relying on
      // stop_reason alone. When stop_reason is 'max_tokens', the response can still
      // contain tool_use blocks — if we skip processing them, the next API call
      // will fail with "tool_use ids found without tool_result blocks".
      const toolUseBlocks = response.content.filter(
        (b): b is Anthropic.ToolUseBlock => b.type === 'tool_use'
      );

      if (toolUseBlocks.length === 0) {
        // No tool calls — agent is done
        buildSucceeded = true;
        return;
      }

      const toolResults: Anthropic.ToolResultBlockParam[] = [];

      for (const block of toolUseBlocks) {
        let result: string;

        if (block.name === 'run_command') {
          const cmd = (block.input as Record<string, unknown>)['command'] as string;
          onUpdate({ type: 'thinking', content: `$ ${cmd}` });
          result = await runCommandStreaming(cmd, workspaceRoot, allBuildLines, (line) => {
            onUpdate({ type: 'build_line' as any, content: line } as any);
          });
        } else {
          const input = block.input as Record<string, unknown> ?? {};
          if (block.name === 'write_file') {
            onUpdate({ type: 'build_line' as any, content: `Writing: ${input['path'] ?? ''}` } as any);
          }
          const call: ToolCall = { id: block.id, name: block.name, input };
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

    throw new Error(`Builder agent exceeded ${MAX_ROUNDS} rounds without completing.`);
  } finally {
    // Emit the full build output as a single collapsible block regardless of
    // whether the build succeeded or failed, so the caller's buildOnUpdate
    // wrapper captures it and the webview can render a <details> section.
    if (allBuildLines.length > 0) {
      onUpdate({
        type: 'build_output' as any,
        content: '',
        data: {
          lines: allBuildLines,
          succeeded: buildSucceeded,
        },
      } as any);
    }
  }
}
