#!/usr/bin/env python3
"""
Example script demonstrating swarm robotics simulation

Runs a simple simulation and compares all 5 heuristics.
"""

from simulation.model import ConstructionModel, TaskAllocationHeuristic


def run_simple_example():
    """Run a single simulation with visualization of progress"""
    print("="*60)
    print("SIMPLE EXAMPLE: 5x5 Square Structure")
    print("="*60)

    # Define a 5x5 square structure
    structure = {(x, y) for x in range(40, 45) for y in range(40, 45)}

    # Create model
    model = ConstructionModel(
        n_rovers=5,
        heuristic=TaskAllocationHeuristic.H1_NEAREST,
        structure_blueprint=structure,
        grid_size=100,
        n_sources=3,
        rover_station=(50, 50),
        random_seed=42
    )

    print(f"Structure size: {len(structure)} cells")
    print(f"Rovers: {model.n_rovers}")
    print(f"Sources: {len(model.source_locations)}")
    print(f"Heuristic: {model.heuristic.value}")
    print("\nRunning simulation...\n")

    # Run simulation
    max_ticks = 5000
    while not model.is_structure_complete() and model.tick_count < max_ticks:
        state = model.step()

        # Print progress every 100 ticks
        if model.tick_count % 100 == 0:
            print(f"Tick {state['tick']:4d}: "
                  f"{state['completed']:2d}/{state['total_targets']:2d} cells | "
                  f"Active: {state['active_rovers']} | "
                  f"Waiting: {state['waiting_rovers']} | "
                  f"Trapped: {state['trapped']}")

    # Print final metrics
    print("\n")
    model.metrics.print_summary()


def compare_heuristics():
    """Compare performance of all 5 heuristics"""
    print("\n" + "="*60)
    print("HEURISTIC COMPARISON")
    print("="*60)

    # Define structure (10x10 square)
    structure = {(x, y) for x in range(40, 50) for y in range(40, 50)}

    heuristics = [
        TaskAllocationHeuristic.H1_NEAREST,
        TaskAllocationHeuristic.H2_DISTANCE_OPTIMIZED,
        TaskAllocationHeuristic.H3_LEAST_CONTESTED,
        TaskAllocationHeuristic.H4_COMPLETION_GRADIENT,
        TaskAllocationHeuristic.H5_RANDOM
    ]

    print(f"Structure: 10x10 square ({len(structure)} cells)")
    print(f"Rovers: 8")
    print(f"Sources: 4")
    print(f"Max ticks: 10000\n")

    results = {}

    for heuristic in heuristics:
        print(f"Running {heuristic.value}...", end=" ", flush=True)

        model = ConstructionModel(
            n_rovers=8,
            heuristic=heuristic,
            structure_blueprint=structure.copy(),
            grid_size=100,
            n_sources=4,
            rover_station=(50, 50),
            random_seed=42
        )

        # Run simulation
        max_ticks = 10000
        while not model.is_structure_complete() and model.tick_count < max_ticks:
            model.step()

        # Store results
        metrics = model.metrics.get_final_metrics()
        results[heuristic.value] = metrics

        status = "✓" if metrics['structure_completed'] else "✗"
        print(f"{status} ({metrics['completion_time'] or 'timeout'} ticks)")

    # Print comparison table
    print("\n" + "-"*80)
    print(f"{'Heuristic':<25} | {'Time':>6} | {'Complete':>8} | {'Trapped':>7} | {'Recoveries':>10}")
    print("-"*80)

    for heuristic_name, metrics in results.items():
        time_str = str(metrics['completion_time']) if metrics['completion_time'] else "N/A"
        complete_str = "Yes" if metrics['structure_completed'] else "No"
        print(f"{heuristic_name:<25} | {time_str:>6} | {complete_str:>8} | "
              f"{metrics['trapped_cell_count']:>7} | {metrics['recovery_events']:>10}")

    print("-"*80)

    # Find best heuristic
    completed = {name: m for name, m in results.items() if m['structure_completed']}
    if completed:
        best = min(completed.items(), key=lambda x: x[1]['completion_time'])
        print(f"\nBest: {best[0]} with {best[1]['completion_time']} ticks")
    else:
        print("\nNo heuristic completed the structure within time limit!")


def main():
    """Run all examples"""
    run_simple_example()
    compare_heuristics()


if __name__ == "__main__":
    main()
