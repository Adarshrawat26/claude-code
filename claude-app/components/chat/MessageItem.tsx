"use client";
import { useState } from "react";
import { motion } from "framer-motion";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import rehypeHighlight from "rehype-highlight";
import { Message, Artifact, MessageSentiment } from "@/types";
import { useChatStore } from "@/stores/chatStore";
import {
  CopyIcon,
  ThumbsUpIcon,
  ThumbsDownIcon,
  RotateCcwIcon,
  PencilIcon,
  CheckIcon,
  CodeIcon,
  ExternalLinkIcon,
  SparklesIcon,
  UserIcon,
} from "lucide-react";

type AiState = "idle" | "thinking" | "typing" | "done";

interface MessageItemProps {
  message: Message;
  onRegenerate?: () => void;
  onEdit?: (content: string) => void;
  isLast?: boolean;
  assistantAiState?: AiState;
}

export default function MessageItem({ message, onRegenerate, onEdit, isLast, assistantAiState }: MessageItemProps) {
  const { setCurrentArtifact, setArtifactPanelOpen } = useChatStore();
  const [copied, setCopied] = useState(false);
  const [feedback, setFeedback] = useState<"up" | "down" | null>(
    (message.feedback as "up" | "down" | null) ?? null
  );
  const [isEditing, setIsEditing] = useState(false);
  const [editContent, setEditContent] = useState(message.content);

  const isUser = message.role === "user";

  function copyMessage() {
    navigator.clipboard.writeText(message.content);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  }

  async function submitFeedback(rating: "up" | "down") {
    const newRating = feedback === rating ? null : rating;
    setFeedback(newRating);
    if (newRating) {
      await fetch("/api/feedback", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ messageId: message.id, rating: newRating }),
      });
    }
  }

  function submitEdit() {
    if (editContent.trim() && onEdit) {
      onEdit(editContent.trim());
    }
    setIsEditing(false);
  }

  function openArtifact(artifact: Artifact) {
    setCurrentArtifact(artifact);
    setArtifactPanelOpen(true);
  }

  const displayContent = message.content.replace(/<antArtifact[\s\S]*?<\/antArtifact>/g, "").trim();

  if (isUser) {
    return (
      <div className="flex justify-end gap-2.5 group mb-5">
        <div className="max-w-[75%] relative">
          {isEditing ? (
            <div className="flex flex-col gap-2">
              <textarea
                autoFocus
                value={editContent}
                onChange={(e) => setEditContent(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === "Enter" && !e.shiftKey) {
                    e.preventDefault();
                    submitEdit();
                  }
                  if (e.key === "Escape") setIsEditing(false);
                }}
                className="w-full bg-[#141414] border border-violet-500/30 rounded-xl px-3 py-2.5 text-neutral-200 text-sm resize-none focus:outline-none focus:border-violet-500/60 min-h-[70px]"
                rows={3}
              />
              <div className="flex justify-end gap-1.5">
                <button
                  onClick={() => setIsEditing(false)}
                  className="px-2.5 py-1 rounded-md text-xs text-neutral-500 hover:text-neutral-300 hover:bg-white/[0.06]"
                >
                  Cancel
                </button>
                <button
                  onClick={submitEdit}
                  className="px-2.5 py-1 rounded-md text-xs bg-violet-600 hover:bg-violet-500 text-white flex items-center gap-1"
                >
                  <CheckIcon className="w-3 h-3" /> Send
                </button>
              </div>
            </div>
          ) : (
            <>
              {message.attachments && message.attachments.length > 0 && (
                <div className="flex flex-wrap gap-1.5 mb-1.5 justify-end">
                  {message.attachments.map((att, i) => (
                    <div key={i} className="bg-white/[0.06] rounded-md px-2 py-1 text-[10px] text-neutral-400 flex items-center gap-1">
                      {att.type === "image" ? (
                        // eslint-disable-next-line @next/next/no-img-element
                        <img
                          src={`data:${att.mediaType};base64,${att.data}`}
                          alt={att.name}
                          className="w-28 h-28 object-cover rounded-lg"
                        />
                      ) : (
                        <>
                          <CodeIcon className="w-3 h-3" />
                          {att.name}
                        </>
                      )}
                    </div>
                  ))}
                </div>
              )}
              <div className="bg-[#1c1c1c] rounded-xl px-3.5 py-2.5 text-neutral-200 text-sm leading-relaxed whitespace-pre-wrap">
                {message.content}
              </div>
              <div className="opacity-0 group-hover:opacity-100 flex items-center justify-end gap-0.5 mt-1">
                {message.sentiment && message.sentiment.sentiment !== "neutral" && (
                  <SentimentBadge sentiment={message.sentiment} />
                )}
                <button
                  onClick={() => setIsEditing(true)}
                  className="p-1 rounded hover:bg-white/[0.06] text-neutral-600 hover:text-neutral-400"
                  title="Edit"
                >
                  <PencilIcon className="w-3 h-3" />
                </button>
                <button
                  onClick={copyMessage}
                  className="p-1 rounded hover:bg-white/[0.06] text-neutral-600 hover:text-neutral-400"
                  title="Copy"
                >
                  {copied ? <CheckIcon className="w-3 h-3 text-emerald-400" /> : <CopyIcon className="w-3 h-3" />}
                </button>
              </div>
            </>
          )}
        </div>
        <ChatAvatar role="user" />
      </div>
    );
  }

  return (
    <div className="flex gap-2.5 mb-5 group">
      <ChatAvatar role="assistant" aiState={assistantAiState ?? "idle"} />

      <div className="flex-1 min-w-0">
        <div className="prose prose-invert prose-sm max-w-none text-neutral-400">
          <ReactMarkdown
            remarkPlugins={[remarkGfm]}
            rehypePlugins={[rehypeHighlight]}
            components={{
              code({ className, children, ...props }) {
                const isInline = !className;
                if (isInline) {
                  return (
                    <code className="bg-white/[0.06] px-1 py-0.5 rounded text-violet-300 text-xs font-mono" {...props}>
                      {children}
                    </code>
                  );
                }
                const lang = className?.replace("language-", "") || "";
                const codeString = String(children).replace(/\n$/, "");
                return (
                  <div className="relative group/code my-2">
                    <div className="flex items-center justify-between bg-[#141414] px-3 py-1.5 rounded-t-lg border border-white/[0.04] border-b-0">
                      <span className="text-[10px] text-neutral-600 font-mono">{lang || "code"}</span>
                      <CopyCodeButton code={codeString} />
                    </div>
                    <div className="bg-[#0e0e0e] rounded-b-lg border border-white/[0.04] overflow-auto">
                      <pre className="p-3 text-xs font-mono leading-relaxed">
                        <code className={className} {...props}>
                          {children}
                        </code>
                      </pre>
                    </div>
                  </div>
                );
              },
              a({ href, children }) {
                return (
                  <a
                    href={href}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="text-violet-400 hover:text-violet-300 underline underline-offset-2 inline-flex items-center gap-0.5"
                  >
                    {children}
                    <ExternalLinkIcon className="w-2.5 h-2.5 inline" />
                  </a>
                );
              },
              table({ children }) {
                return (
                  <div className="overflow-x-auto my-3">
                    <table className="min-w-full border border-white/[0.06] rounded-lg overflow-hidden">
                      {children}
                    </table>
                  </div>
                );
              },
              th({ children }) {
                return <th className="px-3 py-1.5 bg-white/[0.03] text-left text-xs font-medium text-neutral-400 border-b border-white/[0.06]">{children}</th>;
              },
              td({ children }) {
                return <td className="px-3 py-1.5 text-xs text-neutral-500 border-b border-white/[0.03]">{children}</td>;
              },
              blockquote({ children }) {
                return <blockquote className="border-l-2 border-violet-500/40 pl-3 my-2 text-neutral-500 italic">{children}</blockquote>;
              },
            }}
          >
            {displayContent}
          </ReactMarkdown>
        </div>

        {/* Artifacts */}
        {message.artifacts && message.artifacts.length > 0 && (
          <div className="mt-2 space-y-1.5">
            {message.artifacts.map((artifact) => (
              <button
                key={artifact.id}
                onClick={() => openArtifact(artifact)}
                className="flex items-center gap-2.5 w-full bg-[#141414] hover:bg-[#1c1c1c] border border-white/[0.04] hover:border-white/[0.08] rounded-lg px-3 py-2.5 text-left group/artifact"
              >
                <div className="w-7 h-7 rounded-md bg-violet-600/10 flex items-center justify-center shrink-0">
                  <ArtifactIcon type={artifact.type} />
                </div>
                <div className="flex-1 min-w-0">
                  <p className="text-xs font-medium text-neutral-300 truncate">{artifact.title}</p>
                  <p className="text-[10px] text-neutral-600">{getArtifactTypeLabel(artifact.type, artifact.language)}</p>
                </div>
                <ExternalLinkIcon className="w-3.5 h-3.5 text-neutral-600 group-hover/artifact:text-neutral-400 shrink-0" />
              </button>
            ))}
          </div>
        )}

        {/* Actions */}
        <div className="opacity-0 group-hover:opacity-100 flex items-center gap-0.5 mt-1.5">
          <button
            onClick={copyMessage}
            className="p-1 rounded hover:bg-white/[0.06] text-neutral-600 hover:text-neutral-400"
            title="Copy"
          >
            {copied ? <CheckIcon className="w-3 h-3 text-emerald-400" /> : <CopyIcon className="w-3 h-3" />}
          </button>
          <button
            onClick={() => submitFeedback("up")}
            className={`p-1 rounded hover:bg-white/[0.06] ${feedback === "up" ? "text-emerald-400" : "text-neutral-600 hover:text-neutral-400"}`}
            title="Good"
          >
            <ThumbsUpIcon className="w-3 h-3" />
          </button>
          <button
            onClick={() => submitFeedback("down")}
            className={`p-1 rounded hover:bg-white/[0.06] ${feedback === "down" ? "text-red-400" : "text-neutral-600 hover:text-neutral-400"}`}
            title="Bad"
          >
            <ThumbsDownIcon className="w-3 h-3" />
          </button>
          {isLast && onRegenerate && (
            <button
              onClick={onRegenerate}
              className="p-1 rounded hover:bg-white/[0.06] text-neutral-600 hover:text-neutral-400"
              title="Regenerate"
            >
              <RotateCcwIcon className="w-3 h-3" />
            </button>
          )}
          {message.tokens && (
            <span className="text-[10px] text-neutral-700 ml-1">{message.tokens.toLocaleString()} tokens</span>
          )}
        </div>
      </div>
    </div>
  );
}

function ChatAvatar({ role, aiState = "idle" }: { role: "user" | "assistant"; aiState?: AiState }) {
  const isUser = role === "user";
  const [imgFailed, setImgFailed] = useState(false);

  const animate =
    aiState === "thinking"
      ? { scale: [1, 1.1, 1], y: 0 }
      : aiState === "typing"
        ? { scale: 1, y: [0, -4, 0] }
        : { scale: 1, y: 0 };
  const transition =
    aiState === "thinking" || aiState === "typing" ? { repeat: Infinity, duration: 1 } : { duration: 0.2 };

  return (
    <div
      className={`relative w-8 h-8 rounded-xl shrink-0 mt-0.5 flex items-center justify-center border shadow-[0_4px_14px_-8px_rgba(0,0,0,0.6)] ${
        isUser
          ? "bg-gradient-to-br from-neutral-700 to-neutral-900 border-white/10"
          : "bg-gradient-to-br from-violet-500/35 to-fuchsia-500/30 border-violet-300/20"
      }`}
      title={isUser ? "You" : "Gasha"}
    >
      {isUser ? (
        <UserIcon className="w-4 h-4 text-neutral-200" />
      ) : !imgFailed ? (
        // eslint-disable-next-line @next/next/no-img-element
        <motion.img
          src="/mascot.png"
          alt="Gasha mascot"
          className="w-7 h-7 rounded-full object-cover"
          initial={false}
          animate={animate}
          transition={transition}
          onError={() => setImgFailed(true)}
        />
      ) : (
        <SparklesIcon className="w-4 h-4 text-violet-200" />
      )}
      <div
        className={`absolute inset-0 rounded-xl ring-1 ${
          isUser ? "ring-white/5" : aiState === "typing" ? "ring-violet-300/35" : "ring-violet-300/15"
        }`}
      />
    </div>
  );
}

function CopyCodeButton({ code }: { code: string }) {
  const [copied, setCopied] = useState(false);
  function copy() {
    navigator.clipboard.writeText(code);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  }
  return (
    <button onClick={copy} className="flex items-center gap-1 text-[10px] text-neutral-600 hover:text-neutral-400">
      {copied ? <><CheckIcon className="w-3 h-3 text-emerald-400" /> Copied</> : <><CopyIcon className="w-3 h-3" /> Copy</>}
    </button>
  );
}

function ArtifactIcon({ type }: { type: string }) {
  const icons: Record<string, string> = {
    "text/html": "🌐",
    "application/vnd.ant.react": "⚛️",
    "image/svg+xml": "🎨",
    "application/vnd.ant.code": "📝",
    "text/markdown": "📄",
    "application/vnd.ant.mermaid": "📊",
  };
  return <span className="text-xs">{icons[type] || "📄"}</span>;
}

function getArtifactTypeLabel(type: string, language?: string): string {
  if (type === "application/vnd.ant.code" && language) return `${language} file`;
  const map: Record<string, string> = {
    "text/html": "HTML page",
    "application/vnd.ant.react": "React component",
    "image/svg+xml": "SVG image",
    "application/vnd.ant.code": "Code file",
    "text/markdown": "Markdown document",
    "application/vnd.ant.mermaid": "Diagram",
  };
  return map[type] || "Artifact";
}

const SENTIMENT_COLORS: Record<string, string> = {
  positive: "text-emerald-400 bg-emerald-400/10",
  negative: "text-red-400 bg-red-400/10",
  frustrated: "text-orange-400 bg-orange-400/10",
  curious: "text-blue-400 bg-blue-400/10",
};

function SentimentBadge({ sentiment }: { sentiment: MessageSentiment }) {
  const color = SENTIMENT_COLORS[sentiment.sentiment] || "text-neutral-500 bg-white/5";
  return (
    <span
      className={`inline-flex items-center gap-1 px-1.5 py-0.5 rounded-full text-[10px] ${color}`}
      title={`${sentiment.label} (${Math.round(sentiment.confidence * 100)}%)`}
    >
      <span>{sentiment.emoji}</span>
      <span className="font-medium">{sentiment.label}</span>
    </span>
  );
}
