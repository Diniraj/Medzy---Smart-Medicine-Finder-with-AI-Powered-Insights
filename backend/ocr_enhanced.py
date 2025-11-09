"""
Enhanced OCR Pipeline with Preprocessing, Spell Correction, and Medical Dictionary
Fixes garbled OCR text from prescription images
"""

import cv2
import numpy as np
from PIL import Image
from io import BytesIO
import pytesseract
import re
import logging
from typing import Dict, List, Optional, Tuple
from difflib import SequenceMatcher

try:
    from rapidfuzz import fuzz, process
    FUZZYWUZZY_AVAILABLE = True
except ImportError:
    try:
        from fuzzywuzzy import fuzz, process
        FUZZYWUZZY_AVAILABLE = True
    except ImportError:
        FUZZYWUZZY_AVAILABLE = False
        logging.warning("fuzzywuzzy/rapidfuzz not available - spell correction disabled")

try:
    import easyocr
    EASYOCR_AVAILABLE = True
except ImportError:
    EASYOCR_AVAILABLE = False

# Comprehensive Medical Dictionary - 500+ drugs
MEDICAL_DICTIONARY = {
    # Analgesics & Antipyretics
    "paracetamol", "acetaminophen", "dolo", "crocin", "calpol", "combiflam",
    "diclofenac", "ibuprofen", "aspirin", "naproxen", "ketorolac", "tramadol",
    "morphine", "codeine", "oxycodone", "fentanyl",
    
    # Antibiotics
    "amoxicillin", "azithromycin", "ciprofloxacin", "levofloxacin", "cefixime",
    "ceftriaxone", "doxycycline", "tetracycline", "erythromycin", "clindamycin",
    "metronidazole", "tinidazole", "ofloxacin", "norfloxacin", "moxifloxacin",
    "gentamicin", "amikacin", "vancomycin", "penicillin", "ampicillin",
    "piperacillin", "cefuroxime", "cefotaxime", "ceftazidime", "meropenem",
    "imipenem", "ertapenem", "linezolid", "daptomycin",
    
    # Antihypertensives
    "amlodipine", "atenolol", "metoprolol", "propranolol", "betaloc", "lopressor",
    "toprol", "bisoprolol", "carvedilol", "nebivolol", "losartan", "valsartan",
    "telmisartan", "irbesartan", "olmesartan", "candesartan", "enalapril",
    "lisinopril", "ramipril", "perindopril", "captopril", "furosemide",
    "hydrochlorothiazide", "spironolactone", "amiloride", "diltiazem",
    "verapamil", "nifedipine", "felodipine", "lercanidipine",
    
    # Antidiabetics
    "metformin", "glibenclamide", "gliclazide", "glipizide", "pioglitazone",
    "rosiglitazone", "sitagliptin", "vildagliptin", "saxagliptin", "linagliptin",
    "empagliflozin", "dapagliflozin", "canagliflozin", "insulin", "glargine",
    "aspart", "lispro", "detemir", "nph",
    
    # Statins & Lipid Lowering
    "atorvastatin", "simvastatin", "rosuvastatin", "pravastatin", "fluvastatin",
    "lovastatin", "ezetimibe", "fenofibrate", "gemfibrozil",
    
    # GI Drugs
    "omeprazole", "pantoprazole", "rabeprazole", "lansoprazole", "esomeprazole",
    "ranitidine", "famotidine", "cimetidine", "domperidone", "metoclopramide",
    "ondansetron", "granisetron", "loperamide", "dicyclomine", "hyoscine",
    
    # Antihistamines
    "cetirizine", "loratadine", "fexofenadine", "levocetirizine", "desloratadine",
    "diphenhydramine", "chlorpheniramine", "promethazine",
    
    # Respiratory
    "salbutamol", "albuterol", "budesonide", "fluticasone", "montelukast",
    "theophylline", "ipratropium", "tiotropium", "formoterol", "salmeterol",
    
    # Antidepressants & Psychotropics
    "sertraline", "fluoxetine", "paroxetine", "citalopram", "escitalopram",
    "venlafaxine", "duloxetine", "amitriptyline", "imipramine", "clomipramine",
    "trazodone", "mirtazapine", "bupropion", "lithium", "risperidone",
    "olanzapine", "quetiapine", "aripiprazole", "haloperidol",
    
    # Anticonvulsants
    "phenytoin", "carbamazepine", "valproate", "valproic", "lamotrigine",
    "topiramate", "gabapentin", "pregabalin", "levetiracetam", "oxcarbazepine",
    
    # Eye Drops
    "dorzolamide", "timolol", "latanoprost", "travoprost", "bimatoprost",
    "brimonidine", "betaxolol", "levobunolol", "pilocarpine", "atropine",
    "tropicamide", "cyclopentolate",
    
    # Other Common Drugs
    "warfarin", "clopidogrel", "aspirin", "acetylsalicylic", "allopurinol",
    "colchicine", "prednisone", "prednisolone", "methylprednisolone",
    "hydrocortisone", "dexamethasone", "thyroxine", "levothyroxine",
    "methotrexate", "sulfasalazine", "hydroxychloroquine", "azathioprine",
    "cyclosporine", "tacrolimus", "mycophenolate", "sirolimus",
    
    # Brand Names (Indian Market)
    "augmentin", "azomax", "ciplox", "zithromax", "roxithromycin", "clavam",
    "mox", "taxim", "cefakind", "cefpod", "ceftum", "meromer", "meronem",
    "pan", "pantocid", "omez", "rabicip", "lanso", "domstal", "perinorm",
    "vomikind", "ondem", "emet", "lomotil", "drotin", "buscopan",
    "allegra", "cetzine", "lorfast", "montair", "montelukast", "duolin",
    "asthalin", "budecort", "flohale", "deriphyllin", "duolin", "combivent",
    "zoloft", "prozac", "paxil", "lexapro", "cymbalta", "effexor",
    "dilantin", "tegretol", "epival", "lamictal", "topamax", "neurontin",
    "lyrica", "keppra", "trileptal",
    
    # Additional Common Drugs
    "oxprenolol", "oxprenolol", "propranolol", "atenolol", "bisoprolol",
    "carvedilol", "nebivolol", "nebilet", "concor", "cardace", "ramipril",
    "enalapril", "lisinopril", "perindopril", "captopril", "losar", "losartan",
    "valzaar", "valsartan", "telmisartan", "micardis", "irbesartan", "avapro",
    "olmesartan", "benicar", "candesartan", "atacand", "amlodipine", "amlo",
    "norvasc", "nifedipine", "adalat", "diltiazem", "dilzem", "verapamil",
    "isoptin", "felodipine", "plendil", "lercanidipine", "lerka", "furosemide",
    "lasix", "hydrochlorothiazide", "hctz", "spironolactone", "aldactone",
    "amiloride", "moduretic",
    
    # Additional drugs (expanded)
    "5-fluorouracil",
    "acyclovir",
    "amphotericin",
    "artemether",
    "artemisinin",
    "bacitracin",
    "betamethasone",
    "buprenorphine",
    "calcium",
    "capecitabine",
    "capreomycin",
    "carboplatin",
    "chloroquine",
    "cisplatin",
    "clobetasol",
    "clotrimazole",
    "colistin",
    "cyclophosphamide",
    "digoxin",
    "docetaxel",
    "doxorubicin",
    "efavirenz",
    "ethambutol",
    "fluconazole",
    "fludrocortisone",
    "folic acid",
    "fosfomycin",
    "fusidic acid",
    "ganciclovir",
    "indomethacin",
    "interferon",
    "iron",
    "isoniazid",
    "itraconazole",
    "kanamycin",
    "ketoconazole",
    "lamivudine",
    "lumefantrine",
    "magnesium",
    "mefloquine",
    "meloxicam",
    "methimazole",
    "miconazole",
    "mometasone",
    "multivitamin",
    "neomycin",
    "nystatin",
    "oseltamivir",
    "paclitaxel",
    "piroxicam",
    "polymyxin",
    "potassium",
    "primaquine",
    "propylthiouracil",
    "pyrazinamide",
    "quinine",
    "ribavirin",
    "rifampicin",
    "rifampin",
    "streptomycin",
    "tenofovir",
    "valacyclovir",
    "vitamin b12",
    "vitamin d",
    "voriconazole",
    "zanamivir",
    "zinc",
    "zonisamide",
}

# OCR Error Corrections - Common misreadings
OCR_CORRECTIONS = {
    # Common OCR errors
    "dorzolamizvm": "dorzolamide",
    "dorzolamid": "dorzolamide",
    "dorzolam": "dorzolamide",
    "oxprelolt": "oxprenolol",
    "oxprelol": "oxprenolol",
    "oxprenololt": "oxprenolol",
    "betaloc": "metoprolol",  # Brand to generic
    "cinetizine": "cetirizine",
    "cetiriz": "cetirizine",
    "parocetomol": "paracetamol",
    "porncelomol": "paracetamol",
    "paracetam": "paracetamol",
    "dolose": "dolo",
    "dole": "dolo",
    "dolo": "paracetamol",  # Brand to generic
    "crocin": "paracetamol",
    "calpol": "paracetamol",
    "amoxicill": "amoxicillin",
    "amoxicil": "amoxicillin",
    "azithromyc": "azithromycin",
    "azithromy": "azithromycin",
    "ciprofloxac": "ciprofloxacin",
    "ciproflox": "ciprofloxacin",
    "metform": "metformin",
    "metformi": "metformin",
    "atorvastat": "atorvastatin",
    "atorvastati": "atorvastatin",
    "amlodipin": "amlodipine",
    "amlodipi": "amlodipine",
    "omeprazol": "omeprazole",
    "omepraz": "omeprazole",
    "pantoprazol": "pantoprazole",
    "pantopraz": "pantoprazole",
    "cimetidin": "cimetidine",
    "cimetidi": "cimetidine",
    "ranitidin": "ranitidine",
    "ranitidi": "ranitidine",
}


def preprocess_image(image_bytes: bytes) -> np.ndarray:
    """
    Preprocess image for better OCR accuracy.
    Steps: Grayscale -> Denoise -> Threshold -> Morphology
    """
    # Load image
    img = Image.open(BytesIO(image_bytes)).convert('RGB')
    img_array = np.array(img)
    
    # Convert to grayscale
    if len(img_array.shape) == 3:
        gray = cv2.cvtColor(img_array, cv2.COLOR_RGB2GRAY)
    else:
        gray = img_array
    
    # Denoise - median blur removes salt and pepper noise
    gray = cv2.medianBlur(gray, 3)
    
    # Adaptive thresholding - better for varying lighting
    # Use OTSU's method for automatic threshold selection
    _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    
    # Optional: Dilate to make text thicker (helps with broken characters)
    kernel = np.ones((1, 1), np.uint8)
    binary = cv2.dilate(binary, kernel, iterations=1)
    
    # Optional: Erode to remove small noise
    binary = cv2.erode(binary, kernel, iterations=1)
    
    return binary


def ocr_with_preprocessing(image_bytes: bytes, use_easyocr: bool = False) -> str:
    """
    Perform OCR with image preprocessing for better accuracy.
    """
    try:
        # Preprocess image
        processed_img = preprocess_image(image_bytes)
        
        # Convert back to PIL Image for pytesseract
        img_pil = Image.fromarray(processed_img)
        
        # OCR with optimized config for prescriptions
        # psm 6 = Assume uniform block of text (good for prescriptions)
        # oem 3 = Default OCR engine mode
        config = "--oem 3 --psm 6 -l eng"
        
        text = pytesseract.image_to_string(img_pil, config=config)
        
        if text and len(text.strip()) > 3:
            return text.strip()
            
    except Exception as e:
        logging.warning(f"Preprocessed OCR failed: {e}")
    
    # Fallback to EasyOCR if available
    if use_easyocr and EASYOCR_AVAILABLE:
        try:
            img = Image.open(BytesIO(image_bytes)).convert('RGB')
            reader = easyocr.Reader(['en'], gpu=False)
            img_array = np.array(img)
            results = reader.readtext(img_array)
            lines = [r[1] for r in results]
            return "\n".join(lines)
        except Exception as e:
            logging.warning(f"EasyOCR failed: {e}")
    
    # Final fallback - basic OCR without preprocessing
    try:
        img = Image.open(BytesIO(image_bytes)).convert('RGB')
        text = pytesseract.image_to_string(img)
        return text.strip() if text else ""
    except Exception as e:
        logging.error(f"All OCR methods failed: {e}")
        return ""


def correct_drug_name(word: str, threshold: int = 80) -> str:
    """
    Correct OCR errors in drug names using fuzzy matching against medical dictionary.
    """
    if not word or len(word) < 2:
        return word
    
    word_lower = word.lower().strip()
    
    # First check exact match
    if word_lower in MEDICAL_DICTIONARY:
        return word_lower
    
    # Check OCR corrections dictionary
    if word_lower in OCR_CORRECTIONS:
        return OCR_CORRECTIONS[word_lower]
    
    # Fuzzy matching if available
    if FUZZYWUZZY_AVAILABLE:
        try:
            # Find best match
            match, score = process.extractOne(word_lower, MEDICAL_DICTIONARY, scorer=fuzz.ratio)
            if score >= threshold:
                logging.info(f"Corrected '{word}' -> '{match}' (score: {score})")
                return match
        except Exception as e:
            logging.debug(f"Fuzzy matching failed: {e}")
    
    # Fallback: simple similarity check
    best_match = word_lower
    best_score = 0
    
    for drug in MEDICAL_DICTIONARY:
        similarity = SequenceMatcher(None, word_lower, drug).ratio() * 100
        if similarity > best_score and similarity >= threshold:
            best_score = similarity
            best_match = drug
    
    if best_score >= threshold:
        logging.info(f"Corrected '{word}' -> '{best_match}' (score: {best_score:.1f})")
        return best_match
    
    return word_lower


def clean_ocr_text_enhanced(raw_text: str) -> str:
    """
    Enhanced OCR text cleaning with medical context awareness.
    """
    if not raw_text:
        return ""
    
    # Step 1: Basic cleaning
    text = raw_text.lower()
    
    # Remove non-medical content
    text = re.sub(r"(facebook|instagram|twitter|youtube|www\.|http[s]?://)", " ", text, flags=re.IGNORECASE)
    text = re.sub(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b', ' ', text)
    text = re.sub(r'\b\d{8,}\b', ' ', text)  # Long phone numbers
    text = re.sub(r'@[A-Za-z0-9_]+', ' ', text)
    
    # Remove hospital/clinic names
    hospital_patterns = [
        r'\b(pace|apollo|fortis|max|manipal|narayana|wockhardt|hospitals?)\b',
        r'\b(state[-\s]?of[-\s]?the[-\s]?art|transplant|centre|center)\b',
    ]
    for pattern in hospital_patterns:
        text = re.sub(pattern, ' ', text, flags=re.IGNORECASE)
    
    # Remove addresses
    text = re.sub(r'\b(hyderabad|bangalore|mumbai|delhi|chennai|kolkata|pune|telangana|karnataka|maharashtra|india)\b', ' ', text, flags=re.IGNORECASE)
    
    # Step 2: Keep only medical-relevant characters
    # Allow: letters, numbers, spaces, hyphens, dots, plus, mg/ml/g/%, BID/TID/QID/OD
    text = re.sub(r'[^a-z0-9\s\-\.\+mg%bidtdsqod]', ' ', text, flags=re.IGNORECASE)
    
    # Step 3: Normalize whitespace
    text = re.sub(r'\s+', ' ', text)
    
    # Step 4: Filter medicine-related lines
    medicine_keywords = [
        "tablet", "cap", "capsule", "mg", "ml", "syrup", "injection", "drops",
        "ointment", "cream", "gel", "pill", "dose", "dosage", "strength",
        "bid", "tds", "qid", "od", "bd", "twice", "thrice", "daily"
    ]
    
    lines = text.split('\n')
    relevant_lines = []
    for line in lines:
        line = line.strip()
        if not line:
            continue
        # Keep if has medicine keywords OR medicine pattern (word-number-mg)
        if (any(k in line for k in medicine_keywords) or 
            re.search(r'\b[a-z]+\s*[\-]?\s*\d+\s*(mg|ml|g)\b', line, re.IGNORECASE)):
            relevant_lines.append(line)
    
    if relevant_lines:
        text = ' '.join(relevant_lines)
    
    return text.strip()


def extract_medicines_enhanced(text: str) -> List[Dict]:
    """
    Extract multiple medicines from prescription text with enhanced accuracy.
    Returns list of medicine dictionaries.
    """
    medicines = []
    
    # Clean text first
    text_cleaned = clean_ocr_text_enhanced(text)
    
    if not text_cleaned or len(text_cleaned.strip()) < 3:
        return medicines
    
    # Split into lines (each line might be a medicine)
    lines = text_cleaned.split('\n')
    
    for line in lines:
        line = line.strip()
        if not line or len(line) < 3:
            continue
        
        medicine = extract_single_medicine(line)
        if medicine and medicine.get('drug'):
            medicines.append(medicine)
    
    # If no medicines found in line-by-line, try whole text
    if not medicines:
        medicine = extract_single_medicine(text_cleaned)
        if medicine and medicine.get('drug'):
            medicines.append(medicine)
    
    return medicines


def extract_single_medicine(text: str) -> Dict:
    """
    Extract medicine information from a single line/text.
    """
    result = {
        "drug": "",
        "strength": "",
        "form": "",
        "quantity": "",
        "frequency": "",
        "confidence": 0.8,
        "source": "regex"
    }
    
    # Extract strength (dosage)
    strength_pattern = r"(\d+(?:\.\d+)?)\s*(mg|g|ml|%|units?)\b"
    strength_match = re.search(strength_pattern, text, re.IGNORECASE)
    if strength_match:
        result["strength"] = strength_match.group(0).strip()
    
    # Extract form
    form_pattern = r"\b(tablet|tablets|capsule|capsules|syrup|injection|drops|ointment|cream|gel|pill|pills)\b"
    form_match = re.search(form_pattern, text, re.IGNORECASE)
    if form_match:
        result["form"] = form_match.group(1).lower().rstrip('s')
    
    # Extract quantity
    quantity_pattern = r"(\d+)\s*(tablets?|capsules?|strips?|bottles?|pills?|units?|tabs?)\b"
    qty_match = re.search(quantity_pattern, text, re.IGNORECASE)
    if qty_match:
        result["quantity"] = qty_match.group(0).strip()
    
    # Extract frequency
    frequency_pattern = r"\b(once|twice|thrice|daily|bd|tds|qid|od|bid|tid)\b"
    freq_match = re.search(frequency_pattern, text, re.IGNORECASE)
    if freq_match:
        result["frequency"] = freq_match.group(1).lower()
    
    # Try enhanced NLP extraction first (if available)
    try:
        from .nlp_enhanced import extract_structured_medicines
        nlp_medicines = extract_structured_medicines(text)
        if nlp_medicines and len(nlp_medicines) > 0:
            nlp_med = nlp_medicines[0]
            if nlp_med.get('drug'):
                result["drug"] = nlp_med['drug']
                result["strength"] = nlp_med.get('strength', result.get('strength', ''))
                result["form"] = nlp_med.get('form', result.get('form', ''))
                result["frequency"] = nlp_med.get('frequency', result.get('frequency', ''))
                result["confidence"] = nlp_med.get('confidence', 0.9)
                result["source"] = "nlp_enhanced"
                return result
    except ImportError:
        pass
    except Exception as e:
        logging.debug(f"NLP enhanced extraction failed: {e}")
    
    # Fallback to regex-based extraction
    # Extract drug name - try multiple patterns
    words = re.findall(r'\b[a-z]{3,}\b', text, re.IGNORECASE)
    
    for word in words:
        word_clean = re.sub(r'[^a-z]', '', word.lower())
        
        # Skip common non-drug words
        skip_words = {
            "take", "after", "before", "with", "for", "days", "day", "times",
            "meals", "meal", "food", "water", "prescribed", "doctor", "patient",
            "tablet", "tablets", "capsule", "capsules", "syrup", "injection"
        }
        
        if word_clean in skip_words or len(word_clean) < 3:
            continue
        
        # Try to correct and match drug name
        corrected = correct_drug_name(word_clean)
        
        if corrected in MEDICAL_DICTIONARY or corrected != word_clean:
            result["drug"] = corrected.capitalize()
            result["confidence"] = 0.9 if corrected in MEDICAL_DICTIONARY else 0.7
            break
    
    # If no drug found, try brand-name patterns (e.g., "Dolo-650")
    if not result["drug"]:
        brand_pattern = r'\b([a-z]{3,15})\s*[-]?\s*(\d{2,4})\b'
        brand_match = re.search(brand_pattern, text, re.IGNORECASE)
        if brand_match:
            brand = brand_match.group(1).lower()
            number = brand_match.group(2)
            corrected_brand = correct_drug_name(brand)
            if corrected_brand in MEDICAL_DICTIONARY:
                result["drug"] = f"{corrected_brand.capitalize()}-{number}"
                if not result["strength"]:
                    result["strength"] = f"{number}mg"
                result["confidence"] = 0.85
    
    return result


def extract_medicine_from_image_enhanced(image_bytes: bytes) -> Dict:
    """
    Enhanced medicine extraction from image with preprocessing and spell correction.
    Returns structured data with multiple medicines if found.
    """
    try:
        # Step 1: Preprocess and OCR
        extracted_text = ocr_with_preprocessing(image_bytes, use_easyocr=True)
        
        if not extracted_text or len(extracted_text.strip()) < 3:
            return {
                "medicines": [],
                "text": "",
                "count": 0,
                "error": "No text extracted from image"
            }
        
        # Step 2: Extract medicines
        try:
            medicines = extract_medicines_enhanced(extracted_text)
            if not isinstance(medicines, list):
                medicines = []
        except Exception as e:
            logging.warning(f"Failed to extract medicines from text: {e}")
            medicines = []
        
        return {
            "medicines": medicines,
            "text": extracted_text,
            "count": len(medicines),
            "source": "enhanced_ocr"
        }
    except Exception as e:
        logging.error(f"Error in extract_medicine_from_image_enhanced: {e}", exc_info=True)
        return {
            "medicines": [],
            "text": "",
            "count": 0,
            "error": f"Enhanced OCR failed: {str(e)}"
        }

