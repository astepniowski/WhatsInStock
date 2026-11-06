from fastapi import FastAPI, HTTPException, Depends, status, Query
from fastapi.middleware.cors import CORSMiddleware                      # Cross-Origin Resource Sharing (CORS) middleware
from pydantic import BaseModel, Field, field_validator
from enum import Enum
from typing import Optional, Union
import sqlite3
import datetime


app = FastAPI()

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Class definitions used to handle type checking and validation for the FastAPI endpoints. 
# These classes represent the structure of the data being handled in the API
# AUTHENTICATION
class UserRole(str, Enum):
    ADMIN = "admin"
    MANAGER = "manager"
    STAFF = "staff"

class LoginRequest(BaseModel):
    username: str
    password: str

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int = 86400     # 24 hours in seconds

class UserResponse(BaseModel):
    id: int
    username: str
    role: UserRole

# INVENTORY
class InventoryItemResponse(BaseModel):
    id: int
    sku: int
    name: str
    category: str
    current_stock: int
    minimum_stock: int
    location_id: int
    created_at: datetime.datetime
    updated_at: datetime.datetime

class InventoryItemListResponse(BaseModel):
    total: int
    items: list[InventoryItemResponse]

class InventoryItemCreate(BaseModel):
    sku: int
    name: str
    category: str
    current_stock: int = Field(..., ge=0)  # Ensure current_stock is non-negative
    minimum_stock: int = Field(..., ge=0)  
    location_id: int

class InventoryItemUpdate(BaseModel):
    name: Optional[str] = None
    category: Optional[str] = None
    minimum_stock: Optional[int] = Field(default=None, ge=0) 
    location_id: Optional[int] = None


# ADJUSTMENT
class AdjustmentReason(str, Enum):
    RECEIVED = "received"
    SALE = "sale"
    DAMAGED = "damaged"
    COUNT_CORRECTION = "count correction"
    TRANSFER = "transfer"

class StockAdjustmentRequest(BaseModel):
    delta: int 
    reason: AdjustmentReason
    user_id: str | None = None

    # Manually implemented ne (not equal) function for delta
    @field_validator('delta')
    @classmethod
    def ensure_non_zero(cls, value: int) -> int:
        if value == 0:
            raise ValueError("Delta must be non-zero")
        return value

class StockHistoryResponse(BaseModel):
    id: int
    delta: int
    reason: AdjustmentReason
    note: Optional[str] = None
    stock_after: int
    user_id: int
    created_at: datetime.datetime


# LOCATION
class LocationResponse(BaseModel):
    location_id: int
    name: str
    building: str
    floor: str
    description: str


# ==========================================
# AUTHENTICATION & ROLE DEPENDENCIES 
# ==========================================
async def get_current_user():
    return {"id": 1, "username": "admin", "role": UserRole.ADMIN}  

def require_role(required_role: UserRole):
    role_hierarchy = {
        UserRole.STAFF: 1, 
        UserRole.MANAGER: 2, 
        UserRole.ADMIN: 3,
        "staff": 1,
        "manager": 2,
        "admin": 3
    }

    async def dependency(current_user: dict = Depends(get_current_user)):
        user_role = current_user.get("role", UserRole.STAFF)

        if role_hierarchy.get(user_role, 0) < role_hierarchy.get(required_role, 0):
            raise HTTPException(status_code=403, detail="Insufficient permissions")
        return current_user
    
    return dependency

# ==========================================
# AUTHENTICATION ENDPOINTS
# ==========================================
# Login user
@app.post('/api/v1/login', response_model=TokenResponse)
async def login(credentials: LoginRequest):
    # Placeholder for actual authentication logic
    if credentials.username == "admin" and credentials.password == "password":
        return TokenResponse(access_token="fake-jwt-token", token_type="bearer", expires_in=86400)
    else:
        raise HTTPException(status_code=401, detail="Invalid username or password")

# Get current user info
@app.get('/api/v1/user/me', response_model=UserResponse)
async def get_current_user_info(current_user: dict = Depends(get_current_user)):
    return UserResponse(id=current_user["id"], username=current_user["username"], role=current_user["role"])


# ==========================================
# ITEMS ENDPOINTS
# ==========================================

@app.post("/api/v1/items", response_model=InventoryItemResponse, status_code=201)
async def create_item(item: InventoryItemCreate, current_user: dict = Depends(require_role(UserRole.MANAGER))):
    conn = sqlite3.connect('whatsinstock.db')
    cursor = conn.cursor()

    # Verify location exists
    cursor.execute("SELECT location_id FROM locations WHERE location_id = ?", (item.location_id,))
    if not cursor.fetchone():
        conn.close()
        raise HTTPException(status_code=404, detail="Location not found")

    try:
        cursor.execute(
            """INSERT INTO items (sku, name, category, current_stock, minimum_stock, location_id, created_at, updated_at) 
               VALUES (?, ?, ?, ?, ?, ?, datetime('now'), datetime('now'))""",
            (item.sku, item.name, item.category, item.current_stock, item.minimum_stock, item.location_id)
        )
        conn.commit()
        new_id = cursor.lastrowid
    except sqlite3.IntegrityError:
        conn.close()
        raise HTTPException(status_code=409, detail="SKU already exists")

    conn.row_factory = sqlite3.Row
    cursor.execute("SELECT * FROM items WHERE id = ?", (new_id,))
    row = cursor.fetchone()
    conn.close()

    return dict(row)

@app.get("/api/v1/items", response_model=InventoryItemListResponse)
async def get_items(
    location_id: Optional[int] = None,
    below_reorder: bool = False,
    search: Optional[str] = None,
    limit: int = Query(50, le=200),
    offset: int = 0,
    current_user: dict = Depends(require_role(UserRole.STAFF))
):
    conn = sqlite3.connect('whatsinstock.db')
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    query = "SELECT * FROM items WHERE 1=1"
    params = []

    if location_id is not None:
        query += " AND location_id = ?"
        params.append(location_id)
    
    if below_reorder:
        query += " AND current_stock <= minimum_stock"

    if search:
        query += " AND (name LIKE ? OR sku LIKE ?)"
        params.extend([f"%{search}%", f"%{search}%"])

    # Get total count before pagination
    count_query = f"SELECT COUNT(*) FROM ({query})"
    cursor.execute(count_query, params)
    total = cursor.fetchone()[0]

    # Add pagination
    query += " LIMIT ? OFFSET ?"
    params.extend([limit, offset])

    cursor.execute(query, params)
    rows = [dict(row) for row in cursor.fetchall()]
    conn.close()

    return {"total": total, "items": rows}

@app.get("/api/v1/items/{id}", response_model=InventoryItemResponse)
async def get_item_by_id(id: int, current_user: dict = Depends(require_role(UserRole.STAFF))):
    conn = sqlite3.connect('whatsinstock.db')
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM items WHERE id = ?", (id,))
    row = cursor.fetchone()
    conn.close()

    if not row:
        raise HTTPException(status_code=404, detail="Item not found")

    return dict(row)

@app.patch("/api/v1/items/{id}", response_model=InventoryItemResponse)
async def update_item(id: int, item: InventoryItemUpdate, current_user: dict = Depends(require_role(UserRole.MANAGER))):
    conn = sqlite3.connect('whatsinstock.db')
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM items WHERE id = ?", (id,))
    if not cursor.fetchone():
        conn.close()
        raise HTTPException(status_code=404, detail="Item not found")

    update_fields = []
    params = []

    if item.name is not None:
        update_fields.append("name = ?")
        params.append(item.name)
    if item.category is not None:
        update_fields.append("category = ?")
        params.append(item.category)
    if item.minimum_stock is not None:
        update_fields.append("minimum_stock = ?")
        params.append(item.minimum_stock)
    if item.location_id is not None:
        # Check if new location exists
        cursor.execute("SELECT location_id FROM locations WHERE location_id = ?", (item.location_id,))
        if not cursor.fetchone():
            conn.close()
            raise HTTPException(status_code=404, detail="Location not found")
        update_fields.append("location_id = ?")
        params.append(item.location_id)

    if update_fields:
        update_fields.append("updated_at = datetime('now')")
        params.append(id)
        try:
            cursor.execute(f"UPDATE items SET {', '.join(update_fields)} WHERE id = ?", params)
            conn.commit()
        except sqlite3.IntegrityError:
            conn.close()
            raise HTTPException(status_code=409, detail="Conflict error updating item")

    conn.row_factory = sqlite3.Row
    cursor.execute("SELECT * FROM items WHERE id = ?", (id,))
    row = cursor.fetchone()
    conn.close()

    return dict(row)

@app.delete("/api/v1/items/{id}", status_code=204)
async def delete_item(id: int, current_user: dict = Depends(require_role(UserRole.MANAGER))):
    conn = sqlite3.connect('whatsinstock.db')
    cursor = conn.cursor()

    cursor.execute("SELECT id FROM items WHERE id = ?", (id,))
    if not cursor.fetchone():
        conn.close()
        raise HTTPException(status_code=404, detail="Item not found")

    cursor.execute("DELETE FROM items WHERE id = ?", (id,))
    conn.commit()
    conn.close()

    return None


# ==========================================
# STOCK ADJUSTMENTS & HISTORY ENDPOINTS
# ==========================================

@app.post("/api/v1/items/{id}/adjust", response_model=InventoryItemResponse)
async def adjust_stock(id: int, adjustment: StockAdjustmentRequest, current_user: dict = Depends(require_role(UserRole.STAFF))):
    conn = sqlite3.connect('whatsinstock.db')
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM items WHERE id = ?", (id,))
    item = cursor.fetchone()
    if not item:
        conn.close()
        raise HTTPException(status_code=404, detail="Item not found")

    new_stock = item["current_stock"] + adjustment.delta
    if new_stock < 0:
        conn.close()
        raise HTTPException(status_code=400, detail="Resulting stock would be negative")

    # Update item current_stock
    cursor.execute(
        "UPDATE items SET current_stock = ?, updated_at = datetime('now') WHERE id = ?",
        (new_stock, id)
    )

    # Use user_id from payload if provided, otherwise fallback to current logged-in user id
    uid = adjustment.user_id if adjustment.user_id is not None else current_user["id"]

    # Record adjustment history
    cursor.execute(
        """INSERT INTO item_adjustments (item_id, delta, reason, stock_after, user_id, created_at)
           VALUES (?, ?, ?, ?, ?, datetime('now'))""",
        (id, adjustment.delta, adjustment.reason.value, new_stock, uid)
    )
    conn.commit()

    cursor.execute("SELECT * FROM items WHERE id = ?", (id,))
    updated_item = cursor.fetchone()
    conn.close()

    return dict(updated_item)

@app.get("/api/v1/items/{id}/history", response_model=list[StockHistoryResponse])
async def get_item_history(id: int, current_user: dict = Depends(require_role(UserRole.STAFF))):
    conn = sqlite3.connect('whatsinstock.db')
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    cursor.execute("SELECT id FROM items WHERE id = ?", (id,))
    if not cursor.fetchone():
        conn.close()
        raise HTTPException(status_code=404, detail="Item not found")

    cursor.execute("SELECT * FROM item_adjustments WHERE item_id = ? ORDER BY created_at DESC", (id,))
    history = [dict(row) for row in cursor.fetchall()]
    conn.close()

    return history


# ==========================================
# REPORTS ENDPOINTS
# ==========================================

@app.get("/api/v1/reports/low-stock", response_model=InventoryItemListResponse)
async def get_low_stock_report(
    location_id: Optional[int] = None,
    current_user: dict = Depends(require_role(UserRole.STAFF))
):
    conn = sqlite3.connect('whatsinstock.db')
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    query = "SELECT * FROM items WHERE current_stock <= minimum_stock"
    params = []

    if location_id is not None:
        query += " AND location_id = ?"
        params.append(location_id)

    cursor.execute(query, params)
    rows = [dict(row) for row in cursor.fetchall()]
    conn.close()

    return {"total": len(rows), "items": rows}


# ==========================================
# LOCATIONS ENDPOINTS
# ==========================================

@app.get("/api/v1/locations", response_model=list[LocationResponse])
async def get_locations(current_user: dict = Depends(require_role(UserRole.STAFF))):
    conn = sqlite3.connect('whatsinstock.db')
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM locations")
    rows = [dict(row) for row in cursor.fetchall()]
    conn.close()

    return rows