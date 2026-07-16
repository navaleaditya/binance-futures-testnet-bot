"""
validators.py

All "is this input sane?" logic lives here, separate from both the CLI
(argument parsing) and the API client (talking to Binance). Keeping
validation in one place means:

- cli.py stays focused on parsing args
- client.py / orders.py can trust the values they receive
- it's easy to unit test validation rules in isolation
"""

from dataclasses import dataclass
from typing import Optional


class ValidationError(Exception):
    """Raised when user-supplied input fails a sanity check."""


VALID_SIDES = {"BUY", "SELL"}
VALID_ORDER_TYPES = {"MARKET", "LIMIT", "STOP_LIMIT"}


@dataclass
class OrderRequest:
    """A validated, ready-to-send order. Nothing downstream needs to
    re-check these fields."""
    symbol: str
    side: str
    order_type: str
    quantity: float
    price: Optional[float] = None
    stop_price: Optional[float] = None


def validate_symbol(symbol: str) -> str:
    if not symbol or not symbol.strip():
        raise ValidationError("Symbol cannot be empty.")
    symbol = symbol.strip().upper()
    if not symbol.isalnum():
        raise ValidationError(
            f"Symbol '{symbol}' looks invalid. Expected something like 'BTCUSDT'."
        )
    return symbol


def validate_side(side: str) -> str:
    side = (side or "").strip().upper()
    if side not in VALID_SIDES:
        raise ValidationError(f"Side must be one of {sorted(VALID_SIDES)}, got '{side}'.")
    return side


def validate_order_type(order_type: str) -> str:
    order_type = (order_type or "").strip().upper()
    if order_type not in VALID_ORDER_TYPES:
        raise ValidationError(
            f"Order type must be one of {sorted(VALID_ORDER_TYPES)}, got '{order_type}'."
        )
    return order_type


def validate_quantity(quantity) -> float:
    try:
        quantity = float(quantity)
    except (TypeError, ValueError):
        raise ValidationError(f"Quantity must be a number, got '{quantity}'.")
    if quantity <= 0:
        raise ValidationError("Quantity must be greater than 0.")
    return quantity


def validate_price(price, required: bool, field_name: str = "price") -> Optional[float]:
    """
    price: raw value (may be None)
    required: True for LIMIT / STOP_LIMIT orders where price must be present
    """
    if price is None:
        if required:
            raise ValidationError(f"'{field_name}' is required for this order type.")
        return None
    try:
        price = float(price)
    except (TypeError, ValueError):
        raise ValidationError(f"'{field_name}' must be a number, got '{price}'.")
    if price <= 0:
        raise ValidationError(f"'{field_name}' must be greater than 0.")
    return price


def build_order_request(
    symbol: str,
    side: str,
    order_type: str,
    quantity,
    price=None,
    stop_price=None,
) -> OrderRequest:
    """
    Runs every field through its validator and returns a clean OrderRequest.
    Raises ValidationError on the first problem found.
    """
    v_symbol = validate_symbol(symbol)
    v_side = validate_side(side)
    v_type = validate_order_type(order_type)
    v_qty = validate_quantity(quantity)

    price_required = v_type in {"LIMIT", "STOP_LIMIT"}
    v_price = validate_price(price, required=price_required, field_name="price")

    v_stop_price = None
    if v_type == "STOP_LIMIT":
        v_stop_price = validate_price(stop_price, required=True, field_name="stop_price")

    return OrderRequest(
        symbol=v_symbol,
        side=v_side,
        order_type=v_type,
        quantity=v_qty,
        price=v_price,
        stop_price=v_stop_price,
    )
