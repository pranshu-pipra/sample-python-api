"""
Sample Order Management API — used to test AI PR Reviewer.
This is deliberately a simple FastAPI app with intentional issues
that can be introduced in PRs for the reviewer to catch.
"""

from fastapi import FastAPI, HTTPException
from app.models import Order, OrderCreate, User, UserCreate, CancelRequest, Refund
from app.database import db
from app.cancellation import cancel_order, get_refund_status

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


# ---------- Cancellation & Refunds ----------

@app.patch("/orders/{order_id}/cancel")
def cancel_order_endpoint(order_id: int, cancel_request: CancelRequest):
    """
    Cancel an order and initiate a refund.
    Only PENDING/CONFIRMED orders within 24h of placement can be cancelled.
    """
    # NOTE: user_id is hardcoded for now — in production this comes from auth token
    user_id = 1

    result = cancel_order(order_id, user_id, cancel_request.reason)

    if not result["success"]:
        raise HTTPException(status_code=400, detail=result["error"])

    return result


@app.get("/orders/{order_id}/refund", response_model=Refund)
def get_order_refund(order_id: int):
    """Get the refund status for an order."""
    order = db.get_order(order_id)
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    refund = get_refund_status(order_id)
    if not refund:
        raise HTTPException(status_code=404, detail="No refund found for this order")

    return refund
