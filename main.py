import os
import sys
import logging
import argparse
import yaml
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, Any, List, Tuple
from geopy.distance import geodesic
import numpy as np

from models.ship_model import Ship
from models.environment_model import Environment
from algorithms.routing_algorithm import optimize_route
from simulation.simulate_voyage import simulate_voyage, calculate_fuel_reserves
from simulation.validation import validate_route, validate_weather_forecast
from visualization.plot_route import plot_route
from visualization.plot_metrics import plot_route_metrics
from utils.data_preprocessing import preprocess_data
from utils.logger import setup_logging

def load_config(config_path: str) -> Dict[str, Any]:
    """Load configuration from YAML file."""
    try:
        with open(config_path, 'r') as f:
            config = yaml.safe_load(f)
        logging.info(f"Configuration loaded from {config_path}")
        return config
    except Exception as e:
        logging.error(f"Error loading configuration: {str(e)}")
        raise

def setup_logging(config: Dict[str, Any]):
    """Setup logging configuration."""
    try:
        log_config = config.get('logging', {})
        logging.basicConfig(
            level=log_config.get('level', 'INFO'),
            format=log_config.get('format', '%(asctime)s - %(levelname)s - %(message)s'),
            filename=log_config.get('file', 'optimal_ship_routing.log')
        )
        logging.info("Logging configured successfully")
    except Exception as e:
        print(f"Error setting up logging: {str(e)}")
        raise

def initialize_components(config: Dict[str, Any]) -> Tuple[Ship, Environment]:
    """Initialize ship and environment components."""
    try:
        # Initialize ship
        ship_config = config.get('ship', {})
        ship = Ship(ship_config)
        
        # Initialize environment
        env_config = config.get('environment', {})
        data_path = env_config.get('data_path', 'data/processed/environmental_data.nc')
        
        # Preprocess data if needed
        if not Path(data_path).exists():
            raw_data_path = env_config.get('raw_data_path', 'data/raw/incois_data.csv')
            preprocess_data(raw_data_path, data_path)
        
        environment = Environment(data_path)
        
        return ship, environment
        
    except Exception as e:
        logging.error(f"Error initializing components: {str(e)}")
        raise

def validate_inputs(start: Tuple[float, float], end: Tuple[float, float],
                   environment: Environment) -> bool:
    """Validate input parameters."""
    try:
        # Get environment bounds
        bounds = environment.get_bounds()
        lat_range = bounds['latitude']
        lon_range = bounds['longitude']
        
        # Check if points are within environment bounds
        for point, label in [(start, 'Start'), (end, 'End')]:
            lat, lon = point
            if not (lat_range[0] <= lat <= lat_range[1] and
                   lon_range[0] <= lon <= lon_range[1]):
                logging.error(f"{label} point {point} is outside environment bounds {lat_range}, {lon_range}")
                return False
        
        return True
        
    except Exception as e:
        logging.error(f"Error validating inputs: {str(e)}")
        return False

def optimize_ship_route(config_path: str,
                       start: Tuple[float, float],
                       end: Tuple[float, float],
                       start_time: datetime = None) -> Dict[str, Any]:
    """
    Main function to optimize ship route.
    
    Args:
        config_path: Path to configuration file
        start: Start position (lat, lon)
        end: End position (lat, lon)
        start_time: Optional start time (defaults to current time)
        
    Returns:
        Dictionary containing optimization results
    """
    try:
        # Load configuration
        config = load_config(config_path)
        
        # Setup logging
        setup_logging(config)
        
        # Add debug logging
        logging.info(f"Starting route optimization from {start} to {end} at time {start_time}")
        
        # Initialize components
        ship, environment = initialize_components(config)
        
        # Log environment bounds
        logging.info(f"Environment bounds: Lat {environment.get_bounds()['latitude']}, Lon {environment.get_bounds()['longitude']}")
        
        # Validate inputs
        if not validate_inputs(start, end, environment):
            raise ValueError("Invalid input parameters")
        
        # Set default start time if not provided
        if start_time is None:
            start_time = datetime.now()
            
        logging.info(f"Using start time: {start_time}")
        
        # Validate weather forecast
        forecast_region = (
            min(start[0], end[0]) - 1.0,
            max(start[0], end[0]) + 1.0,
            min(start[1], end[1]) - 1.0,
            max(start[1], end[1]) + 1.0
        )
        
        # Use routing configuration for max duration
        max_days = config.get('routing', {}).get('max_duration', 10) / 24  # Convert hours to days, default 10 days
        
        forecast_time_range = (
            start_time,
            start_time + timedelta(days=max_days)
        )
        
        validation_result = validate_weather_forecast(
            environment, forecast_region, forecast_time_range
        )
        
        if not validation_result.get('passed', False):
            logging.warning("Weather forecast validation failed")
            
        # Optimize route
        route = optimize_route(start, end, environment, ship, config)
        
        if not route:
            logging.warning("No path found")
            return {
                "status": "error",
                "message": "No path found",
                "route": None,
                "fuel_used": None,
                "time_taken": None
            }
            
        logging.info(f"Route optimization complete, found path with {len(route)} waypoints")
        
        # Print the route waypoints
        print("\n=== OPTIMAL ROUTE WAYPOINTS ===")
        print("Latitude, Longitude")
        for waypoint in route:
            print(f"{waypoint[0]:.4f}, {waypoint[1]:.4f}")
        print("===========================\n")
        
        # Simulate voyage with optimized route
        try:
            fuel_used, time_taken = simulate_voyage(route, environment, ship)
            logging.info(f"Voyage simulation: {fuel_used:.2f} tons of fuel, {time_taken:.2f} hours")
        except Exception as e:
            logging.error(f"Error simulating voyage: {str(e)}")
            return {
                "status": "error",
                "message": f"Error simulating voyage: {str(e)}",
                "route": route,
                "fuel_used": None,
                "time_taken": None
            }
            
        # Calculate fuel reserves
        try:
            fuel_reserves = calculate_fuel_reserves(route, environment, ship)
            logging.info(f"Fuel reserves needed: {fuel_reserves:.2f} tons")
        except Exception as e:
            logging.error(f"Error calculating fuel reserves: {str(e)}")
            fuel_reserves = None
            
        # Generate route visualization
        try:
            import matplotlib.pyplot as plt
            import matplotlib
            matplotlib.use('Agg')  # Use non-interactive backend
            
            plt.figure(figsize=(10, 8))
            
            # Extract latitude and longitude from route
            latitudes = [point[0] for point in route]
            longitudes = [point[1] for point in route]
            
            # Plot the route
            plt.plot(longitudes, latitudes, 'b-', linewidth=2)
            plt.plot(longitudes, latitudes, 'ro', markersize=5)
            
            # Mark start and end points
            plt.plot(start[1], start[0], 'go', markersize=10, label='Start')
            plt.plot(end[1], end[0], 'mo', markersize=10, label='End')
            
            plt.title('Optimal Ship Route')
            plt.xlabel('Longitude')
            plt.ylabel('Latitude')
            plt.grid(True)
            plt.legend()
            
            # Save the plot to a file
            plot_path = 'route_visualization.png'
            plt.savefig(plot_path)
            plt.close()
            
            print(f"\nRoute visualization saved to {plot_path}\n")
        except Exception as e:
            logging.error(f"Error generating route visualization: {str(e)}")
        
        # Return results
        results = {
            "status": "success",
            "route": route,
            "fuel_used": fuel_used,
            "time_taken": time_taken,
            "fuel_reserves": fuel_reserves,
            "validation": validation_result
        }
        
        print("\n=== ROUTE SUMMARY ===")
        print(f"Number of waypoints: {len(route)}")
        print(f"Total distance: {calculate_total_distance(route):.2f} nautical miles")
        print(f"Estimated fuel consumption: {fuel_used:.2f} tons")
        print(f"Estimated travel time: {time_taken:.2f} hours ({time_taken/24:.2f} days)")
        print("=====================\n")
        
        return results
            
    except Exception as e:
        logging.error(f"Error in route optimization: {str(e)}")
        return {
            "status": "error",
            "message": str(e),
            "route": None,
            "fuel_used": None,
            "time_taken": None
        }

def calculate_total_distance(route):
    """Calculate the total distance of a route in nautical miles."""
    total_distance = 0
    for i in range(len(route) - 1):
        point1 = route[i]
        point2 = route[i + 1]
        # Calculate distance in nautical miles (nm)
        distance = geodesic(point1, point2).nautical
        total_distance += distance
    return total_distance

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description='Optimal Ship Routing System')
    parser.add_argument('config', type=str, help='Path to configuration file')
    parser.add_argument('--start', type=float, nargs=2, required=True, 
                        help='Start position as latitude longitude')
    parser.add_argument('--end', type=float, nargs=2, required=True,
                        help='End position as latitude longitude')
    parser.add_argument('--time', type=str, required=False, default=None,
                        help='Start time in format YYYY-MM-DD HH:MM:SS')
    
    args = parser.parse_args()
    
    start_pos = (args.start[0], args.start[1])
    end_pos = (args.end[0], args.end[1])
    
    if args.time:
        start_time = datetime.strptime(args.time, '%Y-%m-%d %H:%M:%S')
    else:
        start_time = None
    
    try:
        results = optimize_ship_route(
            args.config,
            start_pos,
            end_pos,
            start_time
        )
        
        # Print results summary
        if results['status'] == 'success':
            print(f"\nOptimization completed successfully.")
        else:
            print(f"\nOptimization failed: {results['message']}")
            
    except Exception as e:
        import traceback
        print(f"Error executing route optimization:")
        print(traceback.format_exc())
        sys.exit(1)