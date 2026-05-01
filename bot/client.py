"""
client.py
---------
Low-level HTTP client for the Binance Futures Testnet REST API.

Responsibilities:
  • HMAC-SHA256 request signing  (required for all trading endpoints)
  • Timestamp injection
  • Raw HTTP execution via `requests`
  • Logging of every outbound request and inbound response
  • Converting HTTP/API errors into typed Python exceptions

This layer knows NOTHING about the application's CLI or business logic.
All it does is sign, send, log, and surface errors.
"""

from __future__ import annotations

import hashlib
import hmac
import time
from typing import Any, Dict, Optional
from urllib.parse import urlencode

import requests

from .logging_config import get_logger

logger = get_logger(__name__)

# ── Defaults ─────────────────────────────────────────────────────────────────

BASE_URL = "https://testnet.binancefuture.com"
DEFAULT_TIMEOUT = 10  # seconds


# ── Custom exceptions ─────────────────────────────────────────────────────────

class BinanceAPIError(Exception):
    """Raised when Binance returns a non-2xx response or an error payload."""

    def __init__(self, code: int, message: str) -> None:
        self.code = code
        self.message = message
        super().__init__(f"Binance API Error {code}: {message}")


class BinanceNetworkError(Exception):
    """Raised when the HTTP request itself fails (timeout, DNS, etc.)."""


# ── Client ───────────────────────────────────────────────────────────────────

class BinanceFuturesClient:
    """
    Minimal Binance Futures Testnet REST client.

    Parameters
    ----------
    api_key : str
        Your testnet API key.
    api_secret : str
        Your testnet API secret.
    base_url : str
        Override the default base URL (useful for switching environments).
    timeout : int
        Per-request timeout in seconds.
    """

    def __init__(
        self,
        api_key: str,
        api_secret: str,
        base_url: str = BASE_URL,
        timeout: int = DEFAULT_TIMEOUT,
    ) -> None:
        if not api_key or not api_secret:
            raise ValueError("api_key and api_secret must not be empty.")

        self._api_key = api_key
        self._api_secret = api_secret
        self._base_url = base_url.rstrip("/")
        self._timeout = timeout
        self._session = requests.Session()
        self._session.headers.update(
            {
                "X-MBX-APIKEY": self._api_key,
                "Content-Type": "application/x-www-form-urlencoded",
            }
        )
        logger.debug(
            "BinanceFuturesClient initialised. base_url=%s timeout=%ss",
            self._base_url,
            self._timeout,
        )

    # ── Signing ───────────────────────────────────────────────────────────────

    def _sign(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        Append a HMAC-SHA256 signature to the parameter dictionary.

        Binance requires:
          1. All params joined as a query string (sorted doesn't matter).
          2. The string signed with your secret key using HMAC-SHA256.
          3. The hex-encoded digest appended as `signature`.
        """
        query_string = urlencode(params)
        signature = hmac.new(
            self._api_secret.encode("utf-8"),
            query_string.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        params["signature"] = signature
        return params

    # ── HTTP helpers ──────────────────────────────────────────────────────────

    def _request(
        self,
        method: str,
        endpoint: str,
        params: Optional[Dict[str, Any]] = None,
        signed: bool = True,
    ) -> Dict[str, Any]:
        """
        Execute an HTTP request, optionally signing the params.

        All request/response data is logged at DEBUG level.
        Errors are logged at ERROR level and re-raised as typed exceptions.
        """
        params = params or {}

        if signed:
            params["timestamp"] = int(time.time() * 1000)  # milliseconds
            params = self._sign(params)

        url = f"{self._base_url}{endpoint}"

        # Redact signature from log to keep it readable (not a security concern
        # for testnet, but good habit)
        log_params = {k: v for k, v in params.items() if k != "signature"}
        logger.debug("REQUEST  %s %s  params=%s", method.upper(), url, log_params)

        try:
            response = self._session.request(
                method,
                url,
                params=params if method.upper() == "GET" else None,
                data=params if method.upper() == "POST" else None,
                timeout=self._timeout,
            )
        except requests.exceptions.Timeout as exc:
            logger.error("Network timeout calling %s %s: %s", method, url, exc)
            raise BinanceNetworkError(f"Request timed out after {self._timeout}s.") from exc
        except requests.exceptions.ConnectionError as exc:
            logger.error("Connection error calling %s %s: %s", method, url, exc)
            raise BinanceNetworkError(f"Connection error: {exc}") from exc
        except requests.exceptions.RequestException as exc:
            logger.error("Unexpected request error calling %s %s: %s", method, url, exc)
            raise BinanceNetworkError(f"Request failed: {exc}") from exc

        logger.debug(
            "RESPONSE %s %s  status=%s body=%s",
            method.upper(),
            url,
            response.status_code,
            response.text[:500],  # truncate to avoid huge log lines
        )

        # Binance returns 4xx/5xx for API-level errors
        try:
            data = response.json()
        except ValueError:
            logger.error("Could not parse JSON response: %s", response.text)
            raise BinanceAPIError(-1, f"Non-JSON response: {response.text[:200]}")

        if not response.ok:
            code = data.get("code", response.status_code)
            msg = data.get("msg", response.reason)
            logger.error("API error code=%s msg=%s", code, msg)
            raise BinanceAPIError(code, msg)

        return data

    # ── Public API methods ────────────────────────────────────────────────────

    def get_server_time(self) -> int:
        """Return Binance server time in milliseconds. Useful for clock-sync checks."""
        data = self._request("GET", "/fapi/v1/time", signed=False)
        return data["serverTime"]

    def get_exchange_info(self) -> Dict[str, Any]:
        """Return exchange info (trading rules, lot sizes, etc.)."""
        return self._request("GET", "/fapi/v1/exchangeInfo", signed=False)

    def new_order(self, **kwargs: Any) -> Dict[str, Any]:
        """
        Place a new futures order.

        All keyword arguments are passed directly as Binance API parameters.
        Expected keys (at minimum): symbol, side, type, quantity.
        For LIMIT: also price, timeInForce.
        For STOP_MARKET: also stopPrice.
        """
        return self._request("POST", "/fapi/v1/order", params=dict(kwargs), signed=True)
