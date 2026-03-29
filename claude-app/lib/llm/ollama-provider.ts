import type {
  LLMProvider,
  LLMMessage,
  LLMConfig,
  LLMStreamDelta,
  LLMResponse,
  ModelInfo,
} from "./types";

const OLLAMA_BASE_URL = process.env.OLLAMA_BASE_URL || process.env.OLLAMA_URL || "http://localhost:11434";

export class OllamaProvider implements LLMProvider {
  readonly name = "ollama";
  private baseUrl: string;
  private _models: ModelInfo[] | null = null;

  readonly models: ModelInfo[] = [
    {
      id: "gasha-local",
      name: "Gasha (Ollama)",
      description: "Same id as MLX path — use if you serve this name in Ollama",
      provider: "ollama",
      contextWindow: 8192,
      supportsVision: false,
      supportsArtifacts: true,
      local: true,
    },
    {
      id: "llama3.2:3b",
      name: "Llama 3.2 3B",
      description: "Meta's compact open model",
      provider: "ollama",
      contextWindow: 8192,
      supportsVision: false,
      supportsArtifacts: false,
      local: true,
    },
  ];

  constructor(baseUrl?: string) {
    this.baseUrl = baseUrl || OLLAMA_BASE_URL;
  }

  async *stream(
    messages: LLMMessage[],
    config: LLMConfig
  ): AsyncGenerator<LLMStreamDelta> {
    const ollamaMessages = this.formatMessages(messages, config);

    const response = await fetch(`${this.baseUrl}/v1/chat/completions`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        model: config.model,
        messages: ollamaMessages,
        max_tokens: config.maxTokens,
        temperature: config.temperature ?? 0.7,
        top_p: config.topP ?? 0.9,
        stream: true,
      }),
    });

    if (!response.ok) {
      const text = await response.text();
      yield { type: "error", error: `Ollama error: ${text}` };
      return;
    }

    const reader = response.body!.getReader();
    const decoder = new TextDecoder();
    let buffer = "";
    let totalContent = "";

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;

      buffer += decoder.decode(value, { stream: true });
      const lines = buffer.split("\n");
      buffer = lines.pop() || "";

      for (const line of lines) {
        if (!line.startsWith("data: ")) continue;
        const data = line.slice(6).trim();
        if (data === "[DONE]") continue;

        try {
          const parsed = JSON.parse(data);
          const delta = parsed.choices?.[0]?.delta?.content;
          if (delta) {
            totalContent += delta;
            yield { type: "delta", delta };
          }
        } catch {
          // skip malformed chunks
        }
      }
    }

    // Estimate tokens (Ollama's OpenAI-compat API doesn't always return usage)
    const inputTokens = this.countTokens(
      ollamaMessages.map((m) => m.content).join(" ")
    );
    const outputTokens = this.countTokens(totalContent);

    yield {
      type: "done",
      tokens: { input: inputTokens, output: outputTokens },
    };
  }

  async complete(
    messages: LLMMessage[],
    config: LLMConfig
  ): Promise<LLMResponse> {
    const ollamaMessages = this.formatMessages(messages, config);

    const response = await fetch(`${this.baseUrl}/v1/chat/completions`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        model: config.model,
        messages: ollamaMessages,
        max_tokens: config.maxTokens,
        temperature: config.temperature ?? 0.7,
        top_p: config.topP ?? 0.9,
        stream: false,
      }),
    });

    if (!response.ok) {
      throw new Error(`Ollama error: ${await response.text()}`);
    }

    const data = await response.json();
    const content = data.choices?.[0]?.message?.content || "";
    const usage = data.usage || {};

    return {
      content,
      tokens: {
        input: usage.prompt_tokens || this.countTokens(ollamaMessages.map((m) => m.content).join(" ")),
        output: usage.completion_tokens || this.countTokens(content),
      },
      model: config.model,
      stopReason: data.choices?.[0]?.finish_reason || "stop",
    };
  }

  countTokens(text: string): number {
    // Llama tokenizer averages ~4 chars per token
    return Math.ceil(text.length / 4);
  }

  async isAvailable(): Promise<boolean> {
    try {
      const response = await fetch(`${this.baseUrl}/api/tags`, {
        signal: AbortSignal.timeout(2000),
      });
      return response.ok;
    } catch {
      return false;
    }
  }

  /**
   * Fetch the actual list of models from the running Ollama instance.
   */
  async fetchAvailableModels(): Promise<ModelInfo[]> {
    try {
      const response = await fetch(`${this.baseUrl}/api/tags`);
      if (!response.ok) return [];

      const data = await response.json();
      const models: ModelInfo[] = (data.models || []).map(
        (m: { name: string; size: number; details?: { parameter_size?: string } }) => ({
          id: m.name,
          name: m.name.replace(/:latest$/, ""),
          description: `${m.details?.parameter_size || "?"} parameters, ${(m.size / 1e9).toFixed(1)}GB`,
          provider: "ollama" as const,
          contextWindow: m.name.includes("gasha-local") ? 8192 : 4096,
          supportsVision: false,
          supportsArtifacts: m.name.includes("gasha-local"),
          local: true,
        })
      );

      this._models = models;
      return models;
    } catch {
      return [];
    }
  }

  private formatMessages(
    messages: LLMMessage[],
    config: LLMConfig
  ): Array<{ role: string; content: string }> {
    const formatted: Array<{ role: string; content: string }> = [];

    // Inject system prompt
    if (config.systemPrompt) {
      formatted.push({ role: "system", content: config.systemPrompt });
    }

    for (const msg of messages) {
      if (msg.role === "system") {
        if (!config.systemPrompt) {
          formatted.push({
            role: "system",
            content: typeof msg.content === "string"
              ? msg.content
              : msg.content.find((b) => b.type === "text")?.text || "",
          });
        }
        continue;
      }

      // Ollama's OpenAI-compat API only supports text content
      const text =
        typeof msg.content === "string"
          ? msg.content
          : msg.content
              .filter((b) => b.type === "text")
              .map((b) => b.text)
              .join("\n");

      formatted.push({ role: msg.role, content: text });
    }

    return formatted;
  }
}
