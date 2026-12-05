"""Telegram commands and Approve / Reject / Later buttons.

Only ADMIN_USER_ID may press the buttons. Anyone else gets a short
'not allowed' reply and nothing happens.
"""

from telegram import Update
from telegram.ext import CallbackQueryHandler, CommandHandler, ContextTypes

from . import config, db
from .publisher import format_card, format_review, review_keyboard


def _db():
    return db.connect(config.DB_PATH)


def _is_admin(update):
    return update.effective_user and update.effective_user.id == config.ADMIN_USER_ID


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Hi, I am Blix Radar. I find free crypto earning opportunities "
        "(airdrops, testnets, quests, faucets) and send them for review "
        "before anything is published.\n\n"
        "Commands: /latest /queue /why <id> /stats /threshold <0-100> "
        "/mute <word> /sources")


async def latest(update: Update, context: ContextTypes.DEFAULT_TYPE):
    conn = _db()
    rows = db.get_latest_published(conn, 5)
    conn.close()
    if not rows:
        await update.message.reply_text("Nothing published yet.")
        return
    for row in rows:
        await update.message.reply_html(format_card(row))


async def queue(update: Update, context: ContextTypes.DEFAULT_TYPE):
    conn = _db()
    rows = db.get_pending(conn, 20)
    conn.close()
    if not rows:
        await update.message.reply_text("Review queue is empty.")
        return
    lines = [f"#{r['id']} ({r['score']}) {r['title'][:80]}" for r in rows]
    await update.message.reply_text("Pending review:\n" + "\n".join(lines))


async def why(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("Use: /why <id>  e.g. /why 12")
        return
    try:
        opp_id = int(context.args[0])
    except ValueError:
        await update.message.reply_text("That id is not a number.")
        return
    conn = _db()
    row = db.get_by_id(conn, opp_id)
    conn.close()
    if not row:
        await update.message.reply_text(f"No opportunity with id {opp_id}.")
        return
    await update.message.reply_html(format_review(row))


async def stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    conn = _db()
    counts = db.get_stats(conn)
    conn.close()
    lines = [f"{k}: {v}" for k, v in sorted(counts.items())]
    await update.message.reply_text("Counts by status:\n" + "\n".join(lines))


async def threshold(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text(f"Current threshold: {config.SCORE_THRESHOLD}")
        return
    try:
        value = int(context.args[0])
    except ValueError:
        await update.message.reply_text("Give a number 0-100.")
        return
    if not 0 <= value <= 100:
        await update.message.reply_text("Give a number 0-100.")
        return
    conn = _db()
    db.set_setting(conn, "threshold", str(value))
    conn.close()
    config.SCORE_THRESHOLD = value
    await update.message.reply_text(f"Threshold set to {value}.")


async def mute(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("Use: /mute <word>")
        return
    conn = _db()
    words = db.add_mute_word(conn, " ".join(context.args))
    conn.close()
    await update.message.reply_text("Muted words: " + ", ".join(words))


async def sources(update: Update, context: ContextTypes.DEFAULT_TYPE):
    conn = _db()
    rows = db.get_source_status(conn)
    conn.close()
    if not rows:
        await update.message.reply_text("No source has run yet.")
        return
    lines = []
    for r in rows:
        lines.append(f"{r['source']}: {r['items']} items, last ok {r['last_ok'] or 'never'}"
                     + (f", error: {r['last_error']}" if r["last_error"] else ""))
    await update.message.reply_text("\n".join(lines))


async def button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    if not _is_admin(update):
        await query.edit_message_text("Sorry, only the owner can approve.")
        return
    try:
        action, opp_id = query.data.split(":", 1)
        opp_id = int(opp_id)
    except ValueError:
        return
    conn = _db()
    row = db.get_by_id(conn, opp_id)
    if not row:
        conn.close()
        await query.edit_message_text("That opportunity no longer exists.")
        return
    if action == "approve":
        if config.PUBLIC_CHAT_ID and not config.DEMO_MODE:
            await context.bot.send_message(chat_id=config.PUBLIC_CHAT_ID,
                                           text=format_card(row), parse_mode="HTML")
        db.update_status(conn, opp_id, "published")
        await query.edit_message_text(f"✅ Approved and published: {row['title'][:100]}")
    elif action == "reject":
        db.update_status(conn, opp_id, "rejected")
        await query.edit_message_text(f"❌ Rejected: {row['title'][:100]}")
    elif action == "later":
        db.update_status(conn, opp_id, "later")
        await query.edit_message_text(f"Saved for later: {row['title'][:100]}")
    conn.close()


def register(app):
    """Attach every command and the button handler to the bot."""
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("latest", latest))
    app.add_handler(CommandHandler("queue", queue))
    app.add_handler(CommandHandler("why", why))
    app.add_handler(CommandHandler("stats", stats))
    app.add_handler(CommandHandler("threshold", threshold))
    app.add_handler(CommandHandler("mute", mute))
    app.add_handler(CommandHandler("sources", sources))
    app.add_handler(CallbackQueryHandler(button))
