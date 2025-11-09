"""
OCR text sanitizer & noise filters
Enhanced cleaning functions for prescription text
"""
import re
from typing import str


def clean_ocr_text(raw_text: str) -> str:
    """
    Clean OCR text - removes social media, URLs, phone numbers, and non-medical junk
    """
    if not raw_text:
        return ""
    
    # Lowercase for consistency
    text = raw_text.lower()
    
    # Remove social media handles, URLs, and websites
    text = re.sub(r"(facebook|instagram|twitter|koo|youtube|you tube|pacehospital\.com|www\.|http[s]?://)", " ", text, flags=re.IGNORECASE)
    
    # Remove email addresses
    text = re.sub(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b', ' ', text)
    
    # Remove phone numbers (long sequences of digits)
    text = re.sub(r'\b\d{8,}\b', ' ', text)
    
    # Remove social media handles (@username)
    text = re.sub(r'@[A-Za-z0-9_]+', ' ', text)
    
    # Remove hospital/clinic names and branding
    hospital_patterns = [
        r'\b(pace|apollo|fortis|max|manipal|narayana|wockhardt|hospitals?|hospital)\b',
        r'\b(state[-\s]?of[-\s]?the[-\s]?art|transplant|centre|center)\b',
        r'\b(liver|kidney)\s+(transplant|centre|center)\b'
    ]
    for pattern in hospital_patterns:
        text = re.sub(pattern, ' ', text, flags=re.IGNORECASE)
    
    # Remove addresses (city names, states, countries)
    text = re.sub(r'\b(hyderabad|bangalore|mumbai|delhi|chennai|kolkata|pune|telangana|karnataka|maharashtra|india|usa|uk)\b', ' ', text, flags=re.IGNORECASE)
    
    # Remove non-ASCII characters (keep only English)
    text = re.sub(r'[^\x00-\x7F]+', ' ', text)
    
    # Replace special characters with space (keep hyphens, dots, plus for medicine names)
    text = re.sub(r'[^a-z0-9\s\-\.\+mg]', ' ', text)
    
    # Collapse multiple spaces
    text = re.sub(r'\s+', ' ', text)
    
    return text.strip()


def filter_medicine_lines(text: str) -> str:
    """Keep only lines mentioning medicine-related terms"""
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
        # Keep line if it has medicine keywords OR looks like medicine pattern
        if any(k in line for k in medicine_keywords) or re.search(r'\b[a-z]+\s*[\-]?\s*\d+\s*(mg|ml|g)\b', line):
            relevant_lines.append(line)
    
    return ' '.join(relevant_lines) if relevant_lines else text.strip()

