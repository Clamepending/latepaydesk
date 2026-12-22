/* Anonymous arrival count: which link or kind of site a visit came from, and the page it landed on.
 * One request per arrival from outside. No cookie, no storage, no visitor id, and never the full referrer.
 * Clicks within the site, reloads and automated browsers are not counted. */
(function () {
  "use strict";
  function visitSource(search, referrer, origin) {
    var ref = null;
    try { ref = new URLSearchParams(search).get("ref"); } catch (e) {}
    var host = "";
    if (referrer) {
      try {
        var r = new URL(referrer);
        if (r.origin === origin) return null; // moved around inside the site
        host = r.hostname.toLowerCase();
      } catch (e) {}
    }
    if (ref && /^[A-Za-z0-9-]{1,40}$/.test(ref)) return ref.toLowerCase();
    if (!host) return "direct";
    if (/(^|\.)(youtube\.com|youtu\.be)$/.test(host)) return "youtube";
    if (/(^|\.)(google\.[a-z.]+|bing\.com|duckduckgo\.com|ecosia\.org|search\.brave\.com|yahoo\.com|yandex\.[a-z]+)$/.test(host)) return "search";
    if (/(^|\.)(chatgpt\.com|claude\.ai|perplexity\.ai|copilot\.microsoft\.com)$/.test(host)) return "ai";
    return "other";
  }
  if (typeof globalThis !== "undefined") globalThis.visitSource = visitSource;
  if (typeof document === "undefined") return;
  try {
    var nav = performance.getEntriesByType("navigation")[0];
    if (navigator.webdriver || (nav && nav.type !== "navigate")) return;
    var source = visitSource(location.search, document.referrer, location.origin);
    if (!source) return;
    var page = location.pathname.replace(/\/index\.html$/, "/");
    fetch("/api/event", { method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ name: "visit", source: source, page: page }), keepalive: true }).catch(function () {});
  } catch (e) {}
})();
