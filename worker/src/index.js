// Late Pay Desk API: waitlist signups with five questions, anonymous price-test
// events, an admin count, and the opt-in CLI ping.
// Static files come from the [assets] binding; only /api/* reaches this code.
//
// Privacy rules enforced here:
// - The raw IP is never stored. Rate limiting uses SHA-256(IP_SALT + ":" + ip).
// - Signups store email, optional "how do you invoice", source (a page path or a short
//   ref tag, validated) and time, plus the five waitlist answers (multiple choice codes,
//   one optional note), the investor checkbox, and the Pro tier and price arm they saw.
// - Events store a name, a price arm, a tier and the day. No email, IP or visitor id.
// - Arrivals and "Before I start" card events are daily totals. Nothing from a card is accepted.
// - Pings accept exactly four anonymous fields and reject anything else.

const EMAIL_RE = /^[^\s@"<>(),;:\\[\]]+@[^\s@"<>(),;:\\[\]]+\.[A-Za-z]{2,}$/;
const DATE_RE = /^\d{4}-\d{2}-\d{2}$/;
const HEX32_RE = /^[a-f0-9]{32}$/;
// A signup's source is either a short ref tag (?ref=newsletter, tool-late-fee-calculator)
// or a same-site path (/templates/). Anything else is dropped, not stored.
const REF_RE = /^[A-Za-z0-9-]{1,40}$/;
const PATH_RE = /^\/[A-Za-z0-9\/_.-]{0,99}$/;
import { validCard, logCard, cardReport } from "./card.js";
import { validateAnswers, validateEvent, cleanArm, cleanTier, QUESTIONS, ANSWER_FIELDS, ARM_NAMES, TIERS } from "./survey.js";

const PING_FIELDS = ["install_id", "days_since_first_import", "promise_updates", "last_promise_dates"];

// [max hits, window in ms] per salted IP hash.
export const LIMITS = {
  waitlist: [5, 10 * 60 * 1000],
  ping: [20, 60 * 60 * 1000],
  count: [30, 10 * 60 * 1000],
  event: [60, 10 * 60 * 1000],
};

function allowedOrigins(env) {
  const extra = (env.EXTRA_ORIGINS || "").split(",").map((s) => s.trim()).filter(Boolean);
  return new Set([env.SITE_ORIGIN, ...extra].filter(Boolean));
}

function corsHeaders(req, env) {
  const origin = req.headers.get("Origin");
  if (origin && allowedOrigins(env).has(origin)) {
    return {
      "Access-Control-Allow-Origin": origin,
      "Access-Control-Allow-Methods": "POST, OPTIONS",
      "Access-Control-Allow-Headers": "Content-Type",
      "Access-Control-Max-Age": "86400",
      Vary: "Origin",
    };
  }
  return { Vary: "Origin" };
}

function json(req, env, status, body, extra = {}) {
  return new Response(JSON.stringify(body), {
    status,
    headers: {
      "Content-Type": "application/json; charset=utf-8",
      "Cache-Control": "no-store",
      "X-Content-Type-Options": "nosniff",
      ...corsHeaders(req, env),
      ...extra,
    },
  });
}

export async function sha256Hex(text) {
  const buf = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(text));
  return [...new Uint8Array(buf)].map((b) => b.toString(16).padStart(2, "0")).join("");
}

async function ipHash(req, env) {
  const ip = req.headers.get("CF-Connecting-IP") || "unknown";
  return sha256Hex(`${env.IP_SALT || ""}:${ip}`);
}

// Returns true if this request is over the limit for its route.
async function rateLimited(req, env, route, now) {
  const [max, windowMs] = LIMITS[route];
  const win = Math.floor(now / windowMs);
  const hash = await ipHash(req, env);
  const row = await env.DB.prepare(
    `INSERT INTO rate_limits (ip_hash, route, win, hits) VALUES (?1, ?2, ?3, 1)
     ON CONFLICT (ip_hash, route, win) DO UPDATE SET hits = hits + 1
     RETURNING hits`
  ).bind(hash, route, win).first();
  // Old windows are useless; drop them now and then so the table stays tiny.
  if (Math.random() < 0.05) {
    await env.DB.prepare("DELETE FROM rate_limits WHERE route = ?1 AND win < ?2").bind(route, win - 1).run();
  }
  return (row?.hits ?? 1) > max;
}

// A cross-site browser request from any other origin is refused. Requests with no
// Origin header (curl, the CLI) are allowed; they are still rate limited.
function originRejected(req, env) {
  const origin = req.headers.get("Origin");
  return Boolean(origin) && !allowedOrigins(env).has(origin);
}

async function readBody(req) {
  const type = (req.headers.get("Content-Type") || "").toLowerCase();
  const text = await req.text();
  if (text.length > 4096) return { tooLarge: true };
  if (type.includes("application/json")) {
    try {
      const v = JSON.parse(text);
      return v && typeof v === "object" && !Array.isArray(v) ? { data: v, form: false } : { bad: true };
    } catch {
      return { bad: true };
    }
  }
  if (type.includes("application/x-www-form-urlencoded")) {
    return { data: Object.fromEntries(new URLSearchParams(text)), form: true };
  }
  return { bad: true };
}

function clean(v, max) {
  if (v === undefined || v === null) return null;
  const s = String(v).replace(/[\u0000-\u001f\u007f]/g, " ").trim().slice(0, max);
  return s || null;
}

export function cleanSource(v) {
  if (typeof v !== "string") return null;
  const s = v.trim();
  return REF_RE.test(s) || PATH_RE.test(s) ? s : null;
}

async function waitlist(req, env, now) {
  if (originRejected(req, env)) return json(req, env, 403, { ok: false, error: "Origin not allowed." });
  const body = await readBody(req);
  if (body.tooLarge) return json(req, env, 413, { ok: false, error: "Request too large." });
  if (body.bad) return json(req, env, 400, { ok: false, error: "Send JSON or a form." });
  const d = body.data;

  // Honeypot: real people never see or fill the "website" field.
  if (clean(d.website, 200)) return json(req, env, 400, { ok: false, error: "Rejected." });

  if (await rateLimited(req, env, "waitlist", now)) {
    return json(req, env, 429, { ok: false, error: "Too many requests. Try again in a few minutes." },
      { "Retry-After": "600" });
  }

  const email = String(d.email ?? "").trim().toLowerCase();
  if (email.length < 6 || email.length > 254 || !EMAIL_RE.test(email)) {
    return json(req, env, 400, { ok: false, error: "Please enter a valid email address." });
  }
  const checked = validateAnswers(d);
  if (checked.error) return json(req, env, 400, { ok: false, error: checked.error, field: checked.field });
  const invoicing = clean(d.invoicing, 200);
  const source = cleanSource(d.source);
  const arm = cleanArm(d.arm);
  const tier = cleanTier(d.tier);
  const created = new Date(now).toISOString();

  const res = await env.DB.prepare(
    `INSERT INTO signups (email, invoicing, source, created_at) VALUES (?1, ?2, ?3, ?4)
     ON CONFLICT (email) DO NOTHING`
  ).bind(email, invoicing, source, created).run();
  // An existing email is never overwritten, so nobody can change someone else's answers.
  const duplicate = (res?.meta?.changes ?? 0) === 0;
  if (!duplicate) {
    const a = checked.answers;
    if (a) {
      await env.DB.prepare(
        `INSERT INTO answers (signup_id, situation, outcome, blocker, budget, notes, angel, tier, arm, created_at)
         SELECT id, ?2, ?3, ?4, ?5, ?6, ?7, ?8, ?9, ?10 FROM signups WHERE email = ?1`
      ).bind(email, a.situation, a.outcome, a.blocker, a.budget, a.notes, a.angel, tier, arm, created).run();
    }
    if (arm) await logEvent(env, "waitlist_submit", arm, tier, now);
  }

  if (body.form) {
    // No-JS fallback: send the browser back to the page with a thank-you flag.
    return new Response(null, { status: 303, headers: { Location: "/?joined=1#waitlist", "Cache-Control": "no-store" } });
  }
  return json(req, env, 200, { ok: true, duplicate });
}

async function logEvent(env, name, arm, tier, now) {
  await env.DB.prepare("INSERT INTO events (name, arm, tier, day) VALUES (?1, ?2, ?3, ?4)")
    .bind(name, arm, tier, new Date(now).toISOString().slice(0, 10)).run();
}

// Anonymous arrival: {"name":"visit","source":"yt-gary-apc1","page":"/tools/"}. Returns null if malformed.
const VISIT_TABLES = { visit: "visits", engaged: "engaged", tool_use: "tool_use" }; // engaged = first tap, key or scroll
const VISIT_SOURCE_RE = /^[a-z0-9-]{1,40}$/;
const VISIT_PAGE_RE = /^\/(?!\/)[A-Za-z0-9\/_.-]{0,99}$/;
export function validVisit(d) {
  if (!d || Object.keys(d).sort().join(",") !== "name,page,source" || !Object.hasOwn(VISIT_TABLES, d.name)) return null;
  if (typeof d.source !== "string" || !VISIT_SOURCE_RE.test(d.source)) return null;
  if (typeof d.page !== "string" || !VISIT_PAGE_RE.test(d.page)) return null;
  return { table: VISIT_TABLES[d.name], source: d.source, page: d.page };
}

async function logVisit(env, v, now) {
  await env.DB.prepare(
    `INSERT INTO ${v.table} (day, source, page, n) VALUES (?1, ?2, ?3, 1)
     ON CONFLICT (day, source, page) DO UPDATE SET n = n + 1`
  ).bind(new Date(now).toISOString().slice(0, 10), v.source, v.page).run();
}

// Arrivals for /api/count.
export async function visitReport(DB, table = "visits") {
  const rows = (await DB.prepare("SELECT day, source, page, n FROM " + table + " ORDER BY day, source, page").all()).results || [];
  const sum = (k) => rows.reduce((o, r) => { o[r[k]] = (o[r[k]] || 0) + Number(r.n); return o; }, Object.create(null));
  return { total: rows.reduce((n, r) => n + Number(r.n), 0), by_source: sum("source"), by_page: sum("page"), by_day: sum("day") };
}

// Anonymous events from the page: visit, engaged, the card_* counts, offer_view and tier_click only.
async function event(req, env, now) {
  if (originRejected(req, env)) return json(req, env, 403, { ok: false, error: "Origin not allowed." });
  const body = await readBody(req);
  if (body.tooLarge) return json(req, env, 413, { ok: false, error: "Request too large." });
  if (body.bad || body.form) return json(req, env, 400, { ok: false, error: "Send JSON." });
  const visit = validVisit(body.data);
  const card = visit ? null : validCard(body.data);
  const checked = visit || card ? {} : validateEvent(body.data);
  if (checked.error) return json(req, env, 400, { ok: false, error: checked.error });
  if (await rateLimited(req, env, "event", now)) {
    return json(req, env, 429, { ok: false, error: "Too many requests." }, { "Retry-After": "600" });
  }
  if (visit) {
    await logVisit(env, visit, now);
    return json(req, env, 200, { ok: true });
  }
  if (card) {
    await logCard(env, card, now);
    return json(req, env, 200, { ok: true });
  }
  const e = checked.event;
  await logEvent(env, e.name, e.arm, e.tier, now);
  return json(req, env, 200, { ok: true });
}

// The price test and the answers, summed for /api/count.
export async function offerReport(DB) {
  const zero = () => Object.fromEntries(ARM_NAMES.map((a) => [a, 0]));
  const arms = Object.fromEntries(ARM_NAMES.map((a) => [a, { views: 0, clicks: 0, submits: 0 }]));
  const tierClicks = Object.fromEntries(TIERS.map((t) => [t, { total: 0, by_arm: zero() }]));
  const tierSubmits = Object.fromEntries(TIERS.map((t) => [t, { total: 0, by_arm: zero() }]));
  const key = { offer_view: "views", tier_click: "clicks", waitlist_submit: "submits" };
  const ev = await DB.prepare(
    "SELECT name, arm, tier, COUNT(*) AS n FROM events GROUP BY name, arm, tier"
  ).all();
  for (const r of ev.results || []) {
    const n = Number(r.n);
    if (!arms[r.arm] || !key[r.name]) continue;
    arms[r.arm][key[r.name]] += n;
    if (r.tier && tierClicks[r.tier]) {
      const bucket = r.name === "tier_click" ? tierClicks : r.name === "waitlist_submit" ? tierSubmits : null;
      if (bucket) { bucket[r.tier].total += n; bucket[r.tier].by_arm[r.arm] += n; }
    }
  }
  for (const a of ARM_NAMES) {
    const x = arms[a];
    x.click_rate = x.views ? Math.round((x.clicks / x.views) * 1000) / 1000 : null;
    x.submit_rate = x.views ? Math.round((x.submits / x.views) * 1000) / 1000 : null;
  }

  const distributions = {};
  for (const q of ANSWER_FIELDS) {
    const rows = (await DB.prepare(`SELECT ${q} AS v, COUNT(*) AS n FROM answers GROUP BY ${q}`).all()).results || [];
    distributions[q] = Object.fromEntries(QUESTIONS[q].map((v) => [v, 0]));
    for (const r of rows) distributions[q][r.v] = Number(r.n);
  }
  const budgetByArm = Object.fromEntries(ARM_NAMES.map((a) => [a, Object.fromEntries(QUESTIONS.budget.map((v) => [v, 0]))]));
  const bba = (await DB.prepare(
    "SELECT arm, budget, COUNT(*) AS n FROM answers WHERE arm IS NOT NULL GROUP BY arm, budget"
  ).all()).results || [];
  for (const r of bba) if (budgetByArm[r.arm] && r.budget in budgetByArm[r.arm]) budgetByArm[r.arm][r.budget] = Number(r.n);
  const tot = await DB.prepare(
    "SELECT COUNT(*) AS n, COALESCE(SUM(angel), 0) AS angel, COUNT(notes) AS notes FROM answers"
  ).first();
  return {
    arms,
    tier_clicks: tierClicks,
    tier_submits: tierSubmits,
    answers: {
      total: Number(tot?.n ?? 0),
      with_notes: Number(tot?.notes ?? 0),
      angel_investor_yes: Number(tot?.angel ?? 0),
      ...distributions,
      budget_by_arm: budgetByArm,
    },
  };
}

function validPing(d) {
  const keys = Object.keys(d);
  if (keys.length !== PING_FIELDS.length || !PING_FIELDS.every((k) => keys.includes(k))) return false;
  if (typeof d.install_id !== "string" || !HEX32_RE.test(d.install_id)) return false;
  const days = d.days_since_first_import;
  if (days !== null && !(Number.isInteger(days) && days >= 0 && days <= 36500)) return false;
  if (!(Number.isInteger(d.promise_updates) && d.promise_updates >= 0 && d.promise_updates <= 1000000)) return false;
  const dates = d.last_promise_dates;
  if (!Array.isArray(dates) || dates.length > 3) return false;
  return dates.every((x) => typeof x === "string" && DATE_RE.test(x) && !Number.isNaN(Date.parse(x)));
}

async function ping(req, env, now) {
  if (originRejected(req, env)) return json(req, env, 403, { ok: false, error: "Origin not allowed." });
  const body = await readBody(req);
  if (body.tooLarge) return json(req, env, 413, { ok: false, error: "Request too large." });
  if (body.bad || body.form || !validPing(body.data)) {
    return json(req, env, 400, { ok: false, error: "Expected exactly: " + PING_FIELDS.join(", ") + "." });
  }
  if (await rateLimited(req, env, "ping", now)) {
    return json(req, env, 429, { ok: false, error: "Too many requests." }, { "Retry-After": "3600" });
  }
  const d = body.data;
  await env.DB.prepare(
    `INSERT INTO pings (install_id, days_since_first_import, promise_updates, last_promise_dates, received_at)
     VALUES (?1, ?2, ?3, ?4, ?5)`
  ).bind(d.install_id, d.days_since_first_import, d.promise_updates,
    JSON.stringify([...d.last_promise_dates].sort()), new Date(now).toISOString()).run();
  return json(req, env, 200, { ok: true });
}

function timingSafeEqual(a, b) {
  if (typeof a !== "string" || typeof b !== "string" || a.length !== b.length) return false;
  let diff = 0;
  for (let i = 0; i < a.length; i++) diff |= a.charCodeAt(i) ^ b.charCodeAt(i);
  return diff === 0;
}

// The activation gate: an install whose latest ping shows a promise update logged
// 7 or more days after its first import.
export function repeatAfter7(latest) {
  if (latest.days_since_first_import === null) return false;
  const received = new Date(latest.received_at);
  const firstImport = Date.UTC(received.getUTCFullYear(), received.getUTCMonth(), received.getUTCDate())
    - latest.days_since_first_import * 86400000;
  const dates = JSON.parse(latest.last_promise_dates || "[]");
  return dates.some((x) => (Date.parse(x) - firstImport) / 86400000 >= 7);
}

async function count(req, env, now) {
  const token = req.headers.get("X-Admin-Token") || "";
  if (!env.ADMIN_TOKEN || !timingSafeEqual(token, env.ADMIN_TOKEN)) {
    if (await rateLimited(req, env, "count", now)) return json(req, env, 429, { ok: false, error: "Too many requests." });
    return json(req, env, 401, { ok: false, error: "Unauthorized." });
  }
  const byDay = await env.DB.prepare(
    `SELECT substr(created_at, 1, 10) AS day, COUNT(*) AS signups
     FROM signups GROUP BY day ORDER BY day`
  ).all();
  const rows = byDay.results || [];
  const latest = await env.DB.prepare(
    `SELECT p.install_id, p.days_since_first_import, p.promise_updates, p.last_promise_dates, p.received_at
     FROM pings p JOIN (SELECT install_id, MAX(id) AS id FROM pings GROUP BY install_id) m ON p.id = m.id`
  ).all();
  const installs = latest.results || [];
  return json(req, env, 200, {
    ok: true,
    total: rows.reduce((n, r) => n + Number(r.signups), 0),
    by_day: rows.map((r) => ({ day: r.day, signups: Number(r.signups) })),
    pings: {
      installs: installs.length,
      repeat_promise_after_7_days: installs.filter(repeatAfter7).length,
    },
    offer: await offerReport(env.DB),
    visits: await visitReport(env.DB),
    engaged: await visitReport(env.DB, "engaged"),
    tool_use: await visitReport(env.DB, "tool_use"),
    card: await cardReport(env.DB),
  });
}

export default {
  async fetch(req, env, ctx, now = Date.now()) {
    const url = new URL(req.url);
    const path = url.pathname.replace(/\/+$/, "") || "/";

    if (path.startsWith("/api/")) {
      if (req.method === "OPTIONS") {
        const h = corsHeaders(req, env);
        return new Response(null, { status: h["Access-Control-Allow-Origin"] ? 204 : 403, headers: h });
      }
      try {
        if (path === "/api/waitlist" && req.method === "POST") return await waitlist(req, env, now);
        if (path === "/api/ping" && req.method === "POST") return await ping(req, env, now);
        if (path === "/api/event" && req.method === "POST") return await event(req, env, now);
        if (path === "/api/count" && req.method === "GET") return await count(req, env, now);
      } catch (err) {
        console.error("api error", path, err && err.message);
        return json(req, env, 500, { ok: false, error: "Server error. Please try again." });
      }
      return json(req, env, 404, { ok: false, error: "Not found." });
    }
    return env.ASSETS.fetch(req);
  },
};
