import numpy as np
from scipy.optimize import minimize
from utils.helpers import calculate_distance, calculate_safety


def objective_function(route, environment, ship, fuel_weight, time_weight, safety_weight):
    """
    Combines fuel consumption, travel time, and safety into a single cost function.
    """
    fuel = 0
    time = 0
    safety = 0

    for i in range(len(route) - 1):
        lat1, lon1 = route[i]
        lat2, lon2 = route[i + 1]

        # Calculate distance between waypoints
        distance = calculate_distance(lat1, lon1, lat2, lon2)

        # Get environmental conditions at the current waypoint
        current_speed = environment[(lat1, lon1)]['current_speed']
        wave_height = environment[(lat1, lon1)]['wave_height']
        wind_speed = environment[(lat1, lon1)]['wind_speed']

        # Calculate fuel consumption
        fuel += ship.calculate_fuel_consumption(distance, current_speed, wind_speed)

        # Calculate travel time (simplified model)
        time += distance / (current_speed + 1)  # Add 1 to avoid division by zero

        # Calculate safety score
        safety += calculate_safety(wave_height, wind_speed)

    # Weighted sum of objectives
    return fuel_weight * fuel + time_weight * time + safety_weight * (1 / safety)


def optimize_route(start, end, environment, ship, fuel_weight=0.6, time_weight=0.3, safety_weight=0.1):
    """
    Optimizes the route using multi-objective optimization.
    """
    # Define the initial guess (straight line between start and end)
    initial_route = [start, end]

    # Define bounds for latitude and longitude (optional, to keep the route within a specific area)
    bounds = [(min(start[0], end[0]), max(start[0], end[0]))] * len(initial_route)

    # Define constraints (e.g., avoid land, stay within safe weather limits)
    constraints = [
        {'type': 'ineq', 'fun': lambda x: x[0] - 10},  # Example: Latitude must be greater than 10
        {'type': 'ineq', 'fun': lambda x: x[1] - 70}  # Example: Longitude must be greater than 70
    ]

    # Perform optimization
    result = minimize(
        objective_function,
        initial_route,
        args=(environment, ship, fuel_weight, time_weight, safety_weight),
        method='SLSQP',  # Sequential Least Squares Programming
        bounds=bounds,
        constraints=constraints
    )

    # Return the optimized route
    return result.x.reshape(-1, 2).tolist()  # Convert to list of (lat, lon) tuples