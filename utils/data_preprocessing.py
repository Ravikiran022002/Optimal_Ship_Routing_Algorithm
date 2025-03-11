import logging
import pandas as pd
import numpy as np
import requests
from datetime import datetime, timedelta
import xarray as xr
from pathlib import Path
from typing import Dict, Any

def fetch_incois_data(base_url: str, params: Dict[str, Any]) -> pd.DataFrame:
    """
    Fetch data from INCOIS API.
    
    Args:
        base_url: INCOIS API base URL
        params: API parameters
        
    Returns:
        DataFrame containing the fetched data
    """
    try:
        response = requests.get(base_url, params=params)
        response.raise_for_status()
        
        # Parse the response into a DataFrame
        # Note: Actual implementation would depend on INCOIS API response format
        data = response.json()
        df = pd.DataFrame(data)
        
        logging.info(f"Successfully fetched data from INCOIS API")
        return df
        
    except Exception as e:
        logging.error(f"Error fetching INCOIS data: {str(e)}")
        raise

def create_grid(bounds: Dict[str, float], resolution: float) -> np.ndarray:
    """
    Create a regular grid for interpolation.
    
    Args:
        bounds: Dictionary with 'min_lat', 'max_lat', 'min_lon', 'max_lon'
        resolution: Grid resolution in degrees
        
    Returns:
        Tuple of latitude and longitude arrays
    """
    lats = np.arange(bounds['min_lat'], bounds['max_lat'], resolution)
    lons = np.arange(bounds['min_lon'], bounds['max_lon'], resolution)
    return np.meshgrid(lats, lons)

def preprocess_data(raw_data_path: str, processed_data_path: str):
    """
    Preprocess raw INCOIS data and save to processed format.
    
    Args:
        raw_data_path: Path to raw data file
        processed_data_path: Path to save processed data
    """
    try:
        # Check if raw data exists, if not download it
        raw_data_file = Path(raw_data_path)
        if not raw_data_file.exists():
            logging.info("Raw data file not found, downloading from INCOIS...")
            # Define Indian Ocean bounds
            bounds = {
                'min_lat': -20.0,
                'max_lat': 30.0,
                'min_lon': 30.0,
                'max_lon': 120.0
            }
            
            # Create parameters for API call
            params = {
                'bounds': bounds,
                'variables': ['wave_height', 'wind_speed', 'current_speed', 'current_direction'],
                'forecast_hours': 120  # 5 days forecast
            }
            
            # Fetch data from INCOIS
            df = fetch_incois_data("https://incois.gov.in/portal/osf", params)
            
            # Save raw data
            df.to_csv(raw_data_path, index=False)
            logging.info(f"Raw data saved to {raw_data_path}")
        
        # Load raw data
        df = pd.read_csv(raw_data_path)
        
        # Convert timestamps
        if 'time' in df.columns:
            df['time'] = pd.to_datetime(df['time'])
        
        # Create regular grid if needed
        if 'latitude' not in df.columns or 'longitude' not in df.columns:
            bounds = {
                'min_lat': df['lat'].min(),
                'max_lat': df['lat'].max(),
                'min_lon': df['lon'].min(),
                'max_lon': df['lon'].max()
            }
            lats, lons = create_grid(bounds, resolution=0.1)
            
            # Interpolate data to regular grid
            grid_data = []
            for time in df['time'].unique():
                time_data = df[df['time'] == time]
                for var in ['wave_height', 'wind_speed', 'current_speed', 'current_direction']:
                    grid_data.append({
                        'time': time,
                        'latitude': lats.flatten(),
                        'longitude': lons.flatten(),
                        'variable': var,
                        'value': griddata(
                            (time_data['lat'], time_data['lon']),
                            time_data[var],
                            (lats.flatten(), lons.flatten()),
                            method='linear'
                        )
                    })
            
            # Convert to xarray dataset
            ds = xr.Dataset.from_dataframe(pd.DataFrame(grid_data))
        else:
            # If data is already on a regular grid, convert directly to xarray
            ds = xr.Dataset.from_dataframe(df)
        
        # Add metadata
        ds.attrs['creation_date'] = datetime.now().isoformat()
        ds.attrs['data_source'] = 'INCOIS'
        
        # Save processed data
        if processed_data_path.endswith('.csv'):
            ds.to_dataframe().to_csv(processed_data_path)
        else:
            ds.to_netcdf(processed_data_path)
        
        logging.info(f"Processed data saved to {processed_data_path}")
        
    except Exception as e:
        logging.error(f"Error preprocessing data: {str(e)}")
        raise

def validate_data(data_path: str) -> bool:
    """
    Validate processed data file.
    
    Args:
        data_path: Path to processed data file
        
    Returns:
        bool indicating if data is valid
    """
    try:
        # Load data
        if data_path.endswith('.csv'):
            df = pd.read_csv(data_path)
            required_columns = ['time', 'latitude', 'longitude', 'wave_height', 
                             'wind_speed', 'current_speed', 'current_direction']
            missing_columns = [col for col in required_columns if col not in df.columns]
            
            if missing_columns:
                logging.error(f"Missing required columns: {missing_columns}")
                return False
                
        else:
            ds = xr.open_dataset(data_path)
            required_vars = ['wave_height', 'wind_speed', 'current_speed', 'current_direction']
            missing_vars = [var for var in required_vars if var not in ds.variables]
            
            if missing_vars:
                logging.error(f"Missing required variables: {missing_vars}")
                return False
        
        logging.info("Data validation successful")
        return True
        
    except Exception as e:
        logging.error(f"Error validating data: {str(e)}")
        return False