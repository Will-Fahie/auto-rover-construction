#!/usr/bin/env python3
"""
API Example Client

Demonstrates how to use the Swarm Robotics API to create and control simulations.

Before running:
1. Start the API server: uvicorn api.main:app --reload
2. Install requests: pip install requests
"""

import time
import requests
from typing import Dict, Optional

# API Configuration
BASE_URL = "http://localhost:8000"


class SwarmAPIClient:
    """Client for interacting with Swarm Robotics API"""

    def __init__(self, base_url: str = BASE_URL):
        self.base_url = base_url

    def create_simulation(
        self,
        n_rovers: int,
        heuristic: str,
        structure: list,
        grid_size: int = 100,
        n_sources: int = 3,
        random_seed: Optional[int] = None
    ) -> Dict:
        """Create a new simulation"""
        response = requests.post(
            f"{self.base_url}/simulations",
            json={
                "n_rovers": n_rovers,
                "heuristic": heuristic,
                "structure": structure,
                "grid_size": grid_size,
                "n_sources": n_sources,
                "random_seed": random_seed
            }
        )
        response.raise_for_status()
        return response.json()

    def list_simulations(self) -> list:
        """List all simulations"""
        response = requests.get(f"{self.base_url}/simulations")
        response.raise_for_status()
        return response.json()

    def get_simulation(self, sim_id: str) -> Dict:
        """Get simulation details"""
        response = requests.get(f"{self.base_url}/simulations/{sim_id}")
        response.raise_for_status()
        return response.json()

    def get_state(self, sim_id: str) -> Dict:
        """Get simulation state"""
        response = requests.get(f"{self.base_url}/simulations/{sim_id}/state")
        response.raise_for_status()
        return response.json()

    def get_metrics(self, sim_id: str) -> Dict:
        """Get simulation metrics"""
        response = requests.get(f"{self.base_url}/simulations/{sim_id}/metrics")
        response.raise_for_status()
        return response.json()

    def step(self, sim_id: str, n_steps: int = 1) -> Dict:
        """Step simulation forward"""
        response = requests.post(
            f"{self.base_url}/simulations/{sim_id}/step",
            json={"n_steps": n_steps}
        )
        response.raise_for_status()
        return response.json()

    def run(self, sim_id: str, max_ticks: int = 10000) -> Dict:
        """Run simulation to completion"""
        response = requests.post(
            f"{self.base_url}/simulations/{sim_id}/run",
            json={"max_ticks": max_ticks}
        )
        response.raise_for_status()
        return response.json()

    def delete_simulation(self, sim_id: str) -> Dict:
        """Delete simulation"""
        response = requests.delete(f"{self.base_url}/simulations/{sim_id}")
        response.raise_for_status()
        return response.json()

    def health_check(self) -> Dict:
        """Check API health"""
        response = requests.get(f"{self.base_url}/health")
        response.raise_for_status()
        return response.json()


def example_basic_workflow():
    """Example: Basic simulation workflow"""
    print("="*60)
    print("EXAMPLE 1: Basic Workflow")
    print("="*60)

    client = SwarmAPIClient()

    # Check API health
    health = client.health_check()
    print(f"\n✓ API is healthy")
    print(f"  Active simulations: {health['active_simulations']}")

    # Create simulation
    print("\n1. Creating simulation...")
    structure = [[45, 45], [45, 46], [46, 45], [46, 46]]  # 2x2 square
    sim = client.create_simulation(
        n_rovers=3,
        heuristic="nearest",
        structure=structure,
        random_seed=42
    )
    sim_id = sim["id"]
    print(f"   Created: {sim_id}")
    print(f"   Rovers: {sim['n_rovers']}")
    print(f"   Structure: {sim['total_cells']} cells")

    # Step forward
    print("\n2. Stepping simulation forward...")
    for i in range(5):
        state = client.step(sim_id, n_steps=25)
        print(f"   Tick {state['tick']:3d}: {state['completed']}/{state['total_targets']} cells | "
              f"Active: {state['active_rovers']} | Waiting: {state['waiting_rovers']}")
        time.sleep(0.1)

    # Get current state
    print("\n3. Getting current state...")
    state = client.get_state(sim_id)
    print(f"   Tick: {state['tick']}")
    print(f"   Progress: {state['completed']}/{state['total_targets']}")
    print(f"   Rovers active: {state['active_rovers']}")

    # Run to completion
    print("\n4. Running to completion...")
    result = client.run(sim_id, max_ticks=5000)
    print(f"   Status: {result['status']}")
    print(f"   Completed: {result['is_complete']}")
    print(f"   Final tick: {result['current_tick']}")

    # Get metrics
    print("\n5. Getting metrics...")
    metrics = client.get_metrics(sim_id)
    print(f"   Completion time: {metrics['completion_time']} ticks")
    print(f"   Recovery events: {metrics['recovery_events']}")
    print(f"   Trapped cells: {metrics['trapped_cell_count']}")
    print(f"   Completion rate: {metrics['completion_rate']:.1%}")

    # Cleanup
    print("\n6. Cleaning up...")
    client.delete_simulation(sim_id)
    print("   ✓ Simulation deleted")


def example_compare_heuristics():
    """Example: Compare multiple heuristics"""
    print("\n" + "="*60)
    print("EXAMPLE 2: Compare Heuristics")
    print("="*60)

    client = SwarmAPIClient()

    # Define structure (5x5 square)
    structure = [[x, y] for x in range(45, 50) for y in range(45, 50)]
    print(f"\nStructure: 5x5 square ({len(structure)} cells)")
    print("Rovers: 5")
    print("Sources: 3\n")

    heuristics = ["nearest", "distance_optimized", "least_contested", "completion_gradient", "random"]
    results = {}

    for heuristic in heuristics:
        print(f"Running {heuristic}...", end=" ", flush=True)

        # Create simulation
        sim = client.create_simulation(
            n_rovers=5,
            heuristic=heuristic,
            structure=structure,
            n_sources=3,
            random_seed=42
        )
        sim_id = sim["id"]

        # Run to completion
        result = client.run(sim_id, max_ticks=10000)
        metrics = client.get_metrics(sim_id)

        results[heuristic] = metrics

        status = "✓" if metrics['structure_completed'] else "✗"
        print(f"{status} ({metrics['completion_time'] or 'timeout'} ticks)")

        # Cleanup
        client.delete_simulation(sim_id)

    # Print comparison
    print("\n" + "-"*80)
    print(f"{'Heuristic':<25} | {'Time':>6} | {'Complete':>8} | {'Trapped':>7} | {'Recoveries':>10}")
    print("-"*80)

    for heuristic, metrics in results.items():
        time_str = str(metrics['completion_time']) if metrics['completion_time'] else "N/A"
        complete_str = "Yes" if metrics['structure_completed'] else "No"
        print(f"{heuristic:<25} | {time_str:>6} | {complete_str:>8} | "
              f"{metrics['trapped_cell_count']:>7} | {metrics['recovery_events']:>10}")

    print("-"*80)


def example_monitoring():
    """Example: Monitor simulation in real-time"""
    print("\n" + "="*60)
    print("EXAMPLE 3: Real-time Monitoring")
    print("="*60)

    client = SwarmAPIClient()

    # Create simulation
    structure = [[x, y] for x in range(47, 52) for y in range(47, 52)]  # 5x5
    print(f"\nCreating simulation with {len(structure)} cells...")

    sim = client.create_simulation(
        n_rovers=8,
        heuristic="distance_optimized",
        structure=structure,
        random_seed=42
    )
    sim_id = sim["id"]
    print(f"Simulation ID: {sim_id}\n")

    # Monitor progress
    print("Monitoring progress (Ctrl+C to stop):")
    print("-"*60)

    try:
        while True:
            state = client.get_state(sim_id)

            # Print status
            print(f"Tick {state['tick']:4d}: "
                  f"{state['completed']:2d}/{state['total_targets']:2d} cells | "
                  f"Active: {state['active_rovers']} | "
                  f"Waiting: {state['waiting_rovers']} | "
                  f"Trapped: {state['trapped']} | "
                  f"Recoveries: {state['recovery_events']}")

            # Check if complete
            if state['is_complete']:
                print("\n✓ Structure completed!")
                break

            # Step forward
            client.step(sim_id, n_steps=10)
            time.sleep(0.2)

    except KeyboardInterrupt:
        print("\n\nMonitoring stopped by user")

    # Show final metrics
    metrics = client.get_metrics(sim_id)
    print("\nFinal Metrics:")
    print(f"  Completion time: {metrics['completion_time']} ticks")
    print(f"  Recovery events: {metrics['recovery_events']}")
    print(f"  Completion rate: {metrics['completion_rate']:.1%}")

    # Cleanup
    client.delete_simulation(sim_id)
    print("\n✓ Simulation deleted")


def main():
    """Run all examples"""
    try:
        # Test API connection
        client = SwarmAPIClient()
        client.health_check()
    except requests.exceptions.ConnectionError:
        print("ERROR: Cannot connect to API server!")
        print("\nPlease start the API server first:")
        print("  cd swarm-sim")
        print("  source venv/bin/activate")
        print("  uvicorn api.main:app --reload")
        return

    # Run examples
    example_basic_workflow()
    example_compare_heuristics()
    example_monitoring()

    print("\n" + "="*60)
    print("All examples completed!")
    print("="*60)


if __name__ == "__main__":
    main()
