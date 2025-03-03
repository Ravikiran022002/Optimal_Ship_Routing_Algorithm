import requests
from pathlib import Path


def download_incois_data():
    # Example URL (replace with actual INCOIS API endpoint)
    url = "https://incois.gov.in/portal/osf/osf.jsp"
    response = requests.get(url)

    # Save raw data
    raw_data_path = Path("data/raw/incois_currents.csv")
    raw_data_path.parent.mkdir(parents=True, exist_ok=True)
    raw_data_path.write_text(response.text)
    print(f"Data downloaded and saved to {raw_data_path}")


if __name__ == "__main__":
    download_incois_data()