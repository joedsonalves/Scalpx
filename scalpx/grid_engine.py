"""Paper-mode grid/DCA engine -- PRD.md Section 3.

No order is ever sent anywhere. This consumes a bid/ask tick stream and simulates what a
fixed-lot grid basket would have done, so we can measure whether the strategy (with and without
the regime filter) beats doing nothing, before wiring up any real execution route.

Key numbers (spacing, max legs, basket stop-loss %, time stop, pip value) are the Council's
starting estimates from ADR 001, not confirmed against the real AUDCAD specification yet
(PRD.md Section 10, question 2 is still open) -- treat every USD figure here as illustrative until
that's read off the terminal and `pip_value_usd_per_lot_unit` is corrected.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Literal

from scalpx.regime import Bar, BarAggregator, RegimeFilter

Direction = Literal["buy", "sell"]
CloseReason = Literal["take_profit", "basket_sl", "time_stop"]

PIP_SIZE = 0.0001  # AUDCAD-style 4-decimal-pip major; revisit once the real spec is read.


@dataclass
class GridConfig:
    symbol: str = "AUDCAD"
    lot_size: float = 0.01
    spacing_pips: float = 10.0
    max_legs: int = 6
    basket_sl_pct: float = 0.08  # fraction of virtual_bankroll_usd
    time_stop_hours: float = 12.0
    take_profit_pips: float = 15.0  # net-of-spread target, see _net_pnl_pips
    regime_filter_enabled: bool = True
    virtual_bankroll_usd: float = 300.0  # Council's recommended paper-mode default, ADR 001 Section 2
    pip_value_usd_per_lot_unit: float = 0.07  # per 0.01 lot, Council estimate, UNVERIFIED


@dataclass
class GridLeg:
    ts: datetime
    price: float
    spread_at_fill: float


@dataclass
class GridSession:
    symbol: str
    direction: Direction
    opened_at: datetime
    regime_atr_at_open: float | None
    legs: list[GridLeg] = field(default_factory=list)
    mae_usd: float = 0.0
    mfe_usd: float = 0.0

    @property
    def avg_price(self) -> float:
        return sum(leg.price for leg in self.legs) / len(self.legs)

    @property
    def total_lot(self) -> float:
        return len(self.legs) * 0.01  # legs already fixed-lot; see GridConfig.lot_size

    def total_spread_paid_usd(self, pip_value_usd_per_lot_unit: float, lot_size: float) -> float:
        lot_units = lot_size / 0.01
        return sum(
            (leg.spread_at_fill / PIP_SIZE) * pip_value_usd_per_lot_unit * lot_units
            for leg in self.legs
        )

    def gross_pnl_usd(self, bid: float, ask: float, pip_value_usd_per_lot_unit: float, lot_size: float) -> float:
        if not self.legs:
            return 0.0
        exit_price = bid if self.direction == "buy" else ask
        pnl_pips = (exit_price - self.avg_price) / PIP_SIZE
        if self.direction == "sell":
            pnl_pips = -pnl_pips
        # Exact for equal-lot legs: sum_i((exit - price_i) * lot) == (exit - avg_price) * total_lot.
        lot_units = (len(self.legs) * lot_size) / 0.01
        return pnl_pips * pip_value_usd_per_lot_unit * lot_units


@dataclass
class Closure:
    session: GridSession
    ts: datetime
    reason: CloseReason
    realized_pnl_gross_usd: float
    realized_pnl_net_usd: float
    total_spread_paid_usd: float


class GridPaperEngine:
    """Drives one symbol, one basket at a time (matches the account's confirmed Netting mode --
    ADR 001 Section 1 -- no simultaneous opposing positions to model)."""

    def __init__(self, config: GridConfig):
        self.config = config
        self.regime_filter = RegimeFilter()
        self.bars = BarAggregator(bar_seconds=60)
        self.active: GridSession | None = None
        self._next_direction: Direction = "buy"  # alternates: no validated entry edge yet, PRD Section 1
        self.closures: list[Closure] = []
        self.on_leg_filled = None  # optional callback(session, leg) for storage hookup
        self.on_snapshot = None  # optional callback(session, ts, bid, ask, floating_pnl)
        self.on_closed = None  # optional callback(closure)

    def _open_new_basket(self, ts: datetime, bid: float, ask: float) -> None:
        closed_bar = self.bars.add_tick(ts, (bid + ask) / 2)
        blocked = False
        if self.config.regime_filter_enabled and closed_bar is not None:
            blocked, _current_atr, _threshold = self.regime_filter.blocks_new_basket(self.bars.bars)
        if blocked:
            return

        direction = self._next_direction
        self._next_direction = "sell" if direction == "buy" else "buy"
        fill_price = ask if direction == "buy" else bid
        spread = ask - bid

        session = GridSession(
            symbol=self.config.symbol,
            direction=direction,
            opened_at=ts,
            regime_atr_at_open=self.regime_filter._atr_series(self.bars.bars)[-1] if self.bars.bars else None,
        )
        leg = GridLeg(ts=ts, price=fill_price, spread_at_fill=spread)
        session.legs.append(leg)
        self.active = session
        if self.on_leg_filled:
            self.on_leg_filled(session, leg)

    def _maybe_add_leg(self, ts: datetime, bid: float, ask: float) -> None:
        session = self.active
        assert session is not None
        if len(session.legs) >= self.config.max_legs:
            return

        last_price = session.legs[-1].price
        adverse_move_pips = (
            (last_price - bid) / PIP_SIZE if session.direction == "buy" else (ask - last_price) / PIP_SIZE
        )
        if adverse_move_pips < self.config.spacing_pips:
            return

        fill_price = ask if session.direction == "buy" else bid
        spread = ask - bid
        leg = GridLeg(ts=ts, price=fill_price, spread_at_fill=spread)
        session.legs.append(leg)
        if self.on_leg_filled:
            self.on_leg_filled(session, leg)

    def _check_close(self, ts: datetime, bid: float, ask: float) -> CloseReason | None:
        session = self.active
        assert session is not None

        if ts - session.opened_at >= timedelta(hours=self.config.time_stop_hours):
            return "time_stop"

        gross = session.gross_pnl_usd(bid, ask, self.config.pip_value_usd_per_lot_unit, self.config.lot_size)
        spread_cost = session.total_spread_paid_usd(self.config.pip_value_usd_per_lot_unit, self.config.lot_size)
        net = gross - spread_cost

        session.mae_usd = min(session.mae_usd, net)
        session.mfe_usd = max(session.mfe_usd, net)

        if net <= -self.config.basket_sl_pct * self.config.virtual_bankroll_usd:
            return "basket_sl"

        tp_target_usd = self.config.take_profit_pips * self.config.pip_value_usd_per_lot_unit * (
            (len(session.legs) * self.config.lot_size) / 0.01
        )
        if net >= tp_target_usd:
            return "take_profit"

        return None

    def _close(self, ts: datetime, reason: CloseReason, bid: float, ask: float) -> None:
        session = self.active
        assert session is not None
        gross = session.gross_pnl_usd(bid, ask, self.config.pip_value_usd_per_lot_unit, self.config.lot_size)
        spread_cost = session.total_spread_paid_usd(self.config.pip_value_usd_per_lot_unit, self.config.lot_size)
        closure = Closure(
            session=session,
            ts=ts,
            reason=reason,
            realized_pnl_gross_usd=gross,
            realized_pnl_net_usd=gross - spread_cost,
            total_spread_paid_usd=spread_cost,
        )
        self.closures.append(closure)
        if self.on_closed:
            self.on_closed(closure)
        self.active = None

    def on_tick(self, ts: datetime, bid: float, ask: float) -> None:
        if self.active is None:
            self._open_new_basket(ts, bid, ask)
            return

        self._maybe_add_leg(ts, bid, ask)
        reason = self._check_close(ts, bid, ask)

        if self.on_snapshot:
            session = self.active
            gross = session.gross_pnl_usd(bid, ask, self.config.pip_value_usd_per_lot_unit, self.config.lot_size)
            spread_cost = session.total_spread_paid_usd(self.config.pip_value_usd_per_lot_unit, self.config.lot_size)
            self.on_snapshot(session, ts, bid, ask, gross - spread_cost)

        if reason is not None:
            self._close(ts, reason, bid, ask)
