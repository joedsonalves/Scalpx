"""Sanity check for scalpx.grid_engine against a synthetic tick stream -- no network, no
terminal. Not a real edge/no-edge measurement (PRD.md Section 1 needs real ticks for that), just
confirms the engine runs, opens/closes baskets, and the P&L math doesn't blow up.

Run with: .venv\\Scripts\\python.exe scripts\\test_grid_engine_synthetic.py
"""

import random
import sys
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scalpx.grid_engine import GridConfig, GridPaperEngine


def synthetic_ticks(n: int, start_price: float = 0.99600, seed: int = 7):
    random.seed(seed)
    price = start_price
    ts = datetime(2026, 9, 10, 0, 0, 0)
    for _ in range(n):
        price += random.uniform(-0.00006, 0.00006)
        spread = 0.00005
        yield ts, price - spread / 2, price + spread / 2
        ts += timedelta(seconds=5)


def main() -> None:
    config = GridConfig()
    engine = GridPaperEngine(config)

    leg_count = 0
    snapshot_count = 0

    def on_leg(session, leg):
        nonlocal leg_count
        leg_count += 1

    def on_snapshot(session, ts, bid, ask, net_pnl):
        nonlocal snapshot_count
        snapshot_count += 1

    engine.on_leg_filled = on_leg
    engine.on_snapshot = on_snapshot

    for ts, bid, ask in synthetic_ticks(20_000):
        engine.on_tick(ts, bid, ask)

    print(f"legs filled: {leg_count}")
    print(f"snapshots: {snapshot_count}")
    print(f"baskets closed: {len(engine.closures)}")
    if engine.closures:
        reasons = {}
        net_total = 0.0
        for c in engine.closures:
            reasons[c.reason] = reasons.get(c.reason, 0) + 1
            net_total += c.realized_pnl_net_usd
        print(f"close reasons: {reasons}")
        print(f"sum net pnl (illustrative, unverified pip value): {net_total:.4f} USD")
        print(f"avg legs per basket: {sum(len(c.session.legs) for c in engine.closures) / len(engine.closures):.2f}")


if __name__ == "__main__":
    main()
