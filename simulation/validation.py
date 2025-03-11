import logging
from typing import Dict, Any, Tuple
import numpy as np
from datetime import datetime, timedelta
from geopy.distance import geodesic
from models.ship_model import Ship
from models.environment_model import Environment

def validate_simulation(fuel_used: float, time_taken: float,
                      thresholds: Dict[str, float] = None) -> bool:
    """
    Validate simulation results against defined thresholds.
    
    Args:
        fuel_used: Total fuel consumption in tonnes
        time_taken: Total time taken in hours
        thresholds: Optional dictionary of validation thresholds
        
    Returns:
        bool indicating if validation passed
    """
    try:
        # Default thresholds
        if thresholds is None:
            thresholds = {
                'max_fuel_per_hour': 5.0,  # tonnes per hour
                'min_speed': 5.0,  # knots
                'max_time': 240.0  # hours (10 days)
            }
        
        # Calculate metrics
        fuel_per_hour = fuel_used / time_taken if time_taken > 0 else float('inf')
        
        # Validate metrics
        validations = {
            'fuel_rate': fuel_per_hour <= thresholds['max_fuel_per_hour'],
            'time': time_taken <= thresholds['max_time']
        }
        
        # Log validation results
        for metric, passed in validations.items():
            if not passed:
                logging.warning(f"Validation failed for {metric}")
            else:
                logging.debug(f"Validation passed for {metric}")
        
        return all(validations.values())
        
    except Exception as e:
        logging.error(f"Error in simulation validation: {str(e)}")
        raise

def validate_route(route: list, environment: Environment, ship: Ship,
                  start_time: datetime) -> Dict[str, Any]:
    """
    Validate a proposed route against environmental and safety constraints.
    
    Args:
        route: List of (latitude, longitude) waypoints
        environment: Environment instance
        ship: Ship instance
        start_time: Start time of the voyage
        
    Returns:
        Dictionary containing validation results
    """
    try:
        validation_results = {
            'is_valid': True,
            'safety_violations': [],
            'navigation_violations': [],
            'efficiency_metrics': {}
        }
        
        current_time = start_time
        total_distance = 0
        
        for i in range(len(route) - 1):
            current_pos = route[i]
            next_pos = route[i + 1]
            
            # Calculate leg distance
            leg_distance = geodesic(current_pos, next_pos).nautical
            total_distance += leg_distance
            
            # Check environmental conditions
            conditions = environment.get_conditions(current_pos, current_time)
            if not environment.is_safe_conditions(conditions):
                validation_results['safety_violations'].append({
                    'waypoint': i,
                    'position': current_pos,
                    'time': current_time,
                    'conditions': conditions
                })
            
            # Check navigation constraints
            if leg_distance > 500:  # Maximum leg distance
                validation_results['navigation_violations'].append({
                    'waypoint': i,
                    'violation': 'leg_distance',
                    'value': leg_distance,
                    'limit': 500
                })
            
            # Update time
            current_vector = environment.get_current_vector(current_pos, current_time)
            drift_pos = ship.get_position_after_drift(current_pos, current_vector, 1.0)
            drift_effect = geodesic(current_pos, drift_pos).nautical
            effective_speed = max(1.0, ship.max_speed - drift_effect)
            leg_time = leg_distance / effective_speed
            current_time += timedelta(hours=leg_time)
        
        # Calculate efficiency metrics
        total_time = (current_time - start_time).total_seconds() / 3600
        validation_results['efficiency_metrics'] = {
            'total_distance': total_distance,
            'total_time': total_time,
            'average_speed': total_distance / total_time if total_time > 0 else 0
        }
        
        # Update overall validity
        validation_results['is_valid'] = (
            len(validation_results['safety_violations']) == 0 and
            len(validation_results['navigation_violations']) == 0
        )
        
        return validation_results
        
    except Exception as e:
        logging.error(f"Error in route validation: {str(e)}")
        raise

def validate_weather_forecast(environment: Environment,
                           region: Tuple[float, float, float, float],
                           time_range: Tuple[datetime, datetime]) -> Dict[str, Any]:
    """
    Validate weather forecast data for completeness and consistency.
    
    Args:
        environment: Environment instance
        region: Tuple of (min_lat, max_lat, min_lon, max_lon)
        time_range: Tuple of (start_time, end_time)
        
    Returns:
        Dictionary containing validation results
    """
    try:
        min_lat, max_lat, min_lon, max_lon = region
        start_time, end_time = time_range
        
        validation_results = {
            'passed': True,
            'coverage': {},
            'consistency': {},
            'missing_data': []
        }
        
        # Check spatial coverage
        # Use smaller step for better performance
        lats = np.arange(min_lat, max_lat, 1.0)  
        lons = np.arange(min_lon, max_lon, 1.0)
        times = [start_time + timedelta(hours=h) for h in range(0, 
                int((end_time - start_time).total_seconds() / 3600), 24)]  # Check every 24 hours
        
        total_points = len(lats) * len(lons) * len(times)
        valid_points = 0
        
        for lat in lats:
            for lon in lons:
                for t in times:
                    try:
                        conditions = environment.get_conditions((lat, lon), t)
                        if conditions is not None:
                            valid_points += 1
                        else:
                            validation_results['missing_data'].append({
                                'position': (lat, lon),
                                'time': t
                            })
                    except Exception as e:
                        validation_results['missing_data'].append({
                            'position': (lat, lon),
                            'time': t,
                            'error': str(e)
                        })
        
        # Calculate coverage percentage
        if total_points > 0:
            coverage_pct = (valid_points / total_points) * 100
            validation_results['coverage']['percentage'] = coverage_pct
            
            # Mark as invalid if coverage is below 70%
            if coverage_pct < 70:
                validation_results['passed'] = False
                validation_results['coverage']['status'] = 'insufficient'
            else:
                validation_results['coverage']['status'] = 'sufficient'
        
        return validation_results
        
    except Exception as e:
        logging.error(f"Error validating weather forecast: {str(e)}")
        return {
            'passed': False,
            'error': str(e)
        }