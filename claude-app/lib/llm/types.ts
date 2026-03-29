/**
 * Unified LLM provider interface.
 *
 * Local providers (MLX, Ollama) implement this interface.
 * so the chat route can swap between them transparently.
 */

export interface LLMMessage {
  role: "system" | "user" | "assistant";
  content: string | LLMContentBlock[];
}

export interface LLMContentBlock {
  type: "text" | "image" | "document";
  text?: string;
  source?: {
    type: "base64";
    media_type: string;
    data: string;
  };
}

export interface LLMConfig {
  model: string;
  maxTokens: number;
  temperature?: number;
  topP?: number;
  stopSequences?: string[];
  systemPrompt?: string;
}

export interface LLMStreamDelta {
  type: "delta" | "done" | "error";
  delta?: string;
  tokens?: { input: number; output: number };
  error?: string;
}

export interface LLMResponse {
  content: string;
  tokens: { input: number; output: number };
  model: string;
  stopReason: string;
}

export interface ModelInfo {
  id: string;
  name: string;
  description: string;
  provider: "ollama" | "openai" | "mlx";
  contextWindow: number;
  supportsVision: boolean;
  supportsArtifacts: boolean;
  local: boolean;
}

export interface LLMProvider {
  readonly name: string;
  readonly models: ModelInfo[];

  /**
   * Stream a response token by token.
   * Yields LLMStreamDelta objects with text deltas and final token counts.
   */
  stream(
    messages: LLMMessage[],
    config: LLMConfig
  ): AsyncGenerator<LLMStreamDelta>;

  /**
   * Get a complete (non-streaming) response.
   */
  complete(messages: LLMMessage[], config: LLMConfig): Promise<LLMResponse>;

  /**
   * Estimate token count for a text string.
   * Used for context window management.
   */
  countTokens(text: string): number;

  /**
   * Check if this provider is available (API key set, Ollama running, etc.)
   */
  isAvailable(): Promise<boolean>;
}
