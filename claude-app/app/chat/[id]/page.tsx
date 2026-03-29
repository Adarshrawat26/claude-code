import { getServerSession } from "next-auth";
import { authOptions } from "@/lib/auth";
import { redirect } from "next/navigation";
import AppLayout from "@/components/AppLayout";
import ChatInterface from "@/components/chat/ChatInterface";

export default async function ChatPage({ params }: { params: Promise<{ id: string }> }) {
  const session = await getServerSession(authOptions);
  if (!session) redirect("/login");

  const { id } = await params;

  return (
    <AppLayout>
      <ChatInterface conversationId={id} />
    </AppLayout>
  );
}
