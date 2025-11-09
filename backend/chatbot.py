"""
AI Chatbot using Google Gemini API for medicine-related queries.
Provides intelligent responses about medicines, their uses, side effects, and more.

Free Tier Support:
- Uses gemini-1.5-flash (optimized for free tier)
- Free tier provides 15 requests per minute
- Max 1 million tokens per day (free tier)
"""
import os
import logging
from typing import Optional, Dict
import google.generativeai as genai
import time

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Load environment variables from .env file in backend directory
from pathlib import Path
backend_dir = Path(__file__).parent
env_file = backend_dir.parent / '.env'

# Try to load from .env file if it exists
if env_file.exists():
    try:
        from dotenv import load_dotenv
        load_dotenv(env_file)
        logger.info(f"Loaded .env file from: {env_file}")
    except ImportError:
        logger.warning("python-dotenv not installed, using environment variables only")
    except Exception as e:
        logger.warning(f"Error loading .env file: {e}")

# Gemini API Key (from environment or default) - Free Tier Key
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "AIzaSyCVmfDz2JJmixwzlUpjo8SE41dbpGC72pc")

if not GEMINI_API_KEY or GEMINI_API_KEY.strip() == "":
    logger.warning("GEMINI_API_KEY is not set in environment or .env file")

# Rate limiting for free tier (15 requests per minute)
_last_request_time = 0
_request_count = 0
_request_window_start = time.time()

# Initialize Gemini
try:
    if not GEMINI_API_KEY or GEMINI_API_KEY.strip() == "":
        raise ValueError("GEMINI_API_KEY is not set")
    
    genai.configure(api_key=GEMINI_API_KEY)
    
    # List available models to find one that works
    available_models = []
    model_names_list = []
    try:
        for m in genai.list_models():
            if 'generateContent' in m.supported_generation_methods:
                model_full_name = m.name
                available_models.append(model_full_name)
                # Extract just the model name (remove 'models/' prefix)
                model_name_only = model_full_name.replace('models/', '')
                model_names_list.append(model_name_only)
        logger.info(f"Found {len(available_models)} available models with generateContent")
        if model_names_list:
            logger.info(f"Available model names: {', '.join(model_names_list[:5])}")
    except Exception as list_error:
        logger.warning(f"Could not list models: {list_error}")
        available_models = []
        model_names_list = []
    
    model = None
    model_name_used = None
    
    # Priority order: Try gemini-pro first (most common free tier), then use available models
    priority_models = ['gemini-pro', 'gemini-1.5-flash', 'gemini-1.5-pro']
    
    # First, try priority models from available list
    for priority in priority_models:
        if model_names_list and any(priority in name for name in model_names_list):
            try:
                # Find the exact match
                matching_name = next(name for name in model_names_list if priority in name)
                model = genai.GenerativeModel(matching_name)
                model_name_used = matching_name
                logger.info(f"✓ Successfully initialized priority model: {matching_name}")
                break
            except Exception as e:
                logger.debug(f"Priority model {priority} failed: {e}")
                continue
    
    # If no priority model worked, try any available model
    if model is None and model_names_list:
        for model_name in model_names_list:
            try:
                model = genai.GenerativeModel(model_name)
                model_name_used = model_name
                logger.info(f"✓ Successfully initialized model: {model_name}")
                break
            except Exception as e:
                logger.debug(f"Model {model_name} failed: {e}")
                continue
    
    # Last resort: Try common model names directly (in case list_models failed)
    if model is None:
        for fallback_name in priority_models:
            try:
                model = genai.GenerativeModel(fallback_name)
                model_name_used = fallback_name
                logger.info(f"✓ Successfully initialized fallback model: {fallback_name}")
                break
            except Exception as e:
                logger.debug(f"Fallback model {fallback_name} failed: {e}")
                continue
    
    if model is None:
        error_msg = "Could not initialize any Gemini model. "
        if model_names_list:
            error_msg += f"Available models: {', '.join(model_names_list[:5])}. "
        error_msg += "Please check your API key and ensure it has access to Gemini models."
        raise Exception(error_msg)
    
    CHATBOT_AVAILABLE = True
    logger.info(f"✓ Gemini chatbot initialized successfully (Free Tier)")
    logger.info(f"✓ Using model: {model_name_used}")
    
except Exception as e:
    logger.error(f"✗ Failed to initialize Gemini chatbot: {e}")
    logger.error(f"✗ API Key provided: {GEMINI_API_KEY[:10]}..." if GEMINI_API_KEY and len(GEMINI_API_KEY) > 10 else "✗ No API Key provided")
    CHATBOT_AVAILABLE = False
    model = None


def _check_rate_limit():
    """Check and enforce free tier rate limits (15 requests/minute)"""
    global _request_count, _request_window_start
    
    current_time = time.time()
    
    # Reset counter if a minute has passed
    if current_time - _request_window_start >= 60:
        _request_count = 0
        _request_window_start = current_time
    
    # Check if we've exceeded the rate limit
    if _request_count >= 15:
        time.sleep(1)  # Wait a bit before retrying
        if _request_count >= 15:
            return False, "Rate limit exceeded. Free tier allows 15 requests per minute. Please wait a moment."
    
    _request_count += 1
    return True, None


def _extract_response_text(response):
    """
    Extract text from Gemini API response, handling safety blocks and different formats.
    
    Args:
        response: The response object from model.generate_content()
    
    Returns:
        str: Extracted text from response
    
    Raises:
        Exception: If response was blocked or empty
    """
    response_text = None
    
    # Check for safety blocks or other finish reasons
    if hasattr(response, 'candidates') and response.candidates:
        candidate = response.candidates[0]
        
        # Check if candidate has content parts FIRST (most important check)
        has_parts = False
        parts_text = []
        
        if hasattr(candidate, 'content') and hasattr(candidate.content, 'parts'):
            parts = candidate.content.parts
            has_parts = len(parts) > 0
            
            # Extract text from parts if they exist
            if has_parts:
                for part in parts:
                    if hasattr(part, 'text') and part.text:
                        parts_text.append(part.text)
                if parts_text:
                    response_text = ''.join(parts_text).strip()
        
        # Check finish_reason (0=unspecified, 1=STOP/normal, 2=MAX_TOKENS, 3=SAFETY, 4=RECITATION, 5=OTHER)
        finish_reason = getattr(candidate, 'finish_reason', None)
        
        # If no parts, response was blocked - handle based on finish_reason
        if not has_parts or not response_text:
            if finish_reason == 3:  # SAFETY - definitely blocked
                raise Exception("I cannot provide information about this medicine due to content filters. Please try asking a simpler question like 'What is this medicine?' or consult a healthcare professional.")
            elif finish_reason == 4:  # RECITATION
                raise Exception("I cannot answer this question. Please try rephrasing it differently or consult a healthcare professional.")
            elif finish_reason == 2:  # MAX_TOKENS or SAFETY (depends on API version)
                raise Exception("I cannot provide information about this medicine right now. Please try asking a simpler question or consult a healthcare professional.")
            else:
                # No parts and unknown finish_reason - likely blocked
                raise Exception("I cannot provide information about this medicine. Please try asking a simpler question like 'What is this medicine?' or consult a healthcare professional.")
        
        # If we have content, log finish_reason for debugging but continue
        if finish_reason == 2:  # MAX_TOKENS - truncated
            logger.warning("Response was truncated due to token limit")
        elif finish_reason and finish_reason not in [0, 1]:  # 0=unspecified, 1=STOP (normal)
            logger.warning(f"Response finish_reason: {finish_reason}, but has content")
    
    # Fallback to direct text access (may raise exception if blocked)
    if not response_text:
        try:
            if hasattr(response, 'text'):
                response_text = response.text.strip()
        except Exception as text_error:
            error_str = str(text_error).lower()
            if "finish_reason" in error_str or "safety" in error_str or "blocked" in error_str or "no valid part" in error_str:
                raise Exception("Response was blocked or had no valid content. Please try rephrasing your question in a more general way. For example, ask 'What is this medicine used for?'")
            raise Exception(f"Could not extract text from response: {text_error}")
    
    # Last resort
    if not response_text or response_text.strip() == "":
        raise Exception("Empty response from AI model. Please try again or rephrase your question.")
    
    return response_text


# Basic medicine information fallback (if API blocks)
MEDICINE_FALLBACK_INFO = {
    "dolo": "Dolo is a brand name for Paracetamol (Acetaminophen), commonly used to reduce fever and relieve mild to moderate pain. It works by blocking certain chemicals in the brain that cause pain and fever. Common uses include headaches, muscle aches, arthritis, backaches, toothaches, colds, and fevers. Dosage: Typically 500-650mg every 4-6 hours, not exceeding 4g per day. Side effects are rare but may include allergic reactions. Always follow the prescribed dosage and consult a doctor if symptoms persist.",
    "dolo 650": "Dolo 650 is a brand name for Paracetamol (Acetaminophen) 650mg tablet. It is a pain reliever and fever reducer commonly used to treat headaches, body aches, muscle pain, joint pain, toothache, backache, menstrual cramps, and fever. How it works: It blocks the production of prostaglandins in the brain, which are chemicals that cause pain and fever. Common dosage: One 650mg tablet every 4-6 hours, with a maximum of 4 tablets (2600mg) per day. Do not exceed 4000mg in 24 hours. Common side effects: Usually well-tolerated, but may cause nausea, stomach upset, or allergic reactions in rare cases. Precautions: Avoid alcohol while taking this medicine. Do not take if you have severe liver disease. Always consult a healthcare professional before use, especially if you have existing medical conditions or are taking other medications.",
    "paracetamol": "Paracetamol (also called Acetaminophen) is a common medicine used to reduce fever and relieve pain. It's found in many over-the-counter medications. Uses: Headaches, muscle pain, arthritis, backaches, toothaches, colds, fevers, and menstrual cramps. Dosage: Adults typically take 500-1000mg every 4-6 hours, not exceeding 4000mg per day. Children's dosage varies by weight. How it works: Blocks pain signals and reduces fever by affecting the brain's temperature-regulating center. Side effects: Generally safe when taken as directed, but overdose can cause liver damage. Avoid alcohol and always follow the recommended dosage. Consult a doctor if pain persists for more than a few days.",
    "crocin": "Crocin is a brand of Paracetamol used for fever and pain relief. It's available in different strengths (500mg, 650mg). Uses: Headaches, body aches, fever, toothache, and pain from cold/flu. Dosage: Typically 500-650mg every 4-6 hours. Safe and effective when used as directed. Always read the label and follow instructions.",
    "crocin advance": "Crocin Advance is a pain reliever containing Paracetamol (500mg) and Caffeine (65mg). The combination provides faster pain relief. Uses: Headaches, body pain, and general pain relief. Caffeine enhances the pain-relieving effect. Dosage: One tablet every 4-6 hours, not exceeding 4 tablets per day. Avoid if sensitive to caffeine.",
    "aspirin": "Aspirin (Acetylsalicylic Acid) is a medicine used for pain relief, reducing fever, and preventing blood clots. Uses: Pain relief, fever reduction, heart attack prevention (low dose), stroke prevention. Dosage: For pain/fever, typically 300-600mg every 4-6 hours. Low dose (75-100mg daily) is used for heart protection. Side effects: May cause stomach upset, heartburn, or bleeding. Avoid in children with viral infections. Always consult a doctor before long-term use.",
    "ibuprofen": "Ibuprofen is a non-steroidal anti-inflammatory drug (NSAID) used for pain, inflammation, and fever relief. Uses: Headaches, muscle pain, arthritis, menstrual cramps, toothache, back pain, and fever. Dosage: Typically 200-400mg every 4-6 hours, with food to reduce stomach irritation. Maximum 1200mg per day for OTC use. Side effects: May cause stomach upset, heartburn, nausea, or dizziness. Avoid if you have stomach ulcers or kidney problems. Take with food or milk.",
    "brufen": "Brufen is a brand of Ibuprofen, used for pain, inflammation, and fever. Uses: Headaches, muscle pain, joint pain, arthritis, backache, and fever. Dosage: 200-400mg every 4-6 hours with meals. Side effects: Stomach upset, heartburn, nausea. Take with food to minimize stomach irritation. Avoid if you have stomach ulcers.",
    "combiflam": "Combiflam is a combination of Ibuprofen (400mg) and Paracetamol (325mg), providing dual-action pain relief. Uses: Severe pain, inflammation, headaches, body aches, and fever. The combination works better than either medicine alone. Dosage: One tablet every 6-8 hours, with food. Maximum 3 tablets per day. Side effects: Stomach upset, nausea, dizziness. Take with food. Avoid if you have stomach ulcers or are allergic to either component.",
    "metformin": "Metformin is a medicine commonly used to treat type 2 diabetes. It helps control blood sugar levels.",
    "azithromycin": "Azithromycin is an antibiotic used to treat bacterial infections like respiratory infections, skin infections, and ear infections.",
    "amoxicillin": "Amoxicillin is a penicillin antibiotic used to treat various bacterial infections.",
    "augmentin": "Augmentin is a combination antibiotic containing Amoxicillin and Clavulanic acid, used for various bacterial infections.",
    "cefixime": "Cefixime is an antibiotic used to treat bacterial infections.",
    "doxycycline": "Doxycycline is an antibiotic used to treat various bacterial infections including respiratory and skin infections.",
    "ciprofloxacin": "Ciprofloxacin is an antibiotic used to treat bacterial infections.",
    "cetirizine": "Cetirizine is an antihistamine used to treat allergies, hay fever, and allergic reactions.",
    "levocetirizine": "Levocetirizine is an antihistamine used to treat allergies and allergic reactions.",
    "omeprazole": "Omeprazole is a medicine used to reduce stomach acid, commonly used for heartburn, acid reflux, and ulcers.",
    "pantoprazole": "Pantoprazole is a medicine used to reduce stomach acid, used for heartburn and acid-related conditions.",
    "ranitidine": "Ranitidine is a medicine used to reduce stomach acid and treat heartburn.",
    "atorvastatin": "Atorvastatin is a cholesterol-lowering medicine used to prevent heart disease.",
    "losartan": "Losartan is a medicine used to treat high blood pressure and protect kidneys in diabetes.",
    "amlodipine": "Amlodipine is a medicine used to treat high blood pressure and chest pain (angina).",
    "montelukast": "Montelukast is a medicine used to prevent asthma attacks and treat allergies.",
    "salbutamol": "Salbutamol is a medicine used to treat asthma and breathing problems. It helps open airways.",
    "budesonide": "Budesonide is a corticosteroid medicine used to treat asthma and breathing problems.",
    "glimepiride": "Glimepiride is a medicine used to treat type 2 diabetes by helping the body produce more insulin.",
    "calpol": "Calpol is a brand of Paracetamol, commonly used for children to reduce fever and pain.",
    "sumo": "Sumo is a brand name for Paracetamol, used for pain and fever relief.",
    "voveran": "Voveran is a brand of Diclofenac, used for pain and inflammation.",
    "volini": "Volini is a topical gel used for pain relief, containing Diclofenac.",
    "moov": "Moov is a pain relief gel used for muscle and joint pain.",
    "calcium": "Calcium supplements are used to treat calcium deficiency and maintain bone health.",
    "vitamin d": "Vitamin D supplements are used to treat vitamin D deficiency and support bone health.",
    "iron": "Iron supplements are used to treat iron deficiency and anemia.",
    "multivitamin": "Multivitamins are supplements containing various vitamins and minerals for general health.",
}


def _get_fallback_response(medicine_name: str) -> str:
    """Get fallback response when API is blocked"""
    medicine_lower = medicine_name.lower().strip()
    
    # Check for exact match
    if medicine_lower in MEDICINE_FALLBACK_INFO:
        return MEDICINE_FALLBACK_INFO[medicine_lower]
    
    # Check for partial match
    for key, info in MEDICINE_FALLBACK_INFO.items():
        if key in medicine_lower or medicine_lower in key:
            return info
    
    # Generic fallback with helpful message
    return f"{medicine_name} is a medicine. For detailed information about its uses, dosage, side effects, precautions, and interactions, please consult a healthcare professional, pharmacist, or read the medicine label. Always follow your doctor's prescription and do not self-medicate. If you're looking for this medicine, you can search for it in the pharmacy finder above to find nearby pharmacies that have it in stock."


def get_medicine_info(medicine_name: str, user_query: str = "") -> Dict[str, any]:
    """
    Get information about a medicine using Gemini AI.
    
    Args:
        medicine_name: Name of the medicine (e.g., "Dolo 650")
        user_query: Optional specific question about the medicine
    
    Returns:
        Dictionary with response, success status, and error message if any
    """
    if not CHATBOT_AVAILABLE:
        return {
            "success": False,
            "response": "Chatbot service is currently unavailable. Please try again later.",
            "error": "Chatbot not initialized"
        }
    
    try:
        # Check rate limit for free tier
        can_proceed, rate_limit_msg = _check_rate_limit()
        if not can_proceed:
            return {
                "success": False,
                "response": rate_limit_msg,
                "error": "Rate limit exceeded"
            }
        
        # Construct very simple prompts to avoid safety filters
        if user_query:
            # Extremely simple prompt
            prompt = f"""What is {medicine_name}? 

User question: {user_query}

Answer in simple, educational terms. Keep it brief."""
        else:
            prompt = f"""What is {medicine_name}? Answer in simple, educational terms."""

        # Generate response - use default API settings (simpler, more reliable)
        response = model.generate_content(
            prompt,
            generation_config=genai.types.GenerationConfig(
                temperature=0.7,
                top_p=0.8,
                top_k=40,
                max_output_tokens=1024,
            )
        )
        
        # Extract text using helper function (handles blocked responses with finish_reason 2)
        response_text = _extract_response_text(response)
        
        return {
            "success": True,
            "response": response_text,
            "medicine": medicine_name,
            "query": user_query if user_query else f"Tell me about {medicine_name}"
        }
        
    except Exception as e:
        error_msg = str(e)
        logger.error(f"Error generating chatbot response: {error_msg}")
        
        # Check if it's a blocking error
        blocking_indicators = ["blocked", "safety", "cannot provide", "finish_reason"]
        is_blocked = any(indicator in error_msg.lower() for indicator in blocking_indicators)
        
        if is_blocked:
            # Provide fallback information when API blocks
            fallback_info = _get_fallback_response(medicine_name)
            logger.info(f"API blocked response for {medicine_name}, using fallback information")
            return {
                "success": True,
                "response": f"{fallback_info}\n\nNote: For more detailed information, please consult a healthcare professional or pharmacist.",
                "medicine": medicine_name,
                "query": user_query if user_query else f"Tell me about {medicine_name}",
                "fallback": True
            }
        
        # Provide more specific error messages for other errors
        if "API key" in error_msg or "authentication" in error_msg.lower():
            response_msg = "Authentication error with the AI service. Please check the API key configuration."
        elif "quota" in error_msg.lower() or "limit" in error_msg.lower():
            response_msg = "API quota exceeded. Please try again later."
        elif "network" in error_msg.lower() or "connection" in error_msg.lower():
            response_msg = "Network error. Please check your internet connection and try again."
        else:
            # For other errors, still try fallback
            fallback_info = _get_fallback_response(medicine_name)
            return {
                "success": True,
                "response": f"{fallback_info}\n\nNote: For more detailed information, please consult a healthcare professional.",
                "medicine": medicine_name,
                "query": user_query if user_query else f"Tell me about {medicine_name}",
                "fallback": True
            }
        
        return {
            "success": False,
            "response": response_msg,
            "error": error_msg
        }


def chat_with_ai(user_message: str, context: Optional[str] = None) -> Dict[str, any]:
    """
    General chatbot function for medicine-related conversations (Free Tier).
    
    Args:
        user_message: User's message/question
        context: Optional context (e.g., previously searched medicine)
    
    Returns:
        Dictionary with response and success status
    """
    if not CHATBOT_AVAILABLE:
        return {
            "success": False,
            "response": "Chatbot service is currently unavailable. Please try again later.",
            "error": "Chatbot not initialized"
        }
    
    try:
        # Check rate limit for free tier
        can_proceed, rate_limit_msg = _check_rate_limit()
        if not can_proceed:
            return {
                "success": False,
                "response": rate_limit_msg,
                "error": "Rate limit exceeded"
            }
        
        # Construct very simple prompts to avoid safety filters
        if context:
            prompt = f"""Context: {context}

Question: {user_message}

Answer simply and clearly."""
        else:
            prompt = f"""Question: {user_message}

Answer simply and clearly."""

        # Generate response - use default API settings
        response = model.generate_content(
            prompt,
            generation_config=genai.types.GenerationConfig(
                temperature=0.7,
                top_p=0.8,
                top_k=40,
                max_output_tokens=1024,
            )
        )
        
        # Extract text using helper function (handles blocked responses)
        response_text = _extract_response_text(response)
        
        return {
            "success": True,
            "response": response_text,
            "query": user_message
        }
        
    except Exception as e:
        error_msg = str(e)
        logger.error(f"Error in chatbot conversation: {error_msg}")
        
        # Check if it's a blocking error
        blocking_indicators = ["blocked", "safety", "cannot provide", "finish_reason"]
        is_blocked = any(indicator in error_msg.lower() for indicator in blocking_indicators)
        
        if is_blocked:
            # Try to extract medicine name from context or message for fallback
            fallback_medicine = context or user_message.split()[0] if user_message else None
            if fallback_medicine:
                fallback_info = _get_fallback_response(fallback_medicine)
                logger.info(f"API blocked response, using fallback information")
                return {
                    "success": True,
                    "response": f"{fallback_info}\n\nNote: For more detailed information, please consult a healthcare professional.",
                    "query": user_message,
                    "fallback": True
                }
            else:
                return {
                    "success": False,
                    "response": "I cannot provide information about this topic right now. Please try asking about a specific medicine name, or consult a healthcare professional for detailed information.",
                    "error": error_msg
                }
        
        # Provide more specific error messages for other errors
        if "API key" in error_msg or "authentication" in error_msg.lower():
            response_msg = "Authentication error with the AI service. Please check the API key configuration."
        elif "quota" in error_msg.lower() or "limit" in error_msg.lower():
            response_msg = "API quota exceeded. Please try again later."
        elif "network" in error_msg.lower() or "connection" in error_msg.lower():
            response_msg = "Network error. Please check your internet connection and try again."
        else:
            response_msg = f"I encountered an error. Please try rephrasing your question or consult a healthcare professional for detailed information."
        
        return {
            "success": False,
            "response": response_msg,
            "error": error_msg
        }

