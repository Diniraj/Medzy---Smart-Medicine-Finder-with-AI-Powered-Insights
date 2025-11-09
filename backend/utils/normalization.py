"""
Fix OCR misspells; unit standardizer
Common OCR error corrections and normalization
"""
import re
from typing import Dict


# Common OCR error corrections
OCR_CORRECTIONS = {
    "parocetomol": "paracetamol",
    "porncelomol": "paracetamol",
    "dolose": "dolo",
    "dole": "dolo",
    "dorzolamizvm": "dorzolamide",
    "cinetizine": "cetirizine",
    "oxprelolt": "oxprenolol",
    "betaloc": "metoprolol"
}


def fix_ocr_errors(text: str) -> str:
    """Fix common OCR errors in medicine names"""
    text_lower = text.lower()
    for error, correct in OCR_CORRECTIONS.items():
        if error in text_lower:
            text = text.replace(error, correct)
            text = text.replace(error.capitalize(), correct.capitalize())
    return text


def normalize_drug_name(drug: str) -> str:
    """Normalize drug name - fix OCR errors and remove stray punctuation"""
    if not drug:
        return ""
    
    drug_lower = drug.lower()
    # Apply OCR corrections
    for error, correct in OCR_CORRECTIONS.items():
        if error in drug_lower:
            drug = drug.replace(error, correct)
            drug = drug.replace(error.capitalize(), correct.capitalize())
    
    # Remove stray punctuation (keep hyphens for brand names like "Dolo-650")
    drug = re.sub(r'[^a-zA-Z0-9\-\s]', '', drug)
    return drug.strip().title() if drug else ""


def normalize_strength(strength: str) -> str:
    """Normalize strength - remove non-numeric and non-unit characters"""
    if not strength:
        return ""
    # Keep digits, mg, ml, g, %
    strength = re.sub(r'[^0-9\.\smg%]', '', strength, flags=re.IGNORECASE)
    return strength.strip()


def normalize_form(form: str) -> str:
    """Normalize form - remove stray punctuation"""
    if not form:
        return ""
    form = form.lower()
    form = re.sub(r'[^a-z]', '', form)
    return form.strip()


def normalize_entities(entities: Dict) -> Dict:
    """Post-processing: Normalize extracted entities"""
    if not entities:
        return entities
    
    # Normalize drug name
    if entities.get("drug"):
        entities["drug"] = normalize_drug_name(entities["drug"])
    
    # Normalize strength
    if entities.get("strength"):
        entities["strength"] = normalize_strength(entities["strength"])
    
    # Normalize form
    if entities.get("form"):
        entities["form"] = normalize_form(entities["form"])
    
    return entities


def standardize_unit(value: str) -> str:
    """Standardize units (mg, ml, g)"""
    if not value:
        return ""
    
    value_lower = value.lower()
    # Convert common variations
    if 'milligram' in value_lower or 'milligrams' in value_lower:
        value = re.sub(r'milligrams?', 'mg', value, flags=re.IGNORECASE)
    if 'milliliter' in value_lower or 'milliliters' in value_lower:
        value = re.sub(r'milliliters?', 'ml', value, flags=re.IGNORECASE)
    if 'gram' in value_lower and 'milli' not in value_lower:
        value = re.sub(r'\bgrams?\b', 'g', value, flags=re.IGNORECASE)
    
    return value.strip()

