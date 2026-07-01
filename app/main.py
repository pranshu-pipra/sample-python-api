"""
Sample Order Management API — used to test AI PR Reviewer.
This is deliberately a simple FastAPI app with intentional issues
that can be introduced in PRs for the reviewer to catch.
"""

from fastapi import FastAPI, HTTPException
from app.models import Order, OrderCreate, User, UserCreate
from app.database import db
from app.notifications import notify_order_status, get_all_user_notifications

app = FastAPI(title="Order Management API", version="1.0.0")


# ---------- Health ----------

@app.get("/health")
def health_check():
    """Health check endpoint."""
    return {"status": "healthy"}


# ---------- Users ----------

@app.post("/users", response_model=User)
def create_user(user_data: UserCreate):
    """Create a new user."""
    user = db.create_user(user_data)
    return user


@app.get("/users/{user_id}", response_model=User)
def get_user(user_id: int):
    """Get user by ID."""
    user = db.get_user(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@app.get("/users", response_model=list[User])
def list_users():
    """List all users."""
    return db.list_users()


# ---------- Orders ----------

@app.post("/orders", response_model=Order)
def create_order(order_data: OrderCreate):
    """Create a new order."""
    # Verify user exists
    user = db.get_user(order_data.user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    order = db.create_order(order_data)
    return order


@app.get("/orders/{order_id}", response_model=Order)
def get_order(order_id: int):
    """Get order by ID."""
    order = db.get_order(order_id)
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    return order


@app.get("/orders", response_model=list[Order])
def list_orders():
    """List all orders."""
    return db.list_orders()


# ---------- Notifications ----------

@app.post("/orders/{order_id}/notify")
def send_order_notification(order_id: int):
    """Trigger notification for an order status change."""
    result = notify_order_status(order_id)
    return {"success": result, "order_id": order_id}


@app.get("/users/{user_id}/notifications")
def get_user_notifications(user_id: int):
    """Get all notifications for a user."""
    # BUG: No check if user exists first - returns None which becomes null JSON
    notifications = get_all_user_notifications(user_id)
    return {"user_id": user_id, "notifications": notifications}
