"""Own headless browser against web.metatrader.app -- PRD.md Section 4, ADR 001 Section 3
(same "own headless bot, storage_state persisted" pattern as the sibling MemeAlpha project).

This is read-only: it never touches the "Nova ordem" flow, only reads the quotes panel.

Uses launch_persistent_context (full browser profile dir) rather than storage_state -- the
latter only captures cookies/localStorage, and a first attempt showed the headless session
falling back to the login screen, which means this app leans on something storage_state doesn't
carry (IndexedDB is the leading suspect). A persistent profile directory captures everything.

Two entry points:
  - save_login_state(): headed, one-time, human logs in manually, profile dir gets created.
  - stream_ticks(): headless, reuses the saved profile dir, polls bid/ask for one symbol.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from datetime import datetime, timezone
from pathlib import Path

from playwright.sync_api import sync_playwright

TERMINAL_URL = "https://web.metatrader.app/terminal?lang=pt"
DEFAULT_PROFILE_DIR = Path(__file__).resolve().parent.parent / "data" / "mt_browser_profile"

TickCallback = Callable[[datetime, float, float], None]


def save_login_state(profile_dir: Path = DEFAULT_PROFILE_DIR, timeout_seconds: int = 300) -> bool:
    """Opens a visible browser window on a persistent profile dir. Human logs in by hand. Polls
    for the quotes panel to confirm login. The profile dir itself is the saved state -- nothing
    else to serialize."""
    profile_dir.mkdir(parents=True, exist_ok=True)

    with sync_playwright() as p:
        context = p.chromium.launch_persistent_context(
            user_data_dir=str(profile_dir),
            headless=False,
            args=["--start-maximized"],
            no_viewport=True,
        )
        page = context.pages[0] if context.pages else context.new_page()
        page.bring_to_front()
        page.goto(TERMINAL_URL)

        print(f"Browser aberto. Loga manualmente na conta ate {timeout_seconds}s.")
        deadline = time.monotonic() + timeout_seconds
        logged_in = False
        while time.monotonic() < deadline:
            try:
                text = page.inner_text("body")
            except Exception:
                text = ""
            if "Saldo" in text:
                logged_in = True
                break
            time.sleep(2)

        if logged_in:
            print(f"Login confirmado. Perfil salvo em {profile_dir}")
        else:
            print("Timeout esperando login.")

        context.close()
        return logged_in


def _read_symbol_row(page, symbol: str) -> tuple[float, float] | None:
    """Reads bid/ask for `symbol` from the quotes panel via DOM text (see PRD.md Section 10,
    question 1: no readable WebSocket was found in this session's network capture, so this reads
    the rendered quotes table instead)."""
    rows = page.evaluate(
        """(symbol) => {
            const bodyText = document.body.innerText;
            const lines = bodyText.split("\\n").map(l => l.trim()).filter(Boolean);
            const idx = lines.indexOf(symbol);
            if (idx === -1 || idx + 2 >= lines.length) return null;
            const bid = parseFloat(lines[idx + 1]);
            const ask = parseFloat(lines[idx + 2]);
            if (Number.isNaN(bid) || Number.isNaN(ask)) return null;
            return [bid, ask];
        }""",
        symbol,
    )
    if rows is None:
        return None
    return float(rows[0]), float(rows[1])


def stream_ticks(
    on_tick: TickCallback,
    symbol: str = "AUDCAD",
    profile_dir: Path = DEFAULT_PROFILE_DIR,
    poll_interval_seconds: float = 2.0,
    max_ticks: int | None = None,
    max_seconds: float | None = None,
) -> None:
    if not profile_dir.exists():
        raise FileNotFoundError(f"{profile_dir} nao existe. Rode save_login_state() uma vez primeiro.")

    with sync_playwright() as p:
        context = p.chromium.launch_persistent_context(
            user_data_dir=str(profile_dir),
            headless=True,
            viewport={"width": 200, "height": 200},
            args=["--disable-gpu"],
        )
        page = context.pages[0] if context.pages else context.new_page()
        page.goto(TERMINAL_URL)
        page.wait_for_timeout(3000)
        # The live chart (canvas, redrawn continuously) is almost certainly the real CPU/GPU
        # cost here, not reading a text panel -- kill it, we only read the quotes table.
        page.evaluate(
            """() => {
                document.querySelectorAll('canvas').forEach(c => {
                    c.remove();
                });
            }"""
        )

        last: tuple[float, float] | None = None
        count = 0
        consecutive_misses = 0
        start = time.monotonic()
        # ~2 minutes worth of misses at the given poll interval before giving up loudly --
        # a silently-expired session (falls back to the login screen) would otherwise sit
        # here forever "succeeding" at doing nothing for a multi-day unattended run.
        max_consecutive_misses = max(10, int(120 / poll_interval_seconds))
        try:
            while max_ticks is None or count < max_ticks:
                if max_seconds is not None and (time.monotonic() - start) > max_seconds:
                    break
                reading = _read_symbol_row(page, symbol)
                if reading is None:
                    consecutive_misses += 1
                    if consecutive_misses >= max_consecutive_misses:
                        raise RuntimeError(
                            f"{consecutive_misses} leituras seguidas sem preco -- sessao pode "
                            "ter caido (tela de login?). Rode mt_login_once.py de novo."
                        )
                elif reading != last:
                    consecutive_misses = 0
                    ts = datetime.now(timezone.utc)
                    on_tick(ts, reading[0], reading[1])
                    last = reading
                    count += 1
                time.sleep(poll_interval_seconds)
        finally:
            context.close()
