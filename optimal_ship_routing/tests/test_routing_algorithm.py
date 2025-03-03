from algorithms.optimization import optimize_route
from models.ship_model import Ship

def test_optimize_route():
    # Define environment (simplified)
    environment = {
        (12.9716, 77.5946): {'current_speed': 1.5, 'wave_height': 2.0, 'wind_speed': 5.0},
        (13.0827, 80.2707): {'current_speed': 2.0, 'wave_height': 3.0, 'wind_speed': 6.0}
    }

    # Define ship
    ship = Ship(length=200, weight=50000, fuel_rate=0.1)

    # Test route optimization
    start = (12.9716, 77.5946)
    end = (13.0827, 80.2707)
    route = optimize_route(start, end, environment, ship)
    assert len(route) > 0
