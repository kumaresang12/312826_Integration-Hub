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
exports.extractGitHubUrl = extractGitHubUrl;
exports.cloneGitHubRepo = cloneGitHubRepo;
exports.classifyIntent = classifyIntent;
exports.runConversationAgent = runConversationAgent;
const path = __importStar(require("path"));
const child_process_1 = require("child_process");
const util_1 = require("util");
const tools_1 = require("./tools");
const anthropicClient_1 = require("./anthropicClient");
const execFileAsync = (0, util_1.promisify)(child_process_1.execFile);
const GITHUB_URL_RE = /https:\/\/github\.com\/[\w.-]+\/[\w.-]+(?:\.git)?/i;
function extractGitHubUrl(prompt) {
    const match = prompt.match(GITHUB_URL_RE);
    return match ? match[0].replace(/\.git$/, '') : null;
}
async function cloneGitHubRepo(url, workspaceRoot, onUpdate) {
    const repoName = url.split('/').pop() ?? 'repo';
    const cloneDest = path.join(workspaceRoot, repoName);
    onUpdate({ type: 'thinking', content: `Cloning repo...` });
    await execFileAsync('git', ['clone', url, cloneDest]);
    onUpdate({ type: 'thinking', content: `Clone complete` });
    return cloneDest;
}
const MAX_CONV_ROUNDS = 5;
const CONV_TOOL_NAMES = new Set(['read_file', 'list_directory', 'search_files']);
const CONV_TOOLS = tools_1.TOOL_DEFINITIONS.filter(t => CONV_TOOL_NAMES.has(t.name));
const SYSTEM_PROMPT = `You are a helpful assistant embedded in Construct, an AI-powered tool that migrates codebases between programming languages and frameworks. Answer questions about the project, the tool's capabilities, or general software topics concisely and accurately. Do not produce migration plans or generated code — just answer conversationally.`;
const CLASSIFIER_SYSTEM = `Classify the user message as "migration" or "conversation".

"migration" — a direct command to migrate, convert, port, or transform code to a target. Must be imperative, not a question.
"conversation" — everything else: questions, hypotheticals, greetings, requests for information or opinion.

When in doubt, classify as "conversation".
Reply ONLY with JSON: {"intent":"migration","confidence":0.95}`;
async function classifyIntent(userPrompt, history = []) {
    const client = (0, anthropicClient_1.createAnthropicClient)();
    const response = await client.messages.create({
        model: 'claude-sonnet-4-6',
        max_tokens: 64,
        temperature: 0,
        system: CLASSIFIER_SYSTEM,
        messages: [...history.slice(-6), { role: 'user', content: userPrompt }],
    });
    const text = response.content.find((b) => b.type === 'text')?.text ?? '';
    console.log('[Construct] classifyIntent raw response:', text);
    try {
        const parsed = JSON.parse(text);
        const result = {
            intent: (parsed.intent === 'migration' ? 'migration' : 'conversation'),
            confidence: typeof parsed.confidence === 'number' ? parsed.confidence : 0.5,
        };
        console.log('[Construct] classifyIntent result:', result);
        return result;
    }
    catch {
        console.log('[Construct] classifyIntent JSON parse failed — falling back to conversation');
        return { intent: 'conversation', confidence: 0.5 };
    }
}
async function runConversationAgent(userPrompt, workspaceRoot, onUpdate, history = [], signal, cloneInfo) {
    const client = (0, anthropicClient_1.createAnthropicClient)();
    const hasWorkspace = !!workspaceRoot;
    let projectContext = '';
    if (hasWorkspace) {
        let fileTree = '';
        try {
            fileTree = await (0, tools_1.executeTool)({ id: 'conv-scan', name: 'list_directory', input: { path: '.' } }, workspaceRoot);
        }
        catch { }
        const MIN_README_LENGTH = 100;
        let readme = '';
        for (const name of ['README.md', 'readme.md', 'Readme.md']) {
            try {
                readme = await (0, tools_1.executeTool)({ id: 'conv-readme', name: 'read_file', input: { path: name } }, workspaceRoot);
                if (readme.length >= MIN_README_LENGTH)
                    break;
            }
            catch { }
        }
        let packageJson = '';
        if (readme.length < MIN_README_LENGTH) {
            try {
                packageJson = await (0, tools_1.executeTool)({ id: 'conv-pkg', name: 'read_file', input: { path: 'package.json' } }, workspaceRoot);
            }
            catch { }
        }
        let migrationPlan = '';
        try {
            migrationPlan = await (0, tools_1.executeTool)({ id: 'conv-plan', name: 'read_file', input: { path: 'migrated/MIGRATION_PLAN.md' } }, workspaceRoot);
        }
        catch { }
        let migrationLog = '';
        try {
            migrationLog = await (0, tools_1.executeTool)({ id: 'conv-log', name: 'read_file', input: { path: 'migrated/.construct-migration-log.md' } }, workspaceRoot);
        }
        catch { }
        projectContext = [
            readme && `README:\n${readme}`,
            packageJson && `package.json:\n${packageJson}`,
            fileTree && `File tree:\n${fileTree}`,
            migrationPlan && `Migration plan:\n${migrationPlan}`,
            migrationLog && `Migration log:\n${migrationLog}`,
        ].filter(Boolean).join('\n\n');
    }
    const cloneNote = cloneInfo
        ? `[System note: The repository at ${cloneInfo.url} was already cloned to ${cloneInfo.clonedPath}. Do NOT tell the user to clone it manually.]`
        : '';
    const noWorkspaceNote = hasWorkspace
        ? ''
        : `[System note: No project is open. You have no access to any files. Answer the user's question generically. Do not claim to see, read, or infer anything about a project — there is no project context available.]`;
    const userContent = [cloneNote, noWorkspaceNote, projectContext && `Project context:\n${projectContext}`, `User: ${userPrompt}`]
        .filter(Boolean).join('\n\n');
    const messages = [
        ...history,
        { role: 'user', content: [{ type: 'text', text: userContent, cache_control: { type: 'ephemeral' } }] },
    ];
    for (let round = 0; round < MAX_CONV_ROUNDS; round++) {
        const response = await client.messages.create({
            model: 'claude-sonnet-4-6',
            max_tokens: 2048,
            temperature: 0,
            system: [{ type: 'text', text: SYSTEM_PROMPT, cache_control: { type: 'ephemeral' } }],
            tools: CONV_TOOLS,
            messages,
        }, { signal });
        messages.push({ role: 'assistant', content: response.content });
        if (response.stop_reason === 'tool_use') {
            const toolResults = [];
            for (const block of response.content) {
                if (block.type !== 'tool_use')
                    continue;
                const input = block.input;
                const label = block.name === 'read_file' ? `Reading ${input['path'] ?? ''}` :
                    block.name === 'list_directory' ? `Exploring ${input['path'] ?? ''}` :
                        block.name === 'search_files' ? `Searching for ${input['pattern'] ?? ''}` :
                            'Working…';
                onUpdate({ type: 'thinking', content: label });
                let result;
                if (!hasWorkspace) {
                    result = 'Error: no workspace is open. There are no project files to read. Answer the user generically.';
                }
                else {
                    try {
                        result = await (0, tools_1.executeTool)({ id: block.id, name: block.name, input }, workspaceRoot);
                    }
                    catch (err) {
                        result = `Error: ${String(err)}`;
                    }
                }
                toolResults.push({ type: 'tool_result', tool_use_id: block.id, content: result });
            }
            messages.push({ role: 'user', content: toolResults });
            continue;
        }
        const text = response.content
            .filter((b) => b.type === 'text')
            .map(b => b.text).join('');
        onUpdate({ type: 'token', content: text });
        onUpdate({ type: 'chat', content: '' });
        return text;
    }
    const fallback = '';
    onUpdate({ type: 'token', content: fallback });
    onUpdate({ type: 'chat', content: '' });
    return fallback;
}
