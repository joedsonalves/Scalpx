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

`web.metatrader.app` has no documented public API. Two programmatic routes exist:

1. Official `MetaTrader5` Python package — connects to a locally installed desktop terminal, not
   this web terminal. Would require installing and logging into MT5 desktop separately.
2. Own headless browser (Playwright) automating `web.metatrader.app` directly — same pattern the
   sibling MemeAlpha project uses for its tracked sites. No desktop terminal or paid third-party
   bridge (MetaApi, mtapi.online, etc.) required.

Route 2 is the current default (`PRD.md` §4), pending a Phase 0 check of whether the terminal talks
to its backend over a readable WebSocket JSON channel — if so, that may be faster and more
resilient than DOM automation (`PRD.md` §10, question 1).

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

- Nothing yet — populate `Scalpx-Vault/armadilhas/` as they show up.

## Real-funds gate

No real-money execution credential may live on any host/process running broad-permission
automation. All gate criteria are in `PRD.md` §7 — do not relax them without the user's explicit
sign-off, and log the change as an ADR.
