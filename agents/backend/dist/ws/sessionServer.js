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
exports.attachSessionServer = attachSessionServer;
const crypto = __importStar(require("crypto"));
const ws_1 = require("ws");
const remoteFs_1 = require("../agents/remoteFs");
class Session {
    constructor(socket) {
        this.socket = socket;
        this.id = crypto.randomUUID();
        this.pending = new Map();
        this.controller = new AbortController();
        this.jobActive = false;
        this.adapter = new remoteFs_1.RemoteFsAdapter(this);
    }
    get signal() {
        return this.controller.signal;
    }
    // ── ToolDispatcher ─────────────────────────────────────────────────────────
    dispatch(name, input) {
        if (this.socket.readyState !== ws_1.WebSocket.OPEN) {
            return Promise.resolve({ ok: false, error: 'WebSocket closed' });
        }
        const callId = crypto.randomUUID();
        return new Promise((resolve) => {
            const timer = setTimeout(() => {
                if (this.pending.delete(callId)) {
                    resolve({ ok: false, error: `Tool call timed out after ${remoteFs_1.TOOL_TIMEOUT_MS}ms` });
                }
            }, remoteFs_1.TOOL_TIMEOUT_MS);
            this.pending.set(callId, { resolve, timer });
            this.send({ type: 'tool_call', callId, name, input });
        });
    }
    // ── WsSession ──────────────────────────────────────────────────────────────
    emitEvent(event, payload) {
        this.send({ type: 'event', event, payload });
    }
    complete(result) {
        this.jobActive = false;
        this.send({ type: 'job_complete', result });
    }
    fail(message) {
        this.jobActive = false;
        this.send({ type: 'error', message });
    }
    // ── Internals ──────────────────────────────────────────────────────────────
    send(msg) {
        if (this.socket.readyState !== ws_1.WebSocket.OPEN)
            return;
        try {
            this.socket.send(JSON.stringify(msg));
        }
        catch { /* socket closed mid-send */ }
    }
    handleMessage(raw, jobHandler) {
        let msg;
        try {
            msg = JSON.parse(raw);
        }
        catch {
            this.fail('invalid JSON');
            return;
        }
        switch (msg.type) {
            case 'session_start':
                this.send({ type: 'session_ready', sessionId: this.id });
                return;
            case 'tool_result': {
                const p = this.pending.get(msg.callId);
                if (!p)
                    return;
                clearTimeout(p.timer);
                this.pending.delete(msg.callId);
                p.resolve({ ok: msg.ok !== false, result: msg.result, error: msg.error });
                return;
            }
            case 'job_start': {
                if (this.jobActive) {
                    this.send({ type: 'error', message: 'A job is already running on this session' });
                    return;
                }
                const endpoint = msg.endpoint;
                if (!['plan', 'code', 'migrate'].includes(endpoint)) {
                    this.fail(`unknown endpoint: ${msg.endpoint}`);
                    return;
                }
                this.jobActive = true;
                jobHandler({ endpoint, body: msg.body ?? {}, session: this })
                    .catch((err) => this.fail(String(err)));
                return;
            }
            case 'cancel':
                this.controller.abort();
                return;
            default:
                this.fail(`unknown message type: ${msg.type}`);
        }
    }
    close() {
        this.controller.abort();
        for (const p of this.pending.values()) {
            clearTimeout(p.timer);
            p.resolve({ ok: false, error: 'session closed' });
        }
        this.pending.clear();
    }
}
function attachSessionServer(httpServer, jobHandler, options = {}) {
    const wss = new ws_1.WebSocketServer({ noServer: true });
    const wsPath = options.path ?? '/ws/sessions';
    httpServer.on('upgrade', (req, socket, head) => {
        const url = new URL(req.url ?? '/', `http://${req.headers.host ?? 'localhost'}`);
        if (url.pathname !== wsPath)
            return; // not our endpoint — leave for other handlers
        if (options.apiKey) {
            const provided = url.searchParams.get('apiKey') ?? req.headers['x-api-key'];
            if (provided !== options.apiKey) {
                socket.write('HTTP/1.1 401 Unauthorized\r\n\r\n');
                socket.destroy();
                return;
            }
        }
        wss.handleUpgrade(req, socket, head, (ws) => wss.emit('connection', ws, req));
    });
    wss.on('connection', (ws) => {
        const session = new Session(ws);
        ws.on('message', (data) => session.handleMessage(data.toString(), jobHandler));
        ws.on('close', () => session.close());
        ws.on('error', () => session.close());
        // Send ready immediately so simple clients don't need to wait for session_start.
        session.send({ type: 'session_ready', sessionId: session.id });
    });
    return wss;
}
