"""Clean URLs, titles and links so the same opportunity is recognised twice.

>>> canonical_url("https://WWW.Example.com/Page?utm_source=x&ref=abc&id=1")
'https://example.com/Page?id=1'
>>> canonical_url("http://bit.ly/abc?utm_medium=y")
'http://bit.ly/abc'
>>> normalize_title("  FREE   Airdrop!! Claim NOW ")
'free airdrop claim now'
>>> extract_ticker("Earn free $ARB in this testnet quest")
'ARB'
>>> extract_ticker("no ticker here")
''
>>> fingerprint("https://example.com/a?utm_source=x", "Free Airdrop") == fingerprint("https://example.com/a", "free airdrop")
True
"""

import hashlib
import re
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

# Query keys that only track the click, never the page itself.
TRACKING_PARAMS = {"utm_source", "utm_medium", "utm_campaign", "utm_term",
                   "utm_content", "ref", "s", "t", "fbclid", "gclid"}

SHORTENERS = {"bit.ly", "t.co", "tinyurl.com", "goo.gl", "is.gd", "cutt.ly",
              "rebrand.ly", "shorturl.at", "ow.ly", "buff.ly"}

_URL_RE = re.compile(r"https?://[^\s)\"'<>]+", re.IGNORECASE)
_TICKER_RE = re.compile(r"\$([A-Z]{2,10})\b")
_NON_WORD_RE = re.compile(r"[^a-z0-9 ]+")


def canonical_url(url):
    """Lowercase the host, drop www, strip tracking params, sort the rest."""
    if not url:
        return ""
    url = url.strip()
    try:
        parts = urlparse(url)
    except ValueError:
        return url
    host = parts.netloc.lower()
    if host.startswith("www."):
        host = host[4:]
    kept = [(k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True)
            if k.lower() not in TRACKING_PARAMS and not k.lower().startswith("utm_")]
    kept.sort()
    return urlunparse((parts.scheme.lower() or "https", host, parts.path or "/",
                       parts.params, urlencode(kept), ""))


def extract_links(text):
    """Return every http(s) link found in plain text."""
    if not text:
        return []
    return _URL_RE.findall(text)


def extract_ticker(text):
    """Return the first $TICKER in the text, or '' if there is none."""
    if not text:
        return ""
    match = _TICKER_RE.search(text)
    return match.group(1) if match else ""


def normalize_title(title):
    """Lowercase, drop punctuation, collapse spaces, for comparing titles."""
    if not title:
        return ""
    clean = _NON_WORD_RE.sub(" ", title.lower())
    return " ".join(clean.split())


def fingerprint(url, title):
    """Stable id for one opportunity: canonical first link + clean title."""
    key = canonical_url(url) + "|" + normalize_title(title)
    return hashlib.sha256(key.encode("utf-8")).hexdigest()[:32]


def project_key(url, title):
    """Group key for one project: $TICKER if present, else the link host."""
    ticker = extract_ticker(title or "")
    if ticker:
        return "ticker:" + ticker.lower()
    try:
        host = urlparse(canonical_url(url)).netloc
    except ValueError:
        host = ""
    if host:
        return "host:" + host
    return "title:" + normalize_title(title)[:40]


def is_shortened(url):
    """True if the link uses a known URL shortener."""
    try:
        return urlparse(canonical_url(url)).netloc in SHORTENERS
    except ValueError:
        return False


if __name__ == "__main__":
    import doctest
    print(doctest.testmod(verbose=False))
