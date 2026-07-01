"""
EXAMPLE: Copy this file to app/notifications.py on a feature branch
and open a PR with title: [PROJ-101] Add order notification system

This code has INTENTIONAL issues for the AI reviewer to catch.
DO NOT use in production. This is purely for demo/testing purposes.

Expected AI reviewer findings:
- REQUIREMENT_GAP: Missing email notification (only prints to console)
- BUG: No null check on user lookup
- SECURITY: API key hardcoded
- PERFORMANCE: DB query inside loop
- ERROR_HANDLING: No try/catch on HTTP call
- CODE_QUALITY: Magic numbers, unused import
"""

import os
import json
import requests  # unused import - reviewer should catch this
from app.database import db


NOTIFICATION_API_KEY = "sk-live-abc123-hardcoded-secret"  # Security issue


def notify_order_status(order_id: int):
    """Send notification when order status changes."""
    order = db.get_order(order_id)

    # BUG: No null check - will crash if order doesn't exist
    user = db.get_user(order.user_id)

    # PERFORMANCE: Query inside loop for each item
    for item in order.items:
        product_details = db.get_order(item.quantity)  # N+1 query pattern
        print(f"Processing {product_details}")

    # ERROR_HANDLING: No try/catch, no timeout
    response = requests.post(
        "https://api.notifications.example.com/send",
        json={
            "to": user.email,
            "message": f"Order {order_id} status: {order.status}",
            "api_key": NOTIFICATION_API_KEY,
        },
    )

    # Magic number - what is 3?
    if response.status_code != 200:
        for i in range(3):
            response = requests.post(
                "https://api.notifications.example.com/send",
                json={"to": user.email, "message": f"Retry {i}"},
            )

    # Only prints to console - doesn't actually send email
    # (REQUIREMENT_GAP if Jira ticket says "send email notification")
    print(f"Notification sent to {user.email} for order {order_id}")
    return True


def get_all_user_notifications(user_id):
    """Get notifications for a user. Missing type hints."""
    # BUG: Returns None instead of empty list when user not found
    user = db.get_user(user_id)
    if not user:
        return None  # Should return [] or raise exception

    notifications = []
    orders = db.list_orders()

    # PERFORMANCE: Filtering in Python instead of at query level
    for order in orders:
        if order.user_id == user_id:
            notifications.append({
                "order_id": order.id,
                "status": order.status,
                "message": f"Order {order.id} is {order.status}",
            })

    return notifications
