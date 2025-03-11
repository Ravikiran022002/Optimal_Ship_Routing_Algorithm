/**
 * Ship simulation along the route
 */

class ShipSimulation {
    constructor(routeMap) {
        this.routeMap = routeMap;
        this.route = null;
        this.waypoints = [];
        this.currentWaypointIndex = 0;
        this.currentPosition = null;
        this.departureTime = null;
        this.simulationSpeed = 10; // Default 10x speed
        this.animationFrameId = null;
        this.isRunning = false;
        this.isPaused = false;
        this.startTime = null;
        this.elapsedTime = 0;
        this.totalDistance = 0;
        this.coveredDistance = 0;
        this.totalFuel = 0;
        this.usedFuel = 0;
        this.metrics = null;
        this.shipParams = null;
        
        // Bind event handlers
        this.handleStartSimulation = this.handleStartSimulation.bind(this);
        this.handlePauseSimulation = this.handlePauseSimulation.bind(this);
        this.handleStopSimulation = this.handleStopSimulation.bind(this);
        this.handleSpeedChange = this.handleSpeedChange.bind(this);
        this.handleRouteSelected = this.handleRouteSelected.bind(this);
        
        // Add event listeners
        document.getElementById('startSimulationBtn').addEventListener('click', this.handleStartSimulation);
        document.getElementById('pauseSimulationBtn').addEventListener('click', this.handlePauseSimulation);
        document.getElementById('stopSimulationBtn').addEventListener('click', this.handleStopSimulation);
        document.getElementById('simulationSpeed').addEventListener('change', this.handleSpeedChange);
        document.addEventListener('routeSelected', (event) => this.handleRouteSelected(event.detail));
    }
    
    /**
     * Handle route selection
     * @param {Object} detail - Event detail with route information
     */
    handleRouteSelected(detail) {
        this.route = detail.route;
        this.waypoints = detail.route.waypoints.map(point => ({
            lat: point[0],
            lng: point[1]
        }));
        this.metrics = detail.route.metrics;
        
        // Reset simulation if it was running
        if (this.isRunning) {
            this.stopSimulation();
        }
        
        // Show simulation controls
        document.querySelector('.simulation-controls').style.display = 'block';
        
        // Update total metrics
        this.totalDistance = this.metrics.distance;
        this.totalFuel = this.metrics.fuel_consumption;
        
        // Update UI
        this.updateSimulationInfo(0, 0, 0);
    }
    
    /**
     * Start the simulation
     */
    handleStartSimulation() {
        if (!this.route) {
            alert('Please select a route first');
            return;
        }
        
        // If paused, resume from current position
        if (this.isPaused) {
            this.isPaused = false;
            this.startTime = Date.now() - this.elapsedTime;
            this.animate();
            
            // Update button states
            document.getElementById('startSimulationBtn').disabled = true;
            document.getElementById('pauseSimulationBtn').disabled = false;
            document.getElementById('stopSimulationBtn').disabled = false;
            
            return;
        }
        
        // Get ship parameters
        this.shipParams = {
            maxSpeed: parseFloat(document.getElementById('maxSpeed').value),
            fuelCapacity: parseFloat(document.getElementById('fuelCapacity').value),
            fuelConsumptionRate: parseFloat(document.getElementById('fuelConsumptionRate').value)
        };
        
        // Get departure time
        const departureTimeInput = document.getElementById('departureTime').value;
        this.departureTime = departureTimeInput ? new Date(departureTimeInput) : new Date();
        
        // Reset simulation state
        this.currentWaypointIndex = 0;
        this.currentPosition = this.waypoints[0];
        this.coveredDistance = 0;
        this.usedFuel = 0;
        this.elapsedTime = 0;
        this.isRunning = true;
        this.isPaused = false;
        this.startTime = Date.now();
        
        // Create ship marker at start position
        this.routeMap.createShipMarker(this.currentPosition, this.calculateHeading(0, 1));
        
        // Start animation loop
        this.animate();
        
        // Update button states
        document.getElementById('startSimulationBtn').disabled = true;
        document.getElementById('pauseSimulationBtn').disabled = false;
        document.getElementById('stopSimulationBtn').disabled = false;
        
        // Load environmental data
        this.routeMap.loadEnvironmentalData(this.departureTime.toISOString());
    }
    
    /**
     * Pause the simulation
     */
    handlePauseSimulation() {
        if (!this.isRunning || this.isPaused) return;
        
        this.isPaused = true;
        
        // Stop animation loop
        if (this.animationFrameId) {
            cancelAnimationFrame(this.animationFrameId);
            this.animationFrameId = null;
        }
        
        // Update button states
        document.getElementById('startSimulationBtn').disabled = false;
        document.getElementById('pauseSimulationBtn').disabled = true;
    }
    
    /**
     * Stop the simulation
     */
    handleStopSimulation() {
        this.stopSimulation();
        
        // Reset ship to start position
        if (this.waypoints.length > 0) {
            this.routeMap.updateShipPosition(this.waypoints[0], 0);
        }
        
        // Reset UI
        this.updateSimulationInfo(0, 0, 0);
        document.getElementById('simulationProgress').style.width = '0%';
    }
    
    /**
     * Stop the simulation (internal method)
     */
    stopSimulation() {
        this.isRunning = false;
        this.isPaused = false;
        
        // Stop animation loop
        if (this.animationFrameId) {
            cancelAnimationFrame(this.animationFrameId);
            this.animationFrameId = null;
        }
        
        // Update button states
        document.getElementById('startSimulationBtn').disabled = false;
        document.getElementById('pauseSimulationBtn').disabled = true;
        document.getElementById('stopSimulationBtn').disabled = true;
    }
    
    /**
     * Handle simulation speed change
     */
    handleSpeedChange(event) {
        this.simulationSpeed = parseFloat(event.target.value);
    }
    
    /**
     * Animation loop for the simulation
     */
    animate() {
        if (!this.isRunning || this.isPaused) return;
        
        // Calculate elapsed time in milliseconds
        const now = Date.now();
        this.elapsedTime = now - this.startTime;
        
        // Convert to hours based on simulation speed
        const simulatedHours = (this.elapsedTime / 3600000) * this.simulationSpeed;
        
        // Calculate total travel time in hours
        const totalTravelTime = this.metrics.travel_time;
        
        // Add a minimum simulation duration to prevent instant completion
        const minSimDuration = 5; // seconds in real time
        const elapsedSeconds = this.elapsedTime / 1000;
        
        // Calculate progress percentage with minimum duration enforcement
        let progress;
        if (totalTravelTime > 0) {
            progress = Math.min(simulatedHours / totalTravelTime, 1);
            
            // Ensure simulation doesn't complete before minSimDuration (in real seconds)
            if (progress > 0.95 && elapsedSeconds < minSimDuration) {
                progress = 0.95 * (elapsedSeconds / minSimDuration);
            }
        } else {
            // Handle edge case of zero travel time
            progress = elapsedSeconds < minSimDuration ? elapsedSeconds / minSimDuration : 1;
        }
        
        // Update progress bar
        document.getElementById('simulationProgress').style.width = `${progress * 100}%`;
        
        // Calculate current position along the route
        if (progress < 1) {
            this.updatePositionAlongRoute(progress);
            
            // Continue animation loop
            this.animationFrameId = requestAnimationFrame(() => this.animate());
        } else {
            // Simulation complete
            this.currentPosition = this.waypoints[this.waypoints.length - 1];
            this.routeMap.updateShipPosition(this.currentPosition, 0);
            this.stopSimulation();
            
            // Show completion message
            setTimeout(() => {
                alert('Simulation complete! Ship has reached its destination.');
            }, 500);
        }
        
        // Calculate covered distance and used fuel based on progress
        this.coveredDistance = this.totalDistance * progress;
        this.usedFuel = this.totalFuel * progress;
        
        // Update simulation info
        this.updateSimulationInfo(
            this.coveredDistance,
            simulatedHours,
            this.usedFuel
        );
    }
    
    /**
     * Update the ship's position along the route based on progress
     * @param {number} progress - Progress from 0 to 1
     */
    updatePositionAlongRoute(progress) {
        if (this.waypoints.length < 2) return;
        
        // Calculate total route length in segments
        let totalLength = 0;
        const segmentLengths = [];
        
        for (let i = 0; i < this.waypoints.length - 1; i++) {
            const length = this.calculateDistance(this.waypoints[i], this.waypoints[i+1]);
            segmentLengths.push(length);
            totalLength += length;
        }
        
        // Calculate target distance along route
        const targetDistance = totalLength * progress;
        
        // Find current segment
        let coveredDistance = 0;
        let currentSegment = 0;
        
        for (let i = 0; i < segmentLengths.length; i++) {
            if (coveredDistance + segmentLengths[i] >= targetDistance) {
                currentSegment = i;
                break;
            }
            coveredDistance += segmentLengths[i];
        }
        
        // Calculate progress within current segment
        const segmentProgress = (targetDistance - coveredDistance) / segmentLengths[currentSegment];
        
        // Interpolate position
        const start = this.waypoints[currentSegment];
        const end = this.waypoints[currentSegment + 1];
        
        this.currentPosition = {
            lat: start.lat + (end.lat - start.lat) * segmentProgress,
            lng: start.lng + (end.lng - start.lng) * segmentProgress
        };
        
        // Calculate heading
        const heading = this.calculateHeading(currentSegment, currentSegment + 1);
        
        // Update ship marker
        this.routeMap.updateShipPosition(this.currentPosition, heading);
    }
    
    /**
     * Calculate heading between two waypoints
     * @param {number} fromIndex - Index of start waypoint
     * @param {number} toIndex - Index of end waypoint
     * @returns {number} - Heading in degrees
     */
    calculateHeading(fromIndex, toIndex) {
        if (fromIndex >= this.waypoints.length || toIndex >= this.waypoints.length) {
            return 0;
        }
        
        const from = this.waypoints[fromIndex];
        const to = this.waypoints[toIndex];
        
        // Calculate heading using Google Maps geometry library
        return google.maps.geometry.spherical.computeHeading(
            new google.maps.LatLng(from.lat, from.lng),
            new google.maps.LatLng(to.lat, to.lng)
        );
    }
    
    /**
     * Calculate distance between two points in nautical miles
     * @param {Object} point1 - {lat, lng} object
     * @param {Object} point2 - {lat, lng} object
     * @returns {number} - Distance in nautical miles
     */
    calculateDistance(point1, point2) {
        // Calculate distance using Google Maps geometry library (in meters)
        const distance = google.maps.geometry.spherical.computeDistanceBetween(
            new google.maps.LatLng(point1.lat, point1.lng),
            new google.maps.LatLng(point2.lat, point2.lng)
        );
        
        // Convert to nautical miles (1 nautical mile = 1852 meters)
        return distance / 1852;
    }
    
    /**
     * Update simulation information display
     * @param {number} distance - Distance covered in nautical miles
     * @param {number} time - Time elapsed in hours
     * @param {number} fuel - Fuel used in tons
     */
    updateSimulationInfo(distance, time, fuel) {
        // Update distance
        document.getElementById('currentDistance').textContent = `${distance.toFixed(1)} nm`;
        
        // Update time
        const hours = Math.floor(time);
        const minutes = Math.floor((time - hours) * 60);
        document.getElementById('currentTime').textContent = `${hours}h ${minutes}m`;
        
        // Update fuel
        document.getElementById('currentFuel').textContent = `${fuel.toFixed(1)} tons`;
        
        // Update ETA
        if (this.departureTime && this.metrics) {
            const etaTime = new Date(this.departureTime.getTime() + (this.metrics.travel_time * 3600000));
            const etaHours = etaTime.getHours().toString().padStart(2, '0');
            const etaMinutes = etaTime.getMinutes().toString().padStart(2, '0');
            document.getElementById('eta').textContent = `${etaHours}:${etaMinutes}`;
        }
    }
} 