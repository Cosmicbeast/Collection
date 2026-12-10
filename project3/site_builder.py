"""
Prompt-driven site builder (the "secondary bot").

Reads the scraper output (all_pages.json) and generates a small static website:
  - one HTML page per scraped page, with a sidebar of all sections, an "On this page" list,
    and previous/next links
  - internal links rewritten to point at the new pages
  - minimal styling and almost no animation (only a short colour fade on hover)
  - optionally uses Claude to (a) rewrite/improve each page's content following your prompt and
    (b) generate the stylesheet from your design prompt

Setup:
    pip install anthropic markdown
    export ANTHROPIC_API_KEY=...        (Windows PowerShell: $env:ANTHROPIC_API_KEY="...")

Usage:
    python site_builder.py --data scraped --out site \
        --prompt "Plain, calm reading experience. Add a short summary at the top of each page."

    python site_builder.py --data scraped --out site --no-llm     # no API: render scraped text as-is

Then open site/index.html in your browser.
Improved text is cached in site/_improved/ so re-runs don't pay for pages already done (--force to redo).
"""
import argparse
import json
import re
from pathlib import Path
from urllib.parse import urldefrag

import markdown

DEFAULT_PROMPT = (
    "Clean, calm reading experience. Plenty of white space, readable typography, no decorative "
    "animation. Make each page easier to learn from: clear headings, short paragraphs, and a short "
    "'Key takeaways' list at the top."
)

REWRITE_SYSTEM = """You edit technical documentation pages for a new learning website.
You receive one page as Markdown plus the site owner's instructions.

Rules:
- Rewrite in your own words for clarity; do not copy sentences verbatim from the source.
- Keep every fact, concept, heading level, code block, table and link. Do not remove sections.
- Never invent facts, numbers, names or URLs. If the source is unclear, keep it as written.
- Keep link URLs exactly as given.
- You may split long paragraphs, add a short "Key takeaways" list (3-5 bullets) after the title,
  and tidy awkward wording, if the owner's instructions ask for it.
- Output only the final Markdown. No preamble, no code fence around the whole thing."""

CSS_SYSTEM = """You write one CSS stylesheet for a documentation site. Return only CSS, no code fence.
The HTML uses exactly these elements/classes: body, .layout, .sidebar (with .brand, nav a, nav a.current),
.content, article (h1-h4, p, ul, ol, li, pre, code, table, blockquote, a, img), .toc-rail (.toc),
.pager (a.prev, a.next), footer.
Constraints: support light and dark via prefers-color-scheme; responsive (sidebar stacks above content
under 800px); body font-size >= 16px; line-height >= 1.6; max reading width ~72ch.
Animation: none, except an optional colour transition of at most 150ms on links.
Include @media (prefers-reduced-motion: reduce) { * { transition: none !important; } }."""

FALLBACK_CSS = """
:root{--bg:#fff;--fg:#1f2328;--muted:#656d76;--line:#d8dee4;--accent:#0b5fff;--code:#f4f6f8}
@media (prefers-color-scheme:dark){:root{--bg:#111418;--fg:#e6e8eb;--muted:#9aa4af;--line:#2a3038;--accent:#7aa7ff;--code:#1a1f26}}
*{box-sizing:border-box}
html{scroll-behavior:auto}
body{margin:0;background:var(--bg);color:var(--fg);font:17px/1.7 system-ui,-apple-system,Segoe UI,Roboto,sans-serif}
a{color:var(--accent);text-decoration:none;transition:color .15s}
a:hover{text-decoration:underline}
.layout{display:grid;grid-template-columns:260px minmax(0,1fr) 220px;min-height:100vh}
.sidebar{border-right:1px solid var(--line);padding:24px 16px;position:sticky;top:0;height:100vh;overflow:auto}
.sidebar .brand{display:block;font-weight:700;font-size:1.1rem;margin-bottom:16px;color:var(--fg)}
.sidebar nav a{display:block;padding:6px 10px;border-radius:6px;color:var(--muted);font-size:.95rem}
.sidebar nav a.current{background:var(--code);color:var(--fg);font-weight:600}
.content{padding:32px 40px;max-width:calc(72ch + 80px);width:100%}
article h1{font-size:2rem;line-height:1.25;margin:.2em 0 .6em}
article h2{margin-top:2em;padding-top:.4em;border-top:1px solid var(--line)}
article img{max-width:100%;height:auto}
pre{background:var(--code);padding:14px;border-radius:8px;overflow:auto}
code{background:var(--code);padding:.1em .35em;border-radius:4px;font-size:.9em}
pre code{background:none;padding:0}
table{border-collapse:collapse;width:100%;margin:1em 0}
th,td{border:1px solid var(--line);padding:8px 10px;text-align:left}
blockquote{margin:1em 0;padding:.2em 1em;border-left:3px solid var(--line);color:var(--muted)}
.toc-rail{padding:32px 16px;position:sticky;top:0;height:100vh;overflow:auto;font-size:.85rem;color:var(--muted)}
.toc-rail ul{list-style:none;padding-left:12px;margin:0}
.toc-rail>.toc>ul{padding-left:0}
.toc-rail a{color:var(--muted);display:block;padding:2px 0}
.pager{display:flex;justify-content:space-between;gap:16px;margin-top:48px;padding-top:16px;border-top:1px solid var(--line)}
footer{color:var(--muted);font-size:.85rem;margin-top:32px}
@media(max-width:1000px){.layout{grid-template-columns:240px minmax(0,1fr)}.toc-rail{display:none}}
@media(max-width:800px){.layout{grid-template-columns:1fr}.sidebar{position:static;height:auto;border-right:0;border-bottom:1px solid var(--line)}.content{padding:20px 16px}}
@media(prefers-reduced-motion:reduce){*{transition:none!important}}
"""

PAGE_TEMPLATE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<link rel="stylesheet" href="style.css">
</head>
<body>
<div class="layout">
<aside class="sidebar">
<a class="brand" href="index.html">{site_name}</a>
<nav>
{nav}
</nav>
</aside>
<main class="content">
<article>
{body}
</article>
<div class="pager">{prev}{next}</div>
<footer>{footer}</footer>
</main>
<aside class="toc-rail">{toc}</aside>
</div>
</body>
</html>
"""


def slug(text):
    return re.sub(r"[^A-Za-z0-9]+", "-", text).strip("-").lower()[:60] or "page"


def norm(url):
    return urldefrag(url)[0].rstrip("/")


def strip_source_header(md):
    """The scraper's .md files carry a title/source header; all_pages.json does not, so this is a no-op there."""
    return md


def rewrite_links(md, url_map):
    """Point links that target other scraped pages at the new local pages."""
    def sub(m):
        text, url = m.group(1), m.group(2)
        base, frag = urldefrag(url)
        local = url_map.get(norm(base))
        if local:
            return f"[{text}]({local}{('#' + frag) if frag else ''})"
        return m.group(0)
    return re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", sub, md)


def unfence(text):
    text = text.strip()
    m = re.match(r"^```(?:markdown|md|css)?\n(.*)\n```$", text, re.S)
    return m.group(1).strip() if m else text


def llm(client, model, system, user, max_tokens=8000):
    resp = client.messages.create(
        model=model, max_tokens=max_tokens, system=system,
        messages=[{"role": "user", "content": user}],
    )
    return "".join(b.text for b in resp.content if b.type == "text")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="scraped", help="Folder containing all_pages.json")
    ap.add_argument("--out", default="site")
    ap.add_argument("--prompt", default=DEFAULT_PROMPT, help="Your instructions for content and look")
    ap.add_argument("--site-name", default="Learning Site")
    ap.add_argument("--model", default="claude-sonnet-5-5")
    ap.add_argument("--no-llm", action="store_true", help="Skip the API: render scraped text as-is, default styling")
    ap.add_argument("--force", action="store_true", help="Redo pages even if already improved")
    args = ap.parse_args()

    pages = json.loads((Path(args.data) / "all_pages.json").read_text(encoding="utf-8"))
    out = Path(args.out)
    cache = out / "_improved"
    cache.mkdir(parents=True, exist_ok=True)

    client = None
    if not args.no_llm:
        import anthropic
        client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY

    for i, p in enumerate(pages, 1):
        p["file"] = f"{i:02d}-{slug(p['title'])}.html"
    url_map = {norm(p["url"]): p["file"] for p in pages}

    # ---- stylesheet
    css = FALLBACK_CSS
    if client:
        try:
            css = unfence(llm(client, args.model, CSS_SYSTEM,
                              f"Owner's design instructions:\n{args.prompt}", max_tokens=4000)) or FALLBACK_CSS
        except Exception as e:
            print(f"CSS generation failed ({e}); using default stylesheet")
    (out / "style.css").write_text(css, encoding="utf-8")

    # ---- per-page content
    for i, p in enumerate(pages, 1):
        cached = cache / f"{i:02d}.md"
        if client and cached.exists() and not args.force:
            md = cached.read_text(encoding="utf-8")
            print(f"[{i}/{len(pages)}] cached: {p['title']}")
        elif client:
            print(f"[{i}/{len(pages)}] improving: {p['title']}")
            md = unfence(llm(
                client, args.model, REWRITE_SYSTEM,
                f"Owner's instructions:\n{args.prompt}\n\n--- PAGE MARKDOWN ---\n{p['markdown']}",
            ))
            cached.write_text(md, encoding="utf-8")
        else:
            md = p["markdown"]
        p["final_md"] = rewrite_links(md, url_map)

    # ---- render
    def nav_html(current):
        rows = []
        for q in pages:
            cls = ' class="current"' if q["file"] == current else ""
            rows.append(f'<a href="{q["file"]}"{cls}>{q["title"]}</a>')
        return "\n".join(rows)

    for i, p in enumerate(pages):
        md_text = p["final_md"]
        if not re.match(r"\s*#\s", md_text):          # make sure the page starts with its title
            md_text = f"# {p['title']}\n\n{md_text}"
        conv = markdown.Markdown(extensions=["tables", "fenced_code", "toc", "sane_lists"])
        body = conv.convert(md_text)
        prev_l = f'<a class="prev" href="{pages[i-1]["file"]}">&larr; {pages[i-1]["title"]}</a>' if i > 0 else "<span></span>"
        next_l = f'<a class="next" href="{pages[i+1]["file"]}">{pages[i+1]["title"]} &rarr;</a>' if i < len(pages) - 1 else "<span></span>"
        html_out = PAGE_TEMPLATE.format(
            title=p["title"], site_name=args.site_name, nav=nav_html(p["file"]),
            body=body, prev=prev_l, next=next_l, toc=conv.toc, footer="",
        )
        (out / p["file"]).write_text(html_out, encoding="utf-8")

    # ---- index
    listing = "\n".join(f'<li><a href="{q["file"]}">{q["title"]}</a></li>' for q in pages)
    index_body = f"<h1>{args.site_name}</h1>\n<ul>\n{listing}\n</ul>"
    (out / "index.html").write_text(PAGE_TEMPLATE.format(
        title=args.site_name, site_name=args.site_name, nav=nav_html(""), body=index_body,
        prev="", next="", toc="", footer=""), encoding="utf-8")

    print(f"Done. Open {(out / 'index.html').resolve()}")


if __name__ == "__main__":
    main()