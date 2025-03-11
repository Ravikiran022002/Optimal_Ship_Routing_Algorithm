import logging
from typing import List, Optional
import matplotlib.pyplot as plt
import numpy as np
from datetime import datetime

def plot_fuel_vs_time(fuel_data: List[float], time_data: List[float],
                     save_path: Optional[str] = None) -> None:
    """
    Create a visualization of fuel consumption vs. time.
    
    Args:
        fuel_data: List of fuel consumption values
        time_data: List of time values
        save_path: Optional path to save the plot
    """
    try:
        plt.figure(figsize=(10, 6))
        
        # Create scatter plot
        plt.scatter(time_data, fuel_data, c='blue', alpha=0.6)
        
        # Add trend line
        z = np.polyfit(time_data, fuel_data, 1)
        p = np.poly1d(z)
        plt.plot(time_data, p(time_data), "r--", alpha=0.8)
        
        # Calculate efficiency metrics
        fuel_per_hour = [f/t for f, t in zip(fuel_data, time_data)]
        avg_efficiency = np.mean(fuel_per_hour)
        
        # Add labels and title
        plt.xlabel('Time (hours)')
        plt.ylabel('Fuel Consumption (tonnes)')
        plt.title('Fuel Consumption vs. Travel Time\n' +
                 f'Average Efficiency: {avg_efficiency:.2f} tonnes/hour')
        
        # Add grid
        plt.grid(True, alpha=0.3)
        
        # Add timestamp
        plt.figtext(0.99, 0.01, f'Generated: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}',
                   ha='right', va='bottom', alpha=0.5)
        
        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
            logging.info(f"Metrics plot saved to {save_path}")
        else:
            plt.show()
            
        plt.close()
        
    except Exception as e:
        logging.error(f"Error creating metrics visualization: {str(e)}")
        raise

def plot_route_metrics(route_data: List[dict], save_path: Optional[str] = None) -> None:
    """
    Create a comprehensive visualization of route metrics.
    
    Args:
        route_data: List of dictionaries containing route metrics
        save_path: Optional path to save the plot
    """
    try:
        fig = plt.figure(figsize=(15, 10))
        
        # Create subplots
        gs = fig.add_gridspec(2, 2)
        ax1 = fig.add_subplot(gs[0, 0])  # Fuel consumption
        ax2 = fig.add_subplot(gs[0, 1])  # Speed profile
        ax3 = fig.add_subplot(gs[1, :])  # Safety metrics
        
        # Extract data
        distances = [d['distance'] for d in route_data]
        fuel = [d['fuel'] for d in route_data]
        speeds = [d['speed'] for d in route_data]
        wave_heights = [d['wave_height'] for d in route_data]
        wind_speeds = [d['wind_speed'] for d in route_data]
        
        # Plot fuel consumption
        ax1.plot(distances, fuel, 'b-', label='Fuel Consumption')
        ax1.set_xlabel('Distance (nautical miles)')
        ax1.set_ylabel('Fuel Consumption (tonnes)')
        ax1.set_title('Fuel Consumption Profile')
        ax1.grid(True, alpha=0.3)
        
        # Plot speed profile
        ax2.plot(distances, speeds, 'g-', label='Ship Speed')
        ax2.set_xlabel('Distance (nautical miles)')
        ax2.set_ylabel('Speed (knots)')
        ax2.set_title('Speed Profile')
        ax2.grid(True, alpha=0.3)
        
        # Plot safety metrics
        ax3.plot(distances, wave_heights, 'r-', label='Wave Height')
        ax3.plot(distances, wind_speeds, 'b-', label='Wind Speed')
        ax3.set_xlabel('Distance (nautical miles)')
        ax3.set_ylabel('Magnitude')
        ax3.set_title('Safety Metrics')
        ax3.legend()
        ax3.grid(True, alpha=0.3)
        
        # Adjust layout
        plt.tight_layout()
        
        # Add timestamp
        plt.figtext(0.99, 0.01, f'Generated: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}',
                   ha='right', va='bottom', alpha=0.5)
        
        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
            logging.info(f"Route metrics plot saved to {save_path}")
        else:
            plt.show()
            
        plt.close()
        
    except Exception as e:
        logging.error(f"Error creating route metrics visualization: {str(e)}")
        raise

def plot_weather_heatmap(weather_data: dict, save_path: Optional[str] = None) -> None:
    """
    Create a heatmap visualization of weather conditions.
    
    Args:
        weather_data: Dictionary containing weather data arrays
        save_path: Optional path to save the plot
    """
    try:
        fig = plt.figure(figsize=(15, 5))
        
        # Create subplots for different weather parameters
        gs = fig.add_gridspec(1, 3)
        ax1 = fig.add_subplot(gs[0])  # Wave height
        ax2 = fig.add_subplot(gs[1])  # Wind speed
        ax3 = fig.add_subplot(gs[2])  # Current speed
        
        # Plot wave height heatmap
        im1 = ax1.imshow(weather_data['wave_height'],
                        cmap='YlOrRd',
                        aspect='auto')
        ax1.set_title('Wave Height (m)')
        plt.colorbar(im1, ax=ax1)
        
        # Plot wind speed heatmap
        im2 = ax2.imshow(weather_data['wind_speed'],
                        cmap='YlOrRd',
                        aspect='auto')
        ax2.set_title('Wind Speed (kts)')
        plt.colorbar(im2, ax=ax2)
        
        # Plot current speed heatmap
        im3 = ax3.imshow(weather_data['current_speed'],
                        cmap='YlOrRd',
                        aspect='auto')
        ax3.set_title('Current Speed (kts)')
        plt.colorbar(im3, ax=ax3)
        
        # Adjust layout
        plt.tight_layout()
        
        # Add timestamp
        plt.figtext(0.99, 0.01, f'Generated: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}',
                   ha='right', va='bottom', alpha=0.5)
        
        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
            logging.info(f"Weather heatmap saved to {save_path}")
        else:
            plt.show()
            
        plt.close()
        
    except Exception as e:
        logging.error(f"Error creating weather heatmap: {str(e)}")
        raise