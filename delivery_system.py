import math
import sys
import random
import os
from json_parser import parse_json
from visualizer import RouteVisualizer

class Location:
    def __init__(self, x, y):
        self.x = float(x)
        self.y = float(y)

    def distance_to(self, other):
        return math.sqrt((self.x - other.x)**2 + (self.y - other.y)**2)

    def to_list(self):
        return [self.x, self.y]

    def __repr__(self):
        return f"[{self.x:.2f}, {self.y:.2f}]"

class Warehouse:
    def __init__(self, id_str, location):
        self.id = id_str
        self.location = location

    def __repr__(self):
        return f"Warehouse({self.id}, {self.location})"

class Package:
    def __init__(self, id_str, warehouse_id, destination):
        self.id = id_str
        self.warehouse_id = warehouse_id
        self.destination = destination

    def __repr__(self):
        return f"Package({self.id}, Wh: {self.warehouse_id}, Dest: {self.destination})"

class Agent:
    def __init__(self, id_str, location, speed=50.0):
        self.id = id_str
        self.initial_location = location
        self.current_location = location
        self.packages_delivered = []
        self.total_distance = 0.0
        self.total_time = 0.0 # in hours
        self.route_history = [location.to_list()] # List of [x, y] coordinates visited
        self.speed = speed # speed in units per hour
        self.active = True

    def travel_to(self, target_location, delay_factor=1.0):
        dist = self.current_location.distance_to(target_location)
        self.total_distance += dist
        
        # Calculate travel time with speed and traffic delay factor
        travel_time = (dist / self.speed) * delay_factor
        self.total_time += travel_time
        
        # Update current location and route history
        self.current_location = target_location
        self.route_history.append(target_location.to_list())
        return dist, travel_time

    def reset(self):
        self.current_location = self.initial_location
        self.packages_delivered = []
        self.total_distance = 0.0
        self.total_time = 0.0
        self.route_history = [self.initial_location.to_list()]

    def get_efficiency(self):
        if not self.packages_delivered:
            return 0.0
        return self.total_distance / len(self.packages_delivered)

    def __repr__(self):
        return f"Agent({self.id}, Dist: {self.total_distance:.2f}, Delivered: {len(self.packages_delivered)})"

class LogisticsSimulator:
    def __init__(self):
        self.warehouses = {}
        self.agents = {}
        self.packages = []
        self.raw_data = None

    def load_data(self, filepath):
        """Loads and parses JSON data, normalizing different formats."""
        if not os.path.exists(filepath):
            raise FileNotFoundError(f"File not found: {filepath}")
            
        with open(filepath, 'r') as f:
            content = f.read()

        try:
            self.raw_data = parse_json(content)
        except Exception as e:
            raise ValueError(f"Failed to parse JSON file: {e}")

        self.normalize_data(self.raw_data)

    def normalize_data(self, data):
        """Normalizes input layouts into standard dataclasses."""
        self.warehouses = {}
        self.agents = {}
        self.packages = []

        # 1. Parse warehouses
        wh_data = data.get("warehouses", {})
        if isinstance(wh_data, list):
            for item in wh_data:
                wh_id = item.get("id")
                loc = item.get("location")
                self.warehouses[wh_id] = Warehouse(wh_id, Location(loc[0], loc[1]))
        elif isinstance(wh_data, dict):
            for wh_id, loc in wh_data.items():
                self.warehouses[wh_id] = Warehouse(wh_id, Location(loc[0], loc[1]))

        # 2. Parse agents
        ag_data = data.get("agents", {})
        if isinstance(ag_data, list):
            for item in ag_data:
                ag_id = item.get("id")
                loc = item.get("location")
                self.agents[ag_id] = Agent(ag_id, Location(loc[0], loc[1]))
        elif isinstance(ag_data, dict):
            for ag_id, loc in ag_data.items():
                self.agents[ag_id] = Agent(ag_id, Location(loc[0], loc[1]))

        # 3. Parse packages
        pkg_list = data.get("packages", [])
        for item in pkg_list:
            pkg_id = item.get("id")
            # Handle 'warehouse_id' vs 'warehouse'
            wh_id = item.get("warehouse_id") or item.get("warehouse")
            dest = item.get("destination")
            self.packages.append(Package(pkg_id, wh_id, Location(dest[0], dest[1])))

    def run_simulation(self, mode="static", enable_delays=False, new_agent_event=None):
        """
        Runs the simulation.
        Modes:
          - 'static': Packages are assigned to agents based on static starting positions.
                      Each agent routes their deliveries sequentially (Chain routing).
          - 'dynamic': Packages are processed one-by-one. Each package is assigned to the
                       currently closest agent. The agent immediately retrieves and delivers
                       the package, dynamically updating its location.
        """
        # Reset agents
        for agent in self.agents.values():
            agent.reset()

        if mode == "dynamic":
            return self._run_dynamic_simulation(enable_delays, new_agent_event)
        else:
            return self._run_static_simulation(enable_delays)

    def _run_static_simulation(self, enable_delays):
        # 1. Assign packages to closest agent based on initial positions
        assignments = {ag_id: [] for ag_id in self.agents.keys()}
        
        for pkg in self.packages:
            wh = self.warehouses.get(pkg.warehouse_id)
            if not wh:
                continue
            
            # Find closest agent
            closest_agent = None
            min_dist = float('inf')
            
            for agent in self.agents.values():
                dist = agent.initial_location.distance_to(wh.location)
                if dist < min_dist:
                    min_dist = dist
                    closest_agent = agent
                elif abs(dist - min_dist) < 1e-9:
                    # Tie breaker: lexical sorting of ID
                    if closest_agent is None or agent.id < closest_agent.id:
                        closest_agent = agent
            
            if closest_agent:
                assignments[closest_agent.id].append(pkg)

        # 2. Simulate routes for each agent
        for ag_id, pkgs in assignments.items():
            agent = self.agents[ag_id]
            if not pkgs:
                continue

            # Standard delivery order: in the order they are listed in packages
            for pkg in pkgs:
                wh = self.warehouses[pkg.warehouse_id]
                
                # Check delay factor
                delay = 1.0
                if enable_delays:
                    # Random delay between 1.0 (no delay) and 1.4 (40% delay)
                    delay = random.uniform(1.0, 1.4)
                
                # Travel to warehouse
                agent.travel_to(wh.location, delay)
                
                # Travel to destination
                agent.travel_to(pkg.destination, delay)
                
                agent.packages_delivered.append(pkg.id)

        return self.generate_report()

    def _run_dynamic_simulation(self, enable_delays, new_agent_event):
        # Dynamically assign packages one-by-one
        # We track when the dynamic agent joins (if any)
        mid_day_added = False
        
        for index, pkg in enumerate(self.packages):
            wh = self.warehouses.get(pkg.warehouse_id)
            if not wh:
                continue

            # Trigger mid-day agent entry if schedule matches
            # Let's say the new agent joins after package 2 is delivered, or at a specific simulation index
            if new_agent_event and not mid_day_added:
                trigger_idx = new_agent_event.get("trigger_package_index", 2)
                if index >= trigger_idx:
                    new_ag_id = new_agent_event["id"]
                    new_loc = new_agent_event["location"]
                    self.agents[new_ag_id] = Agent(new_ag_id, Location(new_loc[0], new_loc[1]))
                    mid_day_added = True
                    print(f"\n>>> Event: New Agent {new_ag_id} has joined mid-day at location {new_loc}!")

            # Find closest agent based on current location
            closest_agent = None
            min_dist = float('inf')

            for agent in self.agents.values():
                if not agent.active:
                    continue
                dist = agent.current_location.distance_to(wh.location)
                if dist < min_dist:
                    min_dist = dist
                    closest_agent = agent
                elif abs(dist - min_dist) < 1e-9:
                    if closest_agent is None or agent.id < closest_agent.id:
                        closest_agent = agent

            if closest_agent:
                delay = 1.0
                if enable_delays:
                    delay = random.uniform(1.0, 1.4)
                
                # Travel to warehouse
                closest_agent.travel_to(wh.location, delay)
                # Travel to destination
                closest_agent.travel_to(pkg.destination, delay)
                closest_agent.packages_delivered.append(pkg.id)

        return self.generate_report()

    def generate_report(self):
        report = {}
        best_agent = None
        min_efficiency = float('inf')

        for ag_id, agent in self.agents.items():
            delivered_count = len(agent.packages_delivered)
            eff = agent.get_efficiency()
            
            # Format according to specifications: 2 decimal places
            # If agent didn't deliver any packages, efficiency is 0.00
            report[ag_id] = {
                "packages_delivered": delivered_count,
                "total_distance": round(agent.total_distance, 2),
                "efficiency": round(eff, 2)
            }
            
            # Determine best agent
            # Custom rule: Agent must have delivered at least 1 package to be best_agent.
            if delivered_count > 0 and eff < min_efficiency:
                min_efficiency = eff
                best_agent = ag_id

        report["best_agent"] = best_agent
        return report

    def export_csv(self, filepath):
        """Exports the top performer's detailed delivery logs to CSV."""
        report = self.generate_report()
        best_agent_id = report.get("best_agent")
        if not best_agent_id or best_agent_id not in self.agents:
            print("No valid best agent to export.")
            return

        agent = self.agents[best_agent_id]
        
        import csv
        with open(filepath, mode='w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(["Agent ID", "Step Number", "Position X", "Position Y", "Distance Traveled Segment", "Total Distance To Here"])
            
            # Write route history
            tot = 0.0
            for idx, pos in enumerate(agent.route_history):
                if idx == 0:
                    segment = 0.0
                else:
                    prev = agent.route_history[idx - 1]
                    segment = math.sqrt((pos[0]-prev[0])**2 + (pos[1]-prev[1])**2)
                    tot += segment
                writer.writerow([agent.id, idx, pos[0], pos[1], round(segment, 2), round(tot, 2)])
        print(f"Top performer's detailed logs successfully exported to: {filepath}")

    def render_ascii_map(self):
        wh_coords = {w_id: [w.location.x, w.location.y] for w_id, w in self.warehouses.items()}
        ag_coords = {a_id: [a.initial_location.x, a.initial_location.y] for a_id, a in self.agents.items()}
        pkgs_data = []
        for p in self.packages:
            pkgs_data.append({
                "id": p.id,
                "warehouse": p.warehouse_id,
                "destination": [p.destination.x, p.destination.y]
            })
        
        routes_coords = {a_id: a.route_history for a_id, a in self.agents.items()}
        
        visualizer = RouteVisualizer(wh_coords, ag_coords, pkgs_data, routes_coords)
        return visualizer.render()
