# Test Prescription Images

Place prescription images here for testing the OCR pipeline.

## Supported Formats
- `.jpg` / `.jpeg`
- `.png`
- `.bmp`

## How to Test

1. Place prescription images in this directory
2. Run the test script:
   ```bash
   cd backend
   python test_ocr.py
   ```

## Expected Results

The test script will:
- Extract text from images
- Correct OCR errors
- Identify medicines
- Display structured medicine data

## Sample Prescription Format

A good test prescription should contain:
- Medicine names (e.g., "Paracetamol", "Amoxicillin")
- Dosage/strength (e.g., "500 mg", "650mg")
- Form (e.g., "tablet", "capsule")
- Frequency (e.g., "BID", "TDS", "OD")
- Quantity (e.g., "1 tablet", "2 capsules")

## Tips for Better OCR

- Use clear, high-resolution images
- Ensure good lighting
- Avoid shadows and glare
- Keep text horizontal
- Use printed text (not handwritten)

