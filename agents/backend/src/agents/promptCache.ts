import Anthropic from '@anthropic-ai/sdk';

// Strip cache_control from all existing user message blocks first, then set it
// only on the last block of the last user message. This prevents accumulating
// more than the API's 4-block cache_control limit.
export function cacheLastUserMessage(messages: Anthropic.MessageParam[]): void {
  for (const msg of messages) {
    if (msg.role !== 'user' || !Array.isArray(msg.content)) continue;
    for (const block of msg.content) {
      delete (block as any).cache_control;
    }
  }

  for (let i = messages.length - 1; i >= 0; i--) {
    if (messages[i].role !== 'user') continue;
    let content = messages[i].content;
    if (typeof content === 'string') {
      content = [{ type: 'text' as const, text: content }];
      messages[i] = { ...messages[i], content };
    }
    if (Array.isArray(content) && content.length > 0) {
      (content[content.length - 1] as any).cache_control = { type: 'ephemeral' };
    }
    break;
  }
}
