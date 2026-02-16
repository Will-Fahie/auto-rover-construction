# Swarm Robotics Frontend Visualization

Interactive web-based visualization for the swarm robotics construction simulation.

## Quick Start

### 1. Start the API Server

First, make sure the API server is running:

```bash
cd swarm-sim
source venv/bin/activate
uvicorn api.main:app --reload
```

### 2. Open the Frontend

**Option A: Simple (with index.html)**
```bash
# Open the file directly in your browser
open frontend/index.html
# Or on Linux: xdg-open frontend/index.html
# Or on Windows: start frontend/index.html
```

**Option B: Better (with index2.html + separate files)**
You'll need a local web server due to CORS restrictions with separate JS/CSS files:

```bash
# Using Python's built-in server
cd frontend
python3 -m http.server 8080

# Then open: http://localhost:8080/index2.html
```

Or use any other local server:
```bash
# Using Node.js http-server
npx http-server frontend -p 8080

# Using PHP
php -S localhost:8080 -t frontend
```

### 3. Create a Simulation

1. Configure parameters in the left panel:
   - Number of rovers (1-20)
   - Heuristic algorithm
   - Structure pattern or paint custom
   - Number of regolith sources
   - Grid size
   - Optional: random seed

2. Click **"Create Simulation"**

3. Use control buttons to run the simulation:
   - **Step (10)** - Advance 10 ticks
   - **Run** - Auto-run continuously
   - **Step (50)** - Advance 50 ticks
   - **Delete** - Remove simulation

## Features

### Grid Visualization

The main canvas shows the complete simulation state:

- **Gray cells** - Open terrain
- **Gold cells** - Regolith sources
- **Blue cell** - Rover station
- **Light gray cells** - Unfinished structure
- **Pink cells** - Claimed by rovers
- **Brown cells** - Completed (sintered)
- **Red cells** - Trapped (unreachable)
- **Red dots** - Rovers (with ID numbers)
- **Light red lines** - Rover target paths

### Real-time Metrics

Monitor simulation progress:
- **Tick** - Current simulation tick
- **Completed** - Cells finished vs total
- **Active Rovers** - Rovers currently working
- **Waiting** - Rovers waiting for sources
- **Trapped** - Unreachable cells
- **Recoveries** - Task abandonment events

### Rover List

See detailed status of each rover:
- Current state (IDLE, TRAVELLING, EXCAVATING, etc.)
- Position on grid
- Cargo status
- Target destination

### Custom Structures

1. Select "Custom" from structure pattern dropdown
2. Click cells on the grid to paint your structure
3. Click again to remove cells
4. Click "Create Simulation" when ready

## Structure Patterns

Built-in patterns:
- **Square (5x5)** - 25-cell square in center
- **Small Square (3x3)** - 9-cell square for quick tests
- **Horizontal Line (10 cells)** - Linear structure
- **Hollow Square (7x7)** - Square frame (28 cells)
- **Custom** - Paint your own design

## Heuristics

Test different task allocation strategies:

1. **H1: Nearest** - Pick closest available cell
2. **H2: Distance Optimized** - Minimize total travel distance
3. **H3: Least Contested** - Avoid congested areas
4. **H4: Completion Gradient** - Balance work across quadrants
5. **H5: Random** - Baseline random selection

## Controls

- **Step (10)** - Advance simulation 10 ticks at a time
- **▶ Run / ⏸ Pause** - Auto-run simulation (5 ticks every 200ms)
- **Step (50)** - Quick advance for faster testing
- **Delete** - Remove simulation and reset

## Tips

### Performance
- Smaller grids (20-50) render faster
- Fewer rovers (3-8) are easier to follow
- Use Step buttons for detailed observation
- Use Run button to complete quickly

### Testing Heuristics
- Start with small structures (3x3 or line)
- Use same random seed to compare fairly
- Watch for trapped cells (red)
- Monitor recovery events for efficiency

### Custom Structures
- Paint connected shapes to avoid trapping
- Leave space between station and structure
- Test with few rovers first
- Use hollow shapes for interesting patterns

## Files

- **index.html** - All-in-one version (no server needed)
- **index2.html** - Modular version (requires local server)
- **app.js** - Main application logic
- **styles.css** - Styling and layout
- **README.md** - This file

## Troubleshooting

**"Error: Failed to create simulation"**
- Make sure API server is running on port 8000
- Check browser console for details

**Canvas not updating**
- Check that API returns 200 status codes
- Verify simulation ID is valid
- Try refreshing the page

**CORS errors with index2.html**
- Must use a local web server, not file://
- Use Python's http.server or similar

**Visualization looks wrong**
- Make sure you're using the /grid endpoint
- Check that grid data is being fetched
- Verify cell coordinates are in bounds

## Browser Compatibility

Tested and working on:
- Chrome 90+
- Firefox 88+
- Safari 14+
- Edge 90+

Requires:
- Canvas API support
- Fetch API support
- ES6 JavaScript support

## Development

### Structure

```
frontend/
├── index.html       # All-in-one standalone version
├── index2.html      # Modular HTML (requires server)
├── app.js           # Application logic
├── styles.css       # Styling
└── README.md        # Documentation
```

### Customization

**Change colors:**
Edit the `colors` object in `app.js`:
```javascript
this.colors = {
    open: '#f0f0f0',
    source: '#ffd700',
    station: '#4169e1',
    // ... etc
};
```

**Change update speed:**
Modify auto-run interval in `toggleAutoRun()`:
```javascript
this.autoRunInterval = setInterval(() => this.stepSimulation(5), 200);
                                                             // ^^^ milliseconds
```

**Add new patterns:**
Add to `generateStructure()` method in `app.js`

## API Integration

The frontend uses these API endpoints:
- `POST /simulations` - Create simulation
- `GET /simulations/{id}/state` - Get current state
- `GET /simulations/{id}/grid` - Get grid data
- `POST /simulations/{id}/step` - Advance simulation
- `DELETE /simulations/{id}` - Delete simulation

See `api/README.md` for full API documentation.

## Future Enhancements

Possible improvements:
- WebSocket support for real-time updates
- Animation of rover movement
- Heatmaps of cell visit frequency
- Export simulation replay
- Compare multiple simulations side-by-side
- Performance profiling charts
- Save/load structure designs

## License

MIT License - see main project LICENSE file
