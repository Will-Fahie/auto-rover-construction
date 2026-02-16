# Swarm Robotics API

FastAPI REST API for creating and controlling swarm robotics simulations remotely.

## Quick Start

### Start the API Server

```bash
cd swarm-sim
source venv/bin/activate
uvicorn api.main:app --reload --host 0.0.0.0 --port 8000
```

The API will be available at:
- **API Base**: http://localhost:8000
- **Interactive Docs**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

## API Endpoints

### Core Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/` | API root |
| GET | `/health` | Health check |
| POST | `/simulations` | Create new simulation |
| GET | `/simulations` | List all simulations |
| GET | `/simulations/{id}` | Get simulation details |
| GET | `/simulations/{id}/state` | Get current state |
| GET | `/simulations/{id}/metrics` | Get metrics |
| POST | `/simulations/{id}/step` | Step simulation forward |
| POST | `/simulations/{id}/run` | Run to completion |
| DELETE | `/simulations/{id}` | Delete simulation |
| DELETE | `/simulations` | Delete all simulations |

## Usage Examples

### 1. Create a Simulation

```bash
curl -X POST "http://localhost:8000/simulations" \
  -H "Content-Type: application/json" \
  -d '{
    "n_rovers": 5,
    "heuristic": "nearest",
    "structure": [[45, 45], [45, 46], [46, 45], [46, 46]],
    "grid_size": 100,
    "n_sources": 3,
    "random_seed": 42
  }'
```

Response:
```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "running",
  "heuristic": "nearest",
  "n_rovers": 5,
  "total_cells": 4,
  "current_tick": 0,
  "completed_cells": 0,
  "created_at": "2026-02-16T12:00:00"
}
```

### 2. Step Simulation Forward

```bash
curl -X POST "http://localhost:8000/simulations/{sim_id}/step" \
  -H "Content-Type: application/json" \
  -d '{"n_steps": 10}'
```

### 3. Get Current State

```bash
curl "http://localhost:8000/simulations/{sim_id}/state"
```

Response:
```json
{
  "tick": 50,
  "completed": 2,
  "total_targets": 4,
  "trapped": 0,
  "active_rovers": 3,
  "waiting_rovers": 0,
  "recovery_events": 1,
  "is_complete": false,
  "rovers": [
    {
      "id": 0,
      "state": "travelling_to_site",
      "position": [47, 48],
      "carrying_load": true,
      "target": [46, 46]
    }
  ]
}
```

### 4. Run to Completion

```bash
curl -X POST "http://localhost:8000/simulations/{sim_id}/run" \
  -H "Content-Type: application/json" \
  -d '{
    "max_ticks": 5000,
    "report_interval": 100
  }'
```

### 5. Get Final Metrics

```bash
curl "http://localhost:8000/simulations/{sim_id}/metrics"
```

Response:
```json
{
  "completion_time": 237,
  "trapped_cell_count": 0,
  "recovery_events": 2,
  "structure_completed": true,
  "completion_rate": 1.0,
  "total_ticks": 237,
  "total_targets": 4,
  "completed_cells": 4
}
```

### 6. Delete Simulation

```bash
curl -X DELETE "http://localhost:8000/simulations/{sim_id}"
```

## Python Client Example

```python
import requests

# API base URL
BASE_URL = "http://localhost:8000"

# 1. Create simulation
response = requests.post(f"{BASE_URL}/simulations", json={
    "n_rovers": 5,
    "heuristic": "nearest",
    "structure": [[45, 45], [45, 46], [46, 45], [46, 46]],
    "random_seed": 42
})
sim = response.json()
sim_id = sim["id"]
print(f"Created simulation: {sim_id}")

# 2. Step forward
response = requests.post(f"{BASE_URL}/simulations/{sim_id}/step", json={
    "n_steps": 50
})
state = response.json()
print(f"Tick {state['tick']}: {state['completed']}/{state['total_targets']} cells")

# 3. Run to completion
response = requests.post(f"{BASE_URL}/simulations/{sim_id}/run", json={
    "max_ticks": 5000
})
result = response.json()
print(f"Completed: {result['is_complete']}")

# 4. Get metrics
response = requests.get(f"{BASE_URL}/simulations/{sim_id}/metrics")
metrics = response.json()
print(f"Completion time: {metrics['completion_time']} ticks")

# 5. Cleanup
requests.delete(f"{BASE_URL}/simulations/{sim_id}")
```

## Heuristics

Available task allocation heuristics:

- **`nearest`** - H1: Nearest unclaimed unfinished reachable cell
- **`distance_optimized`** - H2: Minimize distance to cell + distance from cell to nearest source
- **`least_contested`** - H3: Pick cell with fewest rovers in radius-3 neighborhood
- **`completion_gradient`** - H4: Nearest cell in least-complete quadrant
- **`random`** - H5: Random eligible cell

## Request Schemas

### CreateSimulationRequest

```json
{
  "n_rovers": 5,              // Required: Number of rovers (1-100)
  "heuristic": "nearest",     // Required: Task allocation heuristic
  "structure": [[x, y], ...], // Required: List of cell coordinates (1-1000 cells)
  "grid_size": 100,           // Optional: Grid size (10-200, default 100)
  "n_sources": 3,             // Optional: Number of sources (1-20, default 5)
  "source_positions": null,   // Optional: Explicit source positions
  "rover_station": [50, 50],  // Optional: Station position (default [50, 50])
  "random_seed": 42           // Optional: Random seed for reproducibility
}
```

### StepRequest

```json
{
  "n_steps": 10  // Number of steps to advance (1-1000, default 1)
}
```

### RunRequest

```json
{
  "max_ticks": 10000,      // Maximum ticks before timeout (1-100000, default 10000)
  "report_interval": 100   // Progress reporting interval (default 100)
}
```

## Response Schemas

### SimulationResponse

```json
{
  "id": "uuid",
  "status": "running",        // running | completed | timeout | failed
  "heuristic": "nearest",
  "n_rovers": 5,
  "total_cells": 4,
  "current_tick": 0,
  "completed_cells": 0,
  "created_at": "2026-02-16T12:00:00"
}
```

### SimulationStateResponse

```json
{
  "tick": 50,
  "completed": 2,
  "total_targets": 4,
  "trapped": 0,
  "active_rovers": 3,
  "waiting_rovers": 0,
  "recovery_events": 1,
  "is_complete": false,
  "rovers": [...]
}
```

### MetricsResponse

```json
{
  "completion_time": 237,
  "trapped_cell_count": 0,
  "recovery_events": 2,
  "structure_completed": true,
  "completion_rate": 1.0,
  "total_ticks": 237,
  "total_targets": 4,
  "completed_cells": 4
}
```

## Error Handling

All errors return appropriate HTTP status codes with error details:

```json
{
  "error": "Error message",
  "detail": "Additional details"
}
```

Common status codes:
- `400` - Bad Request (invalid parameters)
- `404` - Not Found (simulation doesn't exist)
- `500` - Internal Server Error (simulation failure)

## CORS

CORS is enabled for all origins by default. For production, configure specific origins in `api/main.py`:

```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],  # Your frontend URL
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

## Development

### Run with auto-reload

```bash
uvicorn api.main:app --reload --port 8000
```

### Run in production

```bash
uvicorn api.main:app --host 0.0.0.0 --port 8000 --workers 4
```

### Environment variables

```bash
export API_HOST=0.0.0.0
export API_PORT=8000
export API_WORKERS=4
```

## Testing

Use the interactive docs at http://localhost:8000/docs to test all endpoints with a user-friendly interface.

## Performance Notes

- Simulations are stored in memory
- Each simulation runs in the same process (single-threaded)
- For production, consider using Redis for storage and Celery for background tasks
- Large structures (>500 cells) may take time to complete

## Next Steps

- Build a web frontend to visualize simulations
- Add WebSocket support for real-time updates
- Implement persistent storage (database)
- Add authentication and rate limiting
- Deploy to production server
