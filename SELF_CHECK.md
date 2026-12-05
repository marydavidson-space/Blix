# Step 10 — self-check, run live on 2026-12-06

All checks were run here in DEMO_MODE (no Telegram messages sent).
The test database was deleted after the checks, so your first real
run starts clean.

## 1. Run twice in a row — zero duplicates: PASS

- Run 1: `collected 316 / new 315 / queued 0 / blocked 1`
- Run 2: `collected 278 / new 0 / queued 0 / blocked 1`
- Second run collected the same items again, but `new 0` — every
  fingerprint was already in SQLite, so nothing was stored twice.

## 2. Seed-phrase test string is hard-blocked: PASS

- `check_scam("Claim now! Send us your seed phrase to validate your wallet")`
  → `blocked: True`
- In the live run, one DefiLlama protocol ("Blackboard Aster") was
  blocked for the same reason and was never stored as approvable.

## 3. Price-hype string loses points: PASS

- Hype: `"100x moon gem pump it"` + airdrop/claim, news tier
  → score **18** (keywords +8, hype −10)
- Genuine, corroborated: `"Free testnet airdrop quest claim points"`,
  3 sources, news tier → score **70**

## 4. One broken feed does not stop the run: PASS

In the live runs, all of these failed per-source and the run still
finished with a summary line:
- CoinDesk RSS: `429 Too Many Requests` (rate limit)
- Reddit RSS (`r/CryptoCurrency`, `r/airdrops`): `404 Not Found`
- Telegram `airdropfinder`: server disconnected mid-fetch

Each failure was logged with its source name, recorded in
`source_status`, and the other sources still collected.

## 5. Queue / DEMO alerts work: PASS

With `SCORE_THRESHOLD=30` on a fresh test database:
`collected 336 / new 335 / queued 15 / blocked 1`
15 DEMO alerts were printed to the console, none sent to Telegram.
Top live score at the default threshold 60 was 33, so at 60 nothing
queues — that is the filter working, not a bug. Use `/threshold 30`
in the bot if you want more candidates in review.

## Known source notes (live, 2026-12-06)

- AirdropAlert's `/rss-feed/` and CryptoSlate's `/feeds/` return HTML
  pages, not RSS. The working feeds are `/feed/` for both — config.py
  uses those, and says so in a comment.
- Reddit RSS is unreliable, as warned in the code: it returned an
  empty Atom feed / 404 in this run.
- DefiLlama worked: 233 new protocols in 30 days, plus fast-chain
  checks over the 15 biggest chains.
