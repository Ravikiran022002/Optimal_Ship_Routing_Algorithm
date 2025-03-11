import math
import logging
from typing import Tuple, Optional, Dict, Any
import numpy as np
from geopy.distance import geodesic

class Ship:
    """
    Class representing a ship with its physical characteristics and performance parameters.
    """
    def __init__(self, *args, **kwargs):
        """
        Initialize ship with either individual parameters or a config dictionary.
        
        Two initialization methods are supported:
        1. Direct parameters: length, weight, fuel_rate, beam, draft, max_speed, current_fuel
        2. Config dictionary: A dictionary containing ship configuration parameters
        """
        try:
            # Check if first argument is a dictionary (config-style initialization)
            if len(args) == 1 and isinstance(args[0], dict):
                config = args[0]
                # Physical characteristics
                self.length = config.get('length', 200.0)  # meters
                self.weight = config.get('weight', 50000.0)  # tonnes
                self.beam = config.get('beam', 32.0)  # meters
                self.draft = config.get('draft', 12.0)  # meters
                self.displacement = config.get('displacement', self.weight)  # tonnes
                
                # Performance characteristics
                self.max_speed = config.get('max_speed', 25.0)  # knots
                self.service_speed = config.get('service_speed', self.max_speed * 0.8)  # knots
                self.min_speed = config.get('min_speed', 5.0)  # knots
                
                # Engine characteristics
                self.max_power = config.get('max_power', 20000.0)  # kW
                self.specific_fuel_consumption = config.get('specific_fuel_consumption', 190.0)  # g/kWh
                
                # Safety parameters
                self.max_wave_height = config.get('max_wave_height', 5.0)  # meters
                self.max_wind_speed = config.get('max_wind_speed', 40.0)  # knots
                
                # Current state
                self.current_fuel = config.get('current_fuel', 0.0)  # tonnes
                
                # Fuel consumption
                self.fuel_rate = config.get('fuel_rate', 0.3)  # tonnes per nautical mile
            
            # Direct parameter initialization
            else:
                # Get required parameters
                if 'length' in kwargs:
                    self.length = kwargs['length']
                elif len(args) > 0:
                    self.length = args[0]
                else:
                    self.length = 200.0
                
                if 'weight' in kwargs:
                    self.weight = kwargs['weight']
                elif len(args) > 1:
                    self.weight = args[1]
                else:
                    self.weight = 50000.0
                
                if 'fuel_rate' in kwargs:
                    self.fuel_rate = kwargs['fuel_rate']
                elif len(args) > 2:
                    self.fuel_rate = args[2]
                else:
                    self.fuel_rate = 0.3
                
                # Get optional parameters with defaults
                self.beam = kwargs.get('beam', None)
                self.draft = kwargs.get('draft', None)
                self.max_speed = kwargs.get('max_speed', 25.0)
                self.current_fuel = kwargs.get('current_fuel', 0.0)
                
                # Set default values for optional parameters
                if self.beam is None:
                    self.beam = self.length * 0.161  # Typical ratio
                if self.draft is None:
                    self.draft = self.length * 0.0625  # Typical ratio
                
                # Set additional parameters
                self.displacement = self.weight
                self.service_speed = self.max_speed * 0.8
                self.min_speed = 5.0
                self.max_power = 20000.0
                self.specific_fuel_consumption = 190.0
                self.max_wave_height = 5.0
                self.max_wind_speed = 40.0
            
            self._validate_parameters()
            logging.info(f"Ship initialized: Length={self.length}m, Weight={self.weight}t")
            
        except Exception as e:
            logging.error(f"Error initializing ship: {str(e)}")
            raise
    
    def _validate_parameters(self):
        """Validate ship parameters are within reasonable ranges."""
        if self.length <= 0 or self.weight <= 0:
            raise ValueError("Ship dimensions must be positive")
        if hasattr(self, 'fuel_rate') and self.fuel_rate <= 0:
            raise ValueError("Fuel rate must be positive")
        if self.max_speed <= 0:
            raise ValueError("Maximum speed must be positive")
    
    def calculate_fuel_consumption(self, distance: float, speed: float) -> float:
        """
        Calculate fuel consumption for a given distance and speed.
        
        Args:
            distance: Distance in nautical miles
            speed: Speed in knots
            
        Returns:
            Fuel consumption in tonnes
        """
        try:
            # Validate inputs
            if distance <= 0 or speed <= 0:
                raise ValueError("Distance and speed must be positive")
            
            # Calculate time in hours
            time = distance / speed
            
            # Check if we have specific_fuel_consumption attribute (for power-based calculation)
            if hasattr(self, 'specific_fuel_consumption') and hasattr(self, 'max_power') and hasattr(self, 'service_speed'):
                # Calculate power requirement (simplified cubic relationship)
                power_ratio = (speed / self.service_speed) ** 3
                required_power = self.max_power * power_ratio
                
                # Calculate fuel consumption
                hourly_consumption = (required_power * self.specific_fuel_consumption) / 1e6  # tonnes/hour
                total_consumption = hourly_consumption * time
            else:
                # Simpler model based on fuel rate
                # Apply speed factor (fuel consumption typically increases with cube of speed)
                base_consumption = distance * self.fuel_rate
                speed_factor = (speed / self.max_speed) ** 3
                total_consumption = base_consumption * speed_factor
            
            logging.debug(f"Calculated fuel consumption: {total_consumption:.2f}t for {distance}nm at {speed}kts")
            return total_consumption
            
        except Exception as e:
            logging.error(f"Error calculating fuel consumption: {str(e)}")
            # Return a default estimate as fallback
            return distance * 0.1
    
    def calculate_speed(self, conditions: Dict[str, float]) -> float:
        """
        Calculate effective ship speed based on environmental conditions.
        
        Args:
            conditions: Dictionary containing environmental conditions
                (wave_height, wind_speed, current_speed, current_direction)
                
        Returns:
            float: Effective speed in knots
        """
        try:
            # Get base speed (service speed or max speed)
            base_speed = getattr(self, 'service_speed', self.max_speed)
            
            # Extract environmental factors
            wave_height = conditions.get('wave_height', 0)
            wind_speed = conditions.get('wind_speed', 0)
            current_speed = conditions.get('current_speed', 0)
            
            # Calculate speed reduction factors
            # Wave height reduces speed (higher waves = slower ship)
            wave_factor = max(0.5, 1 - (wave_height / (self.max_wave_height if hasattr(self, 'max_wave_height') else 5.0)) * 0.5)
            
            # Wind reduces speed (higher wind = slower ship)
            wind_factor = max(0.7, 1 - (wind_speed / (self.max_wind_speed if hasattr(self, 'max_wind_speed') else 40.0)) * 0.3)
            
            # Current affects speed (simplified model)
            current_factor = 1.0  # Neutral default
            
            # Combined effect (multiply factors)
            speed_multiplier = wave_factor * wind_factor * current_factor
            
            # Calculate effective speed
            effective_speed = base_speed * speed_multiplier
            
            # Ensure speed doesn't drop below minimum or exceed maximum
            min_speed = getattr(self, 'min_speed', 2.0)  # Minimum speed in knots
            effective_speed = max(min_speed, min(self.max_speed, effective_speed))
            
            logging.debug(f"Calculated effective speed: {effective_speed:.1f} knots (base: {base_speed} knots)")
            return effective_speed
            
        except Exception as e:
            logging.error(f"Error calculating effective speed: {str(e)}")
            # Return default speed as fallback
            return getattr(self, 'service_speed', self.max_speed) * 0.8
    
    def get_position_after_drift(self, position: Tuple[float, float],
                               current_vector: Tuple[float, float],
                               time: float) -> Tuple[float, float]:
        """
        Calculate new position after drifting with current.
        
        Args:
            position: Current position (lat, lon)
            current_vector: Current vector (speed in knots, direction in degrees)
            time: Time in hours
            
        Returns:
            New position (lat, lon)
        """
        try:
            current_speed, current_direction = current_vector
            
            # Convert direction to radians
            direction_rad = np.radians(current_direction)
            lat, lon = position
            
            # Calculate drift distance in nautical miles
            drift_distance = current_speed * time
            
            # Calculate new position (simplified - assumes flat earth for small distances)
            lat_change = drift_distance * np.cos(direction_rad) / 60  # 1 minute of latitude = 1 nautical mile
            lon_change = drift_distance * np.sin(direction_rad) / (60 * np.cos(np.radians(lat)))
            
            new_lat = lat + lat_change
            new_lon = lon + lon_change
            
            logging.debug(f"Drift calculation: {position} -> ({new_lat:.6f}, {new_lon:.6f})")
            return (new_lat, new_lon)
            
        except Exception as e:
            logging.error(f"Error calculating drift: {str(e)}")
            # Return original position as fallback
            return position
    
    def check_safety_constraints(self, conditions: Dict[str, float]) -> bool:
        """
        Check if environmental conditions are within safety constraints.
        
        Args:
            conditions: Dictionary of environmental conditions
            
        Returns:
            Boolean indicating if conditions are safe
        """
        try:
            # Check wave height
            wave_height = conditions.get('wave_height', 0)
            max_wave_height = getattr(self, 'max_wave_height', self.length * 0.035)
            if wave_height > max_wave_height:
                logging.warning(f"Wave height exceeds safety limit: {wave_height}m > {max_wave_height}m")
                return False
            
            # Check wind speed
            wind_speed = conditions.get('wind_speed', 0)
            max_wind_speed = getattr(self, 'max_wind_speed', 40.0)
            if wind_speed > max_wind_speed:
                logging.warning(f"Wind speed exceeds safety limit: {wind_speed}kts > {max_wind_speed}kts")
                return False
            
            return True
            
        except Exception as e:
            logging.error(f"Error checking safety constraints: {str(e)}")
            return True  # Default to safe if check fails
    
    def calculate_eta(self, route: list, base_speed: float) -> float:
        """
        Calculate estimated time of arrival for a route.
        
        Args:
            route: List of (lat, lon) waypoints
            base_speed: Base speed in knots
            
        Returns:
            Estimated journey time in hours
        """
        try:
            total_distance = 0
            
            # Calculate total distance
            for i in range(len(route) - 1):
                leg_distance = geodesic(route[i], route[i + 1]).nautical
                total_distance += leg_distance
            
            # Calculate estimated time (assuming constant speed)
            eta = total_distance / base_speed
            
            return eta
            
        except Exception as e:
            logging.error(f"Error calculating ETA: {str(e)}")
            return 0  # Return 0 as fallback