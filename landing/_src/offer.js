/* Late Pay Desk Pro: the planned offer, its price test and the five-question waitlist.
 *
 * - Each browser is shown one price arm (A, B or C), picked at random once and kept in
 *   localStorage under "lpd_price_arm". No cookies.
 * - Anonymous events go to /api/event: offer_view (arm) and tier_click (arm, tier),
 *   each at most once per tab session (sessionStorage). Nothing else is sent: no email,
 *   no visitor id, nothing typed into the free tools.
 * - "Start" buttons never take payment or ask for card details. They show an honest
 *   "not available yet" note and open the waitlist questions with the tier and arm filled in.
 */
(function (root) {
  "use strict";

  var ARMS = {
    A: { solo: 5, pro: 12, agency: 29 },
    B: { solo: 9, pro: 19, agency: 49 },
    C: { solo: 15, pro: 29, agency: 79 },
  };
  var ARM_NAMES = ["A", "B", "C"];
  var TIERS = ["solo", "pro", "agency"];
  var TIER_NAMES = { solo: "Solo", pro: "Pro", agency: "Agency" };
  var ARM_KEY = "lpd_price_arm";
  var QUESTIONS = {
    situation: ["solo", "agency", "bookkeeper", "small-business", "other"],
    outcome: ["paid-faster", "less-awkward", "fewer-silent", "small-claims-record", "other"],
    blocker: ["manual-reminders", "app-reminders", "avoiding-it", "collection-agency", "nothing-yet", "other"],
    budget: ["free-only", "under-10", "10-25", "25-50", "over-50"],
  };
  var NOTES_MAX = 500;
  var HONEST_MESSAGE = "Late Pay Desk Pro isn't available yet. Join the waitlist and we'll email you " +
    "when it is, at the price you saw.";
  var EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

  function has(o, k) { return Object.prototype.hasOwnProperty.call(o, k); }

  function randomUnit() {
    try {
      var u = new Uint32Array(1);
      root.crypto.getRandomValues(u);
      return u[0] / 4294967296;
    } catch (e) {
      return Math.random();
    }
  }

  // r in [0, 1) -> "A", "B" or "C", each a third of the time.
  function pickArm(r) {
    if (typeof r !== "number" || !(r >= 0 && r < 1)) r = randomUnit();
    return ARM_NAMES[Math.min(ARM_NAMES.length - 1, Math.floor(r * ARM_NAMES.length))];
  }

  // The visitor's arm: the stored one if valid, otherwise a new random one, stored.
  // If storage is blocked, the arm still works for this page view.
  function getArm(storage, r) {
    var a = null;
    try { a = storage ? storage.getItem(ARM_KEY) : null; } catch (e) {}
    if (typeof a === "string" && has(ARMS, a)) return a;
    a = pickArm(r);
    try { if (storage) storage.setItem(ARM_KEY, a); } catch (e) {}
    return a;
  }

  function price(arm, tier) { return ARMS[arm][tier]; }
  function priceLabel(arm, tier) { return "$" + price(arm, tier); }
  function pickedLine(arm, tier) {
    return "You picked " + TIER_NAMES[tier] + " at " + priceLabel(arm, tier) + " a month.";
  }

  function eventBody(name, arm, tier) {
    var b = { name: name, arm: arm };
    if (tier) b.tier = tier;
    return JSON.stringify(b);
  }

  // Sends one anonymous event. Survives a page navigation (sendBeacon or keepalive).
  function sendEvent(name, arm, tier, nav, fetchFn) {
    var body = eventBody(name, arm, tier);
    try {
      if (nav && typeof nav.sendBeacon === "function" &&
          nav.sendBeacon("/api/event", new Blob([body], { type: "application/json" }))) return "beacon";
    } catch (e) {}
    try {
      if (typeof fetchFn === "function") {
        var p = fetchFn("/api/event", { method: "POST", headers: { "Content-Type": "application/json" }, body: body, keepalive: true });
        if (p && typeof p.catch === "function") p.catch(function () {});
        return "fetch";
      }
    } catch (e) {}
    return null;
  }

  // Once per tab session per key, so a reload does not count twice.
  function firstInSession(session, key) {
    try {
      if (!session) return true;
      if (session.getItem(key)) return false;
      session.setItem(key, "1");
    } catch (e) {}
    return true;
  }

  // Mirrors the server's checks (worker/src/survey.js) so people see problems early.
  // Returns null if fine, or { field, error }.
  function validateStep(field, value) {
    if (has(QUESTIONS, field)) {
      return QUESTIONS[field].indexOf(value) >= 0 ? null : { field: field, error: "Please pick one answer to continue." };
    }
    if (field === "notes") {
      return String(value || "").trim().length <= NOTES_MAX ? null
        : { field: field, error: "Please keep this under " + NOTES_MAX + " characters." };
    }
    if (field === "email") {
      var v = String(value || "").trim();
      return v.length >= 6 && v.length <= 254 && EMAIL_RE.test(v) ? null
        : { field: field, error: "Please enter a valid email address." };
    }
    return null;
  }

  function validateSubmission(d) {
    var fields = ["situation", "outcome", "blocker", "budget", "notes", "email"];
    for (var i = 0; i < fields.length; i++) {
      var err = validateStep(fields[i], d[fields[i]]);
      if (err) return err;
    }
    return null;
  }

  // ------------------------------------------------------------------ page wiring

  function wire(doc, win) {
    var offer = doc.querySelector("[data-offer]");
    var form = doc.getElementById("wait-form");
    if (!offer && !form) return;
    var storage = null, session = null;
    try { storage = win.localStorage; } catch (e) {}
    try { session = win.sessionStorage; } catch (e) {}
    var arm = getArm(storage);
    var nav = win.navigator;
    var fetchFn = win.fetch ? win.fetch.bind(win) : null;
    var log = function (name, tier) {
      if (firstInSession(session, "lpd_ev_" + name + (tier ? "_" + tier : ""))) sendEvent(name, arm, tier, nav, fetchFn);
    };

    if (offer) {
      offer.querySelectorAll("[data-price]").forEach(function (el) {
        var t = el.getAttribute("data-price");
        if (has(ARMS[arm], t)) el.textContent = priceLabel(arm, t);
      });
      offer.querySelectorAll(".per").forEach(function (el) { el.hidden = false; });
      var seen = false;
      // Crawlers render the whole page at once, so being on screen is not enough: wait for a tap, key or scroll too.
      var touched = false, onScreen = false, kinds = ["pointerdown", "keydown", "wheel", "touchstart"];
      var markSeen = function () { if (!seen) { seen = true; log("offer_view"); } };
      var touch = function (e) {
        if (e && e.isTrusted === false) return;
        touched = true;
        if (win.removeEventListener) kinds.forEach(function (k) { win.removeEventListener(k, touch, true); });
        if (onScreen) markSeen();
      };
      if (win.addEventListener) kinds.forEach(function (k) { win.addEventListener(k, touch, true); });
      if ("IntersectionObserver" in win) {
        var io = new win.IntersectionObserver(function (entries) {
          entries.forEach(function (en) { if (en.isIntersecting) { onScreen = true; if (touched) markSeen(); io.disconnect(); } });
        }, { threshold: 0.25 });
        io.observe(offer.querySelector(".tiers") || offer);
      } else {
        onScreen = true;
      }
      offer.querySelectorAll("[data-tier-btn]").forEach(function (btn) {
        btn.addEventListener("click", function (e) {
          var tier = btn.getAttribute("data-tier-btn");
          if (TIERS.indexOf(tier) < 0) return;
          markSeen();
          log("tier_click", tier);
          if (form) {
            // Same page: say it plainly, then open the questions with the tier filled in.
            e.preventDefault();
            openWaitlist(tier, true);
          }
          // Other pages: the link goes to /?plan=<tier>#waitlist, which does the same.
        });
      });
    }

    if (!form) return;
    var note = doc.getElementById("fd-note");
    var picked = doc.getElementById("fd-pick");
    var status = doc.getElementById("wait-status");
    var btn = doc.getElementById("wait-btn");
    var back = doc.getElementById("step-back");
    var next = doc.getElementById("step-next");
    var counter = doc.getElementById("step-count");
    var steps = [].slice.call(form.querySelectorAll("fieldset.step"));
    var current = 0;
    form.elements.arm.value = arm;

    function say(msg, ok) { status.textContent = msg; status.className = ok ? "ok" : ""; }

    function show(i) {
      current = Math.max(0, Math.min(steps.length - 1, i));
      steps.forEach(function (s, j) { s.hidden = j !== current; });
      back.hidden = current === 0;
      next.hidden = current === steps.length - 1;
      btn.hidden = current !== steps.length - 1;
      counter.textContent = "Step " + (current + 1) + " of " + steps.length;
    }

    function stepFields(i) {
      var names = [];
      steps[i].querySelectorAll("input[name], textarea[name]").forEach(function (el) {
        if (names.indexOf(el.name) < 0 && el.type !== "checkbox") names.push(el.name);
      });
      return names;
    }

    function fieldValue(name) {
      var el = form.elements[name];
      if (!el) return "";
      return typeof el.value === "string" ? el.value : "";
    }

    function checkStep(i) {
      var names = stepFields(i);
      for (var k = 0; k < names.length; k++) {
        var err = validateStep(names[k], fieldValue(names[k]));
        if (err) return err;
      }
      return null;
    }

    function focusStep() {
      var first = steps[current].querySelector("input:checked, input, textarea");
      if (first) first.focus();
    }

    function openWaitlist(tier, scroll) {
      if (tier) {
        form.elements.tier.value = tier;
        picked.textContent = pickedLine(arm, tier);
      }
      note.hidden = false;
      say("", true);
      show(0);
      if (scroll) {
        var target = doc.getElementById("waitlist");
        if (target && target.scrollIntoView) target.scrollIntoView({ behavior: "smooth", block: "start" });
      }
      note.focus();
    }

    // Turn the long form into steps (without JavaScript it stays one long form).
    form.classList.add("is-steps");
    doc.getElementById("step-nav").hidden = false;
    show(0);

    next.addEventListener("click", function () {
      var err = checkStep(current);
      if (err) { say(err.error); return; }
      say("", true);
      show(current + 1);
      focusStep();
    });
    back.addEventListener("click", function () { say("", true); show(current - 1); focusStep(); });
    // Enter in a step moves on instead of submitting early.
    form.addEventListener("keydown", function (e) {
      if (e.key === "Enter" && e.target.tagName !== "TEXTAREA" && current < steps.length - 1) {
        e.preventDefault();
        next.click();
      }
    });

    var counterEl = doc.getElementById("notes-left");
    if (counterEl && form.elements.notes) {
      var upd = function () { counterEl.textContent = (NOTES_MAX - form.elements.notes.value.length) + " characters left"; };
      form.elements.notes.addEventListener("input", upd);
      upd();
    }

    // Source: a ?ref= tag or a same-site referrer path. The server checks the same rules.
    var params = new URLSearchParams(win.location.search);
    var ref = params.get("ref");
    if (ref && !/^[A-Za-z0-9-]{1,40}$/.test(ref) && !/^\/[A-Za-z0-9\/_.-]{0,99}$/.test(ref)) ref = null;
    if (!ref && doc.referrer) {
      try { var r = new URL(doc.referrer); if (r.origin === win.location.origin) ref = r.pathname; } catch (e) {}
    }
    form.elements.source.value = (ref || win.location.pathname || "/").slice(0, 100);

    if (params.get("joined") === "1") say("You are on the list. Thanks! One email when it is ready, nothing else.", true);
    var plan = params.get("plan");
    if (plan && TIERS.indexOf(plan) >= 0) openWaitlist(plan, false);

    form.addEventListener("submit", function (e) {
      e.preventDefault();
      var d = {
        situation: fieldValue("situation"), outcome: fieldValue("outcome"), blocker: fieldValue("blocker"),
        budget: fieldValue("budget"), notes: fieldValue("notes").trim(), email: fieldValue("email").trim(),
      };
      var err = validateSubmission(d);
      if (err) {
        for (var i = 0; i < steps.length; i++) if (stepFields(i).indexOf(err.field) >= 0) { show(i); break; }
        say(err.error);
        focusStep();
        return;
      }
      d.angel = form.elements.angel.checked ? "1" : "";
      d.tier = form.elements.tier.value;
      d.arm = arm;
      d.source = form.elements.source.value;
      d.website = form.elements.website.value;
      btn.disabled = true; say("Sending...", true);
      win.fetch("/api/waitlist", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(d),
      }).then(function (res) {
        return res.json().catch(function () { return {}; }).then(function (body) { return { res: res, body: body }; });
      }).then(function (x) {
        if (x.res.ok) {
          form.reset();
          form.elements.arm.value = arm;
          show(0);
          say(x.body.duplicate ? "You were already on the list. Thanks!"
            : "You are on the list. Thanks! One email when it is ready, nothing else.", true);
        } else if (x.res.status === 429) {
          say("Too many tries from this network. Please wait a few minutes and try again.");
        } else {
          say((x.body && x.body.error) || "Something went wrong. Please try again.");
        }
      }).catch(function () {
        say("Could not reach the server. Check your connection and try again.");
      }).then(function () { btn.disabled = false; });
    });
  }

  var api = {
    ARMS: ARMS, ARM_NAMES: ARM_NAMES, TIERS: TIERS, QUESTIONS: QUESTIONS, NOTES_MAX: NOTES_MAX,
    ARM_KEY: ARM_KEY, HONEST_MESSAGE: HONEST_MESSAGE,
    pickArm: pickArm, getArm: getArm, price: price, priceLabel: priceLabel, pickedLine: pickedLine,
    eventBody: eventBody, sendEvent: sendEvent, firstInSession: firstInSession,
    validateStep: validateStep, validateSubmission: validateSubmission, wire: wire,
  };
  if (typeof module === "object" && module.exports) {
    module.exports = api;
  } else {
    root.LPDOffer = api;
    if (root.document) wire(root.document, root);
  }
})(typeof self !== "undefined" ? self : this);
