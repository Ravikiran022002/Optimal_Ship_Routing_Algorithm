import pytest
from models.ship_model import Ship

@pytest.fixture
def sample_ship():
    return Ship(length=200, weight=50000, fuel_rate=0.1)

@pytest.fixture
def sample_environment():
    return {
        (12.9716, 77.5946): {'current_speed': 1.5, 'wave_height': 2.0, 'wind_speed': 5.0},
        (13.0827, 80.2707): {'current_speed': 2.0, 'wave_height': 3.0, 'wind_speed': 6.0}
    }