// Tests for the browser tools' logic (landing/_src/tools.js).
// Run: node --test landing/test/*.test.mjs
// The parity tests call landing/test/core_oracle.py, so the tools and the CLI agree.

import { test } from "node:test";
import assert from "node:assert/strict";
import { createRequire } from "node:module";
import { execFileSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";

const HERE = dirname(fileURLToPath(import.meta.url));
const require = createRequire(import.meta.url);
const T = require(join(HERE, "..", "_src", "tools.js"));
const D = T.parseDate;

// ------------------------------------------------------------------ dates

test("parseDate accepts real ISO dates only", () => {
  assert.deepEqual(D("2026-12-19"), { y: 2026, m: 12, d: 19 });
  assert.deepEqual(D("2028-02-29"), { y: 2028, m: 2, d: 29 });
  for (const bad of ["2026-02-29", "2026-13-01", "2026-00-10", "12/19/2026", "", null, "2026-1-5"]) {
    assert.equal(D(bad), null, String(bad));
  }
});

test("days overdue counts calendar days, across months, years, leap days and DST changes", () => {
  assert.equal(T.daysBetween(D("2026-12-01"), D("2026-12-02")), 1);
  assert.equal(T.daysBetween(D("2026-12-19"), D("2026-12-19")), 0);
  assert.equal(T.daysBetween(D("2026-12-20"), D("2026-12-19")), -1);
  assert.equal(T.daysBetween(D("2026-11-30"), D("2027-01-01")), 32);
  assert.equal(T.daysBetween(D("2028-02-28"), D("2028-03-01")), 2);
  // US and EU daylight saving changes: still whole days.
  assert.equal(T.daysBetween(D("2026-03-07"), D("2026-03-09")), 2);
  assert.equal(T.daysBetween(D("2026-10-24"), D("2026-11-02")), 9);
  assert.equal(T.iso(T.addDays(D("2026-12-25"), 10)), "2027-01-04");
  assert.equal(T.iso(T.addDays(D("2026-03-01"), -1)), "2026-02-28");
});

test("localToday uses the user's local calendar date, not UTC", () => {
  // 11:30 PM local on Dec 19 is Dec 20 in UTC for anyone west of Greenwich.
  const late = new Date(2026, 11, 19, 23, 30);
  assert.deepEqual(T.localToday(late), { y: 2026, m: 12, d: 19 });
  const early = new Date(2026, 11, 19, 0, 5);
  assert.deepEqual(T.localToday(early), { y: 2026, m: 12, d: 19 });
});

test("longDate matches the CLI's date wording", () => {
  assert.equal(T.longDate(D("2026-12-05")), "December 5, 2026");
});

// ------------------------------------------------------------------ money

test("parseAmount reads plain amounts into minor units", () => {
  assert.equal(T.parseAmount("1850", "USD"), 185000);
  assert.equal(T.parseAmount("1,850.5", "USD"), 185050);
  assert.equal(T.parseAmount("$1,850.50", "USD"), 185050);
  assert.equal(T.parseAmount("12000", "JPY"), 12000);
  assert.equal(T.parseAmount("1.5", "JPY"), null);
  assert.equal(T.parseAmount("1.005", "USD"), null);
  assert.equal(T.parseAmount("-5", "USD"), null);
  assert.equal(T.parseAmount("abc", "USD"), null);
  assert.equal(T.parseAmount("", "USD"), null);
});

// ------------------------------------------------------------------ late fee

const base = { amountMinor: 200000, currency: "USD", due: D("2026-11-01"), today: D("2026-12-01") };

test("flat fee applies once the invoice is overdue", () => {
  const r = T.lateFee({ ...base, flatMinor: 2500 });
  assert.equal(r.daysOverdue, 30);
  assert.equal(r.feeMinor, 2500);
  assert.equal(r.totalMinor, 202500);
  const notYet = T.lateFee({ ...base, today: D("2026-11-01"), flatMinor: 2500 });
  assert.equal(notYet.daysOverdue, 0);
  assert.equal(notYet.feeMinor, 0);
});

test("percent per month, prorated by the day, simple interest", () => {
  // 2000.00 * 1.5% * 30 days * 12 / 365 = 29.589... -> 29.59
  const r = T.lateFee({ ...base, pctPerMonth: 1.5, method: "daily" });
  assert.equal(r.pctMinor, 2959);
  // A year late is 12 x 1.5% = 18%, not compounded.
  const y = T.lateFee({ ...base, today: D("2027-11-01"), pctPerMonth: 1.5 });
  assert.equal(y.daysOverdue, 365);
  assert.equal(y.pctMinor, 36000);
});

test("percent per full 30 days late only counts completed periods", () => {
  assert.equal(T.lateFee({ ...base, today: D("2026-11-30"), pctPerMonth: 2, method: "months" }).pctMinor, 0);
  const one = T.lateFee({ ...base, pctPerMonth: 2, method: "months" });
  assert.equal(one.fullMonths, 1);
  assert.equal(one.pctMinor, 4000);
  const two = T.lateFee({ ...base, today: D("2027-01-01"), pctPerMonth: 2, method: "months" });
  assert.equal(two.daysOverdue, 61);
  assert.equal(two.fullMonths, 2);
});

test("grace period delays the fee and shortens the interest days", () => {
  const inGrace = T.lateFee({ ...base, today: D("2026-11-10"), flatMinor: 2500, graceDays: 10 });
  assert.equal(inGrace.daysOverdue, 9);
  assert.equal(inGrace.feeMinor, 0);
  assert.equal(inGrace.graceLeft, 1);
  const after = T.lateFee({ ...base, flatMinor: 2500, pctPerMonth: 1.5, graceDays: 10 });
  assert.equal(after.chargeDays, 20);
  assert.equal(after.feeMinor, 2500 + Math.round(200000 * 0.015 * 20 * 12 / 365));
});

test("the reminder sentence states the fee, the days and the new total", () => {
  const o = { ...base, flatMinor: 2500, pctPerMonth: 0, invoiceNo: "INV-7" };
  const s = T.feeSentence(o, T.lateFee(o));
  assert.equal(s, "Under our agreed payment terms (a flat fee of $25.00), a late fee of $25.00 now applies to " +
    "invoice INV-7, which was due on November 1, 2026 and is 30 days overdue. The amount now due is $2,025.00.");
  const g = { ...base, today: D("2026-11-05"), flatMinor: 2500, graceDays: 7 };
  assert.match(T.feeSentence(g, T.lateFee(g)), /4 days overdue\. Under our agreed terms, a late fee applies if it is still unpaid 3 more days from now\./);
  assert.doesNotMatch(s, /\u2014/);
});

// ------------------------------------------------------------------ tone ladder

test("tone thresholds match core.age_rung: 21/22 and 45/46", () => {
  assert.equal(T.ageRung(21), 0);
  assert.equal(T.ageRung(22), 1);
  assert.equal(T.ageRung(45), 1);
  assert.equal(T.ageRung(46), 2);
  assert.equal(T.suggestTone(5, 0, false), "friendly");
  assert.equal(T.suggestTone(30, 0, false), "firm");
  assert.equal(T.suggestTone(90, 0, false), "firm", "never final as the first reminder");
  assert.equal(T.suggestTone(90, 1, false), "final");
  assert.equal(T.suggestTone(3, 2, false), "final");
  assert.equal(T.suggestTone(3, 0, true), "firm", "missed promise goes up one rung");
});

// ------------------------------------------------------------------ reminder

const rem = {
  client: "Sam", sender: "Alex", invoiceNo: "INV-0042", amountMinor: 185000, currency: "USD",
  due: D("2026-11-01"), today: D("2026-11-08"), promise: null, remindersSent: 0, tone: "auto",
};

test("auto tone, subject and greeting", () => {
  const d = T.draftReminder(rem);
  assert.equal(d.tone, "friendly");
  assert.equal(d.subject, "Quick reminder: invoice INV-0042 ($1,850.00) was due November 1, 2026");
  assert.ok(d.body.startsWith("Hi Sam,\n\n"));
  assert.ok(d.body.endsWith("Thanks,\nAlex"));
});

test("a user override wins but the suggestion is reported", () => {
  const d = T.draftReminder({ ...rem, tone: "firm" });
  assert.equal(d.tone, "firm");
  assert.equal(d.autoTone, "friendly");
  assert.equal(d.overridden, true);
});

test("a future promise is flagged as snoozed; a past one is mentioned and bumps the tone", () => {
  const snoozed = T.draftReminder({ ...rem, promise: D("2026-11-20") });
  assert.equal(snoozed.snoozed, true);
  assert.doesNotMatch(snoozed.body, /expected payment/);
  const missed = T.draftReminder({ ...rem, promise: D("2026-11-05") });
  assert.equal(missed.tone, "firm");
  assert.match(missed.body, /When we last spoke you expected payment by November 5, 2026/);
});

test("the credit line is off by default and added only when asked", () => {
  assert.doesNotMatch(T.draftReminder(rem).body, /Late Pay Desk/);
  assert.ok(T.draftReminder({ ...rem, credit: true }).body.endsWith(
    "\n\nDrafted with Late Pay Desk (free): latepaydesk.vibe-research.net"));
});

// ------------------------------------------------------------------ schedule and ics

test("schedule dates follow the 7-day ladder from the due date", () => {
  const s = T.followUpSchedule(D("2026-12-19"), 30);
  assert.equal(T.iso(s.due), "2027-01-18");
  assert.deepEqual(s.steps.map((x) => [x.key, T.iso(x.date)]), [
    ["heads-up", "2027-01-15"], ["due", "2027-01-18"], ["friendly", "2027-01-19"],
    ["firm", "2027-01-26"], ["final", "2027-02-02"], ["pay-by", "2027-02-09"],
  ]);
  const now = T.followUpSchedule(D("2026-12-19"), 0);
  assert.equal(now.steps[0].key, "due", "no heads-up for due on receipt");
});

test("ics output: CRLF, all-day events, escaped text, folded lines", () => {
  const s = T.followUpSchedule(D("2026-12-19"), 14);
  const ics = T.scheduleIcs(s, "INV-9, Acme; Ltd", new Date(Date.UTC(2026, 11, 19, 8, 5, 9)));
  assert.ok(ics.startsWith("BEGIN:VCALENDAR\r\nVERSION:2.0\r\n"));
  assert.ok(ics.endsWith("END:VCALENDAR\r\n"));
  assert.doesNotMatch(ics.replace(/\r\n/g, ""), /[\r\n]/, "only CRLF line breaks");
  assert.equal((ics.match(/BEGIN:VEVENT/g) || []).length, 6);
  assert.match(ics, /DTSTAMP:20261219T080509Z/);
  assert.match(ics, /DTSTART;VALUE=DATE:20270102\r\nDTEND;VALUE=DATE:20270103/);
  const unfolded = ics.replace(/\r\n /g, "");
  assert.match(unfolded, /SUMMARY:Invoice due today: INV-9\\, Acme\\; Ltd/);
  assert.match(unfolded, /UID:20270102-due-INV-9-Acme-Ltd@latepaydesk\.vibe-research\.net/);
  for (const line of ics.split("\r\n")) assert.ok(Buffer.byteLength(line) <= 75, line);
  // Folding never splits a multi-byte character.
  const folded = T.icsFold("SUMMARY:" + "\u00e9".repeat(80));
  for (const line of folded.split("\r\n")) assert.ok(Buffer.byteLength(line) <= 75);
  assert.equal(folded.replace(/\r\n /g, ""), "SUMMARY:" + "\u00e9".repeat(80));
});

test("cleanRef keeps short alphanumeric/dash tags only", () => {
  assert.equal(T.cleanRef("yt-channel"), "yt-channel");
  assert.equal(T.cleanRef("a".repeat(41)), null);
  assert.equal(T.cleanRef("x y"), null);
  assert.equal(T.cleanRef(null), null);
});

// ------------------------------------------------------------------ parity with the CLI

function oracle(req) {
  const out = execFileSync("python3", ["-I", join(HERE, "core_oracle.py")], { input: JSON.stringify(req) });
  return JSON.parse(out.toString());
}

test("tone selection matches core.suggest_tone over a grid", () => {
  const cases = [];
  for (const days of [-5, 0, 1, 7, 21, 22, 30, 45, 46, 60, 120]) {
    for (const sent of [0, 1, 2, 3]) {
      for (const missed of [false, true]) cases.push({ days, sent, promise: missed ? "2026-12-01" : null });
    }
  }
  const got = oracle({ tones: cases, drafts: [], money: [] }).tones;
  cases.forEach((c, i) => {
    assert.equal(T.suggestTone(c.days, c.sent, !!c.promise), got[i], JSON.stringify(c));
  });
});

test("drafts match core.draft_reminder word for word (greeting aside)", () => {
  const cases = [
    { today: "2026-11-08", due: "2026-11-01" },
    { today: "2026-11-01", due: "2026-11-01" },
    { today: "2026-10-28", due: "2026-11-01" },
    { today: "2026-12-05", due: "2026-11-01" },
    { today: "2026-12-05", due: "2026-11-01", tone: "final" },
    { today: "2026-11-08", due: "2026-11-01", promise: "2026-11-05" },
    { today: "2027-01-20", due: "2026-11-01", promise: "2026-11-05", tone: "final" },
    { today: "2026-11-30", due: "2026-11-01", currency: "JPY", amount: "120000" },
    { today: "2026-11-30", due: "2026-11-01", currency: "CAD", amount: "999.5" },
  ].map((c, i) => ({ id: i, invoice: "INV-" + i, sender: "Alex", currency: "USD", amount: "1850.00", ...c }));
  const got = oracle({ tones: [], drafts: cases, money: [] }).drafts;
  cases.forEach((c, i) => {
    const d = T.draftReminder({
      client: "", sender: c.sender, invoiceNo: c.invoice, currency: c.currency,
      amountMinor: T.parseAmount(c.amount, c.currency), due: D(c.due), today: D(c.today),
      promise: c.promise ? D(c.promise) : null, remindersSent: 0, tone: c.tone || "auto",
    });
    assert.equal(d.tone, got[i].tone, `case ${i} tone`);
    assert.equal(d.subject, got[i].subject, `case ${i} subject`);
    assert.equal(d.body, got[i].body, `case ${i} body`);
  });
});

test("money formatting matches core.format_money", () => {
  const money = [[185000, "USD"], [5, "EUR"], [123456789, "GBP"], [12000, "JPY"], [99950, "CAD"], [100, "INR"], [0, "USD"]];
  const got = oracle({ tones: [], drafts: [], money }).money;
  money.forEach(([m, c], i) => assert.equal(T.formatMoney(m, c), got[i]));
});
