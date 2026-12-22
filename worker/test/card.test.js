// Tests for the "Before I start" card counts and their admin report.
import { test, beforeEach } from "node:test";
import assert from "node:assert/strict";
import { fileURLToPath } from "node:url";
import { readFileSync } from "node:fs";
import { createRequire } from "node:module";
import worker from "../src/index.js";
import { CARD_EVENTS } from "../src/card.js";
import { makeD1 } from "./d1shim.js";

const path = (p) => fileURLToPath(new URL(p, import.meta.url));
const C = createRequire(import.meta.url)("../../landing/_src/card.js");
const SITE = "https://latepaydesk.vibe-research.net";
const NOW = Date.UTC(2026, 11, 22, 12);
let env;
beforeEach(() => {
  env = { DB: makeD1(path("../schema.sql")), SITE_ORIGIN: SITE, ADMIN_TOKEN: "t-token", IP_SALT: "s", ASSETS: { fetch: async () => new Response("") } };
});
const post = async (body, { origin = SITE, ip = "203.0.113.9", now = NOW } = {}) =>
  (await worker.fetch(new Request(SITE + "/api/event", { method: "POST", headers: { Origin: origin, "Content-Type": "application/json", "CF-Connecting-IP": ip },
    body: JSON.stringify(body) }), env, {}, now)).status;
const count = async () => (await worker.fetch(new Request(SITE + "/api/count", { headers: { "X-Admin-Token": "t-token" } }), env, {}, NOW)).json();
const rows = () => env.DB._raw.prepare("SELECT * FROM card_events ORDER BY day, name, method").all().map((r) => ({ ...r }));

test("the page and the server agree on card events", () => assert.deepEqual(CARD_EVENTS, C.EVENTS));

test("card events are stored as daily totals with nothing else", async () => {
  for (const [name, methods] of Object.entries(CARD_EVENTS)) {
    for (const method of methods) assert.equal(await post(method ? { name, method } : { name }), 200, name + " " + method);
  }
  assert.equal(await post({ name: "card_open" }), 200);
  assert.equal(rows().length, 7);
  assert.deepEqual(rows().find((r) => r.name === "card_open"), { day: "2026-12-22", name: "card_open", method: "", n: 2 });
});

test("malformed card events and card contents are refused", async () => {
  for (const bad of [{ name: "card_create" }, { name: "card_create", method: "fax" }, { name: "card_create", method: ["copy"] }, { name: "card_create", method: "" },
    { name: "card_open", method: "" }, { name: "card_open", method: "copy" }, { name: "card_open", email: "a@b.co" },
    { name: "card_answer", method: "text", po: "y" }, { name: "card_delete" }, { name: ["card_open"] }]) {
    assert.equal(await post(bad), 400, JSON.stringify(bad));
  }
  assert.equal(await post({ name: "card_open" }, { origin: "https://evil.example" }), 403);
  assert.deepEqual(rows(), []);
});

test("the admin report has a card block with ratios and card link visits", async () => {
  const empty = (await count()).card;
  assert.equal(empty.card_create.total, 0);
  assert.equal(empty.opens_per_create, null);
  assert.equal(empty.answers_per_open, null);
  await post({ name: "card_create", method: "copy" });
  await post({ name: "card_create", method: "mail" });
  for (let i = 0; i < 3; i++) await post({ name: "card_open" });
  await post({ name: "card_open" }, { now: NOW + 86400000 });
  await post({ name: "card_answer", method: "link" });
  await post({ name: "card_checklist" });
  await post({ name: "visit", source: "card-ask", page: "/tools/before-i-start/" });
  await post({ name: "engaged", source: "card-ask", page: "/tools/before-i-start/" });
  await post({ name: "visit", source: "direct", page: "/tools/before-i-start/" });
  const c = (await count()).card;
  assert.deepEqual(c.card_create, { total: 2, copy: 1, mail: 1, native: 0 });
  assert.deepEqual(c.card_open, { total: 4 });
  assert.deepEqual(c.card_answer, { total: 1, text: 0, link: 1 });
  assert.equal(c.card_checklist.total, 1);
  assert.equal(c.opens_per_create, 2);
  assert.equal(c.answers_per_open, 0.25);
  assert.deepEqual(c.by_day["2026-12-23"], { card_open: 1 });
  assert.deepEqual(c.ask_visits, { total: 1, engaged: 1 });
  assert.deepEqual(c.reply_visits, { total: 0, engaged: 0 });
});

test("the migration matches schema.sql and is safe to re-run", () => {
  const sql = readFileSync(path("../migrations/0005_card_events.sql"), "utf8");
  env.DB._raw.exec(sql); env.DB._raw.exec(sql);
  assert.ok(readFileSync(path("../schema.sql"), "utf8").includes(sql.trim()));
});
