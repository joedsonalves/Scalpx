# CLAUDE.md — Technical Notes for Scalpx

## Project overview

Scalpx is a fixed-lot grid/DCA scalping engine for the MetaTrader Web terminal
(`web.metatrader.app`), instrumented to test whether the strategy has real edge net of spread/swap.
It runs on a demo account, remapped to a fictional 10 USD bankroll while in development
(`virtual = 10 + (real - 100000)`, see `PRD.md` §2). No real funds are touched in v1.

See `PRD.md` for full scope and `Scalpx-Vault/` (Obsidian) for project memory — decisions, rules,
gotchas, open questions.

## Sizing decision

Fixed lot size on every grid level. No martingale, no loss-scaled multiplier — classic martingale
has exponential ruin risk even in demo, and the learned behavior would not transfer safely to real
funds. See `PRD.md` §3 and `Scalpx-Vault/regras/`.

## Execution architecture

`web.metatrader.app` has no documented public API. The Council (see below) reviewed my v1 default
(own headless browser) and all five personas converged it's the worst route for this specific
case: DOM automation latency (hundreds of ms to seconds per action) is physically incompatible with
"high frequency," it's fragile to unannounced UI changes, and it likely violates the broker's ToS —
account ban risk in demo, loss-of-funds-without-recourse risk on a real account.

**Current default (`PRD.md` §4), pending a same-day Phase 0 check**: `MetaQuotes-Demo` looks like a
standard MT5 server name — the same login credentials probably connect directly to a desktop MT5
terminal. If so, the official `MetaTrader5` Python package works against it (Windows VPS + desktop
terminal), and the "no API" problem disappears entirely. If that check fails, a paid third-party
bridge (MetaApi, mtapi.online) comes before a homegrown scraper. Own headless browser is now the
last resort, not the default. See `Scalpx-Vault/decisoes/ADR 001 - Divergencias entre meu PRD e o
veredito do Conselho.md` for the full reasoning.

Whichever route wins, isolate execution behind an interface (`open_position`, `close_position`,
`get_positions`, `get_tick`) — sizing engine, risk engine, and logger must never know the
implementation underneath.

## Process isolation

The execution/close-position engine must run as an isolated process from any research/analysis
component — a crash or timeout elsewhere must never block closing an open grid session. Same
principle as MemeAlpha's whale tracker / research orchestrator / snipe listener separation.

## Council (CLAUDE-CONCIL)

Shared sibling tool at `../MemeAlpha/MemeAlpha/CLAUDE-CONCIL/`, calibrated for crypto/finance/trade
bots. Used only when explicitly requested during development, never triggered by the bot at
runtime. Invoke directly via `backend.council.run_full_council(raw_briefing)` — no need to run the
full frontend/backend service for a one-off deliberation. Sessions land in
`Scalpx-Vault/sessoes/`.

## Gotchas

- `virtual = 10 + (real - 100000)` is a display label only — the broker computes margin/margin
  call/stop-out against the real 100,000 balance, not the virtual one. A virtual risk engine that
  replicates that mechanics against the virtual bankroll is Gate 0, built before any entry logic.
  See `Scalpx-Vault/armadilhas/Margem calculada sobre o saldo real nunca sobre a banca virtual.md`.

## Real-funds gate

No real-money execution credential may live on any host/process running broad-permission
automation. All gate criteria are in `PRD.md` §7 — do not relax them without the user's explicit
sign-off, and log the change as an ADR.
