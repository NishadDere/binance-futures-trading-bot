"""
validators.py
-------------
Pure-validation functions — no I/O, no side-effects.
Every function either returns a normalised/validated value or
raises ValueError with a human-readable message.

Keeping validation in its own layer means:
  • CLI layer just calls these and lets exceptions propagate.
  • Unit-testing validators doesn't require mocking HTTP calls.
"""

from __future__ import annotations

from decimal import Decimal, InvalidOperation
from typing import Optional


# ── Constants ────────────────────────────────────────────────────────────────

VALID_SIDES = {"BUY", "SELL"}
VALID_ORDER_TYPES = {"MARKET", "LIMIT", "STOP_MARKET"}   # extendable


# ── Validators ───────────────────────────────────────────────────────────────

def validate_symbol(symbol: str) -> str:
    """
    Normalise and basic-check a trading pair symbol.
    Binance symbols are uppercase alphanumeric (e.g. BTCUSDT).
    """
    symbol = symbol.strip().upper()
    if not symbol:
        raise ValueError("Symbol cannot be empty.")
    if not symbol.isalnum():
        raise ValueError(
            f"Symbol '{symbol}' is invalid. Use only letters and numbers (e.g. BTCUSDT)."
        )
    return symbol


def validate_side(side: str) -> str:
    """Ensure side is BUY or SELL (case-insensitive)."""
    side = side.strip().upper()
    if side not in VALID_SIDES:
        raise ValueError(
            f"Side '{side}' is invalid. Choose from: {', '.join(sorted(VALID_SIDES))}."
        )
    return side


def validate_order_type(order_type: str) -> str:
    """Ensure order type is one of the supported types (case-insensitive)."""
    order_type = order_type.strip().upper()
    if order_type not in VALID_ORDER_TYPES:
        raise ValueError(
            f"Order type '{order_type}' is invalid. "
            f"Choose from: {', '.join(sorted(VALID_ORDER_TYPES))}."
        )
    return order_type


def validate_quantity(quantity: str | float) -> str:
    """
    Validate quantity is a positive number.
    Returns it as a string so it can be sent directly to the API.
    Binance expects string-formatted decimal quantities.
    """
    try:
        qty = Decimal(str(quantity))
    except InvalidOperation:
        raise ValueError(f"Quantity '{quantity}' is not a valid number.")
    if qty <= 0:
        raise ValueError(f"Quantity must be greater than 0. Got: {quantity}.")
    return str(qty)


def validate_price(price: Optional[str | float], order_type: str) -> Optional[str]:
    """
    Validate price for LIMIT / STOP orders.
    - MARKET orders: price must be None / omitted.
    - LIMIT / STOP orders: price must be a positive number.
    Returns price as string (for the API) or None.
    """
    if order_type == "MARKET":
        if price is not None:
            raise ValueError("Price should not be supplied for MARKET orders.")
        return None

    # LIMIT / STOP_MARKET require a price
    if price is None:
        raise ValueError(f"Price is required for {order_type} orders.")

    try:
        p = Decimal(str(price))
    except InvalidOperation:
        raise ValueError(f"Price '{price}' is not a valid number.")

    if p <= 0:
        raise ValueError(f"Price must be greater than 0. Got: {price}.")

    return str(p)


def validate_stop_price(stop_price: Optional[str | float], order_type: str) -> Optional[str]:
    """Validate stopPrice for STOP_MARKET orders."""
    if order_type != "STOP_MARKET":
        return None
    if stop_price is None:
        raise ValueError("stopPrice is required for STOP_MARKET orders.")
    try:
        sp = Decimal(str(stop_price))
    except InvalidOperation:
        raise ValueError(f"Stop price '{stop_price}' is not a valid number.")
    if sp <= 0:
        raise ValueError(f"Stop price must be greater than 0. Got: {stop_price}.")
    return str(sp)
