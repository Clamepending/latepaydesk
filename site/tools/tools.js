/* Late Pay Desk free tools: pure logic, no DOM, no network.
 *
 * Served at /tools/tools.js and loaded by the tool pages. Also loaded by
 * landing/test/tools.test.js under node:test.
 *
 * The tone ladder and draft wording mirror src/latepaydesk/core.py
 * (age_rung, suggest_tone, draft_reminder, format_money). If you change one,
 * change the other; landing/test/tools.test.js checks them against each other.
 *
 * Dates are calendar dates ("YYYY-MM-DD"), counted as whole days with
 * Date.UTC, so the user's time zone and daylight saving never shift a day.
 */
(function (root) {
  "use strict";

  var DAY_MS = 86400000;
  var TONES = ["friendly", "firm", "final"];
  var COOLDOWN_DAYS = 7;
  var MONTHS = ["January", "February", "March", "April", "May", "June", "July",
    "August", "September", "October", "November", "December"];
  var ZERO_DECIMAL = ["JPY", "KRW", "VND", "CLP", "ISK", "UGX", "XAF", "XOF"];
  var SYMBOL = { USD: "$", EUR: "\u20ac", GBP: "\u00a3", JPY: "\u00a5", INR: "\u20b9" };
  var REF_RE = /^[A-Za-z0-9-]{1,40}$/;

  // ---------------------------------------------------------------- dates

  function parseDate(s) {
    var m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(String(s || "").trim());
    if (!m) return null;
    var y = +m[1], mo = +m[2], d = +m[3];
    var t = Date.UTC(y, mo - 1, d);
    var back = new Date(t);
    if (back.getUTCFullYear() !== y || back.getUTCMonth() !== mo - 1 || back.getUTCDate() !== d) return null;
    return { y: y, m: mo, d: d };
  }

  function dayNumber(dt) { return Math.round(Date.UTC(dt.y, dt.m - 1, dt.d) / DAY_MS); }

  function fromDayNumber(n) {
    var x = new Date(n * DAY_MS);
    return { y: x.getUTCFullYear(), m: x.getUTCMonth() + 1, d: x.getUTCDate() };
  }

  function pad(n, w) { n = String(n); while (n.length < w) n = "0" + n; return n; }

  function iso(dt) { return pad(dt.y, 4) + "-" + pad(dt.m, 2) + "-" + pad(dt.d, 2); }

  function addDays(dt, n) { return fromDayNumber(dayNumber(dt) + n); }

  function daysBetween(from, to) { return dayNumber(to) - dayNumber(from); }

  // Today's calendar date where the user is (not UTC).
  function localToday(now) {
    var x = now || new Date();
    return { y: x.getFullYear(), m: x.getMonth() + 1, d: x.getDate() };
  }

  // "December 5, 2026", like core._fmt.
  function longDate(dt) { return MONTHS[dt.m - 1] + " " + dt.d + ", " + dt.y; }

  // ---------------------------------------------------------------- money

  function exponent(cur) { return ZERO_DECIMAL.indexOf(cur) >= 0 ? 0 : 2; }

  function normCurrency(s) {
    var c = String(s || "").trim().toUpperCase();
    return /^[A-Z]{3}$/.test(c) ? c : null;
  }

  // "1,850.50" -> 185050 (minor units). Returns null when it is not a plain amount.
  function parseAmount(s, cur) {
    var t = String(s == null ? "" : s).replace(/[\s,]/g, "").replace(/^[^\d.-]+/, "");
    if (!/^\d+(\.\d+)?$/.test(t)) return null;
    var exp = exponent(cur);
    var parts = t.split(".");
    var frac = parts[1] || "";
    if (frac.length > exp) return null;
    while (frac.length < exp) frac += "0";
    var n = parseInt(parts[0] + frac, 10);
    return Number.isSafeInteger(n) ? n : null;
  }

  // Like core.format_money: "$1,850.00", "1,850.00 CAD", "\u00a512,000".
  function formatMoney(minor, cur) {
    var exp = exponent(cur);
    var neg = minor < 0;
    var a = Math.abs(minor);
    var whole = String(Math.floor(a / Math.pow(10, exp)));
    var frac = exp ? "." + pad(a % Math.pow(10, exp), exp) : "";
    whole = whole.replace(/\B(?=(\d{3})+(?!\d))/g, ",");
    var num = (neg ? "-" : "") + whole + frac;
    return SYMBOL[cur] ? SYMBOL[cur] + num : num + " " + cur;
  }

  // ---------------------------------------------------------------- late fee

  /* opts: amountMinor, currency, due, today (date objects), flatMinor (or 0),
   * pctPerMonth (number or 0), graceDays (>= 0), method: "daily" | "months".
   * Simple interest only, never compounded. The fee starts once the grace
   * period is over, and percentage days are counted from the end of grace. */
  function lateFee(o) {
    var daysOverdue = daysBetween(o.due, o.today);
    var grace = Math.max(0, Math.floor(o.graceDays || 0));
    var chargeDays = Math.max(0, daysOverdue - grace);
    var flat = 0, pct = 0, months = 0;
    if (chargeDays > 0) {
      flat = o.flatMinor || 0;
      var rate = (o.pctPerMonth || 0) / 100;
      if (rate > 0) {
        if (o.method === "months") {
          months = Math.floor(chargeDays / 30);
          pct = Math.round(o.amountMinor * rate * months);
        } else {
          pct = Math.round(o.amountMinor * rate * chargeDays * 12 / 365);
        }
      }
    }
    var fee = flat + pct;
    return {
      daysOverdue: daysOverdue,
      chargeDays: chargeDays,
      graceLeft: daysOverdue > 0 && chargeDays === 0 ? grace - daysOverdue : 0,
      fullMonths: months,
      flatMinor: flat,
      pctMinor: pct,
      feeMinor: fee,
      totalMinor: o.amountMinor + fee,
    };
  }

  function rateText(o) {
    var bits = [];
    if (o.flatMinor) bits.push("a flat fee of " + formatMoney(o.flatMinor, o.currency));
    if (o.pctPerMonth) {
      bits.push(trimNum(o.pctPerMonth) + "% per month" +
        (o.method === "months" ? " for each full 30 days late" : ", counted by the day"));
    }
    return bits.join(" plus ");
  }

  function trimNum(x) { return String(Math.round(x * 10000) / 10000); }

  function feeSentence(o, r) {
    var inv = o.invoiceNo ? "invoice " + o.invoiceNo : "this invoice";
    if (r.daysOverdue <= 0) {
      return "As a reminder, " + inv + " for " + formatMoney(o.amountMinor, o.currency) +
        " is due on " + longDate(o.due) + ". Under our agreed terms, late payments are charged " +
        rateText(o) + ".";
    }
    if (r.feeMinor === 0) {
      return inv.charAt(0).toUpperCase() + inv.slice(1) + " for " + formatMoney(o.amountMinor, o.currency) +
        " was due on " + longDate(o.due) + " and is now " + r.daysOverdue + " days overdue." +
        (r.graceLeft > 0 ? " Under our agreed terms, a late fee applies if it is still unpaid " +
          r.graceLeft + " more day" + (r.graceLeft === 1 ? "" : "s") + " from now." : "");
    }
    return "Under our agreed payment terms (" + rateText(o) + "), a late fee of " +
      formatMoney(r.feeMinor, o.currency) + " now applies to " + inv + ", which was due on " +
      longDate(o.due) + " and is " + r.daysOverdue + " days overdue. The amount now due is " +
      formatMoney(r.totalMinor, o.currency) + ".";
  }

  // ---------------------------------------------------------------- tone ladder

  // 0 friendly (up to 21 days late), 1 firm (22-45), 2 final (46+). core.age_rung.
  function ageRung(d) { return d <= 21 ? 0 : d <= 45 ? 1 : 2; }

  /* core.suggest_tone: the higher of age and reminders sent; a missed promise
   * goes up one rung; never final without at least one earlier reminder. */
  function suggestTone(daysOverdue, remindersSent, promiseMissed) {
    var sent = Math.max(0, Math.floor(remindersSent || 0));
    var step = Math.max(ageRung(daysOverdue), Math.min(sent, 2));
    if (promiseMissed) step += 1;
    var cap = sent === 0 ? 1 : 2;
    return TONES[Math.min(step, cap, 2)];
  }

  function toneReason(daysOverdue, remindersSent, promiseMissed, promise) {
    var why = [];
    if (daysOverdue > 0) why.push(daysOverdue + " days overdue");
    else why.push(daysOverdue < 0 ? "not overdue yet" : "due today");
    why.push(remindersSent ? remindersSent + " reminder(s) already sent" : "no reminders sent yet");
    if (promiseMissed) why.push("promised to pay by " + iso(promise) + " and has not");
    var by = Math.max(ageRung(daysOverdue), Math.min(remindersSent, 2)) + (promiseMissed ? 1 : 0);
    if (remindersSent === 0 && by > 1) why.push("capped at firm because final needs an earlier reminder first");
    return why.join("; ");
  }

  /* o: client, sender, invoiceNo, amountMinor, currency, due, today, promise (or null),
   * remindersSent, tone ("auto" or a tone), credit (bool).
   * Wording follows core.draft_reminder. Differences: the greeting uses the client's
   * name when given, and "I last wrote about it on ..." is left out (the tool does
   * not know that date). */
  function draftReminder(o) {
    var d = daysBetween(o.due, o.today);
    var sent = Math.max(0, Math.floor(o.remindersSent || 0));
    var missed = !!(o.promise && dayNumber(o.promise) < dayNumber(o.today));
    var auto = suggestTone(d, sent, missed);
    var tone = TONES.indexOf(o.tone) >= 0 ? o.tone : auto;
    var no = o.invoiceNo || "[invoice number]";
    var amt = formatMoney(o.amountMinor, o.currency);
    var due = longDate(o.due);
    var sign = (o.sender || "").trim() || "[Your name]";
    var hi = (o.client || "").trim() ? "Hi " + o.client.trim() + "," : "Hi,";
    var ref = "invoice " + no + " for " + amt;
    var promiseLine = missed
      ? "When we last spoke you expected payment by " + longDate(o.promise) + ", but I haven't received it yet.\n\n"
      : "";
    var subject, body;
    if (tone === "friendly") {
      var status;
      if (d > 0) { subject = "Quick reminder: invoice " + no + " (" + amt + ") was due " + due; status = ref + " was due on " + due; }
      else if (d === 0) { subject = "Invoice " + no + " (" + amt + ") is due today"; status = ref + " is due today"; }
      else { subject = "Heads up: invoice " + no + " (" + amt + ") is due " + due; status = ref + " is due on " + due; }
      body = hi + "\n\n" +
        "I hope all is well. Just a quick note that " + status + ".\n\n" +
        promiseLine +
        "If payment is already on its way, thank you, and please ignore this. " +
        "If you need another copy of the invoice or anything is unclear, just reply here.\n\n" +
        "Thanks,\n" + sign;
    } else if (tone === "firm") {
      subject = "Invoice " + no + " (" + amt + ") is " + d + " days overdue";
      body = hi + "\n\n" +
        "I'm following up on " + ref + ", which was due on " + due + " and is now " + d + " days overdue.\n\n" +
        promiseLine +
        "Could you confirm by " + longDate(addDays(o.today, 5)) + " when payment will be made? " +
        "If there is a problem with the invoice, let me know and we can sort it out.\n\n" +
        "Thank you,\n" + sign;
    } else {
      subject = "Final notice: invoice " + no + " (" + amt + "), " + d + " days overdue";
      body = hi + "\n\n" +
        "This is my final reminder about " + ref + ", due on " + due + " and now " + d + " days overdue. " +
        "I have followed up " + sent + " time" + (sent !== 1 ? "s" : "") + " so far.\n\n" +
        promiseLine +
        "Please arrange payment by " + longDate(addDays(o.today, 7)) + ". If I don't hear from you by then, " +
        "I will pause any further work and look at other ways to recover the balance.\n\n" +
        "If something is holding this up, reply and we can agree a payment plan.\n\n" +
        "Regards,\n" + sign;
    }
    if (o.credit) body += "\n\nDrafted with Late Pay Desk (free): latepaydesk.vibe-research.net";
    var snoozed = !!(o.promise && !missed);
    return {
      tone: tone, autoTone: auto, overridden: tone !== auto,
      reason: toneReason(d, sent, missed, o.promise),
      daysOverdue: d, promiseMissed: missed, snoozed: snoozed,
      subject: subject, body: body,
    };
  }

  // ---------------------------------------------------------------- schedule

  /* The dates the CLI's ladder lands on when nobody pays: a courtesy note
   * before the due date, then friendly, firm and final 7 days apart
   * (core.COOLDOWN_DAYS), then the pay-by date the final notice sets. */
  function followUpSchedule(invoiceDate, termsDays) {
    var terms = Math.max(0, Math.floor(termsDays));
    var due = addDays(invoiceDate, terms);
    var steps = [];
    if (terms >= 7) {
      steps.push({ key: "heads-up", tone: "friendly", date: addDays(due, -3),
        title: "Optional heads-up: invoice due in 3 days",
        what: "A short friendly note that the invoice is due soon. Skip it for clients who always pay on time." });
    }
    steps.push({ key: "due", tone: null, date: due, title: "Invoice due today",
      what: "Check whether the payment has arrived." });
    steps.push({ key: "friendly", tone: "friendly", date: addDays(due, 1),
      title: "Friendly reminder (1 day overdue)",
      what: "Assume it slipped. Give the facts and an easy way to pay." });
    steps.push({ key: "firm", tone: "firm", date: addDays(due, 1 + COOLDOWN_DAYS),
      title: "Firm reminder (" + (1 + COOLDOWN_DAYS) + " days overdue)",
      what: "Say how late it is and ask them to confirm a payment date within 5 days." });
    steps.push({ key: "final", tone: "final", date: addDays(due, 1 + 2 * COOLDOWN_DAYS),
      title: "Final notice (" + (1 + 2 * COOLDOWN_DAYS) + " days overdue)",
      what: "Set a pay-by date 7 days out and say what you will do next." });
    steps.push({ key: "pay-by", tone: null, date: addDays(due, 1 + 3 * COOLDOWN_DAYS),
      title: "Pay-by date from the final notice",
      what: "If it is still unpaid, decide your next step: a phone call, pausing work, or formal recovery." });
    return { due: due, steps: steps };
  }

  function icsEscape(s) {
    return String(s).replace(/\\/g, "\\\\").replace(/;/g, "\\;").replace(/,/g, "\\,").replace(/\r?\n/g, "\\n");
  }

  // Fold lines longer than 75 octets (RFC 5545 3.1), without splitting a UTF-8 character.
  function icsFold(line) {
    var out = [], cur = "", bytes = 0, limit = 75;
    for (var i = 0; i < line.length; i++) {
      var ch = line[i];
      var code = line.charCodeAt(i);
      if (code >= 0xd800 && code <= 0xdbff && i + 1 < line.length) { ch += line[++i]; }
      var b = utf8Len(ch);
      if (bytes + b > limit) { out.push(cur); cur = " "; bytes = 1; limit = 75; }
      cur += ch; bytes += b;
    }
    out.push(cur);
    return out.join("\r\n");
  }

  function utf8Len(ch) {
    var c = ch.codePointAt(0);
    return c < 0x80 ? 1 : c < 0x800 ? 2 : c < 0x10000 ? 3 : 4;
  }

  function compact(dt) { return iso(dt).replace(/-/g, ""); }

  /* label: optional invoice number or client, used in titles.
   * stamp: a Date for DTSTAMP (pass one in tests). */
  function scheduleIcs(sched, label, stamp) {
    var st = stamp || new Date();
    var dtstamp = st.getUTCFullYear() + pad(st.getUTCMonth() + 1, 2) + pad(st.getUTCDate(), 2) + "T" +
      pad(st.getUTCHours(), 2) + pad(st.getUTCMinutes(), 2) + pad(st.getUTCSeconds(), 2) + "Z";
    var tag = String(label || "").replace(/[\r\n]+/g, " ").trim();
    var uidTag = (tag.replace(/[^A-Za-z0-9-]+/g, "-").replace(/^-+|-+$/g, "").slice(0, 40) || "invoice");
    var lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Late Pay Desk//Follow-up schedule//EN",
      "CALSCALE:GREGORIAN", "METHOD:PUBLISH"];
    sched.steps.forEach(function (s) {
      lines.push("BEGIN:VEVENT");
      lines.push("UID:" + compact(sched.due) + "-" + s.key + "-" + uidTag + "@latepaydesk.vibe-research.net");
      lines.push("DTSTAMP:" + dtstamp);
      lines.push("DTSTART;VALUE=DATE:" + compact(s.date));
      lines.push("DTEND;VALUE=DATE:" + compact(addDays(s.date, 1)));
      lines.push("SUMMARY:" + icsEscape(s.title + (tag ? ": " + tag : "")));
      lines.push("DESCRIPTION:" + icsEscape(s.what + "\nInvoice due " + longDate(sched.due) + "."));
      lines.push("TRANSP:TRANSPARENT");
      lines.push("END:VEVENT");
    });
    lines.push("END:VCALENDAR");
    return lines.map(icsFold).join("\r\n") + "\r\n";
  }

  // ---------------------------------------------------------------- ref

  // A ?ref= value worth passing on: letters, digits and dashes, at most 40.
  function cleanRef(s) { return typeof s === "string" && REF_RE.test(s) ? s : null; }

  var api = {
    TONES: TONES, COOLDOWN_DAYS: COOLDOWN_DAYS,
    parseDate: parseDate, iso: iso, addDays: addDays, daysBetween: daysBetween,
    localToday: localToday, longDate: longDate,
    exponent: exponent, normCurrency: normCurrency, parseAmount: parseAmount, formatMoney: formatMoney,
    lateFee: lateFee, feeSentence: feeSentence,
    ageRung: ageRung, suggestTone: suggestTone, draftReminder: draftReminder,
    followUpSchedule: followUpSchedule, scheduleIcs: scheduleIcs, icsFold: icsFold,
    cleanRef: cleanRef,
  };
  if (typeof module === "object" && module.exports) module.exports = api;
  else root.LPDTools = api;
})(typeof self !== "undefined" ? self : this);
