"""
orders.py

The "business logic" layer: takes a validated OrderRequest and decides
which client method to call, then shapes the result into a simple,
consistent dict the CLI can print.

Nothing here parses CLI args, and nothing here talks to Binance directly
via the SDK - it all goes through BinanceFuturesClient.
"""

from typing import Any, Dict

from bot.client import BinanceClientError, BinanceFuturesClient
from bot.logging_config import get_logger
from bot.validators import OrderRequest

logger = get_logger("orders")


class OrderExecutionError(Exception):
    """Raised when an order could not be placed, wrapping the underlying cause."""


def place_order(client: BinanceFuturesClient, order: OrderRequest) -> Dict[str, Any]:
    """
    Dispatches an OrderRequest to the right client method.

    Returns a normalized dict with the fields the CLI wants to display:
    orderId, status, executedQty, avgPrice (when available), and the raw
    response for anyone who wants more detail.
    """
    logger.info(
        "Placing order: symbol=%s side=%s type=%s qty=%s price=%s stop_price=%s",
        order.symbol, order.side, order.order_type, order.quantity,
        order.price, order.stop_price,
    )

    try:
        if order.order_type == "MARKET":
            raw = client.place_market_order(
                symbol=order.symbol, side=order.side, quantity=order.quantity
            )
        elif order.order_type == "LIMIT":
            raw = client.place_limit_order(
                symbol=order.symbol, side=order.side,
                quantity=order.quantity, price=order.price,
            )
        elif order.order_type == "STOP_LIMIT":
            raw = client.place_stop_limit_order(
                symbol=order.symbol, side=order.side,
                quantity=order.quantity, price=order.price,
                stop_price=order.stop_price,
            )
        else:
            # Should be unreachable because validators.py already restricts this,
            # but guard anyway rather than trust it blindly.
            raise OrderExecutionError(f"Unsupported order type: {order.order_type}")

    except BinanceClientError as exc:
        logger.error("Order placement failed: %s", exc)
        raise OrderExecutionError(str(exc)) from exc

    # Binance returns two different response shapes depending on order type:
    #   - MARKET / LIMIT -> standard order response: orderId, status, executedQty, ...
    #   - STOP (conditional/algo order) -> algoId, algoStatus, triggerPrice, ...
    # Normalize both into the same set of keys so the CLI doesn't care which
    # shape came back.
    is_algo_response = "algoId" in raw

    if is_algo_response:
        result = {
            "orderId": raw.get("algoId"),
            "symbol": raw.get("symbol"),
            "status": raw.get("algoStatus"),
            "side": raw.get("side"),
            "type": raw.get("orderType"),
            "executedQty": raw.get("executedQty"),  # usually absent until triggered
            "origQty": raw.get("quantity"),
            "avgPrice": raw.get("avgPrice"),
            "price": raw.get("price"),
            "stopPrice": raw.get("triggerPrice"),
            "raw_response": raw,
        }
    else:
        result = {
            "orderId": raw.get("orderId"),
            "symbol": raw.get("symbol"),
            "status": raw.get("status"),
            "side": raw.get("side"),
            "type": raw.get("type"),
            "executedQty": raw.get("executedQty"),
            "origQty": raw.get("origQty"),
            "avgPrice": raw.get("avgPrice"),
            "price": raw.get("price"),
            "stopPrice": raw.get("stopPrice"),
            "raw_response": raw,
        }
    logger.info("Order placed successfully: orderId=%s status=%s", result["orderId"], result["status"])
    return result
