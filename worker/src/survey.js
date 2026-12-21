// The waitlist questions and the Pro price test, as the server sees them.
// The page (landing/offer_content.py and landing/_src/offer.js) must use exactly
// these values; worker/test/offer.test.js checks that they agree.

// Q1 to Q4: single choice. The stored value is the short code, never free text.
export const QUESTIONS = {
  situation: ["solo", "agency", "bookkeeper", "small-business", "other"],
  outcome: ["paid-faster", "less-awkward", "fewer-silent", "small-claims-record", "other"],
  blocker: ["manual-reminders", "app-reminders", "avoiding-it", "collection-agency", "nothing-yet", "other"],
  budget: ["free-only", "under-10", "10-25", "25-50", "over-50"],
};
export const ANSWER_FIELDS = Object.keys(QUESTIONS);
export const NOTES_MAX = 500;

// The planned Pro tiers and the three price arms (USD per month).
export const TIERS = ["solo", "pro", "agency"];
export const ARMS = {
  A: { solo: 5, pro: 12, agency: 29 },
  B: { solo: 9, pro: 19, agency: 49 },
  C: { solo: 15, pro: 29, agency: 79 },
};
export const ARM_NAMES = Object.keys(ARMS);

// Events a browser may send. waitlist_submit is only ever written by the server,
// when a new signup is stored, so it cannot be inflated from outside.
export const CLIENT_EVENTS = ["offer_view", "tier_click"];

export function cleanArm(v) {
  return typeof v === "string" && ARM_NAMES.includes(v) ? v : null;
}

export function cleanTier(v) {
  return typeof v === "string" && TIERS.includes(v) ? v : null;
}

function truthy(v) {
  return v === true || v === 1 || v === "1" || v === "on" || v === "yes" || v === "true";
}

// Validates the five questions and the investor checkbox.
// Returns { answers: null } for an email-only signup (older pages and clients),
// { answers: {...} } for a complete set, or { error } if anything is off.
export function validateAnswers(d) {
  const present = ANSWER_FIELDS.some((k) => d[k] !== undefined && d[k] !== null && d[k] !== "");
  if (!present) return { answers: null };
  const answers = {};
  for (const k of ANSWER_FIELDS) {
    const v = d[k];
    if (typeof v !== "string" || !QUESTIONS[k].includes(v)) {
      return { error: "Please answer all four multiple choice questions.", field: k };
    }
    answers[k] = v;
  }
  let notes = d.notes ?? "";
  if (typeof notes !== "string") return { error: "Please keep the last answer to plain text.", field: "notes" };
  notes = notes.replace(/[\u0000-\u0008\u000b\u000c\u000e-\u001f\u007f]/g, " ").replace(/\r\n?/g, "\n").trim();
  if (notes.length > NOTES_MAX) {
    return { error: `Please keep the last answer under ${NOTES_MAX} characters.`, field: "notes" };
  }
  answers.notes = notes || null;
  answers.angel = truthy(d.angel) ? 1 : 0;
  return { answers };
}

// Validates a browser event. Returns { event } or { error }.
export function validateEvent(d) {
  const keys = Object.keys(d);
  if (keys.some((k) => !["name", "arm", "tier"].includes(k))) return { error: "Unexpected field." };
  if (!CLIENT_EVENTS.includes(d.name)) return { error: "Unknown event." };
  const arm = cleanArm(d.arm);
  if (!arm) return { error: "Unknown arm." };
  if (d.name === "tier_click") {
    const tier = cleanTier(d.tier);
    if (!tier) return { error: "Unknown tier." };
    return { event: { name: d.name, arm, tier } };
  }
  if (d.tier !== undefined && d.tier !== null) return { error: "offer_view has no tier." };
  return { event: { name: d.name, arm, tier: null } };
}
