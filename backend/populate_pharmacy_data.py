"""
Script to populate MongoDB with pharmacy staff users and medicines for all pharmacies.
This script will:
1. Create a pharmacy staff user for each pharmacy (if not already exists)
2. Add common medicines/tablets to each pharmacy
"""
import sys
import random
import os
from pathlib import Path

# Fix Unicode encoding for Windows console
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from backend.db import DB
from bson import ObjectId


# Common medicines with realistic price ranges (in INR)
COMMON_MEDICINES = [
    {"name": "Paracetamol 500mg", "price_range": (5, 15), "stock_range": (50, 200)},
    {"name": "Paracetamol 650mg", "price_range": (8, 20), "stock_range": (30, 150)},
    {"name": "Dolo 650", "price_range": (10, 25), "stock_range": (20, 100)},
    {"name": "Crocyn 650mg", "price_range": (8, 18), "stock_range": (25, 120)},
    {"name": "Azithromycin 500mg", "price_range": (50, 150), "stock_range": (10, 50)},
    {"name": "Amoxicillin 500mg", "price_range": (40, 120), "stock_range": (15, 60)},
    {"name": "Cetirizine 10mg", "price_range": (15, 40), "stock_range": (30, 100)},
    {"name": "Levocetirizine 5mg", "price_range": (20, 50), "stock_range": (25, 90)},
    {"name": "Omeprazole 20mg", "price_range": (30, 80), "stock_range": (20, 70)},
    {"name": "Pantoprazole 40mg", "price_range": (40, 100), "stock_range": (15, 60)},
    {"name": "Ranitidine 150mg", "price_range": (20, 60), "stock_range": (25, 80)},
    {"name": "Ibuprofen 400mg", "price_range": (25, 70), "stock_range": (20, 80)},
    {"name": "Brufen 400mg", "price_range": (30, 75), "stock_range": (15, 70)},
    {"name": "Aspirin 75mg", "price_range": (10, 30), "stock_range": (40, 150)},
    {"name": "Ecosprin 75mg", "price_range": (15, 35), "stock_range": (30, 120)},
    {"name": "Metformin 500mg", "price_range": (20, 60), "stock_range": (25, 100)},
    {"name": "Glimepiride 2mg", "price_range": (30, 80), "stock_range": (20, 70)},
    {"name": "Atorvastatin 10mg", "price_range": (40, 120), "stock_range": (15, 50)},
    {"name": "Losartan 50mg", "price_range": (35, 100), "stock_range": (20, 60)},
    {"name": "Amlodipine 5mg", "price_range": (25, 70), "stock_range": (25, 80)},
    {"name": "Montelukast 10mg", "price_range": (50, 150), "stock_range": (10, 40)},
    {"name": "Salbutamol 100mcg", "price_range": (30, 90), "stock_range": (15, 50)},
    {"name": "Budesonide 200mcg", "price_range": (200, 500), "stock_range": (5, 25)},
    {"name": "Cough Syrup", "price_range": (60, 150), "stock_range": (10, 40)},
    {"name": "Vitamin D3 60000 IU", "price_range": (50, 150), "stock_range": (15, 50)},
    {"name": "Calcium 500mg", "price_range": (30, 80), "stock_range": (20, 70)},
    {"name": "Iron Folic Acid", "price_range": (25, 70), "stock_range": (25, 90)},
    {"name": "Multivitamin", "price_range": (40, 120), "stock_range": (20, 60)},
    {"name": "Ciprofloxacin 500mg", "price_range": (30, 90), "stock_range": (15, 50)},
    {"name": "Doxycycline 100mg", "price_range": (40, 100), "stock_range": (12, 45)},
    {"name": "Cefixime 200mg", "price_range": (80, 200), "stock_range": (8, 35)},
    {"name": "Augmentin 625mg", "price_range": (150, 350), "stock_range": (5, 25)},
    {"name": "Cetamol Plus", "price_range": (12, 30), "stock_range": (30, 100)},
    {"name": "Crocin Advance", "price_range": (15, 35), "stock_range": (25, 90)},
    {"name": "Sumo 650mg", "price_range": (18, 40), "stock_range": (20, 80)},
    {"name": "Calpol 500mg", "price_range": (8, 20), "stock_range": (35, 120)},
    {"name": "Combiflam", "price_range": (25, 60), "stock_range": (20, 70)},
    {"name": "Voveran 50mg", "price_range": (30, 80), "stock_range": (15, 60)},
    {"name": "Volini Gel", "price_range": (80, 200), "stock_range": (10, 40)},
    {"name": "Moov Pain Relief", "price_range": (60, 150), "stock_range": (12, 45)},
]


def create_pharmacy_staff_for_all_pharmacies(db: DB):
    """Create pharmacy staff user for each pharmacy that doesn't have one."""
    pharmacies = list(db.pharmacies.find({}))
    
    if not pharmacies:
        print("✗ No pharmacies found in database.")
        return
    
    print(f"\n🏥 Found {len(pharmacies)} pharmacies")
    print("=" * 60)
    
    created_count = 0
    skipped_count = 0
    existing_count = 0
    
    for pharmacy in pharmacies:
        pharmacy_id = str(pharmacy['_id'])
        pharmacy_name = pharmacy.get('name', 'Unknown Pharmacy')
        
        # Generate username from pharmacy name
        username = pharmacy_name.lower().replace(' ', '').replace('-', '').replace('_', '')[:15]
        if not username:
            username = f"pharmacy_{pharmacy_id[:8]}"
        
        # Check if pharmacy staff already exists for this pharmacy
        existing_staff = db.users.find_one({"pharmacy_id": pharmacy_id, "role": "pharmacy"})
        if existing_staff:
            print(f"✓ Pharmacy '{pharmacy_name}' already has staff: {existing_staff.get('username')}")
            existing_count += 1
            continue
        
        # Check if username already exists
        existing_user = db.users.find_one({"username": username})
        if existing_user:
            # Try with pharmacy_id suffix
            username = f"{username}_{pharmacy_id[:6]}"
            existing_user = db.users.find_one({"username": username})
            if existing_user:
                skipped_count += 1
                print(f"✗ Skipping '{pharmacy_name}' - username conflict")
                continue
        
        # Create pharmacy staff user
        password = "pharmacy123"  # Default password (should be changed in production)
        user_id = db.add_user(
            username=username,
            password=password,
            email=f"{username}@pharmacy.com",
            role='pharmacy',
            name=f"Staff - {pharmacy_name}",
            phone=pharmacy.get('phone', ''),
            pharmacy_id=pharmacy_id
        )
        
        if user_id:
            created_count += 1
            print(f"✓ Created staff for '{pharmacy_name}': {username} / {password}")
        else:
            skipped_count += 1
            print(f"✗ Failed to create staff for '{pharmacy_name}'")
    
    print("\n" + "=" * 60)
    print(f"📊 Summary:")
    print(f"   Created: {created_count} pharmacy staff users")
    print(f"   Already exists: {existing_count} pharmacies")
    print(f"   Skipped: {skipped_count} pharmacies")
    return created_count


def add_medicines_to_all_pharmacies(db: DB, medicines_per_pharmacy: int = 20):
    """Add medicines to all pharmacies."""
    pharmacies = list(db.pharmacies.find({}))
    
    if not pharmacies:
        print("✗ No pharmacies found in database.")
        return
    
    print(f"\n💊 Adding medicines to {len(pharmacies)} pharmacies...")
    print("=" * 60)
    
    total_added = 0
    pharmacies_with_medicines = 0
    
    # Shuffle medicines to get variety
    import random
    medicines_list = COMMON_MEDICINES.copy()
    
    for pharmacy in pharmacies:
        pharmacy_id = str(pharmacy['_id'])
        pharmacy_name = pharmacy.get('name', 'Unknown Pharmacy')
        
        # Check how many medicines this pharmacy already has
        existing_count = db.medicals.count_documents({"pharmacy_id": pharmacy_id})
        
        if existing_count >= medicines_per_pharmacy:
            print(f"✓ '{pharmacy_name}' already has {existing_count} medicines (skipping)")
            continue
        
        # Randomly select medicines for this pharmacy (with some variation)
        random.shuffle(medicines_list)
        medicines_to_add = medicines_list[:medicines_per_pharmacy]
        
        added_for_pharmacy = 0
        skipped_for_pharmacy = 0
        
        for med in medicines_to_add:
            med_name = med['name']
            
            # Check if this medicine already exists for this pharmacy
            existing_med = db.medicals.find_one({
                "pharmacy_id": pharmacy_id,
                "drug_name": med_name
            })
            
            if existing_med:
                skipped_for_pharmacy += 1
                continue
            
            # Generate random price and stock within range
            price = round(random.uniform(*med['price_range']), 2)
            stock = random.randint(*med['stock_range'])
            
            # Get pharmacy location
            lat = pharmacy.get('lat')
            lon = pharmacy.get('lon')
            
            # Add medicine
            medical_id = db.add_medical_stock(
                pharmacy_id=pharmacy_id,
                drug_name=med_name,
                price=price,
                stock=stock,
                lat=lat,
                lon=lon
            )
            
            if medical_id:
                added_for_pharmacy += 1
                total_added += 1
        
        if added_for_pharmacy > 0:
            pharmacies_with_medicines += 1
            print(f"✓ '{pharmacy_name}': Added {added_for_pharmacy} medicines, skipped {skipped_for_pharmacy}")
        else:
            print(f"  '{pharmacy_name}': All medicines already exist")
    
    print("\n" + "=" * 60)
    print(f"📊 Summary:")
    print(f"   Total medicines added: {total_added}")
    print(f"   Pharmacies updated: {pharmacies_with_medicines}")
    return total_added


def main():
    """Main function to populate pharmacy data."""
    print("🌱 Starting Pharmacy Data Population...")
    print("=" * 60)
    
    # Initialize DB
    db = DB()
    
    if not db.connected:
        print("✗ Cannot connect to MongoDB. Please ensure MongoDB is running.")
        return
    
    # Step 1: Create pharmacy staff for all pharmacies
    print("\n📋 Step 1: Creating Pharmacy Staff Users")
    print("=" * 60)
    created_staff = create_pharmacy_staff_for_all_pharmacies(db)
    
    # Step 2: Add medicines to all pharmacies
    print("\n📋 Step 2: Adding Medicines to Pharmacies")
    print("=" * 60)
    medicines_added = add_medicines_to_all_pharmacies(db, medicines_per_pharmacy=25)
    
    # Summary
    print("\n" + "=" * 60)
    print("✅ Population Complete!")
    print("=" * 60)
    print(f"✓ Pharmacy staff users created: {created_staff}")
    print(f"✓ Medicines added: {medicines_added}")
    print("\n📝 Default pharmacy staff password: pharmacy123")
    print("   (Users should change this password in production)")
    print("\n💡 You can now:")
    print("   - Login to pharmacy dashboard with any pharmacy staff credentials")
    print("   - Search for medicines and see results from multiple pharmacies")


if __name__ == '__main__':
    main()

