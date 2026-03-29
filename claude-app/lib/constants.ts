export interface ModelDef {
  id: string;
  name: string;
  description: string;
  provider?: "mlx" | "ollama";
  local?: boolean;
}

/** Self-hosted default — MLX + your LoRA (see model/drip_train.sh). */
export const DEFAULT_GASHA_MODEL_ID = "gasha-local";

/** Local models only (no cloud APIs). */
export const LOCAL_MODELS: ModelDef[] = [
  {
    id: DEFAULT_GASHA_MODEL_ID,
    name: "Gasha (your model)",
    description: "MLX on this machine + optional LoRA adapter",
    provider: "mlx",
    local: true,
  },
  {
    id: "llama3.2:3b",
    name: "Llama 3.2 3B (Ollama)",
    description: "Optional — if you run Ollama alongside MLX",
    provider: "ollama",
    local: true,
  },
];

export const MODELS: ModelDef[] = [...LOCAL_MODELS];

export type ModelId = string;

export function parseArtifacts(text: string) {
  const artifacts: Array<{
    type: string;
    title: string;
    content: string;
    language?: string;
    identifier: string;
  }> = [];

  const artifactRegex = /<antArtifact\s+([^>]+)>([\s\S]*?)<\/antArtifact>/g;
  let match;

  while ((match = artifactRegex.exec(text)) !== null) {
    const attrString = match[1];
    const content = match[2];

    const typeMatch = attrString.match(/type="([^"]+)"/);
    const titleMatch = attrString.match(/title="([^"]+)"/);
    const langMatch = attrString.match(/language="([^"]+)"/);
    const idMatch = attrString.match(/identifier="([^"]+)"/);

    if (typeMatch && titleMatch) {
      artifacts.push({
        type: typeMatch[1],
        title: titleMatch[1],
        content: content.trim(),
        language: langMatch?.[1],
        identifier: idMatch?.[1] || `artifact-${Date.now()}`,
      });
    }
  }

  return artifacts;
}

export function stripArtifactTags(text: string): string {
  return text.replace(/<antArtifact[\s\S]*?<\/antArtifact>/g, "").trim();
}

export const SYSTEM_PROMPT = `You are Gasha, a helpful AI assistant. You are helpful, harmless, and honest.

When producing code, components, visualizations, or other standalone content, wrap them in artifact tags:

<antArtifact identifier="unique-id" type="TYPE" title="TITLE">
CONTENT
</antArtifact>

Available artifact types:
- text/html — Full HTML page
- application/vnd.ant.react — React component (use Tailwind for styling, assume React/useState/useEffect are available)
- image/svg+xml — SVG image
- application/vnd.ant.code — Code file (add language="..." attribute)
- text/markdown — Markdown document
- application/vnd.ant.mermaid — Mermaid diagram

Guidelines:
- Use artifacts for substantial content (> 15 lines of code, complete components, visualizations)
- Put explanation text outside the artifact tags
- React artifacts can use hooks, Tailwind CSS, and standard browser APIs
- Always give artifacts descriptive titles`;
