import { NextResponse } from "next/server";
import { getServerSession } from "next-auth";
import { authOptions } from "@/lib/auth";
import { getRouter } from "@/lib/llm";

export async function GET() {
  const session = await getServerSession(authOptions);
  if (!session?.user?.id) {
    return NextResponse.json({ error: "Unauthorized" }, { status: 401 });
  }

  const router = getRouter();
  const models = await router.getAvailableModels();

  return NextResponse.json({
    models: models.map((m) => ({
      id: m.id,
      name: m.name,
      description: m.description,
      provider: m.provider,
      local: m.local,
      supportsVision: m.supportsVision,
      supportsArtifacts: m.supportsArtifacts,
    })),
  });
}
