def simulate_voyage(route, environment, ship):
    fuel_used = 0
    time_taken = 0
    for i in range(len(route) - 1):
        lat1, lon1 = route[i]
        lat2, lon2 = route[i + 1]
        distance = calculate_distance(lat1, lon1, lat2, lon2)
        current_speed = environment[(lat1, lon1)]['current_speed']
        wind_speed = environment[(lat1, lon1)]['wind_speed']
        fuel_used += ship.calculate_fuel_consumption(distance, current_speed, wind_speed)
        time_taken += distance / (current_speed + 1)
    return fuel_used, time_taken