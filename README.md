# Blix Radar — free Telegram airdrop alert bot

A Telegram bot that finds crypto earning opportunities — airdrops, testnets,
free NFT mints, quests, points programs, faucets, learn-and-earn, small
$1–$20 rewards — from free public sources only. Nothing is published to
your public channel until you press **Approve** in your private review
channel.

**Cost: $0.** No paid API, no credit card, no trial. No X/Twitter API,
no scraping x.com, no Telegram user account — only the Bot API.

## How it works

1. **Collect** — Telegram public channels (via `https://t.me/s/<channel>`),
   RSS feeds, Reddit RSS, and the DefiLlama public API.
2. **Deduplicate** — in SQLite (`data/bot.db`), by canonical URL + title.
3. **Score** — 0–100, with reasons. Cross-source corroboration counts most.
4. **Scam filter** — seed-phrase / wallet-validation / "send ETH to claim"
   posts are hard-blocked and never sent.
5. **Review** — candidates above the threshold go to your private review
   channel with Approve / Reject / Later buttons. Only your Telegram
   user ID can press them. Approve publishes a card to the public channel.

## The two halves (read this first)

- **Collector (cron):** runs every 20 minutes on GitHub Actions, or when
  you run `python -m app.main collect`. It only collects, scores and
  sends review alerts. It does not answer commands.
- **Bot (long polling):** runs only when you start it locally on your PC
  with `python -m app.main bot`. This is what answers `/start`, `/latest`,
  `/queue`, `/why`, `/stats`, `/threshold`, `/mute`, `/sources`, and
  handles the Approve buttons.

You need both: the cron finds opportunities, the local bot lets you
approve them.

## Setup — BotFather (free, 2 minutes)

1. In Telegram, open **@BotFather** (blue tick), tap Start, send `/newbot`.
2. Give it a display name (e.g. `Blix Radar`) and a username ending in
   `bot` (e.g. `Blix_Radarbot`). Your bot link is `t.me/Blix_Radarbot`.
3. BotFather replies with a token like `123456:ABC...`. Keep it secret.
   Never post it in public, and never commit it to git.

## Setup — your IDs

- **Your user ID:** in Telegram, open **@userinfobot**, tap Start. It
  replies with your numeric ID. That is `ADMIN_USER_ID`.
- **Chat IDs:** create two channels in Telegram:
  - a **private** channel for review (only you in it),
  - a **public** channel where approved alerts go.
  Add your bot to both channels as an admin (channel → Edit → Administrators
  → Add Admin → search for your bot → give it permission to post messages).
  To get a channel's ID, post any message in the channel, forward it to
  **@userinfobot**, and read the "Forwarded from channel" ID — it is a
  negative number like `-1001234567890`. That is `REVIEW_CHAT_ID` and
  `PUBLIC_CHAT_ID`.

## Setup — local run

```
git clone <your-repo-url>
cd airdrop-radar
cp .env.example .env
# edit .env: BOT_TOKEN, ADMIN_USER_ID, REVIEW_CHAT_ID, PUBLIC_CHAT_ID
python -m venv .venv
.venv\Scripts\activate        # on Windows; on Mac/Linux: source .venv/bin/activate
pip install -r requirements.txt
python -m app.main collect    # one test run, DEMO_MODE=false sends review alerts
python -m app.main bot        # long polling, for commands and Approve buttons
```

To test without touching Telegram at all, set `DEMO_MODE=true` in `.env`
and run `python -m app.main collect` — alerts are printed to the console.

## Deploy — GitHub Actions (free)

The repo **must be PUBLIC** for free scheduled workflows. Private repos
only get scheduled workflows on paid GitHub plans, so keep it public —
and never put secrets in the code.

1. Create a **public** repository on GitHub and push this project to it.
2. In the repo, go to **Settings → Secrets and variables → Actions →
   New repository secret**, and add each of these:
   `BOT_TOKEN`, `ADMIN_USER_ID`, `REVIEW_CHAT_ID`, `PUBLIC_CHAT_ID`,
   `SCORE_THRESHOLD` (e.g. `60`).
3. Go to **Actions → Collect airdrop opportunities → Run workflow**
   to test it once. After that it runs every 20 minutes by itself.
4. The workflow restores `data/bot.db` from the repo, runs the collector,
   and commits the updated database back with `[skip ci]` in the message,
   so the next run remembers what it already sent.

## Back up the database

`data/bot.db` is the bot's memory: seen messages, fingerprints, queue
and published items. It is committed to the repo by the workflow, so
GitHub is already a backup. For an extra copy, download
`data/bot.db` from the repo, or copy it from your PC before deleting
anything. If you lose it, the bot will re-send old opportunities as new.

## Commands

- `/start` — hello and command list
- `/latest` — last published alerts
- `/queue` — pending review items, with short IDs
- `/why <id>` — full score breakdown for one item
- `/stats` — counts by status
- `/threshold <0-100>` — change the minimum score for review
- `/mute <word>` — add a blocklist keyword
- `/sources` — sources and when each last succeeded

## Safety notes

- Never share your seed phrase or private key with anyone, and never
  send crypto to "claim" an airdrop. This bot hard-blocks posts that
  ask for those things, but always do your own research.
- If a source needs a paid key, this bot skips it. It never uses X/Twitter.
