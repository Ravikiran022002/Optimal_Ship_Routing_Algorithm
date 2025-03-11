import logging
from typing import List, Tuple, Optional
import folium
import numpy as np
from folium import plugins
from datetime import datetime
from models.environment_model import Environment

def plot_route(route: List[Tuple[float, float]], 
               environment: Optional[Environment] = None,
               time: Optional[datetime] = None,
               show_conditions: bool = True) -> folium.Map:
    """
    Create an interactive map visualization of the ship route.
    
    Args:
        route: List of (latitude, longitude) points
        environment: Optional Environment instance for showing conditions
        time: Optional datetime for environmental conditions
        show_conditions: Whether to show environmental conditions
        
    Returns:
        Folium map object
    """
    try:
        # Calculate map center
        center_lat = np.mean([p[0] for p in route])
        center_lon = np.mean([p[1] for p in route])
        
        # Create base map
        m = folium.Map(
            location=[center_lat, center_lon],
            zoom_start=6,
            tiles='cartodbpositron'
        )
        
        # Add route line
        points = [[lat, lon] for lat, lon in route]
        folium.PolyLine(
            points,
            weight=3,
            color='blue',
            opacity=0.8
        ).add_to(m)
        
        # Add start and end markers
        folium.Marker(
            points[0],
            popup='Start',
            icon=folium.Icon(color='green', icon='info-sign')
        ).add_to(m)
        
        folium.Marker(
            points[-1],
            popup='End',
            icon=folium.Icon(color='red', icon='info-sign')
        ).add_to(m)
        
        # Add waypoint markers
        for i, point in enumerate(points[1:-1], 1):
            folium.CircleMarker(
                point,
                radius=6,
                popup=f'Waypoint {i}',
                color='blue',
                fill=True
            ).add_to(m)
        
        if environment and time and show_conditions:
            # Add environmental conditions layer
            conditions_layer = folium.FeatureGroup(name='Environmental Conditions')
            
            # Create grid of points for environmental data
            lats = np.linspace(min(p[0] for p in route) - 1, max(p[0] for p in route) + 1, 20)
            lons = np.linspace(min(p[1] for p in route) - 1, max(p[1] for p in route) + 1, 20)
            
            for lat in lats:
                for lon in lons:
                    try:
                        conditions = environment.get_conditions((lat, lon), time)
                        
                        # Create popup content
                        popup_content = f"""
                        <b>Environmental Conditions</b><br>
                        Wave Height: {conditions['wave_height']:.1f} m<br>
                        Wind Speed: {conditions['wind_speed']:.1f} kts<br>
                        Current Speed: {conditions['current_speed']:.1f} kts<br>
                        Current Direction: {conditions['current_direction']:.0f}°
                        """
                        
                        # Add current vector
                        folium.RegularPolygonMarker(
                            location=[lat, lon],
                            popup=folium.Popup(popup_content, max_width=200),
                            number_of_sides=3,
                            rotation=conditions['current_direction'],
                            radius=5,
                            color='red' if not environment.is_safe_conditions(conditions) else 'green',
                            fill=True
                        ).add_to(conditions_layer)
                        
                    except Exception as e:
                        logging.warning(f"Could not plot conditions at ({lat}, {lon}): {str(e)}")
            
            conditions_layer.add_to(m)
            
            # Add layer control
            folium.LayerControl().add_to(m)
        
        # Add measurement tools
        plugins.MeasureControl(
            position='topright',
            primary_length_unit='nautical miles',
            secondary_length_unit='kilometers'
        ).add_to(m)
        
        # Add fullscreen option
        plugins.Fullscreen().add_to(m)
        
        return m
        
    except Exception as e:
        logging.error(f"Error creating route visualization: {str(e)}")
        raise