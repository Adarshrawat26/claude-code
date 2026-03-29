"use client";
import { useState, useRef, useCallback, useEffect } from "react";
import { Attachment } from "@/types";
import { useChatStore } from "@/stores/chatStore";
import {
  SendIcon,
  PaperclipIcon,
  XIcon,
  FileTextIcon,
  ChevronDownIcon,
  StopCircleIcon,
  MonitorIcon,
} from "lucide-react";
import { LOCAL_MODELS, type ModelDef } from "@/lib/constants";

interface MessageInputProps {
  onSend: (message: string, attachments: Attachment[]) => void;
  onStop?: () => void;
  disabled?: boolean;
}

export default function MessageInput({ onSend, onStop, disabled }: MessageInputProps) {
  const { isStreaming, selectedModel, setSelectedModel } = useChatStore();
  const [input, setInput] = useState("");
  const [attachments, setAttachments] = useState<Attachment[]>([]);
  const [uploading, setUploading] = useState(false);
  const [modelOpen, setModelOpen] = useState(false);
  const [dragOver, setDragOver] = useState(false);
  const textareaRef = useRef<HTMLTextAreaElement>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  function handleKeyDown(e: React.KeyboardEvent) {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  }

  function handleSend() {
    if (!input.trim() && attachments.length === 0) return;
    if (disabled || isStreaming) return;
    onSend(input.trim(), attachments);
    setInput("");
    setAttachments([]);
    if (textareaRef.current) {
      textareaRef.current.style.height = "auto";
    }
  }

  function handleTextareaChange(e: React.ChangeEvent<HTMLTextAreaElement>) {
    setInput(e.target.value);
    const el = e.target;
    el.style.height = "auto";
    el.style.height = Math.min(el.scrollHeight, 200) + "px";
  }

  async function uploadFile(file: File) {
    setUploading(true);
    const formData = new FormData();
    formData.append("file", file);
    const res = await fetch("/api/upload", { method: "POST", body: formData });
    if (res.ok) {
      const data = await res.json();
      setAttachments((prev) => [...prev, data]);
    }
    setUploading(false);
  }

  function handleFileChange(e: React.ChangeEvent<HTMLInputElement>) {
    const files = Array.from(e.target.files || []);
    files.forEach(uploadFile);
    e.target.value = "";
  }

  const handleDrop = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    setDragOver(false);
    const files = Array.from(e.dataTransfer.files);
    files.forEach(uploadFile);
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  async function handlePaste(e: React.ClipboardEvent) {
    // If the clipboard has plain text (e.g. code), always let the textarea handle it.
    // Many platforms also expose an image/* item alongside text; treating that as "image
    // paste only" prevented pasting code from IDEs and rich views into the input.
    const pastedText = e.clipboardData.getData("text/plain");
    if (pastedText.trim().length > 0) {
      return;
    }

    const items = Array.from(e.clipboardData.items);
    const imageItem = items.find((item) => item.type.startsWith("image/"));
    if (imageItem) {
      const file = imageItem.getAsFile();
      if (file) {
        e.preventDefault();
        await uploadFile(file);
      }
    }
  }

  const [discoveredModels, setDiscoveredModels] = useState<ModelDef[]>([]);
  const [routerListedModels, setRouterListedModels] = useState(false);

  useEffect(() => {
    fetch("/api/models")
      .then((r) => r.json())
      .then((data) => {
        const localModels = (data.models || []).filter((m: ModelDef & { provider?: string }) => m.local);
        if (localModels.length > 0) {
          setDiscoveredModels(
            localModels.map((m: ModelDef & { provider?: string }) => ({
              id: m.id,
              name: m.name,
              description: m.description,
              provider: (m.provider === "mlx" ? "mlx" : "ollama") as ModelDef["provider"],
              local: true,
            }))
          );
          setRouterListedModels(true);
        }
      })
      .catch(() => {});
  }, []);

  const allModels = routerListedModels && discoveredModels.length > 0 ? discoveredModels : LOCAL_MODELS;
  const currentModel = allModels.find((m) => m.id === selectedModel) || LOCAL_MODELS[0];
  const canSend = (input.trim() || attachments.length > 0) && !disabled;

  return (
    <div className="relative">
      {dragOver && (
        <div className="absolute inset-0 bg-violet-500/10 border border-dashed border-violet-500/40 rounded-xl z-10 flex items-center justify-center pointer-events-none">
          <p className="text-violet-400 text-xs font-medium">Drop files here</p>
        </div>
      )}

      <div
        className={`bg-[#141414] border rounded-xl ${dragOver ? "border-violet-500/40" : "border-white/[0.06] focus-within:border-white/[0.12]"}`}
        onDragOver={(e) => { e.preventDefault(); setDragOver(true); }}
        onDragLeave={() => setDragOver(false)}
        onDrop={handleDrop}
      >
        {/* Attachments */}
        {attachments.length > 0 && (
          <div className="flex flex-wrap gap-1.5 p-2.5 pb-0">
            {attachments.map((att, i) => (
              <div key={i} className="relative group/att">
                {att.type === "image" ? (
                  // eslint-disable-next-line @next/next/no-img-element
                  <img
                    src={`data:${att.mediaType};base64,${att.data}`}
                    alt={att.name}
                    className="w-14 h-14 object-cover rounded-lg border border-white/[0.06]"
                  />
                ) : (
                  <div className="flex items-center gap-1 bg-white/[0.06] rounded-md px-2 py-1.5 text-[10px] text-neutral-400">
                    <FileTextIcon className="w-3 h-3 shrink-0" />
                    <span className="max-w-20 truncate">{att.name}</span>
                  </div>
                )}
                <button
                  onClick={() => setAttachments((prev) => prev.filter((_, j) => j !== i))}
                  className="absolute -top-1 -right-1 bg-[#0a0a0a] border border-white/[0.1] rounded-full p-0.5 opacity-0 group-hover/att:opacity-100"
                >
                  <XIcon className="w-2.5 h-2.5 text-neutral-500" />
                </button>
              </div>
            ))}
          </div>
        )}

        {/* Textarea */}
        <textarea
          ref={textareaRef}
          value={input}
          onChange={handleTextareaChange}
          onKeyDown={handleKeyDown}
          onPaste={handlePaste}
          placeholder="Ask Gasha..."
          disabled={disabled}
          rows={1}
          className="w-full bg-transparent px-3.5 py-3 text-neutral-200 placeholder-neutral-600 resize-none focus:outline-none text-sm leading-relaxed max-h-[200px] overflow-y-auto"
          style={{ height: "auto" }}
        />

        {/* Toolbar */}
        <div className="flex items-center justify-between px-2.5 pb-2.5">
          <div className="flex items-center gap-0.5">
            <button
              onClick={() => fileInputRef.current?.click()}
              disabled={uploading}
              className="p-1.5 rounded-md hover:bg-white/[0.06] text-neutral-600 hover:text-neutral-400"
              title="Attach file"
            >
              {uploading ? (
                <div className="w-3.5 h-3.5 border-2 border-neutral-600 border-t-transparent rounded-full animate-spin" />
              ) : (
                <PaperclipIcon className="w-3.5 h-3.5" />
              )}
            </button>
            <input
              ref={fileInputRef}
              type="file"
              onChange={handleFileChange}
              accept="image/*,application/pdf,.txt,.md,.csv,.json,.js,.ts,.py,.html,.css"
              multiple
              className="hidden"
            />

            {/* Model selector */}
            <div className="relative">
              <button
                onClick={() => setModelOpen(!modelOpen)}
                className="flex items-center gap-1 px-1.5 py-1 rounded-md hover:bg-white/[0.06] text-neutral-600 hover:text-neutral-400 text-[11px]"
              >
                <MonitorIcon
                  className={`w-3 h-3 ${currentModel.provider === "mlx" ? "text-violet-400" : "text-emerald-500"}`}
                />
                {currentModel.name}
                <ChevronDownIcon className="w-2.5 h-2.5" />
              </button>
              {modelOpen && (
                <div className="absolute bottom-7 left-0 bg-[#141414] border border-white/[0.08] rounded-lg shadow-2xl py-1 z-50 min-w-56">
                  <div className="px-2.5 pt-1.5 pb-0.5">
                    <p className="text-[9px] font-medium text-neutral-600 uppercase tracking-widest flex items-center gap-1">
                      <MonitorIcon className="w-2.5 h-2.5" /> Your models (self-hosted)
                    </p>
                  </div>
                  {allModels.map((m) => (
                    <button
                      key={m.id}
                      onClick={() => { setSelectedModel(m.id); setModelOpen(false); }}
                      className={`w-full text-left px-2.5 py-1.5 hover:bg-white/[0.06] ${selectedModel === m.id ? "text-violet-400" : "text-neutral-300"}`}
                    >
                      <p className="text-xs">{m.name}</p>
                      <p className="text-[10px] text-neutral-600">{m.description}</p>
                    </button>
                  ))}
                </div>
              )}
            </div>
          </div>

          {isStreaming ? (
            <button
              onClick={onStop}
              className="p-1.5 rounded-md bg-white/[0.06] hover:bg-white/[0.1] text-neutral-400 hover:text-neutral-200"
              title="Stop"
            >
              <StopCircleIcon className="w-4 h-4" />
            </button>
          ) : (
            <button
              onClick={handleSend}
              disabled={!canSend}
              className="p-1.5 rounded-md bg-violet-600 hover:bg-violet-500 text-white disabled:opacity-20 disabled:cursor-not-allowed"
              title="Send"
            >
              <SendIcon className="w-3.5 h-3.5" />
            </button>
          )}
        </div>
      </div>

      <p className="text-[10px] text-neutral-700 text-center mt-1.5">
        Gasha can make mistakes. Shift+Enter for new line.
      </p>
    </div>
  );
}
