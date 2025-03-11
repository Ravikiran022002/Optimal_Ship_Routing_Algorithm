# Optimal Ship Routing Dashboard

## Overview
This dashboard provides a real-time simulation of ship routing between specified start and end points. The application calculates multiple route options considering various priorities like safety, fuel efficiency, and speed, then allows you to visualize and compare these routes.

## Features
- Calculate optimal routes between any two points
- Compare multiple route options (balanced, safety priority, fuel efficient, fastest)
- View environmental conditions (waves, wind, currents)
- Run real-time simulations of ship movement along chosen routes
- Customize ship parameters (type, speed, fuel capacity, consumption rate)
- Monitor key metrics during simulation (distance, time, fuel usage)

## Google Maps API Key
The application is configured with the following Google Maps API key:
```
AIzaSyBu9NyA_YzMuloPiJahAGLx5Y7Gs0KAsE4
```

## Prerequisites
Before running the application, make sure you have Python installed (3.8+ recommended) and install the following packages:

```bash
pip install Flask==2.3.3 flask-cors==4.0.0 pyyaml geopy numpy pandas matplotlib networkx
```

## Running the Application
1. Clone or download the repository
2. Navigate to the project directory
3. Run the Flask application:
   ```bash
   python app.py
   ```
4. Open a web browser and navigate to:
   ```
   http://localhost:5000
   ```

## Using the Dashboard
1. **Input Route Parameters**:
   - Enter start and end coordinates or click on the map to select points
   - Set departure time
   - Default coordinates are set to: 
     - Start: 12.9716, 77.5946 (Bangalore)
     - End: 13.0827, 80.2707 (Chennai)

2. **Customize Ship**:
   - Select ship type (cargo, tanker, container, passenger)
   - Adjust parameters like max speed, fuel capacity, and consumption rate

3. **Calculate Routes**:
   - Click "Calculate Routes" to generate multiple route options
   - Compare metrics like distance, time, fuel consumption, and safety

4. **Run Simulation**:
   - Select your preferred route
   - Click "Start" to begin the simulation
   - Adjust simulation speed with the dropdown
   - Use Pause/Stop buttons to control the simulation
   - Monitor metrics in real-time

## Expected Output
When you run the application, you'll see:
1. An interactive map displaying the calculated routes with different colors
2. A sidebar showing route parameters and ship settings
3. A route comparison section displaying metrics for each route
4. Simulation controls to start/pause/stop the animation
5. Real-time metrics showing distance covered, time elapsed, fuel used, and ETA

The simulation will show a ship icon moving along the selected route in real-time, with the ability to adjust the simulation speed.

## Troubleshooting
- If the map doesn't load, check your internet connection and ensure the Google Maps API key is correctly set
- If route calculation fails, ensure your start and end points are within the data coverage area
- For other issues, check the terminal/console for error messages

## License
This project is licensed under the MIT License - see the LICENSE file for details. 