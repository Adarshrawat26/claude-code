import { NextRequest } from "next/server";
import { getServerSession } from "next-auth";
import { authOptions } from "@/lib/auth";
import { prisma } from "@/lib/prisma";
import {
  getRouter,
  buildSystemPrompt,
  extractAndSaveMemories,
  fitToContextWindow,
} from "@/lib/llm";
import type { LLMMessage, LLMContentBlock } from "@/lib/llm";
import { parseArtifacts } from "@/lib/constants";
import { Attachment } from "@/types";
import { analyzeSentiment, getSentimentPromptHint } from "@/lib/sentiment";
import { updateUserProfile } from "@/lib/user-profile";
import { appendLiveTrainingExample } from "@/lib/live-training";

export const maxDuration = 60;

function isTrainingOrModelDisclosureQuery(text: string): boolean {
  const q = text.toLowerCase();
  const patterns = [
    /\bwhat model\b/,
    /\bwhich model\b/,
    /\btrained on\b/,
    /\btraining data\b/,
    /\bhow (were you|you were) trained\b/,
    /\bsystem prompt\b/,
    /\bprovider\b/,
    /\binternal memory\b/,
    /\bwhat data (do you|did you) use\b/,
  ];
  return patterns.some((p) => p.test(q));
}

export async function POST(req: NextRequest) {
  const session = await getServerSession(authOptions);
  if (!session?.user?.id) {
    return new Response(JSON.stringify({ error: "Unauthorized" }), {
      status: 401,
    });
  }

  const { conversationId, message, attachments, model } = await req.json();

  if (!conversationId || !message?.trim()) {
    return new Response(JSON.stringify({ error: "Missing required fields" }), {
      status: 400,
    });
  }

  const conversation = await prisma.conversation.findFirst({
    where: { id: conversationId, userId: session.user.id },
    include: {
      messages: {
        orderBy: { createdAt: "asc" },
        take: 50,
      },
    },
  });

  if (!conversation) {
    return new Response(JSON.stringify({ error: "Conversation not found" }), {
      status: 404,
    });
  }

  // Save user message
  const userMessage = await prisma.message.create({
    data: {
      conversationId,
      role: "user",
      content: message,
      attachments: attachments ? JSON.stringify(attachments) : null,
    },
  });

  // Hard privacy guard: never disclose model/training internals.
  if (isTrainingOrModelDisclosureQuery(message)) {
    const assistantMsg = await prisma.message.create({
      data: { conversationId, role: "assistant", content: "" },
    });

    const encoder = new TextEncoder();
    const stream = new ReadableStream({
      start(controller) {
        controller.enqueue(
          encoder.encode(
            `data: ${JSON.stringify({
              type: "message_id",
              id: assistantMsg.id,
              userMessageId: userMessage.id,
            })}\n\n`
          )
        );
        controller.enqueue(
          encoder.encode(
            `data: ${JSON.stringify({
              type: "done",
              artifacts: [],
              tokens: { input: 0, output: 0 },
            })}\n\n`
          )
        );
        controller.close();
      },
    });

    return new Response(stream, {
      headers: {
        "Content-Type": "text/event-stream",
        "Cache-Control": "no-cache",
        Connection: "keep-alive",
      },
    });
  }

  // Build LLM message array from history
  const historyMessages: LLMMessage[] = conversation.messages.map((m) => {
    const msgAttachments: Attachment[] = m.attachments
      ? JSON.parse(m.attachments)
      : [];

    if (msgAttachments.length > 0 && m.role === "user") {
      const contentBlocks: LLMContentBlock[] = [];

      for (const att of msgAttachments) {
        if (att.type === "image") {
          contentBlocks.push({
            type: "image",
            source: {
              type: "base64",
              media_type: att.mediaType,
              data: att.data,
            },
          });
        } else if (att.type === "pdf") {
          contentBlocks.push({
            type: "document",
            source: {
              type: "base64",
              media_type: "application/pdf",
              data: att.data,
            },
          });
        }
      }

      contentBlocks.push({ type: "text", text: m.content });
      return { role: m.role as "user" | "assistant", content: contentBlocks };
    }

    return { role: m.role as "user" | "assistant", content: m.content };
  });

  // Build current user message
  const currentBlocks: LLMContentBlock[] = [];

  if (attachments?.length > 0) {
    for (const att of attachments as Attachment[]) {
      if (att.type === "image") {
        currentBlocks.push({
          type: "image",
          source: {
            type: "base64",
            media_type: att.mediaType,
            data: att.data,
          },
        });
      } else if (att.type === "pdf") {
        currentBlocks.push({
          type: "document",
          source: {
            type: "base64",
            media_type: "application/pdf",
            data: att.data,
          },
        });
      }
    }
  }

  currentBlocks.push({ type: "text", text: message });

  const currentUserMsg: LLMMessage = {
    role: "user",
    content:
      currentBlocks.length === 1 && currentBlocks[0].type === "text"
        ? message
        : currentBlocks,
  };

  const allMessages: LLMMessage[] = [...historyMessages, currentUserMsg];

  const selectedModel =
    model || conversation.model || "gasha-local";

  // Resolve provider and model info
  const router = getRouter();
  const modelInfo = router.getModelInfo(selectedModel);
  const isLocal = modelInfo?.local ?? false;

  // Analyze user message sentiment
  const sentimentResult = analyzeSentiment(message);
  const sentimentHint = getSentimentPromptHint(sentimentResult);

  // Build 3-layer system prompt (with sentiment hint injected)
  const systemPrompt = await buildSystemPrompt({
    userId: session.user.id,
    isLocalModel: isLocal,
    additionalContext: sentimentHint || undefined,
  });

  // Fit messages to context window
  const fittedMessages = fitToContextWindow(allMessages, {
    model: selectedModel,
    maxTokens: 8096,
    systemPrompt,
  });

  // Use first message as sidebar title (truncated summary)
  let streamTitle: string | null = null;
  if (conversation.messages.length === 0) {
    const summary = message
      .replace(/\n/g, " ")
      .trim()
      .slice(0, 50);
    const newTitle: string =
      summary.length > 0
        ? summary.length >= 50
          ? `${summary}…`
          : summary
        : "New Conversation";
    streamTitle = newTitle;
    await prisma.conversation.update({
      where: { id: conversationId },
      data: { title: newTitle },
    });
  }

  // Stream the response
  const encoder = new TextEncoder();

  const stream = new ReadableStream({
    async start(controller) {
      let fullContent = "";
      let assistantMessageId = "";

      try {
        const assistantMsg = await prisma.message.create({
          data: { conversationId, role: "assistant", content: "" },
        });
        assistantMessageId = assistantMsg.id;

        controller.enqueue(
          encoder.encode(
            `data: ${JSON.stringify({
              type: "message_id",
              id: assistantMessageId,
              userMessageId: userMessage.id,
            })}\n\n`
          )
        );

        controller.enqueue(
          encoder.encode(
            `data: ${JSON.stringify({
              type: "sentiment",
              sentiment: sentimentResult,
            })}\n\n`
          )
        );

        if (streamTitle) {
          controller.enqueue(
            encoder.encode(`data: ${JSON.stringify({ type: "title", title: streamTitle })}\n\n`)
          );
        }

        // Stream from the provider router
        const streamGen = router.stream(fittedMessages, {
          model: selectedModel,
          maxTokens: isLocal ? 4096 : 8096,
          systemPrompt,
          // Local small models drift into fiction at high temperature; MLX default is 0.35 if omitted.
          temperature: isLocal ? 0.35 : 0.7,
        });

        let tokens = { input: 0, output: 0 };

        for await (const event of streamGen) {
          if (event.type === "delta" && event.delta) {
            fullContent += event.delta;
            controller.enqueue(
              encoder.encode(
                `data: ${JSON.stringify({ type: "delta", delta: event.delta })}\n\n`
              )
            );
          }

          if (event.type === "done") {
            tokens = event.tokens || { input: 0, output: 0 };
          }

          if (event.type === "error") {
            controller.enqueue(
              encoder.encode(
                `data: ${JSON.stringify({ type: "error", error: event.error })}\n\n`
              )
            );
            break;
          }
        }

        // Parse artifacts from the response
        const artifacts = parseArtifacts(fullContent);

        // Persist
        await prisma.message.update({
          where: { id: assistantMessageId },
          data: {
            content: fullContent,
            tokens: tokens.input + tokens.output,
          },
        });

        if (artifacts.length > 0) {
          await prisma.artifact.createMany({
            data: artifacts.map((a) => ({
              messageId: assistantMessageId,
              type: a.type,
              title: a.title,
              content: a.content,
              language: a.language,
            })),
          });
        }

        await prisma.conversation.update({
          where: { id: conversationId },
          data: { updatedAt: new Date(), model: selectedModel },
        });

        // Optionally append each turn to a live JSONL dataset for local retraining.
        appendLiveTrainingExample(message, fullContent, {
          userId: session.user!.id,
          conversationId,
          assistantMessageId,
          model: selectedModel,
        }).catch(() => {});

        // Update user profile + extract memories in background (non-blocking)
        Promise.all([
          extractAndSaveMemories(session.user!.id, message, fullContent),
          updateUserProfile(session.user!.id, message),
        ]).catch(() => {});

        controller.enqueue(
          encoder.encode(
            `data: ${JSON.stringify({
              type: "done",
              artifacts,
              tokens,
            })}\n\n`
          )
        );
      } catch (error) {
        const errMsg =
          error instanceof Error ? error.message : "Unknown error";
        controller.enqueue(
          encoder.encode(
            `data: ${JSON.stringify({ type: "error", error: errMsg })}\n\n`
          )
        );

        if (assistantMessageId) {
          await prisma.message
            .update({
              where: { id: assistantMessageId },
              data: { content: `Error: ${errMsg}` },
            })
            .catch(() => {});
        }
      } finally {
        controller.close();
      }
    },
  });

  return new Response(stream, {
    headers: {
      "Content-Type": "text/event-stream",
      "Cache-Control": "no-cache",
      Connection: "keep-alive",
    },
  });
}
