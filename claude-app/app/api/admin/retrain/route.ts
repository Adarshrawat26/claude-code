import { NextRequest, NextResponse } from "next/server";
import { getServerSession } from "next-auth";
import { authOptions } from "@/lib/auth";
import { getTrainingStats } from "@/lib/live-training";
import { exec } from "child_process";
import path from "path";

const ADMIN_SECRET = process.env.ADMIN_SECRET || "";

async function isAdmin(req: NextRequest): Promise<boolean> {
  const authHeader = req.headers.get("authorization");
  if (ADMIN_SECRET && authHeader === `Bearer ${ADMIN_SECRET}`) return true;

  const session = await getServerSession(authOptions);
  return !!session?.user?.id;
}

export async function GET(req: NextRequest) {
  if (!(await isAdmin(req))) {
    return NextResponse.json({ error: "Unauthorized" }, { status: 401 });
  }

  const stats = await getTrainingStats();
  return NextResponse.json(stats);
}

export async function POST(req: NextRequest) {
  if (!(await isAdmin(req))) {
    return NextResponse.json({ error: "Unauthorized" }, { status: 401 });
  }

  const body = await req.json().catch(() => ({}));
  const mergeOnly = body.mergeOnly === true;

  const scriptPath = path.join(process.cwd(), "model", "retrain.sh");
  const args = mergeOnly ? "--merge-only" : "";

  return new Promise<NextResponse>((resolve) => {
    exec(
      `bash "${scriptPath}" ${args}`,
      { cwd: path.join(process.cwd(), "model"), timeout: 1800000 },
      (error, stdout, stderr) => {
        if (error) {
          resolve(
            NextResponse.json(
              { success: false, error: error.message, stdout, stderr },
              { status: 500 }
            )
          );
        } else {
          resolve(NextResponse.json({ success: true, output: stdout }));
        }
      }
    );
  });
}
