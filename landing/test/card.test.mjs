// Tests for the "Before I start" client card (landing/_src/card.js and the built page).
import { test } from "node:test";
import assert from "node:assert/strict";
import { createRequire } from "node:module";
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";

const HERE = dirname(fileURLToPath(import.meta.url));
const SITE = join(HERE, "..", "..", "site");
const require = createRequire(import.meta.url);
const T = require("../_src/tools.js");
const C = require("../_src/card.js");
const D = T.parseDate;
const O = "https://latepaydesk.vibe-research.net";
const read = (...p) => readFileSync(join(SITE, ...p), "utf8");
const raw = (v) => Buffer.from(typeof v === "string" ? v : JSON.stringify(v)).toString("base64url");
const frag = (url) => new URL(url).hash;

const CARD = { project: "Website refresh", name: "Rivera Design" };
const ANS = { ...CARD, po: "y", in: "ap@acme.example", d: "fri", s: "inv", w: "lead" };
const WIRE = { v: 1, po: "y", in: "ap@acme.example", d: "fri", s: "inv", w: "lead" };

test("question card round trip, with and without names", () => {
  for (const c of [CARD, { project: "", name: "" }, { project: "Zoë & Søn 🎨 \"v2\"", name: "" }, { project: "", name: "日本 Studio" }]) {
    const url = C.askUrl(O, c);
    assert.match(url, /^https:\/\/latepaydesk\.vibe-research\.net\/tools\/before-i-start\/\?ref=card-ask#q=[A-Za-z0-9_-]+$/);
    assert.deepEqual(C.readHash(frag(url)), { mode: "ask", card: c });
  }
});

test("every answer round trips through the link and through the text", () => {
  for (const q of C.QUESTIONS) {
    for (const code of q.options ? q.options.map((o) => o[0]) : ["ap@acme.example", "a.b+inv@x.co.uk", "ns"]) {
      const a = { ...ANS, [q.key]: code };
      const url = C.answerUrl(O, a);
      assert.ok(url.includes("/?ref=card-reply#a="));
      assert.deepEqual(C.readHash(frag(url)), { mode: "answers", card: a });
      assert.deepEqual(C.parseReply("Here you go: " + url + "\nThanks").card, a);
      assert.deepEqual(C.parseReply(C.answersText(O, a)).card, { ...a, project: "", name: "" });
    }
  }
});

test("the text reply survives quoting, CRLF and mail app link markup, and refuses anything unclear", () => {
  const text = C.answersText(O, ANS);
  const quoted = "Hi Alex,\r\n\r\n" + text.split("\n").map((l) => "> " + l).join("\r\n");
  assert.equal(C.parseReply(quoted).card.w, "lead");
  assert.equal(C.parseReply(text.replace("ap@acme.example", "ap@acme.example<mailto:ap@acme.example>")).card.in, "ap@acme.example");
  assert.match(C.parseReply("").error, /Paste/);
  assert.match(C.parseReply(text.replace("Friday", "every other week")).error, /Usual payment day/);
  assert.match(C.parseReply(text.replace(/^2\..*$/m, "")).error, /Send invoices to/);
  assert.match(C.parseReply("x".repeat(C.MAX_PASTE + 1)).error, /too long/);
  assert.match(C.parseReply(C.askUrl(O, CARD)).error, /questions/);
  assert.match(C.parseReply(C.answerUrl(O, ANS).slice(0, -4)).error, /damaged/);
});

test("tampered, unknown, non-canonical and oversized links are refused", () => {
  const okA = raw(WIRE);
  assert.ok(C.decodeAnswers(okA));
  const bad = [
    { ...WIRE, v: 2 }, { ...WIRE, v: "1" }, { ...WIRE, po: "maybe" }, { ...WIRE, d: "sun" }, { ...WIRE, s: "" }, { ...WIRE, w: "Jane Smith" },
    { ...WIRE, w: "toString" }, { ...WIRE, in: "not an email" }, { ...WIRE, in: "javascript:alert(1)" }, { ...WIRE, in: "a@b.co?bcc=x@y.co" },
    { ...WIRE, x: 1 }, { ...WIRE, po: ["y"] }, { ...WIRE, n: 5 }, { ...WIRE, n: "" }, { ...WIRE, n: "wrong order" },
    { v: 1, po: "y" }, [WIRE], null, 7, "text", '{"v":1',
  ];
  for (const b of bad) assert.equal(C.decodeAnswers(raw(b)), null, JSON.stringify(b));
  for (const b of [{ v: 1, n: "a".repeat(41) }, { v: 1, p: "p".repeat(61) }, { v: 1, n: "a\nb" }, { v: 1, n: "<b>x</b>" }, { v: 1, n: " x " },
    { v: 1, n: "a\u202eb" }, { v: 1, n: "x", p: "y" }, { v: 1, po: "y" }, {}, { v: 1, __proto__x: 1 }]) {
    assert.equal(C.decodeAsk(raw(b)), null, JSON.stringify(b));
  }
  assert.equal(C.decodeAsk(raw('{"v":1,"n":"a","n":"a"}')), null, "duplicate keys");
  assert.equal(C.decodeAsk(raw('{"v":1,"__proto__":{}}')), null);
  assert.equal(C.decodeAsk(Buffer.from([0xff, 0xfe, 0x7b]).toString("base64url")), null, "bad UTF-8");
  for (const s of ["", "=", "a b", "%7B", "A".repeat(C.MAX_CODE + 1), C.encodeAsk(CARD) + "=", C.encodeAsk(CARD).slice(0, -2)]) assert.equal(C.decodeAsk(s), null, s);
  assert.equal(C.decodeAnswers(C.encodeAsk(CARD)), null, "a question card is not a set of answers");
  assert.equal(C.decodeAsk(okA), null);
  assert.equal(C.readHash("#q=" + okA).mode, "bad");
  assert.equal(C.readHash("#a=%3Cscript%3E").mode, "bad");
  assert.equal(C.readHash("#pro").mode, "create");
});

test("the largest card the form can make still fits the link cap", () => {
  const big = { ...ANS, name: "\u{1F3A8}".repeat(99), project: "\"\\".repeat(99), in: "a".repeat(64) + "@" + "b".repeat(30) + ".com" };
  const url = C.answerUrl(O, big);
  const card = C.readHash(frag(url)).card;
  assert.equal(Array.from(card.name).length, C.NAME_MAX);
  assert.equal(card.project.length, C.PROJECT_MAX);
  assert.ok(frag(url).length < C.MAX_CODE);
});

test("HTML, javascript: and header tricks in names stay plain text", () => {
  const evil = { name: "<img src=x onerror=alert(1)>\ud800", project: "javascript:alert(1)\r\nBcc: x@y.example\u202e" };
  const url = C.askUrl(O, evil);
  const card = C.readHash(frag(url)).card;
  assert.equal(card.name, "img src=x onerror=alert(1)");
  assert.equal(card.project, "javascript:alert(1) Bcc: x@y.example");
  const mail = C.askMail(card, url);
  assert.ok(mail.startsWith("mailto:?subject="));
  assert.deepEqual([...new URLSearchParams(mail.slice(8)).keys()], ["subject", "body"]);
  assert.ok(new URLSearchParams(mail.slice(8)).get("body").includes(url));
  // The page writes with textContent and value only.
  const ui = read("tools", "card-ui.js");
  assert.doesNotMatch(ui, /innerHTML|outerHTML|insertAdjacentHTML|document\.write|eval\(|localStorage|sessionStorage|document\.cookie/);
});

test("nextRun finds the first payment day on or after the due date", () => {
  const f = (code, d) => { const r = C.nextRun(code, D(d)); return r && T.iso(r); };
  assert.equal(f("fri", "2027-01-21"), "2027-01-22");
  assert.equal(f("fri", "2027-01-22"), "2027-01-22");
  assert.equal(f("mon", "2026-12-29"), "2027-01-04");
  assert.equal(f("d1", "2026-12-02"), "2027-01-01");
  assert.equal(f("d15", "2027-01-16"), "2027-02-15");
  assert.equal(f("eom", "2028-02-02"), "2028-02-29");
  assert.equal(f("mid-end", "2027-02-16"), "2027-02-28");
  assert.equal(f("var", "2027-01-01"), null);
  assert.equal(f("ns", "2027-01-01"), null);
});

const text = (r, title) => r.items.find((x) => x.title === title).text;

test("checklist: due date by each clock, PO, payment day, approver", () => {
  const o = { invoiceDate: D("2026-12-22"), termsDays: 30, clockDate: null };
  const r = C.checklist(ANS, o);
  assert.equal(T.iso(r.due), "2027-01-21");
  assert.match(text(r, "Due date"), /^Thursday, January 21, 2027 \(30 days from the invoice date\)/);
  assert.match(text(r, "PO number"), /Put the client's PO number/);
  assert.equal(text(r, "Send it to"), "ap@acme.example");
  assert.match(text(r, "Payment day and cutoff"), /on Fridays.*Friday, January 22, 2027.*cutoff/);
  assert.match(text(r, "Who to nudge"), /project lead/);
  assert.ok(r.exact && r.text.includes("[ ] Send it to: ap@acme.example"));

  const app = C.checklist({ ...ANS, s: "app" }, o);
  assert.equal(app.exact, false);
  assert.match(text(app, "Due date"), /^No earlier than Thursday, January 21, 2027/);
  const app2 = C.checklist({ ...ANS, s: "app" }, { ...o, clockDate: D("2026-12-29") });
  assert.match(text(app2, "Due date"), /^Thursday, January 28, 2027 \(30 days from the day it is approved\)/);
  assert.equal(T.iso(C.checklist({ ...ANS, s: "rec" }, { ...o, clockDate: D("2026-12-23") }).due), "2027-01-22");
  // A clock date is ignored when the clock starts at the invoice date.
  assert.equal(T.iso(C.checklist(ANS, { ...o, clockDate: D("2026-12-29") }).due), "2027-01-21");
  assert.match(text(C.checklist(ANS, { ...o, termsDays: 1 }), "Due date"), /\(1 day from/);
  assert.match(text(C.checklist(ANS, { ...o, termsDays: 0 }), "Due date"), /December 22, 2026 \(due on receipt\)/);
  assert.equal(C.checklist(ANS, { ...o, invoiceDate: null }).ok, false);
  assert.equal(C.checklist(ANS, { ...o, termsDays: NaN }).ok, false);
  assert.equal(C.checklist({ ...ANS, s: "app" }, { ...o, clockDate: D("2026-12-01") }).ok, false);
});

test("checklist: every unknown becomes a question worth asking", () => {
  const r = C.checklist({ project: "", name: "", po: "ns", in: "ns", d: "ns", s: "ns", w: "ns" }, { invoiceDate: D("2026-12-22"), termsDays: 30 });
  assert.equal(r.ask.length, 5);
  assert.match(text(r, "Due date"), /not sure when the clock starts/);
  for (const q of C.QUESTIONS.filter((x) => x.options)) {
    for (const [code] of q.options) {
      const x = C.checklist({ ...ANS, [q.key]: code }, { invoiceDate: D("2026-12-22"), termsDays: 30 });
      assert.doesNotMatch(x.text, /undefined|null|NaN|\u2014/, q.key + "=" + code);
      assert.equal(x.items.length, 5);
    }
  }
});

test("the built page matches card.js, and is linked, described and in the sitemap", () => {
  const page = read("tools", "before-i-start", "index.html");
  const unesc = page.replace(/&#x27;/g, "'");
  for (const q of C.QUESTIONS) {
    assert.ok(unesc.includes(`<legend>${q.ask}</legend>`), q.ask);
    if (!q.options) continue;
    const got = [...page.matchAll(new RegExp(`name="card-${q.key}" value="([^"]+)"><span>([^<]+)</span>`, "g"))].map((m) => [m[1], m[2]]);
    assert.deepEqual(got, q.options);
    if (q.hint) assert.ok(unesc.includes(q.hint));
  }
  const ui = read("tools", "card-ui.js");
  for (const m of ui.matchAll(/\$\("([a-z-]+)"\)/g)) assert.ok(page.includes(`id="${m[1]}"`), "missing #" + m[1]);
  for (const [id, max] of [["card-name", C.NAME_MAX], ["card-project", C.PROJECT_MAX], ["card-inbox", C.EMAIL_MAX], ["card-paste", C.MAX_PASTE]]) {
    assert.match(page, new RegExp(`id="${id}"[^>]*maxlength="${max}"`));
  }
  assert.match(page, /"@type": "FAQPage"/);
  assert.match(page, /<link rel="canonical" href="https:\/\/latepaydesk\.vibe-research\.net\/tools\/before-i-start\/">/);
  assert.ok(page.includes('data-waitlist href="/?ref=tool-before-i-start#waitlist"'));
  assert.ok(page.includes("Do you hire other freelancers?"));
  assert.doesNotMatch(page, /\u2014|document\.cookie|localStorage/);
  assert.deepEqual([...page.matchAll(/<script[^>]*src="([^"]+)"/g)].map((m) => m[1]),
    ["/tools/tools.js", "/tools/tools-ui.js", "/tools/card.js", "/tools/card-ui.js", "/visit.js"]);
  assert.ok(read("sitemap.xml").includes("/tools/before-i-start/</loc><lastmod>2026-12-22<"));
  assert.ok(read("tools", "index.html").includes('href="/tools/before-i-start/"'));
  assert.ok(read("index.html").includes('href="tools/before-i-start/"'));
  for (const s of ["invoice-follow-up-schedule", "payment-terms-generator"]) {
    assert.match(read("tools", s, "index.html"), /<p class="toollink">[^\n]*href="\/tools\/before-i-start\/"/);
  }
  assert.match(read("privacy", "index.html"), /Before I start/);
  for (const f of ["card.js", "card-ui.js", "card.css"]) assert.equal(read("tools", f), readFileSync(join(HERE, "..", "_src", f), "utf8"), f + " is rebuilt");
});
