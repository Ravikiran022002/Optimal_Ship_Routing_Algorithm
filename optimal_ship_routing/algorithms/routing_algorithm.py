from scipy.optimize import minimize
from utils.helpers import calculate_distance

def optimize_route(start, end, environment, ship):
    def objective_function(route):
        fuel = 0
        time = 0
        for i in range(len(route) - 1):
            lat1, lon1 = route[i]
            lat2, lon2 = route[i + 1]
            distance = calculate_distance(lat1, lon1, lat2, lon2)
            current_speed = environment[(lat1, lon1)]['current_speed']
            wind_speed = environment[(lat1, lon1)]['wind_speed']
            fuel += ship.calculate_fuel_consumption(distance, current_speed, wind_speed)
            time += distance / (current_speed + 1)  # Simplified time calculation
        return fuel + time  # Weighted sum

    # Initial guess (straight line between start and end)
    initial_route = [start, end]
    result = minimize(objective_function, initial_route, method='SLSQP')
    return result.x