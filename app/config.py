"""Settings for Airdrop Radar. All secrets come from .env, never from code."""

import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

# httpx cannot parse bracketed IPv6 entries such as [::1] in no_proxy
# (it raises "Invalid port: ':1]'"). Drop those entries only; the
# plain hostnames in no_proxy are kept. Harmless on a normal PC.
for _key in ("no_proxy", "NO_PROXY"):
    _raw = os.getenv(_key, "")
    if "[" in _raw:
        _clean = ",".join(p for p in _raw.split(",") if "[" not in p)
        os.environ[_key] = _clean


def _get_int(name, default):
    """Read an int from the environment, fall back to default if missing."""
    try:
        return int(os.getenv(name, str(default)))
    except ValueError:
        return default


def _get_bool(name, default=False):
    """Read a true/false value from the environment."""
    return os.getenv(name, str(default)).strip().lower() in ("1", "true", "yes", "on")


def _get_list(name, default):
    """Read a comma-separated list from the environment."""
    raw = os.getenv(name, "")
    if not raw.strip():
        return list(default)
    return [item.strip() for item in raw.split(",") if item.strip()]


# --- Telegram bot (Bot API only, no user account) ---
BOT_TOKEN = os.getenv("BOT_TOKEN", "")
ADMIN_USER_ID = _get_int("ADMIN_USER_ID", 0)
REVIEW_CHAT_ID = _get_int("REVIEW_CHAT_ID", 0)
PUBLIC_CHAT_ID = _get_int("PUBLIC_CHAT_ID", 0)

# --- Scoring and storage ---
SCORE_THRESHOLD = _get_int("SCORE_THRESHOLD", 60)
DB_PATH = Path(os.getenv("DB_PATH", str(BASE_DIR / "data" / "bot.db")))
DEMO_MODE = _get_bool("DEMO_MODE", False)
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()

# --- Network: one shared timeout and User-Agent for every request ---
HTTP_TIMEOUT = 20.0
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36 "
    "AirdropRadar/1.0"
)
HEADERS = {"User-Agent": USER_AGENT}

# --- Trust tiers: higher number = more trusted source ---
# Scorer uses these numbers in a later step.
TRUST_TIERS = {
    "official": 25,
    "news": 20,
    "aggregator": 10,
    "reddit": 5,
    "random": 0,
}

# --- Telegram public channels, read via https://t.me/s/<channel> ---
# No login, no API key. Edit this list, or set TELEGRAM_CHANNELS in .env.
# Checked live 2026-12-06 — only channels whose web preview is actually
# fresh are listed here. REMOVED: "airdropalert" (its web preview stops
# at 2025-04-25, so its posts are 19 months old) and "airdropfinder"
# (its web preview returns nothing). Added: AirdropDetective and
# cryptodiffer, both with posts on 2026-12-04. AirdropInspector's
# latest post is 2026-12-03.
# Added 2026-12-06 at Vicky's request, all verified live with posts
# in the last 7 days: sageairdrops (Dec 5), freemejankari (Dec 5),
# cryptobhai777 (Dec 3), ntekearning2 (Nov 30), CryptoHabib24 (Dec 5).
TELEGRAM_CHANNELS = _get_list(
    "TELEGRAM_CHANNELS",
    [
        "adteam3",
        "airdrop",
        "airdrop6",
        "airdrop6officialchannel",
        "airdrop_alert_dot_com",
        "airdrop_fam",
        "airdrop_oracle",
        "AirdropAdventureYT",
        "AirdropAdvertisings",
        "AirdropAlbert",
        "airdropblogspot",
        "airdropcabin",
        "airdropcomic",
        "AirdropDetective",
        "airdropexplorers01",
        "Airdropfarmbd",
        "airdropfind",
        "AirdropFindTeam",
        "airdropforall",
        "airdrophead",
        "AirdropInspector",
        "AirdropNeptune",
        "AirdropNinja365",
        "airdrops",
        "airdrops_io",
        "airdropsfactory",
        "AirdropSpotter",
        "airdropstar",
        "airdropugchannel",
        "airdropunfiltered",
        "alpha123en",
        "AminuCryptoLabs",
        "ashik_earn_x",
        "bitupdatecoupon",
        "CatizenAnn",
        "coin_airdrop_king",
        "coinairdropandbounty",
        "criptinho",
        "Crypta_Cobra",
        "crypto69box",
        "cryptobhai777",
        "cryptobharatarup",
        "cryptodep",
        "cryptodiffer",
        "CryptoHabib24",
        "cryptoincomebdaharmy",
        "cryptokopakupiteam",
        "CryptoLibrarysAirdrop",
        "Cryptomiines",
        "cryptozone00",
        "cuanairdropduit",
        "DvinciLabs",
        "EARNINGBDOFFICIALx2436",
        "earnxbysaiyab",
        "FastLife0x",
        "faucetcryptochannel",
        "firedrops_board",
        "freebiestech",
        "freecryptoearn_airdrop",
        "freeearningbd24",
        "freemejankari",
        "G3mResearch",
        "gems_airdrops_co",
        "gemz_combo_daily",
        "getairdrop_id",
        "GoldenDropsCentre",
        "hboxes",
        "head_coin",
        "ico_analytic",
        "icodrops",
        "icospeaksnews",
        "imedrop",
        "immortal_airdrops",
        "itsozrydrops",
        "js_crypto_airdrop_bdx",
        "learn2earnings",
        "Legit365airdropss",
        "LEGITCRYPTO0",
        "maharmuzamilairdrops",
        "maheairdrop",
        "mdazizchannelbd",
        "musaofficialchannel",
        "newairdropbangla",
        "NGofficialbdairdrop",
        "ntekearning2",
        "onlineincomeway21",
        "profit_mafia",
        "questalert",
        "Rich_drop",
        "sageairdrops",
        "salman_crypto_bd_earn",
        "shadatofficialYT",
        "smartupdate011",
        "snakeshouse_community",
        "strikelabsnews",
        "T_airdrop_kanishk",
        "team_money_hause",
        "technicalcrypto004",
        "ton_drops_me",
        "ton_drops_me_giveaway",
        "ton_drops_me_stars",
        "uangdroid28",
        "Verified_A_Partner",
        "web3singal",
        "weekshit_crypto",
        "ZealyZone",
    ],
)

# --- RSS feeds: name, url, tier. Last 15 entries per feed. ---
# NOTE: the /rss-feed/ and /feeds/ pages return HTML, not RSS.
# The working RSS feeds for these two WordPress sites are /feed/.
# Checked live on 2026-12-06: both return 10 entries as application/rss+xml.
RSS_FEEDS = [
    {"name": "AirdropAlert", "url": "https://airdropalert.com/feed/", "tier": "aggregator"},
    {"name": "CryptoSlate", "url": "https://cryptoslate.com/feed/", "tier": "news"},
    {"name": "CoinDesk", "url": "https://www.coindesk.com/arc/outboundfeeds/rss/", "tier": "news"},
    {"name": "Cointelegraph", "url": "https://cointelegraph.com/rss", "tier": "news"},
    {"name": "Decrypt", "url": "https://decrypt.co/feed", "tier": "news"},
    {"name": "The Block", "url": "https://www.theblock.co/rss.xml", "tier": "news"},
]

# --- Reddit public RSS: low weight, marked unreliable in the collector ---
REDDIT_FEEDS = [
    {"name": "r/CryptoCurrency", "url": "https://www.reddit.com/r/CryptoCurrency/.rss", "tier": "reddit"},
    {"name": "r/airdrops", "url": "https://www.reddit.com/r/airdrops/.rss", "tier": "reddit"},
]

# --- Freshness and diversity (added 2026-12-06) ---
# An alert is only queued if it was posted in the last 7 days
# (when the source gives a date). 7 days, because the airdrop
# channels post about once a day — a 48-hour limit queued almost
# nothing. And at most 3 alerts per source per run, so one loud
# channel cannot fill the whole review queue. This keeps alerts
# latest, and spread across different sources.
FRESHNESS_HOURS = _get_int("FRESHNESS_HOURS", 168)
MAX_QUEUED_PER_SOURCE = _get_int("MAX_QUEUED_PER_SOURCE", 3)

# --- DefiLlama public API: no key needed ---
DEFILLAMA_BASE_URL = "https://api.llama.fi"

# How many items each collector may return in one run.
RSS_MAX_ENTRIES = 15
