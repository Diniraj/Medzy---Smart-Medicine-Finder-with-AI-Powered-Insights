"""
Enhanced NLP Module with Custom Trained Model
Improved drug entity recognition from prescription text
"""

import spacy
import logging
from typing import List, Dict, Optional
from pathlib import Path

logging.basicConfig(level=logging.INFO)

# Try to load custom trained model
CUSTOM_MODEL_PATH = Path(__file__).parent.parent / "models" / "med7_custom"

def load_enhanced_nlp_model():
    """
    Load the best available NLP model in priority order:
    1. Custom trained model (if available)
    2. Med7 model (if available)
    3. en_core_web_sm (fallback)
    4. Blank English model (last resort)
    """
    # Try custom trained model first
    if CUSTOM_MODEL_PATH.exists():
        try:
            nlp = spacy.load(str(CUSTOM_MODEL_PATH))
            logging.info("✅ Loaded custom trained NLP model")
            return nlp
        except Exception as e:
            logging.warning(f"Failed to load custom model: {e}")
    
    # Try Med7 model
    try:
        nlp = spacy.load("en_core_med7_lg")
        logging.info("✅ Loaded Med7 model")
        return nlp
    except OSError:
        try:
            nlp = spacy.load("en_core_med7_md")
            logging.info("✅ Loaded Med7 medium model")
            return nlp
        except OSError:
            logging.debug("Med7 model not available")
    
    # Try en_core_web_sm
    try:
        nlp = spacy.load("en_core_web_sm")
        logging.info("✅ Loaded en_core_web_sm model")
        return nlp
    except OSError:
        logging.warning("en_core_web_sm not available")
    
    # Last resort: blank model
    nlp = spacy.blank("en")
    logging.warning("Using blank English model - limited NER capabilities")
    return nlp


# Load model at module level
_NLP = load_enhanced_nlp_model()


def extract_drug_entities_enhanced(text: str) -> List[Dict]:
    """
    Enhanced drug entity extraction using trained NLP model.
    Returns structured entities with drug names, strengths, forms, frequencies.
    """
    if not text or len(text.strip()) < 3:
        return []
    
    doc = _NLP(text)
    entities = []
    
    # Extract all entities
    for ent in doc.ents:
        label = ent.label_
        text_clean = ent.text.strip()
        
        # Map labels to our format
        if label in ['DRUG', 'MEDICINE', 'CHEMICAL']:
            entities.append({
                'text': text_clean,
                'label': 'DRUG',
                'start': ent.start_char,
                'end': ent.end_char,
                'confidence': 0.9
            })
        elif label in ['STRENGTH', 'DOSAGE', 'DOSE']:
            entities.append({
                'text': text_clean,
                'label': 'STRENGTH',
                'start': ent.start_char,
                'end': ent.end_char,
                'confidence': 0.85
            })
        elif label in ['FORM', 'ROUTE']:
            entities.append({
                'text': text_clean,
                'label': 'FORM',
                'start': ent.start_char,
                'end': ent.end_char,
                'confidence': 0.8
            })
        elif label in ['FREQUENCY', 'DURATION']:
            entities.append({
                'text': text_clean,
                'label': 'FREQUENCY',
                'start': ent.start_char,
                'end': ent.end_char,
                'confidence': 0.8
            })
    
    # If no entities found, use fallback heuristics
    if not entities:
        entities = extract_drug_entities_fallback(text)
    
    return entities


def extract_drug_entities_fallback(text: str) -> List[Dict]:
    """
    Fallback extraction using pattern matching when NLP model fails.
    """
    import re
    entities = []
    
    # Drug name patterns (capitalized words, common drug suffixes)
    drug_patterns = [
        r'\b([A-Z][a-z]{3,}(?:ol|in|ide|ine|azole|cin|pril|sartan|statin|cillin))\b',
        r'\b([A-Z][a-z]{2,}\s*-\s*\d{2,4})\b',  # Brand names like "Dolo-650"
    ]
    
    for pattern in drug_patterns:
        for match in re.finditer(pattern, text):
            entities.append({
                'text': match.group(1),
                'label': 'DRUG',
                'start': match.start(),
                'end': match.end(),
                'confidence': 0.7
            })
    
    # Strength patterns
    strength_pattern = r'\b(\d+(?:\.\d+)?\s*(?:mg|g|ml|mcg|%|units?))\b'
    for match in re.finditer(strength_pattern, text, re.IGNORECASE):
        entities.append({
            'text': match.group(1),
            'label': 'STRENGTH',
            'start': match.start(),
            'end': match.end(),
            'confidence': 0.8
        })
    
    # Form patterns
    form_pattern = r'\b(tablet|tablets|capsule|capsules|syrup|injection|drops|ointment|cream|gel)\b'
    for match in re.finditer(form_pattern, text, re.IGNORECASE):
        entities.append({
            'text': match.group(1),
            'label': 'FORM',
            'start': match.start(),
            'end': match.end(),
            'confidence': 0.9
        })
    
    # Frequency patterns
    freq_pattern = r'\b(once|twice|thrice|daily|bd|tds|qid|od|bid|tid)\b'
    for match in re.finditer(freq_pattern, text, re.IGNORECASE):
        entities.append({
            'text': match.group(1),
            'label': 'FREQUENCY',
            'start': match.start(),
            'end': match.end(),
            'confidence': 0.9
        })
    
    return entities


def extract_structured_medicines(text: str) -> List[Dict]:
    """
    Extract structured medicine information from text.
    Combines NLP entities with regex patterns for comprehensive extraction.
    """
    entities = extract_drug_entities_enhanced(text)
    
    # Group entities by proximity (same medicine)
    medicines = []
    current_medicine = {}
    
    # Sort entities by position
    entities_sorted = sorted(entities, key=lambda x: x['start'])
    
    for entity in entities_sorted:
        label = entity['label']
        text_val = entity['text']
        
        if label == 'DRUG':
            # Start new medicine
            if current_medicine.get('drug'):
                medicines.append(current_medicine)
            current_medicine = {
                'drug': text_val,
                'strength': '',
                'form': '',
                'quantity': '',
                'frequency': '',
                'confidence': entity.get('confidence', 0.8)
            }
        elif label == 'STRENGTH' and current_medicine:
            current_medicine['strength'] = text_val
        elif label == 'FORM' and current_medicine:
            current_medicine['form'] = text_val.lower().rstrip('s')
        elif label == 'FREQUENCY' and current_medicine:
            current_medicine['frequency'] = text_val.lower()
    
    # Add last medicine
    if current_medicine.get('drug'):
        medicines.append(current_medicine)
    
    return medicines

