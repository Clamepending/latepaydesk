/* Home page: a working reminder in the first screen. Uses LPDTools (tools.js).
 * Everything is worked out in this tab; nothing typed here is sent or saved. */
(function () {
  "use strict";
  var T = window.LPDTools, form = document.getElementById("hero-form");
  if (!T || !form) return;
  var $ = function (id) { return document.getElementById(id); };
  var last = null;

  function draft() {
    var amount = T.parseAmount($("hero-amount").value.trim(), "USD") || 120000;
    var today = T.localToday();
    var due = T.parseDate($("hero-due").value) || T.addDays(today, -14);
    last = T.draftReminder({
      client: $("hero-client").value, sender: "", invoiceNo: "", amountMinor: amount, currency: "USD",
      due: due, today: today, promise: null,
      remindersSent: Number($("hero-sent").value) || 0, tone: "auto", credit: false,
    });
    $("hero-tone").textContent = last.tone;
    $("hero-subject").textContent = last.subject;
    $("hero-body").textContent = last.body;
    $("hero-mail").href = T.mailtoLink("", last.subject, last.body);
  }

  // The buttons fill in a due date; the date field is what the email uses, so it can be corrected.
  function setDue() {
    var c = form.querySelector("input[name=late]:checked");
    if (c) $("hero-due").value = T.iso(T.addDays(T.localToday(), -Number(c.value)));
  }
  form.addEventListener("input", function (e) {
    if (e.target.name === "late") setDue();
    if (e.target.id === "hero-due") form.querySelectorAll("input[name=late]").forEach(function (r) { r.checked = false; });
    draft();
  });
  form.addEventListener("submit", function (e) { e.preventDefault(); draft(); });
  $("hero-copy").addEventListener("click", function () {
    var b = this, label = "Copy this email";
    var next = function () { $("hero-next").hidden = false; };
    var ok = function () { b.textContent = "Copied"; next(); setTimeout(function () { b.textContent = label; }, 1800); };
    var no = function () { b.textContent = "Select the text to copy"; next(); };
    if (navigator.clipboard) navigator.clipboard.writeText("Subject: " + last.subject + "\n\n" + last.body).then(ok, no); else no();
  });
  $("hero-mail").addEventListener("click", function () { $("hero-next").hidden = false; });
  setDue();
  draft();
  form.hidden = false; $("hero-email").hidden = false;
})();
