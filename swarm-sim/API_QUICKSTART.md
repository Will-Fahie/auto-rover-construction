# API Quick Start Guide

## Start the API Server

```bash
cd swarm-sim
source venv/bin/activate
uvicorn api.main:app --reload --host 0.0.0.0 --port 8000
```

Server will be running at:
- **API**: http://localhost:8000
- **Interactive Docs**: http://localhost:8000/docs 👈 Try this first!
- **ReDoc**: http://localhost:8000/redoc

## Interactive API Documentation

The easiest way to test the API is through the **interactive documentation**:

1. Open http://localhost:8000/docs in your browser
2. Click on any endpoint to expand it
3. Click "Try it out"
4. Fill in the parameters
5. Click "Execute"
6. See the response!

## Quick Test with cURL

### 1. Create a Simulation

```bash
curl -X POST "http://localhost:8000/simulations" \
  -H "Content-Type: application/json" \
  -d '{
    "n_rovers": 3,
    "heuristic": "nearest",
    "structure": [[48, 48], [48, 49], [49, 48], [49, 49]],
    "random_seed": 42
  }'
```

Save the returned `id` value - you'll need it for subsequent requests!

### 2. Get Simulation State

```bash
# Replace {sim_id} with your simulation ID
curl "http://localhost:8000/simulations/{sim_id}/state"
```

### 3. Step Forward 50 Ticks

```bash
curl -X POST "http://localhost:8000/simulations/{sim_id}/step" \
  -H "Content-Type: application/json" \
  -d '{"n_steps": 50}'
```

### 4. Run to Completion

```bash
curl -X POST "http://localhost:8000/simulations/{sim_id}/run" \
  -H "Content-Type: application/json" \
  -d '{"max_ticks": 5000}'
```

### 5. Get Final Metrics

```bash
curl "http://localhost:8000/simulations/{sim_id}/metrics"
```

### 6. Clean Up

```bash
curl -X DELETE "http://localhost:8000/simulations/{sim_id}"
```

## Python Client Example

```python
import requests

BASE_URL = "http://localhost:8000"

# Create simulation
response = requests.post(f"{BASE_URL}/simulations", json={
    "n_rovers": 3,
    "heuristic": "nearest",
    "structure": [[48, 48], [48, 49], [49, 48], [49, 49]],
    "random_seed": 42
})
sim = response.json()
sim_id = sim["id"]
print(f"Created: {sim_id}")

# Step forward
response = requests.post(f"{BASE_URL}/simulations/{sim_id}/step", json={"n_steps": 50})
state = response.json()
print(f"Tick {state['tick']}: {state['completed']}/{state['total_targets']} cells")

# Run to completion
response = requests.post(f"{BASE_URL}/simulations/{sim_id}/run", json={"max_ticks": 5000})
result = response.json()

# Get metrics
response = requests.get(f"{BASE_URL}/simulations/{sim_id}/metrics")
metrics = response.json()
print(f"Completed in {metrics['completion_time']} ticks")
```

## Run the Example Script

We've included a comprehensive example script:

```bash
# Make sure API server is running first!
python api_example.py
```

This will run 3 examples:
1. Basic workflow (create, step, run, metrics)
2. Compare all 5 heuristics
3. Real-time monitoring

## Available Heuristics

- `nearest` - Pick nearest unclaimed cell
- `distance_optimized` - Minimize total travel distance
- `least_contested` - Avoid congested areas
- `completion_gradient` - Balance completion across quadrants
- `random` - Random selection (baseline)

## Common Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/simulations` | Create new simulation |
| GET | `/simulations` | List all simulations |
| GET | `/simulations/{id}` | Get simulation details |
| GET | `/simulations/{id}/state` | Get current state |
| POST | `/simulations/{id}/step` | Step N ticks |
| POST | `/simulations/{id}/run` | Run to completion |
| GET | `/simulations/{id}/metrics` | Get metrics |
| DELETE | `/simulations/{id}` | Delete simulation |

## Troubleshooting

**Can't connect to API?**
- Make sure the server is running: `uvicorn api.main:app --reload`
- Check that you're using the correct port (default: 8000)

**Import errors?**
- Activate virtual environment: `source venv/bin/activate`
- Install dependencies: `pip install -r requirements.txt`

**CORS errors in browser?**
- CORS is enabled by default for all origins
- Check browser console for specific error messages

## Production Deployment

For production, use multiple workers:

```bash
uvicorn api.main:app --host 0.0.0.0 --port 8000 --workers 4
```

Or use Gunicorn:

```bash
pip install gunicorn
gunicorn api.main:app --workers 4 --worker-class uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000
```

## Next Steps

1. ✅ Test the API with interactive docs at http://localhost:8000/docs
2. ✅ Run `python api_example.py` to see it in action
3. 📝 Read full docs in `api/README.md`
4. 🎨 Build a frontend to visualize simulations
5. 🚀 Deploy to production server

## Full Documentation

See `api/README.md` for complete API documentation including:
- All endpoints with examples
- Request/response schemas
- Error handling
- Python client class
- Production deployment
