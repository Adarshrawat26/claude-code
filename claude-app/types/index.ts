export interface MessageSentiment {
  sentiment: "positive" | "negative" | "neutral" | "curious" | "frustrated" | "love" | "anger" | "lust";
  confidence: number;
  emoji: string;
  label: string;
}

export interface Message {
  id: string;
  role: "user" | "assistant";
  content: string;
  attachments?: Attachment[];
  artifacts?: Artifact[];
  createdAt: string;
  feedback?: "up" | "down" | null;
  parentId?: string | null;
  branchIndex?: number;
  tokens?: number | null;
  sentiment?: MessageSentiment | null;
}

export interface Attachment {
  type: "image" | "pdf" | "text" | "file";
  name: string;
  data: string;
  mediaType: string;
  size: number;
}

export interface Artifact {
  id: string;
  type: ArtifactType;
  title: string;
  content: string;
  language?: string;
}

export type ArtifactType =
  | "text/html"
  | "application/vnd.ant.react"
  | "image/svg+xml"
  | "application/vnd.ant.code"
  | "text/markdown"
  | "application/vnd.ant.mermaid";

export interface Conversation {
  id: string;
  title: string;
  createdAt: string;
  updatedAt: string;
  pinned: boolean;
  model: string;
  messageCount?: number;
  lastMessage?: string;
}

export interface ChatState {
  conversations: Conversation[];
  activeConversationId: string | null;
  messages: Message[];
  isLoading: boolean;
  isStreaming: boolean;
  currentArtifact: Artifact | null;
  sidebarOpen: boolean;
  artifactPanelOpen: boolean;
  selectedModel: string;
}

declare module "next-auth" {
  interface Session {
    user: {
      id: string;
      name?: string | null;
      email?: string | null;
      image?: string | null;
    };
  }
}
