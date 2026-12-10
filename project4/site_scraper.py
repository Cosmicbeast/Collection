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

    # WHOLE SITE: follow every in-site link, also seed from sitemap.xml, keep going until done.
    python site_scraper.py --start https://example.com --crawl --sitemap --max-pages 2000 --headless --speed 0.3

    # Stopped (Ctrl+C, crash, laptop slept)? Same command + --resume continues where it left off.
    python site_scraper.py --start https://example.com --crawl --sitemap --max-pages 2000 --headless --speed 0.3 --resume

    # Narrow it down: --prefix /system-design   --skip-url /blog/ /tag/   --include "/docs/"
    # Other options: --out my_folder   --headless   --live   --ignore-robots (not recommended)

Output (in the --out folder, default ./scraped):
    NNN_<page-title>.md  structured text: headings, paragraphs, lists, tables, code, [text](url) links
    all_pages.json       all pages: url, title, depth, markdown, content links (written at the end / on Ctrl+C)
    pages.jsonl          the same, saved page by page as it goes (this is what --resume reads)
    errors.log           pages that failed to load
"""
import argparse
import json
import random
import re
import time
import urllib.robotparser
from collections import deque
from pathlib import Path
from urllib.parse import parse_qsl, urldefrag, urlencode, urljoin, urlparse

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


SPEED = 1.0


def pause(lo, hi):
    time.sleep(random.uniform(lo, hi) * SPEED)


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


SKIP_EXT = re.compile(r"\.(png|jpe?g|gif|svg|webp|ico|pdf|zip|gz|tar|mp4|mp3|woff2?|ttf|css|js|json|xml|txt)$", re.I)


IGNORE_QUERY = {"path", "utm_source", "utm_medium", "utm_campaign", "ref"}


def norm_url(u):
    """Drop #fragment, trailing slash and tracking/view parameters like ?path=foundations (same page, different link)."""
    u = urldefrag(u)[0]
    p = urlparse(u)
    if p.query:
        q = [(k, v) for k, v in parse_qsl(p.query, keep_blank_values=True) if k not in IGNORE_QUERY]
        u = p._replace(query=urlencode(q)).geturl()
    return u.rstrip("/")


def bare_host(netloc):
    return netloc.lower().removeprefix("www.")


def in_scope(url, host, prefix, include, skip_url):
    p = urlparse(url)
    if p.scheme not in ("http", "https") or bare_host(p.netloc) != host:
        return False
    if SKIP_EXT.search(p.path):
        return False
    if prefix:
        pre, path = prefix.rstrip("/"), p.path.rstrip("/")
        if not (path == pre or path.startswith(pre + "/")):   # /system-design and below, not /system-design-blog
            return False
    if include and not any(re.search(r, url) for r in include):
        return False
    if any(re.search(r, url) for r in skip_url):
        return False
    return True


def discover(page, start, selector, limit):
    """Nav-only discovery (non-crawl mode): collect links matching the menu selector on the start page."""
    page.goto(start, wait_until="domcontentloaded")
    pause(2, 4)
    host = bare_host(urlparse(start).netloc)
    seen, urls = set(), []
    for a in page.query_selector_all(selector):
        href = a.get_attribute("href")
        if not href or href.startswith(("#", "mailto:", "javascript:")):
            continue
        full = urljoin(start, href).split("#")[0]
        if bare_host(urlparse(full).netloc) == host and full not in seen:
            seen.add(full)
            urls.append(full)
    return urls[:limit]


def sitemap_urls(ctx, base):
    """Collect page URLs from sitemap.xml (and any sitemaps listed in robots.txt), following sitemap indexes."""
    root = f"{urlparse(base).scheme}://{urlparse(base).netloc}"
    todo, seen_maps, urls = [root + "/sitemap.xml"], set(), []
    try:
        robots = ctx.request.get(root + "/robots.txt", timeout=30000)
        if robots.ok:
            todo += re.findall(r"(?im)^\s*sitemap:\s*(\S+)", robots.text())
    except Exception:
        pass
    while todo:
        sm = todo.pop()
        if sm in seen_maps:
            continue
        seen_maps.add(sm)
        try:
            r = ctx.request.get(sm, timeout=30000)
            if not r.ok:
                continue
            body = r.text()
        except Exception:
            continue
        for loc in re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", body):
            (todo if loc.lower().endswith(".xml") else urls).append(loc)
    return list(dict.fromkeys(urls))


def load_robots(base):
    p = urlparse(base)
    rp = urllib.robotparser.RobotFileParser()
    try:
        rp.set_url(f"{p.scheme}://{p.netloc}/robots.txt")
        rp.read()
        return rp
    except Exception:
        return None  # robots.txt unreachable -> proceed


def open_session(pw, args, headless):
    """Open a browser context. Returns (context, close_function).
    --cdp      attach to a Chrome/Edge you started yourself (uses the tabs and logins already in it)
    --profile  own browser window with a saved profile folder: log in once, stays logged in for later runs
    neither    fresh, logged-out browser"""
    viewport = {"width": 1366, "height": 800}
    if args.cdp:
        browser = pw.chromium.connect_over_cdp(args.cdp)
        ctx = browser.contexts[0] if browser.contexts else browser.new_context()
        return ctx, browser.close          # only disconnects; your own browser stays open
    if args.profile:
        ctx = pw.chromium.launch_persistent_context(
            args.profile, headless=headless, channel=args.channel, viewport=viewport)
        return ctx, ctx.close
    browser = pw.chromium.launch(headless=headless, channel=args.channel)
    return browser.new_context(viewport=viewport), browser.close


def run_probe(url, args):
    """Diagnose one page: redirects, which content containers exist, what gets extracted, where links point."""
    from collections import Counter
    opts = {"root": args.content_selector, "exclude": args.exclude}
    host = bare_host(urlparse(url).netloc)
    prefix = args.prefix or urlparse(url).path.rstrip("/")
    with sync_playwright() as pw:
        ctx, close = open_session(pw, args, headless=not (args.profile or args.cdp))
        page = ctx.new_page()
        resp = page.goto(url, wait_until="domcontentloaded", timeout=60000)
        try:
            page.wait_for_load_state("networkidle", timeout=15000)
        except Exception:
            pass
        slow_scroll(page)
        print(f"requested : {url}")
        print(f"final URL : {page.url}   (HTTP {resp.status if resp else '?'})")
        print(f"title     : {page.title()}")
        for sel in ["main", "article", "[role=main]", "nav", "header", "footer"]:
            print(f"  <{sel}> elements: {page.eval_on_selector_all(sel, 'e => e.length')}")
        print(f"body text : {page.evaluate('document.body.innerText.length')} characters")
        data = page.evaluate(EXTRACT_JS, opts)
        print(f"extracted with --content-selector '{args.content_selector}': {len(data['markdown'])} characters")
        print("--- first 600 characters extracted ---")
        print(data["markdown"][:600])
        print("--------------------------------------")
        links = page.eval_on_selector_all("a[href]", "els => els.map(e => e.href)")
        same = [norm_url(l) for l in links if bare_host(urlparse(l).netloc) == host and not SKIP_EXT.search(urlparse(l).path)]
        same = list(dict.fromkeys(same))
        inside = [l for l in same if in_scope(l, host, prefix, [], [])]
        print(f"links on page: {len(links)}; same-site pages: {len(same)}; inside '{prefix or '/'}': {len(inside)}")
        groups = Counter("/" + urlparse(l).path.strip("/").split("/")[0] for l in same)
        print("same-site links by first path segment:", dict(groups.most_common(12)))
        print("sample links inside scope:", inside[:8])
        if prefix and urlparse(page.url).path.rstrip("/") != prefix and not in_scope(norm_url(page.url), host, prefix, [], []):
            print(f"WARNING: the page redirected outside '{prefix}'. Crawling with that prefix will stop almost immediately.")
        close()


def main():
    global SPEED, IGNORE_QUERY
    ap = argparse.ArgumentParser(description="Human-paced site scraper")
    ap.add_argument("--urls", nargs="*", default=[], help="Specific pages to scrape")
    ap.add_argument("--start", help="Start page (home page, or a section index)")
    ap.add_argument("--crawl", action="store_true",
                    help="Follow every in-site link found on each page (whole-site mode)")
    ap.add_argument("--sitemap", action="store_true",
                    help="Also seed the queue from sitemap.xml / robots.txt sitemaps (best way to find every page)")
    ap.add_argument("--max-depth", type=int, default=6, help="Crawl: how many link-hops from the start page")
    ap.add_argument("--max-pages", type=int, default=25, help="Stop after this many pages in total")
    ap.add_argument("--prefix", default="",
                    help="Crawl only this path and below, e.g. /system-design. Default: the path of --start")
    ap.add_argument("--whole-site", action="store_true",
                    help="Crawl: don't limit to the start URL's path; follow the entire domain")
    ap.add_argument("--include", nargs="*", default=[], help="Regexes; only URLs matching one are crawled")
    ap.add_argument("--skip-url", nargs="*", default=[], help="Regexes; URLs matching any are skipped, e.g. /blog/ /tag/")
    ap.add_argument("--nav-selector", default="nav a", help="Non-crawl mode: CSS selector for section links")
    ap.add_argument("--content-selector", default="main", help="CSS selector of the main content area")
    ap.add_argument("--exclude", nargs="*", default=[".scenario"],
                    help="CSS selectors of sections to skip entirely (default: .scenario, the interactive step-through widget)")
    ap.add_argument("--ignore-query", nargs="*", default=sorted(IGNORE_QUERY),
                    help="URL parameters that don't change the page, so links differing only by them count as one page")
    ap.add_argument("--speed", type=float, default=1.0,
                    help="Pause multiplier. 1 = full human pace, 0.3 = about 3x faster, 0.1 = very fast")
    ap.add_argument("--resume", action="store_true", help="Continue a previous run in --out (skips finished pages)")
    ap.add_argument("--probe", metavar="URL", help="Diagnose one page (redirects, content area, links) and exit")
    ap.add_argument("--profile", metavar="FOLDER",
                    help="Keep a browser profile in this folder so a login is remembered between runs, e.g. browser_profile")
    ap.add_argument("--login", action="store_true",
                    help="Open the start page and wait for you to log in (press Enter in the terminal when done)")
    ap.add_argument("--cdp", metavar="URL",
                    help="Attach to your own running Chrome/Edge (started with --remote-debugging-port), e.g. http://localhost:9222")
    ap.add_argument("--channel", choices=["chrome", "msedge"], default=None,
                    help="Use your installed Google Chrome or Microsoft Edge instead of Playwright's bundled "
                         "Chromium (helps when the bundled browser is blocked by a firewall/antivirus)")
    ap.add_argument("--out", default="scraped")
    ap.add_argument("--headless", action="store_true")
    ap.add_argument("--ignore-robots", action="store_true")
    ap.add_argument("--live", action="store_true",
                    help="Highlight text in the browser as it is read and print it to the terminal / live.log")
    args = ap.parse_args()
    SPEED = args.speed
    IGNORE_QUERY = set(args.ignore_query)
    if args.probe:
        SPEED = 0.1
        run_probe(args.probe, args)
        return

    base = args.start or (args.urls[0] if args.urls else None)
    if not base:
        ap.error("give --start or --urls")
    host = bare_host(urlparse(base).netloc)
    if args.crawl and not args.prefix and not args.whole_site and not args.include:
        start_path = urlparse(base).path.rstrip("/")
        if start_path:
            args.prefix = start_path          # stay inside the section you started from
    if args.crawl:
        if args.prefix:
            scope = args.prefix
        elif args.include:
            scope = "only URLs matching: " + ", ".join(args.include)
        else:
            scope = "/ (ENTIRE SITE)"
        print(f"Crawl scope: {host} {scope}")

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    jsonl = out / "pages.jsonl"
    records = []
    if jsonl.exists():
        if not args.resume:
            raise SystemExit(f"{jsonl} already exists. Use --resume to continue that run, or pick a new --out folder.")
        records = [json.loads(l) for l in jsonl.read_text(encoding="utf-8").splitlines() if l.strip()]
        print(f"Resuming: {len(records)} page(s) already saved")

    logfile = open(out / "live.log", "a", encoding="utf-8") if args.live else None
    opts = {"root": args.content_selector, "exclude": args.exclude}
    rp = None if args.ignore_robots else load_robots(base)
    min_delay = (rp.crawl_delay("*") or 0) if rp else 0

    done = set()
    for r in records:
        done.add(norm_url(r["url"]))
        done.add(norm_url(r.get("final_url", r["url"])))
    queued = set(done)
    queue = deque()

    def enqueue(u, depth, force=False):
        n = norm_url(u)
        if n in queued or not (force or in_scope(n, host, args.prefix, args.include, args.skip_url)):
            return
        queued.add(n)
        queue.append((n, depth))

    errors = open(out / "errors.log", "a", encoding="utf-8")

    with sync_playwright() as pw:
        ctx, close = open_session(pw, args, headless=args.headless)
        page = ctx.new_page()                                   # 1. open the browser
        if args.login:
            page.goto(base, wait_until="domcontentloaded")
            input("\nLog in in the browser window if needed, then press Enter here to start scraping... ")
        try:
            # Re-seed the queue from pages saved in an earlier run, so the crawl continues where it stopped.
            if args.crawl:
                for r in records:
                    if r.get("depth", 0) < args.max_depth:
                        for l in r.get("all_links", []):
                            enqueue(l, r.get("depth", 0) + 1)
            if args.sitemap:
                su = sitemap_urls(ctx, base)
                print(f"sitemap: {len(su)} URL(s) found")
                for u in su:
                    enqueue(u, 0)
            if args.start:
                if args.crawl:
                    enqueue(args.start, 0, force=True)
                else:
                    for u in discover(page, args.start, args.nav_selector, args.max_pages):
                        enqueue(u, 0, force=True)
            for u in args.urls:
                enqueue(u, 0, force=True)
            print(f"{len(queue)} page(s) queued; will stop at {args.max_pages} total")

            while queue and len(records) < args.max_pages:
                url, depth = queue.popleft()
                if rp is not None and not rp.can_fetch("*", url):
                    print(f"skipped (robots.txt disallows): {url}")
                    continue
                try:
                    resp = page.goto(url, wait_until="domcontentloaded", timeout=60000)   # 2. go to section
                    if resp is not None and "html" not in resp.headers.get("content-type", "html"):
                        continue                                  # PDF, image, download...
                    try:
                        page.wait_for_load_state("networkidle", timeout=15000)
                    except Exception:
                        pass
                except Exception as e:
                    errors.write(f"{url}\t{e}\n"); errors.flush()
                    print(f"  failed: {url}")
                    continue
                final = norm_url(page.url)
                if final != url and final in done:
                    continue                                      # redirected to a page we already have
                if depth == 0 and args.crawl and args.prefix and not in_scope(final, host, args.prefix, [], []):
                    print(f"  WARNING: {url} redirected to {final}, outside '{args.prefix}'. "
                          f"Links from it will be ignored. Re-run with --prefix <path> or --whole-site.")
                pause(2, 4)                                       # glance at the page first
                if logfile:
                    logfile.write(f"\n===== {url} =====\n")
                slow_scroll(page, opts if args.live else None, logfile)  # 3. read slowly
                title = page.title() or url
                data = page.evaluate(EXTRACT_JS, opts)
                all_links = page.eval_on_selector_all("a[href]", "els => els.map(e => e.href)")

                rec = {"url": url, "final_url": final, "title": title, "depth": depth,
                       "markdown": data["markdown"], "links": data["links"], "all_links": all_links}
                records.append(rec)
                done.add(url); done.add(final)
                with jsonl.open("a", encoding="utf-8") as f:
                    f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                md = f"# {title}\n\nSource: {url}\n\n---\n\n{data['markdown']}\n"
                (out / f"{len(records):03d}_{slug(title)}.md").write_text(md, encoding="utf-8")  # 4. save w/ structure

                if args.crawl and depth < args.max_depth:
                    for l in all_links:
                        enqueue(l, depth + 1)
                print(f"[{len(records)}] depth {depth}, {len(queue)} waiting: {url}")
                time.sleep(max(min_delay, random.uniform(4, 9) * SPEED))   # pause between pages
        except KeyboardInterrupt:
            print("\nInterrupted. Progress is saved; re-run the same command with --resume to continue.")
        finally:
            close()

    if logfile:
        logfile.close()
    errors.close()
    slim = [{k: v for k, v in r.items() if k != "all_links"} for r in records]
    (out / "all_pages.json").write_text(json.dumps(slim, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Done. {len(records)} page(s) in {out.resolve()}  ({len(queue)} still queued)")


if __name__ == "__main__":
    main()
