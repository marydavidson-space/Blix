"""Read public Telegram channels via https://t.me/s/<channel>.

No API key, no login, no bot token, no user account.
Only the first page is ever fetched. Stops at the first message
id we have already seen (max id per channel, stored in the database).
"""

import re
from datetime import datetime, timezone

import httpx
from bs4 import BeautifulSoup

from ..config import HEADERS, HTTP_TIMEOUT
from ..models import Opportunity
from ..normalize import extract_links


def _parse_time(tag):
    raw = tag.get("datetime", "") if tag else ""
    try:
        return datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError:
        return None


def parse_messages(html, channel):
    """Parse one t.me/s page into Opportunity objects, newest first."""
    soup = BeautifulSoup(html, "lxml")
    out = []
    for block in soup.select("div.tgme_widget_message"):
        post = block.get("data-post", "")
        match = re.search(r"/(\d+)$", post)
        if not match:
            continue
        msg_id = int(match.group(1))
        text_tag = block.select_one("div.tgme_widget_message_text")
        text = text_tag.get_text("\n", strip=True) if text_tag else ""
        if not text:
            continue
        time_tag = block.select_one("time")
        posted = _parse_time(time_tag)
        links = extract_links(text)
        for a in block.select("a[href]"):
            href = a.get("href", "")
            if href.startswith("http") and href not in links:
                links.append(href)
        url = f"https://t.me/s/{channel}/{msg_id}"
        out.append(Opportunity(
            source=f"telegram:{channel}", source_id=str(msg_id), url=url,
            title=text.split("\n")[0][:200], body=text, author=channel,
            tier="aggregator", posted_at=posted, links=links,
            metrics={"message_id": msg_id},
        ))
    out.sort(key=lambda o: o.metrics["message_id"], reverse=True)
    return out


def collect_channel(channel, seen_max=0):
    """Fetch one channel, first page only. Returns new messages only.

    Any error returns an empty list, so one broken channel never
    stops the whole run. The caller records the source status.
    """
    url = f"https://t.me/s/{channel}"
    try:
        with httpx.Client(headers=HEADERS, timeout=HTTP_TIMEOUT,
                          follow_redirects=True) as client:
            resp = client.get(url)
            resp.raise_for_status()
    except Exception as exc:
        raise RuntimeError(f"telegram {channel}: {exc}") from exc
    items = parse_messages(resp.text, channel)
    return [o for o in items if o.metrics["message_id"] > seen_max]


def collect_all(channels, get_seen_max):
    """Collect every channel. Returns (items, errors dict)."""
    items, errors = [], {}
    for channel in channels:
        try:
            seen = get_seen_max(channel)
            items.extend(collect_channel(channel, seen))
        except Exception as exc:
            errors[channel] = str(exc)
    return items, errors
