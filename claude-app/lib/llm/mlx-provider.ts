import type {
  LLMProvider,
  LLMMessage,
  LLMConfig,
  LLMStreamDelta,
  LLMResponse,
  ModelInfo,
} from "./types";

const MLX_SERVER_URL = process.env.MLX_SERVER_URL || "http://localhost:8080";

/**
 * Use the same model ID you passed to the MLX server.
 * Your fine-tuned LoRA model is served when you run:
 *   python -m mlx_lm server --model mlx-community/Llama-3.2-1B-Instruct-4bit --adapter-path adapters
 */
const MLX_MODEL_ID =
  process.env.MLX_MODEL_ID || "mlx-community/Llama-3.2-1B-Instruct-4bit";

export class MLXProvider implements LLMProvider {
  readonly name = "mlx";
  private baseUrl: string;

  readonly models: ModelInfo[] = [
    {
      id: "gasha-local",
      name: "Gasha (your model)",
      description: "Your MLX base + LoRA — train with model/drip_train.sh",
      provider: "mlx",
      contextWindow: 4096,
      supportsVision: false,
      supportsArtifacts: true,
      local: true,
    },
  ];

  constructor(baseUrl?: string) {
    this.baseUrl = baseUrl || MLX_SERVER_URL;
  }

  async *stream(
    messages: LLMMessage[],
    config: LLMConfig
  ): AsyncGenerator<LLMStreamDelta> {
    const formatted = this.formatMessages(messages, config);

    const response = await fetch(`${this.baseUrl}/v1/chat/completions`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        model: MLX_MODEL_ID,
        messages: formatted,
        max_tokens: config.maxTokens ?? 4096,
        temperature: config.temperature ?? 0.35,
        top_p: config.topP ?? 0.85,
        repetition_penalty: 1.15,
        repetition_context_size: 512,
        stream: true,
      }),
    });

    if (!response.ok) {
      const text = await response.text();
      yield { type: "error", error: `MLX server error: ${text}` };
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

    const inputTokens = this.countTokens(
      formatted.map((m) => m.content).join(" ")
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
    const formatted = this.formatMessages(messages, config);

    const response = await fetch(`${this.baseUrl}/v1/chat/completions`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        model: MLX_MODEL_ID,
        messages: formatted,
        max_tokens: config.maxTokens ?? 4096,
        temperature: config.temperature ?? 0.35,
        top_p: config.topP ?? 0.85,
        repetition_penalty: 1.15,
        repetition_context_size: 512,
        stream: false,
      }),
    });

    if (!response.ok) {
      throw new Error(`MLX server error: ${await response.text()}`);
    }

    const data = await response.json();
    const content = data.choices?.[0]?.message?.content || "";
    const usage = data.usage || {};

    return {
      content,
      tokens: {
        input:
          usage.prompt_tokens ||
          this.countTokens(formatted.map((m) => m.content).join(" ")),
        output:
          usage.completion_tokens || this.countTokens(content),
      },
      model: config.model,
      stopReason: data.choices?.[0]?.finish_reason || "stop",
    };
  }

  countTokens(text: string): number {
    return Math.ceil(text.length / 4);
  }

  async isAvailable(): Promise<boolean> {
    try {
      const response = await fetch(`${this.baseUrl}/health`, {
        signal: AbortSignal.timeout(2000),
      });
      return response.ok;
    } catch {
      return false;
    }
  }

  private formatMessages(
    messages: LLMMessage[],
    config: LLMConfig
  ): Array<{ role: string; content: string }> {
    const formatted: Array<{ role: string; content: string }> = [];

    if (config.systemPrompt) {
      formatted.push({ role: "system", content: config.systemPrompt });
    }

    for (const msg of messages) {
      if (msg.role === "system") {
        if (!config.systemPrompt) {
          formatted.push({
            role: "system",
            content:
              typeof msg.content === "string"
                ? msg.content
                : msg.content.find((b) => b.type === "text")?.text || "",
          });
        }
        continue;
      }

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
