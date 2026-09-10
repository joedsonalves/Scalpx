"""Regime filter (PRD.md Section 3.8): block new grid baskets when volatility signals a
directional trend, since grid/DCA is fragile specifically in trend.

MVP implementation uses the ATR-percentile branch of the PRD's filter ("ADX > 25, ou ATR acima do
percentil 80"), not ADX -- ADX needs OHLC bars with directional-movement bookkeeping that isn't
worth building before the paper-mode data confirms the filter is even worth having (PRD.md Section
1: if 500 baskets show no measurable difference with/without the filter, there is no edge here).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta


@dataclass
class Bar:
    start: datetime
    open: float
    high: float
    low: float
    close: float

    @property
    def true_range(self) -> float:
        return self.high - self.low


@dataclass
class BarAggregator:
    """Folds a mid-price tick stream into fixed-duration bars."""

    bar_seconds: int = 60
    _current: Bar | None = field(default=None, init=False)
    bars: list[Bar] = field(default_factory=list, init=False)

    def add_tick(self, ts: datetime, mid: float) -> Bar | None:
        """Feed one tick. Returns the bar that just closed, if any."""
        if self._current is None:
            self._current = Bar(start=ts, open=mid, high=mid, low=mid, close=mid)
            return None

        elapsed = (ts - self._current.start).total_seconds()
        if elapsed >= self.bar_seconds:
            closed = self._current
            self.bars.append(closed)
            self._current = Bar(start=ts, open=mid, high=mid, low=mid, close=mid)
            return closed

        self._current.high = max(self._current.high, mid)
        self._current.low = min(self._current.low, mid)
        self._current.close = mid
        return None


@dataclass
class RegimeFilter:
    """True when volatility is elevated enough to skip opening a new basket."""

    lookback_bars: int = 100
    atr_period: int = 14
    percentile_threshold: float = 80.0

    def _atr_series(self, bars: list[Bar]) -> list[float]:
        trs = [b.true_range for b in bars]
        atrs: list[float] = []
        for i in range(len(trs)):
            window = trs[max(0, i - self.atr_period + 1) : i + 1]
            atrs.append(sum(window) / len(window))
        return atrs

    def blocks_new_basket(self, bars: list[Bar]) -> tuple[bool, float | None, float | None]:
        """Returns (blocked, current_atr, threshold_atr). Not enough history -> never blocks."""
        if len(bars) < max(self.atr_period, 10):
            return False, None, None

        window = bars[-self.lookback_bars :]
        atrs = self._atr_series(window)
        current_atr = atrs[-1]

        sorted_atrs = sorted(atrs)
        rank = sorted_atrs.index(current_atr) if current_atr in sorted_atrs else len(sorted_atrs) - 1
        percentile = 100.0 * rank / max(1, len(sorted_atrs) - 1)
        threshold_atr = sorted_atrs[int(len(sorted_atrs) * self.percentile_threshold / 100.0) - 1]

        return percentile >= self.percentile_threshold, current_atr, threshold_atr
