"""DefiLlama public API (https://api.llama.fi). No key needed.

Two signals, both flagged as 'early opportunity':
- protocols listed in the last 7 days (field 'listedAt', unix seconds).
  7 days, not 30, so only the latest protocols reach the queue.
- chains with strong 7-day TVL growth, from /v2/historicalChainTvl/<chain>
  which returns a list of {"date": unix, "tvl": number}.
Only the 15 biggest chains are checked, to keep the run fast.
"""

import time

import httpx

from ..config import DEFILLAMA_BASE_URL, HEADERS, HTTP_TIMEOUT
from ..models import Opportunity


def _get(path):
    try:
        with httpx.Client(headers=HEADERS, timeout=HTTP_TIMEOUT,
                          follow_redirects=True) as client:
            resp = client.get(f"{DEFILLAMA_BASE_URL}{path}")
            resp.raise_for_status()
            return resp.json()
    except Exception as exc:
        raise RuntimeError(f"defillama {path}: {exc}") from exc


def collect_new_protocols(days=7):
    """Protocols first listed in the last `days` days."""
    data = _get("/protocols")
    cutoff = time.time() - days * 86400
    out = []
    for p in data:
        listed = p.get("listedAt") or 0
        if listed and listed >= cutoff:
            url = p.get("url") or f"https://defillama.com/protocol/{p.get('slug', '')}"
            out.append(Opportunity(
                source="defillama:new-protocol", source_id=str(p.get("id", p.get("slug", ""))),
                url=url, title=f"New protocol: {p.get('name', '')} ({p.get('category', '')})",
                body=(p.get("description", "") or "")[:1000],
                author="DefiLlama", tier="news",
                links=[url] if url else [],
                metrics={"tvl": p.get("tvl"), "listedAt": listed},
            ))
    return out


def collect_fast_chains(min_growth=0.5, limit_chains=15):
    """Chains whose TVL grew at least `min_growth` (50%) in 7 days."""
    chains = _get("/v2/chains")
    chains = sorted(chains, key=lambda c: c.get("tvl") or 0, reverse=True)[:limit_chains]
    now = time.time()
    out = []
    for chain in chains:
        name = chain.get("name", "")
        if not name:
            continue
        try:
            history = _get(f"/v2/historicalChainTvl/{name}")
        except RuntimeError:
            continue  # one bad chain never stops the run
        if len(history) < 8:
            continue
        # History is daily, oldest first. Last entry is today, 7 back is 7 days ago.
        tvl_now = history[-1].get("tvl") or 0
        tvl_7d = history[-8].get("tvl") or 0
        if tvl_7d <= 100000 or tvl_now <= 0:
            continue
        growth = (tvl_now - tvl_7d) / tvl_7d
        if growth >= min_growth:
            url = f"https://defillama.com/chain/{name}"
            out.append(Opportunity(
                source="defillama:fast-chain", source_id=name.lower(),
                url=url, title=f"Fast-growing chain: {name} (+{growth:.0%} TVL in 7 days)",
                body=f"{name} TVL grew from ${tvl_7d:,.0f} to ${tvl_now:,.0f} in 7 days. "
                     "New chains often run points, testnet and airdrop programs.",
                author="DefiLlama", tier="news", links=[url],
                metrics={"tvl": tvl_now, "growth_7d": round(growth, 3)},
            ))
    return out


def collect_all():
    """Collect both signals. Returns (items, errors dict)."""
    items, errors = [], {}
    try:
        items.extend(collect_new_protocols())
    except Exception as exc:
        errors["defillama-protocols"] = str(exc)
    try:
        items.extend(collect_fast_chains())
    except Exception as exc:
        errors["defillama-chains"] = str(exc)
    return items, errors
