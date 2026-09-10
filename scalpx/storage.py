"""SQLite storage matching the schema in PRD.md Section 5.

Paper mode only: is_simulated is implicit (this whole engine never sends a real order), but the
column names mirror what the live engine will use later so the same queries/dashboards work
unchanged once execution is wired in.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS config_versions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    grid_spacing_pips REAL NOT NULL,
    max_levels INTEGER NOT NULL,
    lot_size REAL NOT NULL,
    basket_sl_pct REAL NOT NULL,
    time_stop_hours REAL NOT NULL,
    take_profit_pips REAL NOT NULL,
    regime_filter_enabled INTEGER NOT NULL,
    virtual_bankroll_usd REAL NOT NULL,
    pip_value_usd_per_lot_unit REAL NOT NULL,
    notes TEXT,
    active_from TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS grid_sessions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    symbol TEXT NOT NULL,
    direction TEXT NOT NULL,
    opened_at TEXT NOT NULL,
    closed_at TEXT,
    config_version_id INTEGER NOT NULL REFERENCES config_versions(id),
    regime_at_open TEXT,
    status TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS grid_levels (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id INTEGER NOT NULL REFERENCES grid_sessions(id),
    ts TEXT NOT NULL,
    leg_index INTEGER NOT NULL,
    lot_size REAL NOT NULL,
    fill_price REAL NOT NULL,
    spread_at_fill REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS session_snapshots (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id INTEGER NOT NULL REFERENCES grid_sessions(id),
    ts TEXT NOT NULL,
    weighted_avg_price REAL NOT NULL,
    levels_open INTEGER NOT NULL,
    floating_pnl_virtual_usd REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS closures (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id INTEGER NOT NULL REFERENCES grid_sessions(id) UNIQUE,
    ts TEXT NOT NULL,
    close_reason TEXT NOT NULL,
    realized_pnl_gross_usd REAL NOT NULL,
    realized_pnl_net_usd REAL NOT NULL,
    mae_usd REAL NOT NULL,
    mfe_usd REAL NOT NULL,
    total_spread_paid_usd REAL NOT NULL,
    levels_used INTEGER NOT NULL,
    duration_seconds REAL NOT NULL
);
"""


def connect(db_path: str | Path) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(SCHEMA)
    return conn
