# Design Document: Optimal Ship Routing Simulation

## Overview
This project aims to develop a simulation for optimal ship routing in the Indian Ocean region. The simulation considers fuel efficiency, voyage time, and safety as key parameters.

## Components
1. **Ship Model**: Represents the ship's characteristics (e.g., length, weight, fuel rate).
2. **Environment Model**: Incorporates weather, currents, and wave data from INCOIS.
3. **Routing Algorithm**: Optimizes the route using multi-objective optimization.
4. **Simulation**: Simulates the ship's voyage along the optimal route.
5. **Visualization**: Plots the optimal route on a map.

## Workflow
1. Download data from INCOIS.
2. Preprocess and clean the data.
3. Create the ship and environment models.
4. Optimize the route using the routing algorithm.
5. Simulate the voyage and calculate metrics.
6. Visualize the results.