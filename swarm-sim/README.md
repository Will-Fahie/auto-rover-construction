# Swarm Robotics Construction Simulation

A Python-based agent-based simulation of autonomous rovers building structures through decentralized coordination. Built with [Mesa](https://mesa.readthedocs.io/).

## Overview

This simulation models a swarm of autonomous rovers that construct a user-defined structure on a 100x100 grid by excavating regolith from sources and depositing it cell by cell. The rovers operate without centralized control, making purely local decisions based on configurable task allocation heuristics.

## Features

- **Decentralized Control**: No central coordinator - rovers make autonomous decisions
- **Multiple Heuristics**: 5 different task allocation strategies to compare performance
- **Dynamic Pathfinding**: A* pathfinding with real-time replanning when obstacles appear
- **Resource Management**: Source allocation with capacity limits (max 2 rovers per source)
- **Conflict Prevention**: Cell claiming system prevents rover collisions
- **Comprehensive Metrics**: Track completion time, trapped cells, recovery events, and more

## Installation

1. Clone or download this repository
2. Install dependencies:

```bash
cd swarm-sim
pip install -r requirements.txt
```

## Project Structure

```
swarm-sim/
├── simulation/
│   ├── __init__.py
│   ├── model.py          # Core model, pathfinding, heuristics
│   ├── agents.py         # RoverAgent state machine
│   └── metrics.py        # Performance metrics tracking
├── api/
│   ├── __init__.py
│   ├── main.py           # FastAPI application
│   ├── schemas.py        # Pydantic request/response models
│   └── README.md         # Full API documentation
├── frontend/
│   ├── index.html        # Web visualization (standalone)
│   ├── index2.html       # Web visualization (modular)
│   ├── app.js            # Frontend application logic
│   ├── styles.css        # Styling
│   └── README.md         # Frontend documentation
├── example.py            # Simulation examples
├── api_example.py        # API client examples
├── requirements.txt
├── README.md
├── QUICKSTART.md
└── API_QUICKSTART.md
```

## Quick Start

### Option 1: Direct Python Usage

### Basic Usage

```python
from simulation.model import ConstructionModel, TaskAllocationHeuristic

# Define structure to build (set of (x, y) coordinates)
structure = {(45, 45), (45, 46), (45, 47), (46, 45), (46, 47), (47, 45), (47, 46), (47, 47)}

# Create model with 5 rovers using H1 (nearest) heuristic
model = ConstructionModel(
    n_rovers=5,
    heuristic=TaskAllocationHeuristic.H1_NEAREST,
    structure_blueprint=structure,
    grid_size=100,
    n_sources=3,
    random_seed=42
)

# Run simulation until completion or timeout
max_ticks = 5000
while not model.is_structure_complete() and model.tick_count < max_ticks:
    state = model.step()

    # Optional: print progress
    if model.tick_count % 100 == 0:
        print(f"Tick {state['tick']}: {state['completed']}/{state['total_targets']} cells completed")

# Get final metrics
metrics = model.metrics.get_final_metrics()
print(f"Completion time: {metrics['completion_time']} ticks")
print(f"Structure completed: {metrics['structure_completed']}")
print(f"Trapped cells: {metrics['trapped_cell_count']}")
print(f"Recovery events: {metrics['recovery_events']}")
```

### Complete Example with All Heuristics

```python
from simulation.model import ConstructionModel, TaskAllocationHeuristic

# Define a 5x5 square structure
structure = {(x, y) for x in range(40, 45) for y in range(40, 45)}

heuristics = [
    TaskAllocationHeuristic.H1_NEAREST,
    TaskAllocationHeuristic.H2_DISTANCE_OPTIMIZED,
    TaskAllocationHeuristic.H3_LEAST_CONTESTED,
    TaskAllocationHeuristic.H4_COMPLETION_GRADIENT,
    TaskAllocationHeuristic.H5_RANDOM
]

results = {}

for heuristic in heuristics:
    print(f"\nRunning {heuristic.value}...")

    model = ConstructionModel(
        n_rovers=10,
        heuristic=heuristic,
        structure_blueprint=structure.copy(),
        random_seed=42
    )

    # Run simulation
    max_ticks = 10000
    while not model.is_structure_complete() and model.tick_count < max_ticks:
        model.step()

    # Store results
    metrics = model.metrics.get_final_metrics()
    results[heuristic.value] = metrics

    print(f"  Completed: {metrics['structure_completed']}")
    print(f"  Time: {metrics['completion_time']} ticks")
    print(f"  Trapped: {metrics['trapped_cell_count']} cells")
    print(f"  Recoveries: {metrics['recovery_events']}")

# Compare results
print("\n" + "="*60)
print("COMPARISON")
print("="*60)
for heuristic_name, metrics in results.items():
    print(f"{heuristic_name:20} | Time: {metrics['completion_time']:5} | "
          f"Trapped: {metrics['trapped_cell_count']:3} | "
          f"Recoveries: {metrics['recovery_events']:4}")
```

### Option 2: REST API

Control simulations remotely via HTTP API:

```bash
# Start API server
uvicorn api.main:app --reload

# Visit interactive docs at http://localhost:8000/docs
```

#### Create and Run Simulation via API

```python
import requests

BASE_URL = "http://localhost:8000"

# Create simulation
response = requests.post(f"{BASE_URL}/simulations", json={
    "n_rovers": 5,
    "heuristic": "nearest",
    "structure": [[45, 45], [45, 46], [46, 45], [46, 46]],
    "random_seed": 42
})
sim_id = response.json()["id"]

# Run to completion
response = requests.post(f"{BASE_URL}/simulations/{sim_id}/run",
                        json={"max_ticks": 5000})
result = response.json()

# Get metrics
metrics = requests.get(f"{BASE_URL}/simulations/{sim_id}/metrics").json()
print(f"Completed in {metrics['completion_time']} ticks")
```

**Quick Links:**
- 📖 [API Quick Start](API_QUICKSTART.md)
- 📚 [Full API Documentation](api/README.md)
- 🐍 [Python Client Examples](api_example.py)
- 🌐 [Interactive Docs](http://localhost:8000/docs) (when server is running)

### Option 3: Web Visualization

Use the interactive web interface for real-time visualization:

```bash
# 1. Start API server
uvicorn api.main:app --reload

# 2. Open frontend in browser
open frontend/index.html
# Or use a local server for the modular version:
# python3 -m http.server 8080 -d frontend
```

**Features:**
- 🎨 Real-time grid visualization with color-coded cells
- 🤖 Live rover tracking with state indicators
- 📊 Real-time metrics dashboard
- 🎮 Interactive controls (step, run, pause)
- 🖌️ Custom structure painting on grid
- 📈 Multiple heuristic comparison

**Screenshots & Guide:**
- 📖 [Frontend Documentation](frontend/README.md)
- 🎯 Visual interface at http://localhost:8080/index.html

![Grid shows rovers (red dots) building structure (brown cells) from sources (gold)]

## Task Allocation Heuristics

The simulation supports 5 different task allocation strategies:

### H1: Nearest (`H1_NEAREST`)
- Selects the nearest unclaimed, unfinished, reachable cell
- Simple and intuitive, good baseline performance
- May cause congestion in popular areas

### H2: Distance Optimized (`H2_DISTANCE_OPTIMIZED`)
- Scores cells by: `distance_to_cell + distance_from_cell_to_nearest_source`
- Minimizes total travel distance (to cell + return trip to source)
- Often more efficient than H1 for scattered structures

### H3: Least Contested (`H3_LEAST_CONTESTED`)
- Picks cell with fewest rovers/claims in radius-3 neighborhood
- Reduces congestion by spreading rovers out
- Good for avoiding deadlocks in dense structures

### H4: Completion Gradient (`H4_COMPLETION_GRADIENT`)
- Divides grid into 4 quadrants, picks nearest cell in least-complete quadrant
- Balances progress across structure
- Prevents premature sintering that could trap cells

### H5: Random (`H5_RANDOM`)
- Random selection from eligible cells
- Baseline for comparison
- Surprisingly effective in some scenarios

## Rover Behavior

Rovers operate as finite state machines with 6 states:

1. **IDLE**: Request task, claim cell, find source
2. **TRAVELLING_TO_SOURCE**: Navigate to regolith source
3. **EXCAVATING**: Extract regolith (3 ticks)
4. **TRAVELLING_TO_SITE**: Navigate to construction site with load
5. **DEPOSITING**: Place and sinter regolith (1 tick)
6. **WAITING**: Wait for source availability if all sources at capacity

Rovers handle:
- **Dynamic replanning**: Recalculate path when obstacles appear
- **Stuck detection**: Abandon task if blocked for 5+ ticks
- **Source allocation**: Respect max 2 rovers per source
- **Cell claiming**: Prevent conflicts by marking targets as claimed

## Metrics

The simulation tracks:

- **Completion Time**: Ticks to complete structure (or None if incomplete)
- **Trapped Cell Count**: Cells that became permanently unreachable
- **Recovery Events**: Number of replans/abandons (indicates coordination difficulty)
- **Structure Completion**: Boolean - did all cells complete?
- **Completion Rate**: Percentage of cells completed

Access metrics:

```python
# During simulation
state = model.step()
print(f"Progress: {state['completed']}/{state['total_targets']}")

# After simulation
metrics = model.metrics.get_final_metrics()
print(metrics)

# Print formatted summary
model.metrics.print_summary()
```

## Configuration Options

### Model Parameters

```python
ConstructionModel(
    n_rovers=10,                          # Number of rovers to deploy
    heuristic=TaskAllocationHeuristic.H1_NEAREST,  # Task allocation strategy
    structure_blueprint={(x,y), ...},     # Set of cell positions to build
    grid_size=100,                        # Grid dimensions (default 100x100)
    n_sources=5,                          # Number of regolith sources (if auto-generating)
    source_positions=[(x,y), ...],        # Explicit source positions (or None)
    rover_station=(50, 50),               # Rover deployment position
    random_seed=42                        # Random seed for reproducibility
)
```

### Creating Structure Blueprints

```python
# Simple square
structure = {(x, y) for x in range(40, 50) for y in range(40, 50)}

# Line
structure = {(50, y) for y in range(30, 70)}

# Hollow square
structure = {(x, y) for x in range(40, 50) for y in range(40, 50)
             if x in [40, 49] or y in [40, 49]}

# Random scattered cells
import random
structure = {(random.randint(20, 80), random.randint(20, 80)) for _ in range(50)}

# Load from file
# structure = load_structure_from_file("structure.json")
```

## Performance Considerations

- **Grid Size**: 100x100 default, but can be adjusted
- **Pathfinding**: A* is efficient but can be slow for many rovers
- **Tick Rate**: ~100-500 ticks/second depending on complexity
- **Trapped Cell Checks**: Performed every 50 ticks (configurable in model.py)

## Limitations

- **No diagonal movement**: Rovers move in 4 cardinal directions only
- **No collision during movement**: Rovers wait if target cell occupied
- **Source capacity**: Fixed at 2 rovers per source
- **Excavation/deposit times**: Fixed at 3 and 1 ticks respectively
- **No rover failures**: Rovers are immortal (no breakdowns)

## Future Enhancements

- API layer (FastAPI) for remote simulation control
- Web-based visualization frontend
- Real-time animation of rover movements
- Configurable rover parameters (speed, capacity, excavation time)
- Additional heuristics (reinforcement learning, genetic algorithms)
- Obstacle handling (pre-existing structures, terrain features)

## Architecture

### Key Classes

- **ConstructionModel**: Main simulation model, manages grid and coordination
- **RoverAgent**: Individual rover with state machine and behavior
- **AStarPathfinder**: Dynamic pathfinding with obstacle avoidance
- **MetricsCollector**: Performance tracking and analysis

### Design Principles

- **Decentralization**: No global coordinator, rovers make local decisions
- **Modularity**: Heuristics are swappable, easy to add new strategies
- **Robustness**: Handles deadlocks, trapped cells, and stuck rovers
- **Extensibility**: Easy to add new rover behaviors or grid features

## Troubleshooting

### Simulation never completes
- Check if cells are trapped (premature sintering blocks access)
- Increase rovers or sources
- Try different heuristics (H4 helps with trapped cells)

### High recovery events
- Indicates coordination difficulty
- Try H3 (least contested) to reduce congestion
- Increase sources or decrease rovers

### Poor performance
- Reduce grid size or number of rovers
- Disable tick history collection if not needed
- Use simpler heuristics (H1, H5)

## License

MIT License - see LICENSE file for details

## Citation

If you use this simulation in research, please cite:

```
Swarm Robotics Construction Simulation
https://github.com/yourusername/swarm-sim
```

## Contact

For questions or issues, please open an issue on GitHub.
