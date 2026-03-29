import type { LLMProvider, LLMMessage, LLMConfig, LLMStreamDelta, LLMResponse, ModelInfo } from "./types";
import { OllamaProvider } from "./ollama-provider";
import { MLXProvider } from "./mlx-provider";

/** Default model ID for self-hosted Gasha (MLX + your LoRA). */
export const DEFAULT_GASHA_MODEL_ID = "gasha-local";

/**
 * Routes requests to local providers only (no cloud APIs).
 *
 * - gasha-local → MLX (your trained model on Apple Silicon)
 * - llama*, mistral*, etc. → Ollama (optional second local runtime)
 */
class LLMRouter implements LLMProvider {
  readonly name = "router";
  private ollama: OllamaProvider;
  private mlx: MLXProvider;
  private _ollamaAvailable: boolean | null = null;
  private _mlxAvailable: boolean | null = null;

  constructor() {
    this.ollama = new OllamaProvider();
    this.mlx = new MLXProvider();
  }

  get models(): ModelInfo[] {
    return [...this.mlx.models, ...this.ollama.models];
  }

  async *stream(
    messages: LLMMessage[],
    config: LLMConfig
  ): AsyncGenerator<LLMStreamDelta> {
    const provider = this.resolveProvider(config.model);
    yield* provider.stream(messages, config);
  }

  async complete(
    messages: LLMMessage[],
    config: LLMConfig
  ): Promise<LLMResponse> {
    const provider = this.resolveProvider(config.model);
    return provider.complete(messages, config);
  }

  countTokens(text: string): number {
    return Math.ceil(text.length / 4);
  }

  async isAvailable(): Promise<boolean> {
    const [ollamaOk, mlxOk] = await Promise.all([
      this.ollama.isAvailable(),
      this.mlx.isAvailable(),
    ]);
    this._ollamaAvailable = ollamaOk;
    this._mlxAvailable = mlxOk;
    return ollamaOk || mlxOk;
  }

  async getAvailableModels(): Promise<ModelInfo[]> {
    const available: ModelInfo[] = [];

    const mlxOk = await this.mlx.isAvailable();
    if (mlxOk) {
      available.push(...this.mlx.models);
    }

    if (await this.ollama.isAvailable()) {
      const ollamaModels = await this.ollama.fetchAvailableModels();
      const ollamaList =
        ollamaModels.length > 0 ? ollamaModels : this.ollama.models;
      available.push(
        ...ollamaList.filter((m) => !(mlxOk && m.id === DEFAULT_GASHA_MODEL_ID))
      );
    }

    return available;
  }

  getProvider(model: string): LLMProvider {
    return this.resolveProvider(model);
  }

  getModelInfo(model: string): ModelInfo | undefined {
    return this.models.find((m) => m.id === model);
  }

  private resolveProvider(model: string): LLMProvider {
    if (model === DEFAULT_GASHA_MODEL_ID || model === "claude-local") {
      return this.mlx;
    }

    if (
      model.startsWith("local-") ||
      model.startsWith("llama") ||
      model.startsWith("mistral") ||
      model.startsWith("phi") ||
      model.startsWith("qwen") ||
      model.startsWith("gemma")
    ) {
      return this.ollama;
    }

    // Legacy DB rows may still reference removed cloud IDs — use your MLX model.
    return this.mlx;
  }
}

let _router: LLMRouter | null = null;

export function getRouter(): LLMRouter {
  if (!_router) {
    _router = new LLMRouter();
  }
  return _router;
}

export type { LLMRouter };
