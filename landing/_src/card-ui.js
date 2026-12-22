/* "Before I start" client card: page wiring. Uses LPDTools (tools.js) and LPDCard (card.js).
 * Everything from a link or a form is shown with textContent or value, never as HTML.
 * The only network request from here is an anonymous count to /api/event: { name } or
 * { name, method }. Nothing typed, picked or carried in a link is sent. No cookies, no storage. */
(function () {
  "use strict";
  var T = window.LPDTools, C = window.LPDCard;
  if (!T || !C || !document.getElementById("card")) return;

  function $(id) { return document.getElementById(id); }
  var root = document.documentElement;
  var origin = location.origin;
  var ask = null, answers = null, askLink = "", sent = {};

  // ---------------------------------------------------------------- counts

  // Same rules as visit.js: no automated browsers. Each link or set of answers counts once per page load,
  // under the first button used for it.
  function count(name, method, key) {
    if (navigator.webdriver) return;
    var k = name + "|" + key;
    if (sent[k]) return;
    sent[k] = true;
    try {
      fetch("/api/event", { method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify(method ? { name: name, method: method } : { name: name }), keepalive: true }).catch(function () {});
    } catch (e) {}
  }

  function reloaded() {
    var nav = performance.getEntriesByType && performance.getEntriesByType("navigation")[0];
    return Boolean(nav && nav.type !== "navigate");
  }

  // ---------------------------------------------------------------- helpers

  function say(id, msg, bad) {
    var el = $(id);
    el.textContent = msg;
    el.classList.toggle("bad", Boolean(bad));
  }

  // Copies text; if the browser refuses, selects it in the field so the person can copy it by hand.
  function copy(text, field, done, failed) {
    var fallback = function () {
      field.focus(); field.select();
      var ok = false;
      try { ok = document.execCommand("copy"); } catch (e) {}
      (ok ? done : failed)();
    };
    if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(text).then(done, fallback);
    else fallback();
  }

  function item(tag, text) { var el = document.createElement(tag); el.textContent = text; return el; }

  function setMode(mode) {
    root.classList.remove("card-create", "card-ask", "card-answers");
    root.classList.add("card-" + mode);
  }

  // ---------------------------------------------------------------- 1. create

  function currentAsk() { return { project: C.cleanText($("card-project").value, C.PROJECT_MAX), name: C.cleanText($("card-name").value, C.NAME_MAX) }; }

  function renderCreate() {
    var c = currentAsk();
    var who = C.forWhom(c);
    $("card-preview-for").textContent = who ? "Invoice answers " + who : "";
    $("card-preview-for").hidden = !who;
    var url = C.askUrl(origin, c);
    if (url !== askLink) say("card-share-status", "");
    askLink = url;
    $("card-link").value = url;
    $("card-mail").href = C.askMail(c, url);
  }

  C.QUESTIONS.forEach(function (q) { $("card-preview-list").appendChild(item("li", q.ask)); });
  ["card-project", "card-name"].forEach(function (id) { $(id).addEventListener("input", renderCreate); });

  $("card-form").addEventListener("submit", function (e) {
    e.preventDefault();
    renderCreate();
    $("card-share").hidden = false;
    $("card-share-h").focus();
  });
  $("card-copy").addEventListener("click", function () {
    var url = askLink;
    copy(url, $("card-link"), function () {
      say("card-share-status", "Link copied. Paste it into a message to your client.");
      count("card_create", "copy", url);
    }, function () { say("card-share-status", "Your browser blocked copying. The link is selected, so copy it by hand.", true); });
  });
  $("card-mail").addEventListener("click", function () { count("card_create", "mail", askLink); });
  if (typeof navigator.share === "function") {
    $("card-native").hidden = false;
    $("card-native").addEventListener("click", function () {
      var url = askLink;
      navigator.share({ title: "A quick invoice check before the work starts", text: C.shareText(currentAsk()), url: url })
        .then(function () { count("card_create", "native", url); }, function () {});
    });
  }

  $("card-paste-form").addEventListener("submit", function (e) {
    e.preventDefault();
    var r = C.parseReply($("card-paste").value);
    if (r.error) { say("card-paste-status", r.error, true); return; }
    say("card-paste-status", "");
    openChecklist(r.card, false);
    window.scrollTo(0, 0);
    $("card-list-h").focus();
  });

  // ---------------------------------------------------------------- 2. answer

  function readAnswers() {
    var out = { project: ask.project, name: ask.name }, touched = 0;
    C.QUESTIONS.forEach(function (q) {
      if (q.options) {
        var on = document.querySelector('input[name="card-' + q.key + '"]:checked');
        out[q.key] = on ? on.value : C.UNSURE;
        if (on) touched++;
      } else {
        var raw = $("card-inbox").value.trim();
        var email = C.cleanEmail(raw);
        if (raw && !email) out.badEmail = true;
        out[q.key] = email || C.UNSURE;
        if (raw || $("card-inbox-ns").checked) touched++;
      }
    });
    out.touched = touched;
    return out;
  }

  $("card-inbox").addEventListener("input", function () { if (this.value) $("card-inbox-ns").checked = false; });
  $("card-inbox-ns").addEventListener("change", function () { if (this.checked) $("card-inbox").value = ""; });
  $("card-answer-form").addEventListener("submit", function (e) { e.preventDefault(); });
  // A changed answer makes the last copy out of date.
  $("card-answer-form").addEventListener("input", function () {
    if (!$("card-sent").hidden) { $("card-sent").hidden = true; say("card-answer-status", "You changed an answer. Copy it again before you send it."); }
  });

  function sendBack(method) {
    var a = readAnswers();
    if (a.badEmail) {
      say("card-answer-status", "That invoice inbox does not look like an email address. Fix it, or pick Not sure yet.", true);
      $("card-inbox").focus();
      return;
    }
    if (!a.touched) { say("card-answer-status", "Tap at least one answer first.", true); return; }
    var link = C.answerUrl(origin, a);
    var text = method === "link" ? link : C.answersText(origin, a);
    $("card-sent").hidden = false;
    $("card-out").value = text;
    copy(text, $("card-out"), function () {
      say("card-answer-status", (method === "link" ? "Reply link copied." : "Answers copied.") + " Now paste it into your reply to " + (ask.name || "the person who sent you this") + ".");
      count("card_answer", method, link);
    }, function () { say("card-answer-status", "Your browser blocked copying. The text is selected below, so copy it by hand.", true); });
  }
  $("card-send-text").addEventListener("click", function () { sendBack("text"); });
  $("card-send-link").addEventListener("click", function () { sendBack("link"); });

  // ---------------------------------------------------------------- 3. checklist

  var terms = $("card-terms"), lastList = null;

  function renderChecklist() {
    var clockWrap = $("card-clock-wrap"), start = answers.s;
    clockWrap.hidden = start !== "rec" && start !== "app";
    $("card-clock-label").textContent = start === "app" ? "Date the invoice is approved" : "Date the client receives it";
    $("card-custom-wrap").hidden = terms.value !== "custom";
    var customRaw = $("card-custom").value.trim();
    var r = C.checklist(answers, {
      invoiceDate: T.parseDate($("card-date").value),
      termsDays: terms.value === "custom" ? (customRaw ? Number(customRaw) : NaN) : Number(terms.value),
      clockDate: T.parseDate($("card-clock").value),
    });
    $("card-list-error").textContent = r.ok ? "" : r.error;
    $("card-list-body").hidden = !r.ok;
    lastList = r.ok ? r : null;
    if (!r.ok) return;
    var list = $("card-items");
    list.textContent = "";
    r.items.forEach(function (x) {
      var li = document.createElement("li");
      li.appendChild(item("strong", x.title));
      li.appendChild(item("span", x.text));
      list.appendChild(li);
    });
    var asks = $("card-asks");
    asks.textContent = "";
    r.ask.forEach(function (x) { asks.appendChild(item("li", x)); });
  }

  function openChecklist(card, isReload) {
    answers = card;
    setMode("answers");
    $("card-list-for").textContent = C.forWhom(card);
    $("card-list-for").hidden = !C.forWhom(card);
    if (!$("card-date").value) $("card-date").value = T.iso(T.localToday());
    $("card-clock").value = "";
    say("card-list-status", "");
    renderChecklist();
    if (!isReload) count("card_checklist", "", C.encodeAnswers(card));
  }

  ["card-date", "card-terms", "card-custom", "card-clock"].forEach(function (id) {
    $(id).addEventListener("input", renderChecklist);
    $(id).addEventListener("change", renderChecklist);
  });
  $("card-list-copy").addEventListener("click", function () {
    if (!lastList) return;
    var out = $("card-list-out");
    out.value = lastList.text;
    out.hidden = false; // selectable only while the fallback needs it
    copy(lastList.text, out, function () { out.hidden = true; say("card-list-status", "Checklist copied."); },
      function () { say("card-list-status", "Your browser blocked copying. The text is selected below, so copy it by hand.", true); });
  });
  $("card-print").addEventListener("click", function () { if (lastList) window.print(); });

  // ---------------------------------------------------------------- which state

  function route(first) {
    var r = C.readHash(location.hash);
    var again = first && reloaded();
    var lost = false;
    try { lost = r.mode === "create" && new URLSearchParams(location.search).get("ref") === "card-ask"; } catch (e) {}
    $("card-bad").hidden = r.mode !== "bad" && !lost;
    if (r.mode === "ask") {
      ask = r.card;
      $("card-answer-form").reset();
      $("card-sent").hidden = true;
      say("card-answer-status", "");
      var who = C.forWhom(ask);
      $("card-ask-for").textContent = who ? "Invoice answers " + who : "";
      $("card-ask-for").hidden = !who;
      setMode("ask");
      if (!again) count("card_open", "", location.hash);
    } else if (r.mode === "answers") {
      openChecklist(r.card, again);
    } else {
      setMode("create");
      renderCreate();
    }
  }
  window.addEventListener("hashchange", function () { route(false); window.scrollTo(0, 0); });
  route(true);
})();
