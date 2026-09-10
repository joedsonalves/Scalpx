"""Wires the live price feed into the paper-mode grid engine and SQLite storage.
Never sends an order -- see scalpx/grid_engine.py and PRD.md Section 3/5.

Run with: .venv\\Scripts\\python.exe scripts\\run_paper_mode.py
"""

import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scalpx import storage
from scalpx.grid_engine import GridConfig, GridPaperEngine
from scalpx.price_feed import stream_ticks

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "scalpx_paper.db"


def main() -> None:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = storage.connect(DB_PATH)

    config = GridConfig()
    cur = conn.execute(
        """INSERT INTO config_versions
           (name, grid_spacing_pips, max_levels, lot_size, basket_sl_pct, time_stop_hours,
            take_profit_pips, regime_filter_enabled, virtual_bankroll_usd,
            pip_value_usd_per_lot_unit, notes, active_from)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            "council-defaults-v1",
            config.spacing_pips,
            config.max_legs,
            config.lot_size,
            config.basket_sl_pct,
            config.time_stop_hours,
            config.take_profit_pips,
            int(config.regime_filter_enabled),
            config.virtual_bankroll_usd,
            config.pip_value_usd_per_lot_unit,
            "Council starting estimates, unverified against real AUDCAD spec (PRD Sec 10 Q2)",
            datetime.now(timezone.utc).isoformat(),
        ),
    )
    config_version_id = cur.lastrowid
    conn.commit()

    session_ids: dict[int, int] = {}  # id(session) -> grid_sessions.id

    def persist_session_open(session, conn=conn, cvid=config_version_id, ids=session_ids):
        cur = conn.execute(
            """INSERT INTO grid_sessions (symbol, direction, opened_at, config_version_id,
               regime_at_open, status) VALUES (?, ?, ?, ?, ?, ?)""",
            (
                session.symbol,
                session.direction,
                session.opened_at.isoformat(),
                cvid,
                str(session.regime_atr_at_open) if session.regime_atr_at_open is not None else None,
                "open",
            ),
        )
        ids[id(session)] = cur.lastrowid
        conn.commit()

    def on_leg_filled(session, leg):
        if id(session) not in session_ids:
            persist_session_open(session)
        conn.execute(
            """INSERT INTO grid_levels (session_id, ts, leg_index, lot_size, fill_price,
               spread_at_fill) VALUES (?, ?, ?, ?, ?, ?)""",
            (
                session_ids[id(session)],
                leg.ts.isoformat(),
                len(session.legs),
                config.lot_size,
                leg.price,
                leg.spread_at_fill,
            ),
        )
        conn.commit()
        print(f"[leg] {session.direction} #{len(session.legs)} @ {leg.price:.5f}")

    def on_snapshot(session, ts, bid, ask, net_pnl):
        if id(session) not in session_ids:
            return
        conn.execute(
            """INSERT INTO session_snapshots (session_id, ts, weighted_avg_price, levels_open,
               floating_pnl_virtual_usd) VALUES (?, ?, ?, ?, ?)""",
            (session_ids[id(session)], ts.isoformat(), session.avg_price, len(session.legs), net_pnl),
        )
        conn.commit()

    def on_closed(closure):
        sid = session_ids.pop(id(closure.session), None)
        if sid is None:
            return
        conn.execute(
            "UPDATE grid_sessions SET closed_at = ?, status = ? WHERE id = ?",
            (closure.ts.isoformat(), f"closed_{closure.reason}", sid),
        )
        conn.execute(
            """INSERT INTO closures (session_id, ts, close_reason, realized_pnl_gross_usd,
               realized_pnl_net_usd, mae_usd, mfe_usd, total_spread_paid_usd, levels_used,
               duration_seconds) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                sid,
                closure.ts.isoformat(),
                closure.reason,
                closure.realized_pnl_gross_usd,
                closure.realized_pnl_net_usd,
                closure.session.mae_usd,
                closure.session.mfe_usd,
                closure.total_spread_paid_usd,
                len(closure.session.legs),
                (closure.ts - closure.session.opened_at).total_seconds(),
            ),
        )
        conn.commit()
        print(
            f"[closed] {closure.reason} legs={len(closure.session.legs)} "
            f"net={closure.realized_pnl_net_usd:.4f} USD"
        )

    engine = GridPaperEngine(config)
    engine.on_leg_filled = on_leg_filled
    engine.on_snapshot = on_snapshot
    engine.on_closed = on_closed

    print(f"Gravando em {DB_PATH}. Ctrl+C para parar.")
    stream_ticks(on_tick=engine.on_tick, symbol=config.symbol, poll_interval_seconds=3.0)


if __name__ == "__main__":
    main()
