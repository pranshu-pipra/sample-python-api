"""
Bulk Order Import via CSV — PINTRANET-59

Handles CSV file upload, validation, and batch order creation.
Implements all-or-nothing transaction semantics: if any row fails
validation, no orders are created.
"""

import csv
import io
import logging
import time
from collections import defaultdict
from dataclasses import dataclass, field
from typing import BinaryIO

from fastapi import HTTPException, UploadFile

from app.database import db
from app.models import OrderCreate, OrderItem

logger = logging.getLogger(__name__)

# --- Constants ---
MAX_FILE_SIZE_BYTES = 5 * 1024 * 1024  # 5MB
MAX_ROWS = 1000
ALLOWED_CONTENT_TYPES = {"text/csv", "application/csv", "application/vnd.ms-excel"}
REQUIRED_COLUMNS = {"user_id", "product_name", "quantity", "unit_price"}
CHUNK_SIZE = 100  # Process rows in chunks to avoid loading everything at once
MAX_UPLOADS_PER_HOUR = 10

# Simple in-memory rate limiter (per-client tracking)
_upload_history: dict[str, list[float]] = defaultdict(list)


@dataclass
class ValidationError:
    """Represents a single validation error on a specific CSV row."""

    row: int
    field: str
    message: str


@dataclass
class BulkImportResult:
    """Result of a bulk import operation."""

    success: bool
    total_orders_created: int = 0
    total_items_processed: int = 0
    errors: list[ValidationError] = field(default_factory=list)

    def to_response(self) -> dict:
        """Convert to API response dict."""
        response: dict = {
            "success": self.success,
            "total_orders_created": self.total_orders_created,
            "total_items_processed": self.total_items_processed,
        }
        if self.errors:
            response["errors"] = [
                {"row": e.row, "field": e.field, "message": e.message}
                for e in self.errors
            ]
        return response


def check_rate_limit(client_id: str) -> None:
    """
    Enforce rate limiting: max 10 bulk uploads per hour per client.

    Raises HTTPException 429 if rate limit is exceeded.
    """
    now = time.time()
    one_hour_ago = now - 3600

    # Prune old entries
    _upload_history[client_id] = [
        ts for ts in _upload_history[client_id] if ts > one_hour_ago
    ]

    if len(_upload_history[client_id]) >= MAX_UPLOADS_PER_HOUR:
        raise HTTPException(
            status_code=429,
            detail=(
                f"Rate limit exceeded: maximum {MAX_UPLOADS_PER_HOUR} "
                f"bulk uploads per hour. Please try again later."
            ),
        )

    # Record this upload
    _upload_history[client_id].append(now)


def validate_content_type(file: UploadFile) -> None:
    """
    Validate that the uploaded file has a CSV content type.

    Raises HTTPException 400 if content type is invalid.
    """
    content_type = file.content_type or ""
    if content_type not in ALLOWED_CONTENT_TYPES:
        raise HTTPException(
            status_code=400,
            detail=(
                f"Invalid file type: '{content_type}'. "
                f"Only CSV files are accepted (text/csv)."
            ),
        )


async def read_file_with_size_check(file: UploadFile) -> str:
    """
    Read uploaded file content with size limit enforcement.

    Reads in chunks to avoid loading oversized files fully into memory.
    Raises HTTPException 400 if file exceeds the size limit.
    """
    chunks: list[bytes] = []
    total_size = 0

    while True:
        chunk = await file.read(8192)
        if not chunk:
            break
        total_size += len(chunk)
        if total_size > MAX_FILE_SIZE_BYTES:
            raise HTTPException(
                status_code=400,
                detail=(
                    f"File too large. Maximum allowed size is "
                    f"{MAX_FILE_SIZE_BYTES // (1024 * 1024)}MB."
                ),
            )
        chunks.append(chunk)

    content_bytes = b"".join(chunks)

    try:
        return content_bytes.decode("utf-8")
    except UnicodeDecodeError:
        raise HTTPException(
            status_code=400,
            detail="File encoding error. Please upload a UTF-8 encoded CSV file.",
        )


def validate_headers(headers: list[str]) -> list[ValidationError]:
    """Validate that all required CSV columns are present."""
    errors: list[ValidationError] = []
    normalized_headers = {h.strip().lower() for h in headers}
    missing = REQUIRED_COLUMNS - normalized_headers

    if missing:
        errors.append(
            ValidationError(
                row=1,
                field="headers",
                message=f"Missing required columns: {', '.join(sorted(missing))}",
            )
        )

    return errors


def validate_row(row: dict[str, str], row_number: int) -> list[ValidationError]:
    """
    Validate a single CSV row.

    Checks:
    - user_id: must be a positive integer
    - product_name: must be non-empty
    - quantity: must be a positive integer
    - unit_price: must be a positive float with max 2 decimal places
    """
    errors: list[ValidationError] = []

    # Validate user_id
    user_id_str = row.get("user_id", "").strip()
    if not user_id_str:
        errors.append(
            ValidationError(row=row_number, field="user_id", message="user_id is required")
        )
    else:
        try:
            user_id = int(user_id_str)
            if user_id <= 0:
                errors.append(
                    ValidationError(
                        row=row_number,
                        field="user_id",
                        message="user_id must be a positive integer",
                    )
                )
        except ValueError:
            errors.append(
                ValidationError(
                    row=row_number,
                    field="user_id",
                    message=f"user_id must be an integer, got '{user_id_str}'",
                )
            )

    # Validate product_name
    product_name = row.get("product_name", "").strip()
    if not product_name:
        errors.append(
            ValidationError(
                row=row_number, field="product_name", message="product_name is required"
            )
        )

    # Validate quantity
    quantity_str = row.get("quantity", "").strip()
    if not quantity_str:
        errors.append(
            ValidationError(row=row_number, field="quantity", message="quantity is required")
        )
    else:
        try:
            quantity = int(quantity_str)
            if quantity <= 0:
                errors.append(
                    ValidationError(
                        row=row_number,
                        field="quantity",
                        message="quantity must be a positive integer",
                    )
                )
        except ValueError:
            errors.append(
                ValidationError(
                    row=row_number,
                    field="quantity",
                    message=f"quantity must be an integer, got '{quantity_str}'",
                )
            )

    # Validate unit_price
    price_str = row.get("unit_price", "").strip()
    if not price_str:
        errors.append(
            ValidationError(
                row=row_number, field="unit_price", message="unit_price is required"
            )
        )
    else:
        try:
            price = float(price_str)
            if price <= 0:
                errors.append(
                    ValidationError(
                        row=row_number,
                        field="unit_price",
                        message="unit_price must be a positive number",
                    )
                )
            # Check max 2 decimal places
            elif "." in price_str and len(price_str.split(".")[1]) > 2:
                errors.append(
                    ValidationError(
                        row=row_number,
                        field="unit_price",
                        message="unit_price must have at most 2 decimal places",
                    )
                )
        except ValueError:
            errors.append(
                ValidationError(
                    row=row_number,
                    field="unit_price",
                    message=f"unit_price must be a number, got '{price_str}'",
                )
            )

    return errors


def validate_user_ids_exist(user_ids: set[int]) -> list[ValidationError]:
    """Validate that all referenced user IDs exist in the database."""
    errors: list[ValidationError] = []

    for user_id in sorted(user_ids):
        if db.get_user(user_id) is None:
            errors.append(
                ValidationError(
                    row=0,
                    field="user_id",
                    message=f"User with id {user_id} does not exist",
                )
            )

    return errors


async def process_bulk_import(file: UploadFile, client_id: str) -> BulkImportResult:
    """
    Process a bulk order import from a CSV file.

    This function:
    1. Validates content type
    2. Reads file with size check (chunked)
    3. Parses CSV and validates headers
    4. Validates all rows (all-or-nothing)
    5. Validates all user_ids exist
    6. Creates orders grouped by user_id

    Returns a BulkImportResult with success status and details.
    """
    # Step 1: Validate content type
    validate_content_type(file)

    # Step 2: Check rate limit
    check_rate_limit(client_id)

    # Step 3: Read file with size enforcement
    content = await read_file_with_size_check(file)

    # Step 4: Parse CSV
    reader = csv.DictReader(io.StringIO(content))

    if reader.fieldnames is None:
        return BulkImportResult(
            success=False,
            errors=[
                ValidationError(row=1, field="headers", message="CSV file is empty or has no headers")
            ],
        )

    # Step 5: Validate headers
    header_errors = validate_headers(list(reader.fieldnames))
    if header_errors:
        return BulkImportResult(success=False, errors=header_errors)

    # Step 6: Read and validate all rows
    all_errors: list[ValidationError] = []
    parsed_rows: list[dict[str, str]] = []
    row_count = 0

    for row in reader:
        row_count += 1

        if row_count > MAX_ROWS:
            all_errors.append(
                ValidationError(
                    row=row_count,
                    field="file",
                    message=f"File exceeds maximum of {MAX_ROWS} rows",
                )
            )
            break

        row_errors = validate_row(row, row_number=row_count + 1)  # +1 for header row
        all_errors.extend(row_errors)
        parsed_rows.append(row)

    # If any validation errors, return immediately (all-or-nothing)
    if all_errors:
        return BulkImportResult(success=False, errors=all_errors)

    if not parsed_rows:
        return BulkImportResult(
            success=False,
            errors=[
                ValidationError(row=0, field="file", message="CSV file contains no data rows")
            ],
        )

    # Step 7: Validate all user_ids exist
    user_ids: set[int] = {int(row["user_id"].strip()) for row in parsed_rows}
    user_errors = validate_user_ids_exist(user_ids)
    if user_errors:
        return BulkImportResult(success=False, errors=user_errors)

    # Step 8: Group rows by user_id and create orders
    orders_by_user: dict[int, list[OrderItem]] = defaultdict(list)

    for row in parsed_rows:
        uid = int(row["user_id"].strip())
        item = OrderItem(
            product_name=row["product_name"].strip(),
            quantity=int(row["quantity"].strip()),
            unit_price=float(row["unit_price"].strip()),
        )
        orders_by_user[uid].append(item)

    # Step 9: Create orders (one per user_id)
    total_orders = 0
    total_items = 0

    for uid, items in orders_by_user.items():
        order_data = OrderCreate(user_id=uid, items=items)
        db.create_order(order_data)
        total_orders += 1
        total_items += len(items)

    logger.info(
        f"Bulk import completed: {total_orders} orders created, "
        f"{total_items} items processed (client: {client_id})"
    )

    return BulkImportResult(
        success=True,
        total_orders_created=total_orders,
        total_items_processed=total_items,
    )
