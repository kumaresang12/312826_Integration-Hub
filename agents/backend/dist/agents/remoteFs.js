"use strict";
Object.defineProperty(exports, "__esModule", { value: true });
exports.TOOL_TIMEOUT_MS = exports.RemoteFsAdapter = void 0;
const TOOL_TIMEOUT_MS = 60000;
exports.TOOL_TIMEOUT_MS = TOOL_TIMEOUT_MS;
function fmt(result) {
    if (result === undefined || result === null)
        return '';
    return typeof result === 'string' ? result : String(result);
}
class RemoteFsAdapter {
    constructor(dispatcher) {
        this.dispatcher = dispatcher;
        this.kind = 'remote';
        this.writes = {};
    }
    async readFile(relPath) {
        // Captured writes shadow what's on the client — coding agents read back specs they just wrote.
        if (this.writes[relPath] !== undefined)
            return this.writes[relPath];
        const r = await this.dispatcher.dispatch('read_file', { path: relPath });
        if (!r.ok)
            return `Error: could not read "${relPath}". ${r.error ?? 'remote error'}`;
        return fmt(r.result);
    }
    async listDirectory(relPath) {
        const r = await this.dispatcher.dispatch('list_directory', { path: relPath || '.' });
        if (!r.ok)
            return `Error: could not list "${relPath}". ${r.error ?? 'remote error'}`;
        return fmt(r.result);
    }
    async writeFile(relPath, content) {
        this.writes[relPath] = content;
        // Fire-and-forget the client write so the user sees the file land — but don't block the agent loop on it.
        this.dispatcher.dispatch('write_file', { path: relPath, content }).catch(() => { });
    }
    async searchFiles(pattern) {
        const r = await this.dispatcher.dispatch('search_files', { pattern });
        if (!r.ok)
            return `Error: search_files failed. ${r.error ?? 'remote error'}`;
        return fmt(r.result);
    }
    async runCommand(_command) {
        return 'Error: run_command is not available in remote sessions. Build/test must run on the client.';
    }
    getWrites() {
        return this.writes;
    }
}
exports.RemoteFsAdapter = RemoteFsAdapter;
