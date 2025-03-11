/**
 * Main application initialization
 */

// Initialize when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    // Initialize map
    const routeMap = new RouteMap();
    routeMap.initMap();
    
    // Initialize simulation
    const simulation = new ShipSimulation(routeMap);
    
    // Set default departure time to now
    const now = new Date();
    const localISOString = new Date(now.getTime() - now.getTimezoneOffset() * 60000).toISOString().slice(0, 16);
    document.getElementById('departureTime').value = localISOString;
    
    // Handle ship type selection
    document.getElementById('shipType').addEventListener('change', (event) => {
        const shipType = event.target.value;
        
        // Fetch ship type parameters
        fetch('/api/ship_types')
            .then(response => response.json())
            .then(data => {
                const shipParams = data[shipType];
                
                // Update form fields
                document.getElementById('maxSpeed').value = shipParams.max_speed;
                document.getElementById('fuelCapacity').value = shipParams.fuel_capacity;
                document.getElementById('fuelConsumptionRate').value = shipParams.fuel_consumption_rate;
            })
            .catch(error => {
                console.error('Error loading ship types:', error);
            });
    });
    
    // Handle route form submission
    document.getElementById('routeForm').addEventListener('submit', (event) => {
        event.preventDefault();
        
        // Show loading state
        const calculateBtn = document.getElementById('calculateRouteBtn');
        const originalBtnText = calculateBtn.innerHTML;
        calculateBtn.innerHTML = '<span class="spinner-border spinner-border-sm" role="status" aria-hidden="true"></span> Calculating...';
        calculateBtn.disabled = true;
        
        // Get form values
        const startLat = parseFloat(document.getElementById('startLat').value);
        const startLon = parseFloat(document.getElementById('startLon').value);
        const endLat = parseFloat(document.getElementById('endLat').value);
        const endLon = parseFloat(document.getElementById('endLon').value);
        const departureTime = document.getElementById('departureTime').value;
        
        // Get ship parameters
        const shipParams = {
            max_speed: parseFloat(document.getElementById('maxSpeed').value),
            fuel_capacity: parseFloat(document.getElementById('fuelCapacity').value),
            fuel_consumption_rate: parseFloat(document.getElementById('fuelConsumptionRate').value)
        };
        
        // Prepare request data
        const requestData = {
            start_lat: startLat,
            start_lon: startLon,
            end_lat: endLat,
            end_lon: endLon,
            departure_time: departureTime ? new Date(departureTime).toISOString() : new Date().toISOString(),
            ship_params: shipParams
        };
        
        // Call API to calculate routes
        fetch('/api/route', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(requestData)
        })
        .then(response => {
            if (!response.ok) {
                // Convert non-2xx HTTP responses into errors
                return response.text().then(text => {
                    try {
                        // Try to parse as JSON
                        const errorData = JSON.parse(text);
                        throw new Error(`Error calculating routes: ${errorData.error || 'HTTP error! Status: ' + response.status}`);
                    } catch (e) {
                        // If parsing fails, use the raw text
                        throw new Error(`Error calculating routes: HTTP error! Status: ${response.status}\n${text}`);
                    }
                });
            }
            return response.json();
        })
        .then(data => {
            // Display routes on map
            routeMap.displayRoutes(data.routes);
            
            // Reset button state
            calculateBtn.innerHTML = originalBtnText;
            calculateBtn.disabled = false;
        })
        .catch(error => {
            console.error('Error calculating routes:', error);
            
            // Show error message
            alert(`Error calculating routes: ${error.message}`);
            
            // Reset button state
            calculateBtn.innerHTML = originalBtnText;
            calculateBtn.disabled = false;
        });
    });
    
    // Add example coordinates for demo purposes
    document.getElementById('startLat').value = '8.3722';
    document.getElementById('startLon').value = '76.9968';
    document.getElementById('endLat').value = '6.9404';
    document.getElementById('endLon').value = '79.8464';
}); 