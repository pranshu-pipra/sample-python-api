"""
Sample Order Management API — used to test AI PR Reviewer.
This is deliberately a simple FastAPI app with intentional issues
that can be introduced in PRs for the reviewer to catch.
"""

from fastapi import FastAPI, HTTPException, Request, UploadFile, File
from app.models import Order, OrderCreate, User, UserCreate
from app.database import db
from app.bulk_import import process_bulk_import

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


# ---------- Bulk Import ----------

@app.post("/orders/bulk")
async def bulk_import_orders(request: Request, file: UploadFile = File(...)):
    """
    Bulk import orders from a CSV file.

    CSV format: user_id, product_name, quantity, unit_price
    (one item per row, multiple rows per order grouped by user_id)

    Constraints:
    - Maximum file size: 5MB
    - Maximum rows: 1000
    - All rows are validated before any orders are created (all-or-nothing)
    - Rate limited: 10 uploads per hour per client

    Returns a summary with total orders created, items processed,
    or a detailed error report with row numbers if validation fails.
    """
    # Use client host as identifier for rate limiting
    client_id = request.client.host if request.client else "unknown"

    result = await process_bulk_import(file, client_id)

    if not result.success:
        raise HTTPException(status_code=400, detail=result.to_response())

    return result.to_response()
