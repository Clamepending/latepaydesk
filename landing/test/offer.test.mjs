// Tests for the price arm, the honest message, event sending and form checks (landing/_src/offer.js).
// Run: node --test landing/test/*.test.mjs

import { test } from "node:test";
import assert from "node:assert/strict";
import { createRequire } from "node:module";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";

const HERE = dirname(fileURLToPath(import.meta.url));
const require = createRequire(import.meta.url);
const O = require(join(HERE, "..", "_src", "offer.js"));

function fakeStorage(initial = {}, { throws = false } = {}) {
  const data = { ...initial };
  return {
    data,
    getItem(k) { if (throws) throw new Error("blocked"); return k in data ? data[k] : null; },
    setItem(k, v) { if (throws) throw new Error("blocked"); data[k] = String(v); },
  };
}

test("pickArm splits [0, 1) into three equal arms", () => {
  assert.equal(O.pickArm(0), "A");
  assert.equal(O.pickArm(0.3333), "A");
  assert.equal(O.pickArm(0.3334), "B");
  assert.equal(O.pickArm(0.6666), "B");
  assert.equal(O.pickArm(0.6667), "C");
  assert.equal(O.pickArm(0.999999), "C");
  // Without a number it still returns a valid arm.
  for (let i = 0; i < 50; i++) assert.ok(O.ARM_NAMES.includes(O.pickArm()));
});

test("random arms are roughly balanced", () => {
  const n = { A: 0, B: 0, C: 0 };
  for (let i = 0; i < 6000; i++) n[O.pickArm()]++;
  for (const k of O.ARM_NAMES) assert.ok(n[k] > 1700 && n[k] < 2300, JSON.stringify(n));
});

test("getArm assigns once and keeps the visitor on the same arm", () => {
  const s = fakeStorage();
  const first = O.getArm(s, 0.9);
  assert.equal(first, "C");
  assert.equal(s.data[O.ARM_KEY], "C");
  // Later visits keep it, whatever the random draw.
  assert.equal(O.getArm(s, 0.0), "C");
  assert.equal(O.getArm(s, 0.5), "C");
});

test("getArm replaces a tampered value and survives blocked storage", () => {
  const s = fakeStorage({ [O.ARM_KEY]: "Z" });
  assert.equal(O.getArm(s, 0.5), "B");
  assert.equal(s.data[O.ARM_KEY], "B");
  assert.equal(O.getArm(fakeStorage({}, { throws: true }), 0.1), "A");
  assert.equal(O.getArm(null, 0.1), "A");
});

test("the price arms match the plan: A $5/$12/$29, B $9/$19/$49, C $15/$29/$79", () => {
  const table = O.ARM_NAMES.map((a) => O.TIERS.map((t) => O.priceLabel(a, t)).join("/"));
  assert.deepEqual(table, ["$5/$12/$29", "$9/$19/$49", "$15/$29/$79"]);
  assert.equal(O.pickedLine("B", "pro"), "You picked Pro at $19 a month.");
});

test("the honest message says it is not available and promises only an email at the seen price", () => {
  assert.equal(O.HONEST_MESSAGE,
    "Late Pay Desk Pro isn't available yet. Join the waitlist and we'll email you when it is, at the price you saw.");
  assert.ok(!/\u2014/.test(O.HONEST_MESSAGE));
});

test("sendEvent posts the anonymous event with sendBeacon, falling back to keepalive fetch", () => {
  const beacons = [];
  const nav = { sendBeacon: (url, blob) => { beacons.push({ url, blob }); return true; } };
  assert.equal(O.sendEvent("tier_click", "A", "pro", nav, null), "beacon");
  assert.equal(beacons[0].url, "/api/event");
  assert.equal(beacons[0].blob.type, "application/json");

  const calls = [];
  const fetchFn = (url, opts) => { calls.push({ url, opts }); return Promise.resolve(); };
  assert.equal(O.sendEvent("offer_view", "B", null, { sendBeacon: () => false }, fetchFn), "fetch");
  assert.equal(calls[0].url, "/api/event");
  assert.equal(calls[0].opts.keepalive, true);
  assert.deepEqual(JSON.parse(calls[0].opts.body), { name: "offer_view", arm: "B" });
  assert.equal(O.sendEvent("offer_view", "B", null, {}, null), null);
});

test("event bodies carry only name, arm and tier", () => {
  assert.deepEqual(JSON.parse(O.eventBody("tier_click", "C", "agency")), { name: "tier_click", arm: "C", tier: "agency" });
  assert.deepEqual(Object.keys(JSON.parse(O.eventBody("offer_view", "A"))), ["name", "arm"]);
});

test("firstInSession lets each event through once per tab session", () => {
  const s = fakeStorage();
  assert.equal(O.firstInSession(s, "lpd_ev_offer_view"), true);
  assert.equal(O.firstInSession(s, "lpd_ev_offer_view"), false);
  assert.equal(O.firstInSession(s, "lpd_ev_tier_click_pro"), true);
  assert.equal(O.firstInSession(null, "x"), true);
  assert.equal(O.firstInSession(fakeStorage({}, { throws: true }), "x"), true);
});

test("form checks mirror the server: one answer per question, notes up to 500, a real email", () => {
  const good = { situation: "solo", outcome: "less-awkward", blocker: "nothing-yet", budget: "free-only", notes: "", email: "a@example.com" };
  assert.equal(O.validateSubmission(good), null);
  assert.equal(O.validateSubmission({ ...good, situation: "" }).field, "situation");
  assert.equal(O.validateSubmission({ ...good, budget: "100" }).field, "budget");
  assert.equal(O.validateSubmission({ ...good, notes: "x".repeat(501) }).field, "notes");
  assert.equal(O.validateSubmission({ ...good, notes: "x".repeat(500) }), null);
  assert.equal(O.validateSubmission({ ...good, email: "nope" }).field, "email");
  assert.equal(O.validateStep("angel", "anything"), null);
});
