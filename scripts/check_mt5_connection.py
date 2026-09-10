"""Phase 0 verification: confirm the official MetaTrader5 Python package connects to the
already-logged-in desktop terminal, and read the real AUDCAD specification + account leverage.

See PRD.md Section 10 (Fase 0, questions 1-2) and Scalpx-Vault/decisoes/ADR 001.
Run with: .venv\\Scripts\\python.exe scripts\\check_mt5_connection.py
"""

import MetaTrader5 as mt5

SYMBOL = "AUDCAD"


def main() -> None:
    if not mt5.initialize(path=r"C:\Program Files\MetaTrader 5\terminal64.exe"):
        print(f"initialize() failed, error code = {mt5.last_error()}")
        return

    account = mt5.account_info()
    if account is None:
        print(f"account_info() failed, error code = {mt5.last_error()}")
        mt5.shutdown()
        return

    print("=== Account ===")
    print(f"login: {account.login}")
    print(f"server: {account.server}")
    print(f"trade_mode: {account.trade_mode} (0=demo, 1=contest, 2=real)")
    print(f"balance: {account.balance}")
    print(f"leverage: 1:{account.leverage}")
    print(f"margin_so_call: {account.margin_so_call}")
    print(f"margin_so_so: {account.margin_so_so}")
    print(f"currency: {account.currency}")

    if not mt5.symbol_select(SYMBOL, True):
        print(f"symbol_select({SYMBOL}) failed, error code = {mt5.last_error()}")
        mt5.shutdown()
        return

    info = mt5.symbol_info(SYMBOL)
    tick = mt5.symbol_info_tick(SYMBOL)

    print(f"\n=== {SYMBOL} specification ===")
    print(f"volume_min: {info.volume_min}")
    print(f"volume_step: {info.volume_step}")
    print(f"volume_max: {info.volume_max}")
    print(f"trade_contract_size: {info.trade_contract_size}")
    print(f"point: {info.point}")
    print(f"digits: {info.digits}")
    print(f"trade_tick_value: {info.trade_tick_value}")
    print(f"trade_tick_size: {info.trade_tick_size}")
    print(f"spread (points): {info.spread}")
    print(f"bid/ask: {tick.bid} / {tick.ask}")
    print(f"swap_long: {info.swap_long}")
    print(f"swap_short: {info.swap_short}")
    print(f"margin_initial: {info.margin_initial}")

    margin_required = mt5.order_calc_margin(
        mt5.ORDER_TYPE_BUY, SYMBOL, info.volume_min, tick.ask
    )
    print(f"\norder_calc_margin for {info.volume_min} lot BUY: {margin_required} {account.currency}")

    pip_value_per_min_lot = info.trade_tick_value * (info.point / info.trade_tick_size) * 10
    print(f"approx pip value at volume_min: {pip_value_per_min_lot:.4f} {account.currency}")

    mt5.shutdown()


if __name__ == "__main__":
    main()
