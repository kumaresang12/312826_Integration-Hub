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
exports.TOOL_DEFINITIONS = void 0;
exports.createVirtualFS = createVirtualFS;
exports.executeTool = executeTool;
const fs = __importStar(require("fs"));
const path = __importStar(require("path"));
const child_process_1 = require("child_process");
// ── Tool Definitions ─────────────────────────────────────────────────────────
// These are handed to Claude so it knows what tools it can call and when.
// The description field is critical — Claude reads it to decide whether to use the tool.
exports.TOOL_DEFINITIONS = [
    {
        name: 'read_file',
        description: 'Read the full contents of a file at the given path relative to the workspace root. ' +
            'Use this to read source files before converting or analysing them.',
        input_schema: {
            type: 'object',
            properties: {
                path: { type: 'string', description: 'Relative path to the file from the workspace root.' },
            },
            required: ['path'],
        },
    },
    {
        name: 'list_directory',
        description: 'List the files and subdirectories inside a directory. ' +
            'Use this to explore the workspace structure before deciding which files to include in a plan.',
        input_schema: {
            type: 'object',
            properties: {
                path: {
                    type: 'string',
                    description: 'Relative path to the directory from the workspace root. Use "." for the root.',
                },
            },
            required: ['path'],
        },
    },
    {
        name: 'write_file',
        description: 'Write content to a file at the given path relative to the workspace root. ' +
            'Creates parent directories automatically if they do not exist. ' +
            'Use this to write migrated or generated files.',
        input_schema: {
            type: 'object',
            properties: {
                path: { type: 'string', description: 'Relative path to the file from the workspace root.' },
                content: { type: 'string', description: 'The complete content to write to the file.' },
            },
            required: ['path', 'content'],
        },
    },
    {
        name: 'run_command',
        description: 'Run a shell command in the workspace root directory and return its output. ' +
            'Use this to install dependencies, run builds, execute tests, or check syntax.',
        input_schema: {
            type: 'object',
            properties: {
                command: { type: 'string', description: 'The shell command to execute.' },
            },
            required: ['command'],
        },
    },
    {
        name: 'analyze_file',
        description: 'Parse a source file and extract its structure as JSON. ' +
            'For COBOL: returns paragraphs, data items with PIC types, PERFORM call graph, and COPY statements. ' +
            'For Python: returns imports, classes with base classes, and functions/methods with parameter types and return types. ' +
            'For Java: returns imports, class declarations, and method signatures. ' +
            'For JavaScript/TypeScript: returns imports, classes, functions, and exports. ' +
            'Use this instead of read_file when planning a migration — it gives you the exact names and types needed to write a precise plan.',
        input_schema: {
            type: 'object',
            properties: {
                path: { type: 'string', description: 'Relative path to the file from the workspace root.' },
            },
            required: ['path'],
        },
    },
    {
        name: 'search_files',
        description: 'Search for files whose relative paths contain a given pattern. ' +
            'Use this to find all files of a specific type (e.g. ".py") or locate a module by name.',
        input_schema: {
            type: 'object',
            properties: {
                pattern: {
                    type: 'string',
                    description: 'Case-insensitive substring to match against relative file paths.',
                },
            },
            required: ['pattern'],
        },
    },
];
// ── Tool Executor ─────────────────────────────────────────────────────────────
// Called when Claude responds with a tool_use block.
// Receives the tool name + arguments Claude chose, runs the real operation,
// and returns the result as a string so Claude can continue reasoning.
// ── File Analyzers ────────────────────────────────────────────────────────────
// Each function reads raw source text and returns a structured object describing
// the file's exports, imports, and internal structure. The planning agent uses
// this instead of reading raw files so it can build a precise plan without
// spending rounds inferring structure from unformatted text.
function picToType(pic) {
    const p = pic.toUpperCase();
    if (p.includes('X'))
        return 'string';
    if (p.includes('V') || p.includes('.'))
        return 'decimal';
    if (/^9/.test(p))
        return 'integer';
    return 'group';
}
function analyzeCobol(content) {
    const paragraphs = [];
    const dataItems = [];
    const performCalls = [];
    const copybooks = [];
    const DIVISION_NAMES = new Set(['IDENTIFICATION', 'ENVIRONMENT', 'DATA', 'PROCEDURE']);
    const SECTION_NAMES = new Set(['WORKING-STORAGE', 'FILE', 'LINKAGE', 'LOCAL-STORAGE']);
    let currentParagraph = '';
    for (const line of content.split('\n')) {
        // COPY statement
        const copyMatch = line.match(/\bCOPY\s+(\S+)/i);
        if (copyMatch)
            copybooks.push(copyMatch[1].replace(/[.,]$/, ''));
        // PERFORM target
        const performMatch = line.match(/\bPERFORM\s+([A-Z][\w-]+)/i);
        if (performMatch && currentParagraph) {
            const target = performMatch[1].toUpperCase();
            if (!DIVISION_NAMES.has(target) && !SECTION_NAMES.has(target)) {
                performCalls.push({ from: currentParagraph, to: performMatch[1] });
            }
        }
        // Paragraph / section header (area A: columns 8-11, i.e. 7-10 in 0-indexed)
        const areaA = line.slice(6, 11).trim();
        if (areaA && !line.slice(0, 6).trim() && !line.slice(11).match(/^\s+\S/)) {
            const label = areaA.replace(/\.$/, '');
            const upper = label.toUpperCase();
            if (!DIVISION_NAMES.has(upper) && !SECTION_NAMES.has(upper) &&
                !upper.endsWith('DIVISION') && !upper.endsWith('SECTION')) {
                if (label && /^[A-Z]/i.test(label)) {
                    paragraphs.push(label);
                    currentParagraph = label;
                }
            }
        }
        // Data item: level number + name + optional PIC
        const dataMatch = line.match(/^\s+(\d{2})\s+([A-Z][\w-]+)(?:.*\bPIC\s+(\S+))?/i);
        if (dataMatch) {
            const name = dataMatch[2].toUpperCase();
            if (name !== 'FILLER') {
                dataItems.push({
                    level: dataMatch[1],
                    name: dataMatch[2],
                    pic: dataMatch[3] ?? null,
                    type: dataMatch[3] ? picToType(dataMatch[3]) : 'group',
                });
            }
        }
    }
    return { language: 'cobol', paragraphs, dataItems, performCalls, copybooks };
}
function analyzePython(content) {
    const imports = [];
    const classes = [];
    const functions = [];
    let currentClass = null;
    for (const line of content.split('\n')) {
        const trimmed = line.trim();
        if (trimmed.startsWith('import ') || trimmed.startsWith('from ')) {
            imports.push(trimmed);
        }
        const classMatch = trimmed.match(/^class\s+(\w+)(?:\(([^)]*)\))?:/);
        if (classMatch) {
            currentClass = classMatch[1];
            const bases = classMatch[2]
                ? classMatch[2].split(',').map(s => s.trim()).filter(Boolean)
                : [];
            classes.push({ name: classMatch[1], bases });
        }
        const funcMatch = trimmed.match(/^def\s+(\w+)\s*\(([^)]*)\)(?:\s*->\s*([^:]+))?:/);
        if (funcMatch) {
            const params = funcMatch[2]
                .split(',').map(s => s.trim()).filter(s => s && s !== 'self' && s !== 'cls');
            functions.push({
                name: funcMatch[1],
                params,
                returns: funcMatch[3]?.trim() ?? null,
                class: currentClass,
            });
        }
    }
    return { language: 'python', imports, classes, functions };
}
function analyzeJava(content) {
    const imports = [];
    const classes = [];
    const methods = [];
    for (const line of content.split('\n')) {
        const trimmed = line.trim();
        if (trimmed.startsWith('import ')) {
            imports.push(trimmed.replace(/;$/, ''));
        }
        const classMatch = trimmed.match(/(?:public\s+|private\s+|protected\s+)?(?:abstract\s+)?(?:class|interface|enum)\s+(\w+)(?:\s+extends\s+(\w+))?(?:\s+implements\s+([\w,\s]+))?/);
        if (classMatch) {
            classes.push({
                name: classMatch[1],
                extends: classMatch[2] ?? null,
                implements: classMatch[3]?.split(',').map(s => s.trim()) ?? [],
            });
        }
        const methodMatch = trimmed.match(/(?:public|private|protected)\s+(?:static\s+)?(?:final\s+)?([\w<>\[\]]+)\s+(\w+)\s*\(([^)]*)\)/);
        if (methodMatch && !trimmed.includes(' class ') && !trimmed.includes(' interface ')) {
            const params = methodMatch[3]
                .split(',').map(s => s.trim()).filter(Boolean);
            methods.push({ name: methodMatch[2], returns: methodMatch[1], params });
        }
    }
    return { language: 'java', imports, classes, methods };
}
function analyzeJavaScript(content) {
    const imports = [];
    const classes = [];
    const functions = [];
    const exports = [];
    for (const line of content.split('\n')) {
        const trimmed = line.trim();
        if (trimmed.startsWith('import ') || /\brequire\s*\(/.test(trimmed)) {
            imports.push(trimmed.replace(/;$/, ''));
        }
        const classMatch = trimmed.match(/\bclass\s+(\w+)/);
        if (classMatch)
            classes.push(classMatch[1]);
        const funcMatch = trimmed.match(/(?:^|\bexport\s+)(?:async\s+)?function\s+(\w+)|(?:const|let|var)\s+(\w+)\s*=\s*(?:async\s+)?\(/);
        if (funcMatch)
            functions.push(funcMatch[1] ?? funcMatch[2]);
        const exportMatch = trimmed.match(/\bexport\s+(?:default\s+)?(?:class|function|const|let|var)\s+(\w+)/);
        if (exportMatch)
            exports.push(exportMatch[1]);
    }
    return { language: 'javascript', imports, classes, functions, exports };
}
function analyzeFile(filePath, content) {
    const ext = path.extname(filePath).toLowerCase();
    let result;
    if (ext === '.cbl' || ext === '.cob' || ext === '.cobol') {
        result = analyzeCobol(content);
    }
    else if (ext === '.py') {
        result = analyzePython(content);
    }
    else if (ext === '.java') {
        result = analyzeJava(content);
    }
    else if (['.js', '.ts', '.jsx', '.tsx', '.mjs'].includes(ext)) {
        result = analyzeJavaScript(content);
    }
    else {
        result = { language: 'unknown', note: `No analyzer for ${ext} files. Use read_file instead.` };
    }
    return JSON.stringify(result, null, 2);
}
const SCAN_IGNORE = new Set([
    'node_modules', '.git', '__pycache__', '.pytest_cache',
    'migrated', 'dist', 'build', 'out', '.next', 'coverage',
    '.vscode', '.idea', 'venv', '.venv', 'env',
    'target', '.mvn', '.gradle', 'bin', 'obj',
]);
function createVirtualFS(files) {
    return { files, writes: {} };
}
async function executeTool(call, workspaceRoot, vfs) {
    switch (call.name) {
        case 'analyze_file': {
            const relPath = call.input['path'];
            try {
                const content = vfs
                    ? (vfs.files[relPath] ?? vfs.writes[relPath] ?? (() => { throw new Error(`not in VFS: ${relPath}`); })())
                    : fs.readFileSync(path.join(workspaceRoot, relPath), 'utf8');
                return analyzeFile(relPath, content);
            }
            catch (err) {
                return `Error: could not analyze "${relPath}". ${String(err)}`;
            }
        }
        case 'read_file': {
            const relPath = call.input['path'];
            try {
                if (vfs) {
                    const content = vfs.files[relPath] ?? vfs.writes[relPath];
                    if (content === undefined)
                        return `Error: could not read "${relPath}". File not found in provided files.`;
                    return content;
                }
                return fs.readFileSync(path.join(workspaceRoot, relPath), 'utf8');
            }
            catch (err) {
                return `Error: could not read "${relPath}". ${String(err)}`;
            }
        }
        case 'list_directory': {
            const dirReq = (call.input['path'] || '.').replace(/\/+$/, '');
            if (vfs) {
                const prefix = dirReq === '.' ? '' : dirReq + '/';
                const seenNames = new Set();
                const lines = [];
                for (const filePath of [...Object.keys(vfs.files), ...Object.keys(vfs.writes)]) {
                    if (prefix && !filePath.startsWith(prefix))
                        continue;
                    const rest = filePath.slice(prefix.length);
                    if (!rest)
                        continue;
                    const firstSlash = rest.indexOf('/');
                    const name = firstSlash === -1 ? rest : rest.slice(0, firstSlash);
                    if (!name || seenNames.has(name) || SCAN_IGNORE.has(name) || name.startsWith('.'))
                        continue;
                    seenNames.add(name);
                    lines.push(firstSlash === -1 ? `[file] ${name}` : `[dir]  ${name}`);
                }
                return lines.length > 0 ? lines.join('\n') : '(empty directory)';
            }
            const dirPath = path.join(workspaceRoot, dirReq);
            try {
                const entries = fs.readdirSync(dirPath, { withFileTypes: true });
                const lines = entries
                    .filter(e => !SCAN_IGNORE.has(e.name) && !e.name.startsWith('.'))
                    .map(e => (e.isDirectory() ? `[dir]  ${e.name}` : `[file] ${e.name}`));
                return lines.length > 0 ? lines.join('\n') : '(empty directory)';
            }
            catch (err) {
                return `Error: could not list "${call.input['path']}". ${String(err)}`;
            }
        }
        case 'write_file': {
            const relPath = call.input['path'];
            const content = call.input['content'];
            if (vfs) {
                vfs.writes[relPath] = content;
                return `Written: ${relPath}`;
            }
            const filePath = path.join(workspaceRoot, relPath);
            try {
                fs.mkdirSync(path.dirname(filePath), { recursive: true });
                fs.writeFileSync(filePath, content, 'utf8');
                return `Written: ${relPath}`;
            }
            catch (err) {
                return `Error: could not write "${relPath}". ${String(err)}`;
            }
        }
        case 'run_command': {
            return new Promise((resolve) => {
                const proc = (0, child_process_1.spawn)(call.input['command'], {
                    cwd: workspaceRoot,
                    shell: true,
                });
                let output = '';
                proc.stdout.on('data', (d) => (output += d.toString()));
                proc.stderr.on('data', (d) => (output += d.toString()));
                proc.on('close', (code) => {
                    resolve(output.trim() || `Command exited with code ${code}`);
                });
                proc.on('error', (err) => resolve(`Error: ${err.message}`));
            });
        }
        case 'search_files': {
            const pattern = call.input['pattern'].toLowerCase();
            if (vfs) {
                const results = [...Object.keys(vfs.files), ...Object.keys(vfs.writes)]
                    .filter(p => p.toLowerCase().includes(pattern));
                return results.length > 0 ? results.join('\n') : 'No matching files found.';
            }
            const results = [];
            function walk(dir, prefix) {
                let entries;
                try {
                    entries = fs.readdirSync(dir, { withFileTypes: true });
                }
                catch {
                    return;
                }
                for (const entry of entries) {
                    if (SCAN_IGNORE.has(entry.name) || entry.name.startsWith('.'))
                        continue;
                    const rel = prefix ? `${prefix}/${entry.name}` : entry.name;
                    if (entry.isDirectory()) {
                        walk(path.join(dir, entry.name), rel);
                    }
                    else if (rel.toLowerCase().includes(pattern)) {
                        results.push(rel);
                    }
                }
            }
            walk(workspaceRoot, '');
            return results.length > 0 ? results.join('\n') : 'No matching files found.';
        }
        default:
            return `Unknown tool: ${call.name}`;
    }
}
