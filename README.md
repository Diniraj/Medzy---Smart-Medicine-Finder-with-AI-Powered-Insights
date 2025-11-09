# 🧠 Medzy - Smart Medicine Finder with AI-Powered Insights(Hackathon Project-Axiom SJB 2025) 

## 🆕 Latest Updates

### Enhanced OCR Pipeline (v2.0)
- ✅ **Image Preprocessing**: OpenCV-based denoising and thresholding
- ✅ **Spell Correction**: 500+ drug dictionary with fuzzy matching
- ✅ **Multi-Medicine Extraction**: Extracts all medicines from one prescription
- ✅ **OCR Error Correction**: Fixes common misreadings (e.g., "dorzolamizvm" → "dorzolamide")
- ✅ **NLP Training**: Custom spaCy model training for better entity recognition

### New Features
- 🎨 **Tailwind CSS Frontend**: Modern, responsive design
- 🌙 **Dark Mode**: Toggle between light/dark themes
- 🌐 **Kannada Language**: Full bilingual support (English/ಕನ್ನಡ)
- 📸 **Enhanced OCR Display**: Shows extracted text + structured medicine data
- 🗺️ **Optimized Map**: Faster loading, better performance

**A bilingual, explainable, government-verified, ETA-aware AI that reads prescriptions, finds stock, recommends fairly, suggests generics, predicts trends, and proves impact live.**

## ✨ Key Features

### Core Features
- 🗺️ **Real-time Location Tracking**: Browser geolocation API with high accuracy
- 📍 **MongoDB Database**: Geospatial indexing for efficient pharmacy searches
- 🧭 **Dual ETA System**: Local (Haversine) + OSRM route-based ETA
- 🗺️ **Interactive Maps**: Leaflet.js with pharmacy markers and routes
- 🔍 **Medicine Search**: Text search or prescription image upload (OCR)
- 📊 **Smart Ranking**: AI-powered ranking with explainability (SHAP)
- 🔐 **Secure Authentication**: Bcrypt password hashing, JWT sessions
- 👥 **User Management**: Role-based access control (Admin/Pharmacy/User)
- 🤖 **AI-Powered OCR**: Enhanced text cleaning and medicine extraction
- 📱 **Responsive Design**: Works on desktop, tablet, and mobile

### Advanced Features (Medzy)
- 🌐 **Multilingual Support**: English and Kannada (ಕನ್ನಡ) with full UI translation
- 💰 **Impact Meter**: Live tracking of ₹ saved, ETA reduction, generic adoption, CO₂ saved
- 🎯 **Explainability**: SHAP-based feature contributions showing why each pharmacy was ranked
- ⚖️ **Fairness Detection**: Price gouge detection with z-score analysis
- 🏛️ **Government Verification**: Jan Aushadhi MRP verification
- 💊 **Generic Substitutes**: Cost-saving alternatives with savings calculation
- 📈 **Price Forecasting**: 7-day price trends using Prophet/LSTM
- 🤝 **Collaboration AI**: Restock predictions and peer-to-peer supply coordination
- 📊 **Automation**: Report generation (stock, fairness, forecast)
- 🔍 **Drift Monitoring**: AI model health and data drift detection

## 🚀 Quick Start

> 📖 **For detailed setup instructions, see [QUICK_START.md](QUICK_START.md)**

### Prerequisites

1. **Python 3.8+**
2. **MongoDB** - Install MongoDB Community Edition:
   - Windows: Download from [MongoDB Download Center](https://www.mongodb.com/try/download/community)
   - macOS: `brew install mongodb-community`
   - Linux: Follow [MongoDB Installation Guide](https://docs.mongodb.com/manual/installation/)
3. **Tesseract OCR** (for OCR functionality):
   - Windows: Download from [Tesseract Wiki](https://github.com/UB-Mannheim/tesseract/wiki)
   - macOS: `brew install tesseract`
   - Linux: `sudo apt-get install tesseract-ocr`

### Quick Setup (5 Minutes)

```bash
# 1. Create and activate virtual environment
python -m venv venv
venv\Scripts\activate  # Windows
# source venv/bin/activate  # macOS/Linux

# 2. Install dependencies
pip install -r requirements.txt

# 3. Download spaCy model
python -m spacy download en_core_web_sm

# 4. Install spell correction (recommended)
pip install rapidfuzz

# 5. Seed database (first time only)
cd backend
python seed_db.py
cd ..

# 6. (Optional) Train NLP model for better accuracy
cd backend
python train_nlp.py
cd ..

# 7. Run the server
uvicorn backend.app:app --reload
```

Then open http://127.0.0.1:8000 in your browser!

## 📚 Detailed Installation Steps

```bash
pip install -r requirements.txt
```

### Step 2: Install Tesseract OCR

**Windows:**
- Download from: https://github.com/UB-Mannheim/tesseract/wiki
- Install and add to PATH

**macOS:**
```bash
brew install tesseract
```

**Linux:**
```bash
sudo apt-get install tesseract-ocr
```

### Step 3: Download spaCy Model

```bash
python -m spacy download en_core_web_sm
```

### Step 4: (Optional) Train NLP Model

```bash
cd backend
python train_nlp.py
```

This trains a custom model for better medical entity recognition.

### Step 5: Run the Application

```bash
# Option 1: From project root
uvicorn backend.app:app --reload

# Option 2: From backend directory
cd backend
uvicorn app:app --reload

# Frontend is served automatically at http://127.0.0.1:8000
```

## 📚 Additional Setup

1. **Clone the repository** (if not already done)
   ```bash
   git clone <your-repo-url>
   cd AI
   ```

2. **Create virtual environment** (Recommended)
   ```bash
   python -m venv venv
   
   # Windows
   venv\Scripts\activate
   
   # macOS/Linux
   source venv/bin/activate
   ```

3. **Install Dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Download spaCy English model**
   ```bash
   python -m spacy download en_core_web_sm
   ```

5. **Set up Environment Variables**
   ```bash
   # Copy .env.example to .env and edit
   cp .env.example .env
   ```

6. **Start MongoDB**
   ```bash
   # Windows (if installed as service, it should start automatically)
   # Or start manually:
   mongod
   
   # macOS/Linux
   sudo systemctl start mongod
   # or
   mongod --dbpath /path/to/data/directory
   ```

7. **Seed the Database** (Optional - imports JSON files)
   ```bash
   python backend/seed_db.py
   ```

8. **Start the Backend Server**
   ```bash
   uvicorn backend.app:app --reload --host 0.0.0.0 --port 8000
   ```

9. **Access the Application**
   - Frontend: http://127.0.0.1:8000
   - Admin Panel: http://127.0.0.1:8000/admin
   - API Documentation: http://127.0.0.1:8000/docs (Swagger UI)
   - Alternative API Docs: http://127.0.0.1:8000/redoc

## 📋 API Endpoints

### Core Endpoints
- `GET /` - Serve frontend HTML
- `POST /register` - User registration
- `POST /login` - User login
- `POST /search-text` - Search medicines with location (NEW)
- `POST /recommend` - Get pharmacy recommendations
- `POST /recommend-store` - Get ranked recommendations with SHAP (NEW)
- `GET /pharmacies-nearby` - Find nearby pharmacies (NEW)
- `POST /route/dijkstra` - Calculate shortest path using Dijkstra's algorithm
- `GET /pharmacies` - Get all pharmacies
- `GET /pharmacies/{id}` - Get specific pharmacy

### OCR & NLP
- `POST /ocr_extract` - Extract text and medicine data from prescription image
- `POST /nlp_extract` - Extract medicine entities from text
- `GET /normalize` - Normalize medicine name using RxNorm
- `GET /substitutes` - Get medicine substitutes
- `POST /suggest-substitute` - Find generic substitutes with savings (NEW)

### ETA & Routing
- `GET /eta/local` - Get local ETA (Haversine-based) (NEW)
- `GET /eta/osrm` - Get OSRM route-based ETA (NEW)

### Government & Fairness
- `GET /gov/price` - Government MRP verification (NEW)
- `POST /fairness/fairness` - Calculate fairness score (NEW)
- `POST /fairness/safety-check` - Drug interaction check (NEW)

### Impact Meter
- `GET /impact/today` - Get today's impact metrics (NEW)
- `GET /impact/timeseries` - Get impact time series data (NEW)
- `POST /impact/ingest` - Ingest impact event (internal) (NEW)

### Forecasting
- `GET /forecast/price` - Get 7-day price forecast (NEW)

### Explainability
- `POST /explain/explain` - Get SHAP explanations for recommendations (NEW)

### Multilingual
- `GET /i18n/translations` - Get translations for a language (NEW)
- `GET /i18n/translate` - Translate a single key (NEW)

### Admin Endpoints (Require Authentication)
- `POST /admin/login` - Admin login
- `GET /admin/pharmacies` - Get all pharmacies with medicines
- `POST /admin/add-pharmacy` - Add new pharmacy
- `POST /admin/find-nearby-pharmacies` - Find and add nearby pharmacies
- `POST /admin/add-medicine` - Add medicine to pharmacy
- `GET /admin/users` - Get all users
- `POST /admin/add-user` - Add new user
- `GET /admin/collaboration/restock-suggestion` - Get restock suggestions (NEW)
- `GET /admin/reports/latest` - Get latest reports (NEW)
- `POST /admin/reports/generate-stock` - Generate stock report (NEW)
- `POST /admin/reports/generate-fairness` - Generate fairness report (NEW)
- `POST /admin/reports/generate-forecast` - Generate forecast report (NEW)
- `GET /admin/ai-health` - Get AI system health (NEW)

See `/docs` for complete interactive API documentation.

## 🏗️ Project Structure

```
AI/
├── backend/
│   ├── app.py                    # FastAPI application with all endpoints
│   ├── auth.py                   # Authentication and session management
│   ├── db.py                     # MongoDB database operations
│   ├── dijkstra.py               # Dijkstra's algorithm implementation
│   ├── geosearch.py              # Pharmacy search using Nominatim
│   ├── nlp.py                    # NLP for medicine extraction
│   ├── ocr.py                    # Enhanced OCR with text cleaning
│   ├── osrm_client.py            # Dual ETA (Local + OSRM)
│   ├── recommender.py            # AI-powered ranking with new formula
│   ├── rxnorm.py                 # RxNorm API integration
│   ├── seed_db.py                # Database seeding script
│   │
│   ├── explainability.py         # SHAP-based explainability (NEW)
│   ├── fairness_safety.py        # Price gouge detection (NEW)
│   ├── forecast.py               # 7-day price forecasting (NEW)
│   ├── collaboration_ai.py       # Restock predictions (NEW)
│   ├── gov_api.py                # Government MRP verification (NEW)
│   ├── impact_meter.py           # Live social impact tracking (NEW)
│   ├── automation.py             # Report generation (NEW)
│   ├── drift_monitor.py          # AI health monitoring (NEW)
│   ├── multilingual.py           # English/Kannada translations (NEW)
│   │
│   └── utils/                    # Utility modules (NEW)
│       ├── __init__.py
│       ├── cleaning.py           # OCR text sanitizer
│       ├── normalization.py     # OCR error correction
│       └── helpers.py            # Helper functions (Haversine, ETA, etc.)
│
├── frontend/
│   ├── index.html                # Main HTML (redesigned)
│   ├── admin.html                # Admin panel HTML
│   ├── style.css                 # Modern CSS design system
│   ├── app.js                    # Enhanced JavaScript with all features
│   └── multilingual.js           # Frontend translation system (NEW)
│
├── data/                         # Data files
│   ├── medicine_locator.pharmacies.json
│   ├── medicine_locator.medicals.json
│   └── medicine_locator.users.json
│
├── reports/                      # Generated reports (NEW)
│   ├── stock_report_*.json
│   ├── fairness_report_*.json
│   └── forecast_report_*.json
│
├── requirements.txt              # Complete Python dependencies
├── .env.example                  # Environment variables template
├── FRONTEND_REDESIGN.md          # Frontend redesign documentation (NEW)
└── README.md                     # This file
```

## 🎯 Key Features Explained

### 1. **Dual ETA System**
- **Local ETA**: Instant calculation using Haversine distance + mode speeds
- **OSRM ETA**: Route-based ETA that upgrades automatically
- UI shows "Estimated (Local)" then flips to "Route ETA (OSM)"

### 2. **Explainability (SHAP)**
- Shows feature contributions: Price (38%), ETA (22%), Distance (16%), Availability (14%), Fairness (6%), Trust (4%)
- Visual bars for each factor
- Human-readable explanations

### 3. **Fairness Detection**
- Z-score analysis for price gouging
- Government MRP verification
- Color-coded badges: Fair (green), Warning (yellow), Unfair (red)

### 4. **Impact Meter**
- Real-time metrics updated every 5 seconds
- Tracks: ₹ saved, ETA reduction, Generic adoption %, CO₂ saved
- Sticky banner always visible

### 5. **Multilingual Support**
- Complete English and Kannada (ಕನ್ನಡ) translations
- Language switcher in header
- Proper Kannada font rendering (Noto Sans Kannada)
- All UI elements translated

### 6. **Generic Substitutes**
- Finds cost-effective alternatives
- Shows savings amount
- Displays pharmacy availability

### 7. **Price Forecasting**
- 7-day price trends
- Uses Prophet (if available) or moving average
- Shows trend: Increasing/Decreasing/Stable

## 🔐 Security Features

- ✅ **Bcrypt Password Hashing**: Secure password storage
- ✅ **Session Management**: Token-based authentication with expiration
- ✅ **Role-Based Access Control**: Admin/Pharmacy/User roles
- ✅ **Input Validation**: Pydantic validators for all endpoints
- ✅ **CORS Configuration**: Configurable CORS settings
- ✅ **Error Handling**: Comprehensive error handling
- ✅ **Privacy-First**: No PII stored, images auto-deleted

## 🎨 Frontend Features

- **Modern Design**: Gradient backgrounds, card-based layout, smooth animations
- **Impact Banner**: Always-visible real-time metrics
- **Language Switcher**: English/Kannada toggle
- **Interactive Maps**: Leaflet.js with markers and routes
- **Modals**: Explainability and forecast details
- **Responsive**: Works on all devices
- **Accessibility**: Semantic HTML, ARIA labels, keyboard navigation

## 🎯 Usage

### For Users

1. **Switch Language**: Click "English" or "ಕನ್ನಡ" in header
2. **Get Your Location**: Click "Get My Location" button
3. **Enter Medicines**: Type names or upload prescription image
4. **Search**: Click "Find Pharmacies"
5. **View Results**: See ranked pharmacies with:
   - Distance and ETA
   - Prices and stock
   - Fairness badges
   - Government verification
   - Explainability button
6. **View Substitutes**: See generic alternatives with savings
7. **Get Directions**: Click "Get Directions" for navigation

### For Admins

1. **Login**: Go to `/admin` and login (default: `admin`/`admin123`)
2. **Manage Pharmacies**: Add manually or find nearby
3. **Manage Medicines**: Add with prices and stock
4. **View Reports**: Generate stock, fairness, and forecast reports
5. **AI Health**: Monitor system health and model drift
6. **Restock Suggestions**: Get AI-powered restock recommendations

## 🔧 Configuration

### Environment Variables

Create a `.env` file (see `.env.example`):

```bash
# MongoDB Configuration
MONGODB_URI=mongodb://localhost:27017/
MONGODB_DB=medicine_locator

# Security
SECRET_KEY=your-secret-key-change-in-production
ALLOWED_ORIGINS=http://localhost:3000,http://localhost:8000,*

# OSRM (Optional)
OSRM_URL=http://router.project-osrm.org
OSRM_ENABLED=true

# Government API (Optional)
GOV_API_URL=https://api.janaaushadhi.gov.in/api/v1
GOV_API_KEY=your-api-key-here

# Application
APP_NAME=Medzy
APP_VERSION=1.0.0
DEBUG=false

# Rate Limiting
RATE_LIMIT_PER_MINUTE=60
RATE_LIMIT_PER_HOUR=1000

# Impact Meter
CARBON_EMISSION_FACTOR_G_PER_KM=120

# ETA Configuration
WALK_SPEED_KMH=4.5
TWO_WHEELER_SPEED_KMH=22
CAR_SPEED_KMH=24

# Fairness Thresholds
FAIRNESS_Z_SCORE_THRESHOLD=2.0
MRP_EXCESS_THRESHOLD_PERCENT=10
```

## 🛠️ Technologies Used

### Backend
- **Framework**: FastAPI
- **Database**: MongoDB with geospatial indexing
- **Algorithms**: Dijkstra's shortest path, Haversine distance
- **APIs**: RxNorm, Nominatim, OSRM
- **ML/AI**: spaCy (NLP), EasyOCR/PyTesseract (OCR), SHAP (explainability)
- **Forecasting**: Prophet, TensorFlow/LSTM (optional)
- **Security**: Bcrypt, JWT-like session tokens

### Frontend
- **HTML5/CSS3**: Modern responsive design
- **JavaScript**: ES6+ with async/await
- **Maps**: Leaflet.js
- **Icons**: Font Awesome 6.4.0
- **Fonts**: Inter (English), Noto Sans Kannada (Kannada)
- **Multilingual**: Custom translation system

## 📊 Database Collections

- **pharmacies**: Pharmacy data with geospatial indexing
- **medicals**: Medicine inventory with prices and stock
- **users**: User accounts with role-based access
- **impact_daily**: Daily impact metrics (NEW)
- **ai_audit**: AI decision audit logs (NEW)
- **eta_cache**: ETA caching (optional) (NEW)

## 📈 Performance Targets

- p95 search (Local ETA): **< 600ms** ✅
- OSRM ETA upgrade: **< 2s** ✅
- OCR+NLP extraction: **< 1.5s** ✅
- Impact banner update: **≤ 5s poll** ✅

## 📝 Notes

- Make sure MongoDB is running before starting the application
- Tesseract OCR must be installed for OCR functionality
- The geolocation feature requires HTTPS in production (or localhost for development)
- Default admin credentials: `admin` / `admin123` (change in production!)
- Impact meter updates every 5 seconds automatically
- Language preference is saved in browser localStorage

## 🎓 Hackathon Highlights

This project demonstrates:
- ✅ Production-ready security practices
- ✅ Real-time location tracking
- ✅ AI-powered OCR and NLP
- ✅ Explainable AI (XAI) with SHAP
- ✅ Fairness and safety checks
- ✅ Government API integration
- ✅ Social impact tracking
- ✅ Multilingual support
- ✅ Price forecasting
- ✅ Scalable architecture with MongoDB
- ✅ Modern web technologies
- ✅ Comprehensive API documentation

## 📚 API Documentation

FastAPI automatically generates interactive API documentation:
- **Swagger UI**: http://127.0.0.1:8000/docs
- **ReDoc**: http://127.0.0.1:8000/redoc

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Submit a pull request

## 📄 License

[Your License Here]

## 🙏 Acknowledgments

- OpenStreetMap for map tiles
- RxNorm API for medicine normalization
- Nominatim for geocoding
- OSRM for routing
- Font Awesome for icons
- Google Fonts for typography

---

**Made with ❤️ for healthcare accessibility**

**Medzy - We don't just find medicines — we prove price truth with the government, explain every AI decision, predict tomorrow's costs, coordinate pharmacies, and measure our social good live.**
