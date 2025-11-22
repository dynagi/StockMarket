from fastapi import FastAPI, APIRouter, HTTPException, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict, EmailStr
from typing import List, Optional
import uuid
from datetime import datetime, timezone, timedelta
import bcrypt
import jwt
import random

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# JWT Configuration
SECRET_KEY = os.environ.get('JWT_SECRET_KEY', 'your-secret-key-change-in-production')
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24  # 24 hours

# Create the main app
app = FastAPI()
api_router = APIRouter(prefix="/api")
security = HTTPBearer()

# ============ MODELS ============

class User(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    email: EmailStr
    full_name: str
    password_hash: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class UserCreate(BaseModel):
    email: EmailStr
    full_name: str
    password: str

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class PasswordResetRequest(BaseModel):
    email: EmailStr

class PasswordResetVerify(BaseModel):
    email: EmailStr
    otp: str
    new_password: str

class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"

class UserResponse(BaseModel):
    id: str
    email: str
    full_name: str

class Warehouse(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    location: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class WarehouseCreate(BaseModel):
    name: str
    location: str

class Product(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    sku: str
    category: str
    unit_of_measure: str
    reorder_level: Optional[int] = 10
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class ProductCreate(BaseModel):
    name: str
    sku: str
    category: str
    unit_of_measure: str
    reorder_level: Optional[int] = 10
    initial_stock: Optional[int] = 0
    warehouse_id: Optional[str] = None

class StockLevel(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    product_id: str
    warehouse_id: str
    quantity: int
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class Receipt(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    reference: str
    supplier: str
    warehouse_id: str
    status: str = "draft"  # draft, waiting, ready, done, canceled
    items: List[dict]
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    validated_at: Optional[datetime] = None
    created_by: str

class ReceiptCreate(BaseModel):
    supplier: str
    warehouse_id: str
    items: List[dict]  # [{"product_id": str, "quantity": int}]

class Delivery(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    reference: str
    customer: str
    warehouse_id: str
    status: str = "draft"  # draft, waiting, ready, done, canceled
    items: List[dict]
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    validated_at: Optional[datetime] = None
    created_by: str

class DeliveryCreate(BaseModel):
    customer: str
    warehouse_id: str
    items: List[dict]  # [{"product_id": str, "quantity": int}]

class Adjustment(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    reference: str
    product_id: str
    warehouse_id: str
    counted_quantity: int
    previous_quantity: int
    difference: int
    reason: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    created_by: str

class AdjustmentCreate(BaseModel):
    product_id: str
    warehouse_id: str
    counted_quantity: int
    reason: Optional[str] = None

class Transfer(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    reference: str
    product_id: str
    from_warehouse_id: str
    to_warehouse_id: str
    quantity: int
    status: str = "draft"  # draft, in_transit, done, canceled
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    completed_at: Optional[datetime] = None
    created_by: str

class TransferCreate(BaseModel):
    product_id: str
    from_warehouse_id: str
    to_warehouse_id: str
    quantity: int

class MoveHistory(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    product_id: str
    warehouse_id: str
    move_type: str  # receipt, delivery, adjustment, transfer_in, transfer_out
    quantity: int
    reference: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    created_by: str

# ============ UTILITIES ============

def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

def verify_password(password: str, hashed: str) -> bool:
    return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))

def create_access_token(data: dict):
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    try:
        token = credentials.credentials
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: str = payload.get("sub")
        if user_id is None:
            raise HTTPException(status_code=401, detail="Invalid authentication credentials")
        user = await db.users.find_one({"id": user_id}, {"_id": 0})
        if user is None:
            raise HTTPException(status_code=401, detail="User not found")
        return user
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token has expired")
    except jwt.JWTError:
        raise HTTPException(status_code=401, detail="Could not validate credentials")

async def get_stock_level(product_id: str, warehouse_id: str) -> int:
    stock = await db.stock_levels.find_one({"product_id": product_id, "warehouse_id": warehouse_id}, {"_id": 0})
    return stock["quantity"] if stock else 0

async def update_stock_level(product_id: str, warehouse_id: str, quantity_change: int):
    current_qty = await get_stock_level(product_id, warehouse_id)
    new_qty = current_qty + quantity_change
    
    await db.stock_levels.update_one(
        {"product_id": product_id, "warehouse_id": warehouse_id},
        {"$set": {"quantity": new_qty, "updated_at": datetime.now(timezone.utc).isoformat()}},
        upsert=True
    )
    return new_qty

async def log_move_history(product_id: str, warehouse_id: str, move_type: str, quantity: int, reference: str, created_by: str):
    move = MoveHistory(
        product_id=product_id,
        warehouse_id=warehouse_id,
        move_type=move_type,
        quantity=quantity,
        reference=reference,
        created_by=created_by
    )
    doc = move.model_dump()
    doc['created_at'] = doc['created_at'].isoformat()
    await db.move_history.insert_one(doc)

def generate_reference(prefix: str) -> str:
    timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
    return f"{prefix}{timestamp}"

# ============ AUTH ENDPOINTS ============

@api_router.post("/auth/signup", response_model=Token)
async def signup(user_data: UserCreate):
    # Check if user exists
    existing_user = await db.users.find_one({"email": user_data.email})
    if existing_user:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    # Create user
    user = User(
        email=user_data.email,
        full_name=user_data.full_name,
        password_hash=hash_password(user_data.password)
    )
    
    doc = user.model_dump()
    doc['created_at'] = doc['created_at'].isoformat()
    await db.users.insert_one(doc)
    
    # Generate token
    access_token = create_access_token(data={"sub": user.id})
    return Token(access_token=access_token)

@api_router.post("/auth/login", response_model=Token)
async def login(credentials: UserLogin):
    user = await db.users.find_one({"email": credentials.email}, {"_id": 0})
    if not user or not verify_password(credentials.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    
    access_token = create_access_token(data={"sub": user["id"]})
    return Token(access_token=access_token)

@api_router.get("/auth/me", response_model=UserResponse)
async def get_me(current_user: dict = Depends(get_current_user)):
    return UserResponse(
        id=current_user["id"],
        email=current_user["email"],
        full_name=current_user["full_name"]
    )

@api_router.post("/auth/password-reset/request")
async def request_password_reset(request: PasswordResetRequest):
    user = await db.users.find_one({"email": request.email})
    if not user:
        # Don't reveal if email exists
        return {"message": "If the email exists, an OTP has been sent"}
    
    # Generate OTP (mocked)
    otp = str(random.randint(100000, 999999))
    
    # Store OTP with expiry (5 minutes)
    await db.password_reset_otps.update_one(
        {"email": request.email},
        {"$set": {
            "otp": otp,
            "expires_at": (datetime.now(timezone.utc) + timedelta(minutes=5)).isoformat()
        }},
        upsert=True
    )
    
    # Mock: Log OTP to console
    print(f"\n{'='*50}")
    print(f"PASSWORD RESET OTP for {request.email}: {otp}")
    print(f"{'='*50}\n")
    
    return {"message": "If the email exists, an OTP has been sent"}

@api_router.post("/auth/password-reset/verify")
async def verify_password_reset(request: PasswordResetVerify):
    otp_doc = await db.password_reset_otps.find_one({"email": request.email})
    
    if not otp_doc:
        raise HTTPException(status_code=400, detail="Invalid or expired OTP")
    
    # Check OTP
    if otp_doc["otp"] != request.otp:
        raise HTTPException(status_code=400, detail="Invalid OTP")
    
    # Check expiry
    expires_at = datetime.fromisoformat(otp_doc["expires_at"])
    if datetime.now(timezone.utc) > expires_at:
        raise HTTPException(status_code=400, detail="OTP has expired")
    
    # Update password
    new_hash = hash_password(request.new_password)
    await db.users.update_one(
        {"email": request.email},
        {"$set": {"password_hash": new_hash}}
    )
    
    # Delete OTP
    await db.password_reset_otps.delete_one({"email": request.email})
    
    return {"message": "Password reset successful"}

# ============ WAREHOUSE ENDPOINTS ============

@api_router.post("/warehouses", response_model=Warehouse)
async def create_warehouse(warehouse_data: WarehouseCreate, current_user: dict = Depends(get_current_user)):
    warehouse = Warehouse(**warehouse_data.model_dump())
    doc = warehouse.model_dump()
    doc['created_at'] = doc['created_at'].isoformat()
    await db.warehouses.insert_one(doc)
    return warehouse

@api_router.get("/warehouses", response_model=List[Warehouse])
async def get_warehouses(current_user: dict = Depends(get_current_user)):
    warehouses = await db.warehouses.find({}, {"_id": 0}).to_list(1000)
    for w in warehouses:
        if isinstance(w['created_at'], str):
            w['created_at'] = datetime.fromisoformat(w['created_at'])
    return warehouses

@api_router.get("/warehouses/{warehouse_id}", response_model=Warehouse)
async def get_warehouse(warehouse_id: str, current_user: dict = Depends(get_current_user)):
    warehouse = await db.warehouses.find_one({"id": warehouse_id}, {"_id": 0})
    if not warehouse:
        raise HTTPException(status_code=404, detail="Warehouse not found")
    if isinstance(warehouse['created_at'], str):
        warehouse['created_at'] = datetime.fromisoformat(warehouse['created_at'])
    return warehouse

@api_router.put("/warehouses/{warehouse_id}", response_model=Warehouse)
async def update_warehouse(warehouse_id: str, warehouse_data: WarehouseCreate, current_user: dict = Depends(get_current_user)):
    result = await db.warehouses.update_one(
        {"id": warehouse_id},
        {"$set": warehouse_data.model_dump()}
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Warehouse not found")
    return await get_warehouse(warehouse_id, current_user)

@api_router.delete("/warehouses/{warehouse_id}")
async def delete_warehouse(warehouse_id: str, current_user: dict = Depends(get_current_user)):
    result = await db.warehouses.delete_one({"id": warehouse_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Warehouse not found")
    return {"message": "Warehouse deleted"}

# ============ PRODUCT ENDPOINTS ============

@api_router.post("/products", response_model=Product)
async def create_product(product_data: ProductCreate, current_user: dict = Depends(get_current_user)):
    # Check if SKU already exists
    existing = await db.products.find_one({"sku": product_data.sku})
    if existing:
        raise HTTPException(status_code=400, detail="SKU already exists")
    
    product = Product(
        name=product_data.name,
        sku=product_data.sku,
        category=product_data.category,
        unit_of_measure=product_data.unit_of_measure,
        reorder_level=product_data.reorder_level
    )
    doc = product.model_dump()
    doc['created_at'] = doc['created_at'].isoformat()
    await db.products.insert_one(doc)
    
    # Set initial stock if provided
    if product_data.initial_stock and product_data.initial_stock > 0 and product_data.warehouse_id:
        await update_stock_level(product.id, product_data.warehouse_id, product_data.initial_stock)
        await log_move_history(
            product.id,
            product_data.warehouse_id,
            "initial_stock",
            product_data.initial_stock,
            f"INIT-{product.sku}",
            current_user["id"]
        )
    
    return product

@api_router.get("/products", response_model=List[Product])
async def get_products(current_user: dict = Depends(get_current_user)):
    products = await db.products.find({}, {"_id": 0}).to_list(1000)
    for p in products:
        if isinstance(p['created_at'], str):
            p['created_at'] = datetime.fromisoformat(p['created_at'])
    return products

@api_router.get("/products/{product_id}", response_model=Product)
async def get_product(product_id: str, current_user: dict = Depends(get_current_user)):
    product = await db.products.find_one({"id": product_id}, {"_id": 0})
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    if isinstance(product['created_at'], str):
        product['created_at'] = datetime.fromisoformat(product['created_at'])
    return product

@api_router.get("/products/{product_id}/stock")
async def get_product_stock(product_id: str, current_user: dict = Depends(get_current_user)):
    stock_levels = await db.stock_levels.find({"product_id": product_id}, {"_id": 0}).to_list(1000)
    total = sum(s["quantity"] for s in stock_levels)
    return {"product_id": product_id, "total_stock": total, "by_warehouse": stock_levels}

@api_router.put("/products/{product_id}", response_model=Product)
async def update_product(product_id: str, product_data: ProductCreate, current_user: dict = Depends(get_current_user)):
    # Check if new SKU conflicts with another product
    existing = await db.products.find_one({"sku": product_data.sku, "id": {"$ne": product_id}})
    if existing:
        raise HTTPException(status_code=400, detail="SKU already exists")
    
    update_data = product_data.model_dump(exclude={"initial_stock", "warehouse_id"})
    result = await db.products.update_one(
        {"id": product_id},
        {"$set": update_data}
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Product not found")
    return await get_product(product_id, current_user)

@api_router.delete("/products/{product_id}")
async def delete_product(product_id: str, current_user: dict = Depends(get_current_user)):
    result = await db.products.delete_one({"id": product_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Product not found")
    return {"message": "Product deleted"}

# ============ RECEIPT ENDPOINTS ============

@api_router.post("/receipts", response_model=Receipt)
async def create_receipt(receipt_data: ReceiptCreate, current_user: dict = Depends(get_current_user)):
    receipt = Receipt(
        reference=generate_reference("REC-"),
        supplier=receipt_data.supplier,
        warehouse_id=receipt_data.warehouse_id,
        items=receipt_data.items,
        created_by=current_user["id"]
    )
    doc = receipt.model_dump()
    doc['created_at'] = doc['created_at'].isoformat()
    await db.receipts.insert_one(doc)
    return receipt

@api_router.get("/receipts", response_model=List[Receipt])
async def get_receipts(status: Optional[str] = None, current_user: dict = Depends(get_current_user)):
    query = {} if not status else {"status": status}
    receipts = await db.receipts.find(query, {"_id": 0}).sort("created_at", -1).to_list(1000)
    for r in receipts:
        if isinstance(r['created_at'], str):
            r['created_at'] = datetime.fromisoformat(r['created_at'])
        if r.get('validated_at') and isinstance(r['validated_at'], str):
            r['validated_at'] = datetime.fromisoformat(r['validated_at'])
    return receipts

@api_router.get("/receipts/{receipt_id}", response_model=Receipt)
async def get_receipt(receipt_id: str, current_user: dict = Depends(get_current_user)):
    receipt = await db.receipts.find_one({"id": receipt_id}, {"_id": 0})
    if not receipt:
        raise HTTPException(status_code=404, detail="Receipt not found")
    if isinstance(receipt['created_at'], str):
        receipt['created_at'] = datetime.fromisoformat(receipt['created_at'])
    if receipt.get('validated_at') and isinstance(receipt['validated_at'], str):
        receipt['validated_at'] = datetime.fromisoformat(receipt['validated_at'])
    return receipt

@api_router.post("/receipts/{receipt_id}/validate")
async def validate_receipt(receipt_id: str, current_user: dict = Depends(get_current_user)):
    receipt = await db.receipts.find_one({"id": receipt_id}, {"_id": 0})
    if not receipt:
        raise HTTPException(status_code=404, detail="Receipt not found")
    
    if receipt["status"] == "done":
        raise HTTPException(status_code=400, detail="Receipt already validated")
    
    # Update stock levels
    for item in receipt["items"]:
        await update_stock_level(
            item["product_id"],
            receipt["warehouse_id"],
            item["quantity"]
        )
        await log_move_history(
            item["product_id"],
            receipt["warehouse_id"],
            "receipt",
            item["quantity"],
            receipt["reference"],
            current_user["id"]
        )
    
    # Update receipt status
    await db.receipts.update_one(
        {"id": receipt_id},
        {"$set": {
            "status": "done",
            "validated_at": datetime.now(timezone.utc).isoformat()
        }}
    )
    
    return {"message": "Receipt validated successfully"}

@api_router.put("/receipts/{receipt_id}/status")
async def update_receipt_status(receipt_id: str, status: str, current_user: dict = Depends(get_current_user)):
    valid_statuses = ["draft", "waiting", "ready", "done", "canceled"]
    if status not in valid_statuses:
        raise HTTPException(status_code=400, detail=f"Invalid status. Must be one of: {valid_statuses}")
    
    result = await db.receipts.update_one(
        {"id": receipt_id},
        {"$set": {"status": status}}
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Receipt not found")
    
    return {"message": "Status updated"}

# ============ DELIVERY ENDPOINTS ============

@api_router.post("/deliveries", response_model=Delivery)
async def create_delivery(delivery_data: DeliveryCreate, current_user: dict = Depends(get_current_user)):
    delivery = Delivery(
        reference=generate_reference("DEL-"),
        customer=delivery_data.customer,
        warehouse_id=delivery_data.warehouse_id,
        items=delivery_data.items,
        created_by=current_user["id"]
    )
    doc = delivery.model_dump()
    doc['created_at'] = doc['created_at'].isoformat()
    await db.deliveries.insert_one(doc)
    return delivery

@api_router.get("/deliveries", response_model=List[Delivery])
async def get_deliveries(status: Optional[str] = None, current_user: dict = Depends(get_current_user)):
    query = {} if not status else {"status": status}
    deliveries = await db.deliveries.find(query, {"_id": 0}).sort("created_at", -1).to_list(1000)
    for d in deliveries:
        if isinstance(d['created_at'], str):
            d['created_at'] = datetime.fromisoformat(d['created_at'])
        if d.get('validated_at') and isinstance(d['validated_at'], str):
            d['validated_at'] = datetime.fromisoformat(d['validated_at'])
    return deliveries

@api_router.get("/deliveries/{delivery_id}", response_model=Delivery)
async def get_delivery(delivery_id: str, current_user: dict = Depends(get_current_user)):
    delivery = await db.deliveries.find_one({"id": delivery_id}, {"_id": 0})
    if not delivery:
        raise HTTPException(status_code=404, detail="Delivery not found")
    if isinstance(delivery['created_at'], str):
        delivery['created_at'] = datetime.fromisoformat(delivery['created_at'])
    if delivery.get('validated_at') and isinstance(delivery['validated_at'], str):
        delivery['validated_at'] = datetime.fromisoformat(delivery['validated_at'])
    return delivery

@api_router.post("/deliveries/{delivery_id}/validate")
async def validate_delivery(delivery_id: str, current_user: dict = Depends(get_current_user)):
    delivery = await db.deliveries.find_one({"id": delivery_id}, {"_id": 0})
    if not delivery:
        raise HTTPException(status_code=404, detail="Delivery not found")
    
    if delivery["status"] == "done":
        raise HTTPException(status_code=400, detail="Delivery already validated")
    
    # Update stock levels (decrease)
    for item in delivery["items"]:
        current_stock = await get_stock_level(item["product_id"], delivery["warehouse_id"])
        if current_stock < item["quantity"]:
            product = await db.products.find_one({"id": item["product_id"]}, {"_id": 0})
            raise HTTPException(
                status_code=400,
                detail=f"Insufficient stock for {product['name']}. Available: {current_stock}, Required: {item['quantity']}"
            )
        
        await update_stock_level(
            item["product_id"],
            delivery["warehouse_id"],
            -item["quantity"]
        )
        await log_move_history(
            item["product_id"],
            delivery["warehouse_id"],
            "delivery",
            -item["quantity"],
            delivery["reference"],
            current_user["id"]
        )
    
    # Update delivery status
    await db.deliveries.update_one(
        {"id": delivery_id},
        {"$set": {
            "status": "done",
            "validated_at": datetime.now(timezone.utc).isoformat()
        }}
    )
    
    return {"message": "Delivery validated successfully"}

@api_router.put("/deliveries/{delivery_id}/status")
async def update_delivery_status(delivery_id: str, status: str, current_user: dict = Depends(get_current_user)):
    valid_statuses = ["draft", "waiting", "ready", "done", "canceled"]
    if status not in valid_statuses:
        raise HTTPException(status_code=400, detail=f"Invalid status. Must be one of: {valid_statuses}")
    
    result = await db.deliveries.update_one(
        {"id": delivery_id},
        {"$set": {"status": status}}
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Delivery not found")
    
    return {"message": "Status updated"}

# ============ ADJUSTMENT ENDPOINTS ============

@api_router.post("/adjustments", response_model=Adjustment)
async def create_adjustment(adjustment_data: AdjustmentCreate, current_user: dict = Depends(get_current_user)):
    # Get current stock
    previous_qty = await get_stock_level(adjustment_data.product_id, adjustment_data.warehouse_id)
    difference = adjustment_data.counted_quantity - previous_qty
    
    adjustment = Adjustment(
        reference=generate_reference("ADJ-"),
        product_id=adjustment_data.product_id,
        warehouse_id=adjustment_data.warehouse_id,
        counted_quantity=adjustment_data.counted_quantity,
        previous_quantity=previous_qty,
        difference=difference,
        reason=adjustment_data.reason,
        created_by=current_user["id"]
    )
    
    # Update stock
    await update_stock_level(adjustment_data.product_id, adjustment_data.warehouse_id, difference)
    
    # Log movement
    await log_move_history(
        adjustment_data.product_id,
        adjustment_data.warehouse_id,
        "adjustment",
        difference,
        adjustment.reference,
        current_user["id"]
    )
    
    doc = adjustment.model_dump()
    doc['created_at'] = doc['created_at'].isoformat()
    await db.adjustments.insert_one(doc)
    return adjustment

@api_router.get("/adjustments", response_model=List[Adjustment])
async def get_adjustments(current_user: dict = Depends(get_current_user)):
    adjustments = await db.adjustments.find({}, {"_id": 0}).sort("created_at", -1).to_list(1000)
    for a in adjustments:
        if isinstance(a['created_at'], str):
            a['created_at'] = datetime.fromisoformat(a['created_at'])
    return adjustments

# ============ TRANSFER ENDPOINTS ============

@api_router.post("/transfers", response_model=Transfer)
async def create_transfer(transfer_data: TransferCreate, current_user: dict = Depends(get_current_user)):
    # Check stock availability
    current_stock = await get_stock_level(transfer_data.product_id, transfer_data.from_warehouse_id)
    if current_stock < transfer_data.quantity:
        raise HTTPException(
            status_code=400,
            detail=f"Insufficient stock. Available: {current_stock}, Required: {transfer_data.quantity}"
        )
    
    transfer = Transfer(
        reference=generate_reference("TRF-"),
        product_id=transfer_data.product_id,
        from_warehouse_id=transfer_data.from_warehouse_id,
        to_warehouse_id=transfer_data.to_warehouse_id,
        quantity=transfer_data.quantity,
        created_by=current_user["id"]
    )
    doc = transfer.model_dump()
    doc['created_at'] = doc['created_at'].isoformat()
    await db.transfers.insert_one(doc)
    return transfer

@api_router.get("/transfers", response_model=List[Transfer])
async def get_transfers(status: Optional[str] = None, current_user: dict = Depends(get_current_user)):
    query = {} if not status else {"status": status}
    transfers = await db.transfers.find(query, {"_id": 0}).sort("created_at", -1).to_list(1000)
    for t in transfers:
        if isinstance(t['created_at'], str):
            t['created_at'] = datetime.fromisoformat(t['created_at'])
        if t.get('completed_at') and isinstance(t['completed_at'], str):
            t['completed_at'] = datetime.fromisoformat(t['completed_at'])
    return transfers

@api_router.post("/transfers/{transfer_id}/complete")
async def complete_transfer(transfer_id: str, current_user: dict = Depends(get_current_user)):
    transfer = await db.transfers.find_one({"id": transfer_id}, {"_id": 0})
    if not transfer:
        raise HTTPException(status_code=404, detail="Transfer not found")
    
    if transfer["status"] == "done":
        raise HTTPException(status_code=400, detail="Transfer already completed")
    
    # Decrease from source
    await update_stock_level(transfer["product_id"], transfer["from_warehouse_id"], -transfer["quantity"])
    await log_move_history(
        transfer["product_id"],
        transfer["from_warehouse_id"],
        "transfer_out",
        -transfer["quantity"],
        transfer["reference"],
        current_user["id"]
    )
    
    # Increase at destination
    await update_stock_level(transfer["product_id"], transfer["to_warehouse_id"], transfer["quantity"])
    await log_move_history(
        transfer["product_id"],
        transfer["to_warehouse_id"],
        "transfer_in",
        transfer["quantity"],
        transfer["reference"],
        current_user["id"]
    )
    
    # Update transfer status
    await db.transfers.update_one(
        {"id": transfer_id},
        {"$set": {
            "status": "done",
            "completed_at": datetime.now(timezone.utc).isoformat()
        }}
    )
    
    return {"message": "Transfer completed successfully"}

# ============ MOVE HISTORY ENDPOINTS ============

@api_router.get("/move-history")
async def get_move_history(
    product_id: Optional[str] = None,
    warehouse_id: Optional[str] = None,
    move_type: Optional[str] = None,
    current_user: dict = Depends(get_current_user)
):
    query = {}
    if product_id:
        query["product_id"] = product_id
    if warehouse_id:
        query["warehouse_id"] = warehouse_id
    if move_type:
        query["move_type"] = move_type
    
    history = await db.move_history.find(query, {"_id": 0}).sort("created_at", -1).to_list(1000)
    for h in history:
        if isinstance(h['created_at'], str):
            h['created_at'] = datetime.fromisoformat(h['created_at'])
    return history

# ============ DASHBOARD ENDPOINTS ============

@api_router.get("/dashboard/kpis")
async def get_dashboard_kpis(current_user: dict = Depends(get_current_user)):
    # Total products
    total_products = await db.products.count_documents({})
    
    # Total stock across all warehouses
    stock_pipeline = [
        {"$group": {"_id": None, "total": {"$sum": "$quantity"}}}
    ]
    stock_result = await db.stock_levels.aggregate(stock_pipeline).to_list(1)
    total_stock = stock_result[0]["total"] if stock_result else 0
    
    # Low stock items
    products = await db.products.find({}, {"_id": 0}).to_list(1000)
    low_stock_count = 0
    out_of_stock_count = 0
    
    for product in products:
        total_product_stock = 0
        stocks = await db.stock_levels.find({"product_id": product["id"]}, {"_id": 0}).to_list(100)
        for stock in stocks:
            total_product_stock += stock["quantity"]
        
        if total_product_stock == 0:
            out_of_stock_count += 1
        elif total_product_stock <= product.get("reorder_level", 10):
            low_stock_count += 1
    
    # Pending receipts
    pending_receipts = await db.receipts.count_documents({"status": {"$in": ["draft", "waiting", "ready"]}})
    
    # Pending deliveries
    pending_deliveries = await db.deliveries.count_documents({"status": {"$in": ["draft", "waiting", "ready"]}})
    
    # Scheduled transfers
    scheduled_transfers = await db.transfers.count_documents({"status": {"$in": ["draft", "in_transit"]}})
    
    return {
        "total_products": total_products,
        "total_stock": total_stock,
        "low_stock_items": low_stock_count,
        "out_of_stock_items": out_of_stock_count,
        "pending_receipts": pending_receipts,
        "pending_deliveries": pending_deliveries,
        "scheduled_transfers": scheduled_transfers
    }

@api_router.get("/dashboard/recent-activity")
async def get_recent_activity(limit: int = 10, current_user: dict = Depends(get_current_user)):
    history = await db.move_history.find({}, {"_id": 0}).sort("created_at", -1).limit(limit).to_list(limit)
    
    # Enrich with product and warehouse names
    for h in history:
        if isinstance(h['created_at'], str):
            h['created_at'] = datetime.fromisoformat(h['created_at'])
        
        product = await db.products.find_one({"id": h["product_id"]}, {"_id": 0, "name": 1})
        h["product_name"] = product["name"] if product else "Unknown"
        
        warehouse = await db.warehouses.find_one({"id": h["warehouse_id"]}, {"_id": 0, "name": 1})
        h["warehouse_name"] = warehouse["name"] if warehouse else "Unknown"
    
    return history

# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
