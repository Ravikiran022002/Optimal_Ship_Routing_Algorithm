# Optimal Ship Routing System

A sophisticated system for optimizing ship routes considering environmental conditions, fuel efficiency, and safety constraints.

## Features

- **Route Optimization**: Implements both A* and genetic algorithms for finding optimal routes
- **Environmental Integration**: Uses INCOIS data for real-time weather and ocean conditions
- **Safety Constraints**: Considers wave height, wind speed, and current conditions
- **Fuel Efficiency**: Calculates fuel consumption and required reserves
- **Visualization**: Interactive route maps and performance metrics
- **Validation**: Comprehensive validation of routes and weather forecasts

## Installation

1. Clone the repository:
```bash
git clone https://github.com/yourusername/optimal_ship_routing.git
cd optimal_ship_routing
```

2. Create and activate a virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

## Project Structure

```
optimal_ship_routing/
├── algorithms/
│   └── routing_algorithm.py
├── config/
│   └── config.yaml
├── data/
│   ├── raw/
│   └── processed/
├── models/
│   ├── ship_model.py
│   └── environment_model.py
├── simulation/
│   ├── simulate_voyage.py
│   └── validation.py
├── utils/
│   ├── data_preprocessing.py
│   └── logger.py
├── visualization/
│   ├── plot_route.py
│   └── plot_metrics.py
├── main.py
├── requirements.txt
└── README.md
```

## Usage

1. Configure the system by editing `config/config.yaml`

2. Run the optimization:
```bash
python main.py config/config.yaml --start LAT LON --end LAT LON [--time YYYY-MM-DD HH:MM:SS]
```

Example:
```bash
python main.py config/config.yaml --start 12.9716 77.5946 --end 13.0827 80.2707
```

## Configuration

The system is configured through `config/config.yaml`, which includes:

- Ship characteristics (dimensions, performance, safety limits)
- Environmental parameters (data sources, update frequency)
- Routing algorithm settings (method, weights, constraints)
- Simulation parameters (time step, safety margins)
- Visualization preferences

## Components

### Ship Model
- Physical characteristics
- Performance calculations
- Safety constraints
- Fuel consumption modeling

### Environment Model
- Weather and ocean condition integration
- Spatial and temporal interpolation
- Safety validation
- Current vector calculations

### Routing Algorithms
- A* pathfinding
- Genetic algorithm optimization
- Cost function incorporating:
  - Fuel efficiency
  - Safety
  - Time optimization

### Simulation
- Voyage simulation
- Fuel consumption calculation
- ETA estimation
- Safety validation

### Visualization
- Interactive route maps
- Environmental condition overlays
- Performance metrics plotting
- Safety analysis visualization

## Input Data

The system requires environmental data in either CSV or NetCDF format containing:
- Wave height
- Wind speed and direction
- Current speed and direction
- Temporal information

## Output

The system generates:
1. Optimized route as a series of waypoints
2. Total distance, time, and fuel consumption
3. Required fuel reserves
4. Safety validation results
5. Interactive visualizations
6. Performance metrics

## Dependencies

- numpy
- pandas
- xarray
- scipy
- folium
- matplotlib
- geopy
- pyyaml
- requests

## Contributing

1. Fork the repository
2. Create your feature branch
3. Commit your changes
4. Push to the branch
5. Create a new Pull Request

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Acknowledgments

- INCOIS for providing environmental data
- OpenStreetMap for base maps
- Various open-source libraries used in the project
# Optimal_Ship_Routing_Algorithm
