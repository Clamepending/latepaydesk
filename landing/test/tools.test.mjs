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

// ------------------------------------------------------------------ lists

test("joinList and splitInvoices", () => {
  assert.equal(T.joinList([]), "");
  assert.equal(T.joinList(["a"]), "a");
  assert.equal(T.joinList(["a", "b"]), "a and b");
  assert.equal(T.joinList(["a", "b", "c"]), "a, b and c");
  assert.deepEqual(T.splitInvoices("INV-1, INV-2;INV-3\nINV-1"), ["INV-1", "INV-2", "INV-3"]);
  assert.deepEqual(T.splitInvoices("INV-1 and INV-2"), ["INV-1", "INV-2"]);
  assert.deepEqual(T.splitInvoices("  "), []);
});

// ------------------------------------------------------------------ final notice letter

const fin = {
  business: "Rivera Design", client: "Acme Ltd", invoices: ["INV-0042"], amountMinor: 185000, currency: "USD",
  due: D("2026-11-01"), today: D("2026-12-20"), payBy: D("2026-12-27"), remindersSent: 2,
  lastReminder: null, steps: [], offerPlan: true, howToPay: "",
};

test("final notice: facts, pay-by date and the CLI's final-tone wording", () => {
  const r = T.finalNoticeLetter({ ...fin, steps: ["pause"] });
  assert.equal(r.daysOverdue, 49);
  assert.equal(r.subject, "Final notice: invoice INV-0042 ($1,850.00), 49 days overdue");
  assert.equal(r.letter,
    "Rivera Design\n\nDecember 20, 2026\n\nAcme Ltd\n\n" +
    "Re: Final notice for invoice INV-0042 ($1,850.00)\n\nDear Acme Ltd,\n\n" +
    "This is my final reminder about invoice INV-0042 for $1,850.00, due on November 1, 2026 and now " +
    "49 days overdue. I have followed up 2 times so far.\n\n" +
    "Please arrange payment of $1,850.00 by December 27, 2026.\n\n" +
    "If payment has not arrived by then, I will pause any further work until the account is settled.\n\n" +
    "If something is holding this up, reply and we can agree a payment plan.\n\n" +
    "Regards,\nRivera Design\n");
  assert.deepEqual(r.warnings, []);
});

test("final notice shares its key sentences with core.draft_reminder's final tone", () => {
  const cli = oracle({ tones: [], money: [], drafts: [{ id: 0, invoice: "INV-0042", sender: "Rivera Design",
    currency: "USD", amount: "1850.00", today: "2026-12-20", due: "2026-11-01", tone: "final" }] }).drafts[0];
  const r = T.finalNoticeLetter({ ...fin, remindersSent: 0 });
  assert.equal(r.subject, cli.subject);
  assert.ok(cli.body.includes("This is my final reminder about invoice INV-0042 for $1,850.00, due on November 1, 2026 and now 49 days overdue."));
  assert.ok(r.letter.includes("This is my final reminder about invoice INV-0042 for $1,850.00, due on November 1, 2026 and now 49 days overdue."));
  const plan = "If something is holding this up, reply and we can agree a payment plan.";
  assert.ok(cli.body.includes(plan) && r.letter.includes(plan));
  assert.ok(cli.body.includes("Please arrange payment by December 27, 2026."));
  assert.ok(r.letter.includes("by December 27, 2026."));
});

test("final notice states only the next steps the user picked", () => {
  const none = T.finalNoticeLetter(fin);
  assert.doesNotMatch(none.letter, /pause|late fee|small claims|collection/i);
  assert.match(none.letter, /If there is a problem with the invoice, please tell me before then so we can sort it out\./);
  const fee = T.finalNoticeLetter({ ...fin, steps: ["late-fee"] });
  assert.match(fee.letter, /I will add the late fee set out in our agreement\./);
  assert.doesNotMatch(fee.letter, /pause|small claims|collection/i);
  const all = T.finalNoticeLetter({ ...fin, steps: ["recovery", "pause", "late-fee", "bogus"] });
  assert.match(all.letter, /I will:\n- pause any further work until the account is settled\n- add the late fee set out in our agreement\n- refer the unpaid balance to a small claims court or a collection service\n\n/);
  assert.deepEqual(all.steps, ["pause", "late-fee", "recovery"]);
  assert.doesNotMatch(T.finalNoticeLetter({ ...fin, offerPlan: false }).letter, /payment plan/);
});

test("final notice: several invoices, last reminder date, how to pay, placeholders", () => {
  const r = T.finalNoticeLetter({ ...fin, invoices: ["INV-1", "INV-2", "INV-3"], remindersSent: 1,
    lastReminder: D("2026-12-12"), howToPay: "Bank details are on the invoice" });
  assert.equal(r.subject, "Final notice: invoices INV-1, INV-2 and INV-3 ($1,850.00), 49 days overdue");
  assert.match(r.letter, /Re: Final notice for invoices INV-1, INV-2 and INV-3 \(\$1,850\.00 in total\)/);
  assert.match(r.letter, /This is my final reminder about invoices INV-1, INV-2 and INV-3, \$1,850\.00 in total\. The earliest was due on November 1, 2026 and is now 49 days overdue\. I have followed up 1 time so far\. I last wrote about it on December 12, 2026\./);
  assert.match(r.letter, /by December 27, 2026\. Bank details are on the invoice\.\n/);
  assert.match(r.letter, /problem with the invoices,/);
  const blank = T.finalNoticeLetter({ ...fin, business: "", client: " ", invoices: [] });
  assert.ok(blank.letter.startsWith("[Your business name]\n\n"));
  assert.match(blank.letter, /Dear \[Client name\],/);
  assert.match(blank.subject, /invoice \[invoice number\]/);
});

test("final notice warns about a first-ever reminder and a pay-by date that is not later", () => {
  const r = T.finalNoticeLetter({ ...fin, remindersSent: 0, payBy: D("2026-12-20") });
  assert.equal(r.warnings.length, 2);
  assert.doesNotMatch(r.letter, /followed up/);
  for (const k of Object.keys(T.NEXT_STEPS)) assert.doesNotMatch(T.NEXT_STEPS[k], /\u2014/);
  assert.doesNotMatch(T.finalNoticeLetter({ ...fin, steps: ["pause", "late-fee", "recovery"] }).letter, /\u2014/);
});

// ------------------------------------------------------------------ payment terms

test("payment terms: net 30 with nothing else", () => {
  const r = T.paymentTerms({ netDays: 30 });
  assert.equal(r.ok, true);
  assert.equal(r.block, "Payment terms\nPayment is due within 30 days of the invoice date (Net 30).\n" +
    "Please include the invoice number with your payment.");
  assert.equal(r.oneLine, "Payment terms: Net 30.");
});

test("payment terms: due on receipt", () => {
  const r = T.paymentTerms({ netDays: 0, methods: ["card"] });
  assert.equal(r.lines[0], "Payment is due on receipt of this invoice.");
  assert.equal(r.oneLine, "Payment terms: Due on receipt. Pay by credit or debit card.");
});

test("payment terms: deposit, 2/10 net 30, late fee and methods", () => {
  const r = T.paymentTerms({ netDays: 30, depositPct: 50, discountPct: 2, discountDays: 10,
    lateFlatMinor: 2500, latePctPerMonth: 1.5, currency: "USD",
    methods: ["paypal", "bank", "nope"], otherMethods: "Wise, PayPal" });
  assert.deepEqual(r.lines, [
    "A deposit of 50% of the total is due before work starts. The balance is due within 30 days of the invoice date (Net 30).",
    "Early payment discount: 2% off the amount due if paid in full within 10 days of the invoice date (2/10 net 30).",
    "Late payment: amounts not paid by the due date are charged a one-time late fee of $25.00, plus simple interest of 1.5% per month on the overdue amount until it is paid.",
    "Accepted payment methods: bank transfer, PayPal and Wise.",
    "Please include the invoice number with your payment.",
  ]);
  assert.equal(r.oneLine, "Payment terms: 50% deposit before work starts, balance net 30. 2% off if paid within 10 days. " +
    "Late fee $25.00 plus 1.5% per month. Pay by bank transfer, PayPal and Wise.");
  assert.doesNotMatch(r.block + r.oneLine, /\u2014/);
});

test("payment terms: late fee only states the user's own rate", () => {
  assert.match(T.paymentTerms({ netDays: 14, latePctPerMonth: 1 }).block,
    /charged simple interest of 1% per month on the overdue amount until it is paid\./);
  assert.match(T.paymentTerms({ netDays: 14, lateFlatMinor: 4000, currency: "EUR" }).block,
    /charged a one-time late fee of \u20ac40\.00\./);
  assert.doesNotMatch(T.paymentTerms({ netDays: 14 }).block, /late/i);
});

test("payment terms validation", () => {
  assert.equal(T.paymentTerms({ netDays: 0, discountPct: 2, discountDays: 10 }).ok, false);
  assert.equal(T.paymentTerms({ netDays: 30, discountPct: 2, discountDays: 30 }).ok, false);
  assert.equal(T.paymentTerms({ netDays: 30, discountPct: 2, discountDays: 0 }).ok, false);
  assert.equal(T.paymentTerms({ netDays: 30, depositPct: 100 }).ok, false);
  assert.equal(T.paymentTerms({ netDays: 30, latePctPerMonth: 101 }).ok, false);
  assert.equal(T.paymentTerms({ netDays: 400 }).ok, false);
  assert.equal(T.paymentTerms({ netDays: 1 }).lines[0], "Payment is due within 1 day of the invoice date (Net 1).");
});

// ------------------------------------------------------------------ built pages

import { readFileSync, existsSync } from "node:fs";

const SITE = join(HERE, "..", "..", "site");

test("the new tool pages are built, linked and in the sitemap", () => {
  const sitemap = readFileSync(join(SITE, "sitemap.xml"), "utf8");
  const hub = readFileSync(join(SITE, "tools", "index.html"), "utf8");
  const home = readFileSync(join(SITE, "index.html"), "utf8");
  const tplIndex = readFileSync(join(SITE, "templates", "index.html"), "utf8");
  for (const slug of ["final-notice-letter", "payment-terms-generator"]) {
    const f = join(SITE, "tools", slug, "index.html");
    assert.ok(existsSync(f), slug);
    const page = readFileSync(f, "utf8");
    assert.match(sitemap, new RegExp(`/tools/${slug}/</loc>`));
    assert.ok(hub.includes(`href="/tools/${slug}/"`), "hub links " + slug);
    assert.ok(home.includes(`href="tools/${slug}/"`), "home links " + slug);
    assert.ok(tplIndex.includes(`href="../tools/${slug}/"`), "templates index links " + slug);
    assert.ok(page.includes(`?ref=tool-${slug}#waitlist`), "CTA ref " + slug);
    assert.match(page, /"@type": "FAQPage"/);
    assert.match(page, /"@type": "WebApplication"/);
    assert.doesNotMatch(page, /\u2014/);
    // No third-party scripts: only our own two.
    const srcs = [...page.matchAll(/<script[^>]*src="([^"]+)"/g)].map((m) => m[1]);
    assert.deepEqual(srcs, ["/tools/tools.js", "/tools/tools-ui.js", "/visit.js"]);
  }
  const fin = readFileSync(join(SITE, "tools", "final-notice-letter", "index.html"), "utf8");
  assert.ok(fin.includes("This is not legal advice. Only state consequences you are prepared and allowed to follow through on."));
});

// ------------------------------------------------------------------ demand letter

const dmd = {
  sender: "Alex Rivera", business: "Rivera Design", client: "Acme Ltd", invoiceNo: "INV-0042",
  amountMinor: 185000, currency: "USD", due: D("2026-11-01"), today: D("2026-12-20"),
  deadline: D("2026-12-30"), finalNotice: D("2026-12-10"), fee: null,
  methods: ["bank"], otherMethods: "", payDetails: "", step: "small-claims",
};

test("demand letter: facts, deadline, one next step, polite close", () => {
  const r = T.demandLetter(dmd);
  assert.equal(r.ok, true);
  assert.equal(r.daysOverdue, 49);
  assert.equal(r.feeMinor, 0);
  assert.equal(r.subject, "Formal demand for payment: invoice INV-0042 ($1,850.00 due by December 30, 2026)");
  assert.equal(r.letter,
    "Alex Rivera\nRivera Design\n\nDecember 20, 2026\n\nAcme Ltd\n\n" +
    "Re: Formal demand for payment of invoice INV-0042 ($1,850.00)\n\nDear Acme Ltd,\n\n" +
    "This letter is a formal demand for payment of invoice INV-0042 for $1,850.00, which was due on " +
    "November 1, 2026 and is now 49 days overdue. I sent a final notice about it on December 10, 2026 " +
    "and have not received payment.\n\n" +
    "Please pay $1,850.00 in full by December 30, 2026. You can pay by bank transfer. " +
    "Please include invoice number INV-0042 with your payment.\n\n" +
    "If full payment is not received by December 30, 2026, I intend to file a claim in small claims " +
    "court to recover the amount due.\n\n" +
    "I would prefer to settle this without taking that step. If you believe any part of this amount is " +
    "wrong, or you want to propose a payment date, reply in writing before December 30, 2026.\n\n" +
    "Sincerely,\nAlex Rivera\nRivera Design\n");
  assert.deepEqual(r.warnings, []);
});

test("demand letter states only the chosen step and requires one", () => {
  const steps = { "small-claims": /small claims/, collections: /collection agency/, pause: /pause all further work/ };
  for (const [k, re] of Object.entries(steps)) {
    const letter = T.demandLetter({ ...dmd, step: k }).letter;
    assert.match(letter, re);
    for (const [k2, re2] of Object.entries(steps)) if (k2 !== k) assert.doesNotMatch(letter, re2, k + " vs " + k2);
  }
  assert.equal(T.demandLetter({ ...dmd, step: "" }).ok, false);
  assert.equal(T.demandLetter({ ...dmd, step: "lawsuit" }).ok, false);
});

test("demand letter reuses the late fee calculator for the fee and total", () => {
  const fee = { flatMinor: 2500, pctPerMonth: 1.5, method: "daily" };
  const r = T.demandLetter({ ...dmd, fee });
  const calc = T.lateFee({ amountMinor: 185000, currency: "USD", due: dmd.due, today: dmd.today,
    flatMinor: 2500, pctPerMonth: 1.5, graceDays: 0, method: "daily" });
  assert.equal(r.feeMinor, calc.feeMinor);
  assert.equal(r.totalMinor, calc.totalMinor);
  const tot = T.formatMoney(calc.totalMinor, "USD");
  assert.match(r.letter, new RegExp("Under the payment terms we agreed \\(a flat fee of \\$25\\.00 plus 1\\.5% per month, counted by the day\\), a late fee of " +
    T.formatMoney(calc.feeMinor, "USD").replace(/[$.]/g, "\\$&") + " applies as of the date of this letter\\."));
  assert.ok(r.letter.includes("Amount due:\n- Invoice INV-0042: $1,850.00\n- Late fee to December 20, 2026: " +
    T.formatMoney(calc.feeMinor, "USD") + "\n- Total due: " + tot + "\n\n"));
  assert.ok(r.letter.includes("Please pay " + tot + " in full by December 30, 2026."));
  assert.ok(r.subject.includes("(" + tot + " due by"));
  // No fee entered, or a fee that rounds to nothing: no fee lines at all.
  assert.doesNotMatch(T.demandLetter(dmd).letter, /late fee|Amount due:/i);
  assert.doesNotMatch(T.demandLetter({ ...dmd, fee: { flatMinor: 0, pctPerMonth: 0 } }).letter, /late fee/i);
  const months = T.demandLetter({ ...dmd, fee: { pctPerMonth: 2, method: "months" } });
  assert.equal(months.feeMinor, Math.round(185000 * 0.02 * 1));
});

test("demand letter: methods, details, placeholders, no business name", () => {
  const r = T.demandLetter({ ...dmd, business: "", methods: ["paypal", "bank", "nope"],
    otherMethods: "Wise, PayPal", payDetails: "Bank details are on the invoice" });
  assert.ok(r.letter.startsWith("Alex Rivera\n\nDecember 20, 2026"));
  assert.ok(r.letter.endsWith("Sincerely,\nAlex Rivera\n"));
  assert.match(r.letter, /You can pay by bank transfer, PayPal and Wise\. Bank details are on the invoice\. Please include/);
  const blank = T.demandLetter({ ...dmd, sender: " ", business: "", client: "", invoiceNo: "", methods: [] });
  assert.ok(blank.letter.startsWith("[Your name]\n\n"));
  assert.match(blank.letter, /Dear \[Client name\],/);
  assert.match(blank.subject, /invoice \[invoice number\]/);
  assert.doesNotMatch(blank.letter, /You can pay by/);
});

test("demand letter: must be overdue; warns on short deadline and missing final notice", () => {
  assert.equal(T.demandLetter({ ...dmd, today: D("2026-11-01") }).ok, false);
  const one = T.demandLetter({ ...dmd, today: D("2026-11-02"), deadline: D("2026-11-12") });
  assert.equal(one.ok, true);
  assert.match(one.letter, /is now 1 day overdue/);
  const noFinal = T.demandLetter({ ...dmd, finalNotice: null });
  assert.match(noFinal.letter, /My earlier reminders about it have not resulted in payment\./);
  assert.equal(noFinal.warnings.length, 1);
  assert.equal(T.demandLetter({ ...dmd, deadline: D("2026-12-23") }).warnings.length, 1);
  assert.match(T.demandLetter({ ...dmd, deadline: D("2026-12-20") }).warnings[0], /not after the letter date/);
  assert.equal(T.DEMAND_DEADLINE_DAYS, 10);
});

test("demand letter never states legal limits, rates or em dashes", () => {
  for (const step of Object.keys(T.DEMAND_STEPS)) {
    const r = T.demandLetter({ ...dmd, step, fee: { flatMinor: 2500, pctPerMonth: 1 } });
    assert.doesNotMatch(r.letter + r.subject, /\u2014|\u2013/);
    assert.doesNotMatch(r.letter, /statute|legal limit|maximum|attorney|lawyer|\bsue\b/i);
  }
});

test("mailtoLink only opens the user's mail client with the letter filled in", () => {
  const r = T.demandLetter(dmd);
  const m = T.mailtoLink("accounts@acme.example", r.subject, r.letter);
  assert.ok(m.startsWith("mailto:accounts@acme.example?subject="));
  const q = new URLSearchParams(m.slice(m.indexOf("?") + 1));
  assert.equal(q.get("subject"), r.subject);
  assert.equal(q.get("body"), r.letter.replace(/\n/g, "\r\n"));
  assert.doesNotMatch(m, /[\s\n]/, "fully encoded");
  // Blank or odd addresses are left out rather than injected.
  assert.ok(T.mailtoLink("", "s", "b").startsWith("mailto:?subject=s"));
  assert.ok(T.mailtoLink("a@b.example?cc=x@y.example", "s", "b").startsWith("mailto:?subject="));
  assert.ok(T.mailtoLink("a@b.example, c@d.example", "s", "b").startsWith("mailto:?subject="));
});

test("the demand letter page is built, linked, shareable and in the sitemap", () => {
  const slug = "demand-letter-generator";
  const page = readFileSync(join(SITE, "tools", slug, "index.html"), "utf8");
  const sitemap = readFileSync(join(SITE, "sitemap.xml"), "utf8");
  const hub = readFileSync(join(SITE, "tools", "index.html"), "utf8");
  const home = readFileSync(join(SITE, "index.html"), "utf8");
  const tplIndex = readFileSync(join(SITE, "templates", "index.html"), "utf8");
  const finPage = readFileSync(join(SITE, "tools", "final-notice-letter", "index.html"), "utf8");
  assert.match(sitemap, /<loc>https:\/\/latepaydesk\.vibe-research\.net\/tools\/demand-letter-generator\/<\/loc>\s*<lastmod>2026-12-22<\/lastmod>/);
  assert.ok(hub.includes(`href="/tools/${slug}/"`));
  assert.ok(home.includes(`href="tools/${slug}/"`));
  assert.ok(tplIndex.includes(`href="../tools/${slug}/"`));
  assert.match(finPage, /Next step: if the pay-by date passes with no payment, <a href="\/tools\/demand-letter-generator\/">/);
  // Ref tags: the CTA uses tool-demand-letter; the share link uses share-demand-letter.
  assert.ok(page.includes('href="/?ref=tool-demand-letter#waitlist"'));
  assert.doesNotMatch(page, /ref=tool-demand-letter-generator/);
  assert.ok(page.includes('value="https://latepaydesk.vibe-research.net/tools/demand-letter-generator/?ref=share-demand-letter"'));
  assert.match(page, /Share this free tool/);
  assert.equal(T.cleanRef("tool-demand-letter"), "tool-demand-letter");
  assert.equal(T.cleanRef("share-demand-letter"), "share-demand-letter");
  // Disclaimer, structured data, no em dashes, only our own scripts, no cookies.
  assert.ok(page.includes("Not legal advice; small claims limits and late fee rules vary by state and country; check your local rules."));
  assert.match(page, /"@type": "FAQPage"/);
  assert.match(page, /"@type": "WebApplication"/);
  assert.doesNotMatch(page, /\u2014/);
  assert.doesNotMatch(page, /document\.cookie|localStorage/);
  const srcs = [...page.matchAll(/<script[^>]*src="([^"]+)"/g)].map((m) => m[1]);
  assert.deepEqual(srcs, ["/tools/tools.js", "/tools/tools-ui.js", "/visit.js"]);
  // Every element id the page script looks up exists on the page.
  const ui = readFileSync(join(SITE, "tools", "tools-ui.js"), "utf8");
  const block = ui.slice(ui.indexOf('var dmdForm = $("dmd-form")'), ui.indexOf("share this tool"));
  const ids = new Set([...block.matchAll(/\$\("(dmd-[a-z-]+)"\)|val\("(dmd-[a-z-]+)"\)/g)].map((m) => m[1] || m[2]));
  assert.ok(ids.size > 10);
  for (const id of ids) assert.ok(page.includes(`id="${id}"`), "missing #" + id);
  for (const name of ["dmd-step", "dmd-method-pay"]) assert.ok(page.includes(`name="${name}"`), name);
});

test("no page on the site has an em dash or a third-party script", () => {
  const pages = ["index.html", "tools/index.html", ...["before-i-start", "late-fee-calculator", "payment-reminder-generator",
    "invoice-follow-up-schedule", "final-notice-letter", "payment-terms-generator", "demand-letter-generator"]
    .map((s) => `tools/${s}/index.html`)];
  for (const p of pages) {
    const html = readFileSync(join(SITE, p), "utf8");
    assert.doesNotMatch(html, /\u2014/, p);
    for (const m of html.matchAll(/<script[^>]*src="([^"]+)"/g)) assert.ok(m[1].startsWith("/"), p + " " + m[1]);
  }
});

test("pages are served no-transform, so the host adds no analytics script", () => {
  assert.match(readFileSync(new URL("../../site/_headers", import.meta.url), "utf8"), /^\/\*\n  Cache-Control:.*no-transform/);
});
