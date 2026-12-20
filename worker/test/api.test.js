// Handler tests: run with `node --test test/` (no npm install needed, Node 22.5+).

import { test, beforeEach } from "node:test";
import assert from "node:assert/strict";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";

import worker, { LIMITS, sha256Hex, repeatAfter7, cleanSource } from "../src/index.js";
import { makeD1 } from "./d1shim.js";

const HERE = dirname(fileURLToPath(import.meta.url));
const SITE = "https://latepaydesk.vibe-research.net";
const NOW = Date.UTC(2026, 11, 18, 12, 0, 0);

let env;
beforeEach(() => {
  env = {
    DB: makeD1(join(HERE, "..", "schema.sql")),
    ASSETS: { fetch: async () => new Response("<h1>static</h1>", { headers: { "Content-Type": "text/html" } }) },
    SITE_ORIGIN: SITE,
    EXTRA_ORIGINS: "",
    ADMIN_TOKEN: "test-admin-token-123",
    IP_SALT: "pepper",
  };
});

function req(path, { method = "GET", body, headers = {}, ip = "203.0.113.7", origin = SITE, form = false } = {}) {
  const h = { "CF-Connecting-IP": ip, ...headers };
  if (origin) h.Origin = origin;
  let payload;
  if (body !== undefined) {
    if (form) {
      h["Content-Type"] = "application/x-www-form-urlencoded";
      payload = new URLSearchParams(body).toString();
    } else {
      h["Content-Type"] = "application/json";
      payload = typeof body === "string" ? body : JSON.stringify(body);
    }
  }
  return new Request(SITE + path, { method, headers: h, body: payload });
}

async function call(r, now = NOW) {
  const res = await worker.fetch(r, env, {}, now);
  const text = await res.text();
  let data = null;
  try { data = JSON.parse(text); } catch {}
  return { res, data, text };
}

const signup = (email, extra = {}, opts = {}) =>
  call(req("/api/waitlist", { method: "POST", body: { email, ...extra }, ...opts }), opts.now);

test("non-API paths are served from static assets", async () => {
  const { res, text } = await call(req("/"));
  assert.equal(res.status, 200);
  assert.match(text, /static/);
});

test("valid signup is stored with email, answer, source and time, and CORS echoes the site origin", async () => {
  const { res, data } = await signup("  Sam@Example.COM ", { invoicing: "spreadsheet", source: "/templates/" });
  assert.equal(res.status, 200);
  assert.deepEqual(data, { ok: true, duplicate: false });
  assert.equal(res.headers.get("Access-Control-Allow-Origin"), SITE);
  const row = env.DB._raw.prepare("SELECT * FROM signups").get();
  assert.equal(row.email, "sam@example.com");
  assert.equal(row.invoicing, "spreadsheet");
  assert.equal(row.source, "/templates/");
  assert.equal(row.created_at, "2026-12-18T12:00:00.000Z");
});

test("duplicate emails are deduped (case and spaces ignored)", async () => {
  await signup("dup@example.com");
  const { res, data } = await signup("DUP@example.com ", {}, { ip: "198.51.100.1" });
  assert.equal(res.status, 200);
  assert.equal(data.duplicate, true);
  assert.equal(env.DB._raw.prepare("SELECT COUNT(*) AS n FROM signups").get().n, 1);
});

test("invalid emails are rejected", async () => {
  const bads = ["", "nope", "a@b", "a b@example.com", "x@example.c", "a".repeat(250) + "@example.com", null];
  for (const [i, bad] of bads.entries()) {
    const { res, data } = await signup(bad, {}, { ip: `192.0.2.${i}` });
    assert.equal(res.status, 400, String(bad));
    assert.equal(data.ok, false);
  }
  assert.equal(env.DB._raw.prepare("SELECT COUNT(*) AS n FROM signups").get().n, 0);
});

test("honeypot submissions are rejected and not stored", async () => {
  const { res } = await signup("bot@example.com", { website: "http://spam.example" });
  assert.equal(res.status, 400);
  assert.equal(env.DB._raw.prepare("SELECT COUNT(*) AS n FROM signups").get().n, 0);
});

test("per-IP rate limit, stored as a salted hash and never the raw IP", async () => {
  const [max] = LIMITS.waitlist;
  for (let i = 0; i < max; i++) {
    const { res } = await signup(`user${i}@example.com`);
    assert.equal(res.status, 200);
  }
  const { res } = await signup("one-too-many@example.com");
  assert.equal(res.status, 429);
  assert.ok(res.headers.get("Retry-After"));
  // Another IP is unaffected.
  assert.equal((await signup("other@example.com", {}, { ip: "198.51.100.9" })).res.status, 200);
  // A later window resets it.
  assert.equal((await signup("later@example.com", {}, { now: NOW + LIMITS.waitlist[1] })).res.status, 200);

  const dump = JSON.stringify(env.DB._raw.prepare("SELECT * FROM rate_limits").all())
    + JSON.stringify(env.DB._raw.prepare("SELECT * FROM signups").all());
  assert.ok(!dump.includes("203.0.113.7"), "raw IP must never be stored");
  const expected = await sha256Hex("pepper:203.0.113.7");
  const hashes = env.DB._raw.prepare("SELECT ip_hash FROM rate_limits").all().map((r) => r.ip_hash);
  assert.ok(hashes.includes(expected));
  assert.ok(hashes.every((h) => /^[a-f0-9]{64}$/.test(h)));
});

test("other browser origins are refused; no-Origin clients (curl) are allowed", async () => {
  const evil = await signup("x@example.com", {}, { origin: "https://evil.example" });
  assert.equal(evil.res.status, 403);
  assert.equal(evil.res.headers.get("Access-Control-Allow-Origin"), null);
  const curl = await signup("curl@example.com", {}, { origin: null });
  assert.equal(curl.res.status, 200);
  assert.equal(curl.res.headers.get("Access-Control-Allow-Origin"), null);
});

test("CORS preflight only succeeds for the site origin", async () => {
  const ok = await call(req("/api/waitlist", { method: "OPTIONS" }));
  assert.equal(ok.res.status, 204);
  assert.equal(ok.res.headers.get("Access-Control-Allow-Origin"), SITE);
  const bad = await call(req("/api/waitlist", { method: "OPTIONS", origin: "https://evil.example" }));
  assert.equal(bad.res.status, 403);
});

test("no-JS form posts are accepted and redirected back", async () => {
  const { res } = await call(req("/api/waitlist", { method: "POST", body: { email: "form@example.com" }, form: true }));
  assert.equal(res.status, 303);
  assert.equal(res.headers.get("Location"), "/?joined=1#waitlist");
});

test("malformed bodies are rejected", async () => {
  assert.equal((await call(req("/api/waitlist", { method: "POST", body: "{nope" }))).res.status, 400);
  assert.equal((await call(req("/api/waitlist", { method: "POST", body: "[1]" }))).res.status, 400);
  assert.equal((await call(req("/api/waitlist", { method: "POST", body: { email: "a@example.com", pad: "x".repeat(5000) } }))).res.status, 413);
});

test("/api/count needs the admin header and returns signups by day", async () => {
  await signup("a@example.com", {}, { now: Date.UTC(2026, 11, 18, 9) });
  await signup("b@example.com", {}, { now: Date.UTC(2026, 11, 18, 23) });
  await signup("c@example.com", {}, { now: Date.UTC(2026, 11, 19, 1) });

  assert.equal((await call(req("/api/count"))).res.status, 401);
  assert.equal((await call(req("/api/count", { headers: { "X-Admin-Token": "wrong-token-xxxxxxx" } }))).res.status, 401);

  const { res, data } = await call(req("/api/count", { headers: { "X-Admin-Token": "test-admin-token-123" } }));
  assert.equal(res.status, 200);
  assert.equal(data.total, 3);
  assert.deepEqual(data.by_day, [{ day: "2026-12-18", signups: 2 }, { day: "2026-12-19", signups: 1 }]);
  assert.deepEqual(data.pings, { installs: 0, repeat_promise_after_7_days: 0 });
});

test("/api/count is locked when no ADMIN_TOKEN is configured", async () => {
  delete env.ADMIN_TOKEN;
  assert.equal((await call(req("/api/count", { headers: { "X-Admin-Token": "" } }))).res.status, 401);
});

const goodPing = {
  install_id: "0123456789abcdef0123456789abcdef",
  days_since_first_import: 17,
  promise_updates: 4,
  last_promise_dates: ["2026-12-09", "2026-12-12", "2026-12-15"],
};

test("/api/ping stores exactly the four anonymous fields", async () => {
  const { res, data } = await call(req("/api/ping", { method: "POST", body: goodPing, origin: null }));
  assert.equal(res.status, 200);
  assert.deepEqual(data, { ok: true });
  const row = env.DB._raw.prepare("SELECT * FROM pings").get();
  assert.equal(row.install_id, goodPing.install_id);
  assert.equal(row.promise_updates, 4);
  assert.equal(row.last_promise_dates, JSON.stringify(goodPing.last_promise_dates));
});

test("/api/ping rejects extra fields, bad ids and bad dates", async () => {
  const bads = [
    { ...goodPing, client: "Acme" },
    { ...goodPing, install_id: "not-hex" },
    { ...goodPing, last_promise_dates: ["2026-12-01", "2026-12-02", "2026-12-03", "2026-12-04"] },
    { ...goodPing, last_promise_dates: ["12/01/2026"] },
    { ...goodPing, promise_updates: -1 },
    { ...goodPing, days_since_first_import: 1.5 },
    (({ promise_updates, ...rest }) => rest)(goodPing),
  ];
  for (const b of bads) {
    assert.equal((await call(req("/api/ping", { method: "POST", body: b, origin: null }))).res.status, 400, JSON.stringify(b));
  }
  assert.equal(env.DB._raw.prepare("SELECT COUNT(*) AS n FROM pings").get().n, 0);
});

test("the count reports the repeat-promise-after-7-days gate from each install's latest ping", async () => {
  const send = (body) => call(req("/api/ping", { method: "POST", body, origin: null }));
  // Install A: first import Dec 1, promise logged Dec 15 => passes.
  await send(goodPing);
  // Install B: first import Dec 14, promises Dec 15-16 => not yet.
  await send({ ...goodPing, install_id: "b".repeat(32), days_since_first_import: 4, last_promise_dates: ["2026-12-15", "2026-12-16"] });
  // Install C: never imported.
  await send({ ...goodPing, install_id: "c".repeat(32), days_since_first_import: null, promise_updates: 0, last_promise_dates: [] });
  const { data } = await call(req("/api/count", { headers: { "X-Admin-Token": "test-admin-token-123" } }));
  assert.deepEqual(data.pings, { installs: 3, repeat_promise_after_7_days: 1 });
});

test("repeatAfter7 edge: exactly 7 days counts", () => {
  assert.equal(repeatAfter7({ days_since_first_import: 7, received_at: "2026-12-18T05:00:00.000Z", last_promise_dates: '["2026-12-18"]' }), true);
  assert.equal(repeatAfter7({ days_since_first_import: 7, received_at: "2026-12-18T05:00:00.000Z", last_promise_dates: '["2026-12-17"]' }), false);
});

test("unknown API routes and methods are 404 JSON", async () => {
  assert.equal((await call(req("/api/nope"))).res.status, 404);
  assert.equal((await call(req("/api/waitlist"))).res.status, 404);
});

test("cleanSource keeps short ref tags and site paths, drops everything else", () => {
  for (const ok of ["tool-late-fee-calculator", "newsletter", "yt-channel-2", "a".repeat(40), "/", "/templates/",
    "/templates/how-to-ask-client-for-payment", "/tools/late-fee-calculator/"]) {
    assert.equal(cleanSource(ok), ok, ok);
  }
  assert.equal(cleanSource("  tool-x  "), "tool-x");
  for (const bad of ["a".repeat(41), "has space", "ref_under", "<script>", "x@example.com", "https://evil.example/",
    "/path with space", "/" + "a".repeat(100), "", "caf\u00e9", 42, null, undefined, ["tool-x"], { a: 1 }]) {
    assert.equal(cleanSource(bad), null, String(bad));
  }
});

test("signups record a valid ref tag as the source", async () => {
  const { res } = await signup("ref@example.com", { source: "tool-payment-reminder-generator" });
  assert.equal(res.status, 200);
  assert.equal(env.DB._raw.prepare("SELECT source FROM signups").get().source, "tool-payment-reminder-generator");
});

test("an invalid source is dropped but the signup still counts", async () => {
  const { res, data } = await signup("badsrc@example.com", { source: "javascript:alert(1)" + "x".repeat(60) });
  assert.equal(res.status, 200);
  assert.equal(data.ok, true);
  assert.equal(env.DB._raw.prepare("SELECT source FROM signups").get().source, null);
});

test("no-JS form posts keep a valid source too", async () => {
  const { res } = await call(req("/api/waitlist", { method: "POST", body: { email: "formref@example.com", source: "tools-hub" }, form: true }));
  assert.equal(res.status, 303);
  assert.equal(env.DB._raw.prepare("SELECT source FROM signups").get().source, "tools-hub");
});
