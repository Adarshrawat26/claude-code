"use client";
import { useEffect, useRef, useState, useCallback } from "react";
import { useRouter } from "next/navigation";
import { useChatStore } from "@/stores/chatStore";
import { Message, Artifact, Attachment, MessageSentiment } from "@/types";
import MessageItem from "./MessageItem";
import MessageInput from "./MessageInput";
import ArtifactPanel from "../artifacts/ArtifactPanel";
import { parseArtifacts } from "@/lib/constants";
import { PanelLeftIcon } from "lucide-react";

interface ChatInterfaceProps {
  conversationId?: string;
}

const STARTER_PROMPTS = [
  { title: "Write code", subtitle: "component, algorithm, script" },
  { title: "Explain something", subtitle: "concept, data, docs" },
  { title: "Create a UI", subtitle: "dashboard, page, app" },
  { title: "Make a diagram", subtitle: "flowchart, ERD, system" },
];

export default function ChatInterface({ conversationId }: ChatInterfaceProps) {
  const router = useRouter();
  const {
    messages, setMessages, addMessage, updateMessage,
    isStreaming, setIsStreaming, isLoading, setIsLoading,
    currentArtifact, artifactPanelOpen,
    sidebarOpen, setSidebarOpen,
    selectedModel,
    setActiveConversation, addConversation, updateConversation,
    streamingContent, setStreamingContent, appendStreamingContent,
  } = useChatStore();

  const messagesEndRef = useRef<HTMLDivElement>(null);
  const abortControllerRef = useRef<AbortController | null>(null);
  const streamingMessageIdRef = useRef<string | null>(null);
  const [allArtifacts, setAllArtifacts] = useState<Artifact[]>([]);
  const [aiState, setAiState] = useState<"idle" | "thinking" | "typing" | "done">("idle");
  const aiStateResetTimeoutRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  useEffect(() => {
    if (conversationId) {
      loadConversation(conversationId);
    } else {
      setMessages([]);
      setActiveConversation(null);
    }
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [conversationId]);

  useEffect(() => {
    scrollToBottom();
  }, [messages, streamingContent]);

  useEffect(() => {
    const artifacts = messages.flatMap((m) => m.artifacts || []);
    setAllArtifacts(artifacts);
  }, [messages]);

  function scrollToBottom() {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }

  async function loadConversation(id: string) {
    setIsLoading(true);
    setMessages([]);
    try {
      const res = await fetch(`/api/conversations/${id}`);
      if (!res.ok) { router.push("/"); return; }
      const data = await res.json();
      setActiveConversation(id);

      const msgs: Message[] = data.messages.map((m: {
        id: string; role: string; content: string; createdAt: string;
        attachments?: string; artifacts?: Artifact[]; feedback?: { rating: string } | null; tokens?: number | null;
      }) => ({
        id: m.id,
        role: m.role as "user" | "assistant",
        content: m.content,
        createdAt: m.createdAt,
        attachments: m.attachments ? JSON.parse(m.attachments) : [],
        artifacts: m.artifacts || [],
        feedback: m.feedback?.rating || null,
        tokens: m.tokens,
      }));
      setMessages(msgs);
    } catch (error) {
      console.error(error);
    } finally {
      setIsLoading(false);
    }
  }

  const sendMessage = useCallback(async (content: string, attachments: Attachment[]) => {
    if (!content && attachments.length === 0) return;

    if (aiStateResetTimeoutRef.current) clearTimeout(aiStateResetTimeoutRef.current);
    setAiState("thinking");

    let activeId = conversationId;

    if (!activeId) {
      const res = await fetch("/api/conversations", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ title: "New Conversation", model: selectedModel }),
      });
      if (!res.ok) return;
      const conv = await res.json();
      activeId = conv.id;
      addConversation(conv);
      setActiveConversation(conv.id);
      router.push(`/chat/${conv.id}`);
    }

    const optimisticId = `temp-${Date.now()}`;
    const userMsg: Message = {
      id: optimisticId,
      role: "user",
      content,
      attachments,
      createdAt: new Date().toISOString(),
    };
    addMessage(userMsg);

    const streamId = `stream-${Date.now()}`;
    streamingMessageIdRef.current = streamId;
    const assistantMsg: Message = {
      id: streamId,
      role: "assistant",
      content: "",
      createdAt: new Date().toISOString(),
    };
    addMessage(assistantMsg);
    setStreamingContent("");
    setIsStreaming(true);

    abortControllerRef.current = new AbortController();

    let reachedDone = false;

    try {
      const res = await fetch("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          conversationId: activeId,
          message: content,
          attachments,
          model: selectedModel,
        }),
        signal: abortControllerRef.current.signal,
      });

      if (!res.ok) throw new Error("Failed to send message");

      const reader = res.body!.getReader();
      const decoder = new TextDecoder();
      let buffer = "";
      let fullContent = "";
      let realUserMsgId = "";
      let realAssistantMsgId = "";

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split("\n");
        buffer = lines.pop() || "";

        for (const line of lines) {
          if (!line.startsWith("data: ")) continue;
          try {
            const data = JSON.parse(line.slice(6));

            if (data.type === "message_id") {
              realUserMsgId = data.userMessageId;
              realAssistantMsgId = data.id;
              updateMessage(optimisticId, { id: realUserMsgId });
              updateMessage(streamId, { id: realAssistantMsgId });
              streamingMessageIdRef.current = realAssistantMsgId;
            }

            if (data.type === "sentiment" && data.sentiment) {
              updateMessage(realUserMsgId || optimisticId, {
                sentiment: data.sentiment as MessageSentiment,
              });
            }

            if (data.type === "title" && data.title && activeId) {
              updateConversation(activeId, { title: data.title });
            }

            if (data.type === "delta") {
              fullContent += data.delta;
              appendStreamingContent(data.delta);
              const msgId = streamingMessageIdRef.current || streamId;
              setAiState((prev) => (prev === "thinking" ? "typing" : prev));
              updateMessage(msgId, { content: fullContent });
            }

            if (data.type === "done") {
              const artifacts = data.artifacts || [];
              const msgId = streamingMessageIdRef.current || streamId;
              reachedDone = true;
              updateMessage(msgId, { content: fullContent, artifacts });
              setStreamingContent("");
              setAiState("done");
              updateConversation(activeId!, { updatedAt: new Date().toISOString() });

              if (artifacts.length > 0) {
                setAllArtifacts((prev) => [...prev, ...artifacts]);
              }

              aiStateResetTimeoutRef.current = setTimeout(() => {
                setAiState("idle");
              }, 900);
            }

            if (data.type === "error") {
              const msgId = streamingMessageIdRef.current || streamId;
              updateMessage(msgId, { content: `Error: ${data.error}` });
              setStreamingContent("");
              setAiState("idle");
            }
          } catch { /* ignore parse errors */ }
        }
      }
    } catch (error) {
      if ((error as Error).name !== "AbortError") {
        updateMessage(streamingMessageIdRef.current || streamId, {
          content: "Sorry, something went wrong. Please try again.",
        });
        setAiState("idle");
      } else {
        const msgId = streamingMessageIdRef.current || streamId;
        const currentMsg = useChatStore.getState().messages.find((m) => m.id === msgId);
        if (currentMsg && !currentMsg.content) {
          updateMessage(msgId, { content: "[Stopped]" });
        }
        setAiState("idle");
      }
    } finally {
      setIsStreaming(false);
      setStreamingContent("");
      streamingMessageIdRef.current = null;
      if (!reachedDone) setAiState("idle");
    }
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [conversationId, selectedModel]);

  function stopStreaming() {
    abortControllerRef.current?.abort();
    setIsStreaming(false);
  }

  async function regenerateLast() {
    const lastUserMsg = [...messages].reverse().find((m) => m.role === "user");
    const lastAssistantMsg = messages[messages.length - 1];
    if (!lastUserMsg || lastAssistantMsg?.role !== "assistant") return;

    setMessages(messages.slice(0, -1));
    await sendMessage(lastUserMsg.content, lastUserMsg.attachments || []);
  }

  function handleEdit(messageId: string, newContent: string) {
    const msgIndex = messages.findIndex((m) => m.id === messageId);
    if (msgIndex === -1) return;
    setMessages(messages.slice(0, msgIndex));
    sendMessage(newContent, messages[msgIndex].attachments || []);
  }

  const isNewChat = !conversationId && messages.length === 0;

  return (
    <div className="flex h-full bg-[#0a0a0a] overflow-hidden">
      <div className="flex flex-col flex-1 min-w-0">
        {/* Top bar */}
        <div className="flex items-center gap-3 px-4 py-2.5 border-b border-white/[0.04] shrink-0">
          {!sidebarOpen && (
            <button
              onClick={() => setSidebarOpen(true)}
              className="p-1.5 rounded-md hover:bg-white/[0.06] text-neutral-500 hover:text-neutral-300"
            >
              <PanelLeftIcon className="w-4 h-4" />
            </button>
          )}
          <h1 className="text-xs font-medium text-neutral-500 truncate">
            {isNewChat ? "New conversation" : (
              useChatStore.getState().conversations.find(
                (c) => c.id === conversationId
              )?.title || "Chat"
            )}
          </h1>
        </div>

        {/* Messages */}
        <div className="flex-1 overflow-y-auto px-4 py-6">
          <div className="max-w-2xl mx-auto">
            {isNewChat && !isLoading && (
              <div className="text-center py-20">
                <h2 className="text-lg font-medium text-neutral-300 mb-1">What can I help with?</h2>
                <p className="text-neutral-600 text-sm mb-10">Ask anything. I can code, explain, create, and more.</p>
                <div className="grid grid-cols-2 gap-2 max-w-md mx-auto">
                  {STARTER_PROMPTS.map((p) => (
                    <button
                      key={p.title}
                      onClick={() => sendMessage(`${p.title}: `, [])}
                      className="bg-white/[0.03] hover:bg-white/[0.06] border border-white/[0.04] hover:border-white/[0.08] rounded-lg px-3 py-2.5 text-left"
                    >
                      <p className="text-xs font-medium text-neutral-300">{p.title}</p>
                      <p className="text-[10px] text-neutral-600 mt-0.5">{p.subtitle}</p>
                    </button>
                  ))}
                </div>
              </div>
            )}

            {isLoading && (
              <div className="flex items-center justify-center py-12">
                <div className="w-5 h-5 border-2 border-violet-500 border-t-transparent rounded-full animate-spin" />
              </div>
            )}

            {messages.map((msg, i) => (
              <MessageItem
                key={msg.id}
                message={msg}
                assistantAiState={i === messages.length - 1 && msg.role === "assistant" ? aiState : undefined}
                isLast={i === messages.length - 1 && msg.role === "assistant"}
                onRegenerate={i === messages.length - 1 && msg.role === "assistant" ? regenerateLast : undefined}
                onEdit={msg.role === "user" ? (content) => handleEdit(msg.id, content) : undefined}
              />
            ))}

            <div ref={messagesEndRef} />
          </div>
        </div>

        {/* Input */}
        <div className="px-4 pb-4 shrink-0">
          <div className="max-w-2xl mx-auto">
            <MessageInput
              onSend={sendMessage}
              onStop={stopStreaming}
              disabled={isLoading}
            />
          </div>
        </div>
      </div>

      {/* Artifact panel */}
      {artifactPanelOpen && currentArtifact && (
        <div className="w-[45%] shrink-0 border-l border-white/[0.04]">
          <ArtifactPanel
            artifact={currentArtifact}
            allArtifacts={allArtifacts}
          />
        </div>
      )}
    </div>
  );
}
