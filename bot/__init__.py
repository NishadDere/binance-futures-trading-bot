"""
bot package
-----------
Exports the public surface of the trading bot library.
"""

from .client import BinanceAPIError, BinanceFuturesClient, BinanceNetworkError
from .logging_config import get_logger
from .orders import place_order
from .validators import (
    validate_order_type,
    validate_price,
    validate_quantity,
    validate_side,
    validate_symbol,
)

__all__ = [
    "BinanceFuturesClient",
    "BinanceAPIError",
    "BinanceNetworkError",
    "place_order",
    "get_logger",
    "validate_symbol",
    "validate_side",
    "validate_order_type",
    "validate_quantity",
    "validate_price",
]
