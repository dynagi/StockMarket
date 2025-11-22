"""
Script to seed the database with sample data
Run with: python seed_data.py
"""
import asyncio
import os
from motor.motor_asyncio import AsyncIOMotorClient
from datetime import datetime, timezone
import uuid
import bcrypt
from dotenv import load_dotenv
from pathlib import Path

# Load environment variables
ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')


async def seed_database():
    print("🌱 Starting database seeding...")
    
    # Create sample user
    print("\n📝 Creating sample user...")
    user_id = str(uuid.uuid4())
    user = {
        "id": user_id,
        "email": "admin@stockmaster.com",
        "full_name": "Admin User",
        "password_hash": hash_password("admin123"),
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    # Check if user already exists
    existing_user = await db.users.find_one({"email": user["email"]})
    if not existing_user:
        await db.users.insert_one(user)
        print(f"✅ Created user: {user['email']} (password: admin123)")
    else:
        print(f"ℹ️  User already exists: {user['email']}")
        user_id = existing_user["id"]
    
    # Create sample warehouses
    print("\n🏭 Creating sample warehouses...")
    warehouses = [
        {
            "id": str(uuid.uuid4()),
            "name": "Main Warehouse",
            "location": "New York, NY",
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "id": str(uuid.uuid4()),
            "name": "Distribution Center East",
            "location": "Boston, MA",
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "id": str(uuid.uuid4()),
            "name": "Distribution Center West",
            "location": "Los Angeles, CA",
            "created_at": datetime.now(timezone.utc).isoformat()
        }
    ]
    
    warehouse_ids = []
    for warehouse in warehouses:
        existing = await db.warehouses.find_one({"name": warehouse["name"]})
        if not existing:
            await db.warehouses.insert_one(warehouse)
            warehouse_ids.append(warehouse["id"])
            print(f"✅ Created warehouse: {warehouse['name']}")
        else:
            warehouse_ids.append(existing["id"])
            print(f"ℹ️  Warehouse already exists: {warehouse['name']}")
    
    # Create sample products
    print("\n📦 Creating sample products...")
    products = [
        {
            "id": str(uuid.uuid4()),
            "name": "Laptop Dell XPS 13",
            "sku": "DELL-XPS13-001",
            "category": "Electronics",
            "unit_of_measure": "pieces",
            "reorder_level": 10,
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "id": str(uuid.uuid4()),
            "name": "Office Chair Ergonomic",
            "sku": "CHAIR-ERG-001",
            "category": "Furniture",
            "unit_of_measure": "pieces",
            "reorder_level": 5,
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "id": str(uuid.uuid4()),
            "name": "Wireless Mouse Logitech",
            "sku": "MOUSE-LOG-001",
            "category": "Electronics",
            "unit_of_measure": "pieces",
            "reorder_level": 20,
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "id": str(uuid.uuid4()),
            "name": "Notebook A4 100 Pages",
            "sku": "NOTE-A4-100",
            "category": "Stationery",
            "unit_of_measure": "pieces",
            "reorder_level": 50,
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "id": str(uuid.uuid4()),
            "name": "USB Cable Type-C 2m",
            "sku": "USB-C-2M",
            "category": "Electronics",
            "unit_of_measure": "pieces",
            "reorder_level": 30,
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "id": str(uuid.uuid4()),
            "name": "Desk Lamp LED",
            "sku": "LAMP-LED-001",
            "category": "Furniture",
            "unit_of_measure": "pieces",
            "reorder_level": 15,
            "created_at": datetime.now(timezone.utc).isoformat()
        }
    ]
    
    product_ids = []
    for product in products:
        existing = await db.products.find_one({"sku": product["sku"]})
        if not existing:
            await db.products.insert_one(product)
            product_ids.append(product["id"])
            print(f"✅ Created product: {product['name']} ({product['sku']})")
        else:
            product_ids.append(existing["id"])
            print(f"ℹ️  Product already exists: {product['name']}")
    
    # Create initial stock levels
    print("\n📊 Creating initial stock levels...")
    stock_levels = [
        # Main Warehouse
        {"product_id": product_ids[0], "warehouse_id": warehouse_ids[0], "quantity": 50},
        {"product_id": product_ids[1], "warehouse_id": warehouse_ids[0], "quantity": 30},
        {"product_id": product_ids[2], "warehouse_id": warehouse_ids[0], "quantity": 100},
        {"product_id": product_ids[3], "warehouse_id": warehouse_ids[0], "quantity": 200},
        {"product_id": product_ids[4], "warehouse_id": warehouse_ids[0], "quantity": 75},
        {"product_id": product_ids[5], "warehouse_id": warehouse_ids[0], "quantity": 40},
        
        # Distribution Center East
        {"product_id": product_ids[0], "warehouse_id": warehouse_ids[1], "quantity": 25},
        {"product_id": product_ids[2], "warehouse_id": warehouse_ids[1], "quantity": 60},
        {"product_id": product_ids[3], "warehouse_id": warehouse_ids[1], "quantity": 150},
        {"product_id": product_ids[4], "warehouse_id": warehouse_ids[1], "quantity": 40},
        
        # Distribution Center West
        {"product_id": product_ids[0], "warehouse_id": warehouse_ids[2], "quantity": 30},
        {"product_id": product_ids[1], "warehouse_id": warehouse_ids[2], "quantity": 20},
        {"product_id": product_ids[2], "warehouse_id": warehouse_ids[2], "quantity": 80},
        {"product_id": product_ids[5], "warehouse_id": warehouse_ids[2], "quantity": 25}
    ]
    
    for stock in stock_levels:
        existing = await db.stock_levels.find_one({
            "product_id": stock["product_id"],
            "warehouse_id": stock["warehouse_id"]
        })
        if not existing:
            stock_doc = {
                **stock,
                "id": str(uuid.uuid4()),
                "updated_at": datetime.now(timezone.utc).isoformat()
            }
            await db.stock_levels.insert_one(stock_doc)
            print(f"✅ Set stock level: Product {stock['product_id'][:8]}... at Warehouse {stock['warehouse_id'][:8]}... = {stock['quantity']}")
    
    # Create sample receipts
    print("\n📥 Creating sample receipts...")
    receipt = {
        "id": str(uuid.uuid4()),
        "reference": "REC-20250101120000",
        "supplier": "Tech Supplies Inc.",
        "warehouse_id": warehouse_ids[0],
        "status": "done",
        "items": [
            {"product_id": product_ids[0], "quantity": 20},
            {"product_id": product_ids[2], "quantity": 50}
        ],
        "created_at": datetime.now(timezone.utc).isoformat(),
        "validated_at": datetime.now(timezone.utc).isoformat(),
        "created_by": user_id
    }
    
    existing_receipt = await db.receipts.find_one({"reference": receipt["reference"]})
    if not existing_receipt:
        await db.receipts.insert_one(receipt)
        print(f"✅ Created receipt: {receipt['reference']}")
    
    # Create sample delivery
    print("\n📤 Creating sample deliveries...")
    delivery = {
        "id": str(uuid.uuid4()),
        "reference": "DEL-20250101130000",
        "customer": "ABC Corporation",
        "warehouse_id": warehouse_ids[0],
        "status": "done",
        "items": [
            {"product_id": product_ids[2], "quantity": 10},
            {"product_id": product_ids[3], "quantity": 25}
        ],
        "created_at": datetime.now(timezone.utc).isoformat(),
        "validated_at": datetime.now(timezone.utc).isoformat(),
        "created_by": user_id
    }
    
    existing_delivery = await db.deliveries.find_one({"reference": delivery["reference"]})
    if not existing_delivery:
        await db.deliveries.insert_one(delivery)
        print(f"✅ Created delivery: {delivery['reference']}")
    
    # Create sample adjustment
    print("\n🔧 Creating sample adjustments...")
    adjustment = {
        "id": str(uuid.uuid4()),
        "reference": "ADJ-20250101140000",
        "product_id": product_ids[4],
        "warehouse_id": warehouse_ids[0],
        "counted_quantity": 73,
        "previous_quantity": 75,
        "difference": -2,
        "reason": "Physical count discrepancy found during audit",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "created_by": user_id
    }
    
    existing_adjustment = await db.adjustments.find_one({"reference": adjustment["reference"]})
    if not existing_adjustment:
        await db.adjustments.insert_one(adjustment)
        print(f"✅ Created adjustment: {adjustment['reference']}")
    
    # Create sample transfer
    print("\n🔄 Creating sample transfers...")
    transfer = {
        "id": str(uuid.uuid4()),
        "reference": "TRF-20250101150000",
        "product_id": product_ids[0],
        "from_warehouse_id": warehouse_ids[0],
        "to_warehouse_id": warehouse_ids[1],
        "quantity": 10,
        "status": "done",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "completed_at": datetime.now(timezone.utc).isoformat(),
        "created_by": user_id
    }
    
    existing_transfer = await db.transfers.find_one({"reference": transfer["reference"]})
    if not existing_transfer:
        await db.transfers.insert_one(transfer)
        print(f"✅ Created transfer: {transfer['reference']}")
    
    # Create move history entries
    print("\n📝 Creating move history entries...")
    moves = [
        {
            "id": str(uuid.uuid4()),
            "product_id": product_ids[0],
            "warehouse_id": warehouse_ids[0],
            "move_type": "initial_stock",
            "quantity": 50,
            "reference": "INIT-DELL-XPS13-001",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "created_by": user_id
        },
        {
            "id": str(uuid.uuid4()),
            "product_id": product_ids[0],
            "warehouse_id": warehouse_ids[0],
            "move_type": "receipt",
            "quantity": 20,
            "reference": "REC-20250101120000",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "created_by": user_id
        },
        {
            "id": str(uuid.uuid4()),
            "product_id": product_ids[2],
            "warehouse_id": warehouse_ids[0],
            "move_type": "delivery",
            "quantity": -10,
            "reference": "DEL-20250101130000",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "created_by": user_id
        }
    ]
    
    for move in moves:
        existing_move = await db.move_history.find_one({"reference": move["reference"], "product_id": move["product_id"]})
        if not existing_move:
            await db.move_history.insert_one(move)
            print(f"✅ Created move history: {move['move_type']} - {move['reference']}")
    
    print("\n✨ Database seeding completed successfully!")
    print("\n📋 Summary:")
    print(f"   - User: admin@stockmaster.com (password: admin123)")
    print(f"   - Warehouses: {len(warehouses)}")
    print(f"   - Products: {len(products)}")
    print(f"   - Stock Levels: {len(stock_levels)}")
    print(f"   - Sample Operations: Receipts, Deliveries, Adjustments, Transfers")
    print("\n🎉 You can now login and explore the StockMaster IMS!")


async def main():
    try:
        await seed_database()
    except Exception as e:
        print(f"\n❌ Error seeding database: {e}")
        import traceback
        traceback.print_exc()
    finally:
        client.close()


if __name__ == "__main__":
    asyncio.run(main())
