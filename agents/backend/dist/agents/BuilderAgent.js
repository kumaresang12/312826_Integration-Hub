"use strict";
var __createBinding = (this && this.__createBinding) || (Object.create ? (function(o, m, k, k2) {
    if (k2 === undefined) k2 = k;
    var desc = Object.getOwnPropertyDescriptor(m, k);
    if (!desc || ("get" in desc ? !m.__esModule : desc.writable || desc.configurable)) {
      desc = { enumerable: true, get: function() { return m[k]; } };
    }
    Object.defineProperty(o, k2, desc);
}) : (function(o, m, k, k2) {
    if (k2 === undefined) k2 = k;
    o[k2] = m[k];
}));
var __setModuleDefault = (this && this.__setModuleDefault) || (Object.create ? (function(o, v) {
    Object.defineProperty(o, "default", { enumerable: true, value: v });
}) : function(o, v) {
    o["default"] = v;
});
var __importStar = (this && this.__importStar) || (function () {
    var ownKeys = function(o) {
        ownKeys = Object.getOwnPropertyNames || function (o) {
            var ar = [];
            for (var k in o) if (Object.prototype.hasOwnProperty.call(o, k)) ar[ar.length] = k;
            return ar;
        };
        return ownKeys(o);
    };
    return function (mod) {
        if (mod && mod.__esModule) return mod;
        var result = {};
        if (mod != null) for (var k = ownKeys(mod), i = 0; i < k.length; i++) if (k[i] !== "default") __createBinding(result, mod, k[i]);
        __setModuleDefault(result, mod);
        return result;
    };
})();
Object.defineProperty(exports, "__esModule", { value: true });
exports.runBuilderAgent = runBuilderAgent;
const fs = __importStar(require("fs"));
const path = __importStar(require("path"));
const child_process_1 = require("child_process");
const tools_1 = require("./tools");
const anthropicClient_1 = require("./anthropicClient");
const BUILDER_TOOLS = tools_1.TOOL_DEFINITIONS.filter((t) => ['read_file', 'list_directory', 'write_file', 'run_command'].includes(t.name));
const MAX_ROUNDS = 25;
function loadSkill(relativePath) {
    const fullPath = path.join(__dirname, 'skills', relativePath);
    return fs.readFileSync(fullPath, 'utf8');
}
// Docker layer download/extraction progress lines — sha256 hashes with byte counts.
// These are pure noise: useless to the user in the UI and wasteful as tool_result
// tokens sent back to Claude. Everything else (build steps, warnings, errors) is kept.
function isDockerProgressNoise(line) {
    return /^#\d+ sha256:[a-f0-9]/.test(line) ||
        /^#\d+ extracting sha256:[a-f0-9]/i.test(line);
}
// Run a shell command, stream each meaningful line to the UI immediately via onLine,
// accumulate into allBuildLines for error context, and return the full output to Claude.
function runCommandStreaming(cmd, cwd, allBuildLines, onLine) {
    return new Promise((resolve) => {
        const proc = (0, child_process_1.spawn)(cmd, { cwd, shell: true });
        const kept = [];
        const relay = (d) => {
            d.toString()
                .split('\n')
                .filter(Boolean)
                .forEach((line) => {
                if (isDockerProgressNoise(line))
                    return;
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
async function runBuilderAgent(plan, workspaceRoot, onUpdate) {
    onUpdate({ type: 'status', content: '⚠️ Make sure Docker Desktop is running before this step.' });
    const client = (0, anthropicClient_1.createAnthropicClient)();
    const systemPrompt = loadSkill('building.md');
    // Load the spec files written by the planning agent, if they exist.
    const specsDir = path.join(workspaceRoot, 'migrated', 'specs');
    let infraSpec = '';
    let deploymentSpec = '';
    try {
        infraSpec = fs.readFileSync(path.join(specsDir, 'infra-spec.md'), 'utf8');
    }
    catch { }
    try {
        deploymentSpec = fs.readFileSync(path.join(specsDir, 'deployment-spec.md'), 'utf8');
    }
    catch { }
    const msgParts = [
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
    const messages = [
        { role: 'user', content: userMessage },
    ];
    // Accumulate all build command output across rounds so we can render it as a
    // single collapsible block in the chat UI once the build phase completes.
    const allBuildLines = [];
    let buildSucceeded = false;
    try {
        for (let round = 0; round < MAX_ROUNDS; round++) {
            const response = await client.messages.create({
                model: 'claude-sonnet-4-6',
                max_tokens: 4096,
                system: systemPrompt,
                tools: BUILDER_TOOLS,
                messages,
            });
            messages.push({ role: 'assistant', content: response.content });
            // Check for tool_use blocks in the content directly rather than relying on
            // stop_reason alone. When stop_reason is 'max_tokens', the response can still
            // contain tool_use blocks — if we skip processing them, the next API call
            // will fail with "tool_use ids found without tool_result blocks".
            const toolUseBlocks = response.content.filter((b) => b.type === 'tool_use');
            if (toolUseBlocks.length === 0) {
                // No tool calls — agent is done
                buildSucceeded = true;
                return;
            }
            const toolResults = [];
            for (const block of toolUseBlocks) {
                let result;
                if (block.name === 'run_command') {
                    const cmd = block.input['command'];
                    onUpdate({ type: 'thinking', content: `$ ${cmd}` });
                    result = await runCommandStreaming(cmd, workspaceRoot, allBuildLines, (line) => {
                        onUpdate({ type: 'build_line', content: line });
                    });
                }
                else {
                    const input = block.input ?? {};
                    if (block.name === 'write_file') {
                        onUpdate({ type: 'build_line', content: `Writing: ${input['path'] ?? ''}` });
                    }
                    const call = { id: block.id, name: block.name, input };
                    result = await (0, tools_1.executeTool)(call, workspaceRoot);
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
    }
    finally {
        // Emit the full build output as a single collapsible block regardless of
        // whether the build succeeded or failed, so the caller's buildOnUpdate
        // wrapper captures it and the webview can render a <details> section.
        if (allBuildLines.length > 0) {
            onUpdate({
                type: 'build_output',
                content: '',
                data: {
                    lines: allBuildLines,
                    succeeded: buildSucceeded,
                },
            });
        }
    }
}
