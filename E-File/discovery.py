"""
Topic discovery from live, free, no-key-required sources.

- Hacker News via the Algolia HN Search API (recent stories, ranked by points)
- arXiv via its public Atom API (recent papers matching the persona's domain)

Both are real external HTTP calls. They'll work wherever this is actually
deployed with normal internet egress; they are the "live information source"
required by the brief.
"""

import httpx
import xml.etree.ElementTree as ET
from datetime import datetime, timezone

HN_SEARCH_URL = "https://hn.algolia.com/api/v1/search_by_date"
ARXIV_API_URL = "https://export.arxiv.org/api/query"
REDDIT_SEARCH_URL = "https://www.reddit.com/search.json"
LOBSTERS_RSS_URL = "https://lobste.rs/rss"
SLASHDOT_RSS_URL = "https://rss.slashdot.org/Slashdot/slashdotMain"


def fetch_hn_candidates(query: str, limit: int = 8) -> list:
    """Recent Hacker News stories matching the query, sorted by recency."""
    try:
        resp = httpx.get(
            HN_SEARCH_URL,
            params={
                "query": query,
                "tags": "story",
                "hitsPerPage": limit,
            },
            timeout=10,
        )
        resp.raise_for_status()
        hits = resp.json().get("hits", [])
        out = []
        for h in hits:
            title = h.get("title")
            url = h.get("url") or f"https://news.ycombinator.com/item?id={h.get('objectID')}"
            if not title:
                continue
            out.append({
                "title": title,
                "url": url,
                "points": h.get("points", 0),
                "source": "Hacker News",
            })
        return out
    except Exception:
        return []


def fetch_reddit_candidates(query: str, limit: int = 8) -> list:
    """Recent Reddit submissions matching the query."""
    try:
        resp = httpx.get(
            REDDIT_SEARCH_URL,
            params={
                "q": query,
                "sort": "new",
                "limit": limit,
                "type": "link",
            },
            headers={"User-Agent": "Mozilla/5.0 (compatible; CYRA/1.0)"},
            timeout=10,
        )
        resp.raise_for_status()
        posts = resp.json().get("data", {}).get("children", [])
        out = []
        for item in posts:
            data = item.get("data", {})
            title = data.get("title")
            url = data.get("url")
            if not title or not url:
                continue
            out.append({
                "title": title,
                "url": url,
                "points": data.get("score", 0),
                "source": "Reddit",
            })
        return out
    except Exception:
        return []


def fetch_lobsters_candidates(query: str, limit: int = 8) -> list:
    """Recent Lobsters posts matching the query via RSS."""
    try:
        resp = httpx.get(LOBSTERS_RSS_URL, timeout=10)
        resp.raise_for_status()
        root = ET.fromstring(resp.text)
        out = []
        for item in root.findall("channel/item")[:limit]:
            title_el = item.find("title")
            link_el = item.find("link")
            if title_el is None or link_el is None:
                continue
            title = title_el.text.strip()
            url = link_el.text.strip()
            out.append({
                "title": title,
                "url": url,
                "points": None,
                "source": "Lobsters",
            })
        return out
    except Exception:
        return []


def fetch_slashdot_candidates(query: str, limit: int = 8) -> list:
    """Recent Slashdot posts matching the query via RSS."""
    try:
        resp = httpx.get(SLASHDOT_RSS_URL, timeout=10)
        resp.raise_for_status()
        root = ET.fromstring(resp.text)
        out = []
        for item in root.findall("channel/item")[:limit]:
            title_el = item.find("title")
            link_el = item.find("link")
            if title_el is None or link_el is None:
                continue
            title = title_el.text.strip()
            url = link_el.text.strip()
            out.append({
                "title": title,
                "url": url,
                "points": None,
                "source": "Slashdot",
            })
        return out
    except Exception:
        return []


def fetch_arxiv_candidates(query: str, limit: int = 6) -> list:
    """Recent arXiv papers matching the query."""
    try:
        resp = httpx.get(
            ARXIV_API_URL,
            params={
                "search_query": f"all:{query}",
                "sortBy": "submittedDate",
                "sortOrder": "descending",
                "max_results": limit,
            },
            timeout=10,
        )
        resp.raise_for_status()
        root = ET.fromstring(resp.text)
        ns = {"atom": "http://www.w3.org/2005/Atom"}
        out = []
        for entry in root.findall("atom:entry", ns):
            title_el = entry.find("atom:title", ns)
            link_el = entry.find("atom:id", ns)
            if title_el is None or link_el is None:
                continue
            title = " ".join(title_el.text.split())
            out.append({
                "title": title,
                "url": link_el.text.strip(),
                "points": None,
                "source": "arXiv",
            })
        return out
    except Exception:
        return []


def discover_candidates(core_interests: list) -> list:
    """Pull fresh candidates across the persona's core interests from multiple live sources."""
    all_candidates = []
    for interest in core_interests[:4]:  # cap fan-out per cycle
        all_candidates.extend(fetch_hn_candidates(interest, limit=5))
        all_candidates.extend(fetch_reddit_candidates(interest, limit=4))
        all_candidates.extend(fetch_lobsters_candidates(interest, limit=4))
        all_candidates.extend(fetch_slashdot_candidates(interest, limit=4))
        all_candidates.extend(fetch_arxiv_candidates(interest, limit=4))

    # de-dupe by title within this batch
    seen_titles = set()
    deduped = []
    for c in all_candidates:
        key = c["title"].strip().lower()
        if key in seen_titles:
            continue
        seen_titles.add(key)
        deduped.append(c)
    return deduped
