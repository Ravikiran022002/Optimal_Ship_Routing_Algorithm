from simulation.simulate_voyage import simulate_voyage
from models.ship_model import Ship


def test_simulate_voyage():
    # Define environment (simplified)
    environment = {
        (12.9716, 77.5946): {'current_speed': 1.5, 'wave_height': 2.0, 'wind_speed': 5.0},
        (13.0827, 80.2707): {'current_speed': 2.0, 'wave_height': 3.0, 'wind_speed': 6.0}
    }

    # Define ship
    ship = Ship(length=200, weight=50000, fuel_rate=0.1)

    # Test simulation
    route = [(12.9716, 77.5946), (13.0827, 80.2707)]
    fuel_used, time_taken = simulate_voyage(route, environment, ship)
    assert fuel_used > 0
    assert time_taken > 0