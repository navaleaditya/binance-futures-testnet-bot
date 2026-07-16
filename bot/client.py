"""
client.py

Thin wrapper around the Binance Futures Testnet API.

This is the ONLY file that should know about `python-binance` or raw HTTP
calls. Everything else in the app (orders.py, cli.py) talks to
`BinanceFuturesClient`, not to the Binance SDK directly. That way, if you
ever swap python-binance for direct `requests` calls, only this file changes.
"""

import os
from typing import Optional

from binance import Client
from binance.exceptions import BinanceAPIException, BinanceOrderException
from dotenv import load_dotenv

from bot.logging_config import get_logger

logger = get_logger("client")

# Binance Futures Testnet base URL (per task spec)
FUTURES_TESTNET_BASE_URL = "https://testnet.binancefuture.com"


class BinanceClientError(Exception):
    """Raised when the Binance client cannot be created or a call fails
    in a way the caller should know about (bad keys, network issue, etc.)."""


class BinanceFuturesClient:
    """
    Wraps python-binance's Client, pre-configured for Futures Testnet.
    """

    def __init__(self, api_key: Optional[str] = None, api_secret: Optional[str] = None):
        load_dotenv(override=True)

        api_key = api_key or os.getenv("BINANCE_API_KEY")
        api_secret = api_secret or os.getenv("BINANCE_API_SECRET")

        if not api_key or not api_secret:
            raise BinanceClientError(
                "Missing API credentials. Set BINANCE_API_KEY and "
                "BINANCE_API_SECRET as environment variables or in a .env file."
            )

        try:
            self._client = Client(api_key, api_secret, testnet=True)
            # Force the futures base url explicitly (belt-and-suspenders,
            # in case the installed python-binance version needs it set directly).
            self._client.FUTURES_URL = FUTURES_TESTNET_BASE_URL + "/fapi"
            logger.info("Binance Futures Testnet client initialized.")
        except Exception as exc:  # noqa: BLE001 - we want to wrap ANY init failure
            logger.error("Failed to initialize Binance client: %s", exc)
            raise BinanceClientError(f"Could not initialize Binance client: {exc}") from exc

    def place_market_order(self, symbol: str, side: str, quantity: float) -> dict:
        params = {
            "symbol": symbol,
            "side": side,
            "type": "MARKET",
            "quantity": quantity,
        }
        return self._send_order(params)

    def place_limit_order(
        self, symbol: str, side: str, quantity: float, price: float,
        time_in_force: str = "GTC",
    ) -> dict:
        params = {
            "symbol": symbol,
            "side": side,
            "type": "LIMIT",
            "quantity": quantity,
            "price": price,
            "timeInForce": time_in_force,
        }
        return self._send_order(params)

    def place_stop_limit_order(
        self, symbol: str, side: str, quantity: float, price: float,
        stop_price: float, time_in_force: str = "GTC",
    ) -> dict:
        params = {
            "symbol": symbol,
            "side": side,
            "type": "STOP",
            "quantity": quantity,
            "price": price,
            "stopPrice": stop_price,
            "timeInForce": time_in_force,
        }
        return self._send_order(params)

    def get_account_balance(self) -> list:
        try:
            logger.debug("Requesting futures account balance.")
            balance = self._client.futures_account_balance()
            logger.debug("Balance response: %s", balance)
            return balance
        except (BinanceAPIException, BinanceOrderException) as exc:
            logger.error("Binance API error fetching balance: %s", exc)
            raise BinanceClientError(f"Binance API error: {exc}") from exc
        except Exception as exc:  # noqa: BLE001 - network errors, timeouts, etc.
            logger.error("Unexpected/network error fetching balance: %s", exc)
            raise BinanceClientError(f"Network or unexpected error: {exc}") from exc

    def _send_order(self, params: dict) -> dict:
        """
        Central place where every order request is logged, sent, and
        every possible failure is caught and re-raised as BinanceClientError.
        """
        logger.info("Sending order request: %s", params)
        try:
            response = self._client.futures_create_order(**params)
            logger.info("Order response received: %s", response)
            return response
        except (BinanceAPIException, BinanceOrderException) as exc:
            logger.error("Binance API rejected the order: %s | params=%s", exc, params)
            raise BinanceClientError(f"Binance API error: {exc}") from exc
        except Exception as exc:  # noqa: BLE001 - network/timeout/etc.
            logger.error("Unexpected/network error placing order: %s | params=%s", exc, params)
            raise BinanceClientError(f"Network or unexpected error: {exc}") from exc
