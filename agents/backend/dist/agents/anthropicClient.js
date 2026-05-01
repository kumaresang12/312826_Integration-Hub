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
var __importDefault = (this && this.__importDefault) || function (mod) {
    return (mod && mod.__esModule) ? mod : { "default": mod };
};
Object.defineProperty(exports, "__esModule", { value: true });
exports.createAnthropicClient = createAnthropicClient;
const sdk_1 = __importDefault(require("@anthropic-ai/sdk"));
const fs = __importStar(require("fs"));
const path = __importStar(require("path"));
const dotenv = __importStar(require("dotenv"));
function normalize(value) {
    if (!value)
        return null;
    const trimmed = value.trim();
    return trimmed.length > 0 ? trimmed : null;
}
function readEnvFile(envPath) {
    try {
        if (!fs.existsSync(envPath))
            return {};
        return dotenv.parse(fs.readFileSync(envPath, 'utf8'));
    }
    catch {
        return {};
    }
}
function resolveFoundryConfig() {
    const key = normalize(process.env.AZURE_FOUNDRY_API_KEY);
    const endpoint = normalize(process.env.AZURE_FOUNDRY_ENDPOINT);
    if (key && endpoint)
        return { apiKey: key, endpoint };
    return null;
}
function resolveAnthropicApiKey() {
    const processKey = normalize(process.env.ANTHROPIC_API_KEY ?? process.env.CLAUDE_API_KEY);
    if (processKey)
        return processKey;
    const envCandidates = [
        path.join(process.cwd(), '.env'),
        path.join(process.cwd(), '.env.local'),
        path.join(__dirname, '..', '..', '.env'),
        path.join(__dirname, '..', '..', '..', '.env'),
    ];
    for (const envPath of envCandidates) {
        const parsed = readEnvFile(envPath);
        const key = normalize(parsed.ANTHROPIC_API_KEY ?? parsed.CLAUDE_API_KEY);
        if (key)
            return key;
    }
    return null;
}
function createAnthropicClient() {
    const foundry = resolveFoundryConfig();
    if (foundry) {
        return new sdk_1.default({ apiKey: foundry.apiKey, baseURL: foundry.endpoint });
    }
    const apiKey = resolveAnthropicApiKey();
    if (!apiKey) {
        throw new Error('Missing API credentials. Set ANTHROPIC_API_KEY in a .env file or environment variable, ' +
            'or set AZURE_FOUNDRY_API_KEY + AZURE_FOUNDRY_ENDPOINT for Azure AI Foundry.');
    }
    return new sdk_1.default({ apiKey });
}
