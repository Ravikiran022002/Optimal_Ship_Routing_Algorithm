import pandas as pd


def create_environment(data_path):
    # Load processed data
    data = pd.read_csv(data_path)

    # Create environment dictionary
    environment = {}
    for _, row in data.iterrows():
        environment[(row['lat'], row['lon'])] = {
            'current_speed': row['current_speed'],
            'wave_height': row['wave_height'],
            'wind_speed': row['wind_speed']
        }
    return environment