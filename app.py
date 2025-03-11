import os
import sys
import json
import logging
import traceback
from datetime import datetime
from flask import Flask, render_template, request, jsonify
from flask_cors import CORS
import yaml
from geopy.distance import geodesic

# Set up detailed logging
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

# Import project modules
try:
    from models.ship_model import Ship
    from models.environment_model import Environment
    from algorithms.routing_algorithm import generate_multiple_routes, optimize_route
    from simulation.simulate_voyage import simulate_voyage
    from utils.data_preprocessing import preprocess_data
    logger.info("Successfully imported project modules")
except Exception as e:
    logger.error(f"Error importing modules: {e}\n{traceback.format_exc()}")
    raise

app = Flask(__name__)
CORS(app)

# Google Maps API Key
GOOGLE_MAPS_API_KEY = "AIzaSyBu9NyA_YzMuloPiJahAGLx5Y7Gs0KAsE4"

# Load configuration
with open('config/config.yaml', 'r') as f:
    config = yaml.safe_load(f)

# Initialize environment and ship models
try:
    # Check if the data path from config exists
    data_path = config['environment']['data_path']
    
    if not os.path.exists(data_path):
        logger.warning(f"Data file not found at {data_path}, creating sample data")
        
        # Create sample data directory if needed
        os.makedirs(os.path.dirname(data_path), exist_ok=True)
        
        # Generate sample environmental data
        import pandas as pd
        import numpy as np
        from datetime import timedelta
        
        # Generate grid of lat-lon points
        lat_min, lat_max = 30.0, 50.0
        lon_min, lon_max = -15.0, 15.0
        lat_step, lon_step = 1.0, 1.0
        
        # Generate dates covering at least a month
        start_date = datetime.now() - timedelta(days=15)
        dates = pd.date_range(start=start_date, periods=30, freq='D')
        
        logger.info(f"Generating sample data grid from ({lat_min}, {lon_min}) to ({lat_max}, {lon_max})")
        logger.info(f"Generating data for {len(dates)} days starting from {dates[0]}")
        
        data_rows = []
        for date in dates:
            for lat in np.arange(lat_min, lat_max + 0.1, lat_step):
                for lon in np.arange(lon_min, lon_max + 0.1, lon_step):
                    # Generate random but realistic environmental conditions
                    wave_height = np.random.uniform(0.5, 3.5)
                    wind_speed = np.random.uniform(5, 30)
                    current_speed = np.random.uniform(0.1, 2.0)
                    current_direction = np.random.uniform(0, 360)
                    
                    # Make conditions worse further from land and in certain regions
                    # (just to create some interesting patterns for routing)
                    dist_from_center = np.sqrt((lat - 40)**2 + (lon - 0)**2)
                    wave_height *= (1 + 0.2 * dist_from_center / 10)
                    wind_speed *= (1 + 0.15 * dist_from_center / 10)
                    
                    data_rows.append({
                        'time': date,
                        'latitude': round(lat, 4),
                        'longitude': round(lon, 4),
                        'wave_height': min(8.0, wave_height),  # Cap at realistic maximum
                        'wind_speed': min(60.0, wind_speed),   # Cap at realistic maximum
                        'current_speed': current_speed,
                        'current_direction': current_direction
                    })
        
        # Create DataFrame
        df = pd.DataFrame(data_rows)
        
        # Save to CSV, ensuring directory exists
        os.makedirs(os.path.dirname(data_path), exist_ok=True)
        df.to_csv(data_path, index=False)
        logger.info(f"Created sample environmental data with {len(df)} records at {data_path}")
    
    # Initialize the environment with the data
    try:
        environment = Environment(data_path)
        logger.info(f"Environment initialized with data from {data_path}")
        
        # Log the bounds of the environment data
        bounds = environment.get_bounds()
        logger.info(f"Environment data bounds: Lat: {bounds['latitude']}, Lon: {bounds['longitude']}, Time: {bounds['time']}")
    except Exception as e:
        logger.error(f"Error initializing environment from {data_path}: {str(e)}")
        logger.info("Creating fallback environment with minimal data")
        
        # Create a very simple fallback DataFrame with just a few points
        fallback_data = []
        center_lat, center_lon = 40.0, 0.0
        today = datetime.now()
        
        # Create a minimal grid around a center point
        for lat_offset in [-2, -1, 0, 1, 2]:
            for lon_offset in [-2, -1, 0, 1, 2]:
                lat = center_lat + lat_offset
                lon = center_lon + lon_offset
                fallback_data.append({
                    'time': today,
                    'latitude': lat,
                    'longitude': lon,
                    'wave_height': 1.0,
                    'wind_speed': 10.0,
                    'current_speed': 0.5,
                    'current_direction': 0.0
                })
        
        fallback_df = pd.DataFrame(fallback_data)
        
        # Create a new temporary file for fallback data
        import tempfile
        fallback_path = os.path.join(tempfile.gettempdir(), 'fallback_env_data.csv')
        fallback_df.to_csv(fallback_path, index=False)
        logger.info(f"Created fallback data with {len(fallback_df)} records at {fallback_path}")
        
        # Try again with fallback data
        environment = Environment(fallback_path)
        logger.info("Environment initialized with fallback data")
    
    # Create Ship instance with proper parameters
    try:
        ship_config = config.get('ship', {})
        ship = Ship(
            length=ship_config.get('length', 200.0),
            weight=ship_config.get('weight', 50000.0),
            fuel_rate=ship_config.get('fuel_rate', 0.3),
            beam=ship_config.get('beam'),
            draft=ship_config.get('draft'),
            max_speed=ship_config.get('max_speed', 25.0),
            current_fuel=ship_config.get('current_fuel')
        )
        
        # Add additional attributes that might be needed by routing algorithms
        ship.max_wave_height = ship_config.get('max_wave_height', 5.0)
        ship.max_wind_speed = ship_config.get('max_wind_speed', 40.0)
        ship.service_speed = ship_config.get('service_speed', ship.max_speed * 0.8)
        ship.specific_fuel_consumption = ship_config.get('specific_fuel_consumption', 180)
        ship.max_power = ship_config.get('max_power', 15000)
        
        logger.info(f"Ship initialized with length {ship.length}m and max speed {ship.max_speed} knots")
    except Exception as e:
        logger.error(f"Error initializing ship: {str(e)}")
        # Create a default ship with minimal parameters
        ship = Ship(200.0, 50000.0, 0.3, max_speed=25.0)
        logger.info("Using default ship parameters due to initialization error")
    
except Exception as e:
    logger.error(f"Error in initialization process: {e}\n{traceback.format_exc()}")
    raise

@app.route('/')
def index():
    """Render the main dashboard page"""
    return render_template('index.html', 
                          google_maps_api_key=GOOGLE_MAPS_API_KEY)

@app.route('/api/route', methods=['POST'])
def calculate_route():
    """Calculate optimal routes between start and end points"""
    
    # Set default response for critical errors
    default_error_response = {
        'error': 'Failed to generate routes',
        'routes': [{
            'id': 0,
            'name': 'Direct Route (Fallback)',
            'geojson': {
                'type': 'Feature',
                'properties': {
                    'id': 0,
                    'name': 'Direct Route (Fallback)',
                    'distance': 0,
                    'fuel_consumption': 0,
                    'travel_time': 1,
                    'safety_score': 50,
                    'color': '#6a3d9a'  # Purple
                },
                'geometry': {
                    'type': 'LineString',
                    'coordinates': []  # Will be filled if we have coordinates
                }
            },
            'metrics': {
                'distance': 0,
                'travel_time': 1,  # Ensure non-zero to prevent instant completion
                'travel_time_days': 0,
                'fuel_consumption': 0,
                'safety_score': 50,
                'safety_violations': 0
            },
            'waypoints': []  # Will be filled if we have coordinates
        }]
    }
    
    try:
        # Extract and validate request data
        data = request.json
        logger.info(f"Received route calculation request: {data}")
        
        if not data:
            logger.error("No JSON data in request")
            return jsonify({'error': 'No data provided'}), 400
        
        # Check for required parameters
        required_params = ['start_lat', 'start_lon', 'end_lat', 'end_lon']
        for param in required_params:
            if param not in data:
                logger.error(f"Missing required parameter: {param}")
                return jsonify({'error': f"Missing required parameter: {param}"}), 400
        
        # Parse coordinates
        try:
            start = (float(data['start_lat']), float(data['start_lon']))
            end = (float(data['end_lat']), float(data['end_lon']))
            
            # Quick validation of coordinates
            if not (-90 <= start[0] <= 90) or not (-180 <= start[1] <= 180):
                logger.warning(f"Start coordinates out of range: {start}")
                return jsonify({'error': 'Start coordinates out of valid range'}), 400
                
            if not (-90 <= end[0] <= 90) or not (-180 <= end[1] <= 180):
                logger.warning(f"End coordinates out of range: {end}")
                return jsonify({'error': 'End coordinates out of valid range'}), 400
                
            logger.info(f"Start: {start}, End: {end}")
            
            # Add coordinates to default response in case we need to fall back
            default_error_response['routes'][0]['waypoints'] = [list(start), list(end)]
            default_error_response['routes'][0]['geojson']['geometry']['coordinates'] = [[start[1], start[0]], [end[1], end[0]]]
            
        except ValueError as e:
            logger.error(f"Invalid coordinate format: {e}")
            return jsonify({'error': 'Invalid coordinate format'}), 400
        
        # Parse time or use current time
        time_str = data.get('departure_time')
        departure_time = datetime.now()
        
        if time_str:
            try:
                # Try ISO format first
                departure_time = datetime.fromisoformat(time_str.replace('Z', '+00:00'))
            except ValueError:
                try:
                    # Try to parse with different formats
                    for fmt in ['%Y-%m-%dT%H:%M:%S.%fZ', '%Y-%m-%dT%H:%M:%S', '%Y-%m-%d %H:%M:%S']:
                        try:
                            departure_time = datetime.strptime(time_str, fmt)
                            break
                        except ValueError:
                            continue
                    else:
                        # If none of the formats worked, default to current time
                        logger.warning(f"Could not parse time string: {time_str}, using current time")
                        departure_time = datetime.now()
                except Exception as e:
                    logger.warning(f"Error parsing time: {e}, using current time")
                    departure_time = datetime.now()
        
        logger.info(f"Departure time: {departure_time}")
        
        # Update ship parameters if provided
        if 'ship_params' in data:
            try:
                logger.info(f"Updating ship parameters: {data['ship_params']}")
                for key, value in data['ship_params'].items():
                    if hasattr(ship, key):
                        setattr(ship, key, float(value))
            except Exception as e:
                logger.warning(f"Error updating ship parameters: {e}")
        
        # Log ship parameters
        logger.info(f"Ship parameters: max_speed={ship.max_speed}, fuel_consumption_rate={getattr(ship, 'fuel_rate', 'N/A')}")
        
        # Log environment bounds
        try:
            bounds = environment.get_bounds()
            logger.info(f"Environment bounds: lat={bounds['latitude']}, lon={bounds['longitude']}, time={bounds['time']}")
            
            # Check if coordinates are within the environment bounds (with margin)
            margin = 0.5  # Half a degree margin
            lat_bounds = bounds['latitude']
            lon_bounds = bounds['longitude']
            
            if (start[0] < lat_bounds[0] - margin or start[0] > lat_bounds[1] + margin or 
                start[1] < lon_bounds[0] - margin or start[1] > lon_bounds[1] + margin):
                logger.warning(f"Start position {start} outside environment bounds {lat_bounds} x {lon_bounds}")
            
            if (end[0] < lat_bounds[0] - margin or end[0] > lat_bounds[1] + margin or 
                end[1] < lon_bounds[0] - margin or end[1] > lon_bounds[1] + margin):
                logger.warning(f"End position {end} outside environment bounds {lat_bounds} x {lon_bounds}")
        
        except Exception as e:
            logger.warning(f"Error checking environment bounds: {e}")
        
        # Generate multiple route options with different priorities
        logger.info("Generating multiple routes...")
        try:
            routes = generate_multiple_routes(
                start=start,
                end=end,
                env=environment,
                ship=ship,
                config=config,
                departure_time=departure_time
            )
            
            logger.info(f"Generated {len(routes)} routes")
            
            # Log details about each route
            for i, route_data in enumerate(routes):
                route = route_data['route']
                metrics = route_data['metrics']
                logger.info(f"Route {i+1} ({route_data['name']}): {len(route)} waypoints, {metrics['distance']} nm, {metrics['travel_time']} hours")
            
        except Exception as e:
            logger.error(f"Error generating routes: {e}\n{traceback.format_exc()}")
            # Return default error response with direct route
            return jsonify(default_error_response)
        
        # Format response
        response = {
            'routes': []
        }
        
        # Process the routes if any were generated
        if routes:
            for i, route_data in enumerate(routes):
                route = route_data['route']
                metrics = route_data['metrics']
                
                # Skip routes with fewer than 2 waypoints (invalid)
                if len(route) < 2:
                    logger.warning(f"Skipping route {i} with insufficient waypoints: {len(route)}")
                    continue
                    
                # Create GeoJSON for the route
                geojson = {
                    'type': 'Feature',
                    'geometry': {
                        'type': 'LineString',
                        'coordinates': [[lon, lat] for lat, lon in route]  # GeoJSON uses [lon, lat] order
                    },
                    'properties': {
                        'id': i,
                        'name': route_data['name'],
                        'distance': metrics['distance'],
                        'fuel_consumption': metrics['fuel_consumption'],
                        'travel_time': metrics['travel_time'],
                        'safety_score': metrics['safety_score'],
                        'color': route_data['color']
                    }
                }
                
                response['routes'].append({
                    'id': i,
                    'name': route_data['name'],
                    'geojson': geojson,
                    'metrics': metrics,
                    'waypoints': [[lat, lon] for lat, lon in route]
                })
        
        # Ensure we have at least one route
        if not response['routes']:
            logger.warning("No valid routes generated, creating direct route as fallback")
            direct_route = [start, end]
            metrics = {
                'distance': geodesic(start, end).nautical,
                'travel_time': 1,  # Set non-zero to prevent instant simulation completion
                'travel_time_days': 0,
                'fuel_consumption': 0,
                'safety_score': 50,
                'safety_violations': 0
            }
            
            # Add a direct route
            response['routes'].append({
                'id': 0,
                'name': 'Direct Route (Fallback)',
                'geojson': {
                    'type': 'Feature',
                    'geometry': {
                        'type': 'LineString',
                        'coordinates': [[start[1], start[0]], [end[1], end[0]]]  # GeoJSON uses [lon, lat] order
                    },
                    'properties': {
                        'id': 0,
                        'name': 'Direct Route (Fallback)',
                        'distance': metrics['distance'],
                        'fuel_consumption': metrics['fuel_consumption'],
                        'travel_time': metrics['travel_time'],
                        'safety_score': metrics['safety_score'],
                        'color': '#6a3d9a'  # Purple
                    }
                },
                'metrics': metrics,
                'waypoints': [list(start), list(end)]
            })
            
        logger.info(f"Returning {len(response['routes'])} routes to client")
        return jsonify(response)
    
    except Exception as e:
        # Catch-all for any unexpected errors
        import traceback
        error_msg = f"Error calculating route: {str(e)}\n{traceback.format_exc()}"
        logger.error(error_msg)
        
        # Return a direct route as fallback with error message
        return jsonify(default_error_response), 200  # Return 200 even with error to handle gracefully on client side

@app.route('/api/ship_types')
def get_ship_types():
    """Return available ship types and their parameters"""
    ship_types = {
        'cargo': {
            'max_speed': 20.0,
            'fuel_capacity': 2000.0,
            'fuel_consumption_rate': 8.0,
            'length': 200.0,
            'width': 30.0,
            'draft': 12.0
        },
        'tanker': {
            'max_speed': 15.0,
            'fuel_capacity': 3000.0,
            'fuel_consumption_rate': 10.0,
            'length': 250.0,
            'width': 40.0,
            'draft': 15.0
        },
        'container': {
            'max_speed': 25.0,
            'fuel_capacity': 2500.0,
            'fuel_consumption_rate': 12.0,
            'length': 300.0,
            'width': 45.0,
            'draft': 14.0
        },
        'passenger': {
            'max_speed': 30.0,
            'fuel_capacity': 1500.0,
            'fuel_consumption_rate': 15.0,
            'length': 150.0,
            'width': 25.0,
            'draft': 8.0
        }
    }
    
    return jsonify(ship_types)

@app.route('/api/environmental_data', methods=['POST'])
def get_environmental_data():
    """Get environmental data for a specific region and time"""
    try:
        data = request.json
        bounds = data['bounds']  # {north, south, east, west}
        
        # Parse time or use current time
        time_str = data.get('time')
        if time_str:
            time = datetime.strptime(time_str, '%Y-%m-%d %H:%M:%S')
        else:
            time = datetime.now()
        
        # Create grid of points
        lat_step = 0.5
        lon_step = 0.5
        
        lats = [bounds['south'] + i * lat_step for i in range(int((bounds['north'] - bounds['south']) / lat_step) + 1)]
        lons = [bounds['west'] + i * lon_step for i in range(int((bounds['east'] - bounds['west']) / lon_step) + 1)]
        
        env_data = []
        
        for lat in lats:
            for lon in lons:
                try:
                    conditions = environment.get_conditions((lat, lon), time)
                    
                    env_data.append({
                        'position': [lat, lon],
                        'wave_height': conditions['wave_height'],
                        'wind_speed': conditions['wind_speed'],
                        'current_speed': conditions['current_speed'],
                        'current_direction': conditions['current_direction'],
                        'is_safe': environment.is_safe_conditions(conditions)
                    })
                except Exception as e:
                    logger.warning(f"Could not get conditions at ({lat}, {lon}): {str(e)}")
        
        return jsonify({'data': env_data})
    
    except Exception as e:
        logger.error(f"Error getting environmental data: {str(e)}")
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000) 