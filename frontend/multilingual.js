/**
 * Multilingual Support: English and Kannada
 * Handles language switching and translations
 */

const TRANSLATIONS = {
    en: {
        app_title: 'Medzy',
        app_subtitle: 'Smart Medicine Finder with AI-Powered Insights',
        home: 'Home',
        search: 'Search',
        admin: 'Admin',
        language: 'Language',
        search_medicines: 'Search Medicines',
        your_location: 'Your Location',
        get_location: '📍 Get My Location',
        latitude: 'Latitude',
        longitude: 'Longitude',
        medicine_names: 'Medicine Names',
        enter_medicines: 'Enter medicine names (comma separated)\nExample: Paracetamol, Amoxicillin',
        upload_prescription: '📄 Upload Prescription Image',
        processing_image: '📄 Processing image...',
        ocr_text: 'OCR Text',
        extracting_medicines: '🔍 Extracting medicine names...',
        medicines_found: '✅ Found {count} medicine(s)',
        no_medicines_detected: '⚠️ No medicines detected. Please enter manually.',
        no_text_extracted: 'No text extracted from image.',
        search_radius: 'Search Radius',
        find_pharmacies: '🔍 Find Pharmacies',
        show_route: '🗺️ Show Route',
        searching: '🔍 Searching...',
        searching_pharmacies: '🔍 Searching for pharmacies...',
        results: 'Results',
        no_pharmacies_found: 'No pharmacies found matching your criteria',
        distance_away: '{distance} away',
        eta: 'ETA',
        avg_price: 'Avg Price',
        score: 'Score',
        get_directions: '🧭 Get Directions',
        available_medicines: 'Available Medicines',
        stock: 'Stock',
        price_correct: 'Is this price correct?',
        yes: 'Yes',
        no: 'No',
        enter_correct_price: 'Enter correct price',
        update: 'Update',
        cancel: 'Cancel',
        price_updated: 'Price updated successfully!',
        price_confirmed: '✓ Price confirmed',
        impact_meter: 'Impact Meter',
        rupees_saved: '₹ Saved Today',
        eta_reduction: 'ETA ↓',
        generic_adoption: 'Generics',
        carbon_saved: 'CO₂ ↓',
        minutes: 'min',
        kg: 'kg',
        explainability: 'Why This Recommendation?',
        fairness_score: 'Fairness Score',
        gov_verified: 'Gov-Verified',
        substitutes: 'Generic Substitutes',
        save_amount: 'Save ₹{amount}',
        forecast: '7-Day Forecast',
        trend: 'Trend',
        increasing: 'Increasing',
        decreasing: 'Decreasing',
        stable: 'Stable',
        fair: 'Fair',
        warning: 'Warning',
        unfair: 'Unfair',
        verified: 'Verified',
        not_verified: 'Not Verified',
        error: 'Error',
        please_enter_medicines: 'Please enter medicine names',
        please_get_location: 'Please get your location first',
        location_not_available: 'Pharmacy location not available',
        error_processing_image: '❌ Error processing image',
        error_searching: '❌ Error: {message}',
        error_updating_price: 'Error updating price',
        center_on_me: '📍 Center on Me',
        your_location_marker: '📍 Your Location',
        admin_panel: 'Admin Panel',
        stock_management: 'Stock Management',
        reports: 'Reports',
        ai_health: 'AI Health',
        loading: 'Loading...',
        success: 'Success',
        failed: 'Failed',
    },
    kn: {
        app_title: 'ಮೆಡ್ಜಿ',
        app_subtitle: 'AI-ಶಕ್ತಿಯೊಂದಿಗೆ ಸ್ಮಾರ್ಟ್ ಮೆಡಿಸಿನ್ ಫೈಂಡರ್',
        home: 'ಮುಖಪುಟ',
        search: 'ಹುಡುಕಿ',
        admin: 'ನಿರ್ವಾಹಕ',
        language: 'ಭಾಷೆ',
        search_medicines: 'ಮದ್ದುಗಳನ್ನು ಹುಡುಕಿ',
        your_location: 'ನಿಮ್ಮ ಸ್ಥಳ',
        get_location: '📍 ನನ್ನ ಸ್ಥಳವನ್ನು ಪಡೆಯಿರಿ',
        latitude: 'ಅಕ್ಷಾಂಶ',
        longitude: 'ರೇಖಾಂಶ',
        medicine_names: 'ಮದ್ದಿನ ಹೆಸರುಗಳು',
        enter_medicines: 'ಮದ್ದಿನ ಹೆಸರುಗಳನ್ನು ನಮೂದಿಸಿ (ಅಲ್ಪವಿರಾಮದಿಂದ ಬೇರ್ಪಡಿಸಲಾಗಿದೆ)\nಉದಾಹರಣೆ: ಪ್ಯಾರಸೆಟಮೋಲ್, ಅಮೊಕ್ಸಿಸಿಲಿನ್',
        upload_prescription: '📄 ಪ್ರಿಸ್ಕ್ರಿಪ್ಷನ್ ಚಿತ್ರವನ್ನು ಅಪ್ಲೋಡ್ ಮಾಡಿ',
        processing_image: '📄 ಚಿತ್ರವನ್ನು ಪ್ರಕ್ರಿಯೆಗೊಳಿಸಲಾಗುತ್ತಿದೆ...',
        ocr_text: 'OCR ಪಠ್ಯ',
        extracting_medicines: '🔍 ಮದ್ದಿನ ಹೆಸರುಗಳನ್ನು ಹೊರತೆಗೆಯಲಾಗುತ್ತಿದೆ...',
        medicines_found: '✅ {count} ಮದ್ದು(ಗಳು) ಕಂಡುಬಂದಿದೆ',
        no_medicines_detected: '⚠️ ಮದ್ದುಗಳು ಕಂಡುಬಂದಿಲ್ಲ. ದಯವಿಟ್ಟು ಹಸ್ತಚಾಲಿತವಾಗಿ ನಮೂದಿಸಿ.',
        no_text_extracted: 'ಚಿತ್ರದಿಂದ ಪಠ್ಯವನ್ನು ಹೊರತೆಗೆಯಲಾಗಿಲ್ಲ.',
        search_radius: 'ಹುಡುಕಾಟ ತ್ರಿಜ್ಯ',
        find_pharmacies: '🔍 ಫಾರ್ಮಸಿಗಳನ್ನು ಹುಡುಕಿ',
        show_route: '🗺️ ಮಾರ್ಗವನ್ನು ತೋರಿಸಿ',
        searching: '🔍 ಹುಡುಕಲಾಗುತ್ತಿದೆ...',
        searching_pharmacies: '🔍 ಫಾರ್ಮಸಿಗಳನ್ನು ಹುಡುಕಲಾಗುತ್ತಿದೆ...',
        results: 'ಫಲಿತಾಂಶಗಳು',
        no_pharmacies_found: 'ನಿಮ್ಮ ಮಾನದಂಡಕ್ಕೆ ಹೊಂದುವ ಫಾರ್ಮಸಿಗಳು ಕಂಡುಬಂದಿಲ್ಲ',
        distance_away: '{distance} ದೂರ',
        eta: 'ETA',
        avg_price: 'ಸರಾಸರಿ ಬೆಲೆ',
        score: 'ಸ್ಕೋರ್',
        get_directions: '🧭 ದಿಕ್ಕುಗಳನ್ನು ಪಡೆಯಿರಿ',
        available_medicines: 'ಲಭ್ಯವಿರುವ ಮದ್ದುಗಳು',
        stock: 'ಸ್ಟಾಕ್',
        price_correct: 'ಈ ಬೆಲೆ ಸರಿಯಾಗಿದೆಯೇ?',
        yes: 'ಹೌದು',
        no: 'ಇಲ್ಲ',
        enter_correct_price: 'ಸರಿಯಾದ ಬೆಲೆಯನ್ನು ನಮೂದಿಸಿ',
        update: 'ನವೀಕರಿಸಿ',
        cancel: 'ರದ್ದುಮಾಡಿ',
        price_updated: 'ಬೆಲೆ ಯಶಸ್ವಿಯಾಗಿ ನವೀಕರಿಸಲಾಗಿದೆ!',
        price_confirmed: '✓ ಬೆಲೆ ದೃಢೀಕರಿಸಲಾಗಿದೆ',
        impact_meter: 'ಪ್ರಭಾವ ಮೀಟರ್',
        rupees_saved: '₹ ಇಂದು ಉಳಿಸಲಾಗಿದೆ',
        eta_reduction: 'ETA ↓',
        generic_adoption: 'ಸಾಮಾನ್ಯ',
        carbon_saved: 'CO₂ ↓',
        minutes: 'ನಿಮಿಷ',
        kg: 'ಕೆಜಿ',
        explainability: 'ಈ ಶಿಫಾರಸು ಏಕೆ?',
        fairness_score: 'ನ್ಯಾಯಸಮ್ಮತ ಸ್ಕೋರ್',
        gov_verified: 'ಸರ್ಕಾರ-ದೃಢೀಕೃತ',
        substitutes: 'ಸಾಮಾನ್ಯ ಪರ್ಯಾಯಗಳು',
        save_amount: '₹{amount} ಉಳಿಸಿ',
        forecast: '7-ದಿನದ ಮುನ್ಸೂಚನೆ',
        trend: 'ಪ್ರವೃತ್ತಿ',
        increasing: 'ಹೆಚ್ಚುತ್ತಿದೆ',
        decreasing: 'ಕಡಿಮೆಯಾಗುತ್ತಿದೆ',
        stable: 'ಸ್ಥಿರ',
        fair: 'ನ್ಯಾಯಸಮ್ಮತ',
        warning: 'ಎಚ್ಚರಿಕೆ',
        unfair: 'ಅನ್ಯಾಯ',
        verified: 'ದೃಢೀಕರಿಸಲಾಗಿದೆ',
        not_verified: 'ದೃಢೀಕರಿಸಲಾಗಿಲ್ಲ',
        error: 'ದೋಷ',
        please_enter_medicines: 'ದಯವಿಟ್ಟು ಮದ್ದಿನ ಹೆಸರುಗಳನ್ನು ನಮೂದಿಸಿ',
        please_get_location: 'ದಯವಿಟ್ಟು ಮೊದಲು ನಿಮ್ಮ ಸ್ಥಳವನ್ನು ಪಡೆಯಿರಿ',
        location_not_available: 'ಫಾರ್ಮಸಿ ಸ್ಥಳ ಲಭ್ಯವಿಲ್ಲ',
        error_processing_image: '❌ ಚಿತ್ರವನ್ನು ಪ್ರಕ್ರಿಯೆಗೊಳಿಸುವಲ್ಲಿ ದೋಷ',
        error_searching: '❌ ದೋಷ: {message}',
        error_updating_price: 'ಬೆಲೆಯನ್ನು ನವೀಕರಿಸುವಲ್ಲಿ ದೋಷ',
        center_on_me: '📍 ನನ್ನ ಮೇಲೆ ಕೇಂದ್ರೀಕರಿಸಿ',
        your_location_marker: '📍 ನಿಮ್ಮ ಸ್ಥಳ',
        admin_panel: 'ನಿರ್ವಾಹಕ ಫಲಕ',
        stock_management: 'ಸ್ಟಾಕ್ ನಿರ್ವಹಣೆ',
        reports: 'ವರದಿಗಳು',
        ai_health: 'AI ಆರೋಗ್ಯ',
        loading: 'ಲೋಡ್ ಆಗುತ್ತಿದೆ...',
        success: 'ಯಶಸ್ಸು',
        failed: 'ವಿಫಲವಾಗಿದೆ',
    }
};

let currentLang = localStorage.getItem('language') || 'en';

function t(key, params = {}) {
    const translation = TRANSLATIONS[currentLang]?.[key] || TRANSLATIONS.en[key] || key;
    return translation.replace(/\{(\w+)\}/g, (match, param) => params[param] || match);
}

function switchLanguage(lang) {
    currentLang = lang;
    localStorage.setItem('language', lang);
    document.body.setAttribute('data-lang', lang);
    
    // Update language buttons
    document.querySelectorAll('.lang-btn').forEach(btn => {
        btn.classList.toggle('active', btn.dataset.lang === lang);
    });
    
    // Update all elements with data-i18n
    document.querySelectorAll('[data-i18n]').forEach(el => {
        const key = el.getAttribute('data-i18n');
        if (el.tagName === 'INPUT' && el.hasAttribute('data-i18n-placeholder')) {
            el.placeholder = t(el.getAttribute('data-i18n-placeholder'));
        } else {
            el.textContent = t(key);
        }
    });
    
    // Update placeholders
    document.querySelectorAll('[data-i18n-placeholder]').forEach(el => {
        el.placeholder = t(el.getAttribute('data-i18n-placeholder'));
    });
}

// Initialize language
document.addEventListener('DOMContentLoaded', () => {
    switchLanguage(currentLang);
    
    // Language switcher buttons
    document.querySelectorAll('.lang-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            switchLanguage(btn.dataset.lang);
        });
    });
});

// Export for use in other scripts
window.i18n = { t, switchLanguage, currentLang: () => currentLang };

