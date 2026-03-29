"use client";
import Sidebar from "./sidebar/Sidebar";
import { useChatStore } from "@/stores/chatStore";

export default function AppLayout({ children }: { children: React.ReactNode }) {
  const { sidebarOpen } = useChatStore();

  return (
    <div className="flex h-screen overflow-hidden bg-[#1a1a1a]">
      <Sidebar />
      <main className="flex-1 overflow-hidden min-w-0">
        {children}
      </main>
    </div>
  );
}
