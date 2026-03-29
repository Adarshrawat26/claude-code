"use client";
import { useState, useEffect, useRef } from "react";
import { Artifact } from "@/types";
import {
  XIcon,
  CodeIcon,
  EyeIcon,
  CopyIcon,
  DownloadIcon,
  CheckIcon,
  ChevronLeftIcon,
  ChevronRightIcon,
  MaximizeIcon,
} from "lucide-react";
import { useChatStore } from "@/stores/chatStore";

interface ArtifactPanelProps {
  artifact: Artifact;
  allArtifacts?: Artifact[];
}

export default function ArtifactPanel({ artifact, allArtifacts = [] }: ArtifactPanelProps) {
  const { setCurrentArtifact, setArtifactPanelOpen } = useChatStore();
  const [activeTab, setActiveTab] = useState<"preview" | "code">("preview");
  const [copied, setCopied] = useState(false);
  const [currentIdx, setCurrentIdx] = useState(0);
  const [fullscreen, setFullscreen] = useState(false);
  const iframeRef = useRef<HTMLIFrameElement>(null);

  const displayArtifact = allArtifacts.length > 0 ? allArtifacts[currentIdx] : artifact;

  useEffect(() => {
    if (allArtifacts.length > 0) {
      const idx = allArtifacts.findIndex((a) => a.id === artifact.id);
      if (idx !== -1) setCurrentIdx(idx);
    }
  }, [artifact, allArtifacts]);

  function copyContent() {
    navigator.clipboard.writeText(displayArtifact.content);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  }

  function downloadArtifact() {
    const ext = getExtension(displayArtifact.type, displayArtifact.language);
    const blob = new Blob([displayArtifact.content], { type: "text/plain" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${displayArtifact.title.replace(/\s+/g, "-").toLowerCase()}${ext}`;
    a.click();
    URL.revokeObjectURL(url);
  }

  function getExtension(type: string, language?: string): string {
    if (language) {
      const map: Record<string, string> = {
        javascript: ".js", typescript: ".ts", python: ".py",
        html: ".html", css: ".css", json: ".json", sql: ".sql",
        bash: ".sh", rust: ".rs", go: ".go", java: ".java",
      };
      return map[language] || ".txt";
    }
    const map: Record<string, string> = {
      "text/html": ".html",
      "application/vnd.ant.react": ".tsx",
      "image/svg+xml": ".svg",
      "text/markdown": ".md",
      "application/vnd.ant.mermaid": ".md",
    };
    return map[type] || ".txt";
  }

  const showPreviewTab = ["text/html", "application/vnd.ant.react", "image/svg+xml", "application/vnd.ant.mermaid"].includes(displayArtifact.type);
  const canPreview = showPreviewTab;

  return (
    <div className={`flex flex-col bg-[#0e0e0e] border-l border-white/[0.04] ${fullscreen ? "fixed inset-0 z-50" : "h-full"}`}>
      {/* Header */}
      <div className="flex items-center gap-2 px-3 py-2.5 border-b border-white/[0.04] bg-[#0a0a0a] shrink-0">
        <div className="flex-1 min-w-0">
          <p className="text-sm font-medium text-white truncate">{displayArtifact.title}</p>
          <p className="text-xs text-gray-500">{getTypeLabel(displayArtifact.type, displayArtifact.language)}</p>
        </div>

        {allArtifacts.length > 1 && (
          <div className="flex items-center gap-1">
            <button
              onClick={() => setCurrentIdx(Math.max(0, currentIdx - 1))}
              disabled={currentIdx === 0}
              className="p-1 rounded hover:bg-white/10 text-gray-400 hover:text-white disabled:opacity-30"
            >
              <ChevronLeftIcon className="w-4 h-4" />
            </button>
            <span className="text-xs text-gray-500">{currentIdx + 1}/{allArtifacts.length}</span>
            <button
              onClick={() => setCurrentIdx(Math.min(allArtifacts.length - 1, currentIdx + 1))}
              disabled={currentIdx === allArtifacts.length - 1}
              className="p-1 rounded hover:bg-white/10 text-gray-400 hover:text-white disabled:opacity-30"
            >
              <ChevronRightIcon className="w-4 h-4" />
            </button>
          </div>
        )}

        <div className="flex items-center gap-1">
          <button onClick={copyContent} className="p-1.5 rounded hover:bg-white/10 text-gray-400 hover:text-white transition-colors" title="Copy">
            {copied ? <CheckIcon className="w-4 h-4 text-green-400" /> : <CopyIcon className="w-4 h-4" />}
          </button>
          <button onClick={downloadArtifact} className="p-1.5 rounded hover:bg-white/10 text-gray-400 hover:text-white transition-colors" title="Download">
            <DownloadIcon className="w-4 h-4" />
          </button>
          <button onClick={() => setFullscreen(!fullscreen)} className="p-1.5 rounded hover:bg-white/10 text-gray-400 hover:text-white transition-colors" title="Fullscreen">
            <MaximizeIcon className="w-4 h-4" />
          </button>
          <button
            onClick={() => { setArtifactPanelOpen(false); setCurrentArtifact(null); }}
            className="p-1.5 rounded hover:bg-white/10 text-gray-400 hover:text-white transition-colors"
          >
            <XIcon className="w-4 h-4" />
          </button>
        </div>
      </div>

      {/* Tabs */}
      {canPreview && (
        <div className="flex border-b border-white/[0.04] bg-[#0a0a0a] shrink-0">
          <button
            onClick={() => setActiveTab("preview")}
            className={`flex items-center gap-1.5 px-3 py-1.5 text-xs transition-colors border-b-2 ${
              activeTab === "preview"
                ? "border-violet-500 text-violet-400"
                : "border-transparent text-neutral-500 hover:text-neutral-300"
            }`}
          >
            <EyeIcon className="w-3 h-3" /> Preview
          </button>
          <button
            onClick={() => setActiveTab("code")}
            className={`flex items-center gap-1.5 px-3 py-1.5 text-xs transition-colors border-b-2 ${
              activeTab === "code"
                ? "border-violet-500 text-violet-400"
                : "border-transparent text-neutral-500 hover:text-neutral-300"
            }`}
          >
            <CodeIcon className="w-3 h-3" /> Code
          </button>
        </div>
      )}

      {/* Content */}
      <div className="flex-1 overflow-hidden">
        {(!canPreview || activeTab === "code") && (
          <CodeView content={displayArtifact.content} language={displayArtifact.language} />
        )}
        {canPreview && activeTab === "preview" && (
          <PreviewView artifact={displayArtifact} iframeRef={iframeRef} />
        )}
      </div>
    </div>
  );
}

function CodeView({ content, language }: { content: string; language?: string }) {
  return (
    <div className="h-full overflow-auto">
      <pre className="p-4 text-sm font-mono text-gray-300 whitespace-pre-wrap break-words leading-relaxed">
        <code className={language ? `language-${language}` : ""}>{content}</code>
      </pre>
    </div>
  );
}

function PreviewView({ artifact, iframeRef }: { artifact: Artifact; iframeRef: React.RefObject<HTMLIFrameElement | null> }) {
  const [mermaidSvg, setMermaidSvg] = useState<string>("");

  useEffect(() => {
    if (artifact.type === "application/vnd.ant.mermaid") {
      import("mermaid").then((m) => {
        m.default.initialize({ startOnLoad: false, theme: "dark" });
        m.default.render("mermaid-svg", artifact.content).then(({ svg }) => {
          setMermaidSvg(svg);
        }).catch(console.error);
      });
    }
  }, [artifact]);

  if (artifact.type === "image/svg+xml") {
    return (
      <div className="h-full flex items-center justify-center p-4 bg-white/5">
        <div dangerouslySetInnerHTML={{ __html: artifact.content }} />
      </div>
    );
  }

  if (artifact.type === "application/vnd.ant.mermaid") {
    return (
      <div className="h-full flex items-center justify-center p-4 overflow-auto">
        <div dangerouslySetInnerHTML={{ __html: mermaidSvg }} />
      </div>
    );
  }

  if (artifact.type === "text/html") {
    return (
      <iframe
        ref={iframeRef}
        srcDoc={artifact.content}
        className="w-full h-full border-0"
        sandbox="allow-scripts allow-same-origin allow-forms"
        title={artifact.title}
      />
    );
  }

  if (artifact.type === "application/vnd.ant.react") {
    const wrappedContent = `
<!DOCTYPE html>
<html>
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <script src="https://cdn.tailwindcss.com"></script>
  <script crossorigin src="https://unpkg.com/react@18/umd/react.development.js"></script>
  <script crossorigin src="https://unpkg.com/react-dom@18/umd/react-dom.development.js"></script>
  <script src="https://unpkg.com/@babel/standalone/babel.min.js"></script>
  <style>
    body { background: #1a1a1a; color: white; margin: 0; padding: 16px; font-family: system-ui; }
  </style>
</head>
<body>
  <div id="root"></div>
  <script type="text/babel">
    const { useState, useEffect, useRef, useCallback, useMemo } = React;
    ${artifact.content}
    
    // Try to render the component
    try {
      const componentNames = Object.keys(window).filter(k => 
        typeof window[k] === 'function' && /^[A-Z]/.test(k) && k !== 'React' && k !== 'ReactDOM'
      );
      const LastComponent = typeof App !== 'undefined' ? App : 
                            componentNames.length > 0 ? window[componentNames[componentNames.length - 1]] : null;
      if (LastComponent) {
        ReactDOM.createRoot(document.getElementById('root')).render(React.createElement(LastComponent));
      } else {
        document.getElementById('root').innerHTML = '<p style="color: #f97316">No React component found. Make sure to define a component (e.g. function App() {...})</p>';
      }
    } catch(e) {
      document.getElementById('root').innerHTML = '<pre style="color: #f97316">' + e.message + '</pre>';
    }
  </script>
</body>
</html>`;

    return (
      <iframe
        ref={iframeRef}
        srcDoc={wrappedContent}
        className="w-full h-full border-0"
        sandbox="allow-scripts allow-same-origin"
        title={artifact.title}
      />
    );
  }

  return <CodeView content={artifact.content} />;
}

function getTypeLabel(type: string, language?: string): string {
  if (type === "application/vnd.ant.code" && language) return language;
  const map: Record<string, string> = {
    "text/html": "HTML",
    "application/vnd.ant.react": "React",
    "image/svg+xml": "SVG",
    "application/vnd.ant.code": "Code",
    "text/markdown": "Markdown",
    "application/vnd.ant.mermaid": "Diagram",
  };
  return map[type] || type;
}
