"""Tie everything together. Two modes, one file.

Collect mode (used by the GitHub Actions cron, and for local tests):
    python -m app.main collect
  Runs every collector once, dedupes, filters scams, scores, and queues
  anything above the threshold. In DEMO_MODE it prints the alerts to
  the console instead of sending them to Telegram.

Bot mode (interactive commands, run locally on your PC):
    python -m app.main bot
  Starts long polling so /start, /latest, /queue, /why, /stats,
  /threshold, /mute and /sources work, and the Approve buttons work.

The cron job is only the collector. The bot commands only run when
you start bot mode locally. That split is explained in the README.
"""

import asyncio
import logging
import sys
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone

from telegram import Bot
from telegram.ext import Application

from . import config, db
from .collectors import defillama, rss, telegram_web
from .handlers import register as register_handlers
from .models import Opportunity
from .normalize import canonical_url, fingerprint, project_key
from .publisher import format_review, review_keyboard
from .scam import check_scam
from .scorer import score_opportunity

logging.basicConfig(level=config.LOG_LEVEL,
                    format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("airdrop-radar")


def _prepare(conn, opp):
    """Fill the computed fields, and drop muted words. Returns False to skip."""
    mute_words = db.get_mute_words(conn)
    text = opp.text.lower()
    if any(w in text for w in mute_words):
        return False
    opp.canonical_url = canonical_url(opp.url or (opp.links[0] if opp.links else ""))
    opp.fingerprint = fingerprint(opp.canonical_url, opp.title)
    opp.project_key = project_key(opp.canonical_url, opp.title)
    return True


async def run_collection():
    """One full collection run. Returns a summary dict."""
    conn = db.connect(config.DB_PATH)
    threshold = int(db.get_setting(conn, "threshold", str(config.SCORE_THRESHOLD))
                    or config.SCORE_THRESHOLD)
    collected, new, queued, blocked, published = 0, 0, 0, 0, 0
    all_items = []

    # 1. Telegram channels, one at a time, errors kept per channel.
    try:
        items, errors = telegram_web.collect_all(
            config.TELEGRAM_CHANNELS, lambda c: db.get_seen_max(conn, c))
        all_items.extend(items)
        for channel in config.TELEGRAM_CHANNELS:
            if channel in errors:
                log.warning("telegram:%s failed: %s", channel, errors[channel])
                db.record_source(conn, f"telegram:{channel}", False, 0, errors[channel])
            else:
                count = len([o for o in items if o.source == f"telegram:{channel}"])
                db.record_source(conn, f"telegram:{channel}", True, count)
                # Only update seen_max when THIS channel returned items.
                # The old code checked the whole list ("if items"), so a
                # channel with no new posts crashed max() on an empty
                # list and stopped the seen_max updates for the rest.
                channel_items = [o for o in items
                                 if o.source == f"telegram:{channel}"]
                if channel_items:
                    top = max(o.metrics["message_id"] for o in channel_items)
                    db.set_seen_max(conn, channel, top)
    except Exception as exc:  # noqa: BLE001 - one source must never kill the run
        log.warning("telegram collector failed: %s", exc)

    # 2. RSS feeds, including Reddit (low weight, unreliable).
    try:
        items, errors = rss.collect_all(config.RSS_FEEDS + config.REDDIT_FEEDS)
        all_items.extend(items)
        for feed in config.RSS_FEEDS + config.REDDIT_FEEDS:
            name = feed["name"]
            if name in errors:
                log.warning("rss:%s failed: %s", name, errors[name])
                db.record_source(conn, f"rss:{name}", False, 0, errors[name])
            else:
                count = len([o for o in items if o.source == f"rss:{name}"])
                db.record_source(conn, f"rss:{name}", True, count)
    except Exception as exc:  # noqa: BLE001
        log.warning("rss collector failed: %s", exc)

    # 3. DefiLlama.
    try:
        items, errors = defillama.collect_all()
        all_items.extend(items)
        if errors:
            for k, v in errors.items():
                log.warning("%s failed: %s", k, v)
                db.record_source(conn, k, False, 0, v)
        else:
            db.record_source(conn, "defillama", True, len(items))
    except Exception as exc:  # noqa: BLE001
        log.warning("defillama collector failed: %s", exc)

    collected = len(all_items)
    log.info("collected %d items from all sources", collected)

    # Corroboration: how many distinct sources named each project today.
    by_project = defaultdict(set)
    for opp in all_items:
        if opp.project_key:
            by_project[opp.project_key].add(opp.source.split(":")[0])

    # 4. Dedupe, scam filter, score, queue.
    # Freshness: only items posted in the last FRESHNESS_HOURS hours
    # get queued (items with no date from a source pass, but their
    # collectors already limit to the latest entries). Diversity: at
    # most MAX_QUEUED_PER_SOURCE alerts per source in one run, so the
    # review queue is spread across different sources, not one channel.
    bot = None
    queued_per_source = Counter()
    freshness_cutoff = datetime.now(timezone.utc) - timedelta(
        hours=config.FRESHNESS_HOURS)
    for opp in all_items:
        if not _prepare(conn, opp):
            continue
        scam = check_scam(opp.text)
        if scam.blocked:
            blocked += 1
            log.info("blocked: %s (%s)", opp.title[:80], "; ".join(scam.reasons))
            continue
        corroboration = len(by_project.get(opp.project_key, set()))
        score, reasons = score_opportunity(
            opp, corroboration=corroboration,
            scam_penalty=scam.penalty, scam_bonus=scam.bonus)
        opp.score, opp.reasons = score, reasons
        opp_id = db.insert_opportunity(conn, opp)
        if opp_id is None:
            continue  # duplicate fingerprint: already in the database
        new += 1
        opp.id = opp_id
        if score < threshold:
            continue
        posted = opp.posted_at
        if posted is not None:
            if posted.tzinfo is None:
                posted = posted.replace(tzinfo=timezone.utc)
            if posted < freshness_cutoff:
                log.info("too old to queue: %s (%s)", opp.title[:80], opp.source)
                continue
        if queued_per_source[opp.source] >= config.MAX_QUEUED_PER_SOURCE:
            log.info("source cap reached, skipping: %s (%s)",
                     opp.title[:80], opp.source)
            continue
        db.update_status(conn, opp_id, "queued")
        queued += 1
        queued_per_source[opp.source] += 1
        row = db.get_by_id(conn, opp_id)
        if config.DEMO_MODE:
            print("\n--- DEMO ALERT (not sent) ---")
            print(format_review(row))
        elif config.REVIEW_CHAT_ID and config.BOT_TOKEN:
            if bot is None:
                bot = Bot(token=config.BOT_TOKEN)
            try:
                await bot.send_message(chat_id=config.REVIEW_CHAT_ID,
                                       text=format_review(row), parse_mode="HTML",
                                       reply_markup=review_keyboard(opp_id))
                published += 0  # sent to review only; publishing happens on Approve
            except Exception as exc:  # noqa: BLE001
                log.warning("could not send review for #%d: %s", opp_id, exc)

    summary = {"collected": collected, "new": new, "queued": queued,
               "blocked": blocked, "published": published}
    log.info("summary: collected=%(collected)d new=%(new)d queued=%(queued)d "
             "blocked=%(blocked)d published=%(published)d", summary)
    print(f"Summary: collected {collected} / new {new} / queued {queued} / "
          f"blocked {blocked} / published {published}")
    conn.close()
    return summary


async def run_bot():
    """Long polling, for interactive commands on your PC."""
    if not config.BOT_TOKEN:
        print("BOT_TOKEN is missing. Copy .env.example to .env and fill it in.")
        return
    app = Application.builder().token(config.BOT_TOKEN).build()
    register_handlers(app)
    log.info("Bot started (long polling). Press Ctrl+C to stop.")
    await app.initialize()
    await app.start()
    await app.updater.start_polling()
    try:
        await asyncio.Event().wait()
    finally:
        await app.updater.stop()
        await app.stop()
        await app.shutdown()


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "collect"
    if mode == "bot":
        asyncio.run(run_bot())
    else:
        asyncio.run(run_collection())


if __name__ == "__main__":
    main()
