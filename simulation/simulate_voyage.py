import logging
from typing import List, Tuple, Dict
from datetime import datetime, timedelta
from geopy.distance import geodesic
import numpy as np
from models.ship_model import Ship
from models.environment_model import Environment

def simulate_voyage(route: List[Tuple[float, float]], 
                   environment: Environment,
                   ship: Ship,
                   start_time: datetime = None) -> Tuple[float, float]:
    """
    Simulate a voyage along the given route.
    
    Args:
        route: List of (latitude, longitude) waypoints
        environment: Environment instance
        ship: Ship instance
        start_time: Optional start time (defaults to current time)
        
    Returns:
        Tuple of (total fuel consumed, total time taken)
    """
    try:
        if start_time is None:
            start_time = datetime.now()
        
        current_time = start_time
        total_fuel = 0.0
        total_time = 0.0
        simulation_data = []
        
        for i in range(len(route) - 1):
            current_pos = route[i]
            next_pos = route[i + 1]
            
            # Calculate base distance
            distance = geodesic(current_pos, next_pos).nautical
            
            # Get environmental conditions
            conditions = environment.get_conditions(current_pos, current_time)
            
            # Check if conditions are safe
            if not environment.is_safe_conditions(conditions):
                logging.warning(f"Unsafe conditions at waypoint {i}: {conditions}")
                # In a real implementation, you might want to:
                # 1. Wait for conditions to improve
                # 2. Find alternative route
                # 3. Reduce speed
                # For now, we'll just proceed with a warning
            
            # Calculate effective speed considering current
            current_vector = environment.get_current_vector(current_pos, current_time)
            drift_pos = ship.get_position_after_drift(current_pos, current_vector, 1.0)
            drift_effect = geodesic(current_pos, drift_pos).nautical
            
            effective_speed = max(1.0, ship.max_speed - drift_effect)  # Minimum 1 knot
            
            # Calculate time for this leg
            leg_time = distance / effective_speed  # hours
            
            # Calculate fuel consumption
            leg_fuel = ship.calculate_fuel_consumption(distance, effective_speed)
            
            # Update totals
            total_fuel += leg_fuel
            total_time += leg_time
            
            # Update current time
            current_time += timedelta(hours=leg_time)
            
            # Store simulation data for this leg
            simulation_data.append({
                'waypoint': i,
                'start_pos': current_pos,
                'end_pos': next_pos,
                'distance': distance,
                'time': leg_time,
                'fuel': leg_fuel,
                'speed': effective_speed,
                'wave_height': conditions['wave_height'],
                'wind_speed': conditions['wind_speed'],
                'current_speed': conditions['current_speed'],
                'current_direction': conditions['current_direction']
            })
            
            logging.debug(
                f"Leg {i}: Distance={distance:.1f}nm, Time={leg_time:.1f}h, "
                f"Fuel={leg_fuel:.1f}t, Speed={effective_speed:.1f}kts"
            )
        
        # Log summary
        logging.info(
            f"Voyage simulation completed: Total Distance={sum(d['distance'] for d in simulation_data):.1f}nm, "
            f"Time={total_time:.1f}h, Fuel={total_fuel:.1f}t"
        )
        
        return total_fuel, total_time
        
    except Exception as e:
        logging.error(f"Error simulating voyage: {str(e)}")
        raise

def estimate_arrival_times(route: List[Tuple[float, float]],
                         environment: Environment,
                         ship: Ship,
                         start_time: datetime) -> List[datetime]:
    """
    Estimate arrival times at each waypoint.
    
    Args:
        route: List of (latitude, longitude) waypoints
        environment: Environment instance
        ship: Ship instance
        start_time: Departure time
        
    Returns:
        List of estimated arrival times at each waypoint
    """
    try:
        arrival_times = [start_time]
        current_time = start_time
        
        for i in range(len(route) - 1):
            current_pos = route[i]
            next_pos = route[i + 1]
            
            # Calculate distance and time for this leg
            distance = geodesic(current_pos, next_pos).nautical
            
            # Get environmental conditions
            conditions = environment.get_conditions(current_pos, current_time)
            current_vector = environment.get_current_vector(current_pos, current_time)
            
            # Calculate effective speed
            drift_pos = ship.get_position_after_drift(current_pos, current_vector, 1.0)
            drift_effect = geodesic(current_pos, drift_pos).nautical
            effective_speed = max(1.0, ship.max_speed - drift_effect)
            
            # Calculate time for this leg
            leg_time = distance / effective_speed
            current_time += timedelta(hours=leg_time)
            arrival_times.append(current_time)
        
        return arrival_times
        
    except Exception as e:
        logging.error(f"Error estimating arrival times: {str(e)}")
        raise

def calculate_fuel_reserves(route: List[Tuple[float, float]],
                          environment: Environment,
                          ship: Ship,
                          safety_margin: float = 0.2) -> Dict[str, float]:
    """
    Calculate required fuel reserves for the voyage.
    
    Args:
        route: List of (latitude, longitude) waypoints
        environment: Environment instance
        ship: Ship instance
        safety_margin: Additional fuel margin as fraction of estimated consumption
        
    Returns:
        Dictionary containing fuel calculations
    """
    try:
        # Simulate voyage to get base fuel consumption
        total_fuel, _ = simulate_voyage(route, environment, ship)
        
        # Add safety margin
        required_fuel = total_fuel * (1 + safety_margin)
        
        # Calculate emergency reserve
        emergency_reserve = total_fuel * 0.1  # 10% of base consumption
        
        # Calculate total required fuel
        total_required = required_fuel + emergency_reserve
        
        return {
            'base_consumption': total_fuel,
            'safety_margin': total_fuel * safety_margin,
            'emergency_reserve': emergency_reserve,
            'total_required': total_required
        }
        
    except Exception as e:
        logging.error(f"Error calculating fuel reserves: {str(e)}")
        raise