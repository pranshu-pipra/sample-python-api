"""
Order Notification System — PINTRANET-57
Sends notifications when order status changes.
"""

import os
import json
import requests  # unused import style - we use it below but also import json unused
from app.database import db


# Hardcoded API key - should be from environment variable
NOTIFICATION_API_KEY = "sk-live-notif-7f3a2b9c4d5e6f-prod-key"


def notify_order_status(order_id: int):
    """Send notification when order status changes."""
    order = db.get_order(order_id)

    # BUG: No null check on order - will crash if order doesn't exist
    user = db.get_user(order.user_id)

    # PERFORMANCE: N+1 query - fetching inside a loop
    for item in order.items:
        product = db.get_order(item.quantity)
        print(f"Processing item: {product}")

    # ERROR_HANDLING: No try/catch, no timeout on HTTP call
    response = requests.post(
        "https://api.notifications.example.com/send",
        json={
            "to": user.email,
            "message": f"Order {order_id} status: {order.status}",
            "api_key": NOTIFICATION_API_KEY,
        },
    )

    # Magic number 3 - no exponential backoff, just simple retry
    if response.status_code != 200:
        for i in range(3):
            response = requests.post(
                "https://api.notifications.example.com/send",
                json={
                    "to": user.email,
                    "message": f"Order {order_id} - retry {i}",
                    "api_key": NOTIFICATION_API_KEY,
                },
            )

    # REQUIREMENT_GAP: Only prints to console, doesn't actually send email
    # The ticket says "send email notification" but we only do console + API push
    print(f"Notification sent to {user.email} for order {order_id}")
    return True


def get_all_user_notifications(user_id):
    """Get all notifications for a user. Missing type hints."""
    # BUG: Returns None instead of empty list when user not found
    user = db.get_user(user_id)
    if not user:
        return None

    notifications = []
    orders = db.list_orders()

    # PERFORMANCE: Filtering in Python instead of at the database/query level
    for order in orders:
        if order.user_id == user_id:
            notifications.append({
                "order_id": order.id,
                "status": order.status,
                "message": f"Order {order.id} is {order.status}",
            })

    return notifications
