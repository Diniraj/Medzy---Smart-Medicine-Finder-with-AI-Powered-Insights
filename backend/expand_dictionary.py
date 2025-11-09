"""
Script to expand medical dictionary with more drugs
Add drugs from various sources (WHO, FDA, Indian Pharmacopoeia)
"""

import json
from pathlib import Path

# Additional drugs to add (expand this list)
ADDITIONAL_DRUGS = {
    # Cardiovascular
    "digoxin", "warfarin", "clopidogrel", "aspirin", "telmisartan",
    "irbesartan", "candesartan", "olmesartan", "enalapril", "lisinopril",
    "ramipril", "perindopril", "captopril", "furosemide", "spironolactone",
    "amiloride", "diltiazem", "verapamil", "nifedipine", "felodipine",
    
    # Diabetes
    "glibenclamide", "gliclazide", "glipizide", "pioglitazone", "rosiglitazone",
    "sitagliptin", "vildagliptin", "saxagliptin", "linagliptin", "empagliflozin",
    "dapagliflozin", "canagliflozin", "insulin", "glargine", "aspart",
    
    # Antibiotics (more)
    "cefuroxime", "cefotaxime", "ceftazidime", "meropenem", "imipenem",
    "ertapenem", "linezolid", "daptomycin", "vancomycin", "gentamicin",
    "amikacin", "colistin", "polymyxin", "fosfomycin",
    
    # Antifungals
    "fluconazole", "itraconazole", "voriconazole", "amphotericin", "nystatin",
    "clotrimazole", "miconazole", "ketoconazole",
    
    # Antivirals
    "acyclovir", "valacyclovir", "ganciclovir", "oseltamivir", "zanamivir",
    "ribavirin", "interferon", "lamivudine", "tenofovir", "efavirenz",
    
    # Antimalarials
    "chloroquine", "hydroxychloroquine", "artemisinin", "artemether",
    "lumefantrine", "mefloquine", "quinine", "primaquine",
    
    # Antitubercular
    "isoniazid", "rifampicin", "rifampin", "ethambutol", "pyrazinamide",
    "streptomycin", "kanamycin", "capreomycin",
    
    # Anticancer
    "methotrexate", "cyclophosphamide", "doxorubicin", "cisplatin",
    "carboplatin", "paclitaxel", "docetaxel", "5-fluorouracil", "capecitabine",
    
    # Immunosuppressants
    "cyclosporine", "tacrolimus", "mycophenolate", "sirolimus", "azathioprine",
    "prednisone", "prednisolone", "methylprednisolone", "dexamethasone",
    
    # Neurological
    "carbamazepine", "phenytoin", "valproate", "lamotrigine", "topiramate",
    "gabapentin", "pregabalin", "levetiracetam", "oxcarbazepine", "zonisamide",
    
    # Psychiatric
    "sertraline", "fluoxetine", "paroxetine", "citalopram", "escitalopram",
    "venlafaxine", "duloxetine", "amitriptyline", "imipramine", "trazodone",
    "risperidone", "olanzapine", "quetiapine", "aripiprazole", "haloperidol",
    
    # Respiratory
    "salbutamol", "albuterol", "budesonide", "fluticasone", "montelukast",
    "theophylline", "ipratropium", "tiotropium", "formoterol", "salmeterol",
    
    # GI (more)
    "rabeprazole", "lansoprazole", "esomeprazole", "ranitidine", "famotidine",
    "domperidone", "metoclopramide", "ondansetron", "granisetron", "loperamide",
    
    # Pain Management
    "tramadol", "morphine", "codeine", "oxycodone", "fentanyl", "buprenorphine",
    "naproxen", "ketorolac", "indomethacin", "piroxicam", "meloxicam",
    
    # Hormones
    "thyroxine", "levothyroxine", "methimazole", "propylthiouracil",
    "prednisolone", "hydrocortisone", "fludrocortisone",
    
    # Vitamins & Supplements
    "calcium", "vitamin d", "vitamin b12", "folic acid", "iron", "zinc",
    "magnesium", "potassium", "multivitamin",
    
    # Topical
    "betamethasone", "clobetasol", "mometasone", "hydrocortisone",
    "neomycin", "bacitracin", "fusidic acid",
    
    # Indian Brand Names (Common)
    "augmentin", "azomax", "ciplox", "zithromax", "roxithromycin", "clavam",
    "mox", "taxim", "cefakind", "cefpod", "ceftum", "meromer", "meronem",
    "pan", "pantocid", "omez", "rabicip", "lanso", "domstal", "perinorm",
    "vomikind", "ondem", "emet", "lomotil", "drotin", "buscopan",
    "allegra", "cetzine", "lorfast", "montair", "duolin", "asthalin",
    "budecort", "flohale", "deriphyllin", "combivent"
}

def expand_dictionary():
    """Add additional drugs to the medical dictionary."""
    ocr_enhanced_path = Path(__file__).parent / "ocr_enhanced.py"
    
    if not ocr_enhanced_path.exists():
        print(f"❌ {ocr_enhanced_path} not found")
        return
    
    # Read current file
    with open(ocr_enhanced_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Find MEDICAL_DICTIONARY section
    if 'MEDICAL_DICTIONARY = {' in content:
        # Extract existing dictionary
        start_idx = content.find('MEDICAL_DICTIONARY = {')
        end_idx = content.find('}', start_idx) + 1
        
        # Count existing drugs
        existing = set()
        for line in content[start_idx:end_idx].split('\n'):
            if '"' in line or "'" in line:
                for word in line.split(','):
                    word = word.strip().strip('"').strip("'").strip()
                    if word and word not in ['{', '}']:
                        existing.add(word)
        
        # Add new drugs
        new_drugs = ADDITIONAL_DRUGS - existing
        
        if new_drugs:
            # Find insertion point (before closing brace)
            insert_point = content.rfind('}', start_idx, end_idx)
            
            # Create new content
            new_content = content[:insert_point]
            new_content += ',\n    # Additional drugs (expanded)\n'
            for drug in sorted(new_drugs):
                new_content += f'    "{drug}",\n'
            new_content += content[insert_point:]
            
            # Write back
            with open(ocr_enhanced_path, 'w', encoding='utf-8') as f:
                f.write(new_content)
            
            print(f"✅ Added {len(new_drugs)} new drugs to dictionary")
            print(f"   Total drugs: {len(existing) + len(new_drugs)}")
        else:
            print("✅ All drugs already in dictionary")
    else:
        print("❌ Could not find MEDICAL_DICTIONARY in ocr_enhanced.py")


if __name__ == "__main__":
    expand_dictionary()

