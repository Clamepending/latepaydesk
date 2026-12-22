/* "Before I start" client card: pure logic, no DOM, no network.
 *
 * Served at /tools/card.js, used by card-ui.js and by landing/test/card.test.mjs.
 *
 * Two links, both kept entirely in the URL fragment (browsers never send it to a server):
 *   #q=<code>  the question card, freelancer to client: { v, p?, n? }
 *   #a=<code>  the answers, client to freelancer: { v, p?, n?, po, in, d, s, w }
 * <code> is compact JSON, base64url encoded. Decoding is strict: length cap, exact version,
 * known keys, known answer codes, clean text, and the decoded card must encode back to the
 * same characters. Anything else is refused, never repaired.
 */
(function (root) {
  "use strict";

  var T = typeof module === "object" && module.exports ? require("./tools.js") : root.LPDTools;

  var VERSION = 1;
  var MAX_CODE = 1000;   // longest #q= or #a= value accepted, in characters
  var MAX_PASTE = 6000;  // longest pasted reply accepted
  var NAME_MAX = 40, PROJECT_MAX = 60, EMAIL_MAX = 100;
  var PAGE = "/tools/before-i-start/";
  var UNSURE = "ns", UNSURE_LABEL = "Not sure yet";

  // The five questions. label is the line used in the text reply. Each option: [code, wording].
  // The inbox question ("in") takes an email address or UNSURE instead of options.
  var QUESTIONS = [
    { key: "po", ask: "Do you need a PO number on invoices?", label: "PO number on invoices",
      options: [["y", "Yes"], ["n", "No"], ["dep", "It depends on the job"], [UNSURE, UNSURE_LABEL]] },
    { key: "in", ask: "Which inbox takes invoices?", label: "Send invoices to" },
    { key: "d", ask: "What day do you usually run payments?", label: "Usual payment day",
      options: [["mon", "Monday"], ["tue", "Tuesday"], ["wed", "Wednesday"], ["thu", "Thursday"], ["fri", "Friday"],
        ["d1", "1st of the month"], ["d15", "15th of the month"], ["mid-end", "15th and last day"],
        ["eom", "Last day of the month"], ["var", "No fixed day"], [UNSURE, UNSURE_LABEL]] },
    { key: "s", ask: "When does the payment clock start?", label: "Payment clock starts",
      options: [["inv", "Invoice date"], ["rec", "Day the invoice is received"],
        ["app", "Day the invoice is approved"], [UNSURE, UNSURE_LABEL]] },
    { key: "w", ask: "Who approves invoices?", label: "Who approves invoices", hint: "A role, not a person's name.",
      options: [["lead", "Project lead"], ["head", "Department head"], ["fin", "Finance or accounts"],
        ["own", "Owner or founder"], ["proc", "Procurement"], [UNSURE, UNSURE_LABEL]] },
  ];

  // Must match CARD_EVENTS in worker/src/card.js (a test checks). "" means the event has no method.
  var EVENTS = {
    card_create: ["copy", "mail", "native"],
    card_open: [""],
    card_answer: ["text", "link"],
    card_checklist: [""],
  };

  function has(o, k) { return Object.prototype.hasOwnProperty.call(o, k); }

  // ---------------------------------------------------------------- text

  // One plain line: no control, zero-width or text-direction characters, no angle brackets, no broken
  // surrogates, single spaces, capped by whole characters.
  function cleanText(v, max) {
    if (typeof v !== "string") return "";
    var s = v.slice(0, 2000).normalize("NFC")
      .replace(/[\u0000-\u001f\u007f-\u009f\u2028\u2029]/g, " ")
      .replace(/[<>\u00ad\u061c\u200b-\u200f\u202a-\u202e\u2060-\u206f\ufeff]/g, "")
      .replace(/[\ud800-\udfff]/gu, "")
      .replace(/\s+/g, " ").trim();
    return Array.from(s).slice(0, max).join("").trim();
  }

  // A plain email address, or "" if it is not one.
  function cleanEmail(v) {
    var s = typeof v === "string" ? v.trim() : "";
    if (s.length > EMAIL_MAX || s.indexOf("..") >= 0) return "";
    return /^[A-Za-z0-9_+][A-Za-z0-9._%+'&\/=-]{0,63}@(?:[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?\.)+[A-Za-z]{2,24}$/.test(s) ? s : "";
  }

  function optionLabel(q, code) {
    for (var i = 0; i < q.options.length; i++) if (q.options[i][0] === code) return q.options[i][1];
    return null;
  }

  function question(key) { return QUESTIONS.filter(function (q) { return q.key === key; })[0]; }

  // ---------------------------------------------------------------- links

  function toCode(o) {
    var bin = "";
    new TextEncoder().encode(JSON.stringify(o)).forEach(function (b) { bin += String.fromCharCode(b); });
    return btoa(bin).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
  }

  function fromCode(code) {
    if (typeof code !== "string" || !code || code.length > MAX_CODE || !/^[A-Za-z0-9_-]+$/.test(code)) return null;
    try {
      var bin = atob(code.replace(/-/g, "+").replace(/_/g, "/") + "===".slice((code.length + 3) % 4));
      var bytes = Uint8Array.from(bin, function (c) { return c.charCodeAt(0); });
      var o = JSON.parse(new TextDecoder("utf-8", { fatal: true, ignoreBOM: true }).decode(bytes));
      return o && typeof o === "object" && !Array.isArray(o) ? o : null;
    } catch (e) { return null; }
  }

  function wireAsk(c) {
    var o = { v: VERSION };
    var p = cleanText(c && c.project, PROJECT_MAX), n = cleanText(c && c.name, NAME_MAX);
    if (p) o.p = p;
    if (n) o.n = n;
    return o;
  }

  function encodeAsk(c) { return toCode(wireAsk(c)); }

  // Answers -> code. Anything unanswered or unknown is written as "not sure yet".
  function encodeAnswers(a) {
    var o = wireAsk(a);
    QUESTIONS.forEach(function (q) {
      var v = a[q.key];
      o[q.key] = q.options ? (typeof v === "string" && optionLabel(q, v) ? v : UNSURE) : (cleanEmail(v) || UNSURE);
    });
    return toCode(o);
  }

  function decode(code, withAnswers) {
    var o = fromCode(code);
    if (!o || o.v !== VERSION) return null;
    var allowed = ["v", "p", "n"].concat(withAnswers ? QUESTIONS.map(function (q) { return q.key; }) : []);
    if (Object.keys(o).some(function (k) { return allowed.indexOf(k) < 0; })) return null;
    var out = { project: "", name: "" };
    if (has(o, "p")) { if (typeof o.p !== "string") return null; out.project = o.p; }
    if (has(o, "n")) { if (typeof o.n !== "string") return null; out.name = o.n; }
    if (withAnswers) {
      for (var i = 0; i < QUESTIONS.length; i++) {
        var q = QUESTIONS[i], v = has(o, q.key) ? o[q.key] : null;
        if (typeof v !== "string") return null;
        if (q.options ? !optionLabel(q, v) : v !== UNSURE && !cleanEmail(v)) return null;
        out[q.key] = v;
      }
    }
    // Only a card this page could have made encodes back to the same characters.
    return (withAnswers ? encodeAnswers(out) : encodeAsk(out)) === code ? out : null;
  }

  function decodeAsk(code) { return decode(code, false); }
  function decodeAnswers(code) { return decode(code, true); }

  // Location hash -> { mode: "create" | "ask" | "answers" | "bad", card }.
  function readHash(hash) {
    var m = /^#([qa])=([\s\S]*)$/.exec(String(hash || ""));
    if (!m) return { mode: "create", card: null };
    var card = m[1] === "q" ? decodeAsk(m[2]) : decodeAnswers(m[2]);
    return card ? { mode: m[1] === "q" ? "ask" : "answers", card: card } : { mode: "bad", card: null };
  }

  function askUrl(origin, c) { return origin + PAGE + "?ref=card-ask#q=" + encodeAsk(c); }
  function answerUrl(origin, a) { return origin + PAGE + "?ref=card-reply#a=" + encodeAnswers(a); }

  // ---------------------------------------------------------------- messages

  // "for Alex Rivera, Website refresh"
  function forWhom(c) {
    var bits = [c.name, c.project].filter(Boolean);
    return bits.length ? "for " + bits.join(", ") : "";
  }

  function shareText(c) {
    return "Hi,\n\nBefore I start" + (c.project ? " on " + c.project : "") + ", here is a quick invoice check for " +
      "whoever handles invoices on your side. It is five taps, and it helps me send the invoice to the right place with the right details.";
  }

  function askMail(c, url) {
    return T.mailtoLink("", "A quick invoice check before the work starts" + (c.project ? ": " + c.project : ""),
      shareText(c) + "\n\n" + url + "\n\nThank you" + (c.name ? ",\n" + c.name : "!"));
  }

  function answerLabel(a, q) {
    if (q.options) return optionLabel(q, a[q.key]) || UNSURE_LABEL;
    return cleanEmail(a[q.key]) || UNSURE_LABEL;
  }

  function answersText(origin, a) {
    var who = forWhom(a);
    return ["Invoice answers" + (who ? " " + who : "")].concat(QUESTIONS.map(function (q, i) {
      return (i + 1) + ". " + q.label + ": " + answerLabel(a, q);
    })).concat(["", "Paste this at " + origin + PAGE + "?ref=card-reply to turn it into an invoice checklist."]).join("\n");
  }

  // Reads a pasted reply: the text above (also inside a quoted email), or a reply link.
  // Returns { card } or { error }.
  function parseReply(raw) {
    var s = String(raw == null ? "" : raw);
    if (!s.trim()) return { error: "Paste the client's reply first." };
    if (s.length > MAX_PASTE) return { error: "That is too long. Paste only the answers, or the reply link." };
    var m = /#a=([^\s<>")\]]+)/.exec(s);
    if (m) {
      var card = decodeAnswers(m[1]);
      return card ? { card: card } : { error: "That reply link is damaged or incomplete. Ask your client to copy it again." };
    }
    if (/#q=/.test(s)) return { error: "That is the link with the questions. Paste the reply your client sent back." };
    var lines = s.split(/\r\n?|\n/).map(function (l) { return l.replace(/^[\s>*|]+/, "").replace(/\s+/g, " ").trim(); });
    var out = { project: "", name: "" };
    for (var i = 0; i < QUESTIONS.length; i++) {
      var q = QUESTIONS[i], found = null;
      for (var j = 0; j < lines.length && found === null; j++) {
        var line = lines[j].replace(/^\d\.\s*/, "");
        if (line.toLowerCase().indexOf(q.label.toLowerCase() + ":") === 0) found = line.slice(q.label.length + 1).trim();
      }
      if (found === null) return { error: 'The line "' + q.label + '" is missing. Paste all five answers.' };
      var code = null;
      if (found.toLowerCase() === UNSURE_LABEL.toLowerCase()) code = UNSURE;
      else if (q.options) {
        q.options.forEach(function (o) { if (o[1].toLowerCase() === found.toLowerCase()) code = o[0]; });
      } else code = cleanEmail(found.split(/[\s<]/)[0]) || null; // mail apps may add <mailto:...>
      if (!code) return { error: 'We could not read the answer on the line "' + q.label + '". It has to match one of the card\'s choices.' };
      out[q.key] = code;
    }
    return { card: out };
  }

  // ---------------------------------------------------------------- checklist

  function weekday(dt) { return new Date(Date.UTC(dt.y, dt.m - 1, dt.d)).getUTCDay(); }
  var DAY_NAMES = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"];
  function dayDate(dt) { return DAY_NAMES[weekday(dt)] + ", " + T.longDate(dt); }

  function isRunDay(code, dt) {
    var wd = ["", "mon", "tue", "wed", "thu", "fri"].indexOf(code);
    if (wd > 0) return weekday(dt) === wd;
    var last = T.addDays(dt, 1).d === 1;
    if (code === "d1") return dt.d === 1;
    if (code === "d15") return dt.d === 15;
    if (code === "eom") return last;
    return code === "mid-end" && (dt.d === 15 || last);
  }

  // The first usual payment day on or after dt, or null when there is no fixed day.
  function nextRun(code, dt) {
    for (var i = 0; i < 32; i++) { var x = T.addDays(dt, i); if (isRunDay(code, x)) return x; }
    return null;
  }

  var RUN_TEXT = { mon: "on Mondays", tue: "on Tuesdays", wed: "on Wednesdays", thu: "on Thursdays", fri: "on Fridays",
    d1: "on the 1st of the month", d15: "on the 15th of the month", "mid-end": "on the 15th and the last day of the month",
    eom: "on the last day of the month" };
  var WHO_TEXT = { lead: "the project lead", head: "the department head", fin: "finance or accounts",
    own: "the owner or founder", proc: "procurement" };

  /* card: decoded answers. o: { invoiceDate, termsDays, clockDate } (date objects; clockDate is the day the
   * invoice is received or approved, or null). Returns { ok, items: [{ title, text }], ask: [..], text } or { ok: false, error }. */
  function checklist(card, o) {
    var inv = o.invoiceDate, days = o.termsDays, start = card.s;
    if (!inv) return { ok: false, error: "Enter the invoice date." };
    if (!Number.isInteger(days) || days < 0 || days > 365) return { ok: false, error: "Payment terms should be a whole number of days from 0 to 365." };
    var needsClock = start === "rec" || start === "app";
    var clock = needsClock ? o.clockDate : null;
    if (clock && T.daysBetween(inv, clock) < 0) {
      return { ok: false, error: "The day the invoice is " + (start === "rec" ? "received" : "approved") + " cannot be before the invoice date." };
    }
    var items = [], ask = [];
    var add = function (title, text) { items.push({ title: title, text: text }); };

    if (card.po === "y") add("PO number", "Put the client's PO number on the invoice. Ask for the number before you send it if you do not have it yet.");
    else if (card.po === "n") add("PO number", "Not needed, according to the client.");
    else add("PO number", card.po === "dep" ? "It depends on the job. Check whether this one needs a PO before you send the invoice." : "Not known yet. Check before you send the invoice.");
    if (card.po === "y") ask.push("What is the PO number for this job?");
    else if (card.po !== "n") ask.push("Does this job need a PO number, and if so, what is it?");

    var email = cleanEmail(card["in"]);
    add("Send it to", email || "Not known yet. Ask before you send the invoice.");
    if (!email) ask.push("Which email address should invoices go to?");

    var dueFrom = clock || inv;
    var due = T.addDays(dueFrom, days);
    var span = days === 0 ? "due on receipt" : days + (days === 1 ? " day" : " days") + " from the ";
    var from = days === 0 ? "" : { inv: "invoice date", rec: "day it is received", app: "day it is approved" }[start] || "invoice date";
    var dueText;
    if (needsClock && !clock) {
      dueText = "No earlier than " + dayDate(due) + ". The client counts from the day the invoice is " +
        (start === "rec" ? "received" : "approved") + ", so add that date above to get the exact day.";
    } else {
      dueText = dayDate(due) + " (" + span + from + ").";
      if (start === UNSURE) dueText += " The client was not sure when the clock starts, so this counts from the invoice date. It could be later.";
      else dueText += " Write the date itself on the invoice, not only the number of days.";
    }
    add("Due date", dueText);
    if (start === UNSURE) ask.push("Do payment terms count from the invoice date, the day you receive it, or the day it is approved?");
    if (start === "app") ask.push("How long does approval usually take?");

    var run = nextRun(card.d, due);
    if (run) {
      add("Payment day and cutoff", "The client usually runs payments " + RUN_TEXT[card.d] + ". The first one on or after " +
        (needsClock && !clock ? "that earliest date" : "the due date") + " is " + dayDate(run) +
        ". Invoices often have to be in and approved some time before the run, so send yours early and ask for the cutoff.");
      ask.push("How long before a payment run does an invoice need to be in and approved?");
    } else if (card.d === "var") {
      add("Payment day and cutoff", "No fixed payment day. Send the invoice as soon as the work allows, and ask if there is a cutoff.");
      ask.push("Is there a cutoff for getting an invoice into the next payment?");
    } else {
      add("Payment day and cutoff", "Not known yet. Ask for the usual payment day and how early an invoice has to be in to make it.");
      ask.push("What day do you usually run payments, and what is the cutoff for invoices?");
    }

    if (WHO_TEXT[card.w]) add("Who to nudge", "If it goes quiet, first ask " + WHO_TEXT[card.w] + " whether the invoice has been approved.");
    else { add("Who to nudge", "Not known yet. Until you know who approves invoices, ask your usual contact."); ask.push("Who approves invoices on your side (the role is enough)?"); }

    var who = forWhom(card);
    var text = "Invoice checklist" + (card.project ? ": " + card.project : "") + "\n\n" +
      items.map(function (x) { return "[ ] " + x.title + ": " + x.text; }).join("\n") +
      "\n\nStill worth asking:\n" + ask.map(function (x) { return "- " + x; }).join("\n") + "\n";
    return { ok: true, items: items, ask: ask, due: due, run: run, exact: !(needsClock && !clock) && start !== UNSURE, who: who, text: text };
  }

  var api = {
    VERSION: VERSION, MAX_CODE: MAX_CODE, MAX_PASTE: MAX_PASTE, NAME_MAX: NAME_MAX, PROJECT_MAX: PROJECT_MAX, EMAIL_MAX: EMAIL_MAX,
    PAGE: PAGE, UNSURE: UNSURE, QUESTIONS: QUESTIONS, EVENTS: EVENTS,
    cleanText: cleanText, cleanEmail: cleanEmail, question: question,
    encodeAsk: encodeAsk, decodeAsk: decodeAsk, encodeAnswers: encodeAnswers, decodeAnswers: decodeAnswers, readHash: readHash,
    askUrl: askUrl, answerUrl: answerUrl, forWhom: forWhom, shareText: shareText, askMail: askMail, answersText: answersText,
    parseReply: parseReply, nextRun: nextRun, checklist: checklist,
  };
  if (typeof module === "object" && module.exports) module.exports = api;
  else root.LPDCard = api;
})(typeof window !== "undefined" ? window : this);
