#!/usr/bin/env python3
"""
cli.py

Command-line entry point for the trading bot.

Examples
--------
Market order:
    python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01

Limit order:
    python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.01 --price 65000

Stop-limit order (bonus order type):
    python cli.py --symbol BTCUSDT --side SELL --type STOP_LIMIT \\
        --quantity 0.01 --price 64000 --stop-price 64500

Check testnet futures balance (handy sanity check before placing orders):
    python cli.py --balance
"""

import argparse
import sys

from bot.client import BinanceClientError, BinanceFuturesClient
from bot.logging_config import get_logger
from bot.orders import OrderExecutionError, place_order
from bot.validators import ValidationError, build_order_request

logger = get_logger("cli")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="trading_bot",
        description="Place MARKET / LIMIT / STOP_LIMIT orders on Binance Futures Testnet.",
    )
    parser.add_argument("--symbol", type=str, help="Trading pair, e.g. BTCUSDT")
    parser.add_argument("--side", type=str, help="BUY or SELL")
    parser.add_argument(
        "--type", dest="order_type", type=str,
        help="MARKET, LIMIT, or STOP_LIMIT",
    )
    parser.add_argument("--quantity", type=str, help="Order quantity, e.g. 0.01")
    parser.add_argument("--price", type=str, default=None, help="Required for LIMIT / STOP_LIMIT")
    parser.add_argument(
        "--stop-price", dest="stop_price", type=str, default=None,
        help="Required for STOP_LIMIT",
    )
    parser.add_argument(
        "--balance", action="store_true",
        help="Instead of placing an order, just print the futures testnet account balance.",
    )
    return parser


def print_order_summary(symbol, side, order_type, quantity, price, stop_price) -> None:
    print("\n--- Order Request Summary ---")
    print(f"  Symbol      : {symbol}")
    print(f"  Side        : {side}")
    print(f"  Type        : {order_type}")
    print(f"  Quantity    : {quantity}")
    if price is not None:
        print(f"  Price       : {price}")
    if stop_price is not None:
        print(f"  Stop Price  : {stop_price}")
    print("------------------------------\n")


def print_order_result(result: dict) -> None:
    print("--- Order Response ---")
    print(f"  Order ID       : {result.get('orderId')}")
    print(f"  Status         : {result.get('status')}")
    print(f"  Symbol         : {result.get('symbol')}")
    print(f"  Side / Type    : {result.get('side')} / {result.get('type')}")
    print(f"  Executed Qty   : {result.get('executedQty')}")
    print(f"  Orig Qty       : {result.get('origQty')}")
    if result.get("avgPrice") not in (None, "0", "0.00000"):
        print(f"  Avg Price      : {result.get('avgPrice')}")
    if result.get("price"):
        print(f"  Order Price    : {result.get('price')}")
    if result.get("stopPrice") not in (None, "0", "0.00"):
        print(f"  Stop Price     : {result.get('stopPrice')}")
    print("----------------------\n")


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    # Validate input FIRST, before touching the network at all. This way,
    # bad input (missing price, negative quantity, etc.) fails fast and
    # never wastes a round-trip / depends on connectivity.
    if not args.balance:
        missing = [
            name for name, value in [
                ("--symbol", args.symbol), ("--side", args.side),
                ("--type", args.order_type), ("--quantity", args.quantity),
            ] if not value
        ]
        if missing:
            parser.error(
                f"Missing required argument(s) for placing an order: {', '.join(missing)}"
            )

        try:
            order = build_order_request(
                symbol=args.symbol,
                side=args.side,
                order_type=args.order_type,
                quantity=args.quantity,
                price=args.price,
                stop_price=args.stop_price,
            )
        except ValidationError as exc:
            logger.warning("Input validation failed: %s", exc)
            print(f"INVALID INPUT: {exc}")
            return 1

        print_order_summary(
            order.symbol, order.side, order.order_type,
            order.quantity, order.price, order.stop_price,
        )

    # Only reach out to Binance once we know the input (if any) is valid.
    try:
        client = BinanceFuturesClient()
    except BinanceClientError as exc:
        logger.error("Client initialization failed: %s", exc)
        print(f"FAILED to connect to Binance Futures Testnet: {exc}")
        return 1

    # --balance is a convenience path that skips order placement entirely.
    if args.balance:
        try:
            balances = client.get_account_balance()
            print("--- Futures Testnet Account Balance ---")
            for entry in balances:
                asset = entry.get("asset")
                bal = entry.get("balance")
                if asset and bal is not None:
                    print(f"  {asset}: {bal}")
            print("----------------------------------------\n")
            return 0
        except BinanceClientError as exc:
            print(f"FAILED to fetch balance: {exc}")
            return 1

    try:
        result = place_order(client, order)
    except OrderExecutionError as exc:
        logger.error("Order execution failed: %s", exc)
        print(f"ORDER FAILED: {exc}")
        return 1

    print_order_result(result)
    print("SUCCESS: order placed on Binance Futures Testnet.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
