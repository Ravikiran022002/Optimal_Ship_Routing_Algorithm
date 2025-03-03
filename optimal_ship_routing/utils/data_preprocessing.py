import pandas as pd
from pathlib import Path


def preprocess_data(raw_data_path, processed_data_path):
    # Load raw data
    data = pd.read_csv(raw_data_path)

    # Clean and preprocess data
    data.dropna(inplace=True)  # Remove missing values
    data['current_speed'] = (data['u_component'] ** 2 + data['v_component'] ** 2) ** 0.5  # Calculate current speed

    # Save processed data
    Path(processed_data_path).parent.mkdir(parents=True, exist_ok=True)
    data.to_csv(processed_data_path, index=False)
    return data