"""Quick smoke test: read a handful of live ticks headless and print them, before trusting the
feed inside the full paper-mode run.

Run with: .venv\\Scripts\\python.exe scripts\\test_price_feed.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scalpx.price_feed import stream_ticks


def on_tick(ts, bid, ask):
    print(f"{ts.isoformat()}  bid={bid:.5f}  ask={ask:.5f}  spread={ask - bid:.5f}")


if __name__ == "__main__":
    stream_ticks(on_tick=on_tick, max_ticks=5, poll_interval_seconds=2.0, max_seconds=30)
