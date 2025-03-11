import logging
import numpy as np
from typing import List, Tuple, Dict, Any
from datetime import datetime
import networkx as nx
from geopy.distance import geodesic
from models.ship_model import Ship
from models.environment_model import Environment
import heapq

class Node:
    """A node in the routing graph."""
    def __init__(self, position: Tuple[float, float], g_cost: float = float('inf'),
                 h_cost: float = 0.0):
        self.position = position
        self.g_cost = g_cost  # Cost from start to current node
        self.h_cost = h_cost  # Heuristic cost from current node to end
        self.parent = None
        
    @property
    def lat(self) -> float:
        """Latitude of the node."""
        return self.position[0]
        
    @property
    def lon(self) -> float:
        """Longitude of the node."""
        return self.position[1]
        
    @property
    def f_cost(self) -> float:
        """Total estimated cost of the path through this node."""
        return self.g_cost + self.h_cost
    
    def __lt__(self, other):
        """Comparison for priority queue."""
        return self.f_cost < other.f_cost

def calculate_cost(start: Tuple[float, float], end: Tuple[float, float],
                  ship: Ship, env: Environment, time: datetime,
                  weights: Dict[str, float]) -> float:
    """Calculate the cost of moving from start to end.
    
    Args:
        start: Start position (lat, lon)
        end: End position (lat, lon)
        ship: Ship instance
        env: Environment instance
        time: Current time
        weights: Dictionary of weights for different cost factors
        
    Returns:
        float: Total weighted cost
    """
    try:
        # Ensure weights dictionary has all required keys
        required_keys = ['distance', 'time', 'fuel', 'safety']
        for key in required_keys:
            if key not in weights:
                logging.warning(f"Missing weight key '{key}' in calculate_cost, using default 0.25")
                weights[key] = 0.25
                
        # Calculate distance cost
        distance = geodesic(start, end).nautical
        distance_cost = distance
        
        # Get environmental conditions
        try:
            conditions = env.get_conditions(start, time)
            
            # Calculate time cost based on effective speed
            effective_speed = ship.calculate_speed(conditions)
            if effective_speed > 0:
                time_cost = distance / effective_speed
            else:
                time_cost = distance / (ship.max_speed * 0.8)  # Fallback to 80% of max speed
                
            # Calculate fuel cost
            fuel_cost = ship.calculate_fuel_consumption(distance, effective_speed)
            
            # Calculate safety cost (higher for unsafe conditions)
            if hasattr(ship, 'check_safety_constraints') and callable(getattr(ship, 'check_safety_constraints')):
                is_safe = ship.check_safety_constraints(conditions)
            elif hasattr(env, 'is_safe_conditions') and callable(getattr(env, 'is_safe_conditions')):
                is_safe = env.is_safe_conditions(conditions)
            else:
                is_safe = True  # Default if no safety check method is available
                
            safety_cost = 1.0 if is_safe else 10.0  # Higher cost for unsafe conditions
                
        except Exception as e:
            logging.debug(f"Error getting conditions for cost calculation: {e}")
            # Use default values if conditions can't be retrieved
            effective_speed = ship.max_speed * 0.8
            time_cost = distance / effective_speed
            
            try:
                fuel_cost = ship.calculate_fuel_consumption(distance, effective_speed)
            except Exception:
                # Fallback if fuel consumption calculation fails
                fuel_consumption_rate = getattr(ship, 'fuel_consumption_rate', 0.1)
                fuel_cost = distance * fuel_consumption_rate
                
            safety_cost = 5.0  # Moderate safety cost when unknown
        
        # Calculate total weighted cost
        total_cost = (
            weights.get('distance', 0.25) * distance_cost +
            weights.get('time', 0.25) * time_cost +
            weights.get('fuel', 0.25) * fuel_cost +
            weights.get('safety', 0.25) * safety_cost
        )
        
        return total_cost
        
    except Exception as e:
        logging.error(f"Error calculating cost: {e}")
        # Return simple distance as fallback
        return geodesic(start, end).nautical

def get_neighbors(node, env, config):
    """Get neighboring nodes for the A* algorithm.
    
    Args:
        node (Node): Current node
        env (Environment): Environment model for getting conditions
        config (dict): Configuration dictionary
        
    Returns:
        list[Node]: List of neighboring nodes
    """
    neighbors = []
    
    try:
        # Get data bounds from environment
        min_lat, max_lat = env.get_bounds()['latitude']
        min_lon, max_lon = env.get_bounds()['longitude']
        
        # Get current position
        lat, lon = node.lat, node.lon
        
        # Define step sizes for lat/lon grid - smaller steps for better resolution
        lat_step = 0.05  # About 5.5 km
        lon_step = 0.05  # Varies with latitude
        
        # Generate neighbors in 8 directions (cardinal + diagonal)
        directions = [
            (-lat_step, 0),           # North
            (-lat_step, lon_step),    # Northeast
            (0, lon_step),            # East
            (lat_step, lon_step),     # Southeast
            (lat_step, 0),            # South
            (lat_step, -lon_step),    # Southwest
            (0, -lon_step),           # West
            (-lat_step, -lon_step)    # Northwest
        ]
        
        for dlat, dlon in directions:
            new_lat = round(lat + dlat, 4)
            new_lon = round(lon + dlon, 4)
            
            # Add margin to bounds to allow routing near edges
            margin = 0.2
            extended_min_lat = min_lat - margin
            extended_max_lat = max_lat + margin
            extended_min_lon = min_lon - margin
            extended_max_lon = max_lon + margin
            
            # Check if new position is within extended bounds
            if (extended_min_lat <= new_lat <= extended_max_lat and 
                extended_min_lon <= new_lon <= extended_max_lon):
                
                # Try to get conditions to see if point is over water
                is_over_water = True
                try:
                    # For now we don't have a land mask, so we'll just check if we can get conditions
                    env.get_conditions((new_lat, new_lon))
                except Exception:
                    # If position is within bounds but we can't get conditions, 
                    # it might be over land or just missing data
                    # For now, we'll still include it if within bounds
                    if (min_lat <= new_lat <= max_lat and 
                        min_lon <= new_lon <= max_lon):
                        logging.debug(f"Could not get conditions at ({new_lat}, {new_lon}), but within bounds")
                    else:
                        logging.debug(f"Position ({new_lat}, {new_lon}) outside bounds")
                        is_over_water = False
                
                if is_over_water:
                    new_node = Node((new_lat, new_lon))
                    neighbors.append(new_node)
            
        return neighbors
        
    except Exception as e:
        logging.warning(f"Error getting neighbors: {e}")
        # Return empty list on error
        return []

def astar_algorithm(start: Tuple[float, float], end: Tuple[float, float],
                   ship: Ship, env: Environment, config: Dict[str, Any]) -> List[Tuple[float, float]]:
    """
    Implement A* pathfinding algorithm for ship routing.
    
    Args:
        start: Start position (lat, lon)
        end: End position (lat, lon)
        ship: Ship instance
        env: Environment instance
        config: Configuration dictionary
        
    Returns:
        List of positions forming the optimal route
    """
    try:
        # Get routing configuration
        routing_config = config.get('routing', {})
        
        # Use default weights if not provided
        # Make sure weight keys match those used in calculate_cost
        weights = routing_config.get('weights', {
            'distance': 0.25,
            'time': 0.25,
            'fuel': 0.25,
            'safety': 0.25
        })
        
        # Ensure weights dictionary has all required keys
        required_keys = ['distance', 'time', 'fuel', 'safety']
        for key in required_keys:
            if key not in weights:
                logging.warning(f"Missing weight key '{key}', adding with default value 0.25")
                weights[key] = 0.25
        
        current_time = datetime.now()
        
        # Create start and end nodes
        start_node = Node(start, 0.0, geodesic(start, end).nautical)
        end_node = Node(end)
        
        # Initialize open and closed sets
        open_set = []
        closed_set = set()
        
        # Add start node to open set
        heapq.heappush(open_set, start_node)
        
        # Main A* loop
        while open_set:
            # Get node with lowest f_cost
            current_node = heapq.heappop(open_set)
            
            # Add current node to closed set
            closed_set.add(current_node.position)
            
            # Check if we've reached the end
            if geodesic(current_node.position, end).nautical < 5.0:  # Within 5 nautical miles
                path = []
                while current_node:
                    path.append(current_node.position)
                    current_node = current_node.parent
                return path[::-1]  # Return reversed path
            
            # Get neighbors
            neighbors = get_neighbors(current_node, env, config)
            
            for neighbor in neighbors:
                # Skip if in closed set
                if neighbor.position in closed_set:
                    continue
                
                # Calculate g_cost
                try:
                    g_cost = current_node.g_cost + calculate_cost(
                        current_node.position, neighbor.position, ship, env, current_time, weights
                    )
                except Exception as e:
                    logging.debug(f"Error calculating cost: {e}")
                    # Fallback to simple distance cost if calculate_cost fails
                    distance = geodesic(current_node.position, neighbor.position).nautical
                    g_cost = current_node.g_cost + distance
                
                # Check if we found a better path
                if g_cost < neighbor.g_cost:
                    neighbor.g_cost = g_cost
                    neighbor.h_cost = geodesic(neighbor.position, end).nautical
                    neighbor.parent = current_node
                    
                    # Add to open set if not already there
                    if neighbor not in open_set:
                        heapq.heappush(open_set, neighbor)
        
        # No path found
        logging.warning("A* algorithm could not find a path, returning direct route")
        return [start, end]
        
    except Exception as e:
        logging.error(f"Error in A* algorithm: {str(e)}")
        return [start, end]  # Return direct route instead of empty list

def genetic_algorithm(start: Tuple[float, float], end: Tuple[float, float],
                     ship: Ship, env: Environment, config: Dict[str, Any]) -> List[Tuple[float, float]]:
    """
    Implement genetic algorithm for ship routing.
    
    Args:
        start: Start position (lat, lon)
        end: End position (lat, lon)
        ship: Ship instance
        env: Environment instance
        config: Configuration dictionary
        
    Returns:
        List of positions forming the optimal route
    """
    try:
        pop_size = config['population_size']
        mutation_rate = config['mutation_rate']
        max_iterations = config['max_iterations']
        weights = config['weights']
        
        # Initialize population
        population = []
        for _ in range(pop_size):
            # Create random route with waypoints
            num_waypoints = np.random.randint(3, 10)
            route = [start]
            
            for _ in range(num_waypoints):
                prev = route[-1]
                # Add random waypoint moving generally toward destination
                new_lat = prev[0] + np.random.normal(
                    (end[0] - prev[0]) / (num_waypoints + 1),
                    config['grid_resolution']
                )
                new_lon = prev[1] + np.random.normal(
                    (end[1] - prev[1]) / (num_waypoints + 1),
                    config['grid_resolution']
                )
                route.append((new_lat, new_lon))
                
            route.append(end)
            population.append(route)
        
        best_route = None
        best_fitness = float('inf')
        
        for iteration in range(max_iterations):
            # Calculate fitness for each route
            fitness_scores = []
            for route in population:
                total_cost = 0
                for i in range(len(route) - 1):
                    total_cost += calculate_cost(
                        route[i],
                        route[i + 1],
                        ship,
                        env,
                        datetime.now(),  # This should come from configuration
                        weights
                    )
                fitness_scores.append(total_cost)
            
            # Update best route
            min_fitness_idx = np.argmin(fitness_scores)
            if fitness_scores[min_fitness_idx] < best_fitness:
                best_fitness = fitness_scores[min_fitness_idx]
                best_route = population[min_fitness_idx]
                logging.debug(f"New best route found at iteration {iteration} with fitness {best_fitness}")
            
            # Selection
            parents = []
            fitness_array = np.array(fitness_scores)
            selection_probs = 1 / (fitness_array - fitness_array.min() + 1e-6)
            selection_probs /= selection_probs.sum()
            
            for _ in range(pop_size):
                parent_idx = np.random.choice(len(population), p=selection_probs)
                parents.append(population[parent_idx])
            
            # Crossover and Mutation
            new_population = []
            for i in range(0, pop_size, 2):
                parent1 = parents[i]
                parent2 = parents[min(i + 1, pop_size - 1)]
                
                # Crossover
                crossover_point = np.random.randint(1, min(len(parent1), len(parent2)))
                child1 = parent1[:crossover_point] + parent2[crossover_point:]
                child2 = parent2[:crossover_point] + parent1[crossover_point:]
                
                # Mutation
                if np.random.random() < mutation_rate:
                    for child in [child1, child2]:
                        mutation_idx = np.random.randint(1, len(child) - 1)
                        child[mutation_idx] = (
                            child[mutation_idx][0] + np.random.normal(0, config['grid_resolution']),
                            child[mutation_idx][1] + np.random.normal(0, config['grid_resolution'])
                        )
                
                new_population.extend([child1, child2])
            
            population = new_population[:pop_size]
        
        return best_route if best_route else population[0]
        
    except Exception as e:
        logging.error(f"Error in genetic algorithm: {str(e)}")
        raise

def optimize_route(start: Tuple[float, float], end: Tuple[float, float],
                  env: Environment, ship: Ship, config: Dict[str, Any]) -> List[Tuple[float, float]]:
    """
    Optimize route using specified algorithm.
    
    Args:
        start: Start position (lat, lon)
        end: End position (lat, lon)
        env: Environment instance
        ship: Ship instance
        config: Configuration dictionary
        
    Returns:
        List of positions forming the optimal route
    """
    try:
        # Get routing config, default to A* algorithm
        routing_config = config.get('routing', {})
        algorithm = routing_config.get('algorithm', 'a_star').lower()
        
        logging.info(f"Using {algorithm} algorithm for route optimization")
        
        if algorithm == 'a_star':
            route = astar_algorithm(start, end, ship, env, config)
        elif algorithm == 'genetic':
            route = genetic_algorithm(start, end, ship, env, config)
        else:
            logging.error(f"Unknown routing algorithm: {algorithm}")
            route = []
            
        if not route:
            logging.warning("No route found, trying direct path")
            # Fallback to direct route if no path found
            route = [start, end]
            
        return route
        
    except Exception as e:
        logging.error(f"Error optimizing route: {str(e)}")
        # Return direct route as fallback
        return [start, end]

def generate_multiple_routes(start, end, env, ship, config, departure_time):
    """
    Generate multiple route options with different priorities.
    
    Args:
        start: Tuple of (latitude, longitude) for start position
        end: Tuple of (latitude, longitude) for end position
        env: Environment instance
        ship: Ship instance
        config: Configuration dictionary
        departure_time: Departure time as datetime
        
    Returns:
        List of dictionaries containing route options with metrics
    """
    try:
        import logging
        routes = []
        logging.info(f"Generating multiple routes from {start} to {end}")
        
        # Make sure we have the routing section in config
        if 'routing' not in config:
            config['routing'] = {}

        # Route 1: Balanced (default weights)
        balanced_config = config.copy()
        if 'weights' not in balanced_config.get('routing', {}):
            if 'routing' not in balanced_config:
                balanced_config['routing'] = {}
            balanced_config['routing']['weights'] = {
                'distance': 0.25,
                'time': 0.25,
                'fuel': 0.25,
                'safety': 0.25
            }
        
        logging.info("Generating balanced route...")
        balanced_route = optimize_route(start, end, env, ship, balanced_config)
        
        if balanced_route and len(balanced_route) > 1:
            metrics = calculate_route_metrics(balanced_route, env, ship, departure_time)
            logging.info(f"Generated balanced route with {len(balanced_route)} waypoints, {metrics['distance']} nm")
            routes.append({
                'name': 'Balanced Route',
                'route': balanced_route,
                'metrics': metrics,
                'color': '#3388ff'  # Blue
            })
        else:
            logging.warning("Failed to generate balanced route")
        
        # Route 2: Safety priority
        safety_config = config.copy()
        if 'routing' not in safety_config:
            safety_config['routing'] = {}
        if 'weights' not in safety_config['routing']:
            safety_config['routing']['weights'] = {}
            
        safety_config['routing']['weights'] = {
            'distance': 0.1,
            'time': 0.1,
            'fuel': 0.2,
            'safety': 0.6
        }
        
        logging.info("Generating safety-prioritized route...")
        safety_route = optimize_route(start, end, env, ship, safety_config)
        
        # Check that route is valid and different from balanced route
        if safety_route and len(safety_route) > 1:
            route_different = True
            if balanced_route:
                # Check similarity to balanced route
                similarity = route_similarity(balanced_route, safety_route)
                route_different = similarity < 0.8  # Less than 80% similar
            
            if route_different:
                metrics = calculate_route_metrics(safety_route, env, ship, departure_time)
                logging.info(f"Generated safety route with {len(safety_route)} waypoints, {metrics['distance']} nm")
                routes.append({
                    'name': 'Safety Priority',
                    'route': safety_route,
                    'metrics': metrics,
                    'color': '#33a02c'  # Green
                })
            else:
                logging.info("Safety route too similar to balanced route, skipping")
        else:
            logging.warning("Failed to generate safety route")
        
        # Route 3: Fuel efficiency priority
        fuel_config = config.copy()
        if 'routing' not in fuel_config:
            fuel_config['routing'] = {}
        if 'weights' not in fuel_config['routing']:
            fuel_config['routing']['weights'] = {}
            
        fuel_config['routing']['weights'] = {
            'distance': 0.1,
            'time': 0.2,
            'fuel': 0.6,
            'safety': 0.1
        }
        
        logging.info("Generating fuel-efficient route...")
        fuel_route = optimize_route(start, end, env, ship, fuel_config)
        
        if fuel_route and len(fuel_route) > 1:
            route_different = True
            
            # Check that it's different enough from existing routes
            for existing_route in [r['route'] for r in routes]:
                similarity = route_similarity(existing_route, fuel_route)
                if similarity > 0.8:  # More than 80% similar
                    route_different = False
                    break
            
            if route_different:
                metrics = calculate_route_metrics(fuel_route, env, ship, departure_time)
                logging.info(f"Generated fuel-efficient route with {len(fuel_route)} waypoints, {metrics['distance']} nm")
                routes.append({
                    'name': 'Fuel Efficient',
                    'route': fuel_route,
                    'metrics': metrics,
                    'color': '#ff7f00'  # Orange
                })
            else:
                logging.info("Fuel route too similar to existing routes, skipping")
        else:
            logging.warning("Failed to generate fuel-efficient route")
        
        # Route 4: Speed priority
        speed_config = config.copy()
        if 'routing' not in speed_config:
            speed_config['routing'] = {}
        if 'weights' not in speed_config['routing']:
            speed_config['routing']['weights'] = {}
            
        speed_config['routing']['weights'] = {
            'distance': 0.2,
            'time': 0.6,
            'fuel': 0.1,
            'safety': 0.1
        }
        
        logging.info("Generating fastest route...")
        speed_route = optimize_route(start, end, env, ship, speed_config)
        
        if speed_route and len(speed_route) > 1:
            route_different = True
            
            # Check that it's different enough from existing routes
            for existing_route in [r['route'] for r in routes]:
                similarity = route_similarity(existing_route, speed_route)
                if similarity > 0.8:  # More than 80% similar
                    route_different = False
                    break
            
            if route_different:
                metrics = calculate_route_metrics(speed_route, env, ship, departure_time)
                logging.info(f"Generated fastest route with {len(speed_route)} waypoints, {metrics['distance']} nm")
                routes.append({
                    'name': 'Fastest Route',
                    'route': speed_route,
                    'metrics': metrics,
                    'color': '#e31a1c'  # Red
                })
            else:
                logging.info("Speed route too similar to existing routes, skipping")
        else:
            logging.warning("Failed to generate fastest route")
        
        # If no routes were found, add a direct route as fallback
        if not routes:
            logging.warning("No routes generated, using direct route as fallback")
            direct_route = [start, end]
            routes.append({
                'name': 'Direct Route',
                'route': direct_route,
                'metrics': calculate_route_metrics(direct_route, env, ship, departure_time),
                'color': '#6a3d9a'  # Purple
            })
        
        logging.info(f"Successfully generated {len(routes)} distinct routes")
        return routes
        
    except Exception as e:
        import traceback
        logging.error(f"Error generating multiple routes: {str(e)}\n{traceback.format_exc()}")
        # Return direct route as fallback
        direct_route = [start, end]
        return [{
            'name': 'Direct Route (Fallback)',
            'route': direct_route,
            'metrics': calculate_route_metrics(direct_route, env, ship, departure_time),
            'color': '#6a3d9a'  # Purple
        }]

def route_similarity(route1, route2):
    """
    Calculate similarity between two routes.
    
    Args:
        route1: List of (latitude, longitude) points
        route2: List of (latitude, longitude) points
        
    Returns:
        float: Similarity score between 0 and 1
    """
    from geopy.distance import geodesic
    import numpy as np
    
    # If either route is empty or just has one point, they're not similar
    if len(route1) <= 1 or len(route2) <= 1:
        return 0.0
    
    # Use the shorter route as the reference
    if len(route1) <= len(route2):
        reference, target = route1, route2
    else:
        reference, target = route2, route1
    
    # Calculate minimum distances from each point in reference to any point in target
    min_distances = []
    for point1 in reference:
        distances = [geodesic(point1, point2).nautical for point2 in target]
        min_distances.append(min(distances))
    
    # Calculate average minimum distance
    avg_min_distance = np.mean(min_distances)
    
    # Calculate similarity score (inverse of distance, normalized)
    max_reasonable_distance = 10.0  # nautical miles
    similarity = max(0.0, 1.0 - (avg_min_distance / max_reasonable_distance))
    
    return similarity

def calculate_route_metrics(route, env, ship, departure_time):
    """
    Calculate metrics for a given route.
    
    Args:
        route: List of (latitude, longitude) points
        env: Environment instance
        ship: Ship instance
        departure_time: Departure time as datetime
        
    Returns:
        Dictionary with route metrics
    """
    try:
        from geopy.distance import geodesic
        import logging
        
        logging.info(f"Calculating metrics for route with {len(route)} waypoints, departure time: {departure_time}")
        
        # Calculate total distance
        total_distance = 0
        for i in range(len(route) - 1):
            total_distance += geodesic(route[i], route[i+1]).nautical
        
        logging.info(f"Total distance: {total_distance} nautical miles")
        
        # Calculate travel time and fuel consumption
        total_time = 0
        total_fuel = 0
        safety_violations = 0
        
        current_time = departure_time
        
        for i in range(len(route) - 1):
            start_point = route[i]
            end_point = route[i+1]
            
            # Get segment distance
            segment_distance = geodesic(start_point, end_point).nautical
            
            # Get environmental conditions
            try:
                conditions = env.get_conditions(start_point, current_time)
                
                # Check if conditions are safe
                is_safe = False
                
                # Try using ship's safety check if available
                if hasattr(ship, 'check_safety_constraints') and callable(getattr(ship, 'check_safety_constraints')):
                    is_safe = ship.check_safety_constraints(conditions)
                # Otherwise use environment's safety check
                elif hasattr(env, 'is_safe_conditions') and callable(getattr(env, 'is_safe_conditions')):
                    is_safe = env.is_safe_conditions(conditions)
                else:
                    is_safe = True  # Default if no safety check method is available
                
                if not is_safe:
                    safety_violations += 1
                
                # Calculate effective speed considering conditions
                effective_speed = ship.calculate_speed(conditions)
                
                # Calculate time for segment (in hours)
                segment_time = segment_distance / effective_speed if effective_speed > 0 else segment_distance / (ship.max_speed * 0.8)
                
                # Calculate fuel consumption for segment
                segment_fuel = ship.calculate_fuel_consumption(segment_distance, effective_speed)
                
                # Update totals
                total_time += segment_time
                total_fuel += segment_fuel
                
                # Update current time for next segment
                from datetime import timedelta
                current_time += timedelta(hours=segment_time)
                
            except Exception as e:
                logging.warning(f"Error calculating metrics for segment {i}: {str(e)}")
                # Use default values if conditions can't be retrieved
                effective_speed = ship.max_speed * 0.8
                segment_time = segment_distance / effective_speed
                
                try:
                    segment_fuel = ship.calculate_fuel_consumption(segment_distance, effective_speed)
                except Exception:
                    # Fallback if fuel consumption calculation fails
                    fuel_consumption_rate = getattr(ship, 'fuel_consumption_rate', 0.1)
                    segment_fuel = segment_distance * fuel_consumption_rate
                
                total_time += segment_time
                total_fuel += segment_fuel
        
        # Calculate safety score (0-100)
        if len(route) > 1:
            safety_score = 100 - (safety_violations / (len(route) - 1)) * 100
        else:
            safety_score = 100
            
        safety_score = max(0, min(100, safety_score))
        
        metrics = {
            'distance': round(total_distance, 2),
            'travel_time': round(total_time, 2),
            'travel_time_days': round(total_time / 24, 2),
            'fuel_consumption': round(total_fuel, 2),
            'safety_score': round(safety_score, 2),
            'safety_violations': safety_violations
        }
        
        logging.info(f"Route metrics calculated: {metrics}")
        
        return metrics
        
    except Exception as e:
        import traceback
        logging.error(f"Error calculating route metrics: {str(e)}\n{traceback.format_exc()}")
        return {
            'distance': 0,
            'travel_time': 0,
            'travel_time_days': 0,
            'fuel_consumption': 0,
            'safety_score': 0,
            'safety_violations': 0
        }