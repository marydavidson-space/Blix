"""Scam filter. Two levels: hard block (never sent) and soft penalty."""

from dataclasses import dataclass, field

# Never sent, never stored as approvable. Checked first.
HARD_BLOCKS = [
    "seed phrase", "seed phrases", "private key", "keystore",
    "validate your wallet", "sync your wallet", "migrate your wallet",
    "connect your wallet to validate", "verify your wallet to claim",
    "setapprovalforall", "approve all", "approve for all",
    "send eth", "send bnb", "send sol", "send usdt",
    "send 0.01", "send 0.05", "send 0.1",
    "for gas to claim", "pay gas to claim", "gas fee to claim",
    "guaranteed profit", "guaranteed returns", "100% guaranteed",
    "double your money", "double your eth", "double your crypto",
]

# Costs points, but does not block on its own.
SOFT_PENALTIES = [
    ("dm to claim", 10, "says DM to claim"),
    ("dm me to claim", 10, "says DM to claim"),
    ("first 100", 8, "fake urgency: first 100 only"),
    ("first 50", 8, "fake urgency: first 50 only"),
    ("only today", 6, "fake urgency: only today"),
    ("ends in 1 hour", 6, "fake urgency"),
    ("hurry up", 6, "fake urgency"),
    ("100x", 8, "100x hype talk"),
    ("1000x", 10, "1000x hype talk"),
    ("moon soon", 5, "hype talk"),
    ("to the moon", 5, "hype talk"),
]

# Genuine safety advice earns a small bonus.
ANTI_SCAM_BONUS = [
    ("admin will never dm", 5, "genuine anti-scam notice"),
    ("admins will never dm", 5, "genuine anti-scam notice"),
    ("never share your seed", 5, "genuine anti-scam notice"),
    ("never share your private key", 5, "genuine anti-scam notice"),
    ("do your own research", 3, "includes DYOR notice"),
]


@dataclass
class ScamResult:
    blocked: bool = False
    penalty: int = 0
    bonus: int = 0
    reasons: list[str] = field(default_factory=list)


def check_scam(text):
    """Check one text. Returns a ScamResult, never raises."""
    result = ScamResult()
    low = (text or "").lower()
    for phrase in HARD_BLOCKS:
        if phrase in low:
            result.blocked = True
            result.reasons.append(f"hard block: '{phrase}'")
            return result
    for phrase, points, label in SOFT_PENALTIES:
        if phrase in low:
            result.penalty += points
            result.reasons.append(f"soft penalty (-{points}): {label}")
    for phrase, points, label in ANTI_SCAM_BONUS:
        if phrase in low:
            result.bonus += points
            result.reasons.append(f"anti-scam bonus (+{points}): {label}")
    return result
