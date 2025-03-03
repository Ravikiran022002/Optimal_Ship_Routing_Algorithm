from models.ship_model import Ship
from models.environment_model import create_environment
from algorithms.routing_algorithm import optimize_route
from simulation.simulate_voyage import simulate_voyage
from simulation.validation import validate_simulation
from visualization.plot_route import plot_route
from visualization.plot_metrics import plot_fuel_vs_time
from utils.data_preprocessing import preprocess_data
from utils.logger import setup_logging
from algorithms.optimization import optimize_route

def main():
    setup_logging()

    # Preprocess data
    raw_data_path = "data/raw/incois_currents.csv"
    processed_data_path = "data/processed/environment_data.csv"
    preprocess_data(raw_data_path, processed_data_path)

    # Create environment
    environment = create_environment(processed_data_path)

    # Define ship
    ship = Ship(length=200, weight=50000, fuel_rate=0.1)

    # Optimize route
    start = (12.9716, 77.5946)  # Example: Bangalore
    end = (13.0827, 80.2707)  # Example: Chennai
    optimal_route = optimize_route(start, end, environment, ship)

    # Simulate voyage
    fuel_used, time_taken = simulate_voyage(optimal_route, environment, ship)
    print(f"Fuel Used: {fuel_used} tons, Time Taken: {time_taken} hours")

    # Validate simulation results
    validate_simulation(fuel_used, time_taken)

    # Visualize route
    plot_route(optimal_route).save("data/outputs/optimal_route.html")

    # Visualize metrics
    plot_fuel_vs_time([fuel_used], [time_taken])


if __name__ == "__main__":
    main()