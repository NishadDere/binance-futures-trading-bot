#!/usr/bin/env python3
"""
cli.py
------
Command-line interface for the Binance Futures Testnet trading bot.

Uses argparse for argument parsing — no external dependencies needed.

Design philosophy:
  • The CLI layer is as thin as possible.
  • It reads environment variables for secrets (never hard-code credentials).
  • It delegates ALL validation to validators.py and ALL order logic to orders.py.
  • It catches typed exceptions and prints friendly error messages.

Usage examples (see README.md for more):

    # Market BUY
    python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001

    # Limit SELL
    python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.001 --price 70000

    # Stop-Market BUY (bonus order type)
    python cli.py --symbol BTCUSDT --side BUY --type STOP_MARKET --quantity 0.001 --stop-price 65000
"""

from __future__ import annotations

import argparse
import os
import sys

from bot.client import BinanceAPIError, BinanceFuturesClient, BinanceNetworkError
from bot.logging_config import get_logger
from bot.orders import place_order

logger = get_logger(__name__)


# ── Credential helpers ────────────────────────────────────────────────────────

def _load_credentials() -> tuple[str, str]:
    """
    Read API key and secret from environment variables.

    Using env-vars (rather than flags) prevents credentials appearing in
    shell history and process listings.
    """
    api_key = os.environ.get("BINANCE_API_KEY", "").strip()
    api_secret = os.environ.get("BINANCE_API_SECRET", "").strip()

    if not api_key:
        _die(
            "BINANCE_API_KEY environment variable is not set.\n"
            "  export BINANCE_API_KEY=<your_testnet_key>"
        )
    if not api_secret:
        _die(
            "BINANCE_API_SECRET environment variable is not set.\n"
            "  export BINANCE_API_SECRET=<your_testnet_secret>"
        )

    return api_key, api_secret


# ── Error helper ─────────────────────────────────────────────────────────────

def _die(message: str, code: int = 1) -> None:
    """Print a formatted error and exit."""
    print(f"\n✗ ERROR: {message}\n", file=sys.stderr)
    sys.exit(code)


# ── Argument parser ───────────────────────────────────────────────────────────

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="trading_bot",
        description="Place orders on Binance Futures Testnet (USDT-M)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
examples:
  # Market BUY 0.001 BTC
  python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001

  # Limit SELL 0.001 BTC at $70,000
  python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.001 --price 70000

  # Stop-Market BUY triggers at $65,000
  python cli.py --symbol BTCUSDT --side BUY --type STOP_MARKET --quantity 0.001 --stop-price 65000

credentials (never pass as flags — use environment variables):
  export BINANCE_API_KEY=<key>
  export BINANCE_API_SECRET=<secret>
        """,
    )

    parser.add_argument(
        "--symbol",
        required=True,
        metavar="SYMBOL",
        help="Trading pair symbol, e.g. BTCUSDT",
    )
    parser.add_argument(
        "--side",
        required=True,
        choices=["BUY", "SELL"],
        type=str.upper,
        help="Order side: BUY or SELL",
    )
    parser.add_argument(
        "--type",
        dest="order_type",
        required=True,
        choices=["MARKET", "LIMIT", "STOP_MARKET"],
        type=str.upper,
        help="Order type: MARKET | LIMIT | STOP_MARKET",
    )
    parser.add_argument(
        "--quantity",
        required=True,
        metavar="QTY",
        help="Order quantity (e.g. 0.001)",
    )
    parser.add_argument(
        "--price",
        default=None,
        metavar="PRICE",
        help="Limit price (required for LIMIT orders)",
    )
    parser.add_argument(
        "--stop-price",
        dest="stop_price",
        default=None,
        metavar="STOP_PRICE",
        help="Stop trigger price (required for STOP_MARKET orders)",
    )
    parser.add_argument(
        "--time-in-force",
        dest="time_in_force",
        default="GTC",
        choices=["GTC", "IOC", "FOK"],
        help="Time-in-force for LIMIT orders (default: GTC)",
    )
    parser.add_argument(
        "--base-url",
        default="https://testnet.binancefuture.com",
        help="Override the Binance base URL (default: testnet)",
    )
    return parser


# ── Main ──────────────────────────────────────────────────────────────────────

def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    # ── Print request summary BEFORE hitting the network ──────────────────────
    print("\n" + "═" * 52)
    print("  BINANCE FUTURES TESTNET — ORDER REQUEST")
    print("═" * 52)
    print(f"  Symbol      : {args.symbol.upper()}")
    print(f"  Side        : {args.side}")
    print(f"  Type        : {args.order_type}")
    print(f"  Quantity    : {args.quantity}")
    if args.price:
        print(f"  Price       : {args.price}")
    if args.stop_price:
        print(f"  Stop Price  : {args.stop_price}")
    print("═" * 52 + "\n")

    # ── Load credentials ──────────────────────────────────────────────────────
    api_key, api_secret = _load_credentials()

    # ── Build client ──────────────────────────────────────────────────────────
    client = BinanceFuturesClient(
        api_key=api_key,
        api_secret=api_secret,
        base_url=args.base_url,
    )

    # ── Place order ───────────────────────────────────────────────────────────
    try:
        result = place_order(
            client=client,
            symbol=args.symbol,
            side=args.side,
            order_type=args.order_type,
            quantity=args.quantity,
            price=args.price,
            stop_price=args.stop_price,
            time_in_force=args.time_in_force,
        )
    except ValueError as exc:
        logger.error("Validation error: %s", exc)
        _die(f"Validation error — {exc}")
    except BinanceAPIError as exc:
        logger.error("Binance API error: code=%s msg=%s", exc.code, exc.message)
        _die(f"Binance API error {exc.code}: {exc.message}")
    except BinanceNetworkError as exc:
        logger.error("Network error: %s", exc)
        _die(f"Network error — {exc}")
    except Exception as exc:
        logger.exception("Unexpected error: %s", exc)
        _die(f"Unexpected error — {exc}")

    # ── Print response summary ────────────────────────────────────────────────
    print(result["_summary"])
    print("✔  Order placed successfully!\n")


if __name__ == "__main__":
    main()
