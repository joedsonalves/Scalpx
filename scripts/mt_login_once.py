"""One-time interactive login: opens a visible browser, you log in by hand (same account as
always), and the session gets saved for the headless price feed to reuse.

Run with: .venv\\Scripts\\python.exe scripts\\mt_login_once.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scalpx.price_feed import save_login_state

if __name__ == "__main__":
    save_login_state()
