from io import BytesIO
from PIL import Image
import pytesseract
import logging
import numpy as np
import re
from typing import Dict, Optional, List

try:
    import easyocr
except Exception:
    easyocr = None

try:
    import cv2
    CV2_AVAILABLE = True
except ImportError:
    CV2_AVAILABLE = False
    logging.warning("OpenCV not available - image preprocessing disabled")

# Import enhanced OCR functions
try:
    from .ocr_enhanced import (
        ocr_with_preprocessing,
        correct_drug_name,
        extract_medicines_enhanced,
        MEDICAL_DICTIONARY,
        OCR_CORRECTIONS
    )
    ENHANCED_OCR_AVAILABLE = True
except ImportError:
    ENHANCED_OCR_AVAILABLE = False
    logging.warning("Enhanced OCR not available - using basic OCR")

# Try to import NLP model support (optional)
try:
    from .nlp import extract_drug_entities
    NLP_AVAILABLE = True
except ImportError:
    NLP_AVAILABLE = False


def ocr_extract_text(image_bytes: bytes) -> str:
    """Extract text from image bytes using pytesseract with EasyOCR fallback.

    Processing is local-only to preserve privacy.
    """
    img = Image.open(BytesIO(image_bytes)).convert('RGB')

    # Try pytesseract first
    try:
        text = pytesseract.image_to_string(img)
        if text and len(text.strip()) > 3:
            return text
    except Exception as e:
        logging.debug('pytesseract failed: %s', e)

    # Fallback to EasyOCR if available
    if easyocr:
        try:
            reader = easyocr.Reader(['en'], gpu=False)
            # Convert PIL Image to numpy array for EasyOCR
            img_array = np.array(img)
            results = reader.readtext(img_array)
            lines = [r[1] for r in results]
            return "\n".join(lines)
        except Exception as e:
            logging.debug('EasyOCR failed: %s', e)

    return ""


def clean_ocr_text(raw_text: str) -> str:
    """
    Clean OCR text - removes social media, URLs, phone numbers, and non-medical junk
    This is the FIRST step before NLP processing
    """
    if not raw_text:
        return ""
    
    # 1. Lowercase for consistency
    text = raw_text.lower()
    
    # 2. Remove social media handles, URLs, and websites
    text = re.sub(r"(facebook|instagram|twitter|koo|youtube|you tube|pacehospital\.com|www\.|http[s]?://)", " ", text, flags=re.IGNORECASE)
    
    # 3. Remove email addresses
    text = re.sub(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b', ' ', text)
    
    # 4. Remove phone numbers (long sequences of digits)
    text = re.sub(r'\b\d{8,}\b', ' ', text)  # Remove 8+ digit sequences
    
    # 5. Remove social media handles (@username)
    text = re.sub(r'@[A-Za-z0-9_]+', ' ', text)
    
    # 6. Remove hospital/clinic names and branding
    hospital_patterns = [
        r'\b(pace|apollo|fortis|max|manipal|narayana|wockhardt|hospitals?|hospital)\b',
        r'\b(state[-\s]?of[-\s]?the[-\s]?art|transplant|centre|center)\b',
        r'\b(liver|kidney)\s+(transplant|centre|center)\b'
    ]
    for pattern in hospital_patterns:
        text = re.sub(pattern, ' ', text, flags=re.IGNORECASE)
    
    # 7. Remove addresses (city names, states, countries)
    text = re.sub(r'\b(hyderabad|bangalore|mumbai|delhi|chennai|kolkata|pune|telangana|karnataka|maharashtra|india|usa|uk)\b', ' ', text, flags=re.IGNORECASE)
    
    # 8. Remove non-ASCII characters (Kannada, Hindi, etc.) - keep only English
    text = re.sub(r'[^\x00-\x7F]+', ' ', text)
    
    # 9. Replace special characters with space (keep hyphens, dots, plus for medicine names)
    text = re.sub(r'[^a-z0-9\s\-\.\+mg]', ' ', text)
    
    # 10. Collapse multiple spaces
    text = re.sub(r'\s+', ' ', text)
    
    # 11. Optional: Keep only lines mentioning medicine-related terms
    medicine_keywords = [
        "tablet", "cap", "capsule", "mg", "ml", "syrup", "paracetamol", "dolo",
        "injection", "drops", "ointment", "cream", "gel", "pill", "pills",
        "dose", "dosage", "strength", "bid", "tds", "qid", "od", "bd"
    ]
    lines = text.split('\n')
    relevant_lines = []
    for line in lines:
        line = line.strip()
        if not line:
            continue
        # Keep line if it has medicine keywords OR looks like medicine pattern (word-number or number-mg)
        if any(k in line for k in medicine_keywords) or re.search(r'\b[a-z]+\s*[\-]?\s*\d+\s*(mg|ml|g)\b', line):
            relevant_lines.append(line)
    
    # If we filtered lines, use them; otherwise use full cleaned text
    if relevant_lines:
        text = ' '.join(relevant_lines)
    else:
        text = text.strip()
    
    return text.strip()


def normalize_entities(entities: Dict) -> Dict:
    """
    Post-processing: Normalize extracted entities
    Fixes OCR errors and removes stray punctuation
    """
    if not entities:
        return entities
    
    # Common OCR error corrections
    ocr_corrections = {
        "parocetomol": "paracetamol",
        "porncelomol": "paracetamol",
        "dolose": "dolo",
        "dole": "dolo",
        "dorzolamizvm": "dorzolamide",
        "cinetizine": "cetirizine",
        "oxprelolt": "oxprenolol",
        "betaloc": "metoprolol"
    }
    
    # Normalize drug name
    if entities.get("drug"):
        drug = entities["drug"].lower()
        # Apply OCR corrections
        for error, correct in ocr_corrections.items():
            if error in drug:
                drug = drug.replace(error, correct)
        # Remove stray punctuation (keep hyphens for brand names like "Dolo-650")
        drug = re.sub(r'[^a-zA-Z0-9\-\s]', '', drug)
        entities["drug"] = drug.strip().title() if drug else ""
    
    # Normalize strength
    if entities.get("strength"):
        strength = entities["strength"]
        # Remove non-numeric and non-unit characters (keep digits, mg, ml, g, %)
        strength = re.sub(r'[^0-9\.\smg%]', '', strength, flags=re.IGNORECASE)
        entities["strength"] = strength.strip()
    
    # Normalize form
    if entities.get("form"):
        form = entities["form"].lower()
        # Remove stray punctuation
        form = re.sub(r'[^a-z]', '', form)
        entities["form"] = form.strip()
    
    return entities


def extract_medicine_from_text(text: str) -> Dict:
    """
    Extract medicine information from text with improved cleaning and error correction.
    Returns structured data: drug, strength, form, quantity, frequency, confidence, source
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
    
    # STEP 1: Clean OCR text FIRST (pre-processing)
    text_cleaned = clean_ocr_text(text)
    
    if not text_cleaned or len(text_cleaned.strip()) < 3:
        logging.warning(f"OCR text too short after cleaning, original length: {len(text)}")
        return result
    
    # Use cleaned text for all further processing
    text = text_cleaned
    
    # Common words to skip (prescription instructions, not medicine names)
    skip_words = {
        "take", "after", "before", "with", "for", "days", "day", "times", "time", 
        "meals", "meal", "food", "water", "twice", "once", "thrice", "daily",
        "morning", "evening", "night", "bedtime", "bd", "tds", "qid", "od",
        "prescribed", "doctor", "dr", "patient", "name", "age", "date",
        "prescription", "rx", "tablet", "tablets", "capsule", "capsules",
        "syrup", "injection", "drops", "ointment", "cream", "gel",
        "mg", "g", "ml", "kg", "dose", "dosage", "strength", "quantity"
    }
    
    # Remove non-ASCII characters
    text = re.sub(r'[^\x00-\x7F]+', ' ', text)
    
    # Extract strength (dosage) - look for patterns like "650mg", "500 mg", "650"
    strength_pattern = r"(\d+(?:\.\d+)?)\s*(mg|g|ml|%|units?)\b"
    strength_match = re.search(strength_pattern, text, re.IGNORECASE)
    if strength_match:
        result["strength"] = strength_match.group(0).strip()
    else:
        # Also look for standalone numbers that might be strength (e.g., "650" in "Dolo-650")
        standalone_strength = re.search(r'\b(?:dolo|paracetamol|acetaminophen)[\s-]?(\d{2,4})\b', text, re.IGNORECASE)
        if standalone_strength:
            result["strength"] = standalone_strength.group(1) + "mg"
    
    # Extract quantity
    quantity_pattern = r"(\d+)\s*(tablets?|capsules?|strips?|bottles?|pills?|units?)\b"
    qty_match = re.search(quantity_pattern, text, re.IGNORECASE)
    if qty_match:
        result["quantity"] = qty_match.group(0).strip()
    
    # Extract form (tablet, capsule, etc.)
    form_pattern = r"\b(tablet|tablets|capsule|capsules|syrup|injection|drops|ointment|cream|gel|pill|pills)\b"
    form_match = re.search(form_pattern, text, re.IGNORECASE)
    if form_match:
        result["form"] = form_match.group(1).lower()
        if result["form"].endswith('s'):
            result["form"] = result["form"][:-1]  # Remove plural
    
    # Extract frequency
    frequency_pattern = r"\b(once|twice|thrice|daily|bd|tds|qid|od|after|before)\s*(?:meals?|food|meal)?\b"
    freq_match = re.search(frequency_pattern, text, re.IGNORECASE)
    if freq_match:
        result["frequency"] = freq_match.group(1).lower()
    
    # Extract medicine name - prioritize brand names with numbers (e.g., "Dolo-650")
    valid_brands = ['dolo', 'crocin', 'calpol', 'combiflam', 'paracetamol', 'betaloc', 'lopressor', 'toprol']
    
    # First, try to find known brand names with numbers
    for brand_name in valid_brands:
        brand_pattern = rf'\b({brand_name})\s*-?\s*(\d{{2,4}}[A-Za-z]?)\b'
        brand_match = re.search(brand_pattern, text, re.IGNORECASE)
        if brand_match:
            brand = brand_match.group(1)
            number = brand_match.group(2)
            result["drug"] = f"{brand.capitalize()}-{number}"
            # If strength not found, use the number from brand name
            if not result["strength"]:
                number_only = re.sub(r'[A-Za-z]', '', number)
                if number_only:
                    result["strength"] = f"{number_only}mg"
            break
    
    # If no known brand found, try generic brand pattern
    if not result["drug"]:
        brand_patterns = [
            r'\b([A-Za-z]{2,15})\s*-?\s*(\d{2,4}[A-Za-z]?)\b',  # "Dolo-650" or "Dolo 650"
            r'\b([A-Za-z]{2,15})(\d{2,4}[A-Za-z]?)\b',  # "Dolo650" (no space/hyphen)
        ]
        
        for pattern in brand_patterns:
            brand_with_number = re.search(pattern, text, re.IGNORECASE)
            if brand_with_number:
                brand = brand_with_number.group(1)
                number = brand_with_number.group(2)
                brand_lower = brand.lower()
                if (brand_lower not in skip_words and 
                    len(brand) >= 2 and 
                    brand.isalpha() and
                    (brand_lower in valid_brands or (len(brand) >= 4 and brand[0].isupper()))):
                    result["drug"] = f"{brand}-{number}"
                    if not result["strength"]:
                        number_only = re.sub(r'[A-Za-z]', '', number)
                        if number_only:
                            result["strength"] = f"{number_only}mg"
                    break
    
    # Try NLP model (optional enhancement)
    if not result["drug"] and NLP_AVAILABLE:
        try:
            nlp_entities = extract_drug_entities(text)
            if nlp_entities:
                # Use the first drug entity found
                for ent in nlp_entities:
                    if ent.get('label') in ['DRUG', 'MEDICINE'] or 'drug' in ent.get('label', '').lower():
                        result["drug"] = ent.get('text', '').strip()
                        result["confidence"] = 0.9
                        result["source"] = "nlp_model"
                        break
        except Exception as e:
            logging.debug(f"NLP extraction failed: {e}")
    
    # If still no drug found, extract from common medicine names
    if not result["drug"]:
        common_medicines = {
            "paracetamol", "acetaminophen", "amoxicillin", "azithromycin", "ciprofloxacin",
            "metformin", "atorvastatin", "amlodipine", "omeprazole", "pantoprazole",
            "dolo", "crocin", "calpol", "combiflam", "diclofenac", "ibuprofen",
            "aspirin", "levofloxacin", "cefixime", "ceftriaxone", "doxycycline"
        }
        
        words = text.split()
        for word in words:
            word_lower = re.sub(r'[^a-zA-Z]', '', word).lower()
            if word_lower in common_medicines:
                result["drug"] = word_lower.capitalize()
                break
    
    # STEP 2: Post-processing - Normalize entities
    result = normalize_entities(result)
    
    return result


def extract_medicine_from_image(image_bytes: bytes) -> Dict:
    """
    Extract medicine information from image using enhanced OCR pipeline.
    Returns structured data with drug, strength, form, quantity, frequency, confidence, source.
    Now supports multiple medicines extraction.
    """
    try:
        # Try enhanced OCR first (with preprocessing and spell correction)
        if ENHANCED_OCR_AVAILABLE:
            try:
                from .ocr_enhanced import extract_medicine_from_image_enhanced
                enhanced_result = extract_medicine_from_image_enhanced(image_bytes)
                
                # Check if we got a valid result (even if no medicines found, text might be extracted)
                if enhanced_result and isinstance(enhanced_result, dict):
                    # If we have medicines, return the first one with all medicines included
                    if enhanced_result.get('medicines') and isinstance(enhanced_result.get('medicines'), list) and len(enhanced_result['medicines']) > 0:
                        # Return first medicine for backward compatibility, but include all
                        first_med = dict(enhanced_result['medicines'][0])  # Create a copy
                        first_med['medicines'] = enhanced_result['medicines']  # Include all medicines
                        first_med['extracted_text'] = enhanced_result.get('text', '')
                        first_med['source'] = 'enhanced_ocr'
                        first_med['count'] = enhanced_result.get('count', 0)
                        return first_med
                    elif enhanced_result.get('text'):
                        # We have text but no medicines extracted - still return it
                        return {
                            "drug": "",
                            "strength": "",
                            "form": "",
                            "quantity": "",
                            "frequency": "",
                            "confidence": 0.0,
                            "source": "enhanced_ocr",
                            "extracted_text": enhanced_result.get('text', ''),
                            "medicines": enhanced_result.get('medicines', []),
                            "count": enhanced_result.get('count', 0)
                        }
            except Exception as e:
                logging.warning(f"Enhanced OCR failed, falling back to basic OCR: {e}", exc_info=True)
        
        # Fallback to basic OCR
        try:
            img = Image.open(BytesIO(image_bytes)).convert('RGB')
        except Exception as e:
            logging.error(f"Failed to open image: {e}")
            return {
                "drug": "",
                "strength": "",
                "form": "",
                "quantity": "",
                "frequency": "",
                "confidence": 0.0,
                "source": "error",
                "extracted_text": "",
                "error": f"Failed to open image: {str(e)}"
            }
        
        extracted_text = ""
        
        # Try preprocessed OCR if OpenCV available
        if CV2_AVAILABLE:
            try:
                processed_img = preprocess_image(image_bytes)
                if processed_img is not None:
                    img_pil = Image.fromarray(processed_img)
                    config = "--oem 3 --psm 6 -l eng"  # Optimized for prescriptions
                    text = pytesseract.image_to_string(img_pil, config=config)
                    if text and len(text.strip()) > 3:
                        extracted_text = text.strip()
                        logging.info(f"Preprocessed OCR success, text length: {len(text)}")
                        result = extract_medicine_from_text(text)
                        result["source"] = "tesseract_preprocessed"
                        result["confidence"] = 0.88
                        result["extracted_text"] = extracted_text
                        return result
            except Exception as e:
                logging.debug(f"Preprocessed OCR failed: {e}")
        
        # Try basic Tesseract OCR
        try:
            text = pytesseract.image_to_string(img)
            if text and len(text.strip()) > 3:
                extracted_text = text.strip()
                logging.info(f"Tesseract OCR success, text length: {len(text)}")
                result = extract_medicine_from_text(text)
                result["source"] = "tesseract"
                result["confidence"] = 0.85
                result["extracted_text"] = extracted_text
                return result
        except Exception as e:
            logging.warning(f"Tesseract failed: {e}")
        
        # Fallback to EasyOCR
        if easyocr:
            try:
                reader = easyocr.Reader(['en'], gpu=False)
                img_array = np.array(img)
                results = reader.readtext(img_array)
                lines = [r[1] for r in results]
                text = "\n".join(lines)
                
                if text and len(text.strip()) > 3:
                    extracted_text = text.strip()
                    logging.info(f"EasyOCR success, text length: {len(text)}")
                    result = extract_medicine_from_text(text)
                    result["source"] = "easyocr"
                    result["confidence"] = 0.80
                    result["extracted_text"] = extracted_text
                    return result
            except Exception as e:
                logging.warning(f"EasyOCR failed: {e}")
        
        # If all OCR methods failed but we have some text, return it
        if extracted_text:
            return {
                "drug": "",
                "strength": "",
                "form": "",
                "quantity": "",
                "frequency": "",
                "confidence": 0.0,
                "source": "tesseract",
                "extracted_text": extracted_text,
                "medicines": [],
                "count": 0
            }
        
        # If all OCR methods failed
        logging.error("All OCR methods failed - no text extracted")
        return {
            "drug": "",
            "strength": "",
            "form": "",
            "quantity": "",
            "frequency": "",
            "confidence": 0.0,
            "source": "error",
            "extracted_text": "",
            "medicines": [],
            "count": 0,
            "error": "All OCR methods failed. Please ensure Tesseract or EasyOCR is installed and the image contains readable text."
        }
    except Exception as e:
        logging.error(f"Unexpected error in extract_medicine_from_image: {e}", exc_info=True)
        return {
            "drug": "",
            "strength": "",
            "form": "",
            "quantity": "",
            "frequency": "",
            "confidence": 0.0,
            "source": "error",
            "extracted_text": "",
            "medicines": [],
            "count": 0,
            "error": f"Unexpected error during OCR processing: {str(e)}"
        }
