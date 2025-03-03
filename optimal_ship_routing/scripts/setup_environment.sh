#!/bin/bash

# Create virtual environment
python3 -m venv venv

# Activate virtual environment
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
pip install -r requirements_dev.txt

# Create data directories
mkdir -p data/raw data/processed data/outputs

echo "Setup complete. Activate the virtual environment using 'source venv/bin/activate'."