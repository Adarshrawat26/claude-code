import { prisma } from "@/lib/prisma";

export type SkillLevel = "beginner" | "intermediate" | "expert" | "unknown";
export type PrefStyle = "concise" | "detailed" | "balanced";

export interface UserProfileData {
  skillLevel: SkillLevel;
  languages: string[];
  frameworks: string[];
  role: string | null;
  projectCtx: string | null;
  prefStyle: PrefStyle;
  messageCount: number;
}

// ─── Detection Patterns ────────────────────────────────────────────────────────

const LANGUAGE_PATTERNS: [RegExp, string][] = [
  [/\b(python|py)\b/i, "Python"],
  [/\b(javascript|js)\b/i, "JavaScript"],
  [/\b(typescript|ts)\b/i, "TypeScript"],
  [/\b(rust)\b/i, "Rust"],
  [/\b(golang|go)\b/i, "Go"],
  [/\bjava\b/i, "Java"],
  [/\bc#|csharp|dotnet\b/i, "C#"],
  [/\bc\+\+|cpp\b/i, "C++"],
  [/\b(ruby|rails)\b/i, "Ruby"],
  [/\b(swift)\b/i, "Swift"],
  [/\b(kotlin)\b/i, "Kotlin"],
  [/\b(php)\b/i, "PHP"],
  [/\b(r\s+language|rstats)\b/i, "R"],
  [/\b(bash|shell|zsh)\b/i, "Bash"],
  [/\b(sql)\b/i, "SQL"],
];

const FRAMEWORK_PATTERNS: [RegExp, string][] = [
  [/\b(next\.?js|nextjs)\b/i, "Next.js"],
  [/\b(react)\b/i, "React"],
  [/\b(vue\.?js|vuejs)\b/i, "Vue"],
  [/\b(angular)\b/i, "Angular"],
  [/\b(svelte)\b/i, "Svelte"],
  [/\b(express\.?js|expressjs)\b/i, "Express"],
  [/\b(fastapi)\b/i, "FastAPI"],
  [/\b(django)\b/i, "Django"],
  [/\b(flask)\b/i, "Flask"],
  [/\b(tailwind)\b/i, "Tailwind CSS"],
  [/\b(prisma)\b/i, "Prisma"],
  [/\b(supabase)\b/i, "Supabase"],
  [/\b(firebase)\b/i, "Firebase"],
  [/\b(docker)\b/i, "Docker"],
  [/\b(kubernetes|k8s)\b/i, "Kubernetes"],
  [/\b(graphql)\b/i, "GraphQL"],
];

const ROLE_PATTERNS: [RegExp, string][] = [
  [/\b(i'm a|i am a|work as a?|i'm an)\s+(frontend|front.?end)\s*(dev|developer|engineer)?/i, "frontend developer"],
  [/\b(i'm a|i am a|work as a?|i'm an)\s+(backend|back.?end)\s*(dev|developer|engineer)?/i, "backend developer"],
  [/\b(i'm a|i am a|work as a?|i'm an)\s+(full.?stack)\s*(dev|developer|engineer)?/i, "full-stack developer"],
  [/\b(i'm a|i am a|work as a?|i'm an)\s+(data\s*scientist|ml\s*engineer|ai\s*engineer)/i, "data scientist"],
  [/\b(i'm a|i am a|work as a?|i'm an)\s+(student|learner|beginner)\b/i, "student"],
  [/\b(i'm a|i am a|work as a?|i'm an)\s+(devops|platform|sre|site\s*reliability)\b/i, "DevOps engineer"],
  [/\b(i'm a|i am a|work as a?)\s+(software\s*(dev|developer|engineer))\b/i, "software developer"],
  [/\b(learning|studying)\s+(to code|programming|web dev|software)/i, "student"],
];

const PROJECT_PATTERNS: RegExp[] = [
  /(?:i'?m?\s*(?:building|working\s*on|creating|making|developing))\s+(?:a|an|the|my)?\s*(.{10,80}?)(?:\.|,|$)/i,
  /(?:my\s+(?:project|app|website|side\s*project|startup|product))\s+(?:is|does|has|involves)?\s*(.{5,80}?)(?:\.|,|$)/i,
];

// ─── Skill level heuristics ───────────────────────────────────────────────────

const BEGINNER_SIGNALS = [
  /\b(what is|what are|what does|i don'?t know|i'?m new to|i'?m a beginner|never used|just started|first time|how do i even|don'?t understand)\b/i,
  /\b(i'?m learning|i'?m studying|teach me|explain to me like|eli5|layman)\b/i,
];

const EXPERT_SIGNALS = [
  /\b(performance|optimization|trade.?off|benchmark|profil|bottleneck|complexity|big.?o|algorithm)\b/i,
  /\b(design pattern|solid principle|dependency injection|microservice|distributed|concurrent|thread.?safe)\b/i,
  /\b(monad|functor|higher.?order|closure|prototype chain|event loop|garbage collect|memory leak)\b/i,
  /\b(refactor|abstract|interface|polymorphism|inheritance|encapsulation)\b/i,
];

const CONCISE_SIGNALS = [
  /\b(just|quickly|brief|short|simple|tl;?dr|summary|tldr)\b/i,
  /^(how do i|show me|give me|write me|make me)\b/i,
];

const DETAILED_SIGNALS = [
  /\b(explain|detailed|in.?depth|step.?by.?step|walk me through|breakdown|thoroughly|comprehensive|deep\s*dive)\b/i,
  /\b(why does|how does|what happens when|how exactly|the theory|internals)\b/i,
];

// ─── Extract signals from a single message ───────────────────────────────────

interface Signals {
  languages: string[];
  frameworks: string[];
  role: string | null;
  projectCtx: string | null;
  skillDelta: number;   // positive = more expert evidence
  styleDelta: number;   // positive = prefers detail, negative = prefers concise
}

export function extractSignals(text: string): Signals {
  const signals: Signals = {
    languages: [], frameworks: [], role: null, projectCtx: null,
    skillDelta: 0, styleDelta: 0,
  };

  for (const [pattern, lang] of LANGUAGE_PATTERNS) {
    if (pattern.test(text)) signals.languages.push(lang);
  }
  for (const [pattern, fw] of FRAMEWORK_PATTERNS) {
    if (pattern.test(text)) signals.frameworks.push(fw);
  }
  for (const [pattern, role] of ROLE_PATTERNS) {
    if (pattern.test(text)) { signals.role = role; break; }
  }
  for (const pattern of PROJECT_PATTERNS) {
    const m = text.match(pattern);
    if (m?.[1]?.trim()) { signals.projectCtx = m[1].trim(); break; }
  }

  for (const p of BEGINNER_SIGNALS) if (p.test(text)) signals.skillDelta -= 1;
  for (const p of EXPERT_SIGNALS)   if (p.test(text)) signals.skillDelta += 1;
  for (const p of CONCISE_SIGNALS)  if (p.test(text)) signals.styleDelta -= 1;
  for (const p of DETAILED_SIGNALS) if (p.test(text)) signals.styleDelta += 1;

  return signals;
}

function resolveSkillLevel(
  current: SkillLevel,
  delta: number,
  messageCount: number
): SkillLevel {
  const score = { unknown: 0, beginner: -2, intermediate: 0, expert: 2 }[current] + delta;
  if (messageCount < 3) return "unknown";
  if (score <= -1) return "beginner";
  if (score >= 2) return "expert";
  return "intermediate";
}

function resolveStyle(current: PrefStyle, delta: number): PrefStyle {
  const score = { concise: -1, balanced: 0, detailed: 1 }[current] + delta;
  if (score <= -1) return "concise";
  if (score >= 1) return "detailed";
  return "balanced";
}

// ─── DB operations ────────────────────────────────────────────────────────────

export async function getOrCreateProfile(userId: string): Promise<UserProfileData> {
  const row = await prisma.userProfile.findUnique({ where: { userId } });
  if (!row) {
    return {
      skillLevel: "unknown", languages: [], frameworks: [],
      role: null, projectCtx: null, prefStyle: "balanced", messageCount: 0,
    };
  }
  return {
    skillLevel: row.skillLevel as SkillLevel,
    languages: JSON.parse(row.languages),
    frameworks: JSON.parse(row.frameworks),
    role: row.role,
    projectCtx: row.projectCtx,
    prefStyle: row.prefStyle as PrefStyle,
    messageCount: row.messageCount,
  };
}

export async function updateUserProfile(
  userId: string,
  userMessage: string
): Promise<void> {
  try {
    const current = await getOrCreateProfile(userId);
    const signals = extractSignals(userMessage);

    const newLanguages = Array.from(new Set([...current.languages, ...signals.languages])).slice(0, 10);
    const newFrameworks = Array.from(new Set([...current.frameworks, ...signals.frameworks])).slice(0, 10);
    const newRole = signals.role || current.role;
    const newProject = signals.projectCtx || current.projectCtx;
    const newCount = current.messageCount + 1;
    const newSkill = resolveSkillLevel(current.skillLevel, signals.skillDelta, newCount);
    const newStyle = resolveStyle(current.prefStyle, signals.styleDelta);

    await prisma.userProfile.upsert({
      where: { userId },
      create: {
        userId,
        skillLevel: newSkill,
        languages: JSON.stringify(newLanguages),
        frameworks: JSON.stringify(newFrameworks),
        role: newRole,
        projectCtx: newProject,
        prefStyle: newStyle,
        messageCount: newCount,
      },
      update: {
        skillLevel: newSkill,
        languages: JSON.stringify(newLanguages),
        frameworks: JSON.stringify(newFrameworks),
        role: newRole ?? undefined,
        projectCtx: newProject ?? undefined,
        prefStyle: newStyle,
        messageCount: newCount,
      },
    });
  } catch {
    // Non-critical, fail silently
  }
}

// ─── System prompt section builder ────────────────────────────────────────────

export function buildPersonalizationSection(profile: UserProfileData): string {
  if (profile.messageCount === 0) return "";

  const parts: string[] = [];

  // Skill-adaptive response style
  const styleInstructions: Record<SkillLevel, string> = {
    beginner:
      "The user is a beginner — use simple language, avoid jargon, explain with analogies, break things into numbered steps, and always explain *why*, not just *how*.",
    intermediate:
      "The user has intermediate experience — assume familiarity with basic concepts, use standard terminology, include code examples.",
    expert:
      "The user is experienced — be direct and technical. Skip basic explanations, use precise terminology, focus on trade-offs, edge cases, and advanced considerations.",
    unknown: "",
  };

  const styleHint = styleInstructions[profile.skillLevel];
  if (styleHint) parts.push(styleHint);

  // Response length preference
  const lengthHints: Record<PrefStyle, string> = {
    concise: "This user prefers concise answers — be brief and direct. Use short code blocks, not long walls of text.",
    detailed: "This user prefers detailed explanations — be thorough and comprehensive.",
    balanced: "",
  };
  const lengthHint = lengthHints[profile.prefStyle];
  if (lengthHint) parts.push(lengthHint);

  // Tech stack context
  const techContext: string[] = [];
  if (profile.languages.length > 0)
    techContext.push(`Languages: ${profile.languages.join(", ")}`);
  if (profile.frameworks.length > 0)
    techContext.push(`Frameworks: ${profile.frameworks.join(", ")}`);
  if (techContext.length > 0)
    parts.push(`User's tech stack — ${techContext.join(". ")}. Prefer these when writing code examples unless asked otherwise.`);

  // Role context
  if (profile.role)
    parts.push(`User's role: ${profile.role}.`);

  // Current project
  if (profile.projectCtx)
    parts.push(`What the user is building: "${profile.projectCtx}" — keep this in mind for relevant suggestions.`);

  if (parts.length === 0) return "";
  return "User personalization:\n" + parts.map((p) => `- ${p}`).join("\n");
}
