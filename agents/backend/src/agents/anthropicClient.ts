import Anthropic from '@anthropic-ai/sdk';
import * as fs from 'fs';
import * as path from 'path';
import * as dotenv from 'dotenv';

function normalize(value: string | undefined | null): string | null {
  if (!value) return null;
  const trimmed = value.trim();
  return trimmed.length > 0 ? trimmed : null;
}

function readEnvFile(envPath: string): Record<string, string> {
  try {
    if (!fs.existsSync(envPath)) return {};
    return dotenv.parse(fs.readFileSync(envPath, 'utf8'));
  } catch {
    return {};
  }
}

interface FoundryConfig {
  apiKey: string;
  endpoint: string;
}

function resolveFoundryConfig(): FoundryConfig | null {
  const key = normalize(process.env.AZURE_FOUNDRY_API_KEY);
  const endpoint = normalize(process.env.AZURE_FOUNDRY_ENDPOINT);
  if (key && endpoint) return { apiKey: key, endpoint };
  return null;
}

function resolveAnthropicApiKey(): string | null {
  const processKey = normalize(process.env.ANTHROPIC_API_KEY ?? process.env.CLAUDE_API_KEY);
  if (processKey) return processKey;

  const envCandidates = [
    path.join(process.cwd(), '.env'),
    path.join(process.cwd(), '.env.local'),
    path.join(__dirname, '..', '..', '.env'),
    path.join(__dirname, '..', '..', '..', '.env'),
  ];
  for (const envPath of envCandidates) {
    const parsed = readEnvFile(envPath);
    const key = normalize(parsed.ANTHROPIC_API_KEY ?? parsed.CLAUDE_API_KEY);
    if (key) return key;
  }

  return null;
}

export function createAnthropicClient(): Anthropic {
  const foundry = resolveFoundryConfig();
  if (foundry) {
    return new Anthropic({ apiKey: foundry.apiKey, baseURL: foundry.endpoint });
  }

  const apiKey = resolveAnthropicApiKey();
  if (!apiKey) {
    throw new Error(
      'Missing API credentials. Set ANTHROPIC_API_KEY in a .env file or environment variable, ' +
      'or set AZURE_FOUNDRY_API_KEY + AZURE_FOUNDRY_ENDPOINT for Azure AI Foundry.'
    );
  }
  return new Anthropic({ apiKey });
}
