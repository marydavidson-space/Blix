"""Format the alert cards and the Approve / Reject / Later buttons."""

import html

from telegram import InlineKeyboardButton, InlineKeyboardMarkup


def review_keyboard(opp_id):
    """Buttons for the private review channel. Only the admin may use them."""
    return InlineKeyboardMarkup([[
        InlineKeyboardButton("✅ Approve", callback_data=f"approve:{opp_id}"),
        InlineKeyboardButton("❌ Reject", callback_data=f"reject:{opp_id}"),
        InlineKeyboardButton("Later", callback_data=f"later:{opp_id}"),
    ]])


def format_card(row):
    """HTML card for the public channel. `row` is a database row (dict)."""
    title = html.escape(row.get("title") or "Untitled")
    body = html.escape((row.get("body") or "")[:600])
    url = html.escape(row.get("url") or "")
    score = row.get("score", 0)
    reasons = html.escape(row.get("reasons") or "")
    reason_lines = "\n".join(f"• {r}" for r in reasons.split("\n") if r) if reasons else ""
    text = f"🎁 <b>{title}</b>\n\n{body}\n"
    if url:
        text += f'\n🔗 <a href="{url}">Open link</a>\n'
    text += f"\n⭐ Score: <b>{score}/100</b>\n"
    if reason_lines:
        text += f"\n{reason_lines}\n"
    text += "\n⚠️ Do your own research. Never share your seed phrase. Admins will never DM you first."
    return text


def format_review(row):
    """Longer card for the review channel, with the score breakdown."""
    card = format_card(row)
    return card + f"\n\n🆔 ID: <code>{row.get('id')}</code>  •  Source: {html.escape(row.get('source') or '')}"
