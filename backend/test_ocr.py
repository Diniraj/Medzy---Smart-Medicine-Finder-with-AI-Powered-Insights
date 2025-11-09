"""
Test script for OCR pipeline
Tests OCR extraction on sample prescription images
"""

import os
import json
from pathlib import Path
from ocr_enhanced import (
    extract_medicine_from_image_enhanced,
    ocr_with_preprocessing,
    correct_drug_name,
    clean_ocr_text_enhanced
)

# Test data directory
TEST_DATA_DIR = Path("data/test_prescriptions")
TEST_DATA_DIR.mkdir(parents=True, exist_ok=True)


def test_ocr_on_image(image_path: str):
    """Test OCR extraction on a single image."""
    print(f"\n{'='*60}")
    print(f"Testing: {image_path}")
    print(f"{'='*60}")
    
    if not os.path.exists(image_path):
        print(f"❌ Image not found: {image_path}")
        return None
    
    with open(image_path, 'rb') as f:
        image_bytes = f.read()
    
    # Extract medicines
    result = extract_medicine_from_image_enhanced(image_bytes)
    
    print(f"\n📄 Extracted Text:")
    print(f"{'-'*60}")
    print(result.get('text', '')[:500])  # First 500 chars
    print(f"{'-'*60}")
    
    print(f"\n💊 Medicines Found: {result.get('count', 0)}")
    for idx, med in enumerate(result.get('medicines', []), 1):
        print(f"\n  {idx}. {med.get('drug', 'Unknown')}")
        if med.get('strength'):
            print(f"     Strength: {med['strength']}")
        if med.get('form'):
            print(f"     Form: {med['form']}")
        if med.get('quantity'):
            print(f"     Quantity: {med['quantity']}")
        if med.get('frequency'):
            print(f"     Frequency: {med['frequency']}")
        print(f"     Confidence: {med.get('confidence', 0):.2f}")
    
    return result


def test_spell_correction():
    """Test spell correction on common OCR errors."""
    print(f"\n{'='*60}")
    print("Testing Spell Correction")
    print(f"{'='*60}")
    
    test_cases = [
        "dorzolamizvm",
        "oxprelolt",
        "parocetomol",
        "cinetizine",
        "amoxicill",
        "metform",
        "atorvastat",
        "omeprazol",
        "betaloc",
        "dolo",
    ]
    
    for word in test_cases:
        corrected = correct_drug_name(word)
        print(f"  {word:20} -> {corrected:20}")


def create_test_prescription_texts():
    """Create sample prescription texts for testing."""
    test_prescriptions = [
        {
            "name": "prescription_1.txt",
            "text": """
            Rx
            Betaloc 100 mg 1 tablet BID
            Dorzolamide 10 mg 1 tablet BID
            Cimetidine 50 mg 2 tablets TID
            Oxprenolol 50 mg 1 tablet QD
            """,
            "expected_medicines": [
                {"drug": "metoprolol", "strength": "100mg"},
                {"drug": "dorzolamide", "strength": "10mg"},
                {"drug": "cimetidine", "strength": "50mg"},
                {"drug": "oxprenolol", "strength": "50mg"},
            ]
        },
        {
            "name": "prescription_2.txt",
            "text": """
            Paracetamol 650 mg 1 tablet TDS
            Amoxicillin 500 mg 1 capsule BD
            Azithromycin 500 mg 1 tablet OD
            """,
            "expected_medicines": [
                {"drug": "paracetamol", "strength": "650mg"},
                {"drug": "amoxicillin", "strength": "500mg"},
                {"drug": "azithromycin", "strength": "500mg"},
            ]
        },
        {
            "name": "prescription_3.txt",
            "text": """
            Dolo-650 1 tablet TDS
            Crocin 500 mg 2 tablets BD
            Calpol 250 mg 1 tablet QID
            """,
            "expected_medicines": [
                {"drug": "paracetamol", "strength": "650mg"},
                {"drug": "paracetamol", "strength": "500mg"},
                {"drug": "paracetamol", "strength": "250mg"},
            ]
        }
    ]
    
    for presc in test_prescriptions:
        file_path = TEST_DATA_DIR / presc["name"]
        with open(file_path, 'w') as f:
            f.write(presc["text"])
        print(f"✅ Created test prescription: {file_path}")


def run_all_tests():
    """Run all OCR tests."""
    print("\n" + "="*60)
    print("OCR Pipeline Test Suite")
    print("="*60)
    
    # Test spell correction
    test_spell_correction()
    
    # Create test prescription texts
    create_test_prescription_texts()
    
    # Test on images if available
    image_extensions = ['.jpg', '.jpeg', '.png', '.bmp']
    test_images = []
    
    for ext in image_extensions:
        test_images.extend(list(TEST_DATA_DIR.glob(f"*{ext}")))
        test_images.extend(list(TEST_DATA_DIR.glob(f"*{ext.upper()}")))
    
    if test_images:
        print(f"\n📸 Found {len(test_images)} test images")
        for img_path in test_images:
            test_ocr_on_image(str(img_path))
    else:
        print("\n⚠️  No test images found. Place prescription images in data/test_prescriptions/")
        print("   Supported formats: .jpg, .jpeg, .png, .bmp")
    
    print("\n" + "="*60)
    print("Test Suite Complete")
    print("="*60)


if __name__ == "__main__":
    run_all_tests()

