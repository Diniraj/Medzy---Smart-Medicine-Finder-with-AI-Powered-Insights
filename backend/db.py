from pymongo import MongoClient
from typing import List, Dict, Optional
import os
from bson import ObjectId
import bcrypt
import secrets
import re
from datetime import datetime


class DB:
    def __init__(self, connection_string: str = None, db_name: str = 'medicine_locator'):
        if connection_string is None:
            # Default to local MongoDB
            connection_string = os.getenv('MONGODB_URI', 'mongodb://localhost:27017/')
        
        self.connected = False
        try:
            self.client = MongoClient(connection_string, serverSelectionTimeoutMS=5000)
            # Test connection
            self.client.server_info()
            self.connected = True
            print(f"✓ Connected to MongoDB successfully")
            print(f"✓ Database: {db_name}")
        except Exception as e:
            print(f"✗ ERROR: Could not connect to MongoDB: {e}")
            print("✗ Make sure MongoDB is running on localhost:27017")
            print("✗ Or set MONGODB_URI environment variable")
            # Still create client to avoid errors, but mark as not connected
            self.client = MongoClient(connection_string, serverSelectionTimeoutMS=5000)
            self.connected = False
        
        self.db = self.client[db_name]
        self.pharmacies = self.db.pharmacies
        self.medicals = self.db.medicals
        self.users = self.db.users
        self.impact_daily = self.db.impact_daily
        self.ai_audit = self.db.ai_audit
        self.eta_cache = self.db.eta_cache
        
        if self.connected:
            self._ensure_indexes()
            self._ensure_admin_user()
            print(f"✓ Collections initialized: pharmacies, medicals, users, impact_daily, ai_audit, eta_cache")

    def _ensure_indexes(self):
        """Create indexes for efficient geospatial queries."""
        if not self.connected:
            return
        try:
            # Create geospatial index for location-based queries
            self.pharmacies.create_index([("location", "2dsphere")])
            self.medicals.create_index([("location", "2dsphere")])
            # Create indexes for common queries
            self.pharmacies.create_index("name")
            self.medicals.create_index("drug_name")
            self.medicals.create_index("pharmacy_id")
            self.medicals.create_index([("pharmacy_id", 1), ("drug_name", 1)])
            self.users.create_index("username", unique=True)
            # New collections indexes
            self.impact_daily.create_index("date", unique=True)
            self.ai_audit.create_index("timestamp")
            self.ai_audit.create_index("query_id")
            self.eta_cache.create_index([("origin_grid", 1), ("dest_id", 1), ("mode", 1)])
            print("✓ Indexes created successfully")
        except Exception as e:
            print(f"✗ Error creating indexes: {e}")
    
    def _ensure_admin_user(self):
        """Create default admin user if it doesn't exist."""
        if not self.connected:
            return
        try:
            admin = self.users.find_one({"username": "admin"})
            if not admin:
                # Default password: admin123 (should be changed in production)
                password_hash = bcrypt.hashpw("admin123".encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
                self.users.insert_one({
                    "username": "admin",
                    "password_hash": password_hash,
                    "role": "admin",
                    "email": "admin@medicinelocator.com",
                    "created_at": datetime.now()
                })
                print("✓ Default admin user created: username='admin', password='admin123'")
            else:
                print("✓ Admin user already exists")
        except Exception as e:
            print(f"✗ Error ensuring admin user: {e}")

    def add_pharmacy(self, name: str, lat: float, lon: float, address: str = '', phone: str = '', 
                     open_time: str = '09:00', close_time: str = '21:00') -> str:
        """Add a pharmacy with location data and operating hours.
        
        Args:
            name: Pharmacy name
            lat: Latitude
            lon: Longitude
            address: Pharmacy address
            phone: Phone number
            open_time: Opening time in HH:MM format (default: '09:00')
            close_time: Closing time in HH:MM format (default: '21:00')
        """
        if not self.connected:
            print("ERROR: Cannot add pharmacy - MongoDB not connected")
            return None
        
        doc = {
            'name': name,
            'location': {
                'type': 'Point',
                'coordinates': [lon, lat]  # MongoDB uses [longitude, latitude]
            },
            'lat': lat,
            'lon': lon,
            'address': address,
            'phone': phone,
            'open_time': open_time,
            'close_time': close_time
        }
        try:
            result = self.pharmacies.insert_one(doc)
            print(f"✓ Added pharmacy: {name} (ID: {result.inserted_id}) - Open: {open_time} to {close_time}")
            return str(result.inserted_id)
        except Exception as e:
            print(f"✗ Error adding pharmacy: {e}")
            return None

    def add_medical_stock(self, pharmacy_id: str, drug_name: str, price: float, stock: int, 
                         lat: float = None, lon: float = None) -> str:
        """Add medical stock entry with location."""
        if not self.connected:
            print("ERROR: Cannot add medical stock - MongoDB not connected")
            return None
        
        doc = {
            'pharmacy_id': pharmacy_id,
            'drug_name': drug_name,
            'price': price,
            'stock': stock,
            'lat': lat,
            'lon': lon
        }
        # Add location if provided
        if lat is not None and lon is not None:
            doc['location'] = {
                'type': 'Point',
                'coordinates': [lon, lat]
            }
        try:
            result = self.medicals.insert_one(doc)
            print(f"✓ Added medicine: {drug_name} to pharmacy {pharmacy_id} (ID: {result.inserted_id})")
            return str(result.inserted_id)
        except Exception as e:
            print(f"✗ Error adding medical stock: {e}")
            return None

    def find_pharmacies_with_medicines(self, medicines: List[str], lat: float, lon: float, 
                                       radius_m: int = 5000, include_all: bool = False) -> List[Dict]:
        """Find pharmacies within radius that have the requested medicines.
        
        Supports partial/fuzzy matching - e.g., "dolo" will match "Dolo 650"
        
        Args:
            medicines: List of medicine names to search for
            lat: Latitude
            lon: Longitude
            radius_m: Search radius in meters
            include_all: If True, include all pharmacies in radius even if they don't have the medicine
        """
        # Convert radius from meters to radians (approximate)
        radius_rad = radius_m / 6378100  # Earth radius in meters
        
        # Geospatial query for pharmacies within radius
        query = {
            'location': {
                '$geoWithin': {
                    '$centerSphere': [[lon, lat], radius_rad]
                }
            }
        }
        
        pharmacies = list(self.pharmacies.find(query))
        
        results = []
        for ph in pharmacies:
            ph_id = str(ph['_id'])
            ph_dict = {
                'id': ph_id,
                'name': ph.get('name', 'Unknown'),
                'lat': ph.get('lat'),
                'lon': ph.get('lon'),
                'address': ph.get('address', ''),
                'phone': ph.get('phone', ''),
                'open_time': ph.get('open_time', '09:00'),
                'close_time': ph.get('close_time', '21:00'),
                'inventory': [],
                'has_medicine': False  # Flag to indicate if pharmacy has the requested medicine
            }
            
            # Find matching medicines for this pharmacy using partial/fuzzy matching
            if medicines:
                # Build regex patterns for case-insensitive partial matching
                # e.g., "dolo" will match "Dolo 650", "DOLO", "dolo-650", etc.
                regex_patterns = []
                for med in medicines:
                    # Escape special regex characters and create case-insensitive pattern
                    # This allows partial matching: "dolo" matches "Dolo 650"
                    escaped_med = re.escape(med.strip())
                    regex_patterns.append({'$regex': escaped_med, '$options': 'i'})
                
                # Use $or to match any of the medicine patterns
                medical_query = {
                    'pharmacy_id': ph_id,
                    '$or': [{'drug_name': pattern} for pattern in regex_patterns]
                }
                
                medicals = list(self.medicals.find(medical_query))
                ph_dict['inventory'] = [
                    {
                        'id': str(m['_id']),
                        'drug_name': m.get('drug_name'),
                        'price': m.get('price'),
                        'stock': m.get('stock')
                    }
                    for m in medicals
                ]
                
                ph_dict['has_medicine'] = len(ph_dict['inventory']) > 0
            
            # Include pharmacy if it has medicine OR if include_all is True
            if ph_dict['has_medicine'] or include_all:
                results.append(ph_dict)
        
        return results

    def get_all_pharmacies(self) -> List[Dict]:
        """Get all pharmacies."""
        pharmacies = list(self.pharmacies.find({}))
        return [
            {
                'id': str(p['_id']),
                'name': p.get('name'),
                'lat': p.get('lat'),
                'lon': p.get('lon'),
                'address': p.get('address', ''),
                'phone': p.get('phone', ''),
                'open_time': p.get('open_time', '09:00'),
                'close_time': p.get('close_time', '21:00')
            }
            for p in pharmacies
        ]

    def get_pharmacy_by_id(self, pharmacy_id: str) -> Optional[Dict]:
        """Get a pharmacy by ID."""
        try:
            ph = self.pharmacies.find_one({'_id': ObjectId(pharmacy_id)})
            if ph:
                return {
                    'id': str(ph['_id']),
                    'name': ph.get('name'),
                    'lat': ph.get('lat'),
                    'lon': ph.get('lon'),
                    'address': ph.get('address', ''),
                    'phone': ph.get('phone', ''),
                    'open_time': ph.get('open_time', '09:00'),
                    'close_time': ph.get('close_time', '21:00')
                }
        except Exception:
            pass
        return None
    
    def update_pharmacy_hours(self, pharmacy_id: str, open_time: str, close_time: str) -> bool:
        """Update pharmacy operating hours."""
        if not self.connected:
            return False
        try:
            result = self.pharmacies.update_one(
                {'_id': ObjectId(pharmacy_id)},
                {'$set': {'open_time': open_time, 'close_time': close_time}}
            )
            return result.modified_count > 0
        except Exception as e:
            print(f"Error updating pharmacy hours: {e}")
            return False
    
    def authenticate_user(self, username: str, password: str) -> Optional[Dict]:
        """Authenticate a user and return user info if successful."""
        user = self.users.find_one({"username": username})
        if user:
            stored_hash = user.get("password_hash", "")
            # Check if it's old SHA256 hash (for migration) or new bcrypt hash
            if stored_hash.startswith("$2b$") or stored_hash.startswith("$2a$"):
                # bcrypt hash
                if bcrypt.checkpw(password.encode('utf-8'), stored_hash.encode('utf-8')):
                    return {
                        "id": str(user.get("_id")),
                        "username": user.get("username"),
                        "role": user.get("role"),
                        "email": user.get("email"),
                        "name": user.get("name", ""),
                        "phone": user.get("phone", "")
                    }
            else:
                # Legacy SHA256 - migrate to bcrypt on next login
                import hashlib
                old_hash = hashlib.sha256(password.encode()).hexdigest()
                if user.get("password_hash") == old_hash:
                    # Migrate to bcrypt
                    new_hash = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
                    self.users.update_one(
                        {"_id": user["_id"]},
                        {"$set": {"password_hash": new_hash}}
                    )
                    return {
                        "id": str(user.get("_id")),
                        "username": user.get("username"),
                        "role": user.get("role"),
                        "email": user.get("email"),
                        "name": user.get("name", ""),
                        "phone": user.get("phone", "")
                    }
        return None
    
    def pharmacy_exists(self, lat: float, lon: float, name: str = None, threshold_m: float = 50) -> bool:
        """Check if a pharmacy already exists near the given location."""
        radius_rad = threshold_m / 6378100
        query = {
            'location': {
                '$geoWithin': {
                    '$centerSphere': [[lon, lat], radius_rad]
                }
            }
        }
        if name:
            query['name'] = name
        return self.pharmacies.count_documents(query) > 0
    
    def add_pharmacy_from_search(self, pharmacy_data: Dict) -> Optional[str]:
        """Add a pharmacy from search results if it doesn't already exist."""
        lat = pharmacy_data.get('lat')
        lon = pharmacy_data.get('lon')
        name = pharmacy_data.get('name', 'Unknown Pharmacy')
        
        if not lat or not lon:
            return None
        
        # Check if pharmacy already exists
        if self.pharmacy_exists(lat, lon, name):
            return None
        
        address = pharmacy_data.get('display_name', pharmacy_data.get('address', ''))
        return self.add_pharmacy(name, lat, lon, address)
    
    def get_pharmacy_medicines(self, pharmacy_id: str) -> List[Dict]:
        """Get all medicines for a pharmacy."""
        medicines = list(self.medicals.find({"pharmacy_id": pharmacy_id}))
        return [
            {
                'id': str(m['_id']),
                'drug_name': m.get('drug_name'),
                'price': m.get('price'),
                'stock': m.get('stock')
            }
            for m in medicines
        ]
    
    def update_medical_stock(self, medical_id: str, price: float = None, stock: int = None):
        """Update medical stock."""
        update_data = {}
        if price is not None:
            update_data['price'] = price
        if stock is not None:
            update_data['stock'] = stock
        
        if update_data:
            self.medicals.update_one(
                {'_id': ObjectId(medical_id)},
                {'$set': update_data}
            )
    
    def delete_medical_stock(self, medical_id: str):
        """Delete a medical stock entry."""
        self.medicals.delete_one({'_id': ObjectId(medical_id)})
    
    def delete_pharmacy(self, pharmacy_id: str):
        """Delete a pharmacy and all its associated medicines."""
        # Delete all medicines associated with this pharmacy
        self.medicals.delete_many({'pharmacy_id': pharmacy_id})
        # Delete the pharmacy
        self.pharmacies.delete_one({'_id': ObjectId(pharmacy_id)})
    
    # User management methods
    def add_user(self, username: str, password: str, email: str = '', role: str = 'user', 
                 name: str = '', phone: str = '', pharmacy_id: str = '') -> str:
        """Add a new user."""
        if not self.connected:
            print("ERROR: Cannot add user - MongoDB not connected")
            return None
        
        # Use bcrypt for secure password hashing
        password_hash = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
        doc = {
            'username': username,
            'password_hash': password_hash,
            'email': email,
            'role': role,
            'name': name,
            'phone': phone,
            'created_at': datetime.now()
        }
        
        # Add pharmacy_id if provided and role is pharmacy
        if pharmacy_id and role == 'pharmacy':
            doc['pharmacy_id'] = pharmacy_id
        
        try:
            result = self.users.insert_one(doc)
            print(f"✓ Added user: {username} (ID: {result.inserted_id})")
            if pharmacy_id:
                print(f"  → Assigned to pharmacy: {pharmacy_id}")
            return str(result.inserted_id)
        except Exception as e:
            print(f"✗ Error adding user: {e}")
            return None
    
    def get_all_users(self) -> List[Dict]:
        """Get all users."""
        users = list(self.users.find({}, {'password_hash': 0}))  # Exclude password hash
        return [
            {
                'id': str(u['_id']),
                'username': u.get('username'),
                'email': u.get('email'),
                'role': u.get('role'),
                'name': u.get('name', ''),
                'phone': u.get('phone', '')
            }
            for u in users
        ]
    
    def get_user_by_id(self, user_id: str) -> Optional[Dict]:
        """Get a user by ID."""
        try:
            user = self.users.find_one({'_id': ObjectId(user_id)}, {'password_hash': 0})
            if user:
                return {
                    'id': str(user['_id']),
                    'username': user.get('username'),
                    'email': user.get('email'),
                    'role': user.get('role'),
                    'name': user.get('name', ''),
                    'phone': user.get('phone', '')
                }
        except Exception:
            pass
        return None
    
    def update_user(self, user_id: str, email: str = None, role: str = None, 
                   name: str = None, phone: str = None, password: str = None):
        """Update user information."""
        update_data = {}
        if email is not None:
            update_data['email'] = email
        if role is not None:
            update_data['role'] = role
        if name is not None:
            update_data['name'] = name
        if phone is not None:
            update_data['phone'] = phone
        if password is not None:
            update_data['password_hash'] = hashlib.sha256(password.encode()).hexdigest()
        
        if update_data:
            self.users.update_one(
                {'_id': ObjectId(user_id)},
                {'$set': update_data}
            )
    
    def delete_user(self, user_id: str):
        """Delete a user."""
        self.users.delete_one({'_id': ObjectId(user_id)})
    
    def get_all_medicines(self) -> List[Dict]:
        """Get all medicines across all pharmacies."""
        medicines = list(self.medicals.find({}))
        result = []
        for m in medicines:
            # Get pharmacy name
            pharmacy = self.pharmacies.find_one({'_id': ObjectId(m['pharmacy_id'])})
            result.append({
                'id': str(m['_id']),
                'drug_name': m.get('drug_name'),
                'price': m.get('price'),
                'stock': m.get('stock'),
                'pharmacy_id': m.get('pharmacy_id'),
                'pharmacy_name': pharmacy.get('name') if pharmacy else 'Unknown'
            })
        return result
