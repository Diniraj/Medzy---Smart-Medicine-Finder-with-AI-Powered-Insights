import logging
from typing import List, Dict
from pathlib import Path

import spacy


def load_med7_or_fallback():
    """
    Load the best available NLP model in priority order:
    1. Custom trained model (if available)
    2. Med7 model (if available)
    3. en_core_web_sm (fallback)
    4. Blank English model (last resort)
    """
    # Try custom trained model first
    custom_model_path = Path(__file__).parent.parent / "models" / "med7_custom"
    if custom_model_path.exists():
        try:
            nlp = spacy.load(str(custom_model_path))
            logging.info("✅ Loaded custom trained NLP model")
            return nlp
        except Exception as e:
            logging.debug(f"Failed to load custom model: {e}")
    
    # Try Med7 models
    candidates = [
        'en_core_med7_lg',
        'en_core_med7_md',
        'en_core_med7_sm',
        'med7',
    ]
    for name in candidates:
        try:
            nlp = spacy.load(name)
            logging.info(f"✅ Loaded {name} model")
            return nlp
        except Exception:
            continue
    
    # Try en_core_web_sm
    try:
        nlp = spacy.load('en_core_web_sm')
        logging.info("✅ Loaded en_core_web_sm model")
        return nlp
    except Exception:
        pass
    
    # Last resort: blank English model
    logging.warning("Using blank English model - limited NER capabilities")
    return spacy.blank('en')


_NLP = load_med7_or_fallback()


def extract_drug_entities(text: str) -> List[Dict]:
    """Extract medicine-like entities from text using spaCy NER (Med7 preferred).

    Returns list of {text, label, start, end}
    """
    doc = _NLP(text)
    ents = []
    # If Med7 is present it will include DRUG, STRENGTH etc.
    if doc.ents:
        for e in doc.ents:
            ents.append({'text': e.text, 'label': e.label_, 'start': e.start_char, 'end': e.end_char})
    else:
        # Fallback heuristic: split lines and take capitalized words and common drug suffixes
        lines = [l.strip() for l in text.splitlines() if l.strip()]
        for ln in lines:
            parts = ln.split()
            for p in parts:
                if len(p) > 2 and any(suffix in p.lower() for suffix in ['ol', 'ine', 'azole', 'cin', 'pril', 'sartan', 'statin', 'cillin']):
                    ents.append({'text': p, 'label': 'DRUG', 'start': ln.find(p), 'end': ln.find(p) + len(p)})
    return ents
