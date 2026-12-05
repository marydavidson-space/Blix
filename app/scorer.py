"""Score an opportunity 0-100, with human-readable reasons.

Order of weight, strongest first:
1. cross-source corroboration  2. source trust tier
3. keyword relevance           4. engagement, if available
Then subtract for shorteners, plain http, gambling and hype words.
"""

import math
import re

from .config import TRUST_TIERS
from .normalize import is_shortened

KEYWORDS = [
    "airdrop", "free mint", "whitelist", "testnet", "snapshot",
    "eligibility", "eligible", "points", "quest", "galxe", "zealy",
    "layer3", "claim", "faucet", "referral", "learn and earn",
    "learn & earn", "task", "campaign", "reward",
]

GAMBLING_WORDS = ["casino", "betting", "slots", "poker", "gambling", "bet now"]
HYPE_WORDS = ["100x", "1000x", "moon", "gem 100x", "pump it", "to the moon"]


def score_opportunity(opp, corroboration=0, scam_penalty=0, scam_bonus=0):
    """Return (score 0-100, reasons list). Never raises on bad input."""
    reasons = []
    score = 0

    # 1. Corroboration: same project named by N distinct sources in 24h.
    if corroboration >= 2:
        points = min(30, (corroboration - 1) * 15)
        score += points
        reasons.append(f"+{points}: seen from {corroboration} sources in 24h")
    elif corroboration == 1:
        reasons.append("+0: seen from 1 source only")

    # 2. Source trust tier, from config.py.
    tier_points = TRUST_TIERS.get(opp.tier, 0)
    score += tier_points
    reasons.append(f"+{tier_points}: source tier '{opp.tier}'")

    # 3. Keyword relevance: distinct keywords only, capped.
    text = opp.text.lower()
    found = [k for k in KEYWORDS if k in text]
    kw_points = min(20, len(found) * 4)
    score += kw_points
    if found:
        reasons.append(f"+{kw_points}: keywords: {', '.join(found[:6])}")

    # 4. Engagement, if the source gave us any numbers.
    views = opp.metrics.get("views") or 0
    likes = opp.metrics.get("likes") or 0
    if views or likes:
        eng = min(10, int(math.log10(max(views, likes, 1) + 1) * 3))
        score += eng
        reasons.append(f"+{eng}: engagement (views {views}, likes {likes})")

    # Scam filter results, passed in by main.py.
    if scam_bonus:
        score += scam_bonus
        reasons.append(f"+{scam_bonus}: anti-scam notice")
    if scam_penalty:
        score -= scam_penalty
        reasons.append(f"-{scam_penalty}: soft scam penalties")

    # Subtractions.
    if opp.url and is_shortened(opp.url):
        score -= 15
        reasons.append("-15: link shortener")
    if opp.url.startswith("http://"):
        score -= 10
        reasons.append("-10: plain http link, not https")
    for word in GAMBLING_WORDS:
        if word in text:
            score -= 15
            reasons.append(f"-15: gambling word '{word}'")
            break
    hype = [w for w in HYPE_WORDS if w in text]
    if hype:
        points = min(10, len(hype) * 5)
        score -= points
        reasons.append(f"-{points}: hype words: {', '.join(hype)}")

    score = max(0, min(100, score))
    return score, reasons
