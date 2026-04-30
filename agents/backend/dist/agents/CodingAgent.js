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
exports.runCodingAgentForFile = runCodingAgentForFile;
const fs = __importStar(require("fs"));
const path = __importStar(require("path"));
const tools_1 = require("./tools");
const anthropicClient_1 = require("./anthropicClient");
// Coding agent can read, search, and write — write_file is intercepted to capture output
const CODING_TOOL_NAMES = new Set(['read_file', 'search_files', 'write_file']);
const CODING_TOOLS = tools_1.TOOL_DEFINITIONS.filter(t => CODING_TOOL_NAMES.has(t.name));
const MAX_TOOL_ROUNDS = 10;
function cacheLastUserMessage(messages) {
    for (const msg of messages) {
        if (msg.role !== 'user' || !Array.isArray(msg.content))
            continue;
        for (const block of msg.content) {
            delete block.cache_control;
        }
    }
    for (let i = messages.length - 1; i >= 0; i--) {
        if (messages[i].role !== 'user')
            continue;
        let content = messages[i].content;
        if (typeof content === 'string') {
            content = [{ type: 'text', text: content }];
            messages[i] = { ...messages[i], content };
        }
        if (Array.isArray(content) && content.length > 0) {
            content[content.length - 1].cache_control = { type: 'ephemeral' };
        }
        break;
    }
}
// Resolve a skills file relative to this compiled file's directory.
// __dirname is dist/ at runtime, so one level up lands at the project root.
function loadSkill(relativePath) {
    const fullPath = path.join(__dirname, 'skills', relativePath);
    return fs.readFileSync(fullPath, 'utf8');
}
// Return the language key for a plan language string, or null if no file exists for it.
function languageKey(lang) {
    const l = lang.toLowerCase();
    if (l.includes('cobol'))
        return 'cobol';
    if (l.includes('java'))
        return 'java';
    if (l.includes('python') || l.includes('fastapi') || l.includes('flask') || l.includes('django'))
        return 'python';
    return null;
}
// Load a language skill file only if one exists for the given language string.
function loadLanguageSkill(lang) {
    const key = languageKey(lang);
    if (!key)
        return null;
    const fullPath = path.join(__dirname, 'skills', 'languages', `${key}.md`);
    if (!fs.existsSync(fullPath))
        return null;
    return fs.readFileSync(fullPath, 'utf8');
}
function buildSystemPrompt(plan) {
    const parts = [
        loadSkill('coding.md'),
        loadSkill('database.md'),
    ];
    const sourceLang = loadLanguageSkill(plan.sourceLanguage);
    if (sourceLang)
        parts.push(sourceLang);
    // Only add target language rules if different from source
    const targetKey = languageKey(plan.targetLanguage);
    const sourceKey = languageKey(plan.sourceLanguage);
    if (targetKey && targetKey !== sourceKey) {
        const targetLang = loadLanguageSkill(plan.targetLanguage);
        if (targetLang)
            parts.push(targetLang);
    }
    return parts.join('\n\n---\n\n');
}
async function runCodingAgentForFile(plan, file, workspaceRoot, onUpdate, priorErrors, signal, files) {
    const client = (0, anthropicClient_1.createAnthropicClient)();
    const vfs = files ? (0, tools_1.createVirtualFS)(files) : undefined;
    const systemPrompt = buildSystemPrompt(plan);
    // Load the code-agent spec written by the planning agent, if it exists.
    let codeSpec = '';
    if (vfs) {
        codeSpec = vfs.files['migrated/specs/code-agent-spec.md'] ?? '';
    }
    else {
        const codeSpecPath = path.join(workspaceRoot, 'migrated', 'specs', 'code-agent-spec.md');
        try {
            codeSpec = fs.readFileSync(codeSpecPath, 'utf8');
        }
        catch { /* spec not yet written */ }
    }
    const taskLine = plan.sourceLanguage === 'greenfield'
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
    }
    else {
        lines.push(`This is a new file with no source — generate the content from scratch.`);
        lines.push(`Call write_file("${file.targetPath}", <generated content>) directly without reading any file first.`);
    }
    if (priorErrors) {
        lines.push('');
        lines.push('## Fix the following errors from the previous attempt:');
        lines.push(priorErrors);
    }
    const messages = [
        { role: 'user', content: lines.join('\n') },
    ];
    const capturedFiles = [];
    for (let round = 0; round < MAX_TOOL_ROUNDS; round++) {
        if (round === 0)
            onUpdate({ type: 'status', content: 'Analyzing dependencies...' });
        if (round === 2 && capturedFiles.length === 0)
            onUpdate({ type: 'status', content: 'Still working...' });
        cacheLastUserMessage(messages);
        const stream = client.messages.stream({
            model: 'claude-sonnet-4-6',
            max_tokens: 16384,
            system: [{ type: 'text', text: systemPrompt, cache_control: { type: 'ephemeral' } }],
            tools: CODING_TOOLS,
            messages,
        }, { signal });
        stream.on('text', (text) => {
            onUpdate({ type: 'token', content: text });
        });
        const response = await stream.finalMessage();
        // Snapshot content before pushing — prevents SDK stream mutations from
        // causing a mismatch between message history and the blocks we process.
        const content = JSON.parse(JSON.stringify(response.content));
        messages.push({ role: 'assistant', content });
        const toolUseBlocks = content.filter((b) => b.type === 'tool_use');
        if (toolUseBlocks.length > 0) {
            const toolResults = [];
            for (const block of toolUseBlocks) {
                if (block.name === 'write_file') {
                    // Intercept write_file — capture the content instead of writing to disk.
                    // The orchestrator handles writing after the user approves the diff.
                    const input = block.input;
                    if (typeof input.content !== 'string') {
                        // Model omitted the content parameter — tell it to retry with actual content.
                        toolResults.push({
                            type: 'tool_result',
                            tool_use_id: block.id,
                            content: 'Error: write_file requires a non-empty "content" parameter with the complete file content. Call write_file again with both "path" and "content" filled in.',
                            is_error: true,
                        });
                    }
                    else {
                        // Dedupe by path — last write of the same path wins (model retries shouldn't double-list)
                        const existing = capturedFiles.findIndex(f => f.targetPath === input.path);
                        const entry = { targetPath: input.path, code: input.content };
                        if (existing >= 0)
                            capturedFiles[existing] = entry;
                        else
                            capturedFiles.push(entry);
                        onUpdate({ type: 'status', content: 'Generating converted code...' });
                        toolResults.push({
                            type: 'tool_result',
                            tool_use_id: block.id,
                            content: 'File captured successfully.',
                        });
                    }
                }
                else {
                    const result = await (0, tools_1.executeTool)({ id: block.id, name: block.name, input: block.input }, workspaceRoot, vfs);
                    toolResults.push({
                        type: 'tool_result',
                        tool_use_id: block.id,
                        content: result,
                    });
                }
            }
            messages.push({ role: 'user', content: toolResults });
            // Return immediately once write_file has been called — don't start another
            // round. Without this the model re-reads files, re-diagnoses the same issue,
            // and calls write_file again in a loop until MAX_TOOL_ROUNDS is exhausted.
            if (capturedFiles.length > 0)
                return capturedFiles;
            continue;
        }
        if (response.stop_reason === 'end_turn') {
            if (capturedFiles.length > 0)
                return capturedFiles;
            throw new Error('Coding agent finished without calling write_file for: ' + file.targetPath);
        }
        if (response.stop_reason === 'max_tokens') {
            // Response cut off mid-text — ask the model to resume.
            messages.push({ role: 'user', content: [{ type: 'text', text: 'Continue.' }] });
            continue;
        }
    }
    if (capturedFiles.length > 0)
        return capturedFiles;
    throw new Error(`Coding agent exceeded ${MAX_TOOL_ROUNDS} tool call rounds for: ${file.targetPath}`);
}
