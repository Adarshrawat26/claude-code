/**
 * Automatic Quality Gate — replaces manual thumbs up/down.
 *
 * Every response passes through this layer BEFORE being added to
 * training data. It scores the response on multiple dimensions
 * and only allows high-quality examples into the dataset.
 *
 * Scoring dimensions:
 *   1. Coherence    — is the text readable and logical?
 *   2. Relevance    — does the response match the question?
 *   3. Completeness — is it a full answer or cut off?
 *   4. Code quality — if code is present, is it valid?
 *   5. No garbage   — no repetition loops, no nonsense
 */

export interface QualityScore {
  pass: boolean;
  total: number;        // 0-100
  breakdown: {
    coherence: number;    // 0-20
    relevance: number;    // 0-20
    completeness: number; // 0-20
    codeQuality: number;  // 0-20
    noGarbage: number;    // 0-20
  };
  reasons: string[];
}

const PASS_THRESHOLD = 55;

// ─── Coherence: is the text readable? ────────────────────────────────────

function scoreCoherence(text: string): { score: number; reasons: string[] } {
  const reasons: string[] = [];
  let score = 20;

  // Sentences should end with punctuation
  const sentences = text.split(/[.!?]\s/);
  if (sentences.length < 2 && text.length > 100) {
    score -= 5;
    reasons.push("No sentence structure");
  }

  // Average word length (gibberish tends to have very short or very long "words")
  const words = text.split(/\s+/).filter(w => w.length > 0);
  if (words.length > 0) {
    const avgWordLen = words.reduce((s, w) => s + w.length, 0) / words.length;
    if (avgWordLen < 2 || avgWordLen > 15) {
      score -= 8;
      reasons.push("Abnormal word lengths");
    }
  }

  // Too many special characters relative to text
  const specialRatio = (text.match(/[^a-zA-Z0-9\s.,!?;:'"()\-\/\n#*`\[\]{}=<>@+_]/g) || []).length / Math.max(text.length, 1);
  if (specialRatio > 0.15) {
    score -= 6;
    reasons.push("Too many special characters");
  }

  // Very short response for a non-trivial question
  if (text.length < 30) {
    score -= 10;
    reasons.push("Response too short");
  }

  return { score: Math.max(0, score), reasons };
}

// ─── Relevance: does response match the question? ────────────────────────

function scoreRelevance(question: string, answer: string): { score: number; reasons: string[] } {
  const reasons: string[] = [];
  let score = 20;

  const qWords = new Set(
    question.toLowerCase().split(/\s+/)
      .filter(w => w.length > 3)
      .filter(w => !["what", "which", "where", "when", "would", "could", "should", "about", "this", "that", "with", "from", "have", "been", "will", "your", "does", "like", "make", "help"].includes(w))
  );

  if (qWords.size === 0) return { score: 15, reasons: [] };

  const aLower = answer.toLowerCase();
  let matchCount = 0;
  for (const word of qWords) {
    if (aLower.includes(word)) matchCount++;
  }

  const matchRatio = matchCount / qWords.size;
  if (matchRatio < 0.1) {
    score -= 12;
    reasons.push("Response doesn't address the question");
  } else if (matchRatio < 0.3) {
    score -= 6;
    reasons.push("Weak relevance to question");
  }

  return { score: Math.max(0, score), reasons };
}

// ─── Completeness: is it a full answer? ──────────────────────────────────

function scoreCompleteness(text: string): { score: number; reasons: string[] } {
  const reasons: string[] = [];
  let score = 20;

  // Check for truncation signals
  const truncationPatterns = [
    /\.{3,}$/,                           // ends with ...
    /\b(cont|continued|to be|tbc)\s*$/i, // cut off mid-sentence
    /[a-z]$/,                            // ends with lowercase (mid-word)
    /,\s*$/,                             // ends with comma
  ];

  for (const pattern of truncationPatterns) {
    if (pattern.test(text.trim())) {
      score -= 5;
      reasons.push("Response appears truncated");
      break;
    }
  }

  // Open code blocks without closing
  const openBlocks = (text.match(/```/g) || []).length;
  if (openBlocks % 2 !== 0) {
    score -= 8;
    reasons.push("Unclosed code block");
  }

  // Open artifact tags without closing
  const openArtifacts = (text.match(/<antArtifact/g) || []).length;
  const closeArtifacts = (text.match(/<\/antArtifact>/g) || []).length;
  if (openArtifacts > closeArtifacts) {
    score -= 8;
    reasons.push("Unclosed artifact tag");
  }

  // Unfinished lists (starts numbered items but stops abruptly)
  const listItems = text.match(/^\d+\./gm) || [];
  if (listItems.length === 1 && text.length > 200) {
    score -= 3;
    reasons.push("Incomplete list");
  }

  return { score: Math.max(0, score), reasons };
}

// ─── Code Quality: if code exists, is it reasonable? ─────────────────────

function scoreCodeQuality(text: string): { score: number; reasons: string[] } {
  const reasons: string[] = [];

  // Extract code blocks
  const codeBlocks = text.match(/```[\s\S]*?```/g) || [];
  const artifactCode = text.match(/<antArtifact[\s\S]*?<\/antArtifact>/g) || [];
  const allCode = [...codeBlocks, ...artifactCode];

  if (allCode.length === 0) return { score: 15, reasons: [] }; // no code = neutral score

  let score = 20;

  for (const block of allCode) {
    // Empty code block
    if (block.replace(/```\w*\n?|```|<\/?antArtifact[^>]*>/g, "").trim().length < 5) {
      score -= 8;
      reasons.push("Empty code block");
      continue;
    }

    // Mismatched brackets/parens
    const opens = (block.match(/[({[]/g) || []).length;
    const closes = (block.match(/[)}\]]/g) || []).length;
    if (Math.abs(opens - closes) > 3) {
      score -= 6;
      reasons.push("Mismatched brackets in code");
    }

    // Placeholder code
    if (/\/\/\s*\.{3}|#\s*\.{3}|TODO|FIXME|pass\s*#|raise NotImplementedError/i.test(block)) {
      score -= 4;
      reasons.push("Code contains placeholders");
    }
  }

  return { score: Math.max(0, score), reasons };
}

// ─── No Garbage: detect repetition, nonsense, failure modes ──────────────

function scoreNoGarbage(text: string): { score: number; reasons: string[] } {
  const reasons: string[] = [];
  let score = 20;

  // Repetition detection (5-gram overlap)
  const words = text.split(/\s+/);
  if (words.length >= 20) {
    const chunks = new Set<string>();
    let dupeCount = 0;
    for (let i = 0; i <= words.length - 5; i++) {
      const chunk = words.slice(i, i + 5).join(" ");
      if (chunks.has(chunk)) dupeCount++;
      chunks.add(chunk);
    }
    const repetitionRatio = dupeCount / Math.max(chunks.size, 1);
    if (repetitionRatio > 0.3) {
      score = 0;
      reasons.push(`Heavy repetition (${(repetitionRatio * 100).toFixed(0)}% repeated)`);
    } else if (repetitionRatio > 0.15) {
      score -= 10;
      reasons.push("Moderate repetition detected");
    }
  }

  // Long runs of the same character or word
  if (/(.)\1{15,}/.test(text)) {
    score -= 15;
    reasons.push("Character repetition loop");
  }
  if (/(\b\w+\b)(?:\s+\1){5,}/i.test(text)) {
    score -= 15;
    reasons.push("Word repetition loop");
  }

  // Dash/em-dash spam (common failure mode)
  const dashCount = (text.match(/\s—\s/g) || []).length;
  if (dashCount > 20) {
    score = 0;
    reasons.push("Dash spam (known garbage pattern)");
  }

  // Error responses
  if (/^(error|Error:|I'm sorry, I (can't|cannot)|I apologize|As an AI)/i.test(text.trim())) {
    score -= 10;
    reasons.push("Error or refusal response");
  }

  // Response is just the question repeated
  if (text.length < 200 && /\?\s*$/.test(text)) {
    score -= 8;
    reasons.push("Response appears to be a question, not an answer");
  }

  return { score: Math.max(0, score), reasons };
}

// ─── Main scorer ─────────────────────────────────────────────────────────

export function scoreResponse(question: string, answer: string): QualityScore {
  const coherence = scoreCoherence(answer);
  const relevance = scoreRelevance(question, answer);
  const completeness = scoreCompleteness(answer);
  const codeQuality = scoreCodeQuality(answer);
  const noGarbage = scoreNoGarbage(answer);

  const breakdown = {
    coherence: coherence.score,
    relevance: relevance.score,
    completeness: completeness.score,
    codeQuality: codeQuality.score,
    noGarbage: noGarbage.score,
  };

  const total = Object.values(breakdown).reduce((a, b) => a + b, 0);
  const reasons = [
    ...coherence.reasons,
    ...relevance.reasons,
    ...completeness.reasons,
    ...codeQuality.reasons,
    ...noGarbage.reasons,
  ];

  return {
    pass: total >= PASS_THRESHOLD,
    total,
    breakdown,
    reasons,
  };
}
