import { appendFile, mkdir, readFile, stat } from "fs/promises";
import path from "path";

type LiveTrainingMeta = {
  userId?: string;
  conversationId?: string;
  assistantMessageId?: string;
  model?: string;
};

const LIVE_TRAINING_ENABLED =
  process.env.LIVE_TRAINING_ENABLED === "1" ||
  process.env.LIVE_TRAINING_ENABLED === "true";

const DEFAULT_TRAINING_PATH = path.join(process.cwd(), "model", "data", "live_train.jsonl");
const LIVE_TRAINING_PATH = process.env.LIVE_TRAINING_PATH || DEFAULT_TRAINING_PATH;

function normalizeText(input: string): string {
  return input.replace(/\r\n/g, "\n").trim();
}

export async function appendLiveTrainingExample(
  userText: string,
  assistantText: string,
  meta: LiveTrainingMeta = {}
): Promise<void> {
  if (!LIVE_TRAINING_ENABLED) return;

  const user = normalizeText(userText);
  const assistant = normalizeText(assistantText);

  // Skip empty or tiny turns to reduce noise in continual training data.
  if (user.length < 3 || assistant.length < 3) return;

  const record = {
    messages: [
      { role: "user", content: user },
      { role: "assistant", content: assistant },
    ],
    meta: {
      source: "live-chat",
      createdAt: new Date().toISOString(),
      ...meta,
    },
  };

  const outputDir = path.dirname(LIVE_TRAINING_PATH);
  await mkdir(outputDir, { recursive: true });
  await appendFile(LIVE_TRAINING_PATH, `${JSON.stringify(record)}\n`, "utf8");
}

export async function getTrainingStats(): Promise<{
  path: string;
  enabled: boolean;
  lineCount: number;
  bytes: number;
}> {
  let bytes = 0;
  let lineCount = 0;
  try {
    const s = await stat(LIVE_TRAINING_PATH);
    bytes = s.size;
    const text = await readFile(LIVE_TRAINING_PATH, "utf8");
    lineCount = text ? text.split("\n").filter((l) => l.trim()).length : 0;
  } catch {
    // file missing is fine
  }
  return {
    path: LIVE_TRAINING_PATH,
    enabled: LIVE_TRAINING_ENABLED,
    lineCount,
    bytes,
  };
}
