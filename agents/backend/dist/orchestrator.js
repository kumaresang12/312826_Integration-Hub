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
exports.Orchestrator = void 0;
const path = __importStar(require("path"));
const fs = __importStar(require("fs/promises"));
const child_process_1 = require("child_process");
const util_1 = require("util");
const PlanningAgent_1 = require("./agents/PlanningAgent");
const CodingAgent_1 = require("./agents/CodingAgent");
const BuilderAgent_1 = require("./agents/BuilderAgent");
const TestingAgent_1 = require("./agents/TestingAgent");
const ConversationAgent_1 = require("./agents/ConversationAgent");
const execFileAsync = (0, util_1.promisify)(child_process_1.execFile);
const MIGRATION_BRANCH = 'construct-migration';
async function createMigrationBranch(clonedPath) {
    try {
        await execFileAsync('git', ['show-ref', '--verify', `refs/heads/${MIGRATION_BRANCH}`], { cwd: clonedPath });
        await execFileAsync('git', ['checkout', MIGRATION_BRANCH], { cwd: clonedPath });
    }
    catch {
        await execFileAsync('git', ['checkout', '-b', MIGRATION_BRANCH], { cwd: clonedPath });
    }
}
async function commitAndPush(cwd, commitMsg, shouldPush, onUpdate) {
    await execFileAsync('git', ['add', '-A'], { cwd });
    await execFileAsync('git', ['commit', '-m', commitMsg], { cwd });
    if (shouldPush) {
        await execFileAsync('git', ['push', 'origin', MIGRATION_BRANCH], { cwd });
        onUpdate({ type: 'status', content: `Pushed migrated code to branch \`${MIGRATION_BRANCH}\`.` });
    }
    else {
        onUpdate({ type: 'status', content: 'Changes committed locally — no GitHub token provided so not pushed.' });
    }
}
function parseOwnerRepo(url) {
    const match = url.match(/github\.com[/:]([\w.-]+)\/([\w.-]+?)(?:\.git)?(?:\/?$)/);
    if (!match)
        return null;
    return { owner: match[1], repo: match[2] };
}
async function githubApi(path, token, options = {}) {
    const res = await fetch(`https://api.github.com${path}`, {
        method: options.method ?? 'GET',
        headers: {
            Authorization: `Bearer ${token}`,
            'User-Agent': 'Construct',
            Accept: 'application/vnd.github+json',
            'Content-Type': 'application/json',
        },
        ...(options.body ? { body: JSON.stringify(options.body) } : {}),
    });
    let data;
    try {
        data = await res.json();
    }
    catch {
        data = null;
    }
    return { ok: res.ok, status: res.status, data };
}
async function forkAndSetupBranch(clonedPath, repoUrl, token, onUpdate) {
    const userRes = await githubApi('/user', token);
    if (!userRes.ok)
        throw new Error('Could not verify GitHub identity — check your token has the repo scope');
    const login = userRes.data.login;
    const parts = parseOwnerRepo(repoUrl);
    if (!parts)
        throw new Error('Could not parse repository URL');
    let forkUrl;
    if (parts.owner.toLowerCase() === login.toLowerCase()) {
        forkUrl = repoUrl;
        onUpdate({ type: 'thinking', content: `You own this repo — skipping fork.` });
    }
    else {
        onUpdate({ type: 'thinking', content: `Forking ${parts.owner}/${parts.repo} to your account…` });
        const forkRes = await githubApi(`/repos/${parts.owner}/${parts.repo}/forks`, token, { method: 'POST' });
        if (!forkRes.ok)
            throw new Error(`Fork failed: ${forkRes.data?.message ?? forkRes.status}`);
        forkUrl = `https://github.com/${login}/${parts.repo}.git`;
        onUpdate({ type: 'thinking', content: `Waiting for fork to be ready…` });
        let ready = false;
        for (let i = 0; i < 5; i++) {
            await new Promise(r => setTimeout(r, 3000));
            const check = await githubApi(`/repos/${login}/${parts.repo}`, token);
            if (check.ok) {
                ready = true;
                break;
            }
        }
        if (!ready)
            throw new Error('Fork not ready after 15s — try again in a moment');
        onUpdate({ type: 'thinking', content: `Forked to ${login}/${parts.repo}.` });
    }
    // Point origin at the authenticated fork URL so later pushes work
    const authedUrl = forkUrl.replace(/^https:\/\//, `https://${token}@`);
    await execFileAsync('git', ['remote', 'set-url', 'origin', authedUrl], { cwd: clonedPath });
    await createMigrationBranch(clonedPath);
    onUpdate({ type: 'thinking', content: `Branch \`${MIGRATION_BRANCH}\` created in your fork.` });
    return forkUrl; // clean URL (no token) stored in cloneInfo
}
class MigrationLogger {
    constructor(workspaceRootPath, outputDir, prompt, disabled = false) {
        this.workspaceRootPath = workspaceRootPath;
        this.outputDir = outputDir;
        this.disabled = disabled;
        this.lines = [];
        const ts = new Date().toISOString().replace('T', ' ').slice(0, 16) + ' UTC';
        this.lines.push(`# Migration log — ${ts}`, '', `**Prompt:** ${prompt}`);
    }
    async flush() {
        if (this.disabled)
            return;
        try {
            const logPath = path.join(this.workspaceRootPath, this.outputDir, '.construct-migration-log.md');
            await fs.mkdir(path.dirname(logPath), { recursive: true });
            await fs.writeFile(logPath, this.lines.join('\n'), 'utf8');
        }
        catch { }
    }
    async logPlan(plan) {
        const convertCount = plan.files.filter(f => (f.action ?? 'convert') === 'convert').length;
        const copyCount = plan.files.length - convertCount;
        this.lines.push('', '## Plan', `- **Source:** ${plan.sourceLanguage}`, `- **Target:** ${plan.targetLanguage}${plan.framework ? ' + ' + plan.framework : ''}`, `- **Deploy mode:** ${plan.deployMode}`, `- **Files:** ${convertCount} to convert, ${copyCount} to copy`, '', '## Steps', ...plan.steps.map((s, i) => `${i + 1}. ${s}`), '', '## Files');
        await this.flush();
    }
    async logPlanCancelled() {
        this.lines.push('', '> **Cancelled** — plan rejected.');
        await this.flush();
    }
    async logFileConverted(sourcePath, targetPath) {
        this.lines.push(`- ✅ \`${sourcePath}\` → \`${targetPath}\``);
        await this.flush();
    }
    async logFileSkipped(targetPath) {
        this.lines.push(`- ⏭ \`${targetPath}\` — skipped`);
        await this.flush();
    }
    async logFileCopied(targetPath) {
        this.lines.push(`- 📋 \`${targetPath}\` — copied`);
        await this.flush();
    }
    async logTestResult(passed, errors) {
        this.lines.push('', '## Test result');
        if (passed) {
            this.lines.push('**PASSED** — all tests passed.');
        }
        else {
            this.lines.push(`**FAILED**\n\n\`\`\`\n${errors}\n\`\`\``);
        }
        await this.flush();
    }
    async logError(message) {
        this.lines.push('', `> **Error:** ${message}`);
        await this.flush();
    }
    async logDone() {
        this.lines.push('', '---', '_Migration completed successfully._');
        await this.flush();
    }
}
function summariseTestErrors(errors) {
    return (errors.match(/\d+ (failed|passed)[^\n]*/i)?.[0] ??
        errors.match(/Tests?:[ \t]+[^\n]+/i)?.[0] ??
        errors.split('\n').find((l) => /[✗×✕●]|\bFAIL(ED)?\b/.test(l))?.trim() ??
        'Tests failed — see output for details').trim();
}
const INFRA_BASENAMES = new Set(['dockerfile', 'docker-compose.yml', 'docker-compose.yaml']);
function requiresRebuild(errorContext, defs) {
    const implicated = defs.filter(f => {
        const base = path.basename(f.targetPath);
        return errorContext.includes(f.targetPath) || errorContext.includes(base);
    });
    if (implicated.length === 0)
        return true;
    return implicated.some(f => INFRA_BASENAMES.has(path.basename(f.targetPath).toLowerCase()));
}
function normalizePlanRelative(rel) {
    return rel.trim().replace(/\\/g, '/').replace(/^\.\/+/, '');
}
function absInWorkspace(workspaceRootPath, relative) {
    const norm = normalizePlanRelative(relative);
    if (path.isAbsolute(norm))
        return norm;
    return path.join(workspaceRootPath, norm);
}
async function readFileForDisplay(sourcePath, workspaceRootPath) {
    try {
        return await fs.readFile(absInWorkspace(workspaceRootPath, sourcePath), 'utf8');
    }
    catch {
        return '';
    }
}
async function writeGeneratedFiles(files, workspaceRootPath) {
    for (const file of files) {
        const dest = absInWorkspace(workspaceRootPath, file.targetPath);
        await fs.mkdir(path.dirname(dest), { recursive: true });
        await fs.writeFile(dest, file.code, 'utf8');
    }
}
class Orchestrator {
    constructor() {
        this._history = [];
    }
    _appendHistory(userPrompt, response) {
        this._history.push({ role: 'user', content: userPrompt }, { role: 'assistant', content: response });
        if (this._history.length > 20) {
            this._history = this._history.slice(-20);
        }
    }
    async run(userPrompt, workspaceRootPathArg, onUpdate, signal, githubToken, files, streamOutput = false, extraContext, isGreenfield = false, isBrownfield = false) {
        let workspaceRootPath = workspaceRootPathArg;
        const outputDir = process.env.OUTPUT_DIR ?? 'migrated';
        // useVFS: all file reads are served from the in-memory `files` map sent by the caller.
        const useVFS = !!files;
        // streamOutput: generated files are sent back to the caller as file_content SSE events
        // instead of being written to the server's disk. Always true for HTTP requests.
        // Build/test/git steps require a local environment so they are skipped when streaming.
        const remoteMode = streamOutput || useVFS;
        // ── GitHub URL detection ─────────────────────────────────────────────────
        const githubUrl = (0, ConversationAgent_1.extractGitHubUrl)(userPrompt);
        let cloneInfo;
        if (githubUrl) {
            try {
                const clonedPath = await (0, ConversationAgent_1.cloneGitHubRepo)(githubUrl, workspaceRootPath, onUpdate);
                workspaceRootPath = clonedPath;
                cloneInfo = { url: githubUrl, clonedPath };
                if (githubToken) {
                    const forkUrl = await forkAndSetupBranch(clonedPath, githubUrl, githubToken, onUpdate);
                    cloneInfo = { url: forkUrl, clonedPath };
                }
                else {
                    try {
                        await createMigrationBranch(clonedPath);
                        onUpdate({ type: 'thinking', content: `Branch \`${MIGRATION_BRANCH}\` created locally.` });
                    }
                    catch (branchErr) {
                        onUpdate({ type: 'thinking', content: `Could not create branch: ${String(branchErr)}` });
                    }
                    onUpdate({ type: 'status', content: '⚠️ No GitHub token — changes will not be pushed to GitHub.' });
                }
                const wantsMigration = /migrat|convert|port|transform/i.test(userPrompt);
                onUpdate({ type: 'thinking', content: wantsMigration ? 'Clone complete, starting migration...' : 'Clone complete' });
            }
            catch (err) {
                onUpdate({ type: 'error', content: `Failed to clone repository: ${String(err)}` });
                return;
            }
        }
        const logger = new MigrationLogger(workspaceRootPath, outputDir, userPrompt, remoteMode);
        try {
            // ── 0. Intent classification (skipped for greenfield / brownfield) ──
            if (!isGreenfield && !isBrownfield) {
                onUpdate({ type: 'thinking', content: 'Understanding your request' });
                const { intent, confidence } = await (0, ConversationAgent_1.classifyIntent)(userPrompt, this._history);
                console.log(`[Construct] router: intent=${intent} confidence=${confidence}`);
                if (intent === 'conversation' || confidence < 0.8) {
                    const reply = await (0, ConversationAgent_1.runConversationAgent)(userPrompt, workspaceRootPath, onUpdate, this._history, signal, cloneInfo);
                    this._appendHistory(userPrompt, reply);
                    return;
                }
            }
            if (signal?.aborted) {
                onUpdate({ type: 'status', content: 'Interrupted.' });
                return;
            }
            // ── 1. Planning ──────────────────────────────────────────────────────
            const PLANNING_TIMEOUT_MS = 240000;
            let plan;
            let codingFiles;
            try {
                const result = await Promise.race([
                    (0, PlanningAgent_1.runPlanningAgent)(userPrompt, workspaceRootPath, onUpdate, signal, files, extraContext, isGreenfield ? 'greenfield' : isBrownfield ? 'brownfield' : 'migration'),
                    new Promise((_, reject) => setTimeout(() => reject(new Error('Planning timed out after 4 minutes. Try targeting a specific subdirectory.')), PLANNING_TIMEOUT_MS)),
                ]);
                plan = result.plan;
                if (remoteMode) {
                    // Merge source files (if any) with spec files the planning agent wrote — coding agents need both.
                    codingFiles = useVFS ? { ...files, ...(result.specFiles ?? {}) } : (result.specFiles ?? undefined);
                    // Stream the plan markdown back to the caller.
                    onUpdate({ type: 'file_content', content: '', data: { targetPath: `${outputDir}/MIGRATION_PLAN.md`, code: result.markdown } });
                    // Stream every spec file the planning agent wrote (code-agent-spec.md, data-model.md, etc.)
                    for (const [specPath, specCode] of Object.entries(result.specFiles ?? {})) {
                        onUpdate({ type: 'file_content', content: '', data: { targetPath: specPath, code: specCode } });
                    }
                }
                else {
                    const planPath = path.join(workspaceRootPath, outputDir, 'MIGRATION_PLAN.md');
                    await fs.mkdir(path.dirname(planPath), { recursive: true });
                    await fs.writeFile(planPath, result.markdown, 'utf8');
                }
            }
            catch (err) {
                const errMsg = String(err);
                const RAW_MARKER = 'Raw response:';
                if (errMsg.includes('no JSON object')) {
                    const markerIdx = errMsg.indexOf(RAW_MARKER);
                    if (markerIdx !== -1) {
                        const rawText = errMsg.slice(markerIdx + RAW_MARKER.length).trimStart();
                        if (rawText.length > 0) {
                            onUpdate({ type: 'token', content: rawText });
                            onUpdate({ type: 'chat', content: '' });
                            this._appendHistory(userPrompt, rawText);
                            return;
                        }
                    }
                }
                if (signal?.aborted)
                    return;
                const msg = `Planning failed: ${errMsg}`;
                onUpdate({ type: 'error', content: msg });
                await logger.logError(msg);
                return;
            }
            onUpdate({ type: 'plan', content: '', data: plan });
            await logger.logPlan(plan);
            // ── 2. Auto-approve plan (headless) ──────────────────────────────────
            onUpdate({ type: 'awaitApproval', content: '', autoApproved: true });
            if (signal?.aborted) {
                onUpdate({ type: 'status', content: 'Interrupted.' });
                return;
            }
            // ── 3. Coding ────────────────────────────────────────────────────────
            const approvedFiles = [];
            for (let i = 0; i < plan.files.length; i++) {
                if (signal?.aborted) {
                    onUpdate({ type: 'status', content: 'Interrupted.' });
                    return;
                }
                const file = plan.files[i];
                if (approvedFiles.some(af => af.targetPath === file.targetPath))
                    continue;
                const srcExt = path.extname(file.sourcePath ?? '').toLowerCase();
                const tgtExt = path.extname(file.targetPath ?? '').toLowerCase();
                const DATA_EXTS = new Set(['.json', '.csv', '.tsv', '.yaml', '.yml', '.xml', '.toml']);
                const isDataFileCopy = !!srcExt && DATA_EXTS.has(srcExt) && srcExt === tgtExt;
                const actionLabel = (file.action ?? 'convert') === 'copy' || isDataFileCopy ? 'Copying'
                    : isGreenfield ? 'Creating'
                        : isBrownfield ? 'Updating'
                            : 'Converting';
                onUpdate({
                    type: 'thinking',
                    content: `${actionLabel} file ${i + 1} of ${plan.files.length}: ${path.basename(file.targetPath)}`,
                });
                if (((file.action ?? 'convert') === 'copy' || isDataFileCopy) && file.sourcePath) {
                    const COPY_TIMEOUT_MS = 30000;
                    try {
                        const runCopy = async () => {
                            let code;
                            if (useVFS && codingFiles) {
                                code = codingFiles[file.sourcePath] ?? '';
                            }
                            else {
                                const bytes = await fs.readFile(absInWorkspace(workspaceRootPath, file.sourcePath));
                                code = Buffer.from(bytes).toString('utf8');
                            }
                            const copied = { targetPath: file.targetPath, code };
                            if (remoteMode) {
                                onUpdate({ type: 'file_content', content: '', data: { targetPath: file.targetPath, code } });
                            }
                            else {
                                await writeGeneratedFiles([copied], workspaceRootPath);
                                onUpdate({ type: 'file_written', content: file.targetPath });
                            }
                            approvedFiles.push(copied);
                            await logger.logFileCopied(file.targetPath);
                        };
                        await Promise.race([
                            runCopy(),
                            new Promise((_, reject) => setTimeout(() => reject(new Error(`Timed out after ${COPY_TIMEOUT_MS / 1000}s while copying ${file.sourcePath}`)), COPY_TIMEOUT_MS)),
                        ]);
                    }
                    catch (err) {
                        const msg = `Could not copy ${file.sourcePath}: ${String(err)}`;
                        onUpdate({ type: 'error', content: msg });
                        await logger.logError(msg);
                    }
                    continue;
                }
                const CODING_TIMEOUT_MS = 90000;
                let generated;
                try {
                    generated = await Promise.race([
                        (0, CodingAgent_1.runCodingAgentForFile)(plan, file, workspaceRootPath, onUpdate, undefined, signal, codingFiles),
                        new Promise((_, reject) => setTimeout(() => reject(new Error(`Timed out after 90s — skipping ${file.targetPath}`)), CODING_TIMEOUT_MS)),
                    ]);
                }
                catch (err) {
                    if (signal?.aborted)
                        return;
                    const msg = `Failed to convert ${file.targetPath}: ${String(err)}`;
                    onUpdate({ type: 'error', content: msg });
                    await logger.logError(msg);
                    continue;
                }
                for (const g of generated) {
                    if (approvedFiles.some(af => af.targetPath === g.targetPath))
                        continue;
                    approvedFiles.push(g);
                    if (remoteMode) {
                        onUpdate({ type: 'file_content', content: '', data: { targetPath: g.targetPath, code: g.code } });
                    }
                    else {
                        await writeGeneratedFiles([g], workspaceRootPath);
                        onUpdate({ type: 'file_written', content: g.targetPath });
                    }
                }
                await logger.logFileConverted(file.sourcePath, file.targetPath);
            }
            if (approvedFiles.length === 0) {
                const msg = 'No files generated — migration cancelled.';
                onUpdate({ type: 'status', content: msg });
                await logger.logError(msg);
                return;
            }
            // In remote mode the caller receives files via file_content events and writes them
            // locally — the server has no environment to build or test the code in.
            if (remoteMode) {
                onUpdate({ type: 'done', content: 'Migration complete. Write the received files to your workspace.' });
                await logger.logDone();
                return;
            }
            // ── 4 + 5. Build → Test with fix cycles ─────────────────────────────
            const MAX_FIX_CYCLES = 2;
            const testSkippedFiles = [];
            const convertFileDefs = plan.files.filter((pf) => (pf.action ?? 'convert') === 'convert' &&
                approvedFiles.some((af) => af.targetPath === pf.targetPath));
            const applyCodeFix = async (errorContext) => {
                const implicated = convertFileDefs.filter(f => {
                    const base = path.basename(f.targetPath);
                    return errorContext.includes(f.targetPath) || errorContext.includes(base);
                });
                const targets = implicated.length > 0 ? implicated : convertFileDefs;
                for (const fileDef of targets) {
                    onUpdate({ type: 'thinking', content: `Fixing ${fileDef.targetPath}…` });
                    try {
                        const fixed = await (0, CodingAgent_1.runCodingAgentForFile)(plan, fileDef, workspaceRootPath, onUpdate, errorContext, signal);
                        await writeGeneratedFiles(fixed, workspaceRootPath);
                        for (const f of fixed) {
                            onUpdate({ type: 'file_written', content: f.targetPath });
                        }
                        await logger.logFileConverted(fileDef.sourcePath, fileDef.targetPath);
                    }
                    catch (e) {
                        if (signal?.aborted)
                            return;
                        onUpdate({ type: 'status', content: `Could not fix ${fileDef.targetPath}: ${String(e)}` });
                    }
                }
            };
            let testFixCycles = 0;
            let prevTestErrors = '';
            let skipBuild = false;
            for (let cycle = 0; cycle <= MAX_FIX_CYCLES; cycle++) {
                if (signal?.aborted) {
                    onUpdate({ type: 'status', content: 'Interrupted.' });
                    return;
                }
                const doRebuild = !skipBuild;
                skipBuild = false;
                if (doRebuild) {
                    onUpdate({
                        type: 'status',
                        content: cycle === 0 ? 'Building and deploying with Docker…' : `Rebuild attempt ${cycle}…`,
                    });
                    const buildLines = [];
                    const buildOnUpdate = (u) => {
                        if (u.type === 'build_output' || u.type === 'status' || u.type === 'thinking') {
                            buildLines.push(u.content);
                        }
                        onUpdate(u);
                    };
                    let buildFailed = false;
                    let buildError = '';
                    try {
                        await (0, BuilderAgent_1.runBuilderAgent)(plan, workspaceRootPath, buildOnUpdate);
                    }
                    catch (err) {
                        buildFailed = true;
                        buildError = `Build failed: ${String(err)}\n\nBuild output (last 40 lines):\n${buildLines.slice(-40).join('\n')}`;
                    }
                    if (buildFailed) {
                        if (cycle >= MAX_FIX_CYCLES) {
                            onUpdate({ type: 'error', content: `Build still failing after ${cycle + 1} attempt(s).\n${buildError}` });
                            await logger.logError(buildError);
                            return;
                        }
                        onUpdate({ type: 'thinking', content: 'Fixing build errors in generated code…' });
                        await applyCodeFix(buildError);
                        continue;
                    }
                }
                else {
                    onUpdate({ type: 'status', content: 'Retesting without rebuild…' });
                }
                if (signal?.aborted) {
                    onUpdate({ type: 'status', content: 'Interrupted.' });
                    return;
                }
                onUpdate({ type: 'status', content: 'Testing the deployed system…' });
                let testResult;
                try {
                    testResult = await (0, TestingAgent_1.runTestingAgent)(plan, workspaceRootPath, onUpdate);
                }
                catch (err) {
                    const msg = `Testing agent failed: ${String(err)}`;
                    onUpdate({ type: 'error', content: msg });
                    await logger.logError(msg);
                    return;
                }
                if (!testResult.passed) {
                    onUpdate({ type: 'test_result', content: `Tests failed: ${summariseTestErrors(testResult.errors)}`, data: { passed: false } });
                    await logger.logTestResult(false, testResult.errors);
                    testFixCycles++;
                    if (testResult.errors === prevTestErrors && prevTestErrors !== '') {
                        testFixCycles = MAX_FIX_CYCLES + 1;
                    }
                    prevTestErrors = testResult.errors;
                    if (testFixCycles > MAX_FIX_CYCLES) {
                        // Headless: auto-skip files with persistent test failures
                        const failedFileNames = convertFileDefs.map((f) => path.basename(f.targetPath)).join(', ') || 'the migrated files';
                        onUpdate({ type: 'status', content: `Tests still failing for ${failedFileNames} after ${MAX_FIX_CYCLES + 1} attempts — skipping and proceeding.` });
                        for (const f of convertFileDefs) {
                            testSkippedFiles.push(f.targetPath);
                            await logger.logFileSkipped(f.targetPath);
                        }
                        break;
                    }
                    if (cycle >= MAX_FIX_CYCLES) {
                        onUpdate({ type: 'error', content: `Tests still failing after ${cycle + 1} attempt(s).` });
                        return;
                    }
                    onUpdate({ type: 'thinking', content: 'Fixing test failures in generated code…' });
                    await applyCodeFix(testResult.errors);
                    skipBuild = !requiresRebuild(testResult.errors, convertFileDefs);
                    continue;
                }
                onUpdate({ type: 'test_result', content: 'All tests passed.', data: { passed: true } });
                await logger.logTestResult(true, '');
                if (signal?.aborted) {
                    onUpdate({ type: 'status', content: 'Interrupted.' });
                    return;
                }
                // ── 6. Commit + push ────────────────────────────────────────────────
                if (cloneInfo) {
                    try {
                        onUpdate({ type: 'thinking', content: 'Committing migrated files…' });
                        let commitMsg = `chore: Construct migration to ${plan.targetLanguage}${plan.framework ? ' + ' + plan.framework : ''}`;
                        if (testSkippedFiles.length > 0) {
                            commitMsg += '\n\n⚠️ Files with failing tests (needs attention):\n' +
                                testSkippedFiles.map((f) => `- ${f}`).join('\n');
                        }
                        await commitAndPush(workspaceRootPath, commitMsg, !!githubToken, onUpdate);
                    }
                    catch (gitErr) {
                        onUpdate({ type: 'status', content: `Git commit skipped: ${String(gitErr)}` });
                    }
                }
                onUpdate({ type: 'done', content: 'Migration complete.' });
                await logger.logDone();
                return;
            }
            // Loop exited due to test skip
            if (cloneInfo) {
                try {
                    onUpdate({ type: 'thinking', content: 'Committing migrated files…' });
                    let commitMsg = `chore: Construct migration to ${plan.targetLanguage}${plan.framework ? ' + ' + plan.framework : ''}`;
                    commitMsg += '\n\n⚠️ Files with failing tests (needs attention):\n' +
                        testSkippedFiles.map((f) => `- ${f}`).join('\n');
                    await commitAndPush(workspaceRootPath, commitMsg, !!githubToken, onUpdate);
                }
                catch (gitErr) {
                    onUpdate({ type: 'status', content: `Git commit skipped: ${String(gitErr)}` });
                }
            }
            onUpdate({ type: 'done', content: 'Migration complete (some tests were skipped).' });
            await logger.logDone();
        }
        catch (err) {
            if (signal?.aborted)
                return;
            const msg = `Unexpected error: ${String(err)}`;
            onUpdate({ type: 'error', content: msg });
            await logger.logError(msg);
        }
    }
}
exports.Orchestrator = Orchestrator;
