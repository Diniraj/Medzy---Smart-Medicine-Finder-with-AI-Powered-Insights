"""
Quick test script to verify the trained NLP model works correctly
"""

from pathlib import Path
import spacy

# Load the trained model
model_path = Path(__file__).parent.parent / "models" / "med7_custom"

if not model_path.exists():
    print("[ERROR] Trained model not found. Run train_nlp.py first.")
    exit(1)

print("[INFO] Loading trained model...")
nlp = spacy.load(str(model_path))
print("[SUCCESS] Model loaded successfully!\n")

# Test cases
test_texts = [
    "Paracetamol 650 mg 1 tablet TDS",
    "Amoxicillin 500 mg 1 capsule BD",
    "Metformin 500 mg 1 tablet BD after meals",
    "Betaloc 100 mg 1 tablet BID",
    "Dorzolamide 10 mg 1 tablet BID",
]

print("[TEST] Testing model on sample prescriptions:\n")
print("=" * 60)

for text in test_texts:
    print(f"\nText: {text}")
    doc = nlp(text)
    
    if doc.ents:
        print("   Entities found:")
        for ent in doc.ents:
            print(f"     - {ent.text} ({ent.label_})")
    else:
        print("   [WARNING] No entities found")

print("\n" + "=" * 60)
print("[SUCCESS] Test complete!")

