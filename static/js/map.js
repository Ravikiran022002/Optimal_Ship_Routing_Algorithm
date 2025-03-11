/**
 * Map handling and route visualization
 */

class RouteMap {
    constructor() {
        this.map = null;
        this.routes = [];
        this.routePolylines = [];
        this.environmentalLayer = null;
        this.shipMarker = null;
        this.selectedRouteIndex = null;
        this.bounds = null;
        
        // Ship icon for marker
        this.shipIcon = {
            path: 'M -10,0 L -7,-3 L 7,-3 L 10,0 L 7,3 L -7,3 Z', // Ship shape
            fillColor: '#0066ff',
            fillOpacity: 1,
            scale: 1.5,
            strokeColor: '#003399',
            strokeWeight: 1,
            rotation: 0
        };
    }
    
    /**
     * Initialize the Google Map
     */
    initMap() {
        // Default center (between the specified start and end points)
        const defaultCenter = { lat: 7.6563, lng: 78.4216 }; // Midpoint between the two locations
        
        // Create map
        this.map = new google.maps.Map(document.getElementById('map'), {
            center: defaultCenter,
            zoom: 7, // Closer zoom to see the area better
            mapTypeId: google.maps.MapTypeId.TERRAIN,
            mapTypeControl: true,
            mapTypeControlOptions: {
                style: google.maps.MapTypeControlStyle.DROPDOWN_MENU,
                position: google.maps.ControlPosition.TOP_RIGHT
            },
            fullscreenControl: true,
            streetViewControl: false
        });
        
        // Add event listeners
        this.addMapEventListeners();
    }
    
    /**
     * Add event listeners to the map
     */
    addMapEventListeners() {
        // Click event for selecting points
        this.map.addListener('click', (event) => {
            const lat = event.latLng.lat();
            const lng = event.latLng.lng();
            
            // If start point is empty, fill it
            if (!document.getElementById('startLat').value) {
                document.getElementById('startLat').value = lat.toFixed(4);
                document.getElementById('startLon').value = lng.toFixed(4);
            } 
            // If end point is empty, fill it
            else if (!document.getElementById('endLat').value) {
                document.getElementById('endLat').value = lat.toFixed(4);
                document.getElementById('endLon').value = lng.toFixed(4);
            }
        });
    }
    
    /**
     * Display multiple routes on the map
     * @param {Array} routes - Array of route objects
     */
    displayRoutes(routes) {
        // Clear existing routes
        this.clearRoutes();
        
        // Store routes data
        this.routes = routes;
        
        // Create bounds object to fit all routes
        this.bounds = new google.maps.LatLngBounds();
        
        // Add each route to the map
        routes.forEach((route, index) => {
            const path = route.waypoints.map(point => ({
                lat: point[0],
                lng: point[1]
            }));
            
            // Extend bounds with all points
            path.forEach(point => {
                this.bounds.extend(point);
            });
            
            // Create polyline for route
            const polyline = new google.maps.Polyline({
                path: path,
                geodesic: true,
                strokeColor: route.geojson.properties.color,
                strokeOpacity: 0.8,
                strokeWeight: 4
            });
            
            // Add to map
            polyline.setMap(this.map);
            
            // Store reference
            this.routePolylines.push(polyline);
            
            // Add click event to select route
            polyline.addListener('click', () => {
                this.selectRoute(index);
            });
            
            // Add start and end markers
            if (index === 0) {
                // Start marker
                new google.maps.Marker({
                    position: path[0],
                    map: this.map,
                    title: 'Start',
                    icon: {
                        path: google.maps.SymbolPath.CIRCLE,
                        scale: 7,
                        fillColor: '#4CAF50',
                        fillOpacity: 1,
                        strokeWeight: 2,
                        strokeColor: '#fff'
                    }
                });
                
                // End marker
                new google.maps.Marker({
                    position: path[path.length - 1],
                    map: this.map,
                    title: 'End',
                    icon: {
                        path: google.maps.SymbolPath.CIRCLE,
                        scale: 7,
                        fillColor: '#F44336',
                        fillOpacity: 1,
                        strokeWeight: 2,
                        strokeColor: '#fff'
                    }
                });
            }
        });
        
        // Fit map to bounds
        this.map.fitBounds(this.bounds);
        
        // Select first route by default
        if (routes.length > 0) {
            this.selectRoute(0);
        }
    }
    
    /**
     * Select a route and highlight it
     * @param {number} index - Index of the route to select
     */
    selectRoute(index) {
        // Update polyline styles
        this.routePolylines.forEach((polyline, i) => {
            if (i === index) {
                polyline.setOptions({
                    strokeWeight: 6,
                    strokeOpacity: 1.0,
                    zIndex: 100
                });
            } else {
                polyline.setOptions({
                    strokeWeight: 4,
                    strokeOpacity: 0.6,
                    zIndex: 1
                });
            }
        });
        
        // Update selected route index
        this.selectedRouteIndex = index;
        
        // Update route comparison UI
        this.updateRouteComparisonUI();
        
        // Trigger custom event
        const event = new CustomEvent('routeSelected', { 
            detail: { routeIndex: index, route: this.routes[index] } 
        });
        document.dispatchEvent(event);
    }
    
    /**
     * Update the route comparison UI
     */
    updateRouteComparisonUI() {
        const comparisonDiv = document.getElementById('routeComparison');
        comparisonDiv.innerHTML = '';
        
        this.routes.forEach((route, index) => {
            const metrics = route.metrics;
            const isSelected = index === this.selectedRouteIndex;
            
            const routeDiv = document.createElement('div');
            routeDiv.className = `route-option ${isSelected ? 'selected' : ''}`;
            routeDiv.style.borderLeftColor = route.geojson.properties.color;
            routeDiv.style.borderLeftWidth = '5px';
            
            routeDiv.innerHTML = `
                <div class="route-option-header">
                    <span class="route-option-name">${route.name}</span>
                    <button class="btn btn-sm ${isSelected ? 'btn-primary' : 'btn-outline-primary'}" id="select-route-${index}">
                        ${isSelected ? 'Selected' : 'Select'}
                    </button>
                </div>
                <div class="route-option-metrics">
                    <div class="route-metric">
                        <span class="route-metric-label">Distance:</span>
                        <span class="route-metric-value">${metrics.distance} nm</span>
                    </div>
                    <div class="route-metric">
                        <span class="route-metric-label">Travel Time:</span>
                        <span class="route-metric-value">${metrics.travel_time} hours</span>
                    </div>
                    <div class="route-metric">
                        <span class="route-metric-label">Fuel:</span>
                        <span class="route-metric-value">${metrics.fuel_consumption} tons</span>
                    </div>
                    <div class="route-metric">
                        <span class="route-metric-label">Safety Score:</span>
                        <span class="route-metric-value">${metrics.safety_score}/100</span>
                    </div>
                </div>
            `;
            
            comparisonDiv.appendChild(routeDiv);
            
            // Add click event to select button
            document.getElementById(`select-route-${index}`).addEventListener('click', (e) => {
                e.preventDefault();
                this.selectRoute(index);
            });
        });
        
        // Show the route comparison card
        document.getElementById('routeComparisonCard').style.display = 'block';
    }
    
    /**
     * Clear all routes from the map
     */
    clearRoutes() {
        // Remove polylines from map
        this.routePolylines.forEach(polyline => {
            polyline.setMap(null);
        });
        
        // Clear arrays
        this.routePolylines = [];
        this.routes = [];
        
        // Reset selected route
        this.selectedRouteIndex = null;
        
        // Hide route comparison
        document.getElementById('routeComparisonCard').style.display = 'none';
    }
    
    /**
     * Create and position the ship marker
     * @param {Object} position - {lat, lng} object
     * @param {number} heading - Heading in degrees
     */
    createShipMarker(position, heading = 0) {
        // Remove existing marker if any
        if (this.shipMarker) {
            this.shipMarker.setMap(null);
        }
        
        // Update icon rotation
        const icon = {...this.shipIcon};
        icon.rotation = heading;
        
        // Create new marker
        this.shipMarker = new google.maps.Marker({
            position: position,
            map: this.map,
            icon: icon,
            title: 'Ship',
            zIndex: 1000
        });
        
        return this.shipMarker;
    }
    
    /**
     * Update ship marker position and heading
     * @param {Object} position - {lat, lng} object
     * @param {number} heading - Heading in degrees
     */
    updateShipPosition(position, heading) {
        if (!this.shipMarker) {
            this.createShipMarker(position, heading);
            return;
        }
        
        // Update position
        this.shipMarker.setPosition(position);
        
        // Update heading
        const icon = {...this.shipIcon};
        icon.rotation = heading;
        this.shipMarker.setIcon(icon);
    }
    
    /**
     * Load and display environmental data
     * @param {string} time - ISO string of time to load data for
     */
    loadEnvironmentalData(time) {
        // Get current map bounds
        const mapBounds = this.map.getBounds();
        
        if (!mapBounds) return;
        
        const bounds = {
            north: mapBounds.getNorthEast().lat(),
            south: mapBounds.getSouthWest().lat(),
            east: mapBounds.getNorthEast().lng(),
            west: mapBounds.getSouthWest().lng()
        };
        
        // Request environmental data from API
        fetch('/api/environmental_data', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                bounds: bounds,
                time: time
            })
        })
        .then(response => response.json())
        .then(data => {
            this.displayEnvironmentalData(data.data);
        })
        .catch(error => {
            console.error('Error loading environmental data:', error);
        });
    }
    
    /**
     * Display environmental data on the map
     * @param {Array} data - Array of environmental data points
     */
    displayEnvironmentalData(data) {
        // Clear existing layer
        if (this.environmentalLayer) {
            this.environmentalLayer.setMap(null);
        }
        
        // Create new layer
        this.environmentalLayer = new google.maps.Data();
        
        // Add data points
        data.forEach(point => {
            const feature = this.environmentalLayer.addFeature({
                geometry: new google.maps.Data.Point({
                    lat: point.position[0],
                    lng: point.position[1]
                }),
                properties: {
                    wave_height: point.wave_height,
                    wind_speed: point.wind_speed,
                    current_speed: point.current_speed,
                    current_direction: point.current_direction,
                    is_safe: point.is_safe
                }
            });
        });
        
        // Style the data points
        this.environmentalLayer.setStyle(feature => {
            const isSafe = feature.getProperty('is_safe');
            const currentDirection = feature.getProperty('current_direction');
            
            return {
                icon: {
                    path: google.maps.SymbolPath.FORWARD_CLOSED_ARROW,
                    scale: 3,
                    fillColor: isSafe ? '#4CAF50' : '#F44336',
                    fillOpacity: 0.7,
                    strokeWeight: 1,
                    strokeColor: '#fff',
                    rotation: currentDirection
                }
            };
        });
        
        // Add info windows
        this.environmentalLayer.addListener('click', event => {
            const properties = event.feature.getProperties();
            
            const content = `
                <div style="padding: 10px;">
                    <h5>Environmental Conditions</h5>
                    <p>Wave Height: ${properties.wave_height.toFixed(1)} m</p>
                    <p>Wind Speed: ${properties.wind_speed.toFixed(1)} kts</p>
                    <p>Current Speed: ${properties.current_speed.toFixed(1)} kts</p>
                    <p>Current Direction: ${properties.current_direction.toFixed(0)}°</p>
                    <p>Safe Conditions: ${properties.is_safe ? 'Yes' : 'No'}</p>
                </div>
            `;
            
            const infoWindow = new google.maps.InfoWindow({
                content: content,
                position: event.latLng
            });
            
            infoWindow.open(this.map);
        });
        
        // Add to map
        this.environmentalLayer.setMap(this.map);
    }
} 