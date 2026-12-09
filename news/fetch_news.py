"""Step 4.2: download the latest health news articles and keep only the text.

Plain Python, no AI calls. Uses each site's public RSS feed to find the
newest articles, downloads each page politely (1 second apart), and keeps
only the article paragraphs.

Run alone from the project root to check it:
    python news/fetch_news.py
"""

import time
import xml.etree.ElementTree as ET
from html.parser import HTMLParser

import requests

FEEDS = {
    "Healthcare Dive": "https://www.healthcaredive.com/feeds/news/",
    "BioPharma Dive": "https://www.biopharmadive.com/feeds/news/",
    "Fierce Healthcare": "https://www.fiercehealthcare.com/rss/xml",
}

HEADERS = {"User-Agent": "Mozilla/5.0 (Macintosh) news-summary-demo"}
DELAY_SECONDS = 1.0

# Parts of a page that are never article text.
SKIP_TAGS = {"script", "style", "nav", "header", "footer", "aside", "form",
             "noscript", "figcaption", "button", "svg"}

# Paragraphs containing these are site boilerplate, not news.
JUNK_PHRASES = ("©", "all rights reserved", "subscribe", "sign up", "newsletter",
                "terms of service", "privacy policy", "cookie", "click here")


class _ParagraphCollector(HTMLParser):
    """Collects text inside <p> tags that are not inside menus/footers/etc."""

    def __init__(self):
        super().__init__()
        self.paragraphs = []
        self._skip_depth = 0
        self._in_p = False
        self._buf = []

    def handle_starttag(self, tag, attrs):
        if tag in SKIP_TAGS:
            self._skip_depth += 1
        elif tag == "p" and self._skip_depth == 0:
            self._in_p = True
            self._buf = []

    def handle_endtag(self, tag):
        if tag in SKIP_TAGS and self._skip_depth > 0:
            self._skip_depth -= 1
        elif tag == "p" and self._in_p:
            self._in_p = False
            text = " ".join("".join(self._buf).split())
            if text:
                self.paragraphs.append(text)

    def handle_data(self, data):
        if self._in_p and self._skip_depth == 0:
            self._buf.append(data)


def extract_article_text(page_html: str, max_words: int) -> str:
    parser = _ParagraphCollector()
    parser.feed(page_html)
    good = [
        p for p in parser.paragraphs
        if len(p) >= 60 and not any(j in p.lower() for j in JUNK_PHRASES)
    ]
    words = " ".join(good).split()
    return " ".join(words[:max_words])


def read_feed(url: str, limit: int) -> list[dict]:
    resp = requests.get(url, headers=HEADERS, timeout=20)
    resp.raise_for_status()
    root = ET.fromstring(resp.content)
    items = []
    for item in root.iter("item"):
        link = (item.findtext("link") or "").strip()
        if link:
            items.append({
                # itertext(): some feeds (Fierce) wrap the title in an <a> tag.
                "title": " ".join("".join(item.find("title").itertext()).split())
                         if item.find("title") is not None else "",
                "url": link,
                "published": (item.findtext("pubDate") or "").strip(),
            })
        if len(items) >= limit:
            break
    return items


def fetch_articles(per_site: int = 3, max_words: int = 500) -> list[dict]:
    """Return a list of {source, title, url, published, text, words}."""
    articles = []
    for source, feed_url in FEEDS.items():
        try:
            items = read_feed(feed_url, per_site)
        except requests.HTTPError as e:
            print(f"[skip] {source}: feed blocked or unavailable ({e.response.status_code})")
            continue
        except Exception as e:
            print(f"[skip] {source}: could not read feed ({type(e).__name__})")
            continue

        for item in items:
            time.sleep(DELAY_SECONDS)
            try:
                resp = requests.get(item["url"], headers=HEADERS, timeout=20)
                if resp.status_code == 403:
                    print(f"[skip] {source}: site blocks programs (403); not retrying")
                    break
                resp.raise_for_status()
            except Exception as e:
                print(f"[skip] {item['url']}: {type(e).__name__}")
                continue

            text = extract_article_text(resp.text, max_words)
            if not text:
                print(f"[skip] {item['url']}: no article text found")
                continue
            articles.append({**item, "source": source, "text": text,
                             "words": len(text.split())})
    return articles


if __name__ == "__main__":
    results = fetch_articles()
    print(f"\nGot {len(results)} articles\n")
    for i, a in enumerate(results, 1):
        preview = " ".join(a["text"].split()[:40])
        print(f"{i}. [{a['source']}] {a['title']}")
        print(f"   {a['url']}")
        print(f"   {a['published']} | {a['words']} words")
        print(f"   {preview}...\n")
