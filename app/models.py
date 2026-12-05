"""Shared data shape. Every collector returns this same type."""

from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class Opportunity:
    """One possible crypto earning opportunity, from any source."""

    source: str = ""          # e.g. "telegram:airdropalert" or "rss:AirdropAlert"
    source_id: str = ""       # message id, feed guid, or protocol slug
    url: str = ""             # main link for this opportunity
    title: str = ""           # short headline
    body: str = ""            # full text, may be empty for some sources
    author: str = ""          # channel name, feed name, or ""
    tier: str = "aggregator"  # official, news, aggregator, reddit, random
    posted_at: datetime | None = None
    links: list[str] = field(default_factory=list)
    metrics: dict = field(default_factory=dict)

    # Filled in later steps (deduplication, scoring, review flow).
    id: int | None = None
    canonical_url: str = ""
    fingerprint: str = ""
    project_key: str = ""
    score: int = 0
    reasons: list[str] = field(default_factory=list)
    status: str = "new"  # new, queued, published, rejected, later, blocked

    def __post_init__(self):
        self.title = (self.title or "").strip()
        self.body = (self.body or "").strip()
        self.url = (self.url or "").strip()
        if self.links is None:
            self.links = []
        if self.metrics is None:
            self.metrics = {}
        if self.reasons is None:
            self.reasons = []

    @property
    def text(self):
        """Title + body together, for scoring and scam checks."""
        return f"{self.title}\n{self.body}".strip()
