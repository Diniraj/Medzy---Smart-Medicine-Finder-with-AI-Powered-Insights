"""
Script to create a pharmacy staff user and assign them to a pharmacy.
This is a helper script for setting up test pharmacy staff accounts.
"""
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from backend.db import DB


def create_pharmacy_staff(username: str, password: str, pharmacy_name: str = None, pharmacy_id: str = None):
    """
    Create a pharmacy staff user and optionally assign them to a pharmacy.
    
    Args:
        username: Username for the pharmacy staff
        password: Password for the pharmacy staff
        pharmacy_name: Name of the pharmacy to assign (optional, will find first match)
        pharmacy_id: ID of the pharmacy to assign (optional, takes precedence over pharmacy_name)
    """
    db = DB()
    
    if not db.connected:
        print("✗ Cannot connect to MongoDB. Please ensure MongoDB is running.")
        return None
    
    # Check if user already exists
    existing_user = db.users.find_one({"username": username})
    if existing_user:
        print(f"✗ User '{username}' already exists!")
        return None
    
    # Get pharmacy_id if pharmacy_name is provided
    if not pharmacy_id and pharmacy_name:
        pharmacy = db.pharmacies.find_one({"name": {"$regex": pharmacy_name, "$options": "i"}})
        if pharmacy:
            pharmacy_id = str(pharmacy['_id'])
            print(f"✓ Found pharmacy: {pharmacy.get('name')} (ID: {pharmacy_id})")
        else:
            print(f"✗ Pharmacy '{pharmacy_name}' not found!")
            print("Available pharmacies:")
            for ph in db.pharmacies.find({}, {"name": 1, "_id": 1}).limit(10):
                print(f"  - {ph.get('name')} (ID: {str(ph['_id'])})")
            return None
    
    # Create user
    user_id = db.add_user(
        username=username,
        password=password,
        email=f"{username}@pharmacy.com",
        role='pharmacy',
        name=username,
        phone=''
    )
    
    if not user_id:
        print(f"✗ Failed to create user '{username}'")
        return None
    
    print(f"✓ Created user: {username} (ID: {user_id})")
    
    # Assign pharmacy if pharmacy_id is provided
    if pharmacy_id:
        from bson import ObjectId
        try:
            # Verify pharmacy exists
            pharmacy = db.pharmacies.find_one({'_id': ObjectId(pharmacy_id)})
            if not pharmacy:
                print(f"✗ Pharmacy ID '{pharmacy_id}' not found!")
                return user_id
            
            # Update user with pharmacy_id
            db.users.update_one(
                {"_id": ObjectId(user_id)},
                {"$set": {"pharmacy_id": pharmacy_id}}
            )
            print(f"✓ Assigned pharmacy: {pharmacy.get('name')} (ID: {pharmacy_id})")
        except Exception as e:
            print(f"✗ Error assigning pharmacy: {e}")
    
    print(f"\n✅ Pharmacy staff user created successfully!")
    print(f"   Username: {username}")
    print(f"   Password: {password}")
    print(f"   Role: pharmacy")
    if pharmacy_id:
        print(f"   Pharmacy ID: {pharmacy_id}")
    
    return user_id


def list_pharmacies():
    """List all pharmacies in the database."""
    db = DB()
    
    if not db.connected:
        print("✗ Cannot connect to MongoDB.")
        return
    
    pharmacies = list(db.pharmacies.find({}, {"name": 1, "address": 1, "_id": 1}))
    
    if not pharmacies:
        print("✗ No pharmacies found in database.")
        print("   Please create pharmacies first using the admin panel.")
        return
    
    print(f"\n📋 Available Pharmacies ({len(pharmacies)}):")
    print("=" * 60)
    for ph in pharmacies:
        print(f"ID: {str(ph['_id'])}")
        print(f"Name: {ph.get('name', 'N/A')}")
        print(f"Address: {ph.get('address', 'N/A')}")
        print("-" * 60)


if __name__ == '__main__':
    import argparse
    
    parser = argparse.ArgumentParser(description='Create pharmacy staff user')
    parser.add_argument('username', help='Username for pharmacy staff')
    parser.add_argument('password', help='Password for pharmacy staff')
    parser.add_argument('--pharmacy-id', help='Pharmacy ID to assign')
    parser.add_argument('--pharmacy-name', help='Pharmacy name to assign (will find first match)')
    parser.add_argument('--list-pharmacies', action='store_true', help='List all available pharmacies')
    
    args = parser.parse_args()
    
    if args.list_pharmacies:
        list_pharmacies()
    else:
        create_pharmacy_staff(
            username=args.username,
            password=args.password,
            pharmacy_name=args.pharmacy_name,
            pharmacy_id=args.pharmacy_id
        )

