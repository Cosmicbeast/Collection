"""
Public-site scraper with human-like pacing.

Setup (once):
    pip install playwright
    playwright install chromium

Usage:
    # Give it section URLs directly:
    python site_scraper.py --urls https://example.com/system-design https://example.com/databases

    # Or give a start page and let it discover section links from the nav/sidebar:
    python site_scraper.py --start https://example.com --nav-selector "nav a" --max-pages 30

    # Optional: --out my_folder   --headless   --ignore-robots (not recommended)

Output (in the --out folder, default ./scraped):
    NN_<page-title>.md   structured text: headings, paragraphs, lists, tables, code, [text](url) links
    all_pages.json       same content + page URL, title, and every link found
"""
import argparse
import json
import random
import re
import time
import urllib.robotparser
from pathlib import Path
from urllib.parse import urljoin, urlparse

from playwright.sync_api import sync_playwright

# Runs inside the page: walks the DOM and returns structured Markdown + link list.
EXTRACT_JS = r"""
(opts) => {
  const rootSelector = opts.root, exclude = opts.exclude || [];
  const root = document.querySelector(rootSelector) || document.querySelector('main') ||
               document.querySelector('article') || document.body;
  const links = [];
  const SKIP = new Set(['SCRIPT','STYLE','NOSCRIPT','SVG','IFRAME','TEMPLATE']);

  const visible = (el) => {
    if (exclude.some(sel => el.matches(sel))) return false;   // skipped sections
    const s = getComputedStyle(el);
    return s.display !== 'none' && s.visibility !== 'hidden';
  };
  const clean = (t) => t.replace(/\s+/g, ' ');

  function inline(node) {
    let out = '';
    for (const c of node.childNodes) {
      if (c.nodeType === 3) { out += clean(c.textContent); continue; }
      if (c.nodeType !== 1 || SKIP.has(c.tagName.toUpperCase()) || !visible(c)) continue;
      const tag = c.tagName.toLowerCase();
      if (tag === 'a' && c.href) {
        const text = clean(c.textContent).trim();
        if (text) { out += `[${text}](${c.href})`; links.push({text, href: c.href}); }
      } else if (tag === 'code') out += '`' + c.textContent + '`';
      else if (tag === 'strong' || tag === 'b') out += '**' + inline(c).trim() + '**';
      else if (tag === 'em' || tag === 'i') out += '*' + inline(c).trim() + '*';
      else if (tag === 'br') out += '\n';
      else if (tag === 'img') out += c.alt ? `![${c.alt}](${c.src})` : '';
      else out += inline(c);
    }
    return out;
  }

  function block(node, depth = 0) {
    let out = '';
    for (const c of node.childNodes) {
      if (c.nodeType === 3) { const t = clean(c.textContent).trim(); if (t) out += t + '\n\n'; continue; }
      if (c.nodeType !== 1 || SKIP.has(c.tagName.toUpperCase()) || !visible(c)) continue;
      const tag = c.tagName.toLowerCase();
      if (/^h[1-6]$/.test(tag)) {
        const t = inline(c).trim();
        if (t) out += '#'.repeat(+tag[1]) + ' ' + t + '\n\n';
      } else if (tag === 'p') {
        const t = inline(c).trim(); if (t) out += t + '\n\n';
      } else if (tag === 'ul' || tag === 'ol') {
        let i = 1;
        for (const li of c.children) {
          if (li.tagName.toLowerCase() !== 'li') continue;
          const nested = li.querySelectorAll(':scope > ul, :scope > ol');
          const clone = li.cloneNode(true);
          clone.querySelectorAll(':scope > ul, :scope > ol').forEach(n => n.remove());
          const bullet = tag === 'ol' ? `${i++}.` : '-';
          out += '  '.repeat(depth) + bullet + ' ' + inline(clone).trim() + '\n';
          nested.forEach(n => { out += block({childNodes: [n]}, depth + 1).replace(/\n\n$/, '\n'); });
        }
        out += '\n';
      } else if (tag === 'pre') {
        out += '```\n' + c.textContent.replace(/\n$/, '') + '\n```\n\n';
      } else if (tag === 'blockquote') {
        out += block(c).trim().split('\n').map(l => '> ' + l).join('\n') + '\n\n';
      } else if (tag === 'table') {
        const rows = [...c.querySelectorAll('tr')].map(tr =>
          [...tr.children].map(td => inline(td).trim().replace(/\|/g, '\\|')));
        if (rows.length) {
          out += '| ' + rows[0].join(' | ') + ' |\n';
          out += '|' + rows[0].map(() => '---').join('|') + '|\n';
          rows.slice(1).forEach(r => out += '| ' + r.join(' | ') + ' |\n');
          out += '\n';
        }
      } else if (tag === 'img') {
        if (c.alt) out += `![${c.alt}](${c.src})\n\n`;
      } else if (tag === 'a' && !c.querySelector('p,div,h1,h2,h3,h4,h5,h6,ul,ol')) {
        const t = inline(c).trim(); if (t) out += t + '\n\n';
      } else {
        out += block(c, depth);
      }
    }
    return out;
  }

  return { markdown: block(root).replace(/\n{3,}/g, '\n\n').trim(), links };
}
"""


def pause(lo, hi):
    time.sleep(random.uniform(lo, hi))


# Runs in the page: finds text blocks currently on screen that haven't been reported yet,
# outlines them in yellow so you can see what is being "read", and returns their text.
LIVE_JS = r"""
(opts) => {
  const rootSelector = opts.root, exclude = opts.exclude || [];
  const root = document.querySelector(rootSelector) || document.querySelector('main') ||
               document.querySelector('article') || document.body;
  window.__seen = window.__seen || new WeakSet();
  const out = [];
  const vh = window.innerHeight;
  root.querySelectorAll('h1,h2,h3,h4,h5,h6,p,li,pre,td,th,blockquote').forEach(el => {
    if (window.__seen.has(el)) return;
    if (exclude.some(sel => el.closest(sel))) return;          // skipped sections
    const r = el.getBoundingClientRect();
    if (r.bottom < 0 || r.top > vh || r.height === 0) return;
    if (el.closest('pre') && el.tagName !== 'PRE') return;
    const text = el.innerText.trim();
    if (!text) return;
    window.__seen.add(el);
    el.style.outline = '2px solid gold';
    el.style.background = 'rgba(255,215,0,0.15)';
    const links = [...el.querySelectorAll('a[href]')].map(a => a.href);
    out.push({tag: el.tagName.toLowerCase(), text, links});
  });
  return out;
}
"""


def report_live(page, opts, logfile):
    for item in page.evaluate(LIVE_JS, opts):
        line = f"[{item['tag']}] {item['text'][:300]}"
        if item["links"]:
            line += "  -> " + ", ".join(item["links"][:3])
        print("   " + line)
        if logfile:
            logfile.write(line + "\n")
            logfile.flush()


def slow_scroll(page, live_selector=None, logfile=None):
    """Scroll down in small, irregular steps with reading pauses so lazy content loads."""
    last_height = -1
    stalls = 0
    if live_selector:
        report_live(page, live_selector, logfile)
    while stalls < 3:
        height = page.evaluate("document.documentElement.scrollHeight")
        y = page.evaluate("window.scrollY + window.innerHeight")
        if y >= height - 5:
            stalls = stalls + 1 if height == last_height else 0
            last_height = height
            pause(1.0, 2.0)  # wait for any lazy-loaded content to appear
            if stalls == 0:
                continue
            continue
        step = random.randint(250, 550)
        page.mouse.wheel(0, step)
        pause(0.8, 2.5)  # "reading" time
        if live_selector:
            report_live(page, live_selector, logfile)
        if random.random() < 0.15:
            page.mouse.wheel(0, -random.randint(80, 200))  # occasional scroll back up
            pause(0.5, 1.2)
    page.evaluate("window.scrollTo(0, 0)")
    pause(0.5, 1.0)


def slug(text):
    return re.sub(r"[^A-Za-z0-9]+", "-", text).strip("-").lower()[:60] or "page"


def discover(page, start, selector, limit):
    page.goto(start, wait_until="domcontentloaded")
    pause(2, 4)
    host = urlparse(start).netloc
    seen, urls = set(), []
    for a in page.query_selector_all(selector):
        href = a.get_attribute("href")
        if not href or href.startswith(("#", "mailto:", "javascript:")):
            continue
        full = urljoin(start, href).split("#")[0]
        if urlparse(full).netloc == host and full not in seen:
            seen.add(full)
            urls.append(full)
    return urls[:limit]


def allowed_by_robots(url):
    p = urlparse(url)
    rp = urllib.robotparser.RobotFileParser()
    try:
        rp.set_url(f"{p.scheme}://{p.netloc}/robots.txt")
        rp.read()
        return rp.can_fetch("*", url)
    except Exception:
        return True  # robots.txt unreachable -> proceed


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--urls", nargs="*", default=[])
    ap.add_argument("--start", help="Start page used to discover section links")
    ap.add_argument("--nav-selector", default="nav a", help="CSS selector for section links")
    ap.add_argument("--content-selector", default="main", help="CSS selector of the main content area")
    ap.add_argument("--exclude", nargs="*", default=[".scenario"],
                    help="CSS selectors of sections to skip entirely (default: .scenario, the interactive step-through widget)")
    ap.add_argument("--max-pages", type=int, default=25)
    ap.add_argument("--out", default="scraped")
    ap.add_argument("--headless", action="store_true")
    ap.add_argument("--ignore-robots", action="store_true")
    ap.add_argument("--live", action="store_true",
                    help="Highlight text in the browser as it is read and print it to the terminal / live.log")
    args = ap.parse_args()

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    results = []
    logfile = open(out / "live.log", "w", encoding="utf-8") if args.live else None
    opts = {"root": args.content_selector, "exclude": args.exclude}

    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=args.headless)
        ctx = browser.new_context(viewport={"width": 1366, "height": 800})
        page = ctx.new_page()                                   # 1. open the browser

        urls = list(args.urls)
        if args.start:
            urls = discover(page, args.start, args.nav_selector, args.max_pages) + urls
        urls = list(dict.fromkeys(urls))
        print(f"{len(urls)} page(s) to visit")

        for i, url in enumerate(urls, 1):
            if not args.ignore_robots and not allowed_by_robots(url):
                print(f"[{i}] skipped (robots.txt disallows): {url}")
                continue
            print(f"[{i}/{len(urls)}] {url}")
            try:
                page.goto(url, wait_until="networkidle", timeout=60000)  # 2. go to section
            except Exception:
                page.goto(url, wait_until="domcontentloaded", timeout=60000)
            pause(2, 4)                                         # glance at the page first
            if logfile:
                logfile.write(f"\n===== {url} =====\n")
            slow_scroll(page, opts if args.live else None, logfile)  # 3. read slowly
            title = page.title() or url
            data = page.evaluate(EXTRACT_JS, opts)

            md = f"# {title}\n\nSource: {url}\n\n---\n\n{data['markdown']}\n"
            (out / f"{i:02d}_{slug(title)}.md").write_text(md, encoding="utf-8")  # 4. save w/ structure
            results.append({"url": url, "title": title, "markdown": data["markdown"], "links": data["links"]})
            pause(4, 9)                                         # pause between sections

        browser.close()

    if logfile:
        logfile.close()
    (out / "all_pages.json").write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Done. Saved {len(results)} page(s) to {out.resolve()}")


if __name__ == "__main__":
    main()