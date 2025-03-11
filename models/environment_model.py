import logging
from typing import Dict, Tuple, Any
import numpy as np
from datetime import datetime
import xarray as xr
from scipy.interpolate import LinearNDInterpolator
import pandas as pd

class Environment:
    """Class representing the marine environment with weather and ocean conditions."""
    
    def __init__(self, data_path):
        """Initialize the environment model.
        
        Args:
            data_path (str): Path to environmental data file (CSV or NetCDF)
        """
        try:
            self.data_path = data_path
            self.data_type = 'csv' if data_path.endswith('.csv') else 'netcdf'
            
            if self.data_type == 'csv':
                try:
                    self.df = pd.read_csv(data_path)
                    
                    # Check if required columns exist
                    required_columns = ['time', 'latitude', 'longitude']
                    for col in required_columns:
                        if col not in self.df.columns:
                            logging.error(f"Required column '{col}' missing from CSV data")
                            raise ValueError(f"Required column '{col}' missing from data file")
                    
                    # Ensure time column is in datetime format
                    try:
                        self.df['time'] = pd.to_datetime(self.df['time'])
                    except Exception as e:
                        logging.error(f"Error converting time column to datetime: {e}")
                        raise ValueError("Could not parse time column as datetime")
                    
                    # Extract bounds
                    self.bounds = {
                        'time': (self.df['time'].min(), self.df['time'].max()),
                        'latitude': (self.df['latitude'].min(), self.df['latitude'].max()),
                        'longitude': (self.df['longitude'].min(), self.df['longitude'].max())
                    }
                    
                    logging.info(f"Loaded CSV data with bounds: {self.bounds}")
                    
                except Exception as e:
                    logging.error(f"Error loading CSV data from {data_path}: {e}")
                    raise
                
            else:
                try:
                    self.ds = xr.open_dataset(data_path)
                    
                    # Check for required dimensions
                    required_dims = ['time', 'latitude', 'longitude']
                    for dim in required_dims:
                        if dim not in self.ds.dims:
                            logging.error(f"Required dimension '{dim}' missing from NetCDF data")
                            raise ValueError(f"Required dimension '{dim}' missing from data file")
                    
                    # Extract bounds
                    self.bounds = {
                        'time': (self.ds.time.values.min(), self.ds.time.values.max()),
                        'latitude': (float(self.ds.latitude.min()), float(self.ds.latitude.max())),
                        'longitude': (float(self.ds.longitude.min()), float(self.ds.longitude.max()))
                    }
                    
                    logging.info(f"Loaded NetCDF data with bounds: {self.bounds}")
                    
                except Exception as e:
                    logging.error(f"Error loading NetCDF data from {data_path}: {e}")
                    raise
                
        except Exception as e:
            logging.error(f"Error initializing Environment: {e}")
            # Create fallback bounds for use in case of failure
            self.bounds = {
                'time': (pd.Timestamp('2023-01-01'), pd.Timestamp('2023-12-31')),
                'latitude': (30.0, 50.0),
                'longitude': (-15.0, 15.0)
            }
            logging.warning("Using fallback environmental data bounds due to initialization error")
            # Re-raise the exception to allow the caller to handle it
            raise
    
    def get_bounds(self):
        """Get the spatial and temporal bounds of the data.
        
        Returns:
            dict: Dictionary containing bounds for time, latitude, and longitude
        """
        return self.bounds
    
    def validate_forecast(self, time):
        """Validate if forecast data is available for the given time.
        
        Args:
            time (datetime): Time to validate
            
        Returns:
            bool: True if forecast data is available, False otherwise
        """
        try:
            time = pd.to_datetime(time)
            min_time, max_time = self.bounds['time']
            
            # More lenient time validation - allow for dates within a year of the data range
            # This is useful for simulation purposes
            time_delta = pd.Timedelta(days=365)
            extended_min_time = min_time - time_delta
            extended_max_time = max_time + time_delta
            
            if time < extended_min_time or time > extended_max_time:
                logging.warning(f"Time {time} far outside data range [{min_time}, {max_time}]")
                return False
            
            # If time is outside actual range but within extended range, log a warning but continue
            if time < min_time or time > max_time:
                logging.warning(f"Time {time} outside actual data range [{min_time}, {max_time}], using nearest available time")
            
            return True
        except Exception as e:
            logging.error(f"Error validating forecast: {e}")
            return False
    
    def get_conditions(self, position, time=None):
        """Get environmental conditions at a specific position and time.
        
        Args:
            position (tuple): (latitude, longitude) coordinates
            time (datetime, optional): Time to get conditions for. Defaults to current time.
            
        Returns:
            dict: Dictionary containing environmental conditions
        """
        try:
            lat, lon = position
            
            # Check if position is within bounds with a margin
            min_lat, max_lat = self.bounds['latitude']
            min_lon, max_lon = self.bounds['longitude']
            
            # Add a margin to allow for positions slightly outside the data bounds
            margin = 0.2
            
            if lat < min_lat - margin or lat > max_lat + margin or lon < min_lon - margin or lon > max_lon + margin:
                logging.warning(f"Position ({lat}, {lon}) too far outside data bounds [{min_lat}, {max_lat}] x [{min_lon}, {max_lon}]")
                # Return default conditions instead of raising an error
                return {
                    'wave_height': 1.0,  # Default moderate wave height
                    'wind_speed': 10.0,   # Default moderate wind speed
                    'current_speed': 0.5, # Default moderate current
                    'current_direction': 0.0  # Default direction
                }
            
            if time is None:
                time = datetime.now()
            
            time = pd.to_datetime(time)
            
            if not self.validate_forecast(time):
                logging.warning(f"No forecast data available for time {time}, using default conditions")
                return {
                    'wave_height': 1.0,
                    'wind_speed': 10.0,
                    'current_speed': 0.5,
                    'current_direction': 0.0
                }
            
            if self.data_type == 'csv':
                # Find nearest time in data
                time_diff = abs(self.df['time'] - time)
                nearest_time = self.df['time'].iloc[time_diff.argmin()]
                
                # Filter data for the nearest time
                time_data = self.df[self.df['time'] == nearest_time].copy()
                
                if time_data.empty:
                    logging.warning(f"No data available for time {nearest_time}, using default conditions")
                    return {
                        'wave_height': 1.0,
                        'wind_speed': 10.0,
                        'current_speed': 0.5,
                        'current_direction': 0.0
                    }
                
                # Calculate distances to each point
                distances = time_data.apply(
                    lambda row: (row['latitude'] - lat)**2 + (row['longitude'] - lon)**2, 
                    axis=1
                )
                
                # Find 3 nearest points (or fewer if not enough points)
                n_points = min(3, len(distances))
                if n_points == 0:
                    logging.warning(f"No points available for interpolation, using default conditions")
                    return {
                        'wave_height': 1.0,
                        'wind_speed': 10.0,
                        'current_speed': 0.5,
                        'current_direction': 0.0
                    }
                    
                nearest_indices = distances.nsmallest(n_points).index
                
                # Calculate inverse distance weights
                weights = 1 / (distances[nearest_indices] + 1e-10)  # Add small epsilon to avoid division by zero
                weights = weights / weights.sum()  # Normalize weights
                
                # Get conditions using weighted average
                conditions = {}
                for col in ['wave_height', 'wind_speed', 'current_speed', 'current_direction']:
                    if col in time_data.columns:
                        data_points = time_data.loc[nearest_indices, col].values
                        conditions[col] = np.average(data_points, weights=weights)
                    else:
                        # Use default values for missing columns
                        default_values = {
                            'wave_height': 1.0,
                            'wind_speed': 10.0,
                            'current_speed': 0.5,
                            'current_direction': 0.0
                        }
                        conditions[col] = default_values[col]
                    
                return conditions
                
            else:
                # NetCDF data handling with improved error handling
                try:
                    nearest_time = self.ds.sel(time=time, method='nearest').time.values
                    
                    # Find nearest lat/lon points
                    nearest_lat = self.ds.sel(latitude=lat, method='nearest').latitude.values
                    nearest_lon = self.ds.sel(longitude=lon, method='nearest').longitude.values
                    
                    # Get data at nearest point
                    point_data = self.ds.sel(
                        time=nearest_time,
                        latitude=nearest_lat,
                        longitude=nearest_lon
                    )
                    
                    # Extract conditions
                    conditions = {}
                    
                    # Map variable names to our standard keys
                    var_mapping = {
                        'wave_height': ['wave_height', 'significant_wave_height', 'swh'],
                        'wind_speed': ['wind_speed', 'wind_magnitude', 'wind_mag'],
                        'current_speed': ['current_speed', 'current_magnitude', 'current_mag'],
                        'current_direction': ['current_direction', 'current_dir']
                    }
                    
                    # Try to find each condition using various possible variable names
                    for condition, var_names in var_mapping.items():
                        for var in var_names:
                            if var in point_data:
                                conditions[condition] = float(point_data[var].values)
                                break
                        
                        # If condition not found, use default
                        if condition not in conditions:
                            default_values = {
                                'wave_height': 1.0,
                                'wind_speed': 10.0,
                                'current_speed': 0.5,
                                'current_direction': 0.0
                            }
                            conditions[condition] = default_values[condition]
                    
                    return conditions
                    
                except Exception as e:
                    logging.warning(f"Error getting NetCDF data: {e}, using default conditions")
                    return {
                        'wave_height': 1.0,
                        'wind_speed': 10.0,
                        'current_speed': 0.5,
                        'current_direction': 0.0
                    }
                
        except Exception as e:
            logging.error(f"Error getting environmental conditions: {e}")
            # Return default conditions on error
            return {
                'wave_height': 1.0,
                'wind_speed': 10.0,
                'current_speed': 0.5,
                'current_direction': 0.0
            }
    
    def get_current_vector(self, position: Tuple[float, float],
                         time: datetime) -> Tuple[float, float]:
        """
        Get current vector at a specific position and time.
        
        Args:
            position: (latitude, longitude) tuple
            time: datetime object
            
        Returns:
            Tuple of (speed in knots, direction in degrees)
        """
        try:
            conditions = self.get_conditions(position, time)
            return (conditions['current_speed'], conditions['current_direction'])
            
        except Exception as e:
            logging.error(f"Error getting current vector: {str(e)}")
            raise
    
    def is_safe_conditions(self, conditions: Dict[str, float],
                         thresholds: Dict[str, float] = None) -> bool:
        """
        Check if conditions are within safe limits.
        
        Args:
            conditions: Dictionary of environmental conditions
            thresholds: Optional dictionary of safety thresholds
            
        Returns:
            Boolean indicating if conditions are safe
        """
        try:
            if thresholds is None:
                thresholds = {
                    'max_wave_height': 5.0,  # meters
                    'max_wind_speed': 40.0,  # knots
                    'max_current_speed': 5.0  # knots
                }
            
            # Check each condition against thresholds
            if conditions.get('wave_height', 0) > thresholds['max_wave_height']:
                return False
            
            if conditions.get('wind_speed', 0) > thresholds['max_wind_speed']:
                return False
            
            if conditions.get('current_speed', 0) > thresholds['max_current_speed']:
                return False
            
            return True
            
        except Exception as e:
            logging.error(f"Error checking safety conditions: {str(e)}")
            raise
    
    def interpolate_conditions(self, positions: list,
                            times: list) -> Dict[str, np.ndarray]:
        """
        Interpolate conditions along a route.
        
        Args:
            positions: List of (latitude, longitude) tuples
            times: List of datetime objects
            
        Returns:
            Dictionary of interpolated conditions arrays
        """
        try:
            # Initialize results dictionary
            variables = ['wave_height', 'wind_speed', 'current_speed', 'current_direction']
            results = {var: [] for var in variables}
            
            # Get conditions at each position and time
            for pos, t in zip(positions, times):
                try:
                    conditions = self.get_conditions(pos, t)
                    for var in variables:
                        results[var].append(conditions[var])
                except Exception as e:
                    # If we can't get conditions, use NaN values
                    for var in variables:
                        results[var].append(np.nan)
                    logging.warning(f"Could not get conditions at {pos}, {t}: {str(e)}")
            
            # Convert to numpy arrays
            for var in variables:
                results[var] = np.array(results[var])
            
            return results
            
        except Exception as e:
            logging.error(f"Error interpolating conditions: {str(e)}")
            raise