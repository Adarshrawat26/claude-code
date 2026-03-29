"use client";
import { useEffect, useState } from "react";
import { useRouter, usePathname } from "next/navigation";
import { signOut, useSession } from "next-auth/react";
import { useChatStore } from "@/stores/chatStore";
import { Conversation } from "@/types";
import {
  PlusIcon,
  TrashIcon,
  PencilIcon,
  PinIcon,
  ChevronDownIcon,
  LogOutIcon,
  CheckIcon,
  XIcon,
  PanelLeftIcon,
} from "lucide-react";

export default function Sidebar() {
  const router = useRouter();
  const pathname = usePathname();
  const { data: session } = useSession();
  const {
    conversations,
    setConversations,
    activeConversationId,
    sidebarOpen,
    setSidebarOpen,
    addConversation,
    removeConversation,
    updateConversation,
    setActiveConversation,
    setMessages,
  } = useChatStore();

  const [editingId, setEditingId] = useState<string | null>(null);
  const [editTitle, setEditTitle] = useState("");
  const [menuOpenId, setMenuOpenId] = useState<string | null>(null);

  useEffect(() => {
    fetchConversations();
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  async function fetchConversations() {
    const res = await fetch("/api/conversations");
    if (res.ok) {
      const data = await res.json();
      setConversations(data);
    }
  }

  async function createNewConversation() {
    const res = await fetch("/api/conversations", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ title: "New Conversation" }),
    });
    if (res.ok) {
      const conv = await res.json();
      addConversation(conv);
      setActiveConversation(conv.id);
      setMessages([]);
      router.push(`/chat/${conv.id}`);
    }
  }

  async function deleteConversation(id: string, e: React.MouseEvent) {
    e.stopPropagation();
    setMenuOpenId(null);
    await fetch(`/api/conversations/${id}`, { method: "DELETE" });
    removeConversation(id);
    if (activeConversationId === id) {
      setActiveConversation(null);
      setMessages([]);
      router.push("/");
    }
  }

  async function pinConversation(id: string, pinned: boolean, e: React.MouseEvent) {
    e.stopPropagation();
    setMenuOpenId(null);
    await fetch(`/api/conversations/${id}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ pinned: !pinned }),
    });
    updateConversation(id, { pinned: !pinned });
  }

  function startEdit(conv: Conversation, e: React.MouseEvent) {
    e.stopPropagation();
    setMenuOpenId(null);
    setEditingId(conv.id);
    setEditTitle(conv.title);
  }

  async function saveEdit(id: string) {
    if (!editTitle.trim()) return;
    await fetch(`/api/conversations/${id}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ title: editTitle.trim() }),
    });
    updateConversation(id, { title: editTitle.trim() });
    setEditingId(null);
  }

  function navigateToConversation(conv: Conversation) {
    if (editingId) return;
    setActiveConversation(conv.id);
    router.push(`/chat/${conv.id}`);
  }

  const now = new Date();
  const today = new Date(now.getFullYear(), now.getMonth(), now.getDate());
  const yesterday = new Date(today.getTime() - 86400000);
  const weekAgo = new Date(today.getTime() - 7 * 86400000);

  const groups: { label: string; items: Conversation[] }[] = [];
  const pinned = conversations.filter((c) => c.pinned);
  const rest = conversations.filter((c) => !c.pinned);

  if (pinned.length > 0) groups.push({ label: "Pinned", items: pinned });

  const todayItems = rest.filter((c) => new Date(c.updatedAt) >= today);
  const yesterdayItems = rest.filter((c) => {
    const d = new Date(c.updatedAt);
    return d >= yesterday && d < today;
  });
  const thisWeekItems = rest.filter((c) => {
    const d = new Date(c.updatedAt);
    return d >= weekAgo && d < yesterday;
  });
  const olderItems = rest.filter((c) => new Date(c.updatedAt) < weekAgo);

  if (todayItems.length > 0) groups.push({ label: "Today", items: todayItems });
  if (yesterdayItems.length > 0) groups.push({ label: "Yesterday", items: yesterdayItems });
  if (thisWeekItems.length > 0) groups.push({ label: "This Week", items: thisWeekItems });
  if (olderItems.length > 0) groups.push({ label: "Older", items: olderItems });

  if (!sidebarOpen) {
    return (
      <div className="flex flex-col h-full w-12 bg-[#0a0a0a] border-r border-white/[0.04] items-center py-4 gap-3">
        <button
          onClick={() => setSidebarOpen(true)}
          className="p-2 rounded-lg hover:bg-white/[0.06] text-neutral-500 hover:text-neutral-300"
        >
          <PanelLeftIcon className="w-4 h-4" />
        </button>
        <button
          onClick={createNewConversation}
          className="p-2 rounded-lg hover:bg-white/[0.06] text-neutral-500 hover:text-neutral-300"
        >
          <PlusIcon className="w-4 h-4" />
        </button>
      </div>
    );
  }

  return (
    <div className="flex flex-col h-full w-56 bg-[#0a0a0a] border-r border-white/[0.04]">
      {/* Header */}
      <div className="flex items-center justify-between px-3 py-3">
        <span className="font-medium text-neutral-200 text-sm tracking-tight">Gasha</span>
        <div className="flex items-center gap-0.5">
          <button
            onClick={createNewConversation}
            className="p-1.5 rounded-md hover:bg-white/[0.06] text-neutral-500 hover:text-neutral-300"
            title="New chat"
          >
            <PlusIcon className="w-3.5 h-3.5" />
          </button>
          <button
            onClick={() => setSidebarOpen(false)}
            className="p-1.5 rounded-md hover:bg-white/[0.06] text-neutral-500 hover:text-neutral-300"
            title="Hide sidebar"
          >
            <PanelLeftIcon className="w-3.5 h-3.5" />
          </button>
        </div>
      </div>

      {/* Conversations */}
      <div className="flex-1 overflow-y-auto px-2 space-y-3 pb-4">
        {groups.length === 0 && (
          <div className="text-center py-10">
            <p className="text-neutral-600 text-xs">No conversations</p>
            <button onClick={createNewConversation} className="text-violet-400 text-xs mt-1.5 hover:text-violet-300">
              Start one
            </button>
          </div>
        )}

        {groups.map((group) => (
          <div key={group.label}>
            <p className="text-[10px] font-medium text-neutral-600 uppercase tracking-widest px-2 mb-1">
              {group.label}
            </p>
            {group.items.map((conv) => (
              <div
                key={conv.id}
                onClick={() => navigateToConversation(conv)}
                className={`group relative flex items-center gap-1.5 px-2 py-1.5 rounded-md cursor-pointer text-xs ${
                  pathname === `/chat/${conv.id}` || activeConversationId === conv.id
                    ? "bg-white/[0.08] text-neutral-200"
                    : "text-neutral-500 hover:bg-white/[0.04] hover:text-neutral-300"
                }`}
              >
                {conv.pinned && <PinIcon className="w-2.5 h-2.5 text-violet-400 shrink-0" />}

                {editingId === conv.id ? (
                  <div className="flex-1 flex items-center gap-1" onClick={(e) => e.stopPropagation()}>
                    <input
                      autoFocus
                      value={editTitle}
                      onChange={(e) => setEditTitle(e.target.value)}
                      onKeyDown={(e) => {
                        if (e.key === "Enter") saveEdit(conv.id);
                        if (e.key === "Escape") setEditingId(null);
                      }}
                      className="flex-1 bg-white/[0.06] rounded px-1.5 py-0.5 text-xs text-neutral-200 focus:outline-none focus:ring-1 focus:ring-violet-500/50"
                    />
                    <button onClick={() => saveEdit(conv.id)} className="text-green-400 hover:text-green-300">
                      <CheckIcon className="w-3 h-3" />
                    </button>
                    <button onClick={() => setEditingId(null)} className="text-red-400 hover:text-red-300">
                      <XIcon className="w-3 h-3" />
                    </button>
                  </div>
                ) : (
                  <>
                    <span className="flex-1 truncate">{conv.title}</span>
                    <div
                      className="opacity-0 group-hover:opacity-100 flex items-center"
                      onClick={(e) => {
                        e.stopPropagation();
                        setMenuOpenId(menuOpenId === conv.id ? null : conv.id);
                      }}
                    >
                      <ChevronDownIcon className="w-3 h-3 text-neutral-500" />
                    </div>
                  </>
                )}

                {menuOpenId === conv.id && (
                  <div
                    className="absolute right-0 top-7 z-50 bg-[#1c1c1c] border border-white/[0.06] rounded-lg shadow-2xl py-0.5 min-w-32"
                    onClick={(e) => e.stopPropagation()}
                  >
                    <button
                      onClick={(e) => startEdit(conv, e)}
                      className="flex items-center gap-2 w-full px-3 py-1.5 text-xs text-neutral-400 hover:bg-white/[0.06] hover:text-neutral-200"
                    >
                      <PencilIcon className="w-3 h-3" /> Rename
                    </button>
                    <button
                      onClick={(e) => pinConversation(conv.id, conv.pinned, e)}
                      className="flex items-center gap-2 w-full px-3 py-1.5 text-xs text-neutral-400 hover:bg-white/[0.06] hover:text-neutral-200"
                    >
                      <PinIcon className="w-3 h-3" /> {conv.pinned ? "Unpin" : "Pin"}
                    </button>
                    <button
                      onClick={(e) => deleteConversation(conv.id, e)}
                      className="flex items-center gap-2 w-full px-3 py-1.5 text-xs text-red-400 hover:bg-red-500/10"
                    >
                      <TrashIcon className="w-3 h-3" /> Delete
                    </button>
                  </div>
                )}
              </div>
            ))}
          </div>
        ))}
      </div>

      {/* User */}
      <div className="border-t border-white/[0.04] p-2">
        <div className="flex items-center gap-2 px-2 py-1.5 rounded-md hover:bg-white/[0.04] cursor-pointer group">
          <div className="w-6 h-6 rounded-full bg-violet-600/30 flex items-center justify-center text-violet-300 text-[10px] font-medium shrink-0">
            {session?.user?.name?.[0]?.toUpperCase() || session?.user?.email?.[0]?.toUpperCase() || "U"}
          </div>
          <div className="flex-1 min-w-0">
            <p className="text-xs text-neutral-300 truncate">{session?.user?.name || "User"}</p>
          </div>
          <button
            onClick={() => signOut({ callbackUrl: "/login" })}
            className="opacity-0 group-hover:opacity-100 p-1 rounded hover:bg-white/[0.06] text-neutral-500 hover:text-neutral-300"
            title="Sign out"
          >
            <LogOutIcon className="w-3 h-3" />
          </button>
        </div>
      </div>
    </div>
  );
}
