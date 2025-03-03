from models.ship_model import Ship

def test_ship_fuel_consumption():
    ship = Ship(length=200, weight=50000, fuel_rate=0.1)
    assert ship.calculate_fuel_consumption(100, 2, 5) > 0