import type { LLMMessage, LLMConfig } from "./types";
import { getRouter } from "./router";

/**
 * Context window manager.
 *
 * Handles different context limits (local MLX / Ollama are small windows).
 *
 * Strategy: sliding window with rolling summarization.
 * When conversation history exceeds 70% of the context limit,
 * older messages get compressed into a summary prefix.
 */

interface ContextConfig {
  /** Maximum context tokens for this provider/model. */
  maxContextTokens: number;
  /** Percentage of context to fill before summarizing. 0-1. */
  fillThreshold: number;
  /** Max tokens for the summary of old messages. */
  summaryMaxTokens: number;
  /** Reserve tokens for the response. */
  responseReserve: number;
}

const DEFAULT_CONFIGS: Record<string, ContextConfig> = {
  mlx: {
    maxContextTokens: 4096,
    fillThreshold: 0.70,
    summaryMaxTokens: 200,
    responseReserve: 2048,
  },
  ollama: {
    maxContextTokens: 8192,
    fillThreshold: 0.70,
    summaryMaxTokens: 200,
    responseReserve: 2048,
  },
};

function getContextConfig(model: string): ContextConfig {
  const router = getRouter();
  const info = router.getModelInfo(model);

  if (info?.local) {
    const base =
      info.provider === "mlx" ? DEFAULT_CONFIGS.mlx : DEFAULT_CONFIGS.ollama;
    return {
      ...base,
      maxContextTokens: info.contextWindow || base.maxContextTokens,
    };
  }

  return DEFAULT_CONFIGS.mlx;
}

function estimateTokens(text: string): number {
  return Math.ceil(text.length / 4);
}

function messageTokens(msg: LLMMessage): number {
  if (typeof msg.content === "string") {
    return estimateTokens(msg.content) + 4; // role overhead
  }
  const textContent = msg.content
    .filter((b) => b.type === "text")
    .map((b) => b.text || "")
    .join("");
  // Images are ~1000 tokens each
  const imageCount = msg.content.filter((b) => b.type === "image").length;
  return estimateTokens(textContent) + imageCount * 1000 + 4;
}

/**
 * Build a summary message from older conversation turns.
 * Used as a prefix when the context window is too small.
 */
function buildSummaryMessage(messages: LLMMessage[]): string {
  const parts: string[] = ["[Conversation summary of earlier messages:]"];

  for (const msg of messages) {
    const text =
      typeof msg.content === "string"
        ? msg.content
        : msg.content
            .filter((b) => b.type === "text")
            .map((b) => b.text)
            .join(" ");

    // Truncate each message to ~100 chars for the summary
    const truncated = text.length > 150 ? text.slice(0, 150) + "..." : text;
    parts.push(`${msg.role}: ${truncated}`);
  }

  return parts.join("\n");
}

/**
 * Fit messages into the context window for the target model.
 *
 * Returns a new messages array that fits within the token budget,
 * with older messages summarized if necessary.
 */
export function fitToContextWindow(
  messages: LLMMessage[],
  config: LLMConfig
): LLMMessage[] {
  const ctxConfig = getContextConfig(config.model);
  const tokenBudget =
    ctxConfig.maxContextTokens * ctxConfig.fillThreshold -
    ctxConfig.responseReserve;

  // System prompt tokens
  const systemTokens = config.systemPrompt
    ? estimateTokens(config.systemPrompt)
    : 0;

  let availableTokens = tokenBudget - systemTokens;

  // Calculate tokens per message
  const tokenCounts = messages.map((m) => messageTokens(m));
  const totalTokens = tokenCounts.reduce((a, b) => a + b, 0);

  // If everything fits, return as-is
  if (totalTokens <= availableTokens) {
    return messages;
  }

  // Strategy: keep the most recent messages, summarize the oldest
  // Always keep at least the last 4 messages (2 turns)
  const minKeep = Math.min(4, messages.length);
  const result: LLMMessage[] = [];

  // Work backwards from the end, accumulating tokens
  let keptTokens = 0;
  let cutIndex = messages.length;

  for (let i = messages.length - 1; i >= 0; i--) {
    if (keptTokens + tokenCounts[i] > availableTokens - ctxConfig.summaryMaxTokens) {
      if (messages.length - i > minKeep) {
        cutIndex = i + 1;
        break;
      }
    }
    keptTokens += tokenCounts[i];
  }

  // If we need to cut, summarize the old messages
  if (cutIndex > 0 && cutIndex < messages.length) {
    const oldMessages = messages.slice(0, cutIndex);
    const summary = buildSummaryMessage(oldMessages);

    result.push({
      role: "system",
      content: summary,
    });
  }

  // Add the kept recent messages
  result.push(...messages.slice(cutIndex));

  return result;
}

/**
 * Generate a condensed summary of a conversation for persistent memory.
 * Called after a conversation ends or at periodic checkpoints.
 */
export async function summarizeConversation(
  messages: LLMMessage[]
): Promise<string> {
  const router = getRouter();

  const conversationText = messages
    .map((m) => {
      const text =
        typeof m.content === "string"
          ? m.content
          : m.content
              .filter((b) => b.type === "text")
              .map((b) => b.text)
              .join(" ");
      return `${m.role}: ${text.slice(0, 300)}`;
    })
    .join("\n");

  try {
    const response = await router.complete(
      [
        {
          role: "user",
          content: `Summarize this conversation in 2-3 sentences, focusing on what the user asked for and what was accomplished:\n\n${conversationText.slice(0, 4000)}`,
        },
      ],
      {
        model: "claude-haiku-4-5-20251001",
        maxTokens: 150,
        temperature: 0,
      }
    );
    return response.content;
  } catch {
    // Fallback: simple extractive summary
    const userMessages = messages
      .filter((m) => m.role === "user")
      .map((m) => (typeof m.content === "string" ? m.content : ""))
      .filter((t) => t.length > 0);

    return userMessages
      .slice(0, 3)
      .map((m) => m.slice(0, 100))
      .join("; ");
  }
}

/**
 * Count total tokens in a message array.
 */
export function countTotalTokens(messages: LLMMessage[]): number {
  return messages.reduce((total, msg) => total + messageTokens(msg), 0);
}
