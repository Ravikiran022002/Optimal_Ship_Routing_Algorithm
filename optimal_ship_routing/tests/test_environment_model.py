import pandas as pd
from models.environment_model import create_environment


def test_create_environment():
    # Create sample data
    data = pd.DataFrame({
        'lat': [12.9716, 13.0827],
        'lon': [77.5946, 80.2707],
        'current_speed': [1.5, 2.0],
        'wave_height': [2.0, 3.0],
        'wind_speed': [5.0, 6.0]
    })
    data.to_csv("data/processed/test_environment_data.csv", index=False)

    # Test environment creation
    environment = create_environment("data/processed/test_environment_data.csv")
    assert (12.9716, 77.5946) in environment
    assert environment[(12.9716, 77.5946)]['current_speed'] == 1.5