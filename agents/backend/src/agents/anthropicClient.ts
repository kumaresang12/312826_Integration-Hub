import Anthropic from '@anthropic-ai/sdk';
import * as dotenv from 'dotenv';
import * as fs from 'fs';
import * as path from 'path';

// Load .env on first import so env vars are available before any agent runs.
const envCandidates = [
  path.join(process.cwd(), '.env'),
  path.join(__dirname, '..', '..', '.env'),
];
for (const p of envCandidates) {
  if (fs.existsSync(p)) { dotenv.config({ path: p }); break; }
}

function normalize(value: string | undefined | null): string | null {
  if (!value) return null;
  const trimmed = value.trim();
  return trimmed.length > 0 ? trimmed : null;
}

/**
 * Model alias to use for all agent calls.
 * Must match a model alias registered in LiteLLM (e.g. "sonnet-4-5").
 * Override via LITELLM_MODEL env var.
 */
export const LITELLM_MODEL: string =
  normalize(process.env.LITELLM_MODEL) ?? 'sonnet-4-5';

/**
 * Creates an Anthropic SDK client whose requests are routed through the
 * Integration Hub LiteLLM proxy instead of hitting the model provider directly.
 *
 * LiteLLM exposes an Anthropic-compatible Messages API at:
 *   {LITELLM_PROXY_URL}/anthropic/v1/messages
 *
 * The Anthropic SDK honours the `baseURL` constructor option, so setting it to
 * `{LITELLM_PROXY_URL}/anthropic` makes every `client.messages.create()` call
 * go through LiteLLM — keeping all tool-use, cache_control, and streaming
 * behaviour intact without any changes to the agent code.
 *
 * Required env vars:
 *   LITELLM_PROXY_URL  – base URL of the LiteLLM proxy  (e.g. https://dev01.riai-le.accenture.com/litellm)
 *   LITELLM_API_KEY    – API key sent as Bearer token to LiteLLM
 *
 * Optional env vars:
 *   LITELLM_MODEL      – model alias in LiteLLM (default: sonnet-4-5)
 */
export function createAnthropicClient(): Anthropic {
  const proxyUrl = normalize(process.env.LITELLM_PROXY_URL);
  const apiKey   = normalize(process.env.LITELLM_API_KEY);

  if (!proxyUrl) {
    throw new Error(
      '[gwp-agents] LITELLM_PROXY_URL is not set. ' +
      'Add it to .env — e.g. LITELLM_PROXY_URL=<litellm-proxy-url>'
    );
  }
  if (!apiKey) {
    throw new Error(
      '[gwp-agents] LITELLM_API_KEY is not set. ' +
      'Add it to .env — this is the Bearer token sent to the LiteLLM proxy.'
    );
  }

  // LiteLLM Anthropic-compatible endpoint:
  //   POST {proxyUrl}/anthropic/v1/messages
  // The Anthropic SDK appends "/v1/messages" to whatever baseURL is given.
  const baseURL = `${proxyUrl.replace(/\/$/, '')}/anthropic`;

  console.log(`[gwp-agents] Anthropic client → LiteLLM proxy at ${baseURL} (model: ${LITELLM_MODEL})`);

  return new Anthropic({ apiKey, baseURL });
}
