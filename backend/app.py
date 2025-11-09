from fastapi import FastAPI, UploadFile, File, Form, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, Response
from pydantic import BaseModel, EmailStr, validator
from typing import List, Optional, Dict
import os
from pathlib import Path
from dotenv import load_dotenv
import logging

# Suppress TensorFlow oneDNN warnings
os.environ['TF_ENABLE_ONEDNN_OPTS'] = '0'

# Suppress Prophet plotly import warnings
logging.getLogger('prophet.plot').setLevel(logging.ERROR)

# Load environment variables
load_dotenv()

from .ocr import ocr_extract_text, extract_medicine_from_image, extract_medicine_from_text
from .nlp import extract_drug_entities
from .rxnorm import normalize_name, get_substitutes, get_best_substitute
import re
from .geosearch import search_pharmacies
from .osrm_client import get_route, get_local_eta, get_dual_eta
from .db import DB
from bson import ObjectId
from .recommender import rank_pharmacies
from .dijkstra import find_shortest_path_between_pharmacies
from .auth import create_session, verify_session, require_admin, require_pharmacy_staff
from .explainability import calculate_shap_values
from .fairness_safety import calculate_fairness_score, check_drug_interactions, get_market_average_price
from .forecast import forecast_price, forecast_availability
from .collaboration_ai import predict_restock_needs, find_peer_suppliers, suggest_restock_transfer
from .gov_api import verify_price, check_price_against_mrp, search_government_database
from .impact_meter import update_impact, get_today_impact, get_impact_timeseries
from .automation import generate_stock_report, generate_fairness_report, generate_forecast_report
from .drift_monitor import check_model_drift, check_data_drift, get_ai_health
from .multilingual import get_translation, get_all_translations
from .chatbot import get_medicine_info, chat_with_ai
from .utils.pharmacy_hours import is_pharmacy_open, format_operating_hours

app = FastAPI(title="Smart Medicine Locator")

# CORS configuration - in production, specify exact origins
import os
allowed_origins = os.getenv("ALLOWED_ORIGINS", "*").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins if "*" not in allowed_origins else ["*"],
    allow_methods=["*"],
    allow_headers=["*"],
    allow_credentials=True,
)

# Initialize MongoDB connection
db = DB()


class RecommendRequest(BaseModel):
    medicines: List[str]
    lat: float
    lon: float
    radius_m: int = 5000
    
    @validator('medicines')
    def validate_medicines(cls, v):
        if not v or len(v) == 0:
            raise ValueError('At least one medicine is required')
        return v
    
    @validator('lat')
    def validate_lat(cls, v):
        if not -90 <= v <= 90:
            raise ValueError('Latitude must be between -90 and 90')
        return v
    
    @validator('lon')
    def validate_lon(cls, v):
        if not -180 <= v <= 180:
            raise ValueError('Longitude must be between -180 and 180')
        return v


class RouteRequest(BaseModel):
    start_lat: float
    start_lon: float
    end_lat: float
    end_lon: float


class LoginRequest(BaseModel):
    username: str
    password: str


class FindPharmaciesRequest(BaseModel):
    lat: float
    lon: float
    radius_m: int = 5000
    limit: int = 20


class AddMedicineRequest(BaseModel):
    pharmacy_id: str
    drug_name: str
    price: float
    stock: int


class UpdateMedicineRequest(BaseModel):
    medical_id: str
    price: Optional[float] = None
    stock: Optional[int] = None


class UpdatePriceRequest(BaseModel):
    medical_id: str
    new_price: float


class AddUserRequest(BaseModel):
    username: str
    password: str
    email: str = ''
    role: str = 'user'
    name: str = ''
    phone: str = ''
    pharmacy_id: str = ''
    
    @validator('password')
    def validate_password(cls, v):
        if len(v) < 6:
            raise ValueError('Password must be at least 6 characters long')
        return v
    
    @validator('username')
    def validate_username(cls, v):
        if len(v) < 3:
            raise ValueError('Username must be at least 3 characters long')
        return v


class UpdateUserRequest(BaseModel):
    user_id: str
    email: Optional[str] = None
    role: Optional[str] = None
    name: Optional[str] = None
    phone: Optional[str] = None
    password: Optional[str] = None


class AddPharmacyRequest(BaseModel):
    name: str
    lat: float
    lon: float
    address: str = ''
    phone: str = ''
    open_time: str = '09:00'
    close_time: str = '21:00'


# Serve static files
# Calculate frontend path correctly
backend_dir = Path(__file__).parent  # backend/
project_root = backend_dir.parent    # project root (AI/)
frontend_path = project_root / 'frontend'  # frontend/

logging.info(f"Frontend path: {frontend_path.absolute()}, exists: {frontend_path.exists()}")

# IMPORTANT: Favicon routes MUST be defined BEFORE static mount
# FastAPI processes routes in order, and mounted routes can override specific routes

# Serve favicon and related files - MUST be before static mount and root route
@app.get("/favicon.ico")
async def favicon():
    """Serve favicon.ico"""
    favicon_path = frontend_path / 'favicon.ico'
    if favicon_path.exists():
        return FileResponse(
            path=str(favicon_path),
            media_type='image/x-icon',
            headers={
                "Cache-Control": "public, max-age=31536000",
                "Content-Type": "image/x-icon"
            }
        )
    logging.warning(f"Favicon not found at {favicon_path}")
    return Response(status_code=204)

if frontend_path.exists():
    # Mount static files with cache-busting headers
    from fastapi.responses import FileResponse
    from fastapi import Request
    
    @app.get("/static/{file_path:path}")
    async def serve_static(file_path: str, request: Request):
        """Serve static files with cache-busting"""
        file_full_path = frontend_path / file_path
        if file_full_path.exists() and file_full_path.is_file():
            # Remove version query param for file lookup
            clean_path = file_path.split('?')[0]
            file_full_path = frontend_path / clean_path
            if file_full_path.exists():
                response = FileResponse(file_full_path)
                # Add cache control headers
                response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
                response.headers["Pragma"] = "no-cache"
                response.headers["Expires"] = "0"
                return response
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="File not found")

@app.get("/apple-touch-icon.png")
async def apple_touch_icon():
    """Serve apple-touch-icon.png"""
    icon_path = frontend_path / 'apple-touch-icon.png'
    if icon_path.exists():
        return FileResponse(
            path=str(icon_path),
            media_type='image/png',
            headers={"Cache-Control": "public, max-age=31536000"}
        )
    return Response(status_code=404)

@app.get("/favicon-16x16.png")
async def favicon_16x16():
    """Serve favicon 16x16"""
    icon_path = frontend_path / 'favicon-16x16.png'
    if icon_path.exists():
        return FileResponse(
            path=str(icon_path),
            media_type='image/png',
            headers={"Cache-Control": "public, max-age=31536000"}
        )
    return Response(status_code=404)

@app.get("/favicon-32x32.png")
async def favicon_32x32():
    """Serve favicon 32x32"""
    icon_path = frontend_path / 'favicon-32x32.png'
    if icon_path.exists():
        return FileResponse(
            path=str(icon_path),
            media_type='image/png',
            headers={"Cache-Control": "public, max-age=31536000"}
        )
    return Response(status_code=404)

@app.get("/android-chrome-192x192.png")
async def android_chrome_192x192():
    """Serve Android Chrome icon 192x192"""
    icon_path = frontend_path / 'android-chrome-192x192.png'
    if icon_path.exists():
        return FileResponse(
            path=str(icon_path),
            media_type='image/png',
            headers={"Cache-Control": "public, max-age=31536000"}
        )
    return Response(status_code=404)

@app.get("/android-chrome-512x512.png")
async def android_chrome_512x512():
    """Serve Android Chrome icon 512x512"""
    icon_path = frontend_path / 'android-chrome-512x512.png'
    if icon_path.exists():
        return FileResponse(
            path=str(icon_path),
            media_type='image/png',
            headers={"Cache-Control": "public, max-age=31536000"}
        )
    return Response(status_code=404)

@app.get("/site.webmanifest")
async def site_webmanifest():
    """Serve site.webmanifest"""
    manifest_path = frontend_path / 'site.webmanifest'
    if manifest_path.exists():
        return FileResponse(
            path=str(manifest_path),
            media_type='application/manifest+json',
            headers={"Cache-Control": "public, max-age=86400"}
        )
    return Response(status_code=404)

# Test endpoint to verify favicon files exist
@app.get("/test-favicon")
async def test_favicon():
    """Test endpoint to check if favicon files exist"""
    files = {
        'favicon.ico': (frontend_path / 'favicon.ico').exists(),
        'favicon-16x16.png': (frontend_path / 'favicon-16x16.png').exists(),
        'favicon-32x32.png': (frontend_path / 'favicon-32x32.png').exists(),
        'apple-touch-icon.png': (frontend_path / 'apple-touch-icon.png').exists(),
        'android-chrome-192x192.png': (frontend_path / 'android-chrome-192x192.png').exists(),
        'android-chrome-512x512.png': (frontend_path / 'android-chrome-512x512.png').exists(),
        'site.webmanifest': (frontend_path / 'site.webmanifest').exists(),
    }
    return {
        'frontend_path': str(frontend_path.absolute()),
        'files_exist': files,
        'all_exist': all(files.values())
    }

@app.get("/")
async def read_root():
    """Serve the main HTML file."""
    html_path = frontend_path / 'index.html'
    if html_path.exists():
        return FileResponse(str(html_path))
    return {"message": "Frontend not found. Please check frontend/index.html"}


@app.get("/admin")
async def admin_panel():
    """Serve the admin panel HTML file."""
    admin_path = frontend_path / 'admin.html'
    if admin_path.exists():
        return FileResponse(str(admin_path))
    return {"message": "Admin panel not found"}


@app.get("/dashboard")
async def pharmacy_dashboard():
    """Serve the pharmacy staff dashboard HTML file."""
    dashboard_path = frontend_path / 'dashboard.html'
    if dashboard_path.exists():
        return FileResponse(str(dashboard_path))
    return {"message": "Dashboard not found"}


@app.post('/ocr_extract')
async def ocr_extract(file: UploadFile = File(...)):
    """
    Extract text and medicine information from prescription image.
    Returns structured data with drug, strength, form, quantity, frequency, confidence, source.
    Now supports multiple medicines extraction.
    """
    try:
        content = await file.read()
        
        if not content or len(content) == 0:
            return {
                'error': 'Empty file uploaded',
                'text': '',
                'medicine': {},
                'medicines': [],
                'count': 0
            }
        
        # Use enhanced OCR extraction that returns structured medicine data
        try:
            result = extract_medicine_from_image(content)
            # Ensure result is a dict
            if not isinstance(result, dict):
                result = {}
        except Exception as e:
            logging.error(f"Failed to extract medicine from image: {e}", exc_info=True)
            result = {'error': f'OCR extraction failed: {str(e)}'}
        
        # Also include raw text for backward compatibility (try to get it safely)
        raw_text = ""
        try:
            raw_text = ocr_extract_text(content)
        except Exception as e:
            logging.warning(f"Failed to extract raw text: {e}")
            raw_text = result.get('extracted_text', '') if isinstance(result, dict) else ''
        
        # Extract all medicines if available
        medicines = []
        if isinstance(result, dict):
            if result.get('medicines') and isinstance(result.get('medicines'), list):
                medicines = result['medicines']
            elif result.get('drug'):
                # Single medicine format (backward compatibility)
                medicines = [result]
        
        # Ensure extracted_text is always present
        if isinstance(result, dict):
            extracted_text = result.get('extracted_text', '') or raw_text or ''
        else:
            extracted_text = raw_text or ''
        
        # Check if we have an error in result
        if isinstance(result, dict) and result.get('error'):
            return {
                'error': result.get('error'),
                'text': extracted_text,
                'medicine': result if isinstance(result, dict) else {},
                'medicines': medicines,
                'count': len(medicines)
            }
        
        # Return successful result
        return {
            'text': extracted_text,  # Extracted text
            'medicine': result if isinstance(result, dict) else {},  # Primary medicine (backward compatible)
            'medicines': medicines,  # All medicines found
            'count': len(medicines)  # Number of medicines
        }
    except Exception as e:
        import logging
        logging.error(f"OCR extraction error: {str(e)}", exc_info=True)
        return {
            'error': f'OCR processing failed: {str(e)}',
            'text': '',
            'medicine': {},
            'medicines': [],
            'count': 0
        }


@app.post('/nlp_extract')
async def nlp_extract(text: str = Form(...)):
    """
    Extract medicine entities from text using NLP.
    Also uses enhanced OCR text cleaning and medicine extraction.
    """
    # Use enhanced medicine extraction
    medicine_data = extract_medicine_from_text(text)
    
    # Also get NLP entities for backward compatibility
    ents = extract_drug_entities(text)
    
    return {
        'entities': ents,  # NLP entities (backward compatible)
        'medicine': medicine_data  # Structured medicine data
    }


@app.get('/normalize')
def normalize(name: str):
    return normalize_name(name)


@app.get('/substitutes')
def substitutes(name: str):
    return get_substitutes(name)


@app.get('/search_pharmacies')
def search(lat: float, lon: float, radius_m: int = 5000):
    places = search_pharmacies(lat, lon, radius_m)
    return {'places': places}


@app.get('/geolocation')
def get_geolocation():
    """Endpoint to get user's geolocation (client-side will call browser API)."""
    return {'message': 'Use browser geolocation API on client side'}


@app.post('/recommend')
def recommend(req: RecommendRequest):
    """Get pharmacy recommendations based on medicine search.
    
    Supports partial matching - e.g., searching "dolo" will find "Dolo 650"
    """
    try:
        # 1) Normalize medicines and collect both original and normalized names
        search_terms = []  # Will include both original and normalized for better matching
        normalized = []
        
        for m in req.medicines:
            original = m.strip()
            search_terms.append(original)  # Always include original for partial matching
            
            try:
                n = normalize_name(original)
                normalized_name = n.get('name') or original
                normalized.append(normalized_name)
                
                # If normalized name is different, add it to search terms too
                if normalized_name.lower() != original.lower():
                    search_terms.append(normalized_name)
            except Exception as e:
                # If normalization fails, use original name
                normalized.append(original)
        
        # Remove duplicates while preserving order
        seen = set()
        unique_search_terms = []
        for term in search_terms:
            term_lower = term.lower()
            if term_lower not in seen:
                seen.add(term_lower)
                unique_search_terms.append(term)
        
        # 2) Get candidate pharmacies from MongoDB using partial matching
        candidates = db.find_pharmacies_with_medicines(unique_search_terms, req.lat, req.lon, req.radius_m)
        
        if not candidates:
            return {
                'results': [],
                'normalized': normalized,
                'message': 'No pharmacies found with the requested medicines in the specified radius'
            }
        
        # 3) For each candidate, compute route/distance via OSRM and attach price/stock
        enriched = []
        for c in candidates:
            if c.get('lat') is not None and c.get('lon') is not None:
                try:
                    route = get_route(req.lat, req.lon, c['lat'], c['lon'])
                    c['distance_m'] = route.get('distance_m')
                    c['duration_s'] = route.get('duration_s')
                except Exception:
                    # If route calculation fails, calculate straight-line distance
                    from .dijkstra import haversine_distance
                    c['distance_m'] = haversine_distance(req.lat, req.lon, c['lat'], c['lon'])
                    c['duration_s'] = None
            else:
                c['distance_m'] = None
                c['duration_s'] = None
            enriched.append(c)
        
        # 4) Rank
        ranked = rank_pharmacies(enriched)
        return {'results': ranked, 'normalized': normalized}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing recommendation: {str(e)}")


@app.post('/route/dijkstra')
def dijkstra_route(req: RouteRequest):
    """Calculate shortest path using Dijkstra's algorithm."""
    # Get all pharmacies to build graph
    pharmacies = db.get_all_pharmacies()
    
    if not pharmacies:
        return {'error': 'No pharmacies found in database'}
    
    # Find shortest path
    result = find_shortest_path_between_pharmacies(
        pharmacies,
        req.start_lat,
        req.start_lon,
        req.end_lat,
        req.end_lon
    )
    
    return result


@app.get('/pharmacies')
def get_pharmacies():
    """Get all pharmacies."""
    pharmacies = db.get_all_pharmacies()
    return {'pharmacies': pharmacies}

@app.get('/db/status')
def db_status():
    """Check database status and data counts"""
    try:
        pharmacy_count = db.pharmacies.count_documents({})
        medical_count = db.medicals.count_documents({})
        user_count = db.users.count_documents({})
        
        # Sample pharmacies with location
        sample_pharmacy = db.pharmacies.find_one({'location': {'$exists': True}})
        has_location_data = sample_pharmacy is not None
        
        return {
            'connected': db.connected,
            'database': db.db.name,
            'counts': {
                'pharmacies': pharmacy_count,
                'medicines': medical_count,
                'users': user_count
            },
            'has_location_data': has_location_data,
            'sample_location': sample_pharmacy.get('location') if sample_pharmacy else None
        }
    except Exception as e:
        import logging
        logging.error(f"DB status error: {e}", exc_info=True)
        return {
            'connected': False,
            'error': str(e)
        }

@app.get('/pharmacies/{pharmacy_id}')
def get_pharmacy(pharmacy_id: str):
    """Get a specific pharmacy by ID."""
    pharmacy = db.get_pharmacy_by_id(pharmacy_id)
    if pharmacy:
        return pharmacy
    return {'error': 'Pharmacy not found'}


@app.put('/medicine/update-price')
def update_medicine_price(req: UpdatePriceRequest):
    """Public endpoint for users to update medicine prices."""
    try:
        db.update_medical_stock(req.medical_id, price=req.new_price)
        return {'message': 'Price updated successfully', 'success': True}
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Error updating price: {str(e)}")


@app.post('/register')
def register_user(req: AddUserRequest):
    """Public endpoint for user registration."""
    # Check if username already exists
    existing = db.users.find_one({"username": req.username})
    if existing:
        raise HTTPException(status_code=400, detail="Username already exists")
    
    # Ensure new users are regular users, not admins
    if req.role == 'admin':
        raise HTTPException(status_code=403, detail="Cannot register as admin")
    
    user_id = db.add_user(req.username, req.password, req.email, 'user', req.name, req.phone)
    if user_id:
        return {'user_id': user_id, 'message': 'User registered successfully'}
    raise HTTPException(status_code=500, detail="Failed to register user")


@app.post('/login')
def user_login(req: LoginRequest):
    """Public login endpoint for regular users."""
    user = db.authenticate_user(req.username, req.password)
    if user:
        token = create_session(user['username'], user['role'])
        return {'token': token, 'user': user}
    raise HTTPException(status_code=401, detail="Invalid credentials")


# Admin endpoints
@app.post('/admin/login')
def admin_login(req: LoginRequest):
    """Admin login endpoint."""
    user = db.authenticate_user(req.username, req.password)
    if user and user.get('role') == 'admin':
        token = create_session(user['username'], user['role'])
        print(f"Admin logged in: {user['username']}, token: {token[:20]}...")
        return {'token': token, 'user': user}
    raise HTTPException(status_code=401, detail="Invalid credentials")


@app.post('/admin/find-nearby-pharmacies')
def find_nearby_pharmacies(req: FindPharmaciesRequest, session: dict = Depends(require_admin)):
    """Find nearby pharmacies using geosearch and add them to database."""
    # Search for pharmacies using Nominatim
    found_pharmacies = search_pharmacies(req.lat, req.lon, req.radius_m, req.limit)
    
    added_count = 0
    skipped_count = 0
    added_pharmacies = []
    
    for ph_data in found_pharmacies:
        pharmacy_id = db.add_pharmacy_from_search(ph_data)
        if pharmacy_id:
            added_count += 1
            added_pharmacies.append({
                'id': pharmacy_id,
                'name': ph_data.get('name'),
                'lat': ph_data.get('lat'),
                'lon': ph_data.get('lon'),
                'address': ph_data.get('display_name', '')
            })
        else:
            skipped_count += 1
    
    return {
        'added': added_count,
        'skipped': skipped_count,
        'pharmacies': added_pharmacies
    }


@app.post('/admin/add-medicine')
def add_medicine(req: AddMedicineRequest, session: dict = Depends(require_admin)):
    """Add medicine to a pharmacy."""
    pharmacy = db.get_pharmacy_by_id(req.pharmacy_id)
    if not pharmacy:
        raise HTTPException(status_code=404, detail="Pharmacy not found")
    
    medical_id = db.add_medical_stock(
        req.pharmacy_id,
        req.drug_name,
        req.price,
        req.stock,
        pharmacy.get('lat'),
        pharmacy.get('lon')
    )
    
    return {'medical_id': medical_id, 'message': 'Medicine added successfully'}


@app.get('/admin/pharmacy/{pharmacy_id}/medicines')
def get_pharmacy_medicines(pharmacy_id: str, session: dict = Depends(require_admin)):
    """Get all medicines for a pharmacy."""
    medicines = db.get_pharmacy_medicines(pharmacy_id)
    return {'medicines': medicines}


@app.put('/admin/medicine')
def update_medicine(req: UpdateMedicineRequest, session: dict = Depends(require_admin)):
    """Update medicine stock or price."""
    db.update_medical_stock(req.medical_id, req.price, req.stock)
    return {'message': 'Medicine updated successfully'}


@app.delete('/admin/medicine/{medical_id}')
def delete_medicine(medical_id: str, session: dict = Depends(require_admin)):
    """Delete a medicine from database."""
    db.delete_medical_stock(medical_id)
    return {'message': 'Medicine deleted successfully'}


@app.delete('/admin/pharmacy/{pharmacy_id}')
def delete_pharmacy(pharmacy_id: str, session: dict = Depends(require_admin)):
    """Delete a pharmacy and all its medicines."""
    pharmacy = db.get_pharmacy_by_id(pharmacy_id)
    if not pharmacy:
        raise HTTPException(status_code=404, detail="Pharmacy not found")
    
    db.delete_pharmacy(pharmacy_id)
    return {'message': 'Pharmacy and all associated medicines deleted successfully'}


@app.get('/admin/pharmacies')
def admin_get_pharmacies(session: dict = Depends(require_admin)):
    """Get all pharmacies with their medicine counts."""
    pharmacies = db.get_all_pharmacies()
    result = []
    for ph in pharmacies:
        medicines = db.get_pharmacy_medicines(ph['id'])
        ph['medicine_count'] = len(medicines)
        ph['medicines'] = medicines
        result.append(ph)
    return {'pharmacies': result}


@app.post('/admin/add-pharmacy')
def add_pharmacy_manual(req: AddPharmacyRequest, session: dict = Depends(require_admin)):
    """Add a pharmacy manually."""
    pharmacy_id = db.add_pharmacy(
        req.name, req.lat, req.lon, req.address, req.phone, req.open_time, req.close_time
    )
    return {'pharmacy_id': pharmacy_id, 'message': 'Pharmacy added successfully'}


@app.get('/admin/users')
def get_all_users(session: dict = Depends(require_admin)):
    """Get all users."""
    users = db.get_all_users()
    return {'users': users}


@app.post('/admin/add-user')
def add_user(req: AddUserRequest, session: dict = Depends(require_admin)):
    """Add a new user."""
    # Check if username already exists
    existing = db.users.find_one({"username": req.username})
    if existing:
        raise HTTPException(status_code=400, detail="Username already exists")
    
    # Validate pharmacy_id if role is pharmacy
    if req.role == 'pharmacy' and req.pharmacy_id:
        pharmacy = db.get_pharmacy_by_id(req.pharmacy_id)
        if not pharmacy:
            raise HTTPException(status_code=404, detail="Pharmacy not found")
    
    user_id = db.add_user(req.username, req.password, req.email, req.role, req.name, req.phone, req.pharmacy_id)
    if not user_id:
        raise HTTPException(status_code=500, detail="Failed to create user")
    
    return {'user_id': user_id, 'message': 'User added successfully'}


@app.put('/admin/user')
def update_user(req: UpdateUserRequest, session: dict = Depends(require_admin)):
    """Update user information."""
    db.update_user(req.user_id, req.email, req.role, req.name, req.phone, req.password)
    return {'message': 'User updated successfully'}


@app.delete('/admin/user/{user_id}')
def delete_user(user_id: str, session: dict = Depends(require_admin)):
    """Delete a user."""
    # Prevent deleting admin user
    user = db.get_user_by_id(user_id)
    if user and user.get('username') == 'admin':
        raise HTTPException(status_code=400, detail="Cannot delete admin user")
    db.delete_user(user_id)
    return {'message': 'User deleted successfully'}


@app.get('/admin/medicines')
def get_all_medicines(session: dict = Depends(require_admin)):
    """Get all medicines across all pharmacies."""
    medicines = db.get_all_medicines()
    return {'medicines': medicines}


# ============================================================================
# Pharmacy Staff Endpoints
# ============================================================================

@app.get('/pharmacy/my-medicines')
def get_my_pharmacy_medicines(session: dict = Depends(require_pharmacy_staff)):
    """Get medicines for the logged-in pharmacy staff's pharmacy."""
    pharmacy_id = session.get('pharmacy_id')
    if not pharmacy_id:
        # If no pharmacy_id in session, try to get from user
        user = db.users.find_one({"username": session['username']})
        if user:
            pharmacy_id = user.get('pharmacy_id')
    
    if not pharmacy_id:
        raise HTTPException(status_code=403, detail="No pharmacy assigned to your account")
    
    medicines = db.get_pharmacy_medicines(pharmacy_id)
    return {'medicines': medicines, 'pharmacy_id': pharmacy_id}


@app.get('/pharmacy/my-pharmacy')
def get_my_pharmacy(session: dict = Depends(require_pharmacy_staff)):
    """Get the logged-in pharmacy staff's pharmacy information."""
    pharmacy_id = session.get('pharmacy_id')
    if not pharmacy_id:
        # If no pharmacy_id in session, try to get from user
        user = db.users.find_one({"username": session['username']})
        if user:
            pharmacy_id = user.get('pharmacy_id')
    
    if not pharmacy_id:
        raise HTTPException(status_code=403, detail="No pharmacy assigned to your account")
    
    pharmacy = db.get_pharmacy_by_id(pharmacy_id)
    if not pharmacy:
        raise HTTPException(status_code=404, detail="Pharmacy not found")
    
    return pharmacy


@app.post('/pharmacy/add-medicine')
def pharmacy_add_medicine(req: AddMedicineRequest, session: dict = Depends(require_pharmacy_staff)):
    """Add medicine to the logged-in pharmacy staff's pharmacy."""
    pharmacy_id = session.get('pharmacy_id')
    if not pharmacy_id:
        user = db.users.find_one({"username": session['username']})
        if user:
            pharmacy_id = user.get('pharmacy_id')
    
    if not pharmacy_id:
        raise HTTPException(status_code=403, detail="No pharmacy assigned to your account")
    
    # Verify the pharmacy_id matches the user's pharmacy
    if req.pharmacy_id != pharmacy_id:
        raise HTTPException(status_code=403, detail="Cannot add medicine to other pharmacies")
    
    pharmacy = db.get_pharmacy_by_id(pharmacy_id)
    if not pharmacy:
        raise HTTPException(status_code=404, detail="Pharmacy not found")
    
    medical_id = db.add_medical_stock(
        pharmacy_id,
        req.drug_name,
        req.price,
        req.stock,
        pharmacy.get('lat'),
        pharmacy.get('lon')
    )
    
    return {'medical_id': medical_id, 'message': 'Medicine added successfully'}


@app.put('/pharmacy/update-medicine')
def pharmacy_update_medicine(req: UpdateMedicineRequest, session: dict = Depends(require_pharmacy_staff)):
    """Update medicine in the logged-in pharmacy staff's pharmacy."""
    pharmacy_id = session.get('pharmacy_id')
    if not pharmacy_id:
        user = db.users.find_one({"username": session['username']})
        if user:
            pharmacy_id = user.get('pharmacy_id')
    
    if not pharmacy_id:
        raise HTTPException(status_code=403, detail="No pharmacy assigned to your account")
    
    # Verify the medicine belongs to the user's pharmacy
    try:
        medical = db.medicals.find_one({'_id': ObjectId(req.medical_id)})
        if not medical:
            raise HTTPException(status_code=404, detail="Medicine not found")
        
        if medical.get('pharmacy_id') != pharmacy_id:
            raise HTTPException(status_code=403, detail="Cannot update medicine from other pharmacies")
        
        db.update_medical_stock(req.medical_id, req.price, req.stock)
        return {'message': 'Medicine updated successfully'}
    except Exception as e:
        if isinstance(e, HTTPException):
            raise
        raise HTTPException(status_code=400, detail=f"Error updating medicine: {str(e)}")


# ============================================================================
# New Medzy Endpoints
# ============================================================================

class SearchTextRequest(BaseModel):
    medicine_name: str
    lat: float
    lon: float
    mode: str = "two-wheeler"
    radius_m: int = 5000


class SuggestSubstituteRequest(BaseModel):
    medicine: str
    lat: float
    lon: float


@app.post('/search-text')
async def search_text(req: SearchTextRequest):
    """Search for medicines by text with location. If not found, suggests substitutes."""
    import logging
    
    # Normalize medicine name
    normalized = normalize_name(req.medicine_name)
    search_terms = [req.medicine_name, normalized.get('name', req.medicine_name)]
    
    logging.info(f"Searching for medicines: {search_terms} at ({req.lat}, {req.lon}) with radius {req.radius_m}m")
    
    # Find pharmacies with medicines first (prioritize those with medicine)
    candidates_with_medicine = db.find_pharmacies_with_medicines(search_terms, req.lat, req.lon, req.radius_m, include_all=False)
    
    logging.info(f"Found {len(candidates_with_medicine)} pharmacies with matching medicines")
    
    # If no pharmacies found with the exact medicine, get substitutes
    substitutes_info = None
    if not candidates_with_medicine:
        logging.info(f"No pharmacies found with {req.medicine_name}, getting substitutes")
        try:
            substitutes_info = get_best_substitute(req.medicine_name, req.lat, req.lon, req.radius_m, db)
            logging.info(f"Found {len(substitutes_info.get('substitutes', []))} substitutes")
            
            # Try searching for the best substitute
            if substitutes_info.get('best_substitute'):
                best_sub_name = substitutes_info['best_substitute'].get('name')
                if best_sub_name:
                    # Try searching with substitute
                    substitute_search_terms = [best_sub_name]
                    candidates_with_substitute = db.find_pharmacies_with_medicines(
                        substitute_search_terms, req.lat, req.lon, req.radius_m, include_all=False
                    )
                    if candidates_with_substitute:
                        logging.info(f"Found {len(candidates_with_substitute)} pharmacies with substitute {best_sub_name}")
                        # Use substitute results as candidates
                        candidates_with_medicine = candidates_with_substitute
        except Exception as e:
            logging.warning(f"Error getting substitutes: {e}")
            substitutes_info = None
    
    # Also get all pharmacies in radius (even without medicine) to show more options
    # This helps users see all nearby pharmacies, not just those with the specific medicine
    all_pharmacies_in_radius = db.find_pharmacies_with_medicines(search_terms, req.lat, req.lon, req.radius_m, include_all=True)
    
    # Create a set of IDs we already have
    existing_ids = {c['id'] for c in candidates_with_medicine}
    
    # Start with pharmacies that have the medicine (prioritized)
    candidates = candidates_with_medicine.copy()
    
    # Add pharmacies without medicine, but limit to avoid too many results
    # Limit total to 50 pharmacies (prioritize those with medicine)
    max_total = 50
    max_without_medicine = max_total - len(candidates_with_medicine)
    
    added_count = 0
    for ph in all_pharmacies_in_radius:
        if ph['id'] not in existing_ids and added_count < max_without_medicine:
            # Mark that this pharmacy doesn't have the medicine
            ph['has_medicine'] = False
            ph['price'] = None
            ph['stock'] = 0
            candidates.append(ph)
            added_count += 1
    
    logging.info(f"Total pharmacies in radius: {len(candidates)} ({len(candidates_with_medicine)} with medicine, {added_count} without)")
    
    # If still no pharmacies found, try external search as last resort
    if not candidates:
        logging.warning("No pharmacies found in database, trying external search")
        from .geosearch import search_pharmacies
        nearby_places = search_pharmacies(req.lat, req.lon, req.radius_m, limit=20)
        
        # Convert to candidate format
        for place in nearby_places:
            candidates.append({
                'id': place.get('id', ''),
                'name': place.get('name', 'Unknown Pharmacy'),
                'lat': place.get('lat'),
                'lon': place.get('lon'),
                'address': place.get('display_name', place.get('address', '')),
                'phone': place.get('phone', ''),
                'open_time': '09:00',  # Default hours for externally found pharmacies
                'close_time': '21:00',
                'inventory': [],
                'has_medicine': False,
                'price': None,
                'stock': 0
            })
        
        logging.info(f"Added {len(candidates)} pharmacies from external search")
    
    # Add local ETA, price/stock info, and open/closed status
    for c in candidates:
        if c.get('lat') and c.get('lon'):
            local_eta = get_local_eta(req.lat, req.lon, c['lat'], c['lon'], req.mode)
            c['distance_m'] = local_eta['distance_m']
            c['eta_minutes'] = local_eta['eta_minutes']
            c['eta_source'] = 'local'
        
        # Set price and stock from inventory if available
        if c.get('inventory') and len(c['inventory']) > 0:
            # Get the first matching medicine's price and stock
            c['price'] = c['inventory'][0].get('price')
            c['stock'] = c['inventory'][0].get('stock', 0)
        else:
            # No inventory - set defaults
            c['price'] = None
            c['stock'] = 0
        
        # Check if pharmacy is open
        open_time = c.get('open_time')
        close_time = c.get('close_time')
        
        # Set defaults if not present
        if not open_time:
            open_time = '09:00'
            c['open_time'] = open_time
        if not close_time:
            close_time = '21:00'
            c['close_time'] = close_time
        
        # Ensure both are strings
        open_time = str(open_time).strip()
        close_time = str(close_time).strip()
        c['open_time'] = open_time
        c['close_time'] = close_time
        
        try:
            # Calculate if pharmacy is currently open
            c['is_open'] = is_pharmacy_open(open_time, close_time)
            c['operating_hours'] = format_operating_hours(open_time, close_time)
            
            # Debug logging for first pharmacy
            if logging.getLogger().level <= logging.DEBUG:
                logging.debug(f"Pharmacy {c.get('name')}: {open_time}-{close_time}, is_open={c['is_open']}, hours={c['operating_hours']}")
        except Exception as e:
            logging.warning(f"Error calculating pharmacy hours for {c.get('name')}: {e}, open_time={open_time}, close_time={close_time}")
            # On error, default to open to avoid blocking users
            c['is_open'] = True
            c['operating_hours'] = f"{open_time} - {close_time}"
    
    # Rank (only rank pharmacies with medicine, keep others at end)
    candidates_with_medicine_list = [c for c in candidates if c.get('has_medicine', True)]
    candidates_without_medicine_list = [c for c in candidates if not c.get('has_medicine', True)]
    
    # Rank only pharmacies with medicine
    if candidates_with_medicine_list:
        ranked_with_medicine = rank_pharmacies(candidates_with_medicine_list)
        # Add explainability to ranked pharmacies
        explained_with_medicine = calculate_shap_values(ranked_with_medicine)
    else:
        explained_with_medicine = []
    
    # For pharmacies without medicine, just add basic scoring based on distance
    for ph in candidates_without_medicine_list:
        ph['score'] = ph.get('distance_m', 999999) / 1000  # Use distance in km as score
        ph['price_score'] = 0
        ph['eta_score'] = 0
        ph['distance_score'] = 100  # Only distance matters
        ph['explanation'] = 'Nearby pharmacy (medicine not listed in inventory)'
    
    # Combine: pharmacies with medicine first (ranked), then pharmacies without medicine (sorted by distance)
    candidates_without_medicine_list.sort(key=lambda x: x.get('score', 999999))
    
    # Final sorted list
    final_results = explained_with_medicine + candidates_without_medicine_list
    
    logging.info(f"Returning {len(final_results)} pharmacies ({len(explained_with_medicine)} with medicine, {len(candidates_without_medicine_list)} without)")
    
    # Include substitute information if no exact match was found
    response = {'pharmacies': final_results, 'normalized': normalized}
    if substitutes_info and not candidates_with_medicine:
        response['substitutes'] = substitutes_info
        response['suggestion'] = f"'{req.medicine_name}' not found. Try these alternatives: {', '.join(substitutes_info.get('substitutes', [])[:5])}"
    elif substitutes_info:
        response['substitutes'] = substitutes_info  # Still include even if we found some results
    
    return response


@app.get('/pharmacies-nearby')
def pharmacies_nearby(lat: float, lon: float, radius: int = 5000, drug: str = None):
    """Find nearby pharmacies, optionally filtered by drug"""
    if drug:
        candidates = db.find_pharmacies_with_medicines([drug], lat, lon, radius)
    else:
        # Just get pharmacies
        candidates = []
        pharmacies = search_pharmacies(lat, lon, radius)
        for ph in pharmacies:
            candidates.append({
                'id': ph.get('id'),
                'name': ph.get('name'),
                'lat': ph.get('lat'),
                'lon': ph.get('lon'),
                'address': ph.get('display_name', ''),
                'inventory': []
            })
    
    return {'pharmacies': candidates}


@app.post('/recommend-store')
def recommend_store(candidates: List[dict]):
    """Get ranked recommendations with SHAP explanations"""
    # Add fairness scores
    for c in candidates:
        inv = c.get('inventory', [])
        if inv:
            avg_price = sum(i.get('price', 0) for i in inv) / len(inv)
            drug_name = inv[0].get('drug_name', '') if inv else ''
            
            # Get market average and gov MRP
            market_avg = get_market_average_price(db, drug_name)
            gov_data = verify_price(drug_name)
            
            fairness = calculate_fairness_score(
                avg_price, drug_name,
                gov_data.get('mrp_min'), gov_data.get('mrp_max'), market_avg
            )
            c['fairness_score'] = fairness.get('score', 0.5)
            c['fairness_status'] = fairness.get('status', 'unknown')
    
    ranked = rank_pharmacies(candidates)
    explained = calculate_shap_values(ranked)
    
    return {'ranked': explained}


@app.post('/suggest-substitute')
def suggest_substitute(req: SuggestSubstituteRequest):
    """Find generic substitutes with availability in nearby pharmacies"""
    try:
        # Use the enhanced get_best_substitute function
        result = get_best_substitute(req.medicine, req.lat, req.lon, req.radius_m, db)
        return result
    except Exception as e:
        logging.error(f"Error getting substitutes: {e}")
        return {
            'original': req.medicine,
            'substitutes': [],
            'best_substitute': None,
            'message': f'Error finding substitutes: {str(e)}'
        }


class CheckPharmacySubstitutesRequest(BaseModel):
    medicine_name: str
    pharmacy_id: str


@app.post('/check-pharmacy-substitutes')
def check_pharmacy_substitutes(req: CheckPharmacySubstitutesRequest):
    """Check if a specific pharmacy has substitute medicines available"""
    try:
        # Get all possible substitutes for the medicine
        substitute_data = get_substitutes(req.medicine_name)
        substitutes = substitute_data.get('substitutes', [])
        
        if not substitutes:
            return {
                'pharmacy_id': req.pharmacy_id,
                'original_medicine': req.medicine_name,
                'substitutes': [],
                'available_substitutes': [],
                'message': 'No substitutes found for this medicine'
            }
        
        # Get pharmacy details
        pharmacy = db.get_pharmacy_by_id(req.pharmacy_id)
        if not pharmacy:
            return {
                'pharmacy_id': req.pharmacy_id,
                'original_medicine': req.medicine_name,
                'substitutes': substitutes,
                'available_substitutes': [],
                'message': 'Pharmacy not found'
            }
        
        # Check which substitutes are available at this pharmacy
        available_substitutes = []
        for sub in substitutes[:15]:  # Check top 15 substitutes
            # Search for this substitute in the pharmacy's inventory
            medical_query = {
                'pharmacy_id': req.pharmacy_id,
                '$or': [
                    {'drug_name': {'$regex': sub, '$options': 'i'}},
                    {'drug_name': {'$regex': re.escape(sub), '$options': 'i'}}
                ]
            }
            
            matching_medicines = list(db.medicals.find(medical_query))
            
            if matching_medicines:
                for med in matching_medicines:
                    price = med.get('price', 0)
                    stock = med.get('stock', 0)
                    drug_name = med.get('drug_name', sub)
                    
                    if stock > 0:  # Only include if in stock
                        available_substitutes.append({
                            'name': drug_name,
                            'substitute_for': sub,
                            'price': price,
                            'stock': stock,
                            'pharmacy_name': pharmacy.get('name', 'Unknown')
                        })
        
        # Sort by price (cheapest first)
        available_substitutes.sort(key=lambda x: x.get('price', float('inf')))
        
        # Remove duplicates (same medicine name)
        seen = set()
        unique_substitutes = []
        for sub in available_substitutes:
            key = sub['name'].lower()
            if key not in seen:
                seen.add(key)
                unique_substitutes.append(sub)
        
        return {
            'pharmacy_id': req.pharmacy_id,
            'pharmacy_name': pharmacy.get('name', 'Unknown'),
            'original_medicine': req.medicine_name,
            'substitutes': substitutes,
            'available_substitutes': unique_substitutes,
            'message': f'Found {len(unique_substitutes)} substitute(s) available at this pharmacy' if unique_substitutes else 'No substitutes available at this pharmacy'
        }
    except Exception as e:
        logging.error(f"Error checking pharmacy substitutes: {e}")
        return {
            'pharmacy_id': req.pharmacy_id,
            'original_medicine': req.medicine_name,
            'substitutes': [],
            'available_substitutes': [],
            'message': f'Error checking substitutes: {str(e)}'
        }


@app.get('/eta/local')
def eta_local(lat1: float, lng1: float, lat2: float, lng2: float, mode: str = "two-wheeler"):
    """Get local ETA (Haversine-based)"""
    result = get_local_eta(lat1, lng1, lat2, lng2, mode)
    return result


@app.get('/eta/osrm')
def eta_osrm(lat1: float, lng1: float, lat2: float, lng2: float, mode: str = "driving"):
    """Get OSRM route-based ETA"""
    result = get_route(lat1, lng1, lat2, lng2, mode)
    if result.get('duration_s'):
        result['eta_minutes'] = result['duration_s'] / 60
    return result


@app.get('/gov/price')
def gov_price(drug: str):
    """Get government MRP verification"""
    mrp_data = verify_price(drug)
    return mrp_data


@app.get('/impact/today')
def impact_today():
    """Get today's impact metrics"""
    impact = get_today_impact(db)
    return impact


@app.get('/impact/timeseries')
def impact_timeseries(metric: str = "rupees_saved", window: int = 7):
    """Get impact time series data"""
    data = get_impact_timeseries(db, metric, window)
    return data


class ImpactEventRequest(BaseModel):
    event_type: str
    event_data: Dict = {}

@app.post('/impact/ingest')
async def impact_ingest(req: ImpactEventRequest):
    """Ingest impact event (internal)"""
    from .impact_meter import update_impact
    try:
        update_impact(db, req.event_type, req.event_data)
        return {'success': True, 'message': f'Impact updated for {req.event_type}'}
    except Exception as e:
        import logging
        logging.error(f"Impact ingest error: {e}", exc_info=True)
        return {'success': False, 'error': str(e)}


@app.get('/forecast/price')
def forecast_price_endpoint(drug: str, area: str = "all"):
    """Get price forecast for next 7 days"""
    # Get historical data (simplified)
    medicines = db.get_all_medicines()
    drug_meds = [m for m in medicines if drug.lower() in m.get('drug_name', '').lower()]
    
    if not drug_meds:
        return {'forecast': [], 'method': 'no_data'}
    
    # Create mock historical data
    from datetime import datetime, timedelta
    historical = [
        {'date': (datetime.now() - timedelta(days=i)).isoformat(),
         'price': drug_meds[0].get('price', 0)}
        for i in range(7, 0, -1)
    ]
    
    forecast_result = forecast_price(drug, area, historical, days=7)
    return forecast_result


@app.post('/explain/explain')
def explain_recommendation(candidates: List[dict]):
    """Get SHAP explanations for recommendations"""
    explained = calculate_shap_values(candidates)
    return {'explanations': explained}


@app.post('/fairness/fairness')
def calculate_fairness(price: float, drug_name: str):
    """Calculate fairness score for a price"""
    market_avg = get_market_average_price(db, drug_name)
    gov_data = verify_price(drug_name)
    
    fairness = calculate_fairness_score(
        price, drug_name,
        gov_data.get('mrp_min'), gov_data.get('mrp_max'), market_avg
    )
    return fairness


@app.post('/fairness/safety-check')
def safety_check(drugs: List[str]):
    """Check for drug interactions"""
    interactions = check_drug_interactions(drugs)
    return interactions


@app.get('/admin/collaboration/restock-suggestion')
def restock_suggestion(pharmacy_id: str, drug_name: str, session: dict = Depends(require_admin)):
    """Get restock suggestion from peer pharmacies"""
    suggestion = suggest_restock_transfer(db, pharmacy_id, drug_name)
    return suggestion or {'suggestion': 'no_restock_needed'}


@app.get('/admin/reports/latest')
def get_latest_reports(session: dict = Depends(require_admin)):
    """Get latest generated reports"""
    from pathlib import Path
    reports_dir = Path(__file__).parent.parent / 'reports'
    reports = []
    
    if reports_dir.exists():
        for report_file in sorted(reports_dir.glob('*.json'), key=lambda x: x.stat().st_mtime, reverse=True)[:10]:
            reports.append({
                'name': report_file.name,
                'path': str(report_file),
                'modified': report_file.stat().st_mtime
            })
    
    return {'reports': reports}


@app.post('/admin/reports/generate-stock')
def generate_stock_report_endpoint(pharmacy_id: str = None, session: dict = Depends(require_admin)):
    """Generate stock report"""
    result = generate_stock_report(db, pharmacy_id)
    return result


@app.post('/admin/reports/generate-fairness')
def generate_fairness_report_endpoint(session: dict = Depends(require_admin)):
    """Generate fairness report"""
    result = generate_fairness_report(db)
    return result


@app.post('/admin/reports/generate-forecast')
def generate_forecast_report_endpoint(drug_name: str = None, session: dict = Depends(require_admin)):
    """Generate forecast report"""
    result = generate_forecast_report(db, drug_name)
    return result


@app.get('/admin/ai-health')
def ai_health(session: dict = Depends(require_admin)):
    """Get AI system health"""
    health = get_ai_health(db)
    return health


@app.get('/i18n/translations')
def get_translations(lang: str = 'en'):
    """Get translations for a language"""
    translations = get_all_translations(lang)
    return {'language': lang, 'translations': translations}


@app.get('/i18n/translate')
def translate(key: str, lang: str = 'en'):
    """Translate a single key"""
    translation = get_translation(lang, key)
    return {'key': key, 'language': lang, 'translation': translation}


# ============================================================================
# AI Chatbot Endpoints
# ============================================================================

class ChatbotRequest(BaseModel):
    message: str
    medicine_name: Optional[str] = None
    context: Optional[str] = None


@app.post('/chatbot/medicine-info')
def get_medicine_info_endpoint(request: ChatbotRequest):
    """Get information about a medicine using AI chatbot"""
    try:
        result = get_medicine_info(
            medicine_name=request.medicine_name or request.message,
            user_query=request.message
        )
        return result
    except Exception as e:
        return {
            "success": False,
            "response": f"Error processing request: {str(e)}",
            "error": str(e)
        }


@app.post('/chatbot/chat')
def chat_endpoint(request: ChatbotRequest):
    """General chatbot conversation"""
    try:
        result = chat_with_ai(
            user_message=request.message,
            context=request.context
        )
        return result
    except Exception as e:
        return {
            "success": False,
            "response": f"Error processing request: {str(e)}",
            "error": str(e)
        }
