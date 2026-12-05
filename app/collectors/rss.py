"""RSS feeds, parsed with feedparser. Last 15 entries per feed.

Reddit feeds are included here too, with tier 'reddit' (low weight).
Reddit RSS is unreliable: it often rate-limits or returns empty
results. That is expected, and it never stops the run.
"""

from datetime import datetime, timezone

import feedparser
import httpx

from ..config import HEADERS, HTTP_TIMEOUT, RSS_MAX_ENTRIES
from ..models import Opportunity


def _posted(entry):
    parsed = entry.get("published_parsed") or entry.get("updated_parsed")
    if parsed:
        try:
            return datetime(*parsed[:6], tzinfo=timezone.utc)
        except (TypeError, ValueError):
            return None
    return None


def collect_feed(name, url, tier):
    """Fetch one feed. Raises RuntimeError on failure; caller catches it."""
    try:
        with httpx.Client(headers=HEADERS, timeout=HTTP_TIMEOUT,
                          follow_redirects=True) as client:
            resp = client.get(url)
            resp.raise_for_status()
            content = resp.content
    except Exception as exc:
        raise RuntimeError(f"rss {name}: {exc}") from exc
    feed = feedparser.parse(content)
    if feed.bozo and not feed.entries:
        raise RuntimeError(f"rss {name}: feed could not be parsed")
    out = []
    for entry in feed.entries[:RSS_MAX_ENTRIES]:
        link = entry.get("link", "")
        title = entry.get("title", "").strip()
        if not title and not link:
            continue
        out.append(Opportunity(
            source=f"rss:{name}", source_id=entry.get("id", link), url=link,
            title=title[:200], body=entry.get("summary", "")[:2000],
            author=entry.get("author", name), tier=tier,
            posted_at=_posted(entry), links=[link] if link else [],
            metrics={},
        ))
    return out


def collect_all(feeds):
    """Collect every feed. Returns (items, errors dict)."""
    items, errors = [], {}
    for feed in feeds:
        try:
            items.extend(collect_feed(feed["name"], feed["url"], feed["tier"]))
        except Exception as exc:
            errors[feed["name"]] = str(exc)
    return items, errors
