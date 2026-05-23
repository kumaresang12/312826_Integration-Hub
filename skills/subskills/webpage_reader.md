---
name: webpage_reader
description: Scrape and structure content from URLs — articles, docs, product pages, SPAs, paywalled previews, login-required pages (with credentials). Returns clean Markdown plus extracted metadata, links, images, tables, and JSON-LD. Use when the user provides a URL or asks "what does this page say?".
---

# read-webpage

Fetch a URL and produce a clean, reader-friendly version of its content. Handles static HTML, JavaScript-rendered SPAs, and PDF/Office file responses. Extracts metadata, main article body, links, images, and structured data while filtering out navigation chrome and ads.

## When to use

Invoke this skill when:
- The user provides a URL or asks to "read", "summarize", "extract", or "scrape" a web page
- A workflow needs structured data from a list of pages (search results, product catalogs, docs sites)
- Email body links ([[read-email]]) should be expanded inline
- Sources for a research task need to be fetched and de-duplicated

## Inputs

- **url** (required): full URL including scheme
- **mode** (optional): `article` (default — main content), `full` (entire body), `links`, `images`, `tables`, `metadata`, `screenshot`, `all`
- **render** (optional): `auto` (default), `static`, `js` — controls whether to use a headless browser
- **auth** (optional): cookies, headers, or basic-auth credentials when the user provides them
- **output_format** (optional): `markdown` (default), `json`, `plaintext`, `html_cleaned`
- **follow_pagination** (optional): `true`/`false` — follow `next` links

## Extraction targets

1. **Main article body** — using readability heuristics (Mozilla Readability, `trafilatura`, `newspaper3k`)
2. **Title, byline, publish date, last-updated** — from meta tags and visible markup
3. **Site name, language, canonical URL**
4. **Open Graph + Twitter Card** metadata
5. **JSON-LD / microdata / RDFa** — structured data (Schema.org)
6. **Links** — internal vs external, anchor text, rel attributes
7. **Images** — src, alt text, dimensions, captions
8. **Tables** — convert to Markdown or JSON
9. **Code blocks** — preserve language hint and indentation
10. **Forms** — for SaaS / docs surveys (record fields without submitting)
11. **Comments / threads** (e.g. HN, Reddit, blog comments)
12. **Pagination links** — `rel="next"`, `rel="prev"`, numeric paging
13. **RSS / Atom feed discovery** — `<link rel="alternate" type="application/rss+xml">`
14. **Robots.txt / Crawl-Delay** — respect; back off when disallowed

## Workflow

1. **Plan the fetch**
   - Check `robots.txt` for the host (`<scheme>://<host>/robots.txt`); respect `Disallow` for the path
   - Set a real `User-Agent` identifying the agent and the user's email (be a polite citizen)
   - Honor rate limits; sequential rather than parallel for the same host

2. **Static-first**
   - `curl -L -A "..." -H "Accept-Language: en" URL` or `httpx.get(url, follow_redirects=True)`
   - Check `Content-Type`:
     - `text/html` → continue
     - `application/pdf` → route to [[read-pdf]]
     - `application/vnd.openxmlformats-officedocument.*` → route to [[read-docx]]/[[read-xlsx]]/[[read-pptx]]
     - `image/*` → route to [[read-image]]
     - `video/*` → route to [[read-video]]
     - `audio/*` → route to [[read-audio]]

3. **Detect SPA / hydration needs**
   - If static HTML body is mostly empty or shows a loading shell, escalate to JS rendering
   - Heuristics: `<div id="root">` empty, no visible text, lots of `<script>` references
   - Use `playwright` or `puppeteer` headless: load page, wait for `networkidle`, snapshot DOM

4. **Extract the main content**
   - Run Mozilla Readability (`readability-lxml`, `trafilatura`, or `@mozilla/readability`)
   - Validate output: title present, body length plausible
   - Fallback to `trafilatura.extract(html, include_links=True, include_tables=True)` for noisy sites

5. **Convert to Markdown**
   - Use `html2text`, `markdownify`, or `pandoc` (cleanest for complex HTML)
   - Preserve headings, lists, code blocks, blockquotes
   - Inline images as `![alt](src)`; download to disk if user asks
   - Normalize whitespace; strip empty paragraphs

6. **Structured data**
   - Parse all `<script type="application/ld+json">` blocks
   - Extract microdata via `extruct`
   - Surface schema types (`Article`, `Product`, `Recipe`, `JobPosting`) prominently

7. **Tables & code**
   - Convert HTML tables to GitHub-flavored Markdown; preserve `<thead>`/`<tbody>`
   - Preserve `<pre><code class="language-X">` language hints

8. **Pagination (when `follow_pagination=true`)**
   - Detect `<link rel="next">`, "Next" buttons, `?page=N` patterns
   - Follow up to a sane limit (default 10 pages); concatenate content
   - De-duplicate against canonical URL

9. **Auth / paywalls**
   - If user supplies cookies or headers, attach them
   - Never attempt credential stuffing or bypass paywalls
   - For Cloudflare / bot challenges, surface the error rather than evade

10. **Screenshot mode**
    - Use Playwright `page.screenshot(full_page=True)`; hand to [[read-image]] if visual analysis needed

11. **Politeness**
    - Cache responses locally for the session (avoid re-fetching the same URL)
    - Throttle to ~1 req/sec per host unless docs allow more
    - Send `Accept-Encoding: gzip`; honor `Retry-After` on 429/503

## Example commands

```bash
# Static fetch with proper UA
curl -sL -A "Mozilla/5.0 (compatible; AgentBot/1.0; +mailto:user@example.com)" "https://example.com/article" > page.html

# Extract main content (trafilatura)
python -c "
import trafilatura
html = open('page.html').read()
print(trafilatura.extract(html, output_format='markdown', include_links=True, include_tables=True, with_metadata=True))
"

# JS-rendered page (Playwright)
python -c "
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b = p.chromium.launch()
    page = b.new_page()
    page.goto('https://spa.example.com', wait_until='networkidle')
    print(page.content())
    b.close()
"

# Pandoc for cleanest Markdown
pandoc -f html -t gfm page.html -o page.md
```

## Output contract

```json
{
  "url": "https://example.com/article",
  "canonical_url": "https://example.com/article",
  "metadata": {
    "title": "...",
    "byline": "Alice Smith",
    "published": "2026-05-20T10:00:00Z",
    "site_name": "Example",
    "language": "en"
  },
  "open_graph": {"og:image": "...", "og:type": "article"},
  "json_ld": [{"@type": "Article", "headline": "..."}],
  "content_markdown": "# Title\\n\\n...",
  "links": [{"href": "...", "text": "...", "internal": true}],
  "images": [{"src": "...", "alt": "..."}],
  "tables": [{"rows": [["A","B"]]}],
  "next_page": "https://example.com/article?page=2",
  "warnings": []
}
```

## Edge cases & failure modes

- **Login walls / paywalls** — return what's visible (often a preview); flag clearly; never bypass
- **Cloudflare / CAPTCHA** — surface the challenge; do not attempt to defeat
- **Robots.txt disallow** — refuse to fetch; explain to the user
- **Infinite scroll** — Playwright: scroll-and-wait loop with a max-scrolls cap
- **Heavy ad/tracker scripts** — block via Playwright route handlers to speed up render
- **Non-200 responses** — surface status; for 3xx follow redirects but log the chain
- **Rate limiting (429)** — honor `Retry-After`; back off; warn the user if persistent
- **Mixed-content / SSL errors** — never silently bypass cert validation
- **Embedded iframes (YouTube, Twitter)** — extract `src` and metadata; do not deep-scrape third parties
- **Localization** — pass `Accept-Language`; some sites geo-redirect — set proxy region only if user provides
- **PDF/Office served at HTML URLs** — detect by Content-Type and route to the right read-extract skill
- **Very large pages** — truncate to first ~200KB of cleaned content with a note; offer pagination

## Related skills

- [[read-pdf]] / [[read-docx]] / [[read-xlsx]] / [[read-pptx]] — when the URL resolves to a document
- [[read-image]] — when the URL is an image or screenshots are needed
- [[read-video]] / [[read-audio]] — when the URL is media
- [[read-email]] — expanding URLs found in email bodies
