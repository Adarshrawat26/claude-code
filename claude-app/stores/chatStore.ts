import { create } from "zustand";
import { Message, Conversation, Artifact } from "@/types";

interface ChatStore {
  conversations: Conversation[];
  activeConversationId: string | null;
  messages: Message[];
  isLoading: boolean;
  isStreaming: boolean;
  currentArtifact: Artifact | null;
  sidebarOpen: boolean;
  artifactPanelOpen: boolean;
  selectedModel: string;
  streamingContent: string;

  setConversations: (conversations: Conversation[]) => void;
  setActiveConversation: (id: string | null) => void;
  setMessages: (messages: Message[]) => void;
  addMessage: (message: Message) => void;
  updateMessage: (id: string, updates: Partial<Message>) => void;
  setIsLoading: (loading: boolean) => void;
  setIsStreaming: (streaming: boolean) => void;
  setCurrentArtifact: (artifact: Artifact | null) => void;
  setSidebarOpen: (open: boolean) => void;
  setArtifactPanelOpen: (open: boolean) => void;
  setSelectedModel: (model: string) => void;
  setStreamingContent: (content: string) => void;
  appendStreamingContent: (delta: string) => void;
  updateConversation: (id: string, updates: Partial<Conversation>) => void;
  addConversation: (conversation: Conversation) => void;
  removeConversation: (id: string) => void;
}

export const useChatStore = create<ChatStore>((set) => ({
  conversations: [],
  activeConversationId: null,
  messages: [],
  isLoading: false,
  isStreaming: false,
  currentArtifact: null,
  sidebarOpen: true,
  artifactPanelOpen: false,
  selectedModel: "gasha-local",
  streamingContent: "",

  setConversations: (conversations) => set({ conversations }),
  setActiveConversation: (id) => set({ activeConversationId: id }),
  setMessages: (messages) => set({ messages }),
  addMessage: (message) =>
    set((state) => ({ messages: [...state.messages, message] })),
  updateMessage: (id, updates) =>
    set((state) => ({
      messages: state.messages.map((m) => (m.id === id ? { ...m, ...updates } : m)),
    })),
  setIsLoading: (isLoading) => set({ isLoading }),
  setIsStreaming: (isStreaming) => set({ isStreaming }),
  setCurrentArtifact: (artifact) =>
    set({ currentArtifact: artifact, artifactPanelOpen: artifact !== null }),
  setSidebarOpen: (sidebarOpen) => set({ sidebarOpen }),
  setArtifactPanelOpen: (artifactPanelOpen) => set({ artifactPanelOpen }),
  setSelectedModel: (selectedModel) => set({ selectedModel }),
  setStreamingContent: (streamingContent) => set({ streamingContent }),
  appendStreamingContent: (delta) =>
    set((state) => ({ streamingContent: state.streamingContent + delta })),
  updateConversation: (id, updates) =>
    set((state) => ({
      conversations: state.conversations.map((c) =>
        c.id === id ? { ...c, ...updates } : c
      ),
    })),
  addConversation: (conversation) =>
    set((state) => ({ conversations: [conversation, ...state.conversations] })),
  removeConversation: (id) =>
    set((state) => ({
      conversations: state.conversations.filter((c) => c.id !== id),
    })),
}));
