"""
Seed database from JSON files
Imports medicine_locator.pharmacies.json, medicine_locator.medicals.json, medicine_locator.users.json
"""
import json
import sys
from pathlib import Path
from pymongo import MongoClient
from bson import ObjectId
from datetime import datetime
import bcrypt

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from backend.db import DB


def load_json_file(file_path: Path) -> list:
    """Load JSON file"""
    if not file_path.exists():
        print(f"✗ File not found: {file_path}")
        return []
    
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
            if isinstance(data, list):
                return data
            return [data]
    except Exception as e:
        print(f"✗ Error loading {file_path}: {e}")
        return []


def seed_pharmacies(db: DB, data_dir: Path):
    """Seed pharmacies collection"""
    json_file = data_dir / 'medicine_locator.pharmacies.json'
    pharmacies_data = load_json_file(json_file)
    
    if not pharmacies_data:
        print("✗ No pharmacy data to import")
        return
    
    print(f"📦 Importing {len(pharmacies_data)} pharmacies...")
    
    imported = 0
    skipped = 0
    
    for ph_data in pharmacies_data:
        # Check if already exists
        name = ph_data.get('name', '')
        lat = ph_data.get('lat')
        lon = ph_data.get('lon')
        
        if not lat or not lon:
            skipped += 1
            continue
        
        # Check if exists
        if db.pharmacy_exists(lat, lon, name):
            skipped += 1
            continue
        
        # Add pharmacy
        pharmacy_id = db.add_pharmacy(
            name=name,
            lat=lat,
            lon=lon,
            address=ph_data.get('address', ''),
            phone=ph_data.get('phone', '')
        )
        
        if pharmacy_id:
            imported += 1
    
    print(f"✓ Imported {imported} pharmacies, skipped {skipped}")


def seed_medicals(db: DB, data_dir: Path):
    """Seed medical_inventory collection"""
    json_file = data_dir / 'medicine_locator.medicals.json'
    medicals_data = load_json_file(json_file)
    
    if not medicals_data:
        print("✗ No medical data to import")
        return
    
    print(f"📦 Importing {len(medicals_data)} medical entries...")
    
    imported = 0
    skipped = 0
    
    for med_data in medicals_data:
        pharmacy_id = med_data.get('pharmacy_id')
        drug_name = med_data.get('drug_name', '')
        price = med_data.get('price', 0)
        stock = med_data.get('stock', 0)
        lat = med_data.get('lat')
        lon = med_data.get('lon')
        
        if not pharmacy_id or not drug_name:
            skipped += 1
            continue
        
        # Add medical stock
        medical_id = db.add_medical_stock(
            pharmacy_id=pharmacy_id,
            drug_name=drug_name,
            price=price,
            stock=stock,
            lat=lat,
            lon=lon
        )
        
        if medical_id:
            imported += 1
    
    print(f"✓ Imported {imported} medical entries, skipped {skipped}")


def seed_users(db: DB, data_dir: Path):
    """Seed users collection"""
    json_file = data_dir / 'medicine_locator.users.json'
    users_data = load_json_file(json_file)
    
    if not users_data:
        print("✗ No user data to import")
        return
    
    print(f"📦 Importing {len(users_data)} users...")
    
    imported = 0
    skipped = 0
    
    for user_data in users_data:
        username = user_data.get('username', '')
        password = user_data.get('password', '')
        email = user_data.get('email', '')
        role = user_data.get('role', 'user')
        name = user_data.get('name', '')
        phone = user_data.get('phone', '')
        
        if not username:
            skipped += 1
            continue
        
        # Check if exists
        existing = db.users.find_one({"username": username})
        if existing:
            skipped += 1
            continue
        
        # Add user (password will be hashed by db.add_user)
        user_id = db.add_user(
            username=username,
            password=password or 'default123',  # Default password if not provided
            email=email,
            role=role,
            name=name,
            phone=phone
        )
        
        if user_id:
            imported += 1
    
    print(f"✓ Imported {imported} users, skipped {skipped}")


def main():
    """Main seeding function"""
    print("🌱 Starting database seeding...")
    
    # Initialize DB
    db = DB()
    
    if not db.connected:
        print("✗ Cannot connect to MongoDB. Please ensure MongoDB is running.")
        return
    
    # Find data directory
    project_root = Path(__file__).parent.parent
    data_dir = project_root
    
    # Check for JSON files in root
    if not (data_dir / 'medicine_locator.pharmacies.json').exists():
        # Try data/ subdirectory
        data_dir = project_root / 'data'
    
    print(f"📁 Using data directory: {data_dir}")
    
    # Seed collections
    print("\n" + "="*50)
    seed_pharmacies(db, data_dir)
    print("\n" + "="*50)
    seed_medicals(db, data_dir)
    print("\n" + "="*50)
    seed_users(db, data_dir)
    print("\n" + "="*50)
    
    print("\n✅ Database seeding completed!")
    print(f"✓ Database: {db.db.name}")
    print(f"✓ Collections: pharmacies, medicals, users")


if __name__ == '__main__':
    main()

