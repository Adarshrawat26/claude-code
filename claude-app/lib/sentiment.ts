export type Sentiment =
  | "positive"
  | "negative"
  | "neutral"
  | "curious"
  | "frustrated"
  | "love"
  | "anger"
  | "lust";

export interface SentimentResult {
  sentiment: Sentiment;
  confidence: number;
  emoji: string;
  label: string;
}

const LEXICON: Record<Sentiment, string[]> = {
  positive: [
    "thanks", "thank you", "great", "awesome", "amazing", "perfect",
    "excellent", "wonderful", "appreciate", "nice", "cool", "fantastic",
    "good job", "well done", "brilliant", "helpful", "impressed", "beautiful",
    "exactly", "yes", "works", "solved", "happy", "excited", "glad",
  ],
  negative: [
    "hate", "terrible", "awful", "worst", "horrible", "disgusting", "ugly",
    "useless", "waste", "disappointed", "sad", "bad", "poor", "stupid",
    "sucks", "annoying", "pathetic", "garbage", "trash", "rubbish",
  ],
  frustrated: [
    "doesn't work", "not working", "broken", "wrong", "error", "bug",
    "why isn't", "can't", "won't", "stuck", "confused", "frustrated",
    "help me", "still not", "keeps", "failing", "crash", "issue",
    "problem", "impossible", "again", "already tried", "nothing works",
    "what the", "ugh", "wtf", "ffs", "damn", "fix this", "infinite",
  ],
  curious: [
    "how", "what", "why", "explain", "tell me", "can you", "could you",
    "what is", "how does", "how do", "what are", "is it possible",
    "difference between", "compare", "learn", "understand", "teach",
    "show me", "example", "tutorial", "guide", "overview", "help me understand",
  ],
  love: [
    "love", "i love", "adore", "cherish", "affection", "heart", "miss you",
    "care about", "devoted", "passionate about", "obsessed with", "can't stop thinking",
    "means everything", "mean the world", "deeply care", "in love", "fallen for",
    "soulmate", "forever", "together", "romantic", "sweetheart", "darling", "dear",
    "fond of", "attachment", "warmth", "tenderness", "embrace", "connected",
  ],
  anger: [
    "furious", "rage", "outraged", "livid", "infuriated", "enraged", "seething",
    "pissed", "mad", "angry", "fed up", "sick of", "can't stand", "how dare",
    "unacceptable", "ridiculous", "absurd", "disgrace", "offensive", "appalling",
    "absolutely not", "enough", "stop this", "screw this", "this is wrong",
    "unfair", "injustice", "betrayed", "lied to", "disrespected", "insulted",
  ],
  lust: [
    "desire", "craving", "obsessed", "can't resist", "tempting", "irresistible",
    "addicted", "intense urge", "desperate for", "need this", "want so badly",
    "can't get enough", "consuming", "all i think about", "fixated", "captivated",
    "drawn to", "magnetized", "compelled", "driven by", "yearning", "longing",
    "hunger for", "thirst for", "burning for", "aching for",
  ],
  neutral: [],
};

const PUNCTUATION_SIGNALS: Array<{ pattern: RegExp; sentiment: Sentiment; weight: number }> = [
  { pattern: /\?\s*$/,       sentiment: "curious",    weight: 0.3 },
  { pattern: /\.{3,}/,       sentiment: "frustrated", weight: 0.2 },
  { pattern: /[A-Z]{4,}/,    sentiment: "frustrated", weight: 0.3 },
  { pattern: /[❤️💕💗💓💞💖]/,  sentiment: "love",        weight: 0.5 },
  { pattern: /[😡🤬👊💢]/,     sentiment: "anger",       weight: 0.5 },
  { pattern: /[🔥😍🥵💋]/,     sentiment: "lust",        weight: 0.4 },
];

const SENTIMENT_META: Record<Sentiment, { emoji: string; label: string }> = {
  positive:   { emoji: "😊", label: "Positive" },
  negative:   { emoji: "😔", label: "Negative" },
  frustrated: { emoji: "😤", label: "Frustrated" },
  curious:    { emoji: "🤔", label: "Curious" },
  neutral:    { emoji: "😐", label: "Neutral" },
  love:       { emoji: "❤️",  label: "Love" },
  anger:      { emoji: "😡", label: "Anger" },
  lust:       { emoji: "🔥", label: "Desire" },
};

export function analyzeSentiment(text: string): SentimentResult {
  const lower = text.toLowerCase().trim();
  const scores: Record<Sentiment, number> = {
    positive: 0, negative: 0, frustrated: 0, curious: 0, neutral: 0.1,
    love: 0, anger: 0, lust: 0,
  };

  for (const [sentiment, words] of Object.entries(LEXICON) as [Sentiment, string[]][]) {
    for (const word of words) {
      if (lower.includes(word)) {
        scores[sentiment] += 1;
      }
    }
  }

  for (const { pattern, sentiment, weight } of PUNCTUATION_SIGNALS) {
    if (pattern.test(text)) {
      scores[sentiment] += weight;
    }
  }

  if (/!{2,}/.test(text)) {
    if (scores.positive > scores.frustrated) {
      scores.positive += 0.3;
    } else {
      scores.frustrated += 0.3;
    }
  }

  if (lower.length < 10 && !lower.includes("?")) {
    scores.neutral += 0.5;
  }

  let best: Sentiment = "neutral";
  let bestScore = 0;
  for (const [s, score] of Object.entries(scores) as [Sentiment, number][]) {
    if (score > bestScore) {
      bestScore = score;
      best = s;
    }
  }

  const total = Object.values(scores).reduce((a, b) => a + b, 0);
  const confidence = total > 0 ? Math.min(bestScore / total, 1) : 0.5;

  return {
    sentiment: best,
    confidence: Math.round(confidence * 100) / 100,
    ...SENTIMENT_META[best],
  };
}

export function getSentimentPromptHint(result: SentimentResult): string {
  const hints: Record<Sentiment, string> = {
    positive:   "The user seems happy. Match their positive energy and be enthusiastic.",
    negative:   "The user seems unhappy. Be empathetic, acknowledge their feelings, and focus on helping them.",
    frustrated: "The user appears frustrated. Be patient, acknowledge the difficulty, provide clear step-by-step solutions, and skip lengthy preambles.",
    curious:    "The user is curious and wants to learn. Give clear, structured explanations with examples.",
    neutral:    "",
    love:       "The user is expressing love or deep affection. Respond with warmth, kindness, and emotional sensitivity. Be gentle and supportive.",
    anger:      "The user is angry or upset. Stay calm and composed. Acknowledge their frustration without being defensive. Be direct, respectful, and solution-focused.",
    lust:       "The user is expressing strong desire or craving for something. Match their intensity and enthusiasm. Be bold and engaging in your response.",
  };
  return hints[result.sentiment];
}
