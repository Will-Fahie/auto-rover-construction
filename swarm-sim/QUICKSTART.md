# Quick Start Guide

## Installation

1. Navigate to the swarm-sim directory:
```bash
cd swarm-sim
```

2. Create and activate virtual environment:
```bash
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

## Running Your First Simulation

### Option 1: Run the Example Script

```bash
python example.py
```

This will run both a simple example and compare all 5 heuristics.

### Option 2: Write Your Own

```python
from simulation.model import ConstructionModel, TaskAllocationHeuristic

# Define a structure (4 cells in a 2x2 square)
structure = {(48, 48), (48, 49), (49, 48), (49, 49)}

# Create the model
model = ConstructionModel(
    n_rovers=3,
    heuristic=TaskAllocationHeuristic.H1_NEAREST,
    structure_blueprint=structure,
    grid_size=100,
    n_sources=2,
    random_seed=42
)

# Run until complete
while not model.is_structure_complete() and model.tick_count < 1000:
    state = model.step()

    if model.tick_count % 50 == 0:
        print(f"Tick {state['tick']}: {state['completed']}/{state['total_targets']} cells")

# View results
model.metrics.print_summary()
```

## Available Heuristics

- `H1_NEAREST` - Nearest unclaimed cell
- `H2_DISTANCE_OPTIMIZED` - Minimize total travel distance
- `H3_LEAST_CONTESTED` - Avoid congested areas
- `H4_COMPLETION_GRADIENT` - Balance completion across quadrants
- `H5_RANDOM` - Random selection (baseline)

## Project Structure

```
swarm-sim/
├── simulation/
│   ├── model.py      # Core simulation model, pathfinding, heuristics
│   ├── agents.py     # RoverAgent with state machine
│   ├── metrics.py    # Performance metrics tracking
│   └── __init__.py
├── example.py        # Example script demonstrating usage
├── requirements.txt  # Python dependencies
├── README.md         # Full documentation
└── QUICKSTART.md     # This file
```

## What's Next?

- Read [README.md](README.md) for comprehensive documentation
- Experiment with different heuristics and parameters
- Try different structure blueprints
- Implement the API layer (FastAPI) for remote control
- Build a web-based visualization frontend

## Tested Example Output

```
============================================================
SWARM ROBOTICS SIMULATION - DEMO
============================================================

Structure: 2x2 square (4 cells)
Rovers: 3
Sources: 2
Heuristic: H1 (Nearest)

Running simulation...

Tick  25: 0/4 cells completed
Tick  50: 0/4 cells completed
Tick  75: 0/4 cells completed
Tick 100: 0/4 cells completed
Tick 125: 1/4 cells completed
Tick 150: 2/4 cells completed
Tick 175: 2/4 cells completed
Tick 200: 2/4 cells completed
Tick 225: 2/4 cells completed
Tick 238: 4/4 cells completed

============================================================
SIMULATION METRICS SUMMARY
============================================================
Structure Completed: True
Completion Rate: 100.0%
Completed Cells: 4/4
Completion Time: 237 ticks
Total Ticks Run: 238
Trapped Cells: 0
Recovery Events: 2
============================================================
```

## Troubleshooting

**Issue**: Import errors
- **Solution**: Make sure virtual environment is activated and dependencies are installed

**Issue**: Mesa version conflicts
- **Solution**: The project requires Mesa 2.x (not 3.x). Run: `pip install 'mesa>=2.0.0,<3.0.0'`

**Issue**: Simulation runs slow
- **Solution**: Reduce grid size, number of rovers, or structure size for testing

## Performance Tips

- Start with small structures (< 25 cells) for testing
- Use 3-10 rovers for most scenarios
- H1 and H5 are fastest heuristics
- H3 and H4 are slower but may perform better on complex structures
