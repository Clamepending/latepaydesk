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

BRAND = json.loads((ROOT / "brand.json").read_text())
NAME = BRAND["name"]
CLI = BRAND["cli_cmd"]
SITE = BRAND["site_url"].rstrip("/")
REPO = BRAND["repo_url"].rstrip("/")
PLACEHOLDER = bool(BRAND.get("site_url_is_placeholder"))
OUT = ROOT / "site"
TPL_DIR = OUT / "templates"
LASTMOD = "2026-12-19"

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
<nav><a href="./">All templates</a> <a href="../#cli">Free CLI</a> <a href="../#waitlist">Waitlist</a></nav>
</header>"""


def footer() -> str:
    return f"""<footer>
<p class="legal">{esc(content.LEGAL_NOTE)}</p>
<p>{esc(NAME)}. A small independent tool, not affiliated with Anthropic or any accounting or payments company. <a href="../">Home</a> · <a href="./">Templates</a></p>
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
              .replace("{{NAME}}", esc(NAME))
              .replace("{{CLI}}", esc(CLI))
              .replace("{{REPO_URL}}", esc(REPO))
              .replace("{{SITE_URL}}", esc(SITE)))
    assert "{{" not in out, "unreplaced token in landing source"
    return out


def render_sitemap() -> str:
    paths = ["", "templates/", "privacy/"] + [f"templates/{p['slug']}" for p in content.PAGES]
    urls = "\n".join(
        f"  <url><loc>{esc(SITE)}/{p}</loc><lastmod>{LASTMOD}</lastmod></url>" for p in paths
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
<p><a href="/">Go to the {esc(NAME)} home page</a> or browse the <a href="/templates/">payment reminder templates</a>.</p>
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
<nav><a href="/templates/">Templates</a> <a href="/#cli">Free CLI</a> <a href="/#waitlist">Waitlist</a></nav>
</header>
<main class="legaldoc">
{body}
</main>
<footer>
<p>{esc(NAME)}. <a href="/">Home</a> · <a href="/templates/">Templates</a></p>
<!-- Generated by landing/build.py from docs/PRIVACY.md. Edit that, not this file. -->
</footer>
</div>
</body>
</html>
"""


def main() -> None:
    TPL_DIR.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "_src" / "site.css", TPL_DIR / "site.css")
    written = []
    for p in content.PAGES:
        f = TPL_DIR / f"{p['slug']}.html"
        f.write_text(render_page(p))
        written.append(f)
    (TPL_DIR / "index.html").write_text(render_index())
    (OUT / "index.html").write_text(render_landing())
    (OUT / "sitemap.xml").write_text(render_sitemap())
    (OUT / "robots.txt").write_text(render_robots())
    (OUT / "404.html").write_text(render_404())
    (OUT / "privacy").mkdir(exist_ok=True)
    (OUT / "privacy" / "index.html").write_text(render_privacy())
    written += [TPL_DIR / "index.html", OUT / "index.html", OUT / "sitemap.xml", OUT / "robots.txt", OUT / "404.html", OUT / "privacy" / "index.html"]
    for f in written:
        print(f.relative_to(ROOT))


if __name__ == "__main__":
    main()
