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
exports.runPlanningAgent = runPlanningAgent;
const fs = __importStar(require("fs"));
const path = __importStar(require("path"));
const tools_1 = require("./tools");
const anthropicClient_1 = require("./anthropicClient");
// Planning agent only needs to analyze and write specs — not explore (full tree is pre-provided)
const PLANNING_TOOL_NAMES = new Set(['read_file', 'analyze_file', 'write_file']);
const PLANNING_TOOLS = tools_1.TOOL_DEFINITIONS.filter(t => PLANNING_TOOL_NAMES.has(t.name));
const MAX_TOOL_ROUNDS = 25;
const FORCE_PLAN_ROUND = 20;
const MAX_TOOLS_PER_ROUND = 5;
function cacheLastUserMessage(messages) {
    // Strip cache_control from all existing user message blocks first,
    // then set it only on the last block of the last user message.
    // This prevents accumulating more than the API's 4-block limit.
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
// Directories excluded from the pre-scan file tree sent to the agent.
const PRESCAN_SKIP_DIRS = new Set([
    'node_modules', '.git', '__pycache__', '.pytest_cache',
    'migrated', 'dist', 'build', 'out', '.next', 'coverage',
    '.vscode', '.idea', 'venv', '.venv', 'env',
    'target', '.mvn', '.gradle', 'bin', 'obj',
    'test', 'tests', '__tests__', 'spec', 'specs',
    'bower_components', 'vendor', 'vendors',
    'static', 'assets', 'images', 'fonts', 'icons',
]);
function isTestFile(name) {
    return /Test\.(java|kt|scala)$/i.test(name) ||
        /(Spec|IT)\.(java|kt|scala)$/i.test(name) ||
        /_test\.(py|go|rb)$/i.test(name) ||
        /\.(test|spec)\.(js|ts|jsx|tsx|mjs|cjs)$/i.test(name);
}
function isNoisyFile(name) {
    return /\.min\.(js|css)$/i.test(name) || // minified bundles
        /\.(png|jpg|jpeg|gif|svg|ico|woff|woff2|ttf|eot|mp4|webm|pdf)$/i.test(name) || // binary assets
        /\.(lock|sum)$/.test(name) || // lockfiles
        /^(LICENSE|CHANGELOG|AUTHORS|CONTRIBUTORS)(\..*)?$/i.test(name);
}
// Recursively walk the workspace and return a filtered flat file list — excluding
// build outputs, test dirs, and test files. This is sent to the agent upfront so
// it never needs to call list_directory or search_files itself.
function buildFilteredFileTree(workspaceRoot) {
    const results = [];
    function walk(dir, relPath) {
        let entries;
        try {
            entries = fs.readdirSync(dir, { withFileTypes: true });
        }
        catch {
            return;
        }
        for (const entry of entries) {
            const name = entry.name;
            if (name.startsWith('.'))
                continue;
            const rel = relPath ? `${relPath}/${name}` : name;
            if (entry.isDirectory()) {
                if (PRESCAN_SKIP_DIRS.has(name.toLowerCase()))
                    continue;
                walk(path.join(dir, name), rel);
            }
            else {
                if (!isTestFile(name) && !isNoisyFile(name))
                    results.push(rel);
            }
        }
    }
    walk(workspaceRoot, '');
    return results.join('\n') || '(no source files found)';
}
function buildFilteredFileTreeFromVFS(files) {
    const results = Object.keys(files).filter(p => {
        const parts = p.split('/');
        if (parts.some(part => PRESCAN_SKIP_DIRS.has(part.toLowerCase())))
            return false;
        const name = parts[parts.length - 1];
        return !name.startsWith('.') && !isTestFile(name) && !isNoisyFile(name);
    });
    return results.join('\n') || '(no source files found)';
}
// Detect the source language from the file tree and return a label + count.
function detectLanguage(fileTree) {
    let java = 0, py = 0, cbl = 0, ts = 0, js = 0;
    for (const line of fileTree.split('\n')) {
        const ext = line.slice(line.lastIndexOf('.')).toLowerCase();
        if (ext === '.java')
            java++;
        else if (ext === '.py')
            py++;
        else if (ext === '.cbl' || ext === '.cob' || ext === '.cobol')
            cbl++;
        else if (ext === '.ts' || ext === '.tsx')
            ts++;
        else if (ext === '.js' || ext === '.jsx' || ext === '.mjs')
            js++;
    }
    if (cbl > 0)
        return { lang: 'cobol', label: `COBOL (${cbl} files)` };
    if (java > 0)
        return { lang: 'java', label: `Java (${java} files)` };
    if (py > 0)
        return { lang: 'python', label: `Python (${py} files)` };
    if (ts > 0 || js > 0)
        return { lang: null, label: `JavaScript/TypeScript (${ts + js} files)` };
    return { lang: null, label: 'Unknown' };
}
// Resolve a skills file relative to this compiled file's directory.
function loadSkill(relativePath) {
    const fullPath = path.join(__dirname, 'skills', relativePath);
    return fs.readFileSync(fullPath, 'utf8');
}
function buildSystemPrompt(lang, mode) {
    if (mode === 'greenfield')
        return loadSkill('greenfield-planning.md');
    if (mode === 'brownfield')
        return loadSkill('brownfield-planning.md');
    const planningRules = loadSkill('planning.md');
    if (!lang)
        return planningRules;
    const langRules = loadSkill(`languages/${lang}.md`);
    return `${planningRules}\n\n${langRules}`;
}
function extractJSON(text) {
    // The planning prompt instructs the model to emit the JSON LAST, after all
    // markdown sections.  Use matchAll so we pick up the LAST fenced block
    // rather than an earlier code-example that might also be ```json-fenced.
    // Also accept plain ``` fences in case the model omits the language tag.
    const fencedMatches = [...text.matchAll(/```(?:json)?\s*(\{[\s\S]*?\})\s*```/g)];
    if (fencedMatches.length > 0) {
        return fencedMatches[fencedMatches.length - 1][1];
    }
    // Fall back: walk the text with brace-counting to find the last top-level
    // JSON object.  The greedy /\{[\s\S]*\}/ regex previously used here would
    // grab from the FIRST { in the markdown prose (e.g. "{app.py, config.py}")
    // all the way to the last } — producing a string that is not valid JSON.
    let lastStart = -1;
    let lastEnd = -1;
    let depth = 0;
    let inString = false;
    let currentStart = -1;
    for (let i = 0; i < text.length; i++) {
        const ch = text[i];
        if (inString) {
            if (ch === '\\') {
                i++;
            } // skip escaped character
            else if (ch === '"') {
                inString = false;
            }
            continue;
        }
        if (ch === '"') {
            inString = true;
        }
        else if (ch === '{') {
            if (depth === 0) {
                currentStart = i;
            }
            depth++;
        }
        else if (ch === '}') {
            depth--;
            if (depth === 0 && currentStart !== -1) {
                lastStart = currentStart;
                lastEnd = i;
                currentStart = -1;
            }
        }
    }
    if (lastStart !== -1) {
        return text.slice(lastStart, lastEnd + 1);
    }
    throw new Error('Planning agent returned no JSON object. Raw response:\n' + text);
}
async function runPlanningAgent(userPrompt, workspaceRoot, onUpdate, signal, files, extraContext, mode = 'migration') {
    const client = (0, anthropicClient_1.createAnthropicClient)();
    const vfs = files ? (0, tools_1.createVirtualFS)(files) : undefined;
    // Build a full filtered file tree — test dirs, build output, and hidden dirs are
    // excluded. The agent receives this as its starting context so it never needs to
    // call list_directory or search_files itself.
    let lang = null;
    let firstMessage;
    if (mode === 'greenfield') {
        onUpdate({ type: 'thinking', content: 'Designing project architecture' });
        firstMessage = [
            'This is a greenfield project — no existing source code. Design and build the project from scratch.',
            ...(extraContext ? ['', '## Additional specification / supporting documents', extraContext] : []),
            '',
            `User request: ${userPrompt}`,
        ].join('\n');
    }
    else {
        // migration and brownfield both scan the existing file tree
        onUpdate({ type: 'thinking', content: 'Scanning repository structure' });
        const fileTree = vfs
            ? buildFilteredFileTreeFromVFS(files)
            : buildFilteredFileTree(workspaceRoot);
        const { lang: detectedLang, label: langLabel } = detectLanguage(fileTree);
        lang = detectedLang;
        onUpdate({ type: 'thinking', content: mode === 'brownfield' ? `Detected ${langLabel} — planning changes` : `Detected ${langLabel} — building migration plan` });
        firstMessage = [
            'Complete source file list (test directories and build output already excluded):',
            fileTree,
            '',
            `Detected source language: ${langLabel}`,
            '',
            'IMPORTANT: The full file list above is everything available. Do NOT call search_files or list_directory — all paths are already visible. Only call analyze_file on key architectural files, then write the four spec files.',
            ...(extraContext ? ['', '## Additional specification / supporting documents', extraContext] : []),
            '',
            `User request: ${userPrompt}`,
        ].join('\n');
    }
    const systemPrompt = buildSystemPrompt(lang, mode);
    const messages = [
        { role: 'user', content: firstMessage },
    ];
    // Accumulates the model's final plan text across continuation turns.
    // Reset whenever a tool_use round happens (that text is exploration reasoning,
    // not the plan itself).  Appended for both 'end_turn' and 'max_tokens' turns
    // so a response that spans multiple continuation calls is reconstructed whole.
    let finalTextBuffer = '';
    for (let round = 0; round < MAX_TOOL_ROUNDS; round++) {
        cacheLastUserMessage(messages);
        const response = await client.messages.create({
            model: 'claude-sonnet-4-6',
            max_tokens: 8192,
            temperature: 0,
            system: [{ type: 'text', text: systemPrompt, cache_control: { type: 'ephemeral' } }],
            tools: PLANNING_TOOLS,
            messages,
        }, { signal });
        // Snapshot content immediately — prevents any SDK mutation from causing a
        // mismatch between what we push into message history and what we filter for
        // tool_use blocks (which would silently drop tool calls and produce a 400).
        const content = JSON.parse(JSON.stringify(response.content));
        messages.push({ role: 'assistant', content });
        const toolUseBlocks = content.filter((b) => b.type === 'tool_use');
        // If max_tokens fired while the model was mid-tool-call, the block input may
        // be truncated. Provide stub results instead of trying to execute broken JSON.
        if (response.stop_reason === 'max_tokens' && toolUseBlocks.length > 0) {
            onUpdate({ type: 'thinking', content: 'Creating migration plan' });
            const stubResults = toolUseBlocks.map(b => ({
                type: 'tool_result',
                tool_use_id: b.id,
                content: 'Truncated: response hit max_tokens. Please continue.',
            }));
            messages.push({ role: 'user', content: [...stubResults, { type: 'text', text: 'Continue.' }] });
            continue;
        }
        if (toolUseBlocks.length > 0) {
            // Still in exploration — reset the buffer (intermediate reasoning, not the plan)
            finalTextBuffer = '';
            const toolResults = [];
            for (let i = 0; i < toolUseBlocks.length; i++) {
                const block = toolUseBlocks[i];
                if (i >= MAX_TOOLS_PER_ROUND) {
                    toolResults.push({
                        type: 'tool_result',
                        tool_use_id: block.id,
                        content: 'Skipped: too many tool calls in one round, max 5 allowed',
                    });
                    continue;
                }
                const input = block.input;
                const filePath = String(input['path'] ?? '');
                const fileName = filePath.split('/').pop() ?? filePath;
                const label = block.name === 'analyze_file' ? `Analyzing ${fileName}` :
                    block.name === 'read_file' ? `Reading ${fileName}` :
                        block.name === 'write_file' ? `Writing spec: ${fileName}` :
                            'Planning…';
                onUpdate({ type: 'thinking', content: label });
                let result;
                try {
                    result = await (0, tools_1.executeTool)({ id: block.id, name: block.name, input }, workspaceRoot, vfs);
                }
                catch (err) {
                    result = `Error: ${String(err)}`;
                }
                toolResults.push({ type: 'tool_result', tool_use_id: block.id, content: result });
            }
            if (round >= FORCE_PLAN_ROUND) {
                messages.push({
                    role: 'user',
                    content: [
                        ...toolResults,
                        {
                            type: 'text',
                            text: 'IMPORTANT: You are running out of exploration rounds. Stop exploring now. Write the spec files using write_file and immediately output the final migration plan JSON. Do not call any more read or search tools.',
                        },
                    ],
                });
            }
            else {
                messages.push({ role: 'user', content: toolResults });
            }
            continue;
        }
        // No tool calls — model is writing the final plan text
        onUpdate({ type: 'thinking', content: 'Generating migration plan' });
        for (const b of content) {
            if (b.type === 'text') {
                finalTextBuffer += b.text;
            }
        }
        if (response.stop_reason === 'end_turn') {
            if (!finalTextBuffer) {
                throw new Error('Planning agent finished without returning a text response.');
            }
            const json = extractJSON(finalTextBuffer);
            const plan = JSON.parse(json);
            plan.deployMode = plan.deployMode ?? 'none';
            plan.files = plan.files ?? [];
            plan.steps = plan.steps ?? [];
            return { plan, markdown: finalTextBuffer, specFiles: vfs?.writes };
        }
        if (response.stop_reason === 'max_tokens') {
            // Response was cut off mid-text — ask the model to resume where it stopped.
            onUpdate({ type: 'thinking', content: 'Creating migration plan' });
            messages.push({
                role: 'user',
                content: [{ type: 'text', text: 'Continue.' }],
            });
            continue;
        }
        // Unexpected stop reason — try to extract plan from whatever text we have
        if (!finalTextBuffer) {
            throw new Error('Planning agent finished without returning a text response.');
        }
        const json = extractJSON(finalTextBuffer);
        const plan = JSON.parse(json);
        plan.deployMode = plan.deployMode ?? 'none';
        plan.files = plan.files ?? [];
        plan.steps = plan.steps ?? [];
        return { plan, markdown: finalTextBuffer, specFiles: vfs?.writes };
    }
    throw new Error(`Planning agent exceeded ${MAX_TOOL_ROUNDS} tool call rounds without producing a plan.`);
}
