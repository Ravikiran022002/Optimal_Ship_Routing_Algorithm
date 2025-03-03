class Ship:
    def __init__(self, length, weight, fuel_rate):
        self.length = length
        self.weight = weight
        self.fuel_rate = fuel_rate

    def calculate_fuel_consumption(self, distance, current_speed, wind_speed):
        # Simplified fuel consumption model
        return distance * self.fuel_rate * (1 + 0.1 * current_speed + 0.05 * wind_speed)