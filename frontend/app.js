/**
 * Medzy - Clean, Lightweight Frontend
 * Tailwind CSS + Vanilla JavaScript
 */

const API_BASE = 'http://127.0.0.1:8000';

// Chatbot State
let chatbotOpen = false;
let currentMedicineContext = null;

// Global State
let map;
let userLocation = null;
let userMarker = null;
let pharmacyMarkers = [];
let routeLayer = null;
let selectedPharmacy = null;
let searchResults = [];
let currentMedicines = [];
let currentSearchMedicine = ''; // Store current searched medicine name

// Helper function to format 24-hour time to 12-hour with AM/PM
function formatTime12Hour(time24) {
    if (!time24) return '';
    try {
        const [hours, minutes] = time24.split(':').map(Number);
        const hour12 = hours === 0 ? 12 : (hours > 12 ? hours - 12 : hours);
        const ampm = hours < 12 ? 'AM' : 'PM';
        return `${hour12}:${minutes.toString().padStart(2, '0')} ${ampm}`;
    } catch (e) {
        return time24; // Return original if parsing fails
    }
}

// Initialize Map - Clean & Simple
function initMap() {
    try {
        const mapElement = document.getElementById('map');
        if (!mapElement) {
            setTimeout(initMap, 100);
            return;
        }
        
        if (typeof L === 'undefined') {
            setTimeout(initMap, 100);
            return;
        }
        
        if (mapElement.offsetWidth === 0 || mapElement.offsetHeight === 0) {
            mapElement.style.height = '700px';
            setTimeout(initMap, 50);
            return;
        }
        
        // Initialize map
        map = L.map('map', {
            center: [12.900207, 77.496010],
            zoom: 12,
            zoomControl: true,
            preferCanvas: true
        });
        
        // Add OpenStreetMap tiles
        L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
            attribution: '© OpenStreetMap contributors',
            maxZoom: 19,
            crossOrigin: 'anonymous'
        }).addTo(map);
        
        // Validate size
        setTimeout(() => map?.invalidateSize(), 100);
        setTimeout(() => map?.invalidateSize(), 300);
        
        console.log('✅ Map initialized');
        
        // Initialize app
        initializeApp();
        
    } catch (error) {
        console.error('Map init error:', error);
        setTimeout(initMap, 500);
    }
}

// Initialize on load
(function() {
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', () => {
            setTimeout(initMap, 100);
        });
    } else {
        setTimeout(initMap, 100);
    }
})();

function initializeApp() {
    initializeEventListeners();
    startImpactMeterPolling();
    
    // Initialize language on load
    if (window.i18n) {
        const savedLang = localStorage.getItem('language') || 'en';
        const langSelector = document.getElementById('languageSelector');
        if (langSelector) {
            langSelector.value = savedLang;
            window.i18n.switchLanguage(savedLang);
        }
    }
}

// Event Listeners
function initializeEventListeners() {
    // Get Location
    document.getElementById('getLocationBtn')?.addEventListener('click', getCurrentLocation);
    
    // Search
    document.getElementById('searchBtn')?.addEventListener('click', handleSearch);
    
    // Radius buttons
    document.querySelectorAll('.radius-btn').forEach(btn => {
        btn.addEventListener('click', function() {
            // Remove active class from all buttons
            document.querySelectorAll('.radius-btn').forEach(b => {
                b.classList.remove('active', 'bg-purple-100', 'dark:bg-purple-900', 'border-purple-500');
                b.classList.add('bg-gray-100', 'dark:bg-gray-700', 'border-gray-300', 'dark:border-gray-600');
            });
            // Add active class to clicked button
            this.classList.add('active', 'bg-purple-100', 'dark:bg-purple-900', 'border-purple-500');
            this.classList.remove('bg-gray-100', 'dark:bg-gray-700', 'border-gray-300', 'dark:border-gray-600');
            // Update hidden input
            const radius = parseInt(this.getAttribute('data-radius'));
            document.getElementById('radiusInput').value = radius;
        });
    });
    
    // Upload Prescription
    document.getElementById('prescriptionUpload')?.addEventListener('change', handleImageUpload);
    
    // Center Map
    document.getElementById('centerMapBtn')?.addEventListener('click', centerOnUser);
    
    // Language Selector
    document.getElementById('languageSelector')?.addEventListener('change', (e) => {
        if (window.i18n) {
            window.i18n.switchLanguage(e.target.value);
        }
    });
    
    // Medicine Input Enter key
    document.getElementById('medicineInput')?.addEventListener('keypress', (e) => {
        if (e.key === 'Enter' && e.ctrlKey) {
            handleSearch();
        }
    });
    
    // Modal close - general handler
    document.querySelectorAll('.close-modal, [class*="close"]').forEach(btn => {
        btn.addEventListener('click', (e) => {
            e.target.closest('.modal')?.classList.add('hidden');
        });
    });
    
    // Explain modal close button
    const closeExplainBtn = document.getElementById('closeExplainModalBtn');
    if (closeExplainBtn) {
        closeExplainBtn.addEventListener('click', () => {
            const modal = document.getElementById('explainModal');
            if (modal) {
                modal.classList.add('hidden');
            }
        });
    }
    
    // Close modal on Escape key
    document.addEventListener('keydown', (e) => {
        if (e.key === 'Escape') {
            const modal = document.getElementById('explainModal');
            if (modal && !modal.classList.contains('hidden')) {
                modal.classList.add('hidden');
            }
        }
    });
}

// Get Current Location
function getCurrentLocation() {
    if (!navigator.geolocation) {
        alert('Geolocation is not supported by your browser');
        return;
    }
    
    showLoading(true);
    navigator.geolocation.getCurrentPosition(
        (position) => {
            userLocation = {
                lat: position.coords.latitude,
                lon: position.coords.longitude
            };
            
            document.getElementById('userLat').textContent = userLocation.lat.toFixed(6);
            document.getElementById('userLon').textContent = userLocation.lon.toFixed(6);
            
            if (map) {
                map.setView([userLocation.lat, userLocation.lon], 14);
                
                if (userMarker) {
                    map.removeLayer(userMarker);
                }
                
                userMarker = L.marker([userLocation.lat, userLocation.lon], {
                    icon: L.divIcon({
                        className: 'user-marker',
                        html: '<div class="w-4 h-4 bg-blue-600 rounded-full border-2 border-white shadow-lg"></div>',
                        iconSize: [16, 16]
                    })
                }).addTo(map);
            }
            
            showLoading(false);
        },
        (error) => {
            console.error('Geolocation error:', error);
            alert('Unable to get your location. Please enter coordinates manually.');
            showLoading(false);
        }
    );
}

// Center on User
function centerOnUser() {
    if (userLocation && map) {
        map.setView([userLocation.lat, userLocation.lon], 14);
    } else {
        getCurrentLocation();
    }
}

// Handle Search
async function handleSearch() {
    const medicineInput = document.getElementById('medicineInput')?.value.trim();
    const radius = parseInt(document.getElementById('radiusInput')?.value || 1000); // Default to 1km
    
    if (!medicineInput) {
        alert('Please enter medicine names');
        return;
    }
    
    if (!userLocation) {
        alert('Please get your location first');
        return;
    }
    
    showLoading(true);
    
    try {
        const medicines = medicineInput.split(',').map(m => m.trim()).filter(m => m);
        currentMedicines = medicines;
        currentSearchMedicine = medicines[0]; // Store current searched medicine
        
        const response = await fetch(`${API_BASE}/search-text`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                medicine_name: medicines[0],
                lat: userLocation.lat,
                lon: userLocation.lon,
                radius_m: radius,  // Pass radius in meters (1km=1000m, 3km=3000m, 5km=5000m, 10km=10000m)
                mode: 'driving'
            })
        });
        
        if (!response.ok) throw new Error('Search failed');
        
        const data = await response.json();
        
        console.log('Search response:', data); // Debug log
        // Debug: Check if pharmacies have open/closed status
        if (data.pharmacies && data.pharmacies.length > 0) {
            console.log('First pharmacy sample:', {
                name: data.pharmacies[0].name,
                is_open: data.pharmacies[0].is_open,
                operating_hours: data.pharmacies[0].operating_hours,
                open_time: data.pharmacies[0].open_time,
                close_time: data.pharmacies[0].close_time
            });
        }
        
        // Check for substitute suggestions (only if no pharmacies found)
        const hasNoPharmacies = !data.pharmacies || data.pharmacies.length === 0;
        
        if (hasNoPharmacies && data.substitutes && data.substitutes.substitutes && data.substitutes.substitutes.length > 0) {
            displaySubstituteSuggestions(data.substitutes, medicines[0]);
        }
        
        if (data.pharmacies && data.pharmacies.length > 0) {
            // Sort pharmacies: those with medicine first, then by score
            const sorted = [...data.pharmacies].sort((a, b) => {
                if (a.has_medicine !== b.has_medicine) {
                    return a.has_medicine ? -1 : 1;
                }
                return (a.score || 999) - (b.score || 999);
            });
            
            // Store sorted results
            searchResults = sorted;
            displayResults(sorted);
            displayPharmaciesOnMap(sorted);
            
            // Set medicine context for chatbot
            if (medicines && medicines.length > 0) {
                setMedicineContext(medicines[0]);
            }
            
            // Show message about pharmacies without medicine
            const withMedicine = sorted.filter(p => p.has_medicine !== false).length;
            const withoutMedicine = sorted.length - withMedicine;
            if (withoutMedicine > 0) {
                console.log(`✅ Found ${sorted.length} pharmacies: ${withMedicine} with medicine, ${withoutMedicine} nearby (medicine not listed)`);
            } else {
                console.log(`✅ Found ${sorted.length} pharmacies with medicine`);
            }
        } else if (data.substitutes && data.substitutes.substitutes && data.substitutes.substitutes.length > 0) {
            // No pharmacies found, but we have substitutes - already shown above
            console.log('No pharmacies found, but substitutes are available');
        } else {
            // More helpful error message
            const errorMsg = `No pharmacies found within ${(radius / 1000).toFixed(1)} km.\n\n` +
                `Try:\n` +
                `- Increasing the search radius\n` +
                `- Checking if your location is correct\n` +
                `- Verifying the medicine name is correct`;
            alert(errorMsg);
            console.error('No pharmacies in response:', data);
        }
        
    } catch (error) {
        console.error('Search error:', error);
        alert('Error searching for pharmacies');
    } finally {
        showLoading(false);
    }
}

// Display Substitute Suggestions
function displaySubstituteSuggestions(substitutesData, originalMedicine) {
    const resultsSection = document.getElementById('resultsSection');
    const resultsList = document.getElementById('resultsList');
    
    if (!resultsSection || !resultsList) return;
    
    resultsSection.classList.remove('hidden');
    
    const substitutes = substitutesData.substitutes || [];
    const bestSubstitute = substitutesData.best_substitute;
    
    let html = `
        <div class="bg-yellow-50 dark:bg-yellow-900/20 border-2 border-yellow-400 dark:border-yellow-600 rounded-lg p-4 mb-4">
            <div class="flex items-start gap-3">
                <i class="fas fa-info-circle text-yellow-600 dark:text-yellow-400 text-xl mt-1"></i>
                <div class="flex-1">
                    <h3 class="font-bold text-yellow-800 dark:text-yellow-300 mb-2">
                        "${originalMedicine}" not found nearby
                    </h3>
                    <p class="text-sm text-yellow-700 dark:text-yellow-400 mb-3">
                        Don't worry! Here are some alternatives that work similarly:
                    </p>
                    
                    ${bestSubstitute && bestSubstitute.name ? `
                        <div class="bg-white dark:bg-gray-800 rounded-lg p-3 mb-3 border border-yellow-300 dark:border-yellow-700">
                            <div class="flex items-center justify-between mb-2">
                                <span class="font-semibold text-green-600 dark:text-green-400">
                                    <i class="fas fa-star"></i> Best Alternative:
                                </span>
                                ${bestSubstitute.price ? `<span class="text-sm font-bold text-gray-700 dark:text-gray-300">₹${bestSubstitute.price.toFixed(2)}</span>` : ''}
                            </div>
                            <button 
                                onclick="searchForMedicine('${bestSubstitute.name.replace(/'/g, "\\'")}')" 
                                class="w-full bg-green-600 hover:bg-green-700 text-white py-2 px-4 rounded-lg font-semibold transition-colors mt-2"
                            >
                                Search for "${bestSubstitute.name}"
                            </button>
                            ${bestSubstitute.pharmacy ? `<p class="text-xs text-gray-600 dark:text-gray-400 mt-2">Available at: ${bestSubstitute.pharmacy}</p>` : ''}
                        </div>
                    ` : ''}
                    
                    <div class="space-y-2">
                        <p class="text-sm font-semibold text-yellow-800 dark:text-yellow-300">Other alternatives:</p>
                        <div class="flex flex-wrap gap-2">
                            ${substitutes.slice(0, 8).map(sub => `
                                <button 
                                    onclick="searchForMedicine('${String(sub).replace(/'/g, "\\'")}')" 
                                    class="bg-white dark:bg-gray-800 hover:bg-yellow-100 dark:hover:bg-gray-700 text-yellow-800 dark:text-yellow-300 border border-yellow-300 dark:border-yellow-700 py-1 px-3 rounded-lg text-sm font-medium transition-colors"
                                >
                                    ${sub}
                                </button>
                            `).join('')}
                        </div>
                        ${substitutes.length > 8 ? `<p class="text-xs text-gray-600 dark:text-gray-400 mt-2">+ ${substitutes.length - 8} more alternatives</p>` : ''}
                    </div>
                </div>
            </div>
        </div>
    `;
    
    resultsList.innerHTML = html;
}

// Search for a substitute medicine
async function searchForMedicine(medicineName) {
    // Update the input field
    const medicineInput = document.getElementById('medicineInput');
    if (medicineInput) {
        medicineInput.value = medicineName;
    }
    
    // Trigger search
    await handleSearch();
}

// Check substitutes available at a specific pharmacy
async function checkPharmacySubstitutes(pharmacyId, pharmacyName) {
    if (!currentSearchMedicine) {
        alert('No medicine searched yet');
        return;
    }
    
    try {
        showLoading(true);
        
        const response = await fetch(`${API_BASE}/check-pharmacy-substitutes`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                medicine_name: currentSearchMedicine,
                pharmacy_id: pharmacyId
            })
        });
        
        if (!response.ok) {
            throw new Error(`HTTP ${response.status}: ${response.statusText}`);
        }
        
        const data = await response.json();
        
        // Display substitutes in a modal
        showSubstituteModal(data, pharmacyName, data.available_substitutes || [], data.substitutes || []);
        
    } catch (error) {
        console.error('Error checking pharmacy substitutes:', error);
        alert('Error checking substitutes: ' + error.message);
    } finally {
        showLoading(false);
    }
}

// Show substitute modal
function showSubstituteModal(data, pharmacyName, available, allSubstitutes) {
    // Create modal HTML
    const modalHtml = `
        <div id="substituteModal" class="fixed inset-0 bg-black bg-opacity-50 z-50 flex items-center justify-center p-4" onclick="closeSubstituteModal()">
            <div class="bg-white dark:bg-gray-800 rounded-lg max-w-2xl w-full max-h-[90vh] overflow-y-auto" onclick="event.stopPropagation()">
                <div class="p-6">
                    <div class="flex justify-between items-center mb-4">
                        <h2 class="text-2xl font-bold text-gray-800 dark:text-gray-200">
                            <i class="fas fa-exchange-alt text-yellow-600"></i> Substitutes at ${pharmacyName}
                        </h2>
                        <button onclick="closeSubstituteModal()" class="text-gray-500 hover:text-gray-700 dark:text-gray-400 dark:hover:text-gray-200 text-2xl">&times;</button>
                    </div>
                    
                    <div class="mb-4">
                        <p class="text-gray-600 dark:text-gray-400">
                            Looking for substitutes for: <span class="font-semibold text-purple-600 dark:text-purple-400">"${data.original_medicine}"</span>
                        </p>
                    </div>
                    
                    ${available.length > 0 ? `
                        <div class="bg-green-50 dark:bg-green-900/20 border border-green-200 dark:border-green-800 rounded-lg p-4 mb-4">
                            <h3 class="font-semibold text-green-800 dark:text-green-300 mb-3">
                                <i class="fas fa-check-circle"></i> Available Substitutes (${available.length})
                            </h3>
                            <div class="space-y-3">
                                ${available.map((sub, index) => `
                                    <div class="bg-white dark:bg-gray-700 rounded-lg p-3 border border-green-200 dark:border-green-700">
                                        <div class="flex justify-between items-center">
                                            <div>
                                                <p class="font-semibold text-gray-800 dark:text-gray-200">${sub.name}</p>
                                                <p class="text-sm text-gray-600 dark:text-gray-400">Works like ${data.original_medicine}</p>
                                            </div>
                                            <div class="text-right">
                                                <p class="text-lg font-bold text-green-600 dark:text-green-400">₹${sub.price.toFixed(2)}</p>
                                                <p class="text-xs text-gray-500 dark:text-gray-400">Stock: ${sub.stock}</p>
                                            </div>
                                        </div>
                                    </div>
                                `).join('')}
                            </div>
                        </div>
                    ` : `
                        <div class="bg-yellow-50 dark:bg-yellow-900/20 border border-yellow-200 dark:border-yellow-800 rounded-lg p-4 mb-4">
                            <p class="text-yellow-800 dark:text-yellow-300">
                                <i class="fas fa-info-circle"></i> No substitutes available at this pharmacy.
                            </p>
                        </div>
                    `}
                    
                    ${allSubstitutes.length > 0 ? `
                        <div class="mb-4">
                            <h3 class="font-semibold text-gray-800 dark:text-gray-200 mb-3">
                                <i class="fas fa-search"></i> Other Alternatives - Click to Search:
                            </h3>
                            <p class="text-sm text-gray-600 dark:text-gray-400 mb-3">
                                Click any alternative below to search for it at all nearby pharmacies:
                            </p>
                            <div class="grid grid-cols-2 md:grid-cols-3 gap-2">
                                ${allSubstitutes.slice(0, 9).map(sub => `
                                    <button 
                                        onclick="searchSubstituteAndClose('${String(sub).replace(/'/g, "\\'")}')" 
                                        class="bg-purple-100 dark:bg-purple-900 hover:bg-purple-200 dark:hover:bg-purple-800 text-purple-800 dark:text-purple-300 px-4 py-3 rounded-lg text-sm font-medium transition-all transform hover:scale-105 hover:shadow-md border-2 border-purple-200 dark:border-purple-700"
                                    >
                                        <i class="fas fa-pills mr-2"></i> ${sub}
                                    </button>
                                `).join('')}
                            </div>
                            ${allSubstitutes.length > 9 ? `<p class="text-xs text-gray-500 dark:text-gray-400 mt-2">+ ${allSubstitutes.length - 9} more alternatives available</p>` : ''}
                        </div>
                    ` : ''}
                    
                    <div class="flex justify-end gap-2 mt-4">
                        <button onclick="closeSubstituteModal()" class="px-4 py-2 bg-gray-300 dark:bg-gray-600 hover:bg-gray-400 dark:hover:bg-gray-500 text-gray-800 dark:text-gray-200 rounded-lg transition-colors">
                            Close
                        </button>
                    </div>
                </div>
            </div>
        </div>
    `;
    
    // Remove existing modal if any
    const existingModal = document.getElementById('substituteModal');
    if (existingModal) {
        existingModal.remove();
    }
    
    // Add modal to body
    document.body.insertAdjacentHTML('beforeend', modalHtml);
}

// Close substitute modal
function closeSubstituteModal() {
    const modal = document.getElementById('substituteModal');
    if (modal) {
        modal.remove();
    }
}

// Search for a substitute medicine and close modal
async function searchSubstituteAndClose(medicineName) {
    // Close the modal first
    closeSubstituteModal();
    
    // Update the input field
    const medicineInput = document.getElementById('medicineInput');
    if (medicineInput) {
        medicineInput.value = medicineName;
    }
    
    // Show loading state
    showLoading(true);
    
    // Small delay to let modal close smoothly
    await new Promise(resolve => setTimeout(resolve, 300));
    
    // Trigger search - this will show results with availability
    await handleSearch();
    
    // Scroll to results section
    const resultsSection = document.getElementById('resultsSection');
    if (resultsSection) {
        resultsSection.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }
}

// Display Results
function displayResults(pharmacies) {
    const resultsSection = document.getElementById('resultsSection');
    const resultsList = document.getElementById('resultsList');
    
    if (!resultsSection || !resultsList) return;
    
    resultsSection.classList.remove('hidden');
    
    // Sort: pharmacies with medicine first, then by score
    const sortedPharmacies = [...pharmacies].sort((a, b) => {
        // Prioritize pharmacies with medicine
        if (a.has_medicine !== b.has_medicine) {
            return a.has_medicine ? -1 : 1;
        }
        // Then sort by score (lower is better)
        return (a.score || 999) - (b.score || 999);
    });
    
    // Show up to 30 pharmacies in results list
    resultsList.innerHTML = sortedPharmacies.slice(0, 30).map((pharmacy, index) => `
        <div class="border border-gray-200 dark:border-gray-700 rounded-lg p-4 hover:shadow-md transition-shadow cursor-pointer ${!pharmacy.has_medicine ? 'opacity-75 bg-gray-50 dark:bg-gray-800' : ''}" onclick="selectPharmacy(${index})">
            <div class="flex justify-between items-start mb-2">
                <h3 class="font-semibold text-gray-800 dark:text-gray-200">${pharmacy.name || 'Unknown Pharmacy'}</h3>
                <div class="flex items-center gap-2">
                    ${!pharmacy.has_medicine ? '<span class="text-xs bg-yellow-100 dark:bg-yellow-900 text-yellow-700 dark:text-yellow-300 px-2 py-1 rounded">Medicine Not Listed</span>' : ''}
                    <span class="text-xs bg-purple-100 dark:bg-purple-900 text-purple-600 dark:text-purple-300 px-2 py-1 rounded">#${index + 1}</span>
                </div>
            </div>
            <div class="text-sm text-gray-600 dark:text-gray-400 space-y-1">
                ${(() => {
                    // Always show operating hours prominently
                    const hours = pharmacy.operating_hours || 
                        (pharmacy.open_time && pharmacy.close_time ? 
                            `${formatTime12Hour(pharmacy.open_time)} - ${formatTime12Hour(pharmacy.close_time)}` : 
                            null);
                    
                    if (hours) {
                        if (pharmacy.is_open === true) {
                            return `<div class="flex items-center gap-2">
                                <i class="fas fa-circle text-green-500 text-xs"></i>
                                <span class="text-green-600 dark:text-green-400 font-semibold">Open Now</span>
                            </div>
                            <div class="flex items-center gap-2 text-gray-700 dark:text-gray-300">
                                <i class="fas fa-clock text-purple-500"></i>
                                <span class="font-medium">${hours}</span>
                            </div>`;
                        } else if (pharmacy.is_open === false) {
                            return `<div class="flex items-center gap-2">
                                <i class="fas fa-circle text-red-500 text-xs"></i>
                                <span class="text-red-600 dark:text-red-400 font-semibold">Closed</span>
                            </div>
                            <div class="flex items-center gap-2 text-gray-700 dark:text-gray-300">
                                <i class="fas fa-clock text-purple-500"></i>
                                <span class="font-medium">Open: ${hours}</span>
                            </div>`;
                        } else {
                            return `<div class="flex items-center gap-2 text-gray-700 dark:text-gray-300">
                                <i class="fas fa-clock text-purple-500"></i>
                                <span class="font-medium">Hours: ${hours}</span>
                            </div>`;
                        }
                    } else {
                        return '<div><i class="fas fa-clock text-gray-500"></i> <span class="text-gray-600 dark:text-gray-400">Hours: Not available</span></div>';
                    }
                })()}
                ${pharmacy.eta_minutes ? `<div><i class="fas fa-clock"></i> ETA: ${pharmacy.eta_minutes.toFixed(1)} min</div>` : ''}
                ${pharmacy.price ? `<div><i class="fas fa-rupee-sign"></i> Price: ₹${pharmacy.price.toFixed(2)}</div>` : (!pharmacy.has_medicine ? '<div><i class="fas fa-info-circle text-yellow-600"></i> Price not available</div>' : '')}
                ${pharmacy.distance_m ? `<div><i class="fas fa-route"></i> Distance: ${(pharmacy.distance_m / 1000).toFixed(2)} km</div>` : ''}
                ${pharmacy.has_medicine ? (pharmacy.stock > 0 ? `<div><i class="fas fa-check-circle text-green-600"></i> In Stock (${pharmacy.stock})</div>` : '<div><i class="fas fa-times-circle text-red-600"></i> Out of Stock</div>') : '<div><i class="fas fa-question-circle text-gray-500"></i> Stock status unknown</div>'}
            </div>
            <div class="mt-3 flex gap-2">
                <button onclick="event.stopPropagation(); getDirections(${index})" class="flex-1 bg-blue-600 hover:bg-blue-700 text-white py-2 px-3 rounded text-sm transition-colors">
                    <i class="fas fa-directions"></i> Directions
                </button>
                ${!pharmacy.has_medicine && currentSearchMedicine ? `
                    <button onclick="event.stopPropagation(); checkPharmacySubstitutes('${pharmacy.id}', '${(pharmacy.name || 'Unknown').replace(/'/g, "\\'")}')" class="flex-1 bg-yellow-600 hover:bg-yellow-700 text-white py-2 px-3 rounded text-sm transition-colors">
                        <i class="fas fa-exchange-alt"></i> Check Substitutes
                    </button>
                ` : `
                    <button onclick="event.stopPropagation(); showExplainability(${index})" class="flex-1 bg-purple-600 hover:bg-purple-700 text-white py-2 px-3 rounded text-sm transition-colors">
                        <i class="fas fa-info-circle"></i> Why?
                    </button>
                `}
            </div>
        </div>
    `).join('');
}

// Display Pharmacies on Map
function displayPharmaciesOnMap(pharmacies) {
    if (!map) return;
    
    // Clear existing markers
    pharmacyMarkers.forEach(marker => map.removeLayer(marker));
    pharmacyMarkers = [];
    
    // Pharmacies are already sorted from backend
    // Add markers (show up to 50 on map)
    pharmacies.slice(0, 50).forEach((pharmacy, index) => {
        if (pharmacy.lat && pharmacy.lon) {
            // Use green for pharmacies with medicine, orange for others
            const colorClass = pharmacy.has_medicine !== false ? 'bg-green-600' : 'bg-orange-500';
            const marker = L.marker([pharmacy.lat, pharmacy.lon], {
                icon: L.divIcon({
                    className: 'pharmacy-marker',
                    html: `<div class="w-6 h-6 ${colorClass} rounded-full border-2 border-white shadow-lg flex items-center justify-center text-white text-xs font-bold">${index + 1}</div>`,
                    iconSize: [24, 24]
                })
            }).addTo(map);
            
            // Always show operating hours prominently
            const hours = pharmacy.operating_hours || 
                (pharmacy.open_time && pharmacy.close_time ? 
                    `${formatTime12Hour(pharmacy.open_time)} - ${formatTime12Hour(pharmacy.close_time)}` : 
                    'Hours: Not available');
            
            // Status display (Open/Closed) with hours
            let statusHtml = '';
            if (pharmacy.is_open === true) {
                statusHtml = '<span style="color: green; font-weight: bold;">● Open Now</span>';
            } else if (pharmacy.is_open === false) {
                statusHtml = '<span style="color: red; font-weight: bold;">● Closed</span>';
            }
            
            const popupContent = `
                <strong>${pharmacy.name || 'Pharmacy'}</strong><br>
                ${statusHtml ? statusHtml + '<br>' : ''}
                <span style="color: #7c3aed; font-weight: 600;">🕐 Open: ${hours}</span><br>
                ${pharmacy.has_medicine === false ? '<span style="color: orange;">⚠️ Medicine Not Listed</span><br>' : ''}
                ${pharmacy.eta_minutes ? `ETA: ${pharmacy.eta_minutes.toFixed(1)} min<br>` : ''}
                ${pharmacy.price ? `Price: ₹${pharmacy.price.toFixed(2)}<br>` : (pharmacy.has_medicine === false ? 'Price: Not available<br>' : '')}
                ${pharmacy.distance_m ? `Distance: ${(pharmacy.distance_m / 1000).toFixed(2)} km<br>` : ''}
                <button onclick="window.getDirections(${index})" class="mt-2 bg-blue-600 text-white px-3 py-1 rounded text-sm">Directions</button>
            `;
            
            marker.bindPopup(popupContent);
            
            pharmacyMarkers.push(marker);
        }
    });
    
    // Fit bounds
    if (pharmacyMarkers.length > 0 && userMarker) {
        const group = new L.featureGroup([userMarker, ...pharmacyMarkers]);
        map.fitBounds(group.getBounds().pad(0.1));
    }
}

// Select Pharmacy
function selectPharmacy(index) {
    selectedPharmacy = searchResults[index];
    if (selectedPharmacy && map) {
        map.setView([selectedPharmacy.lat, selectedPharmacy.lon], 15);
        pharmacyMarkers[index]?.openPopup();
    }
    
    // Update impact meter when pharmacy is selected
    if (selectedPharmacy && searchResults.length > 0) {
        updateImpactOnPharmacySelection(selectedPharmacy, searchResults);
    }
}

// Update impact when pharmacy is selected
async function updateImpactOnPharmacySelection(selectedPharmacy, allPharmacies) {
    try {
        // Calculate baseline (average of all pharmacies)
        const avgPrice = allPharmacies.reduce((sum, p) => sum + (p.price || 0), 0) / allPharmacies.length;
        const avgETA = allPharmacies.reduce((sum, p) => sum + (p.eta_minutes || 0), 0) / allPharmacies.length;
        
        // Get selected pharmacy values
        const chosenPrice = selectedPharmacy.price || 0;
        const chosenETA = selectedPharmacy.eta_minutes || 0;
        
        // Calculate savings and reductions
        const savings = Math.max(0, avgPrice - chosenPrice);
        const etaReduction = Math.max(0, avgETA - chosenETA);
        
        // Calculate distance saved (if applicable)
        let kmSaved = 0;
        if (selectedPharmacy.distance_m && allPharmacies.length > 0) {
            const avgDistance = allPharmacies.reduce((sum, p) => sum + (p.distance_m || 0), 0) / allPharmacies.length;
            kmSaved = Math.max(0, (avgDistance - (selectedPharmacy.distance_m || 0)) / 1000);
        }
        
        // Send impact event
        await fetch(`${API_BASE}/impact/ingest`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                event_type: 'pharmacy_selected',
                event_data: {
                    baseline_price: avgPrice,
                    chosen_price: chosenPrice,
                    baseline_eta_minutes: avgETA,
                    chosen_eta_minutes: chosenETA,
                    km_saved: kmSaved
                }
            })
        });
        
        // Immediately update impact meter
        setTimeout(() => {
            fetch(`${API_BASE}/impact/today`).then(r => r.json()).then(data => {
                const rupeesEl = document.getElementById('impactRupees');
                const etaEl = document.getElementById('impactETA');
                const carbonEl = document.getElementById('impactCarbon');
                if (rupeesEl) rupeesEl.textContent = `₹${(data.rupees_saved || 0).toFixed(0)}`;
                if (etaEl) etaEl.textContent = `${(data.eta_reduction_minutes || 0).toFixed(1)} min`;
                if (carbonEl) carbonEl.textContent = `${(data.carbon_saved_kg || 0).toFixed(2)} kg`;
            }).catch(() => {});
        }, 500);
        
    } catch (error) {
        console.error('Failed to update impact:', error);
    }
}

// Get Directions
window.getDirections = function(index) {
    const pharmacy = searchResults[index];
    if (!pharmacy || !userLocation) return;
    
    const url = `https://www.google.com/maps/dir/?api=1&origin=${userLocation.lat},${userLocation.lon}&destination=${pharmacy.lat},${pharmacy.lon}&travelmode=driving`;
    window.open(url, '_blank');
};

// Show Explainability
window.showExplainability = function(index) {
    const pharmacy = searchResults[index];
    if (!pharmacy) return;
    
    const modal = document.getElementById('explainModal');
    const content = document.getElementById('explainContent');
    
    if (modal && content) {
        content.innerHTML = `
            <div class="space-y-3">
                <div class="bg-purple-50 dark:bg-purple-900 p-4 rounded-lg">
                    <h3 class="font-semibold mb-2">${pharmacy.name}</h3>
                    <p class="text-sm text-gray-600 dark:text-gray-400">Ranked #${index + 1} based on:</p>
                </div>
                <div class="space-y-2">
                    <div class="flex justify-between items-center">
                        <span>Price Score</span>
                        <span class="font-semibold">${(pharmacy.price_score || 0).toFixed(1)}%</span>
                    </div>
                    <div class="flex justify-between items-center">
                        <span>ETA Score</span>
                        <span class="font-semibold">${(pharmacy.eta_score || 0).toFixed(1)}%</span>
                    </div>
                    <div class="flex justify-between items-center">
                        <span>Distance Score</span>
                        <span class="font-semibold">${(pharmacy.distance_score || 0).toFixed(1)}%</span>
                    </div>
                    ${pharmacy.availability_score ? `
                    <div class="flex justify-between items-center">
                        <span>Availability Score</span>
                        <span class="font-semibold">${(pharmacy.availability_score || 0).toFixed(1)}%</span>
                    </div>
                    ` : ''}
                    ${pharmacy.explanation ? `
                    <div class="mt-3 pt-3 border-t border-gray-200 dark:border-gray-700">
                        <p class="text-sm text-gray-600 dark:text-gray-400"><strong>Explanation:</strong> ${pharmacy.explanation}</p>
                    </div>
                    ` : ''}
                </div>
            </div>
        `;
        modal.classList.remove('hidden');
    }
};

// Close Explainability Modal
window.closeExplainModal = function(event) {
    if (event) {
        event.stopPropagation();
    }
    const modal = document.getElementById('explainModal');
    if (modal) {
        modal.classList.add('hidden');
    }
};

// Handle Image Upload
async function handleImageUpload(event) {
    const file = event.target.files[0];
    if (!file) return;
    
    showLoading(true);
    
    const formData = new FormData();
    formData.append('file', file);
    
    const ocrResult = document.getElementById('ocrResult');
    const ocrText = document.getElementById('ocrText');
    const ocrMedicines = document.getElementById('ocrMedicines');
    
    // Show processing message
    if (ocrResult) {
        ocrResult.classList.remove('hidden');
        if (ocrText) ocrText.textContent = window.i18n?.t('processing_image') || 'Processing image...';
        if (ocrMedicines) ocrMedicines.textContent = '';
    }
    
    try {
        const response = await fetch(`${API_BASE}/ocr_extract`, {
            method: 'POST',
            body: formData
        });
        
        if (!response.ok) {
            const errorData = await response.json().catch(() => ({}));
            throw new Error(errorData.error || `HTTP ${response.status}: OCR request failed`);
        }
        
        const data = await response.json();
        
        // Check for error in response
        if (data.error) {
            throw new Error(data.error);
        }
        
        // Display extracted text
        if (ocrText) {
            if (data.text && data.text.trim()) {
                ocrText.textContent = data.text;
            } else if (data.medicine && data.medicine.extracted_text) {
                ocrText.textContent = data.medicine.extracted_text;
            } else {
                ocrText.textContent = window.i18n?.t('no_text_extracted') || 'No text extracted from image.';
            }
        }
        
        // Display extracted medicines - support both formats
        const medicines = [];
        
        // Check for medicines array first (new format)
        if (data.medicines && Array.isArray(data.medicines)) {
            data.medicines.forEach(m => {
                if (m.drug || m.name || m.drug_name) {
                    medicines.push({
                        name: m.drug || m.name || m.drug_name,
                        strength: m.strength || '',
                        form: m.form || '',
                        quantity: m.quantity || '',
                        frequency: m.frequency || '',
                        confidence: m.confidence || 0
                    });
                }
            });
        }
        
        // Fallback to single medicine format (backward compatibility)
        if (medicines.length === 0 && data.medicine) {
            const med = data.medicine;
            if (med.drug) {
                medicines.push({
                    name: med.drug,
                    strength: med.strength || '',
                    form: med.form || '',
                    quantity: med.quantity || '',
                    frequency: med.frequency || '',
                    confidence: med.confidence || 0
                });
            }
        }
        
        if (ocrMedicines) {
            if (medicines.length > 0) {
                // Use proper translation with count parameter
                const countText = window.i18n?.t('medicines_found', { count: medicines.length }) || `Found ${medicines.length} medicine(s)`;
                
                ocrMedicines.innerHTML = `
                    <div class="mb-2 text-sm font-semibold text-green-700 dark:text-green-300">${countText}</div>
                    ${medicines.map((m, idx) => `
                        <div class="mb-2 p-2 bg-green-50 dark:bg-green-900 rounded border border-green-200 dark:border-green-700">
                            <div class="font-semibold text-green-800 dark:text-green-200">${idx + 1}. ${m.name}</div>
                            ${m.strength ? `<div class="text-xs text-gray-600 dark:text-gray-400"><i class="fas fa-weight"></i> Strength: ${m.strength}</div>` : ''}
                            ${m.form ? `<div class="text-xs text-gray-600 dark:text-gray-400"><i class="fas fa-pills"></i> Form: ${m.form}</div>` : ''}
                            ${m.quantity ? `<div class="text-xs text-gray-600 dark:text-gray-400"><i class="fas fa-calculator"></i> Quantity: ${m.quantity}</div>` : ''}
                            ${m.frequency ? `<div class="text-xs text-gray-600 dark:text-gray-400"><i class="fas fa-clock"></i> Frequency: ${m.frequency}</div>` : ''}
                            ${m.confidence ? `<div class="text-xs text-gray-500 mt-1"><i class="fas fa-check-circle"></i> Confidence: ${(m.confidence * 100).toFixed(0)}%</div>` : ''}
                        </div>
                    `).join('')}
                `;
                
                // Auto-fill medicine input
                const medicineNames = medicines.map(m => m.name).filter(Boolean).join(', ');
                const medicineInput = document.getElementById('medicineInput');
                if (medicineInput && medicineNames) {
                    medicineInput.value = medicineNames;
                    // Set medicine context for chatbot
                    if (medicines.length > 0 && medicines[0].name) {
                        setMedicineContext(medicines[0].name);
                    }
                }
            } else {
                ocrMedicines.innerHTML = `<div class="text-yellow-600 dark:text-yellow-400 text-sm">${window.i18n?.t('no_medicines_detected') || 'No medicines detected. Please enter manually.'}</div>`;
            }
        }
        
        // Show result container
        if (ocrResult) {
            ocrResult.classList.remove('hidden');
        }
        
    } catch (error) {
        console.error('OCR error:', error);
        if (ocrText) {
            ocrText.textContent = window.i18n?.t('error_processing_image') || 'Error processing image';
        }
        if (ocrMedicines) {
            const errorMsg = error.message || 'Failed to extract text. Please ensure the image is clear and contains readable text.';
            ocrMedicines.innerHTML = `<div class="text-red-600 dark:text-red-400 text-sm"><i class="fas fa-exclamation-triangle"></i> ${errorMsg}</div>`;
        }
        if (ocrResult) {
            ocrResult.classList.remove('hidden');
        }
    } finally {
        showLoading(false);
    }
}

// Impact Meter
function startImpactMeterPolling() {
    async function updateImpact() {
        try {
            const response = await fetch(`${API_BASE}/impact/today`);
            if (response.ok) {
                const data = await response.json();
                
                // Update ₹ Saved
                const rupeesEl = document.getElementById('impactRupees');
                if (rupeesEl) {
                    rupeesEl.textContent = `₹${(data.rupees_saved || 0).toFixed(0)}`;
                }
                
                // Update ETA Reduction
                const etaEl = document.getElementById('impactETA');
                if (etaEl) {
                    const etaReduction = data.eta_reduction_minutes || data.eta_reduction || 0;
                    etaEl.textContent = `${parseFloat(etaReduction).toFixed(1)} min`;
                }
                
                // Update CO₂ Saved
                const carbonEl = document.getElementById('impactCarbon');
                if (carbonEl) {
                    const carbonKg = data.carbon_saved_kg || ((data.carbon_saved_g || 0) / 1000);
                    carbonEl.textContent = `${parseFloat(carbonKg).toFixed(2)} kg`;
                }
            }
        } catch (error) {
            console.error('Impact meter error:', error);
        }
    }
    
    // Update immediately and then every 5 seconds
    updateImpact();
    setInterval(updateImpact, 5000);
}

// Utility Functions
function showLoading(show) {
    const overlay = document.getElementById('loadingOverlay');
    if (overlay) {
        overlay.classList.toggle('hidden', !show);
    }
}

// Load All Pharmacies
async function loadAllPharmacies() {
    if (!map) return;
    
    try {
        const response = await fetch(`${API_BASE}/pharmacies`);
        if (response.ok) {
            const data = await response.json();
            if (data.pharmacies && data.pharmacies.length > 0) {
                data.pharmacies.slice(0, 50).forEach(pharmacy => {
                    if (pharmacy.lat && pharmacy.lon) {
                        L.circleMarker([pharmacy.lat, pharmacy.lon], {
                            radius: 4,
                            fillColor: '#667eea',
                            color: '#fff',
                            weight: 1,
                            opacity: 0.7,
                            fillOpacity: 0.7
                        }).addTo(map);
                    }
                });
            }
        }
    } catch (error) {
        console.error('Error loading pharmacies:', error);
    }
}

// Load pharmacies after map is ready
setTimeout(loadAllPharmacies, 1000);

// ============================================================================
// AI Chatbot Functions
// ============================================================================

function toggleChatbot() {
    const container = document.getElementById('chatbotContainer');
    const toggleBtn = document.getElementById('chatbotToggleBtn');
    
    if (!container || !toggleBtn) return;
    
    chatbotOpen = !chatbotOpen;
    
    if (chatbotOpen) {
        container.classList.remove('hidden');
        toggleBtn.classList.add('hidden');
    } else {
        container.classList.add('hidden');
        toggleBtn.classList.remove('hidden');
    }
}

// Close chatbot
document.addEventListener('DOMContentLoaded', function() {
    const closeBtn = document.getElementById('closeChatbotBtn');
    if (closeBtn) {
        closeBtn.addEventListener('click', toggleChatbot);
    }
});

// Send chatbot message
async function sendChatbotMessage() {
    const input = document.getElementById('chatbotInput');
    const messagesContainer = document.getElementById('chatbotMessages');
    const sendBtn = document.getElementById('chatbotSendBtn');
    
    if (!input || !messagesContainer) return;
    
    const message = input.value.trim();
    if (!message) return;
    
    // Disable input and button
    input.disabled = true;
    sendBtn.disabled = true;
    sendBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i>';
    
    // Add user message to chat
    addChatMessage('user', message);
    input.value = '';
    
    // Show typing indicator
    const typingId = addTypingIndicator();
    
    try {
        // Determine if this is a medicine-specific query
        const isMedicineQuery = message.toLowerCase().includes('dolo') || 
                                message.toLowerCase().includes('paracetamol') ||
                                message.toLowerCase().includes('crocin') ||
                                message.toLowerCase().includes('medicine') ||
                                message.toLowerCase().includes('tablet') ||
                                message.toLowerCase().includes('drug') ||
                                message.toLowerCase().includes('used for') ||
                                message.toLowerCase().includes('what is') ||
                                message.toLowerCase().includes('side effect') ||
                                message.toLowerCase().includes('dosage');
        
        // Extract medicine name if present
        let medicineName = null;
        if (currentMedicineContext) {
            medicineName = currentMedicineContext;
        } else if (isMedicineQuery) {
            // Try to extract medicine name from message
            const medicineMatch = message.match(/(?:what is|tell me about|dolo|crocin|paracetamol|aspirin|ibuprofen|metformin|azithromycin|amoxicillin)[\s\w]+/i);
            if (medicineMatch) {
                medicineName = medicineMatch[0].replace(/(what is|tell me about)/i, '').trim();
            }
        }
        
        // Call appropriate endpoint
        const endpoint = medicineName ? '/chatbot/medicine-info' : '/chatbot/chat';
        const response = await fetch(`${API_BASE}${endpoint}`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                message: message,
                medicine_name: medicineName,
                context: currentMedicineContext
            })
        });
        
        const data = await response.json();
        
        // Remove typing indicator
        removeTypingIndicator(typingId);
        
        if (data.success) {
            // Add AI response
            addChatMessage('assistant', data.response);
        } else {
            // Show error message
            addChatMessage('assistant', data.response || 'Sorry, I encountered an error. Please try again.');
        }
        
    } catch (error) {
        console.error('Chatbot error:', error);
        removeTypingIndicator(typingId);
        addChatMessage('assistant', 'Sorry, I encountered an error. Please try again later.');
    } finally {
        // Re-enable input and button
        input.disabled = false;
        sendBtn.disabled = false;
        sendBtn.innerHTML = '<i class="fas fa-paper-plane"></i>';
        input.focus();
    }
}

// Add message to chat
function addChatMessage(role, text) {
    const messagesContainer = document.getElementById('chatbotMessages');
    if (!messagesContainer) return;
    
    const messageDiv = document.createElement('div');
    messageDiv.className = `flex items-start gap-2 ${role === 'user' ? 'flex-row-reverse' : ''}`;
    
    if (role === 'user') {
        messageDiv.innerHTML = `
            <div class="bg-purple-600 rounded-full p-2">
                <i class="fas fa-user text-white text-xs"></i>
            </div>
            <div class="bg-purple-100 dark:bg-purple-900 rounded-lg p-3 shadow-sm max-w-[80%]">
                <p class="text-sm text-gray-800 dark:text-gray-200">${escapeHtml(text)}</p>
            </div>
        `;
    } else {
        messageDiv.innerHTML = `
            <div class="bg-purple-100 dark:bg-purple-900 rounded-full p-2">
                <i class="fas fa-robot text-purple-600 dark:text-purple-400"></i>
            </div>
            <div class="bg-white dark:bg-gray-800 rounded-lg p-3 shadow-sm max-w-[80%]">
                <p class="text-sm text-gray-700 dark:text-gray-300 whitespace-pre-wrap">${escapeHtml(text)}</p>
            </div>
        `;
    }
    
    messagesContainer.appendChild(messageDiv);
    
    // Scroll to bottom
    messagesContainer.scrollTop = messagesContainer.scrollHeight;
}

// Add typing indicator
function addTypingIndicator() {
    const messagesContainer = document.getElementById('chatbotMessages');
    if (!messagesContainer) return null;
    
    const typingId = 'typing-' + Date.now();
    const typingDiv = document.createElement('div');
    typingDiv.id = typingId;
    typingDiv.className = 'flex items-start gap-2';
    typingDiv.innerHTML = `
        <div class="bg-purple-100 dark:bg-purple-900 rounded-full p-2">
            <i class="fas fa-robot text-purple-600 dark:text-purple-400"></i>
        </div>
        <div class="bg-white dark:bg-gray-800 rounded-lg p-3 shadow-sm">
            <div class="flex gap-1">
                <div class="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style="animation-delay: 0s"></div>
                <div class="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style="animation-delay: 0.2s"></div>
                <div class="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style="animation-delay: 0.4s"></div>
            </div>
        </div>
    `;
    
    messagesContainer.appendChild(typingDiv);
    messagesContainer.scrollTop = messagesContainer.scrollHeight;
    
    return typingId;
}

// Remove typing indicator
function removeTypingIndicator(typingId) {
    if (!typingId) return;
    const typingElement = document.getElementById(typingId);
    if (typingElement) {
        typingElement.remove();
    }
}

// Escape HTML to prevent XSS
function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// Set medicine context when user searches for a medicine
function setMedicineContext(medicineName) {
    currentMedicineContext = medicineName;
    
    // If chatbot is open, suggest asking about the medicine
    if (chatbotOpen && medicineName) {
        setTimeout(() => {
            addChatMessage('assistant', `I see you're looking for ${medicineName}. Would you like to know more about it? Ask me anything - its uses, side effects, dosage, or interactions.`);
        }, 500);
    }
}

// Make functions globally available
window.toggleChatbot = toggleChatbot;
window.sendChatbotMessage = sendChatbotMessage;
window.checkPharmacySubstitutes = checkPharmacySubstitutes;
window.closeSubstituteModal = closeSubstituteModal;
window.searchSubstituteAndClose = searchSubstituteAndClose;
