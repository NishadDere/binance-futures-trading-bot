"""
orders.py
---------
Business-logic layer that sits between the CLI and the raw HTTP client.

Responsibilities:
  • Call validators before touching the network
  • Construct the correct parameter dict for each order type
  • Call client.new_order()
  • Format and return a clean result dict
  • Log a human-readable order summary

Having this as a separate layer means:
  • The CLI stays thin (just parses args → calls place_order).
  • The client stays thin (just signs & sends HTTP).
  • Logic can be unit-tested without a real CLI or network.
"""

from __future__ import annotations

from typing import Any, Dict, Optional

from .client import BinanceFuturesClient
from .logging_config import get_logger
from .validators import (
    validate_order_type,
    validate_price,
    validate_quantity,
    validate_side,
    validate_stop_price,
    validate_symbol,
)

logger = get_logger(__name__)


def place_order(
    client: BinanceFuturesClient,
    symbol: str,
    side: str,
    order_type: str,
    quantity: str | float,
    price: Optional[str | float] = None,
    stop_price: Optional[str | float] = None,
    time_in_force: str = "GTC",
) -> Dict[str, Any]:
    """
    Validate inputs, build the order payload, and submit it.

    Returns
    -------
    dict
        Parsed Binance order response enriched with a `_summary` key
        that contains a pre-formatted human-readable summary string.

    Raises
    ------
    ValueError
        If any input fails validation.
    BinanceAPIError / BinanceNetworkError
        Propagated from the client layer.
    """

    # ── Validation ────────────────────────────────────────────────────────────
    symbol = validate_symbol(symbol)
    side = validate_side(side)
    order_type = validate_order_type(order_type)
    quantity = validate_quantity(quantity)
    price = validate_price(price, order_type)
    stop_price = validate_stop_price(stop_price, order_type)

    # ── Build parameter dict ──────────────────────────────────────────────────
    params: Dict[str, Any] = {
        "symbol": symbol,
        "side": side,
        "type": order_type,
        "quantity": quantity,
    }

    if order_type == "LIMIT":
        params["price"] = price
        params["timeInForce"] = time_in_force

    if order_type == "STOP_MARKET":
        params["stopPrice"] = stop_price

    # ── Log the order request summary ────────────────────────────────────────
    logger.info(
        "Placing order ► symbol=%s side=%s type=%s qty=%s%s%s",
        symbol,
        side,
        order_type,
        quantity,
        f" price={price}" if price else "",
        f" stopPrice={stop_price}" if stop_price else "",
    )

    # ── Send to exchange ──────────────────────────────────────────────────────
    response = client.new_order(**params)

    # ── Extract key fields ────────────────────────────────────────────────────
    order_id = response.get("orderId", "N/A")
    status = response.get("status", "N/A")
    executed_qty = response.get("executedQty", "0")
    avg_price = response.get("avgPrice", "N/A")
    orig_qty = response.get("origQty", quantity)

    logger.info(
        "Order response ◄ orderId=%s status=%s executedQty=%s avgPrice=%s",
        order_id,
        status,
        executed_qty,
        avg_price,
    )

    # ── Build human-readable summary ──────────────────────────────────────────
    summary_lines = [
        "─" * 52,
        "  ORDER SUBMITTED SUCCESSFULLY",
        "─" * 52,
        f"  Order ID    : {order_id}",
        f"  Symbol      : {symbol}",
        f"  Side        : {side}",
        f"  Type        : {order_type}",
        f"  Quantity    : {orig_qty}",
    ]

    if price:
        summary_lines.append(f"  Limit Price : {price}")
    if stop_price:
        summary_lines.append(f"  Stop Price  : {stop_price}")

    summary_lines += [
        f"  Status      : {status}",
        f"  Executed    : {executed_qty}",
        f"  Avg Price   : {avg_price}",
        "─" * 52,
    ]

    response["_summary"] = "\n".join(summary_lines)
    return response
