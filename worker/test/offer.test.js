// Tests for the five-question waitlist, the price-test events and the admin report.
// Run: node --test test/*.test.js  (Node 22.5+, no npm install needed)

import { test, beforeEach } from "node:test";
import assert from "node:assert/strict";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";
import { readFileSync, existsSync } from "node:fs";
import { createRequire } from "node:module";
import { execFileSync } from "node:child_process";

import worker, { LIMITS, visitReport } from "../src/index.js";
import { QUESTIONS, ARMS, TIERS, NOTES_MAX, validateAnswers, validateEvent } from "../src/survey.js";
import { makeD1 } from "./d1shim.js";

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = join(HERE, "..", "..");
const SITE = "https://latepaydesk.vibe-research.net";
const NOW = Date.UTC(2026, 11, 21, 12, 0, 0);
const TOKEN = "test-admin-token-123";
const require = createRequire(import.meta.url);
const OFFER = require(join(ROOT, "landing", "_src", "offer.js"));

let env;
beforeEach(() => {
  env = {
    DB: makeD1(join(HERE, "..", "schema.sql")),
    ASSETS: { fetch: async () => new Response("static") },
    SITE_ORIGIN: SITE,
    EXTRA_ORIGINS: "",
    ADMIN_TOKEN: TOKEN,
    IP_SALT: "pepper",
  };
});

function req(path, { method = "GET", body, headers = {}, ip = "203.0.113.7", origin = SITE, form = false } = {}) {
  const h = { "CF-Connecting-IP": ip, ...headers };
  if (origin) h.Origin = origin;
  let payload;
  if (body !== undefined) {
    h["Content-Type"] = form ? "application/x-www-form-urlencoded" : "application/json";
    payload = form ? new URLSearchParams(body).toString() : typeof body === "string" ? body : JSON.stringify(body);
  }
  return new Request(SITE + path, { method, headers: h, body: payload });
}

async function call(r, now = NOW) {
  const res = await worker.fetch(r, env, {}, now);
  const text = await res.text();
  let data = null;
  try { data = JSON.parse(text); } catch {}
  return { res, data };
}

const GOOD = { situation: "solo", outcome: "paid-faster", blocker: "app-reminders", budget: "10-25" };
const join_ = (email, extra = {}, opts = {}) =>
  call(req("/api/waitlist", { method: "POST", body: { email, ...GOOD, ...extra }, ...opts }));
const ev = (body, opts = {}) => call(req("/api/event", { method: "POST", body, ...opts }));
const count = () => call(req("/api/count", { headers: { "X-Admin-Token": TOKEN } }));
const rows = (sql) => env.DB._raw.prepare(sql).all();

// ------------------------------------------------------------------ form validation

test("a full five-question signup stores the answers, tier and arm next to the signup", async () => {
  const { res, data } = await join_(" Fd@Example.com ", {
    notes: "  Clients go quiet after the second email.  ", angel: true, tier: "pro", arm: "B", source: "tools-hub-pro",
  });
  assert.equal(res.status, 200);
  assert.deepEqual(data, { ok: true, duplicate: false });
  const s = rows("SELECT * FROM signups")[0];
  assert.equal(s.email, "fd@example.com");
  assert.equal(s.source, "tools-hub-pro");
  const a = rows("SELECT * FROM answers")[0];
  assert.equal(a.signup_id, s.id);
  assert.deepEqual(
    { situation: a.situation, outcome: a.outcome, blocker: a.blocker, budget: a.budget, notes: a.notes, angel: a.angel, tier: a.tier, arm: a.arm },
    { ...GOOD, notes: "Clients go quiet after the second email.", angel: 1, tier: "pro", arm: "B" });
  assert.equal(a.created_at, "2026-12-21T12:00:00.000Z");
});

test("every listed option is accepted; anything else is rejected and nothing is stored", async () => {
  let i = 0;
  for (const [q, opts] of Object.entries(QUESTIONS)) {
    for (const v of opts) {
      const { res } = await join_(`ok${i}@example.com`, { [q]: v }, { ip: `198.51.100.${i++}` });
      assert.equal(res.status, 200, `${q}=${v}`);
    }
  }
  const before = rows("SELECT COUNT(*) AS n FROM signups")[0].n;
  const bads = [
    { situation: "" }, { situation: "Solo" }, { outcome: "rich" }, { blocker: ["app-reminders"] },
    { budget: 25 }, { budget: null }, { notes: "x".repeat(NOTES_MAX + 1) }, { notes: { a: 1 } },
  ];
  for (const b of bads) {
    const { res, data } = await join_(`bad${i}@example.com`, b, { ip: `192.0.2.${i++}` });
    assert.equal(res.status, 400, JSON.stringify(b));
    assert.equal(data.ok, false);
    assert.ok(data.error);
  }
  assert.equal(rows("SELECT COUNT(*) AS n FROM signups")[0].n, before);
});

test("notes up to 500 characters are kept; blank notes are stored as null", async () => {
  await join_("long@example.com", { notes: "y".repeat(NOTES_MAX) });
  await join_("blank@example.com", { notes: "   " }, { ip: "198.51.100.2" });
  const r = rows("SELECT s.email, a.notes FROM answers a JOIN signups s ON s.id = a.signup_id ORDER BY s.id");
  assert.equal(r[0].notes.length, NOTES_MAX);
  assert.equal(r[1].notes, null);
});

test("invalid tier or arm values are dropped, not stored, and the signup still counts", async () => {
  const { res } = await join_("drop@example.com", { tier: "platinum", arm: "Z" });
  assert.equal(res.status, 200);
  const a = rows("SELECT tier, arm FROM answers")[0];
  assert.deepEqual({ ...a }, { tier: null, arm: null });
  assert.equal(rows("SELECT COUNT(*) AS n FROM events")[0].n, 0);
});

test("email-only signups from older pages still work and get no answers row", async () => {
  const { res } = await call(req("/api/waitlist", { method: "POST", body: { email: "old@example.com", invoicing: "spreadsheet" } }));
  assert.equal(res.status, 200);
  assert.equal(rows("SELECT COUNT(*) AS n FROM signups")[0].n, 1);
  assert.equal(rows("SELECT COUNT(*) AS n FROM answers")[0].n, 0);
});

test("a duplicate email never overwrites the first answers and logs no second submit", async () => {
  await join_("dup@example.com", { arm: "A", tier: "solo" });
  const { data } = await join_("DUP@example.com", { budget: "over-50", arm: "C", tier: "agency" }, { ip: "198.51.100.3" });
  assert.equal(data.duplicate, true);
  const a = rows("SELECT * FROM answers");
  assert.equal(a.length, 1);
  assert.equal(a[0].budget, "10-25");
  assert.equal(a[0].arm, "A");
  assert.equal(rows("SELECT COUNT(*) AS n FROM events WHERE name = 'waitlist_submit'")[0].n, 1);
});

test("no-JS form posts with the questions work, and the checkbox 'on' counts as yes", async () => {
  const { res } = await call(req("/api/waitlist", {
    method: "POST", form: true, body: { email: "nojs@example.com", ...GOOD, notes: "", angel: "on", source: "/" },
  }));
  assert.equal(res.status, 303);
  assert.equal(rows("SELECT angel FROM answers")[0].angel, 1);
});

test("the honeypot, origin check and rate limit still guard the new form", async () => {
  assert.equal((await join_("bot@example.com", { website: "x" })).res.status, 400);
  assert.equal((await join_("evil@example.com", {}, { origin: "https://evil.example" })).res.status, 403);
  for (let i = 0; i < LIMITS.waitlist[0]; i++) await join_(`rl${i}@example.com`, {}, { ip: "192.0.2.200" });
  assert.equal((await join_("rl-over@example.com", {}, { ip: "192.0.2.200" })).res.status, 429);
  assert.equal(rows("SELECT COUNT(*) AS n FROM answers")[0].n, LIMITS.waitlist[0]);
});

test("validateAnswers unit cases", () => {
  assert.deepEqual(validateAnswers({ email: "a@b.co" }), { answers: null });
  assert.equal(validateAnswers({ situation: "solo" }).field, "outcome");
  assert.equal(validateAnswers({ ...GOOD, angel: "no" }).answers.angel, 0);
  assert.equal(validateAnswers({ ...GOOD, angel: "1" }).answers.angel, 1);
  assert.equal(validateAnswers({ ...GOOD, notes: "a\u0000b\r\nc" }).answers.notes, "a b\nc");
});

// ------------------------------------------------------------------ events

test("offer_view and tier_click are stored with arm, tier and day only", async () => {
  assert.equal((await ev({ name: "offer_view", arm: "A" })).res.status, 200);
  assert.equal((await ev({ name: "tier_click", arm: "C", tier: "agency" })).res.status, 200);
  const r = rows("SELECT * FROM events ORDER BY id");
  assert.deepEqual(r.map((x) => ({ ...x })), [
    { id: 1, name: "offer_view", arm: "A", tier: null, day: "2026-12-21" },
    { id: 2, name: "tier_click", arm: "C", tier: "agency", day: "2026-12-21" },
  ]);
  const dump = JSON.stringify(rows("SELECT * FROM events"));
  assert.ok(!dump.includes("203.0.113.7"));
});

test("events reject unknown names, arms, tiers, extra fields, forms, and a browser-sent waitlist_submit", async () => {
  const bads = [
    { name: "waitlist_submit", arm: "A" }, { name: "purchase", arm: "A" }, { name: "offer_view", arm: "D" },
    { name: "offer_view", arm: "A", tier: "pro" }, { name: "tier_click", arm: "B" },
    { name: "tier_click", arm: "B", tier: "gold" }, { name: "offer_view", arm: "A", email: "x@example.com" },
  ];
  for (const b of bads) assert.equal((await ev(b)).res.status, 400, JSON.stringify(b));
  assert.equal((await call(req("/api/event", { method: "POST", form: true, body: { name: "offer_view", arm: "A" } }))).res.status, 400);
  assert.equal((await ev({ name: "offer_view", arm: "A" }, { origin: "https://evil.example" })).res.status, 403);
  assert.equal(rows("SELECT COUNT(*) AS n FROM events")[0].n, 0);
});

test("events are rate limited per salted IP hash", async () => {
  for (let i = 0; i < LIMITS.event[0]; i++) assert.equal((await ev({ name: "offer_view", arm: "B" })).res.status, 200);
  assert.equal((await ev({ name: "offer_view", arm: "B" })).res.status, 429);
  assert.equal((await ev({ name: "offer_view", arm: "B" }, { ip: "198.51.100.77" })).res.status, 200);
});

test("waitlist_submit is logged by the server for a new signup that carries an arm", async () => {
  await join_("s1@example.com", { arm: "B", tier: "pro" });
  await join_("s2@example.com", { arm: "B" }, { ip: "198.51.100.4" });
  const r = rows("SELECT name, arm, tier FROM events ORDER BY id").map((x) => ({ ...x }));
  assert.deepEqual(r, [
    { name: "waitlist_submit", arm: "B", tier: "pro" },
    { name: "waitlist_submit", arm: "B", tier: null },
  ]);
});

// ------------------------------------------------------------------ admin aggregation

test("/api/count reports per-arm views, clicks and submits, per-tier clicks and answer distributions", async () => {
  for (const [arm, n] of [["A", 4], ["B", 2], ["C", 1]]) {
    for (let i = 0; i < n; i++) await ev({ name: "offer_view", arm }, { ip: `10.0.${arm.charCodeAt(0)}.${i}` });
  }
  await ev({ name: "tier_click", arm: "A", tier: "pro" });
  await ev({ name: "tier_click", arm: "A", tier: "solo" });
  await ev({ name: "tier_click", arm: "B", tier: "pro" });
  await join_("p1@example.com", { arm: "A", tier: "pro", angel: true, notes: "test" });
  await join_("p2@example.com", { arm: "B", tier: "pro", situation: "agency", budget: "25-50" }, { ip: "198.51.100.5" });
  await join_("p3@example.com", { arm: "A", situation: "bookkeeper", outcome: "fewer-silent", blocker: "avoiding-it" }, { ip: "198.51.100.6" });

  assert.equal((await call(req("/api/count"))).res.status, 401);
  const { res, data } = await count();
  assert.equal(res.status, 200);
  assert.equal(data.total, 3);
  const o = data.offer;
  assert.deepEqual(o.arms.A, { views: 4, clicks: 2, submits: 2, click_rate: 0.5, submit_rate: 0.5 });
  assert.deepEqual(o.arms.B, { views: 2, clicks: 1, submits: 1, click_rate: 0.5, submit_rate: 0.5 });
  assert.deepEqual(o.arms.C, { views: 1, clicks: 0, submits: 0, click_rate: 0, submit_rate: 0 });
  assert.deepEqual(o.tier_clicks.pro, { total: 2, by_arm: { A: 1, B: 1, C: 0 } });
  assert.deepEqual(o.tier_clicks.solo, { total: 1, by_arm: { A: 1, B: 0, C: 0 } });
  assert.deepEqual(o.tier_clicks.agency, { total: 0, by_arm: { A: 0, B: 0, C: 0 } });
  assert.deepEqual(o.tier_submits.pro, { total: 2, by_arm: { A: 1, B: 1, C: 0 } });
  assert.equal(o.answers.total, 3);
  assert.equal(o.answers.angel_investor_yes, 1);
  assert.equal(o.answers.with_notes, 1);
  assert.deepEqual(o.answers.situation, { solo: 1, agency: 1, bookkeeper: 1, "small-business": 0, other: 0 });
  assert.equal(o.answers.outcome["paid-faster"], 2);
  assert.equal(o.answers.blocker["avoiding-it"], 1);
  assert.deepEqual(o.answers.budget, { "free-only": 0, "under-10": 0, "10-25": 2, "25-50": 1, "over-50": 0 });
  assert.equal(o.answers.budget_by_arm.B["25-50"], 1);
  assert.equal(o.answers.budget_by_arm.A["10-25"], 2);
});

test("/api/count on an empty database reports zeros and null rates", async () => {
  const { data } = await count();
  assert.deepEqual(data.offer.arms.A, { views: 0, clicks: 0, submits: 0, click_rate: null, submit_rate: null });
  assert.equal(data.offer.answers.total, 0);
  assert.equal(data.offer.answers.angel_investor_yes, 0);
});

// ------------------------------------------------------------------ page, script and server agree

test("server and page script use the same questions, tiers and price arms", () => {
  assert.deepEqual(OFFER.QUESTIONS, QUESTIONS);
  assert.deepEqual(OFFER.ARMS, ARMS);
  assert.deepEqual(OFFER.TIERS, TIERS);
  assert.equal(OFFER.NOTES_MAX, NOTES_MAX);
  assert.deepEqual(ARMS, {
    A: { solo: 5, pro: 12, agency: 29 }, B: { solo: 9, pro: 19, agency: 49 }, C: { solo: 15, pro: 29, agency: 79 },
  });
  const events = validateEvent({ name: "tier_click", arm: "A", tier: "pro" });
  assert.deepEqual(events, { event: { name: "tier_click", arm: "A", tier: "pro" } });
});

test("the built home page offers exactly the server's options and the honest message", () => {
  execFileSync("python3", [join(ROOT, "landing", "build.py")], { stdio: "ignore" });
  const home = readFileSync(join(ROOT, "site", "index.html"), "utf8");
  for (const [q, opts] of Object.entries(QUESTIONS)) {
    const found = [...home.matchAll(new RegExp(`name="${q}" value="([^"]+)"`, "g"))].map((m) => m[1]);
    assert.deepEqual(found, opts, q);
  }
  assert.match(home, /name="angel"/);
  assert.match(home, /maxlength="500"/);
  assert.ok(home.includes("Late Pay Desk Pro isn&#x27;t available yet. Join the waitlist and we&#x27;ll email you when it is, at the price you saw."));
  for (const t of TIERS) assert.match(home, new RegExp(`data-tier-btn="${t}" href="/\\?plan=${t}#waitlist"`));
  const hub = readFileSync(join(ROOT, "site", "tools", "index.html"), "utf8");
  for (const t of TIERS) assert.match(hub, new RegExp(`data-tier-btn="${t}" href="/\\?plan=${t}&amp;ref=tools-hub-pro#waitlist"`));
  for (const page of [home, hub]) {
    assert.ok(!/card number|credit card|checkout|stripe\.com/i.test(page), "no payment form");
    assert.equal((page.match(/Planned/g) || []).length >= 4, true, "tiers are labelled planned");
    const srcs = [...page.matchAll(/<script[^>]+src="([^"]+)"/g)].map((m) => m[1]);
    assert.ok(srcs.every((s) => s.startsWith("/")), "no third-party scripts: " + srcs);
    assert.ok(!page.includes("\u2014"), "no em-dashes");
  }
  assert.ok(existsSync(join(ROOT, "site", "offer.js")));
});

test("visits: counted by source and landing page, malformed ones refused", async () => {
  const post = (body) => call(req("/api/event", { method: "POST", body }));
  for (const page of ["/tools/", "/tools/", "/"]) assert.equal((await post({ name: "visit", source: "yt-gary-apc1", page })).res.status, 200);
  assert.equal((await post({ name: "visit", source: "direct", page: "/" })).res.status, 200);
  for (const bad of [{ name: "visit", source: "a b", page: "/" }, { name: "visit", source: "x", page: "https://e.example/" },
    { name: "visit", source: "x", page: "/?q=1" }, { name: "visit", source: "x" }, { name: "visit", source: "x", page: "/", email: "a@b.co" }]) {
    assert.equal((await post(bad)).res.status, 400, JSON.stringify(bad));
  }
  const v = await visitReport(env.DB);
  assert.equal(v.total, 4);
  assert.equal(v.by_source["yt-gary-apc1"], 3);
  assert.equal(v.by_page["/tools/"], 2);
});

test("visitSource: tag first, then a coarse referrer kind, and nothing for moves inside the site", async () => {
  await import("../../landing/_src/visit.js");
  const f = globalThis.visitSource, o = "https://site.example";
  assert.equal(f("?ref=yt-gary-apc1", "https://www.youtube.com/", o), "yt-gary-apc1");
  assert.equal(f("?ref=tools-hub", o + "/tools/", o), null);
  assert.equal(f("", "", o), "direct");
  assert.equal(f("?ref=<b>", "https://m.youtube.com/x", o), "youtube");
  assert.equal(f("", "https://www.google.co.uk/", o), "search");
  assert.equal(f("", "https://notgoogle.com.evil.example/", o), "other");
});

test("engaged is counted apart from visits", async () => {
  const post = (name) => call(req("/api/event", { method: "POST", body: { name, source: "direct", page: "/" } }));
  await post("visit"); await post("visit"); await post("engaged");
  assert.equal((await visitReport(env.DB)).total, 2);
  assert.equal((await visitReport(env.DB, "engaged")).total, 1);
  assert.equal((await post("toString")).res.status, 400);
});

test("tool_use is counted apart from visits", async () => {
  const r = await call(req("/api/event", { method: "POST", body: { name: "tool_use", source: "internal", page: "/" } }));
  assert.equal(r.res.status, 200);
  assert.equal((await visitReport(env.DB, "tool_use")).total, 1);
  assert.equal((await visitReport(env.DB)).total, 0);
});

test("home page: the reminder comes before the waitlist, and works from local scripts only", () => {
  const home = readFileSync(join(ROOT, "site", "index.html"), "utf8");
  assert.ok(home.indexOf('id="hero-copy"') > 0 && home.indexOf('id="hero-copy"') < home.indexOf(">Join the waitlist</a>\n        <a href=\"#cli\""));
  assert.ok(home.indexOf('src="/tools/tools.js"') < home.indexOf('src="/hero.js"'));
  const js = readFileSync(join(ROOT, "site", "hero.js"), "utf8");
  for (const [, id] of js.matchAll(/\$\("([a-z-]+)"\)/g)) assert.ok(home.includes(`id="${id}"`), id);
  assert.doesNotMatch(js, /fetch|localStorage|innerHTML/);
});
