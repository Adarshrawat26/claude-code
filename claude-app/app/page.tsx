import { getServerSession } from "next-auth";
import { authOptions } from "@/lib/auth";
import { redirect } from "next/navigation";
import AppLayout from "@/components/AppLayout";
import ChatInterface from "@/components/chat/ChatInterface";

export default async function Home() {
  const session = await getServerSession(authOptions);
  if (!session) redirect("/login");

  return (
    <AppLayout>
      <ChatInterface />
    </AppLayout>
  );
}
