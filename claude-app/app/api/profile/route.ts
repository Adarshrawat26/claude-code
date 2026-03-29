import { NextRequest } from "next/server";
import { getServerSession } from "next-auth";
import { authOptions } from "@/lib/auth";
import { prisma } from "@/lib/prisma";
import { getOrCreateProfile } from "@/lib/user-profile";

export async function GET() {
  const session = await getServerSession(authOptions);
  if (!session?.user?.id) {
    return new Response(JSON.stringify({ error: "Unauthorized" }), { status: 401 });
  }

  const profile = await getOrCreateProfile(session.user.id);
  const memories = await prisma.memory.findMany({
    where: { userId: session.user.id },
    orderBy: { updatedAt: "desc" },
    take: 50,
  });

  return Response.json({ profile, memories });
}

export async function DELETE(req: NextRequest) {
  const session = await getServerSession(authOptions);
  if (!session?.user?.id) {
    return new Response(JSON.stringify({ error: "Unauthorized" }), { status: 401 });
  }

  const { target } = await req.json().catch(() => ({ target: "all" }));

  if (target === "memories" || target === "all") {
    await prisma.memory.deleteMany({ where: { userId: session.user.id } });
  }
  if (target === "profile" || target === "all") {
    await prisma.userProfile.deleteMany({ where: { userId: session.user.id } });
  }

  return Response.json({ success: true, cleared: target });
}

export async function PATCH(req: NextRequest) {
  const session = await getServerSession(authOptions);
  if (!session?.user?.id) {
    return new Response(JSON.stringify({ error: "Unauthorized" }), { status: 401 });
  }

  const updates = await req.json();
  const allowed = ["skillLevel", "prefStyle", "role", "projectCtx"];
  const data: Record<string, string> = {};

  for (const key of allowed) {
    if (updates[key] !== undefined) data[key] = updates[key];
  }

  await prisma.userProfile.upsert({
    where: { userId: session.user.id },
    create: { userId: session.user.id, ...data },
    update: data,
  });

  return Response.json({ success: true });
}
