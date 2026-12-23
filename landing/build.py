"""Render the static site from brand.json + content.py. Standard library only.

    python3 landing/build.py

Writes the deployable static site to site/:
  site/index.html               (from landing/_src/index.html)
  site/templates/index.html     (template hub)
  site/templates/<slug>.html    (one per page in content.PAGES)
  site/templates/site.css       (shared styles, copied from landing/_src/site.css)
  site/sitemap.xml, site/robots.txt

The public name, CLI command, repo and site URL come from ../brand.json only.
"""

from __future__ import annotations

import html
import json
import re
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import content  # noqa: E402
import tools_content as tc  # noqa: E402
import offer_content as oc  # noqa: E402

BRAND = json.loads((ROOT / "brand.json").read_text())
NAME = BRAND["name"]
CLI = BRAND["cli_cmd"]
SITE = BRAND["site_url"].rstrip("/")
REPO = BRAND["repo_url"].rstrip("/")
PLACEHOLDER = bool(BRAND.get("site_url_is_placeholder"))
OUT = ROOT / "site"
TPL_DIR = OUT / "templates"
TOOLS_DIR = OUT / "tools"
LASTMOD = "2026-12-19"
# Pages changed after LASTMOD, with the date they changed.
LASTMOD_BY_PATH = {
    "": "2026-12-20",
    "templates/": "2026-12-20",
    "tools/": "2026-12-20",
    "privacy/": "2026-12-21",
    "templates/payment-reminder-email-templates": "2026-12-20",
    "templates/overdue-invoice-email-template": "2026-12-20",
    "templates/how-to-ask-client-for-payment": "2026-12-20",
    "tools/late-fee-calculator/": "2026-12-20",
    "tools/payment-reminder-generator/": "2026-12-20",
    "tools/invoice-follow-up-schedule/": "2026-12-20",
    "tools/final-notice-letter/": "2026-12-20",
    "tools/payment-terms-generator/": "2026-12-20",
}
# The demand letter tool went live on this date; every tool page and the hub
# changed with it (new links), so they share it.
for _p in ["", "templates/", "tools/", "tools/late-fee-calculator/", "tools/payment-reminder-generator/",
           "tools/invoice-follow-up-schedule/", "tools/final-notice-letter/",
           "tools/payment-terms-generator/", "tools/demand-letter-generator/"]:
    LASTMOD_BY_PATH[_p] = "2026-12-21"
# The Before I start card went live on this date. It is linked from every tool page.
for _p in ["", "tools/", "privacy/"] + [f"tools/{t['slug']}/" for t in tc.TOOLS]:
    LASTMOD_BY_PATH[_p] = "2026-12-22"

esc = html.escape


def tone_tag(tone: str) -> str:
    return f'<span class="tone tone-{tone.lower()}">{esc(tone)}</span>'


def ladder_table() -> str:
    rows = "\n".join(
        f"<tr><th scope=\"row\">{tone_tag(t)}</th><td>{esc(when)}</td><td>{esc(what)}</td></tr>"
        for t, when, what in content.LADDER_ROWS
    )
    return f"""<div class="ladder">
<h2>The reminder ladder at a glance</h2>
<table>
<thead><tr><th scope="col">Tone</th><th scope="col">When</th><th scope="col">What the email does</th></tr></thead>
<tbody>
{rows}
</tbody>
</table>
<p class="small">Leave about 7 days between reminders. If a client misses a date they promised, go up one rung. These are rules of thumb, the same ones {esc(NAME)} uses, not a legal standard.</p>
</div>"""


def template_card(i: int, t: dict) -> str:
    subj = t["subject"]
    copy_text = (f"Subject: {subj}\n\n" if subj else "") + t["body"]
    subj_html = f'<p class="subj"><span>Subject:</span> {esc(subj)}</p>' if subj else ""
    return f"""<article class="tpl" id="template-{i}">
<h3><span class="num">{i}.</span> {esc(t['name'])} {tone_tag(t['tone'])}</h3>
<p class="when"><strong>When to use it:</strong> {esc(t['when'])}</p>
<div class="email">
{subj_html}
<pre>{esc(t['body'])}</pre>
</div>
<textarea class="copysrc" hidden aria-hidden="true">{esc(copy_text)}</textarea>
<button type="button" class="copy">Copy email</button>
</article>"""


def faq_html(faq) -> str:
    items = "\n".join(
        f"<details><summary>{esc(q)}</summary><p>{esc(a)}</p></details>" for q, a in faq
    )
    return f'<section class="faq" aria-labelledby="faq-h">\n<h2 id="faq-h">Questions</h2>\n{items}\n</section>'


def faq_jsonld(faq) -> str:
    data = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
            for q, a in faq
        ],
    }
    # "</" cannot appear inside the script block.
    return json.dumps(data, indent=2, ensure_ascii=False).replace("</", "<\\/")


def cta(ref: str) -> str:
    return f"""<aside class="cta" aria-labelledby="cta-h">
<h2 id="cta-h">Let Claude remember who owes you</h2>
<p>{esc(NAME)} keeps track of every unpaid invoice, every reminder you sent and every promised date, then drafts the next email at the right tone. It runs on your computer and never sends email or moves money.</p>
<p class="cta-row"><a class="btn" href="../?ref={ref}#waitlist">Join the waitlist</a> <a href="{esc(REPO)}">Or try the free CLI</a></p>
</aside>"""


def other_links(current: str | None) -> str:
    items = "\n".join(
        f'<li><a href="{p["slug"]}">{esc(p["short"])}</a></li>'
        for p in content.PAGES if p["slug"] != current
    )
    return items


def placeholder_comment() -> str:
    if not PLACEHOLDER:
        return ""
    return f"<!-- TODO: {esc(SITE)} is a placeholder. Set site_url in brand.json and rebuild. -->\n"


def head(title: str, description: str, path: str, og_type: str, extra: str = "") -> str:
    url = f"{SITE}/{path}"
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(description)}">
{placeholder_comment()}<link rel="canonical" href="{esc(url)}">
<meta property="og:type" content="{og_type}">
<meta property="og:site_name" content="{esc(NAME)}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(description)}">
<meta property="og:url" content="{esc(url)}">
<meta name="twitter:card" content="summary">
<link rel="stylesheet" href="site.css">
{extra}</head>"""


def header() -> str:
    return f"""<header class="top">
<a class="mark" href="../">{esc(NAME)}</a>
<nav><a href="./">All templates</a> <a href="../tools/">Free tools</a> <a href="../#cli">Free CLI</a> <a href="../#waitlist">Waitlist</a></nav>
</header>"""


def footer() -> str:
    return f"""<footer>
<p class="legal">{esc(content.LEGAL_NOTE)}</p>
<p>{esc(NAME)}. A small independent tool, not affiliated with Anthropic or any accounting or payments company. <a href="../">Home</a> · <a href="./">Templates</a> · <a href="../tools/">Free tools</a></p>
<!-- Generated by landing/build.py from landing/content.py. Edit those, not this file. -->
</footer>"""


COPY_JS = """<script>
document.querySelectorAll('button.copy').forEach(function (b) {
  b.addEventListener('click', function () {
    var src = b.parentNode.querySelector('textarea.copysrc').value;
    var done = function () { b.textContent = 'Copied'; setTimeout(function () { b.textContent = 'Copy email'; }, 1600); };
    if (navigator.clipboard) { navigator.clipboard.writeText(src).then(done, function () { b.textContent = 'Select the text to copy'; }); }
    else { b.textContent = 'Select the text to copy'; }
  });
});
</script>"""


def tool_link(slug: str) -> str:
    links = tc.TEMPLATE_TOOL_LINKS.get(slug, [])
    return "\n".join(
        f'<p class="toollink">Free tool: {esc(before)} <a href="../tools/{tool}/">{esc(text)}</a>.</p>'
        for tool, before, text in links
    )


def render_page(p: dict) -> str:
    jsonld = f'<script type="application/ld+json">\n{faq_jsonld(p["faq"])}\n</script>\n'
    intro = "\n".join(f"<p>{x}</p>" for x in p["intro"])
    tips = ""
    if p.get("tips"):
        lis = "\n".join(f"<li>{x}</li>" for x in p["tips"])
        tips = f'<h2>{esc(p["tips_title"])}</h2>\n<ul class="tips">\n{lis}\n</ul>'
    ladder = ladder_table() if p.get("show_ladder") else ""
    jump = "\n".join(
        f'<li><a href="#template-{i}">{esc(t["name"])}</a></li>'
        for i, t in enumerate(p["templates"], 1)
    )
    cards = "\n".join(template_card(i, t) for i, t in enumerate(p["templates"], 1))
    after = "\n".join(f"<p>{x}</p>" for x in p.get("after", []))
    return f"""{head(p['title'], p['description'], f"templates/{p['slug']}", 'article', jsonld)}
<body>
<div class="wrap">
{header()}
<main>
<p class="crumbs"><a href="../">Home</a> / <a href="./">Templates</a></p>
<h1>{esc(p['h1'])}</h1>
<div class="intro">
{intro}
</div>
{tool_link(p['slug'])}
<nav class="jump" aria-label="Templates on this page">
<p>On this page:</p>
<ol>
{jump}
</ol>
</nav>
{tips}
{ladder}
<h2>The templates</h2>
<p class="small">Replace everything in [square brackets]. Read it once out loud before sending.</p>
{cards}
{after}
{faq_html(p['faq'])}
<nav class="more" aria-labelledby="more-h">
<h2 id="more-h">More payment templates</h2>
<ul>
{other_links(p['slug'])}
<li><a href="./">All templates</a></li>
</ul>
</nav>
{cta("/templates/" + p["slug"])}
</main>
{footer()}
</div>
{COPY_JS}
</body>
</html>
"""


INDEX_FAQ = [
    (
        "Are these payment reminder templates free?",
        "Yes. Copy them, edit them and send them from your own email. No sign-up.",
    ),
    (
        "Which template should I send first?",
        "Start friendly unless the invoice is already well overdue and you have reminded the "
        "client before. Avoid making a final notice your first email.",
    ),
    (
        "Can I add late fees or interest to these emails?",
        "Only if your contract allows it and your local law permits it. Rules differ by country "
        "and state. Check both before adding any charge. This is not legal advice.",
    ),
]


def render_index() -> str:
    desc = (
        "Free payment reminder email templates for freelancers: friendly, firm and final "
        "reminders, overdue invoices, missed promises and part payments."
    )
    title = "Payment Reminder and Overdue Invoice Email Templates for Freelancers"
    jsonld = f'<script type="application/ld+json">\n{faq_jsonld(INDEX_FAQ)}\n</script>\n'
    cards = "\n".join(
        f"""<li class="hub-card"><a href="{p['slug']}"><strong>{esc(p['short'])}</strong></a>
<p>{esc(p['description'])}</p>
<p class="small">{len(p['templates'])} templates</p></li>"""
        for p in content.PAGES
    )
    return f"""{head(title, desc, "templates/", 'website', jsonld)}
<body>
<div class="wrap">
{header()}
<main>
<p class="crumbs"><a href="../">Home</a> / Templates</p>
<h1>Payment reminder templates for freelancers</h1>
<div class="intro">
<p>Copy-paste emails for getting paid: from the first friendly nudge to a final notice, plus the awkward cases like missed promises and part payments. Every template says when to use it.</p>
<p>They follow one tone ladder, so they work together: friendly, then firm, then final.</p>
</div>
<p class="toollink">Free tools: <a href="../tools/payment-reminder-generator/">generate a reminder with your own details</a>, <a href="../tools/late-fee-calculator/">calculate a late fee</a>, <a href="../tools/invoice-follow-up-schedule/">plan your follow-up dates</a>, <a href="../tools/final-notice-letter/">write a final notice letter</a>, <a href="../tools/demand-letter-generator/">write a demand letter for an unpaid invoice</a> or <a href="../tools/payment-terms-generator/">write payment terms for your invoices</a>.</p>
<ul class="hub">
{cards}
</ul>
{ladder_table()}
{faq_html(INDEX_FAQ)}
{cta("/templates/")}
</main>
{footer()}
</div>
</body>
</html>
"""


def render_landing() -> str:
    src = (HERE / "_src" / "index.html").read_text()
    links = "\n".join(
        f'      <li><a href="templates/{p["slug"]}">{esc(p["short"])}</a></li>'
        for p in content.PAGES
    )
    block = f'    <ul class="tpl-links">\n{links}\n      <li><a href="templates/">All templates</a></li>\n    </ul>'
    out = (src.replace("{{TEMPLATE_LINKS}}", block)
              .replace("{{OFFER_ASSETS}}", OFFER_ASSETS)
              .replace("{{OFFER_SECTION}}", offer_section(None, "h"))
              .replace("{{WAITLIST_FORM}}", waitlist_form())
              .replace("{{OFFER_SCRIPT}}", OFFER_SCRIPT)
              .replace("{{TOOL_LINKS}}", tool_links_block())
              .replace("{{NAME}}", esc(NAME))
              .replace("{{CLI}}", esc(CLI))
              .replace("{{REPO_URL}}", esc(REPO))
              .replace("{{SITE_URL}}", esc(SITE)))
    assert "{{" not in out, "unreplaced token in landing source"
    return out


# ---------------------------------------------------------------------------
# Planned Pro offer (price test) and the five-question waitlist
# Copy in offer_content.py, behaviour in _src/offer.js, server rules in worker/src/survey.js
# ---------------------------------------------------------------------------

OFFER_ASSETS = '<link rel="stylesheet" href="/offer.css">'
OFFER_SCRIPT = '<script src="/offer.js"></script>'


def offer_section(ref: str | None, heading_class: str = "") -> str:
    """The three planned tiers. Prices are filled in by offer.js from the visitor's arm."""
    q = f"&amp;ref={esc(ref)}" if ref else ""
    cards = []
    for t in oc.TIERS:
        feats = "".join(f"<li>{esc(f)}</li>" for f in t["features"])
        cards.append(f"""<li class="tier" id="tier-{t['id']}">
<p class="tier-badge">Planned</p>
<h3>{esc(t['name'])}</h3>
<p class="tier-for">{esc(t['for'])}</p>
<p class="tier-price"><span data-price="{t['id']}">Price to be announced</span><span class="per" hidden> / month</span></p>
<ul>{feats}</ul>
<a class="btn tier-btn" data-tier-btn="{t['id']}" href="/?plan={t['id']}{q}#waitlist">Start {esc(t['name'])}</a>
</li>""")
    hc = f' class="{heading_class}"' if heading_class else ""
    return f"""<section id="pro" class="offer" data-offer aria-labelledby="pro-h">
<h2{hc} id="pro-h">{esc(oc.PRO_NAME)} <span class="planned-tag">Planned</span></h2>
<p class="offer-intro">{esc(oc.OFFER_INTRO)}</p>
<ul class="tiers">
{chr(10).join(cards)}
</ul>
<p class="offer-foot">The free CLI, templates and tools stay free.</p>
</section>"""


def waitlist_form() -> str:
    steps = []
    n = len(oc.QUESTIONS) + 1
    for i, (field, question, options) in enumerate(oc.QUESTIONS, start=1):
        radios = "\n".join(
            f'<label class="choice"><input type="radio" name="{field}" value="{esc(code)}" required> {esc(label)}</label>'
            for code, label in options
        )
        steps.append(f"""<fieldset class="step" data-step="{i}">
<legend><span class="qnum">Question {i} of {n - 1}</span> {esc(question)}</legend>
{radios}
</fieldset>""")
    steps.append(f"""<fieldset class="step" data-step="{n}">
<legend><span class="qnum">Question {n - 1} of {n - 1}</span> {esc(oc.NOTES_QUESTION)} <span class="optional">(optional)</span></legend>
<textarea id="notes" name="notes" rows="4" maxlength="{oc.NOTES_MAX}" aria-describedby="notes-left"></textarea>
<p class="small" id="notes-left">Up to {oc.NOTES_MAX} characters.</p>
<label class="choice angel"><input type="checkbox" name="angel" value="1"> {esc(oc.ANGEL_QUESTION)} <span class="optional">(tick for yes)</span></label>
<label class="email-label" for="email">Your email address</label>
<input id="email" name="email" type="email" required maxlength="254" autocomplete="email" placeholder="you@example.com">
</fieldset>""")
    body = "\n".join(steps)
    return f"""<div class="fd-note" id="fd-note" tabindex="-1" hidden>
<p><strong>{esc(oc.HONEST_MESSAGE)}</strong></p>
<p id="fd-pick"></p>
<p class="small">Nothing was charged and no card details were asked for.</p>
</div>
<p class="measure">What you get by joining: one email when {esc(oc.PRO_NAME)} is ready. Nothing else. To join, answer five quick questions. They help us decide what to build first.</p>
<form class="wait" id="wait-form" method="post" action="/api/waitlist" novalidate>
<p class="step-count" id="step-count" aria-live="polite"></p>
{body}
<div class="hp" aria-hidden="true"><label for="website">Leave this empty</label><input id="website" name="website" type="text" tabindex="-1" autocomplete="off"></div>
<input type="hidden" name="source" id="source" value="/">
<input type="hidden" name="tier" id="tier" value="">
<input type="hidden" name="arm" id="arm" value="">
<div class="step-nav" id="step-nav" hidden><button class="btn-quiet" type="button" id="step-back">Back</button> <button class="btn" type="button" id="step-next">Next</button></div>
<button class="btn" type="submit" id="wait-btn">Join the waitlist</button>
</form>
<p class="formnote">We store your email, your answers, the planned plan and price you saw (if any), the page or link tag you came from and the time. No tracking cookies. Unsubscribe or ask for deletion any time. See the <a href="/privacy/">privacy policy</a>.</p>
<p id="wait-status" role="status" aria-live="polite"></p>"""


def render_sitemap() -> str:
    paths = (["", "templates/", "tools/", "privacy/"] + [f"templates/{p['slug']}" for p in content.PAGES]
             + [f"tools/{t['slug']}/" for t in tc.TOOLS])
    urls = "\n".join(
        f"  <url><loc>{esc(SITE)}/{p}</loc><lastmod>{LASTMOD_BY_PATH.get(p, LASTMOD)}</lastmod></url>" for p in paths
    )
    return f"""<?xml version="1.0" encoding="UTF-8"?>
{placeholder_comment()}<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
{urls}
</urlset>
"""


def render_robots() -> str:
    return f"""User-agent: *
Allow: /

Sitemap: {SITE}/sitemap.xml
"""


def render_404() -> str:
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Page not found: {esc(NAME)}</title>
<meta name="robots" content="noindex">
<link rel="stylesheet" href="/templates/site.css">
</head>
<body>
<div class="wrap">
<main>
<h1>That page is not here</h1>
<p><a href="/">Go to the {esc(NAME)} home page</a> or browse the <a href="/templates/">payment reminder templates</a> or the <a href="/tools/">free tools</a>.</p>
</main>
</div>
</body>
</html>
"""


def _inline(t: str) -> str:
    t = esc(t, quote=False)
    t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
    t = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"(https://[^\s<)]+[^\s<).,])", r'<a href="\1">\1</a>', t)
    t = re.sub(r"([\w.+-]+@[\w-]+(?:\.[\w-]+)+)", r'<a href="mailto:\1">\1</a>', t)
    return t


def md_to_html(md: str) -> str:
    """Tiny Markdown subset for docs/PRIVACY.md: headings, paragraphs, lists, tables."""
    out, lines, i = [], md.splitlines(), 0
    while i < len(lines):
        ln = lines[i]
        if not ln.strip():
            i += 1
        elif ln.startswith("#"):
            lvl = len(ln) - len(ln.lstrip("#"))
            lvl = 1 if lvl == 1 else 2
            out.append(f"<h{lvl}>{_inline(ln.lstrip('#').strip())}</h{lvl}>")
            i += 1
        elif ln.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-+:?", c) for c in cells):
                    rows.append(cells)
                i += 1
            head_row, body = rows[0], rows[1:]
            th = "".join(f"<th>{_inline(c)}</th>" for c in head_row)
            trs = "".join("<tr>" + "".join(f"<td>{_inline(c)}</td>" for c in r) + "</tr>" for r in body)
            out.append(f'<div class="tablewrap"><table><thead><tr>{th}</tr></thead><tbody>{trs}</tbody></table></div>')
        elif ln.startswith("- "):
            items = []
            while i < len(lines) and lines[i].startswith("- "):
                items.append(f"<li>{_inline(lines[i][2:])}</li>")
                i += 1
            out.append("<ul>" + "".join(items) + "</ul>")
        else:
            para = []
            while i < len(lines) and lines[i].strip() and not lines[i].startswith(("#", "|", "- ")):
                para.append(lines[i].strip())
                i += 1
            out.append("<p>" + "<br>".join(_inline(p) for p in para) + "</p>")
    return "\n".join(out)


def render_privacy() -> str:
    body = md_to_html((ROOT / "docs" / "PRIVACY.md").read_text())
    h = head(f"Privacy policy: {NAME}", f"What {NAME} stores, where, and how to have it deleted.", "privacy/", "website")
    h = h.replace('href="site.css"', 'href="/templates/site.css"')
    return f"""{h}
<body>
<div class="wrap">
<header class="top">
<a class="mark" href="/">{esc(NAME)}</a>
<nav><a href="/templates/">Templates</a> <a href="/tools/">Free tools</a> <a href="/#cli">Free CLI</a> <a href="/#waitlist">Waitlist</a></nav>
</header>
<main class="legaldoc">
{body}
</main>
<footer>
<p>{esc(NAME)}. <a href="/">Home</a> · <a href="/templates/">Templates</a> · <a href="/tools/">Free tools</a></p>
<!-- Generated by landing/build.py from docs/PRIVACY.md. Edit that, not this file. -->
</footer>
</div>
</body>
</html>
"""


# ---------------------------------------------------------------------------
# Free tools under /tools/ (copy in tools_content.py, logic in _src/tools.js)
# ---------------------------------------------------------------------------

TOOLS_HEAD_JS = "<script>document.documentElement.className += ' js';</script>\n"


def jsonld_block(data: dict) -> str:
    return ('<script type="application/ld+json">\n'
            + json.dumps(data, indent=2, ensure_ascii=False).replace("</", "<\\/")
            + "\n</script>\n")


def tools_head(title: str, description: str, path: str, extra: str = "") -> str:
    h = head(title, description, path, "website", TOOLS_HEAD_JS + extra)
    return h.replace('href="site.css"', 'href="/templates/site.css"')


def tools_header() -> str:
    return f"""<header class="top">
<a class="mark" href="/">{esc(NAME)}</a>
<nav><a href="/tools/">Free tools</a> <a href="/templates/">Templates</a> <a href="/#cli">Free CLI</a> <a href="/#waitlist">Waitlist</a></nav>
</header>"""


def tools_footer() -> str:
    links = " · ".join(f'<a href="/tools/{t["slug"]}/">{esc(t["short"])}</a>' for t in tc.TOOLS)
    return f"""<footer>
<p class="legal">{esc(tc.TOOLS_LEGAL_NOTE)}</p>
<p>{links}</p>
<p>{esc(NAME)}. A small independent tool, not affiliated with Anthropic or any accounting or payments company. <a href="/">Home</a> · <a href="/tools/">Free tools</a> · <a href="/templates/">Templates</a> · <a href="/privacy/">Privacy</a></p>
<!-- Generated by landing/build.py from landing/tools_content.py. Edit that, not this file. -->
</footer>"""


NOSCRIPT = """<noscript><p class="noscript">This tool runs in your browser and needs JavaScript, which is turned off. Nothing you type would be sent anywhere, but nothing can be calculated either. The explanation below still works, and the <a href="/templates/">email templates</a> need no JavaScript.</p></noscript>"""

PRIVACY_LINE = '<p class="small privacy-line">Runs in your browser. What you type is not sent to us, and nothing is saved. <a href="/privacy/">Privacy</a></p>'


def tool_ref(slug: str) -> str:
    t = next((x for x in tc.TOOLS if x["slug"] == slug), {})
    return t.get("ref", f"tool-{slug}")


def tool_cta(slug: str) -> str:
    return f"""<aside class="tool-cta">
<p><strong>Want this to remember every client and promise?</strong> <a href="/#cli">Get the free CLI</a>, or <a data-waitlist href="/?ref={tool_ref(slug)}#waitlist">join the waitlist for the hosted version</a>.</p>
</aside>"""


def share_block(t: dict) -> str:
    """'Share this free tool': a copyable link carrying the tool's share ref tag.
    The link is written here, so it works (select and copy) without JavaScript."""
    if not t.get("share_ref"):
        return ""
    url = f"{SITE}/tools/{t['slug']}/?ref={t['share_ref']}"
    return f"""<aside class="share" data-share aria-labelledby="share-h">
<h2 id="share-h">Share this free tool</h2>
<p>Know another freelancer with an invoice that will not get paid? Send them the link. It is free, needs no sign-up and keeps their details in their browser.</p>
<div class="share-row"><label class="visually-hidden" for="share-url">Link to this tool</label><input id="share-url" value="{esc(url)}" readonly> <button type="button" class="copy" id="share-copy">Copy link</button></div>
<p class="small">Want reminders that remember every client for you? <a href="/#cli">Try the free CLI</a> or <a data-waitlist href="/?ref={esc(t.get('ref', 'tool-' + t['slug']))}#waitlist">join the waitlist</a>.</p>
</aside>"""


CURRENCIES = ["USD", "EUR", "GBP", "CAD", "AUD", "NZD", "INR", "JPY", "CHF", "SGD"]


def currency_options(selected: str = "USD", other: bool = False) -> str:
    opts = "".join(f'<option value="{c}"{" selected" if c == selected else ""}>{c}</option>' for c in CURRENCIES)
    return opts + ('<option value="other">Other</option>' if other else "")


# The state is set before the first paint, so a client never sees the freelancer's half of the page.
CARD_HEAD = """<link rel="stylesheet" href="/tools/card.css">
<script>document.documentElement.className += /^#q=/.test(location.hash) ? ' card-ask' : /^#a=/.test(location.hash) ? ' card-answers' : ' card-create';</script>
"""
CARD_SCRIPTS = '<script src="/tools/card.js"></script>\n<script src="/tools/card-ui.js"></script>\n'


def form_late_fee() -> str:
    return f"""<form class="tool-form" id="fee-form" novalidate>
<fieldset>
<legend>The invoice</legend>
<div class="grid">
<div class="field"><label for="fee-amount">Invoice amount</label><input id="fee-amount" inputmode="decimal" autocomplete="off" placeholder="1850.00" required></div>
<div class="field"><label for="fee-currency">Currency</label><select id="fee-currency">{currency_options()}</select></div>
<div class="field"><label for="fee-due">Due date</label><input id="fee-due" type="date" required></div>
<div class="field"><label for="fee-today">Today</label><input id="fee-today" type="date" data-today required></div>
<div class="field wide"><label for="fee-invoice">Invoice number <span class="opt">(optional, used in the sentence)</span></label><input id="fee-invoice" autocomplete="off" placeholder="INV-0042"></div>
</div>
</fieldset>
<fieldset>
<legend>The late fee in your contract</legend>
<p class="small">Enter what your contract or invoice terms say. Use a flat fee, a percentage, or both.</p>
<div class="grid">
<div class="field"><label for="fee-flat">Flat late fee <span class="opt">(amount)</span></label><input id="fee-flat" inputmode="decimal" autocomplete="off" placeholder="0"></div>
<div class="field"><label for="fee-pct">Interest, % per month <span class="opt">(simple)</span></label><input id="fee-pct" inputmode="decimal" autocomplete="off" placeholder="0"></div>
<div class="field"><label for="fee-grace">Grace period <span class="opt">(days after due)</span></label><input id="fee-grace" type="number" min="0" max="365" step="1" inputmode="numeric" placeholder="0"></div>
<div class="field"><label for="fee-method">Count the percentage</label><select id="fee-method"><option value="daily">By the day</option><option value="months">Per full 30 days late</option></select></div>
</div>
</fieldset>
<p class="note-law">Charge only what your contract or invoice terms allow; rules vary by place.</p>
<button class="btn-tool" type="submit">Calculate the late fee</button>
<div id="fee-error" role="alert" hidden></div>
</form>
<section class="tool-result" id="fee-result" hidden aria-labelledby="fee-result-h">
<h2 id="fee-result-h">Result</h2>
<dl class="figures">
<div><dt>Days overdue</dt><dd id="fee-days"></dd></div>
<div><dt>Late fee to date</dt><dd id="fee-amount-out"></dd></div>
<div><dt>Invoice plus fee</dt><dd id="fee-total"></dd></div>
</dl>
<p class="small" id="fee-breakdown"></p>
<label for="fee-sentence" class="label-strong">Paste this into your reminder</label>
<textarea id="fee-sentence" rows="4" readonly></textarea>
<button type="button" class="copy" id="fee-copy">Copy sentence</button>
{tool_cta("late-fee-calculator")}
</section>"""


def form_reminder() -> str:
    return f"""<form class="tool-form" id="rem-form" novalidate>
<fieldset>
<legend>Who and what</legend>
<div class="grid">
<div class="field"><label for="rem-client">Client name</label><input id="rem-client" autocomplete="off" placeholder="Sam"></div>
<div class="field"><label for="rem-sender">Your name</label><input id="rem-sender" autocomplete="off" placeholder="Alex Rivera"></div>
<div class="field"><label for="rem-invoice">Invoice number</label><input id="rem-invoice" autocomplete="off" placeholder="INV-0042"></div>
<div class="field"><label for="rem-amount">Amount owed</label><input id="rem-amount" inputmode="decimal" autocomplete="off" placeholder="1850.00" required></div>
<div class="field"><label for="rem-currency">Currency</label><select id="rem-currency">{currency_options(other=True)}</select></div>
<div class="field" id="rem-other-wrap"><label for="rem-currency-other">Currency code</label><input id="rem-currency-other" maxlength="3" autocomplete="off" placeholder="SEK"></div>
</div>
</fieldset>
<fieldset>
<legend>Dates and history</legend>
<div class="grid">
<div class="field"><label for="rem-due">Due date</label><input id="rem-due" type="date" required></div>
<div class="field"><label for="rem-today">Date you will send it</label><input id="rem-today" type="date" data-today required></div>
<div class="field"><label for="rem-promise">Promised to pay by <span class="opt">(optional)</span></label><input id="rem-promise" type="date"></div>
<div class="field"><label for="rem-sent">Reminders already sent</label><select id="rem-sent"><option value="0">None yet</option><option value="1">1</option><option value="2">2</option><option value="3">3 or more</option></select></div>
<div class="field wide"><label for="rem-tone">Tone</label><select id="rem-tone"><option value="auto">Pick it for me (recommended)</option><option value="friendly">Friendly</option><option value="firm">Firm</option><option value="final">Final</option></select></div>
</div>
</fieldset>
<p class="check"><input type="checkbox" id="rem-credit"> <label for="rem-credit">Add "Drafted with Late Pay Desk (free): latepaydesk.vibe-research.net"</label></p>
<button class="btn-tool" type="submit">Write the reminder</button>
<div id="rem-error" role="alert" hidden></div>
</form>
<section class="tool-result" id="rem-result" hidden aria-labelledby="rem-result-h">
<h2 id="rem-result-h">Your reminder <span id="rem-tone-tag" class="tone"></span></h2>
<p class="small" id="rem-why"></p>
<p class="tool-note" id="rem-note" hidden></p>
<div class="email" aria-live="polite">
<p class="subj"><span>Subject:</span> <span id="rem-subject" class="subj-text"></span></p>
<pre id="rem-body"></pre>
</div>
<p class="btn-row"><button type="button" class="copy" id="rem-copy">Copy subject and email</button> <button type="button" class="copy" id="rem-copy-body">Copy email only</button></p>
<p class="small">Read it once before sending, and add how to pay (a link or bank details) if the invoice does not already say.</p>
{tool_cta("payment-reminder-generator")}
</section>"""


def form_schedule() -> str:
    return f"""<form class="tool-form" id="sch-form" novalidate>
<fieldset>
<legend>The invoice</legend>
<div class="grid">
<div class="field"><label for="sch-date">Invoice date</label><input id="sch-date" type="date" data-today required></div>
<div class="field"><label for="sch-terms">Payment terms</label><select id="sch-terms"><option value="7">Net 7</option><option value="14">Net 14</option><option value="30" selected>Net 30</option><option value="60">Net 60</option><option value="0">Due on receipt</option><option value="custom">Custom number of days</option></select></div>
<div class="field" id="sch-custom-wrap"><label for="sch-custom">Days until due</label><input id="sch-custom" type="number" min="0" max="365" step="1" inputmode="numeric" placeholder="45"></div>
<div class="field wide"><label for="sch-label">Invoice number or client <span class="opt">(optional, for the calendar titles)</span></label><input id="sch-label" autocomplete="off" placeholder="INV-0042 Acme"></div>
</div>
</fieldset>
<button class="btn-tool" type="submit">Build the schedule</button>
<div id="sch-error" role="alert" hidden></div>
</form>
<section class="tool-result" id="sch-result" hidden aria-labelledby="sch-result-h">
<h2 id="sch-result-h">Your follow-up dates</h2>
<p>Due date: <strong id="sch-due"></strong></p>
<ol class="schedule" id="sch-list"></ol>
<p class="btn-row"><button type="button" class="copy" id="sch-ics">Download calendar file (.ics)</button></p>
<p class="small">All-day reminders for you only. The file is made in your browser. When the client pays, delete the rest.</p>
{tool_cta("invoice-follow-up-schedule")}
</section>"""


def form_final_notice() -> str:
    steps = "\n".join(
        f'<p class="check"><input type="checkbox" name="fin-step" id="fin-step-{k}" value="{k}"> <label for="fin-step-{k}">{esc(label)}</label></p>'
        for k, label in tc.FINAL_NOTICE_STEPS
    )
    return f"""<form class="tool-form" id="fin-form" novalidate>
<fieldset>
<legend>Who and what</legend>
<div class="grid">
<div class="field"><label for="fin-business">Your business name</label><input id="fin-business" autocomplete="organization" placeholder="Rivera Design"></div>
<div class="field"><label for="fin-client">Client name</label><input id="fin-client" autocomplete="off" placeholder="Acme Ltd"></div>
<div class="field wide"><label for="fin-invoices">Invoice number(s) <span class="opt">(separate several with commas)</span></label><input id="fin-invoices" autocomplete="off" placeholder="INV-0042, INV-0047"></div>
<div class="field"><label for="fin-amount">Amount owed <span class="opt">(total)</span></label><input id="fin-amount" inputmode="decimal" autocomplete="off" placeholder="1850.00" required></div>
<div class="field"><label for="fin-currency">Currency</label><select id="fin-currency">{currency_options(other=True)}</select></div>
<div class="field" id="fin-other-wrap"><label for="fin-currency-other">Currency code</label><input id="fin-currency-other" maxlength="3" autocomplete="off" placeholder="SEK"></div>
</div>
</fieldset>
<fieldset>
<legend>Dates and reminders</legend>
<div class="grid">
<div class="field"><label for="fin-due">Original due date <span class="opt">(the earliest, if several)</span></label><input id="fin-due" type="date" required></div>
<div class="field"><label for="fin-today">Date of this letter</label><input id="fin-today" type="date" data-today required></div>
<div class="field"><label for="fin-sent">Reminders already sent</label><select id="fin-sent"><option value="0">None yet</option><option value="1">1</option><option value="2" selected>2</option><option value="3">3</option><option value="4">4</option><option value="5">5</option><option value="6">6</option></select></div>
<div class="field"><label for="fin-last">Date of your last reminder <span class="opt">(optional)</span></label><input id="fin-last" type="date"></div>
<div class="field"><label for="fin-payby">Final pay-by date <span class="opt">(7 days out by default)</span></label><input id="fin-payby" type="date" required></div>
<div class="field"><label for="fin-how">How to pay <span class="opt">(optional)</span></label><input id="fin-how" autocomplete="off" placeholder="Bank details are on the invoice"></div>
</div>
</fieldset>
<fieldset>
<legend>What happens if it is not paid</legend>
<p class="small">The letter states only the steps you tick. Leave them all unticked to set the date without stating a consequence.</p>
{steps}
<p class="check"><input type="checkbox" id="fin-plan" checked> <label for="fin-plan">Offer to agree a payment plan</label></p>
</fieldset>
<p class="note-law">{esc(tc.FINAL_NOTICE_NOTE)}</p>
<button class="btn-tool" type="submit">Write the final notice</button>
<div id="fin-error" role="alert" hidden></div>
</form>
<section class="tool-result" id="fin-result" hidden aria-labelledby="fin-result-h">
<h2 id="fin-result-h">Your final notice <span class="tone tone-final">final</span></h2>
<p class="tool-note" id="fin-warn" hidden></p>
<div class="email" aria-live="polite">
<p class="subj"><span>Email subject:</span> <span id="fin-subject" class="subj-text"></span></p>
<pre id="fin-letter"></pre>
</div>
<p class="btn-row"><button type="button" class="copy" id="fin-copy">Copy letter</button> <button type="button" class="copy" id="fin-copy-subject">Copy subject</button> <button type="button" class="copy" id="fin-txt">Download as .txt</button></p>
<p class="small">{esc(tc.FINAL_NOTICE_NOTE)} Read it once before sending.</p>
<p class="toollink">Next step: if the pay-by date passes with no payment, <a href="/tools/demand-letter-generator/">write a formal demand letter</a>.</p>
{tool_cta("final-notice-letter")}
</section>"""


def form_payment_terms() -> str:
    methods = "\n".join(
        f'<p class="check"><input type="checkbox" name="trm-method" id="trm-method-{k}" value="{k}"{" checked" if k == "bank" else ""}> <label for="trm-method-{k}">{esc(label)}</label></p>'
        for k, label in tc.PAYMENT_METHODS
    )
    return f"""<form class="tool-form" id="trm-form" novalidate>
<fieldset>
<legend>When payment is due</legend>
<div class="grid">
<div class="field"><label for="trm-net">Payment terms</label><select id="trm-net"><option value="0">Due on receipt</option><option value="7">Net 7</option><option value="14">Net 14</option><option value="15">Net 15</option><option value="30" selected>Net 30</option><option value="45">Net 45</option><option value="60">Net 60</option><option value="custom">Custom number of days</option></select></div>
<div class="field" id="trm-custom-wrap"><label for="trm-custom">Days until due</label><input id="trm-custom" type="number" min="0" max="365" step="1" inputmode="numeric" placeholder="21"></div>
<div class="field"><label for="trm-deposit">Deposit before work starts <span class="opt">(%, optional)</span></label><input id="trm-deposit" inputmode="decimal" autocomplete="off" placeholder="0"></div>
</div>
</fieldset>
<fieldset>
<legend>Early payment discount <span class="opt">(optional)</span></legend>
<div class="grid">
<div class="field"><label for="trm-disc">Discount <span class="opt">(%)</span></label><input id="trm-disc" inputmode="decimal" autocomplete="off" placeholder="2"></div>
<div class="field"><label for="trm-disc-days">If paid within <span class="opt">(days)</span></label><input id="trm-disc-days" type="number" min="1" max="364" step="1" inputmode="numeric" placeholder="10"></div>
</div>
</fieldset>
<fieldset>
<legend>Late fee <span class="opt">(optional, your own rate)</span></legend>
<div class="grid">
<div class="field"><label for="trm-flat">Flat late fee <span class="opt">(amount)</span></label><input id="trm-flat" inputmode="decimal" autocomplete="off" placeholder="0"></div>
<div class="field"><label for="trm-currency">Currency</label><select id="trm-currency">{currency_options()}</select></div>
<div class="field"><label for="trm-pct">Interest, % per month <span class="opt">(simple)</span></label><input id="trm-pct" inputmode="decimal" autocomplete="off" placeholder="0"></div>
</div>
<p class="note-law">Use the rate you have agreed or will agree with the client; rules vary by place.</p>
</fieldset>
<fieldset>
<legend>Accepted payment methods</legend>
{methods}
<div class="grid"><div class="field wide"><label for="trm-other">Other methods <span class="opt">(optional, separate with commas)</span></label><input id="trm-other" autocomplete="off" placeholder="Wise, Venmo"></div></div>
</fieldset>
<button class="btn-tool" type="submit">Write the payment terms</button>
<div id="trm-error" role="alert" hidden></div>
</form>
<section class="tool-result" id="trm-result" hidden aria-labelledby="trm-result-h">
<h2 id="trm-result-h">Your payment terms</h2>
<div class="email" aria-live="polite">
<pre id="trm-block"></pre>
</div>
<p class="btn-row"><button type="button" class="copy" id="trm-copy">Copy payment terms</button></p>
<label for="trm-line" class="label-strong">One-line version</label>
<textarea id="trm-line" rows="3" readonly></textarea>
<p class="btn-row"><button type="button" class="copy" id="trm-copy-line">Copy one line</button></p>
<p class="small">Put the same terms in your contract and on every invoice, so the client sees them before the work starts.</p>
{tool_cta("payment-terms-generator")}
</section>"""


def form_demand_letter() -> str:
    steps = "\n".join(
        f'<p class="check"><input type="radio" name="dmd-step" id="dmd-step-{k}" value="{k}"> <label for="dmd-step-{k}">{esc(label)}</label></p>'
        for k, label in tc.DEMAND_STEPS
    )
    methods = "\n".join(
        f'<p class="check"><input type="checkbox" name="dmd-method-pay" id="dmd-pay-{k}" value="{k}"{" checked" if k == "bank" else ""}> <label for="dmd-pay-{k}">{esc(label)}</label></p>'
        for k, label in tc.PAYMENT_METHODS
    )
    return f"""<form class="tool-form" id="dmd-form" novalidate>
<fieldset>
<legend>Who and what</legend>
<div class="grid">
<div class="field"><label for="dmd-sender">Your name</label><input id="dmd-sender" autocomplete="name" placeholder="Alex Rivera"></div>
<div class="field"><label for="dmd-business">Your business name <span class="opt">(optional)</span></label><input id="dmd-business" autocomplete="organization" placeholder="Rivera Design"></div>
<div class="field"><label for="dmd-client">Client</label><input id="dmd-client" autocomplete="off" placeholder="Acme Ltd"></div>
<div class="field"><label for="dmd-email">Client email <span class="opt">(optional, for the email button)</span></label><input id="dmd-email" type="email" autocomplete="off" placeholder="accounts@acme.example"></div>
<div class="field wide"><label for="dmd-invoice">Invoice number</label><input id="dmd-invoice" autocomplete="off" placeholder="INV-0042"></div>
<div class="field"><label for="dmd-amount">Invoice amount</label><input id="dmd-amount" inputmode="decimal" autocomplete="off" placeholder="1850.00" required></div>
<div class="field"><label for="dmd-currency">Currency</label><select id="dmd-currency">{currency_options(other=True)}</select></div>
<div class="field" id="dmd-other-wrap"><label for="dmd-currency-other">Currency code</label><input id="dmd-currency-other" maxlength="3" autocomplete="off" placeholder="SEK"></div>
</div>
</fieldset>
<fieldset>
<legend>Dates</legend>
<div class="grid">
<div class="field"><label for="dmd-due">Original due date</label><input id="dmd-due" type="date" required></div>
<div class="field"><label for="dmd-today">Date of this letter</label><input id="dmd-today" type="date" data-today required></div>
<div class="field"><label for="dmd-final">Date of your final notice <span class="opt">(optional)</span></label><input id="dmd-final" type="date"></div>
<div class="field"><label for="dmd-deadline">Payment deadline <span class="opt">(10 days out by default)</span></label><input id="dmd-deadline" type="date" required></div>
</div>
<p class="small" id="dmd-days" aria-live="polite"></p>
</fieldset>
<fieldset>
<legend>Late fee <span class="opt">(optional, only if your contract sets one)</span></legend>
<div class="grid">
<div class="field"><label for="dmd-flat">Flat late fee <span class="opt">(amount)</span></label><input id="dmd-flat" inputmode="decimal" autocomplete="off" placeholder="0"></div>
<div class="field"><label for="dmd-pct">Interest, % per month <span class="opt">(simple)</span></label><input id="dmd-pct" inputmode="decimal" autocomplete="off" placeholder="0"></div>
<div class="field wide"><label for="dmd-method">Count the percentage</label><select id="dmd-method"><option value="daily">By the day</option><option value="months">Per full 30 days late</option></select></div>
</div>
</fieldset>
<fieldset>
<legend>How to pay</legend>
{methods}
<div class="grid">
<div class="field"><label for="dmd-other-methods">Other methods <span class="opt">(optional, separate with commas)</span></label><input id="dmd-other-methods" autocomplete="off" placeholder="Wise"></div>
<div class="field"><label for="dmd-details">Payment details <span class="opt">(optional)</span></label><input id="dmd-details" autocomplete="off" placeholder="Bank details are on the invoice"></div>
</div>
</fieldset>
<fieldset>
<legend>Your next step if it is still unpaid</legend>
<p class="small">Choose one. The letter states only this step, so pick one you are ready and allowed to take.</p>
{steps}
</fieldset>
<p class="note-law">{esc(tc.DEMAND_NOTE)}</p>
<button class="btn-tool" type="submit">Write the demand letter</button>
<div id="dmd-error" role="alert" hidden></div>
</form>
<section class="tool-result" id="dmd-result" hidden aria-labelledby="dmd-result-h">
<h2 id="dmd-result-h">Your demand letter</h2>
<p class="tool-note" id="dmd-warn" hidden></p>
<dl class="figures">
<div><dt>Days overdue</dt><dd id="dmd-days-out"></dd></div>
<div><dt>Late fee to date</dt><dd id="dmd-fee-out"></dd></div>
<div><dt>Total due</dt><dd id="dmd-total-out"></dd></div>
</dl>
<div class="email" aria-live="polite">
<p class="subj"><span>Email subject:</span> <span id="dmd-subject" class="subj-text"></span></p>
<pre id="dmd-letter"></pre>
</div>
<p class="btn-row"><button type="button" class="copy" id="dmd-copy">Copy letter</button> <button type="button" class="copy" id="dmd-copy-subject">Copy subject</button> <button type="button" class="copy" id="dmd-txt">Download as .txt</button> <a class="copy" id="dmd-mailto" href="mailto:">Open in my email app</a></p>
<p class="small">The email button only opens your own mail app with the letter filled in. This site never sends email. {esc(tc.DEMAND_NOTE)}</p>
{tool_cta("demand-letter-generator")}
</section>"""


def card_question(q: dict) -> str:
    """One question of the client card. Codes and wording come from _src/card.js (a test checks)."""
    key = q["key"]
    hint = f'<p class="card-hint">{esc(q["hint"])}</p>' if q.get("hint") else ""
    if q.get("options"):
        opts = "".join(
            f'<label class="card-opt{" unsure" if code == "ns" else ""}"><input type="radio" name="card-{key}" value="{code}"><span>{esc(label)}</span></label>'
            for code, label in q["options"])
    else:
        opts = ('<label class="visually-hidden" for="card-inbox">Invoice email address</label>'
                '<input id="card-inbox" type="email" maxlength="100" autocomplete="off" placeholder="invoices@company.example">'
                '<label class="card-opt unsure"><input type="checkbox" id="card-inbox-ns"><span>Not sure yet</span></label>')
    return f"""<fieldset class="card-q">
<legend>{esc(q['ask'])}</legend>
{hint}<div class="card-opts">{opts}</div>
</fieldset>"""


def form_before_i_start() -> str:
    questions = "\n".join(card_question(q) for q in tc.CARD_QUESTIONS)
    return f"""<div id="card" class="js-only">
<div class="card-bad" id="card-bad" role="alert" hidden><p><strong>This card link is damaged or incomplete, so it was not opened.</strong> Ask the person who sent it for a new copy.</p></div>

<div class="on-create">
<form class="tool-form" id="card-form" novalidate>
<fieldset>
<legend>Make a card for your client</legend>
<div class="grid">
<div class="field"><label for="card-name">Your first name or business name <span class="opt">(optional)</span></label><input id="card-name" maxlength="40" autocomplete="off" placeholder="Rivera Design"></div>
<div class="field"><label for="card-project">Project name <span class="opt">(optional)</span></label><input id="card-project" maxlength="60" autocomplete="off" placeholder="Website refresh"></div>
</div>
</fieldset>
<div class="card-preview" aria-label="Preview of the card">
<p class="card-kicker">What your client will see</p>
<p class="card-title">A quick invoice check before the work starts.</p>
<p id="card-preview-for" hidden></p>
<ol id="card-preview-list"></ol>
</div>
<button class="btn-tool" type="submit">Get the link</button>
</form>
<section class="tool-result" id="card-share" hidden aria-labelledby="card-share-h">
<h2 id="card-share-h" tabindex="-1">Send this link to your client</h2>
<label for="card-link" class="label-strong">Card link</label>
<input class="card-field" id="card-link" readonly>
<p class="btn-row"><button type="button" class="copy" id="card-copy">Copy link</button> <a class="copy" id="card-mail" href="mailto:">Open in my email app</a> <button type="button" class="copy" id="card-native" hidden>Share</button></p>
<p class="card-status" id="card-share-status" role="status"></p>
<p class="card-note">The link holds only the names you typed above. Anyone with the link can read them. The email button opens a draft with no recipient. We never send email.</p>
</section>
<section class="card-box" aria-labelledby="card-paste-h">
<h2 id="card-paste-h">Got their answers back?</h2>
<form id="card-paste-form" novalidate>
<label for="card-paste" class="label-strong">Paste the text or the reply link</label>
<textarea id="card-paste" rows="4" maxlength="6000" autocomplete="off"></textarea>
<button type="submit" class="copy">Make the checklist</button>
<p class="card-status" id="card-paste-status" role="status"></p>
</form>
</section>
{tool_cta("before-i-start")}
</div>

<div class="on-ask">
<h1>A quick invoice check before the work starts.</h1>
<p class="card-for" id="card-ask-for" hidden></p>
<p>Five taps for whoever handles invoices. Skip anything you do not know; it goes back as Not sure yet.</p>
<form class="tool-form" id="card-answer-form" novalidate>
{questions}
<button type="button" class="btn-tool" id="card-send-text">Send these back: copy as text</button>
<button type="button" class="copy" id="card-send-link">Copy a reply link</button>
<p class="card-status" id="card-answer-status" role="status"></p>
<div id="card-sent" hidden>
<label for="card-out" class="label-strong">What you are sending back</label>
<textarea id="card-out" class="card-field" rows="8" readonly></textarea>
</div>
<p class="card-note">Copy one, then paste it into your reply. Your answers do not reach this website: they stay in what you copy, and anyone who has it can read them. <a href="/privacy/">Privacy</a></p>
</form>
<p class="card-note">Do you hire other freelancers? <a href="/tools/before-i-start/">Send them this free card.</a></p>
</div>

<div class="on-answers">
<h1>Invoice checklist for this client</h1>
<p class="card-for" id="card-list-for" hidden></p>
<form class="tool-form no-print" onsubmit="return false" novalidate>
<div class="grid">
<div class="field"><label for="card-date">Invoice date</label><input id="card-date" type="date"></div>
<div class="field"><label for="card-terms">Your payment terms</label><select id="card-terms"><option value="0">Due on receipt</option><option value="7">Net 7</option><option value="14">Net 14</option><option value="15">Net 15</option><option value="30" selected>Net 30</option><option value="45">Net 45</option><option value="60">Net 60</option><option value="custom">Custom number of days</option></select></div>
<div class="field" id="card-custom-wrap" hidden><label for="card-custom">Days until due</label><input id="card-custom" type="number" min="0" max="365" step="1" inputmode="numeric" placeholder="21"></div>
<div class="field" id="card-clock-wrap" hidden><label for="card-clock" id="card-clock-label">Date the client receives it</label><input id="card-clock" type="date"></div>
</div>
<p class="card-status bad" id="card-list-error" role="alert"></p>
</form>
<section class="tool-result" id="card-list-body" aria-labelledby="card-list-h">
<h2 id="card-list-h" tabindex="-1">Before you send the invoice</h2>
<ol class="card-items" id="card-items"></ol>
<h3 class="card-asks-h">Still worth asking</h3>
<ul id="card-asks"></ul>
<p class="btn-row no-print"><button type="button" class="copy" id="card-list-copy">Copy checklist</button> <button type="button" class="copy" id="card-print">Print</button></p>
<p class="card-status no-print" id="card-list-status" role="status"></p>
<textarea id="card-list-out" class="card-field no-print" rows="10" readonly hidden aria-label="Checklist text"></textarea>
<p class="card-note">Check that the inbox really belongs to your client before you send anything to it. These are common accounts payable practices and vary by company. Your contract comes first. Not legal advice.</p>
</section>
<div class="card-box no-print">
<h2>Next steps</h2>
<ul>
<li><a href="/tools/payment-terms-generator/">Write payment terms that match these answers</a></li>
<li><a href="/tools/invoice-follow-up-schedule/">Plan the follow-up dates for this invoice</a></li>
<li><a href="/tools/payment-reminder-generator/">Write a reminder if it goes quiet</a></li>
<li><a href="/tools/before-i-start/">Make a card for another client</a></li>
</ul>
<p class="card-note">This page keeps nothing. Save the reply link or copy the checklist if you want it later.</p>
</div>
</div>
</div>"""


TOOL_FORMS = {
    "before-i-start": form_before_i_start,
    "late-fee-calculator": form_late_fee,
    "payment-reminder-generator": form_reminder,
    "invoice-follow-up-schedule": form_schedule,
    "final-notice-letter": form_final_notice,
    "payment-terms-generator": form_payment_terms,
    "demand-letter-generator": form_demand_letter,
}


def render_tool(t: dict) -> str:
    url = f"{SITE}/tools/{t['slug']}/"
    app = {
        "@context": "https://schema.org",
        "@type": "WebApplication",
        "name": t["app_name"],
        "url": url,
        "description": t["app_desc"],
        "applicationCategory": "BusinessApplication",
        "operatingSystem": "Any",
        "browserRequirements": "Requires JavaScript",
        "isAccessibleForFree": True,
        "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
    }
    ld = jsonld_block(app) + f'<script type="application/ld+json">\n{faq_jsonld(t["faq"])}\n</script>\n'
    intro = "\n".join(f"<p>{esc(x)}</p>" for x in t["intro"])
    explainer = "\n".join(f"<p>{x}</p>" for x in t["explainer"])
    others = "\n".join(f'<li><a href="/tools/{o["slug"]}/">{esc(o["short"])}</a></li>'
                       for o in tc.TOOLS if o["slug"] != t["slug"])
    by_slug = {p["slug"]: p for p in content.PAGES}
    tpls = "\n".join(f'<li><a href="/templates/{s}">{esc(by_slug[s]["short"])}</a></li>'
                     for s in t["related_templates"])
    is_card = t["slug"] == "before-i-start"
    # The card page shows its introduction and explanation only to the person making a card.
    create, end = ('<div class="on-create">', "</div>") if is_card else ("", "")
    privacy = (f'<p class="small privacy-line">{esc(t["privacy_line"])} <a href="/privacy/">Privacy</a></p>'
               if t.get("privacy_line") else PRIVACY_LINE)
    after_form = f'<p class="toollink">{t["after_form"]}</p>' if t.get("after_form") else ""
    scripts = CARD_SCRIPTS if is_card else ""
    return f"""{tools_head(t['title'], t['description'], f"tools/{t['slug']}/", (CARD_HEAD if is_card else "") + ld)}
<body>
<div class="wrap">
{tools_header()}
<main class="tool">
<p class="crumbs"><a href="/">Home</a> / <a href="/tools/">Free tools</a></p>
{create}<h1>{esc(t['h1'])}</h1>
<div class="intro">
{intro}
</div>
{privacy}
{end}{NOSCRIPT}
{TOOL_FORMS[t['slug']]()}
{after_form}
{share_block(t)}
{create}<section aria-labelledby="explain-h">
<h2 id="explain-h">{esc(t['explainer_title'])}</h2>
{explainer}
</section>
{faq_html(t['faq'])}
<nav class="more" aria-labelledby="more-h">
<h2 id="more-h">More free tools and templates</h2>
<ul>
{others}
{tpls}
<li><a href="/templates/">All payment reminder templates</a></li>
</ul>
</nav>
{end}</main>
{tools_footer()}
</div>
<script src="/tools/tools.js"></script>
<script src="/tools/tools-ui.js"></script>
{scripts}</body>
</html>
"""


def render_tools_hub() -> str:
    h = tc.HUB
    ld = f'<script type="application/ld+json">\n{faq_jsonld(h["faq"])}\n</script>\n'
    cards = "\n".join(
        f"""<li class="hub-card"><a href="/tools/{t['slug']}/"><strong>{esc(t['short'])}</strong></a>
<p>{esc(t['card'])}</p></li>"""
        for t in tc.TOOLS
    )
    intro = "\n".join(f"<p>{esc(x)}</p>" for x in h["intro"])
    return f"""{tools_head(h['title'], h['description'], "tools/", ld + OFFER_ASSETS + chr(10))}
<body>
<div class="wrap">
{tools_header()}
<main>
<p class="crumbs"><a href="/">Home</a> / Free tools</p>
<h1>{esc(h['h1'])}</h1>
<div class="intro">
{intro}
</div>
<ul class="hub">
{cards}
</ul>
<p class="toollink">Prefer to write it yourself? The <a href="/templates/">payment reminder templates</a> use the same friendly, firm and final wording.</p>
{offer_section("tools-hub-pro")}
{faq_html(h['faq'])}
<aside class="tool-cta">
<p><strong>Want this to remember every client and promise?</strong> <a href="/#cli">Get the free CLI</a>, or <a data-waitlist href="/?ref=tools-hub#waitlist">join the waitlist for the hosted version</a>.</p>
</aside>
</main>
{tools_footer()}
</div>
<script src="/tools/tools.js"></script>
<script src="/tools/tools-ui.js"></script>
{OFFER_SCRIPT}
</body>
</html>
"""


def tool_links_block() -> str:
    links = "\n".join(
        f'      <li><a href="tools/{t["slug"]}/">{esc(t["short"])}</a></li>' for t in tc.TOOLS
    )
    return f'    <ul class="tpl-links">\n{links}\n      <li><a href="tools/">All free tools</a></li>\n    </ul>'


def write_tools() -> list[Path]:
    TOOLS_DIR.mkdir(parents=True, exist_ok=True)
    written = []
    for name in ("tools.js", "tools-ui.js", "card.js", "card-ui.js", "card.css"):
        shutil.copyfile(HERE / "_src" / name, TOOLS_DIR / name)
        written.append(TOOLS_DIR / name)
    for t in tc.TOOLS:
        d = TOOLS_DIR / t["slug"]
        d.mkdir(exist_ok=True)
        (d / "index.html").write_text(render_tool(t))
        written.append(d / "index.html")
    (TOOLS_DIR / "index.html").write_text(render_tools_hub())
    written.append(TOOLS_DIR / "index.html")
    return written


def add_visit_script() -> None:
    """Put the anonymous arrival counter (_src/visit.js) on every built page except the 404."""
    shutil.copyfile(HERE / "_src" / "visit.js", OUT / "visit.js")
    tag = '<script src="/visit.js" defer></script>\n</body>'
    for f in OUT.rglob("*.html"):
        html = f.read_text()
        if f.name != "404.html" and "/visit.js" not in html:
            f.write_text(html.replace("</body>", tag, 1))


def main() -> None:
    TPL_DIR.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "_src" / "site.css", TPL_DIR / "site.css")
    written = []
    for name in ("offer.js", "offer.css", "hero.js"):
        shutil.copyfile(HERE / "_src" / name, OUT / name)
        written.append(OUT / name)
    for p in content.PAGES:
        f = TPL_DIR / f"{p['slug']}.html"
        f.write_text(render_page(p))
        written.append(f)
    (TPL_DIR / "index.html").write_text(render_index())
    (OUT / "index.html").write_text(render_landing())
    (OUT / "sitemap.xml").write_text(render_sitemap())
    (OUT / "robots.txt").write_text(render_robots())
    # no-transform stops Cloudflare from adding its Web Analytics script, which the privacy page rules out.
    (OUT / "_headers").write_text("/*\n  Cache-Control: public, max-age=0, must-revalidate, no-transform\n")
    (OUT / "404.html").write_text(render_404())
    (OUT / "privacy").mkdir(exist_ok=True)
    (OUT / "privacy" / "index.html").write_text(render_privacy())
    written += write_tools()
    add_visit_script()
    written += [TPL_DIR / "index.html", OUT / "index.html", OUT / "sitemap.xml", OUT / "robots.txt", OUT / "404.html", OUT / "privacy" / "index.html"]
    for f in written:
        print(f.relative_to(ROOT))



if __name__ == "__main__":
    main()
