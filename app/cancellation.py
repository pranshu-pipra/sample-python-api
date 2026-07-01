"""
Order Cancellation & Refund Workflow — PINTRANET-58
Handles order cancellation within the allowed window and creates refund records.
"""

import logging
from datetime import datetime, timedelta

from app.database import db
from app.models import OrderStatus, Refund

logger = logging.getLogger(__name__)

# Cancellation window in hours
CANCELLATION_WINDOW_HOURS = 24


def cancel_order(order_id: int, user_id: int, reason: str) -> dict:
    """
    Cancel an order and initiate a refund.

    Rules:
    - Only PENDING or CONFIRMED orders can be cancelled
    - Must be within 24 hours of order creation
    - User must own the order

    Returns dict with cancellation result.
    """
    order = db.get_order(order_id)
    if not order:
        return {"success": False, "error": "Order not found"}

    # Check ownership
    if order.user_id != user_id:
        return {"success": False, "error": "Unauthorized: you do not own this order"}

    # Check if already cancelled
    if order.status == OrderStatus.CANCELLED:
        return {"success": False, "error": "Order is already cancelled"}

    # Check if order status allows cancellation
    if order.status not in (OrderStatus.PENDING, OrderStatus.CONFIRMED):
        return {
            "success": False,
            "error": f"Cannot cancel order with status '{order.status.value}'. "
                     f"Only pending or confirmed orders can be cancelled.",
        }

    # BUG (subtle): Uses local time instead of UTC for comparison
    # order.created_at is UTC but datetime.now() is local time
    elapsed = datetime.now() - order.created_at
    if elapsed > timedelta(hours=CANCELLATION_WINDOW_HOURS):
        return {
            "success": False,
            "error": "Cancellation window has expired (24 hours from order placement)",
        }

    # Perform cancellation
    db.update_order_status(order_id, OrderStatus.CANCELLED)

    # Create refund record
    refund = db.create_refund(
        order_id=order_id,
        amount=order.total,
        reason=reason,
    )

    logger.info(
        f"Order {order_id} cancelled by user {user_id}. "
        f"Refund {refund.id} created for ${refund.amount:.2f}"
    )

    return {
        "success": True,
        "order_id": order_id,
        "new_status": OrderStatus.CANCELLED.value,
        "refund_id": refund.id,
        "refund_amount": refund.amount,
    }


def get_refund_status(order_id: int) -> Refund | None:
    """Get the refund associated with an order, if any."""
    return db.get_refund_by_order(order_id)
