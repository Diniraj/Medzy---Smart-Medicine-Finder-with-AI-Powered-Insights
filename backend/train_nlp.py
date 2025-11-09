"""
NLP Model Training Script for Medical Entity Recognition
Trains spaCy model to recognize drug names, dosages, and frequencies from prescription text
"""

import json
import spacy
from spacy.training import Example
from pathlib import Path
import logging
import random
from typing import List, Dict

logging.basicConfig(level=logging.INFO)

# Load training data
TRAINING_DATA_PATH = Path(__file__).parent.parent / "data" / "training_data.json"

def load_training_data() -> List[Dict]:
    """Load training examples from JSON file."""
    if not TRAINING_DATA_PATH.exists():
        logging.warning(f"Training data not found at {TRAINING_DATA_PATH}")
        return []
    
    with open(TRAINING_DATA_PATH, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    return data.get('training_examples', [])


def create_spacy_training_data(examples: List[Dict]) -> List[Example]:
    """
    Convert training examples to spaCy format.
    Format: (text, {"entities": [(start, end, label), ...]})
    """
    training_examples = []
    
    for example in examples:
        text = example.get('text', '').strip()
        if not text:
            continue
        
        medicines = example.get('medicines', [])
        entities = []
        
        for med in medicines:
            drug = med.get('drug', '').lower()
            strength = med.get('strength', '').lower()
            form = med.get('form', '').lower()
            frequency = med.get('frequency', '').lower()
            
            # Find drug name in text
            drug_lower = text.lower()
            if drug in drug_lower:
                start = drug_lower.find(drug)
                end = start + len(drug)
                entities.append((start, end, 'DRUG'))
            
            # Find strength in text
            if strength and strength in drug_lower:
                start = drug_lower.find(strength)
                end = start + len(strength)
                entities.append((start, end, 'STRENGTH'))
            
            # Find form in text
            if form and form in drug_lower:
                start = drug_lower.find(form)
                end = start + len(form)
                entities.append((start, end, 'FORM'))
            
            # Find frequency in text
            if frequency and frequency in drug_lower:
                start = drug_lower.find(frequency)
                end = start + len(frequency)
                entities.append((start, end, 'FREQUENCY'))
        
        if entities:
            # Remove overlapping entities (keep longest)
            entities = sorted(entities, key=lambda x: x[1] - x[0], reverse=True)
            filtered_entities = []
            used_positions = set()
            
            for start, end, label in entities:
                if not any(pos in range(start, end) for pos in used_positions):
                    filtered_entities.append((start, end, label))
                    used_positions.update(range(start, end))
            
            training_examples.append((text, {"entities": filtered_entities}))
    
    return training_examples


def train_ner_model(output_dir: str = "models/med7_custom", n_iter: int = 20):
    """
    Train a custom NER model for medical entity recognition.
    """
    # Load or create model
    try:
        nlp = spacy.load("en_core_web_sm")
        logging.info("Loaded en_core_web_sm model")
    except OSError:
        nlp = spacy.blank("en")
        logging.info("Created blank English model")
    
    # Add NER component if it doesn't exist
    if "ner" not in nlp.pipe_names:
        ner = nlp.add_pipe("ner", last=True)
    else:
        ner = nlp.get_pipe("ner")
    
    # Add labels
    labels = ["DRUG", "STRENGTH", "FORM", "FREQUENCY", "QUANTITY"]
    for label in labels:
        ner.add_label(label)
    
    # Load training data
    examples = load_training_data()
    if not examples:
        logging.error("No training data found!")
        return None
    
    logging.info(f"Loaded {len(examples)} training examples")
    
    # Convert to spaCy format
    training_data = create_spacy_training_data(examples)
    logging.info(f"Created {len(training_data)} training examples")
    
    if not training_data:
        logging.error("No valid training examples created!")
        return None
    
    # Split into train/test (80/20)
    split = int(len(training_data) * 0.8)
    train_data = training_data[:split]
    test_data = training_data[split:]
    
    logging.info(f"Training on {len(train_data)} examples, testing on {len(test_data)}")
    
    # Disable other pipes during training
    other_pipes = [pipe for pipe in nlp.pipe_names if pipe != "ner"]
    
    # Training loop
    with nlp.disable_pipes(*other_pipes):
        optimizer = nlp.resume_training()
        
        for itn in range(n_iter):
            losses = {}
            random.shuffle(train_data)  # Use Python's random.shuffle instead
            
            # Batch the examples
            try:
                # Try spacy.util.minibatch (newer versions)
                batches = spacy.util.minibatch(train_data, size=8)
            except AttributeError:
                # Fallback: manual batching
                batch_size = 8
                batches = [train_data[i:i+batch_size] for i in range(0, len(train_data), batch_size)]
            
            for batch in batches:
                examples = []
                for text, annotations in batch:
                    doc = nlp.make_doc(text)
                    example = Example.from_dict(doc, annotations)
                    examples.append(example)
                
                if examples:
                    nlp.update(examples, drop=0.5, losses=losses, sgd=optimizer)
            
            if itn % 5 == 0:
                logging.info(f"Iteration {itn}, Loss: {losses.get('ner', 0):.4f}")
    
    # Evaluate on test set
    if test_data:
        logging.info("Evaluating on test set...")
        correct = 0
        total = 0
        
        for text, annotations in test_data:
            doc = nlp(text)
            predicted_entities = [(ent.start_char, ent.end_char, ent.label_) for ent in doc.ents]
            true_entities = annotations.get('entities', [])
            
            for pred in predicted_entities:
                if pred in true_entities:
                    correct += 1
                total += 1
        
        if total > 0:
            accuracy = correct / total
            logging.info(f"Test Accuracy: {accuracy:.2%} ({correct}/{total})")
    
    # Save model
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    nlp.to_disk(output_path)
    logging.info(f"✅ Model saved to {output_path}")
    
    return nlp


def expand_training_data():
    """Add more training examples to training_data.json"""
    current_data = load_training_data()
    
    # Additional training examples
    additional_examples = [
        {
            "text": "Metformin 500 mg 1 tablet BD after meals",
            "medicines": [
                {
                    "drug": "metformin",
                    "strength": "500mg",
                    "form": "tablet",
                    "quantity": "1 tablet",
                    "frequency": "BD"
                }
            ]
        },
        {
            "text": "Atorvastatin 10 mg 1 tablet OD at bedtime",
            "medicines": [
                {
                    "drug": "atorvastatin",
                    "strength": "10mg",
                    "form": "tablet",
                    "quantity": "1 tablet",
                    "frequency": "OD"
                }
            ]
        },
        {
            "text": "Omeprazole 20 mg 1 capsule BD before food",
            "medicines": [
                {
                    "drug": "omeprazole",
                    "strength": "20mg",
                    "form": "capsule",
                    "quantity": "1 capsule",
                    "frequency": "BD"
                }
            ]
        },
        {
            "text": "Cetirizine 10 mg 1 tablet OD",
            "medicines": [
                {
                    "drug": "cetirizine",
                    "strength": "10mg",
                    "form": "tablet",
                    "quantity": "1 tablet",
                    "frequency": "OD"
                }
            ]
        },
        {
            "text": "Amlodipine 5 mg 1 tablet OD",
            "medicines": [
                {
                    "drug": "amlodipine",
                    "strength": "5mg",
                    "form": "tablet",
                    "quantity": "1 tablet",
                    "frequency": "OD"
                }
            ]
        },
        {
            "text": "Rx\nLosartan 50 mg 1 tablet OD\nHydrochlorothiazide 12.5 mg 1 tablet OD",
            "medicines": [
                {
                    "drug": "losartan",
                    "strength": "50mg",
                    "form": "tablet",
                    "quantity": "1 tablet",
                    "frequency": "OD"
                },
                {
                    "drug": "hydrochlorothiazide",
                    "strength": "12.5mg",
                    "form": "tablet",
                    "quantity": "1 tablet",
                    "frequency": "OD"
                }
            ]
        },
        {
            "text": "Ciprofloxacin 500 mg 1 tablet BD for 5 days",
            "medicines": [
                {
                    "drug": "ciprofloxacin",
                    "strength": "500mg",
                    "form": "tablet",
                    "quantity": "1 tablet",
                    "frequency": "BD"
                }
            ]
        },
        {
            "text": "Doxycycline 100 mg 1 capsule BD",
            "medicines": [
                {
                    "drug": "doxycycline",
                    "strength": "100mg",
                    "form": "capsule",
                    "quantity": "1 capsule",
                    "frequency": "BD"
                }
            ]
        },
        {
            "text": "Levothyroxine 50 mcg 1 tablet OD on empty stomach",
            "medicines": [
                {
                    "drug": "levothyroxine",
                    "strength": "50mcg",
                    "form": "tablet",
                    "quantity": "1 tablet",
                    "frequency": "OD"
                }
            ]
        },
        {
            "text": "Warfarin 5 mg 1 tablet OD",
            "medicines": [
                {
                    "drug": "warfarin",
                    "strength": "5mg",
                    "form": "tablet",
                    "quantity": "1 tablet",
                    "frequency": "OD"
                }
            ]
        }
    ]
    
    # Merge with existing data
    all_examples = current_data + additional_examples
    
    # Save updated training data
    training_data = {
        "training_examples": all_examples,
        "ocr_error_corrections": {
            "dorzolamizvm": "dorzolamide",
            "oxprelolt": "oxprenolol",
            "parocetomol": "paracetamol",
            "cinetizine": "cetirizine",
            "amoxicill": "amoxicillin",
            "metform": "metformin",
            "atorvastat": "atorvastatin",
            "omeprazol": "omeprazole",
            "betaloc": "metoprolol",
            "dolo": "paracetamol",
            "crocin": "paracetamol",
            "calpol": "paracetamol"
        }
    }
    
    with open(TRAINING_DATA_PATH, 'w', encoding='utf-8') as f:
        json.dump(training_data, f, indent=2, ensure_ascii=False)
    
    logging.info(f"✅ Expanded training data to {len(all_examples)} examples")
    return all_examples


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "expand":
        # Expand training data
        expand_training_data()
        print("✅ Training data expanded!")
    else:
        # Train model
        print("🚀 Starting NLP model training...")
        print("=" * 60)
        
        # First expand training data
        expand_training_data()
        
        # Train model
        model = train_ner_model(n_iter=30)
        
        if model:
            print("\n" + "=" * 60)
            print("✅ Training complete!")
            print(f"Model saved to: models/med7_custom")
            print("\nTo use the model, update nlp.py to load from this path")
        else:
            print("\n❌ Training failed. Check logs for details.")

