"""
Script to add random operating hours to existing pharmacies in MongoDB.
This script will:
1. Find all pharmacies without open_time/close_time
2. Assign random operating hours (typically 8 AM - 10 PM, with some variation)
3. Update MongoDB with the new hours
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


def generate_random_hours():
    """Generate random but realistic pharmacy operating hours.
    
    Most pharmacies open in the morning (AM) and close in the evening (PM).
    Common patterns (most common first):
    - 9 AM - 9 PM (12 hours) - Most common (30%)
    - 9 AM - 10 PM (13 hours) - Very common (25%)
    - 8 AM - 9 PM (13 hours) - Common (15%)
    - 9 AM - 11 PM (14 hours) - Less common (10%)
    - 8 AM - 10 PM (14 hours) - Less common (10%)
    - 7 AM - 9 PM (14 hours) - Rare (5%)
    - 10 AM - 10 PM (12 hours) - Rare (5%)
    """
    # Opening times - mostly 9 AM, some 8 AM, rarely 7 AM or 10 AM
    open_hour = random.choice([
        9, 9, 9, 9, 9, 9, 9, 9,  # 9 AM - 80% (most common)
        8, 8, 8,  # 8 AM - 15%
        7,  # 7 AM - 2.5%
        10  # 10 AM - 2.5%
    ])
    open_minute = random.choice([0, 0, 0, 0, 30])  # Usually on the hour, sometimes :30
    
    # Closing times - mostly 9 PM or 10 PM (evening/dinner time)
    # Probability distribution: 9 PM (40%), 10 PM (35%), 11 PM (15%), 8 PM (10%)
    close_hour = random.choice([
        21, 21, 21, 21,  # 9 PM (10 PM) - 40% - most common
        22, 22, 22, 22, 22, 22, 22,  # 10 PM - 35% - very common
        23, 23, 23,  # 11 PM - 15% - less common
        20, 20  # 8 PM - 10% - rare (early closing)
    ])
    close_minute = random.choice([0, 0, 0, 0, 30])  # Usually on the hour, sometimes :30
    
    # Ensure logical consistency: closing time should be after opening time
    # If somehow close_hour is before or equal to open_hour, adjust it
    if close_hour <= open_hour:
        # Add 12 hours to ensure it's in the PM
        close_hour = open_hour + 12
        if close_hour >= 24:
            close_hour = 22  # Default to 10 PM if calculation goes past midnight
    
    # Special case: If opening is very late (10 AM), ensure closing is at least 9 PM
    if open_hour >= 10 and close_hour < 21:
        close_hour = random.choice([21, 22])  # 9 PM or 10 PM
    
    # Format as HH:MM
    open_time = f"{open_hour:02d}:{open_minute:02d}"
    close_time = f"{close_hour:02d}:{close_minute:02d}"
    
    return open_time, close_time


def main():
    """Add random operating hours to all pharmacies."""
    print("=" * 60)
    print("Adding Operating Hours to Pharmacies")
    print("=" * 60)
    
    # Initialize database
    db = DB()
    if not db.connected:
        print("✗ ERROR: Cannot connect to MongoDB")
        print("Make sure MongoDB is running on localhost:27017")
        return
    
    # Find all pharmacies
    pharmacies = list(db.pharmacies.find({}))
    total_pharmacies = len(pharmacies)
    
    print(f"\n📊 Found {total_pharmacies} pharmacies in database")
    
    # Count how many need hours
    needs_hours = []
    has_hours = []
    
    for ph in pharmacies:
        ph_id = str(ph['_id'])
        open_time = ph.get('open_time')
        close_time = ph.get('close_time')
        
        if not open_time or not close_time:
            needs_hours.append(ph)
        else:
            has_hours.append(ph)
    
    print(f"✓ {len(has_hours)} pharmacies already have operating hours")
    print(f"📝 {len(needs_hours)} pharmacies need operating hours")
    
    if len(needs_hours) == 0:
        print("\n✅ All pharmacies already have operating hours!")
        return
    
    # Add hours to pharmacies that need them
    print(f"\n🔄 Adding random operating hours...")
    updated_count = 0
    error_count = 0
    
    for ph in needs_hours:
        ph_id = str(ph['_id'])
        ph_name = ph.get('name', 'Unknown')
        
        try:
            open_time, close_time = generate_random_hours()
            
            # Update pharmacy
            result = db.pharmacies.update_one(
                {'_id': ObjectId(ph_id)},
                {'$set': {'open_time': open_time, 'close_time': close_time}}
            )
            
            if result.modified_count > 0:
                updated_count += 1
                print(f"  ✓ {ph_name}: {open_time} - {close_time}")
            else:
                error_count += 1
                print(f"  ✗ Failed to update {ph_name}")
                
        except Exception as e:
            error_count += 1
            print(f"  ✗ Error updating {ph_name}: {e}")
    
    # Summary
    print("\n" + "=" * 60)
    print("Summary")
    print("=" * 60)
    print(f"✅ Successfully updated: {updated_count} pharmacies")
    if error_count > 0:
        print(f"✗ Errors: {error_count} pharmacies")
    print(f"📊 Total pharmacies: {total_pharmacies}")
    print("=" * 60)
    print("\n✅ Done! Operating hours have been added to all pharmacies.")


if __name__ == '__main__':
    main()

