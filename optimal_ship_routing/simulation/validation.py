import logging

def validate_simulation(fuel_used, time_taken):
    logging.info("Validating simulation results...")
    if fuel_used <= 0 or time_taken <= 0:
        raise ValueError("Invalid simulation results: fuel_used and time_taken must be positive.")
    logging.info("Simulation results are valid.")