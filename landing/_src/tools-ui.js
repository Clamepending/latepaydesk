/* Late Pay Desk free tools: page wiring. Uses LPDTools from tools.js.
 * Everything runs in this browser tab. No network requests from here, no cookies,
 * no storage. The only thing read from the URL is an optional ?ref= tag,
 * which is passed on to the waitlist link. (visit.js separately counts arrivals.) */
(function () {
  "use strict";
  var T = window.LPDTools;
  if (!T) return;
  document.documentElement.classList.add("js");

  function $(id) { return document.getElementById(id); }
  function val(id) { var el = $(id); return el ? el.value.trim() : ""; }

  // Pass an incoming ?ref= (for example ref=newsletter) on to the waitlist link.
  var ref = null;
  try { ref = T.cleanRef(new URLSearchParams(location.search).get("ref")); } catch (e) {}
  if (ref) {
    document.querySelectorAll("a[data-waitlist]").forEach(function (a) {
      a.href = "/?ref=" + encodeURIComponent(ref) + "#waitlist";
    });
  }

  // Default every "today" field to the user's local date.
  var todayIso = T.iso(T.localToday());
  document.querySelectorAll("input[data-today]").forEach(function (el) { if (!el.value) el.value = todayIso; });

  function showError(box, msg) {
    box.hidden = false;
    box.innerHTML = "";
    var p = document.createElement("p");
    p.className = "tool-error";
    p.textContent = msg;
    box.appendChild(p);
  }

  function setText(id, text) { var el = $(id); if (el) el.textContent = text; }

  function copyButton(btn, getText) {
    var label = btn.textContent;
    btn.addEventListener("click", function () {
      var done = function () { btn.textContent = "Copied"; setTimeout(function () { btn.textContent = label; }, 1600); };
      if (navigator.clipboard) navigator.clipboard.writeText(getText()).then(done, function () { btn.textContent = "Select the text to copy"; });
      else btn.textContent = "Select the text to copy";
    });
  }

  function reveal(out) {
    out.hidden = false;
    var h = out.querySelector("h2");
    if (h) { h.setAttribute("tabindex", "-1"); h.focus({ preventScroll: false }); }
  }

  // ------------------------------------------------------------ late fee calculator
  var feeForm = $("fee-form");
  if (feeForm) {
    var feeOut = $("fee-result"), feeErr = $("fee-error");
    feeForm.addEventListener("submit", function (e) {
      e.preventDefault();
      feeErr.hidden = true;
      var cur = T.normCurrency(val("fee-currency")) || "USD";
      var amount = T.parseAmount(val("fee-amount"), cur);
      var due = T.parseDate(val("fee-due"));
      var today = T.parseDate(val("fee-today"));
      var flatRaw = val("fee-flat"), pctRaw = val("fee-pct"), graceRaw = val("fee-grace");
      var flat = flatRaw ? T.parseAmount(flatRaw, cur) : 0;
      var pct = pctRaw ? Number(pctRaw) : 0;
      var grace = graceRaw ? Number(graceRaw) : 0;
      if (!amount) return showError(feeErr, "Enter the invoice amount, for example 1850 or 1,850.00.");
      if (!due) return showError(feeErr, "Enter the due date.");
      if (!today) return showError(feeErr, "Enter today's date.");
      if (flat === null) return showError(feeErr, "The flat fee should be a plain amount, for example 25.");
      if (!isFinite(pct) || pct < 0 || pct > 100) return showError(feeErr, "The monthly rate should be a percentage between 0 and 100, for example 1.5.");
      if (!isFinite(grace) || grace < 0 || grace > 365 || Math.floor(grace) !== grace) return showError(feeErr, "The grace period should be a whole number of days.");
      if (!flat && !pct) return showError(feeErr, "Enter the late fee your contract sets: a flat amount, a monthly percentage, or both.");
      var o = { amountMinor: amount, currency: cur, due: due, today: today, flatMinor: flat, pctPerMonth: pct,
        graceDays: grace, method: $("fee-method").value, invoiceNo: val("fee-invoice") };
      var r = T.lateFee(o);
      setText("fee-days", r.daysOverdue > 0 ? String(r.daysOverdue) : r.daysOverdue === 0 ? "0 (due today)" : "0 (due in " + -r.daysOverdue + " days)");
      setText("fee-amount-out", T.formatMoney(r.feeMinor, cur));
      setText("fee-total", T.formatMoney(r.totalMinor, cur));
      var parts = [];
      if (r.daysOverdue > 0 && grace) parts.push(Math.min(grace, r.daysOverdue) + " grace day" + (grace === 1 ? "" : "s") + " not charged");
      if (r.flatMinor) parts.push("flat fee " + T.formatMoney(r.flatMinor, cur));
      if (pct) parts.push(o.method === "months"
        ? "interest " + T.formatMoney(r.pctMinor, cur) + " (" + r.fullMonths + " full 30-day period" + (r.fullMonths === 1 ? "" : "s") + ")"
        : "interest " + T.formatMoney(r.pctMinor, cur) + " (" + r.chargeDays + " day" + (r.chargeDays === 1 ? "" : "s") + ")");
      setText("fee-breakdown", parts.join("; ") || "No fee yet.");
      $("fee-sentence").value = T.feeSentence(o, r);
      reveal(feeOut);
    });
    copyButton($("fee-copy"), function () { return $("fee-sentence").value; });
  }

  // ------------------------------------------------------------ reminder generator
  var remForm = $("rem-form");
  if (remForm) {
    var remOut = $("rem-result"), remErr = $("rem-error");
    var last = null;
    var build = function () {
      remErr.hidden = true;
      var curSel = val("rem-currency");
      var cur = curSel === "other" ? T.normCurrency(val("rem-currency-other")) : curSel;
      if (!cur) { showError(remErr, "Enter a 3-letter currency code, for example CAD."); return null; }
      var amount = T.parseAmount(val("rem-amount"), cur);
      var due = T.parseDate(val("rem-due"));
      var today = T.parseDate(val("rem-today"));
      var promiseRaw = val("rem-promise");
      var promise = promiseRaw ? T.parseDate(promiseRaw) : null;
      if (!amount) { showError(remErr, "Enter the amount owed, for example 1850 or 1,850.00."); return null; }
      if (!due) { showError(remErr, "Enter the due date."); return null; }
      if (!today) { showError(remErr, "Enter the date you will send it."); return null; }
      if (promiseRaw && !promise) { showError(remErr, "The promised date is not a valid date."); return null; }
      return T.draftReminder({
        client: val("rem-client"), sender: val("rem-sender"), invoiceNo: val("rem-invoice"),
        amountMinor: amount, currency: cur, due: due, today: today, promise: promise,
        remindersSent: Number(val("rem-sent")) || 0, tone: val("rem-tone"), credit: $("rem-credit").checked,
      });
    };
    var render = function (focus) {
      var d = build();
      if (!d) return;
      last = d;
      var tag = $("rem-tone-tag");
      tag.textContent = d.tone;
      tag.className = "tone tone-" + d.tone;
      setText("rem-why", d.overridden
        ? "You chose " + d.tone + ". The ladder suggests " + d.autoTone + " (" + d.reason + ")."
        : "Picked from the ladder: " + d.reason + ".");
      var note = $("rem-note");
      if (d.snoozed) {
        note.hidden = false;
        note.textContent = "They promised to pay by a date that has not passed yet. The CLI would wait until the day after it before chasing.";
      } else if (d.daysOverdue < 0) {
        note.hidden = false;
        note.textContent = "This invoice is not due yet, so this is a heads-up rather than a reminder.";
      } else { note.hidden = true; }
      setText("rem-subject", d.subject);
      setText("rem-body", d.body);
      if (focus) reveal(remOut); else remOut.hidden = false;
    };
    remForm.addEventListener("submit", function (e) { e.preventDefault(); render(true); });
    // Re-draft in place when the tone or the credit line changes after a first draft.
    ["rem-tone", "rem-credit"].forEach(function (id) {
      $(id).addEventListener("change", function () { if (last) render(false); });
    });
    var curSel = $("rem-currency"), other = $("rem-other-wrap");
    var syncOther = function () { other.hidden = curSel.value !== "other"; };
    curSel.addEventListener("change", syncOther); syncOther();
    copyButton($("rem-copy"), function () { return last ? "Subject: " + last.subject + "\n\n" + last.body : ""; });
    copyButton($("rem-copy-body"), function () { return last ? last.body : ""; });
  }

  // ------------------------------------------------------------ follow-up schedule
  var schForm = $("sch-form");
  if (schForm) {
    var schOut = $("sch-result"), schErr = $("sch-error");
    var termsSel = $("sch-terms"), customWrap = $("sch-custom-wrap");
    var syncCustom = function () { customWrap.hidden = termsSel.value !== "custom"; };
    termsSel.addEventListener("change", syncCustom); syncCustom();
    var current = null;
    schForm.addEventListener("submit", function (e) {
      e.preventDefault();
      schErr.hidden = true;
      var start = T.parseDate(val("sch-date"));
      if (!start) return showError(schErr, "Enter the invoice date.");
      var terms = termsSel.value === "custom" ? Number(val("sch-custom")) : Number(termsSel.value);
      if (!isFinite(terms) || terms < 0 || terms > 365 || Math.floor(terms) !== terms) {
        return showError(schErr, "Payment terms should be a whole number of days from 0 to 365.");
      }
      var s = T.followUpSchedule(start, terms);
      current = { sched: s, label: val("sch-label") };
      setText("sch-due", T.longDate(s.due));
      var list = $("sch-list");
      list.innerHTML = "";
      s.steps.forEach(function (st) {
        var li = document.createElement("li");
        var when = document.createElement("strong");
        when.textContent = T.longDate(st.date);
        var title = document.createElement("span");
        title.className = "sch-title";
        title.textContent = st.title;
        li.appendChild(when);
        li.appendChild(document.createTextNode(" "));
        li.appendChild(title);
        if (st.tone) {
          var tag = document.createElement("span");
          tag.className = "tone tone-" + st.tone;
          tag.textContent = st.tone;
          li.appendChild(tag);
        }
        var p = document.createElement("p");
        p.textContent = st.what;
        li.appendChild(p);
        list.appendChild(li);
      });
      reveal(schOut);
    });
    $("sch-ics").addEventListener("click", function () {
      if (!current) return;
      var text = T.scheduleIcs(current.sched, current.label);
      var blob = new Blob([text], { type: "text/calendar;charset=utf-8" });
      var url = URL.createObjectURL(blob);
      var a = document.createElement("a");
      a.href = url;
      a.download = "invoice-follow-ups-" + T.iso(current.sched.due) + ".ics";
      document.body.appendChild(a);
      a.click();
      setTimeout(function () { URL.revokeObjectURL(url); a.remove(); }, 1000);
    });
  }

  function download(text, name, type) {
    var blob = new Blob([text], { type: type });
    var url = URL.createObjectURL(blob);
    var a = document.createElement("a");
    a.href = url;
    a.download = name;
    document.body.appendChild(a);
    a.click();
    setTimeout(function () { URL.revokeObjectURL(url); a.remove(); }, 1000);
  }

  function checked(name) {
    return Array.prototype.map.call(document.querySelectorAll("input[name='" + name + "']:checked"),
      function (el) { return el.value; });
  }

  function currencyFrom(selId, otherId) {
    var sel = val(selId);
    return sel === "other" ? T.normCurrency(val(otherId)) : sel;
  }

  function otherToggle(selId, wrapId) {
    var sel = $(selId), wrap = $(wrapId);
    var sync = function () { wrap.hidden = sel.value !== "other"; };
    sel.addEventListener("change", sync); sync();
  }

  // ------------------------------------------------------------ final notice letter
  var finForm = $("fin-form");
  if (finForm) {
    var finOut = $("fin-result"), finErr = $("fin-error");
    var finToday = $("fin-today"), finPayBy = $("fin-payby");
    var payByTouched = false;
    var syncPayBy = function () {
      var t = T.parseDate(finToday.value);
      if (t && !payByTouched) finPayBy.value = T.iso(T.addDays(t, 7));
    };
    syncPayBy();
    finToday.addEventListener("change", syncPayBy);
    finPayBy.addEventListener("change", function () { payByTouched = true; });
    otherToggle("fin-currency", "fin-other-wrap");
    var lastLetter = null;
    finForm.addEventListener("submit", function (e) {
      e.preventDefault();
      finErr.hidden = true;
      var cur = currencyFrom("fin-currency", "fin-currency-other");
      if (!cur) return showError(finErr, "Enter a 3-letter currency code, for example CAD.");
      var amount = T.parseAmount(val("fin-amount"), cur);
      var due = T.parseDate(val("fin-due"));
      var today = T.parseDate(val("fin-today"));
      var payBy = T.parseDate(val("fin-payby"));
      var lastRaw = val("fin-last");
      var last = lastRaw ? T.parseDate(lastRaw) : null;
      if (!amount) return showError(finErr, "Enter the amount owed, for example 1850 or 1,850.00.");
      if (!due) return showError(finErr, "Enter the original due date.");
      if (!today) return showError(finErr, "Enter the date of the letter.");
      if (T.daysBetween(due, today) < 1) return showError(finErr, "A final notice is for an invoice that is already overdue. Check the due date and the letter date.");
      if (!payBy) return showError(finErr, "Enter the final pay-by date.");
      if (lastRaw && !last) return showError(finErr, "The date of your last reminder is not a valid date.");
      var r = T.finalNoticeLetter({
        business: val("fin-business"), client: val("fin-client"), invoices: T.splitInvoices(val("fin-invoices")),
        amountMinor: amount, currency: cur, due: due, today: today, payBy: payBy, lastReminder: last,
        remindersSent: Number(val("fin-sent")) || 0, steps: checked("fin-step"),
        offerPlan: $("fin-plan").checked, howToPay: val("fin-how"),
      });
      lastLetter = r;
      setText("fin-subject", r.subject);
      setText("fin-letter", r.letter);
      var warn = $("fin-warn");
      warn.hidden = !r.warnings.length;
      warn.textContent = r.warnings.join(" ");
      reveal(finOut);
    });
    copyButton($("fin-copy"), function () { return lastLetter ? lastLetter.letter : ""; });
    copyButton($("fin-copy-subject"), function () { return lastLetter ? lastLetter.subject : ""; });
    $("fin-txt").addEventListener("click", function () {
      if (!lastLetter) return;
      download(lastLetter.letter.replace(/\n/g, "\r\n"), "final-payment-notice.txt", "text/plain;charset=utf-8");
    });
  }

  // ------------------------------------------------------------ payment terms
  var trmForm = $("trm-form");
  if (trmForm) {
    var trmOut = $("trm-result"), trmErr = $("trm-error");
    var trmSel = $("trm-net"), trmCustom = $("trm-custom-wrap");
    var syncTrm = function () { trmCustom.hidden = trmSel.value !== "custom"; };
    trmSel.addEventListener("change", syncTrm); syncTrm();
    var lastTerms = null;
    var num = function (id) { var v = val(id); return v ? Number(v.replace(/%$/, "")) : 0; };
    trmForm.addEventListener("submit", function (e) {
      e.preventDefault();
      trmErr.hidden = true;
      var net = trmSel.value === "custom" ? Number(val("trm-custom")) : Number(trmSel.value);
      if (!isFinite(net) || net < 0 || net > 365 || Math.floor(net) !== net) {
        return showError(trmErr, "Payment terms should be a whole number of days from 0 to 365.");
      }
      var cur = val("trm-currency") || "USD";
      var flatRaw = val("trm-flat");
      var flat = flatRaw ? T.parseAmount(flatRaw, cur) : 0;
      if (flat === null) return showError(trmErr, "The flat late fee should be a plain amount, for example 25.");
      var nums = { dep: num("trm-deposit"), pct: num("trm-pct"), disc: num("trm-disc"), days: num("trm-disc-days") };
      for (var k in nums) if (!isFinite(nums[k])) return showError(trmErr, "Use plain numbers for percentages and days, for example 2 or 1.5.");
      var r = T.paymentTerms({
        netDays: net, depositPct: nums.dep, discountPct: nums.disc, discountDays: nums.days,
        lateFlatMinor: flat, latePctPerMonth: nums.pct, currency: cur,
        methods: checked("trm-method"), otherMethods: val("trm-other"),
      });
      if (!r.ok) return showError(trmErr, r.error);
      lastTerms = r;
      setText("trm-block", r.block);
      $("trm-line").value = r.oneLine;
      reveal(trmOut);
    });
    copyButton($("trm-copy"), function () { return lastTerms ? lastTerms.block : ""; });
    copyButton($("trm-copy-line"), function () { return lastTerms ? lastTerms.oneLine : ""; });
  }

  // ------------------------------------------------------------ demand letter
  var dmdForm = $("dmd-form");
  if (dmdForm) {
    var dmdOut = $("dmd-result"), dmdErr = $("dmd-error");
    var dmdToday = $("dmd-today"), dmdDeadline = $("dmd-deadline");
    var deadlineTouched = false;
    var syncDeadline = function () {
      var t = T.parseDate(dmdToday.value);
      if (t && !deadlineTouched) dmdDeadline.value = T.iso(T.addDays(t, T.DEMAND_DEADLINE_DAYS));
    };
    syncDeadline();
    dmdToday.addEventListener("change", syncDeadline);
    dmdDeadline.addEventListener("change", function () { deadlineTouched = true; });
    otherToggle("dmd-currency", "dmd-other-wrap");
    // Show the days overdue as soon as both dates are set.
    var dmdDays = $("dmd-days");
    var syncDays = function () {
      var due = T.parseDate(val("dmd-due")), today = T.parseDate(val("dmd-today"));
      if (!due || !today) { dmdDays.textContent = ""; return; }
      var n = T.daysBetween(due, today);
      dmdDays.textContent = n > 0 ? n + " day" + (n === 1 ? "" : "s") + " overdue on the letter date."
        : "Not overdue on the letter date.";
    };
    $("dmd-due").addEventListener("change", syncDays);
    dmdToday.addEventListener("change", syncDays);
    syncDays();
    var lastDemand = null, lastTo = "";
    dmdForm.addEventListener("submit", function (e) {
      e.preventDefault();
      dmdErr.hidden = true;
      var cur = currencyFrom("dmd-currency", "dmd-currency-other");
      if (!cur) return showError(dmdErr, "Enter a 3-letter currency code, for example CAD.");
      var amount = T.parseAmount(val("dmd-amount"), cur);
      var due = T.parseDate(val("dmd-due"));
      var today = T.parseDate(val("dmd-today"));
      var deadline = T.parseDate(val("dmd-deadline"));
      var fnRaw = val("dmd-final");
      var fn = fnRaw ? T.parseDate(fnRaw) : null;
      if (!amount) return showError(dmdErr, "Enter the amount owed, for example 1850 or 1,850.00.");
      if (!due) return showError(dmdErr, "Enter the original due date.");
      if (!today) return showError(dmdErr, "Enter the date of the letter.");
      if (!deadline) return showError(dmdErr, "Enter the payment deadline.");
      if (fnRaw && !fn) return showError(dmdErr, "The date of your final notice is not a valid date.");
      var flatRaw = val("dmd-flat"), pctRaw = val("dmd-pct").replace(/%$/, "");
      var flat = flatRaw ? T.parseAmount(flatRaw, cur) : 0;
      var pct = pctRaw ? Number(pctRaw) : 0;
      if (flat === null) return showError(dmdErr, "The flat late fee should be a plain amount, for example 25.");
      if (!isFinite(pct) || pct < 0 || pct > 100) return showError(dmdErr, "The monthly rate should be a percentage between 0 and 100, for example 1.5.");
      var r = T.demandLetter({
        sender: val("dmd-sender"), business: val("dmd-business"), client: val("dmd-client"),
        invoiceNo: val("dmd-invoice"), amountMinor: amount, currency: cur, due: due, today: today,
        deadline: deadline, finalNotice: fn,
        fee: (flat || pct) ? { flatMinor: flat, pctPerMonth: pct, method: val("dmd-method") } : null,
        methods: checked("dmd-method-pay"), otherMethods: val("dmd-other-methods"), payDetails: val("dmd-details"),
        step: (checked("dmd-step")[0] || ""),
      });
      if (!r.ok) return showError(dmdErr, r.error);
      lastDemand = r;
      lastTo = val("dmd-email");
      setText("dmd-days-out", String(r.daysOverdue));
      setText("dmd-fee-out", T.formatMoney(r.feeMinor, cur));
      setText("dmd-total-out", T.formatMoney(r.totalMinor, cur));
      setText("dmd-subject", r.subject);
      setText("dmd-letter", r.letter);
      $("dmd-mailto").href = T.mailtoLink(lastTo, r.subject, r.letter);
      var warn = $("dmd-warn");
      warn.hidden = !r.warnings.length;
      warn.textContent = r.warnings.join(" ");
      reveal(dmdOut);
    });
    copyButton($("dmd-copy"), function () { return lastDemand ? lastDemand.letter : ""; });
    copyButton($("dmd-copy-subject"), function () { return lastDemand ? lastDemand.subject : ""; });
    $("dmd-txt").addEventListener("click", function () {
      if (!lastDemand) return;
      download(lastDemand.letter.replace(/\n/g, "\r\n"), "demand-letter-unpaid-invoice.txt", "text/plain;charset=utf-8");
    });
  }

  // ------------------------------------------------------------ share this tool
  // The link is written into the page at build time; this only copies it.
  document.querySelectorAll("[data-share]").forEach(function (box) {
    var input = box.querySelector("input");
    var btn = box.querySelector("button");
    if (btn && input) copyButton(btn, function () { return input.value; });
  });
})();
