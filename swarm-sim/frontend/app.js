// Enhanced Swarm Robotics Visualization
// Separated JavaScript for better organization

class SwarmVisualization {
    constructor() {
        this.API_BASE = 'http://localhost:8000';
        this.currentSimId = null;
        this.autoRunInterval = null;
        this.customStructure = new Set();
        this.canvas = null;
        this.ctx = null;
        this.cellSize = 7;
        this.gridSize = 100;
        this.gridData = null;

        this.colors = {
            open: '#f0f0f0',
            source: '#ffd700',
            station: '#4169e1',
            unfinished: '#ddd',
            sintered: '#8b4513',
            rover: '#ff0000',
            claimed: '#ffb6c1',
            trapped: '#ff6b6b'
        };
    }

    init() {
        this.canvas = document.getElementById('canvas');
        this.ctx = this.canvas.getContext('2d');
        this.canvas.addEventListener('click', (e) => this.handleCanvasClick(e));
        this.updateStructurePreview();
        this.drawGrid();
    }

    // Structure generation
    generateStructure(pattern) {
        const center = Math.floor(this.gridSize / 2);
        const structure = [];

        switch(pattern) {
            case 'square':
                for (let x = center - 2; x <= center + 2; x++) {
                    for (let y = center - 2; y <= center + 2; y++) {
                        structure.push([x, y]);
                    }
                }
                break;
            case 'small-square':
                for (let x = center - 1; x <= center + 1; x++) {
                    for (let y = center - 1; y <= center + 1; y++) {
                        structure.push([x, y]);
                    }
                }
                break;
            case 'line':
                for (let x = center - 5; x <= center + 4; x++) {
                    structure.push([x, center]);
                }
                break;
            case 'hollow':
                for (let x = center - 3; x <= center + 3; x++) {
                    for (let y = center - 3; y <= center + 3; y++) {
                        if (x === center - 3 || x === center + 3 ||
                            y === center - 3 || y === center + 3) {
                            structure.push([x, y]);
                        }
                    }
                }
                break;
            case 'custom':
                this.customStructure.forEach(cell => {
                    const [x, y] = cell.split(',').map(Number);
                    structure.push([x, y]);
                });
                break;
        }

        return structure;
    }

    updateStructurePreview() {
        const pattern = document.getElementById('structurePattern').value;
        if (pattern !== 'custom') {
            this.customStructure.clear();
        }
        this.drawGrid();
    }

    clearStructure() {
        this.customStructure.clear();
        document.getElementById('structurePattern').value = 'square';
        this.drawGrid();
        this.showMessage('Structure cleared', 'success');
    }

    handleCanvasClick(e) {
        if (document.getElementById('structurePattern').value !== 'custom') return;

        const rect = this.canvas.getBoundingClientRect();
        const x = Math.floor((e.clientX - rect.left) / this.cellSize);
        const y = Math.floor((e.clientY - rect.top) / this.cellSize);

        if (x >= 0 && x < this.gridSize && y >= 0 && y < this.gridSize) {
            const key = `${x},${y}`;
            if (this.customStructure.has(key)) {
                this.customStructure.delete(key);
            } else {
                this.customStructure.add(key);
            }
            this.drawGrid();
        }
    }

    // API methods
    async createSimulation() {
        try {
            this.gridSize = parseInt(document.getElementById('gridSize').value);
            this.cellSize = Math.floor(700 / this.gridSize);
            this.canvas.width = this.gridSize * this.cellSize;
            this.canvas.height = this.gridSize * this.cellSize;

            const pattern = document.getElementById('structurePattern').value;
            const structure = this.generateStructure(pattern);

            if (structure.length === 0) {
                this.showMessage('Please paint a structure or select a pattern', 'error');
                return;
            }

            const seed = document.getElementById('randomSeed').value;
            const payload = {
                n_rovers: parseInt(document.getElementById('nRovers').value),
                heuristic: document.getElementById('heuristic').value,
                structure: structure,
                grid_size: this.gridSize,
                n_sources: parseInt(document.getElementById('nSources').value),
                random_seed: seed ? parseInt(seed) : null
            };

            const response = await fetch(`${this.API_BASE}/simulations`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload)
            });

            if (!response.ok) {
                const error = await response.json();
                throw new Error(error.detail || 'Failed to create simulation');
            }

            const data = await response.json();
            this.currentSimId = data.id;

            this.showMessage(`✓ Simulation created! ${structure.length} cells`, 'success');
            this.enableControls();
            await this.updateDisplay();
        } catch (error) {
            this.showMessage(`Error: ${error.message}`, 'error');
        }
    }

    async stepSimulation(n = 10) {
        if (!this.currentSimId) return;

        try {
            const response = await fetch(`${this.API_BASE}/simulations/${this.currentSimId}/step`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ n_steps: n })
            });

            if (!response.ok) throw new Error('Failed to step simulation');

            await this.updateDisplay();
        } catch (error) {
            this.showMessage(`Error: ${error.message}`, 'error');
        }
    }

    async deleteSimulation() {
        if (!this.currentSimId || !confirm('Delete this simulation?')) return;

        try {
            await fetch(`${this.API_BASE}/simulations/${this.currentSimId}`, {
                method: 'DELETE'
            });

            this.currentSimId = null;
            this.gridData = null;

            if (this.autoRunInterval) {
                clearInterval(this.autoRunInterval);
                this.autoRunInterval = null;
            }

            this.disableControls();
            this.drawGrid();
            this.showMessage('✓ Simulation deleted', 'success');
        } catch (error) {
            this.showMessage(`Error: ${error.message}`, 'error');
        }
    }

    toggleAutoRun() {
        if (this.autoRunInterval) {
            clearInterval(this.autoRunInterval);
            this.autoRunInterval = null;
            document.getElementById('runBtn').innerHTML = '▶ Run';
        } else {
            this.autoRunInterval = setInterval(() => this.stepSimulation(5), 200);
            document.getElementById('runBtn').innerHTML = '⏸ Pause';
        }
    }

    async updateDisplay() {
        if (!this.currentSimId) return;

        try {
            // Get state and grid data in parallel
            const [stateResponse, gridResponse] = await Promise.all([
                fetch(`${this.API_BASE}/simulations/${this.currentSimId}/state`),
                fetch(`${this.API_BASE}/simulations/${this.currentSimId}/grid`)
            ]);

            if (!stateResponse.ok || !gridResponse.ok) {
                throw new Error('Failed to fetch simulation data');
            }

            const state = await stateResponse.json();
            this.gridData = await gridResponse.json();

            // Update metrics
            document.getElementById('metricTick').textContent = state.tick;
            document.getElementById('metricCompleted').textContent =
                `${state.completed} / ${state.total_targets}`;
            document.getElementById('metricActive').textContent = state.active_rovers;
            document.getElementById('metricWaiting').textContent = state.waiting_rovers;
            document.getElementById('metricTrapped').textContent = state.trapped;
            document.getElementById('metricRecoveries').textContent = state.recovery_events;

            // Update status
            const statusEl = document.getElementById('statusDisplay');
            if (state.is_complete) {
                statusEl.textContent = '✓ Structure Complete!';
                statusEl.className = 'status completed';
                if (this.autoRunInterval) {
                    clearInterval(this.autoRunInterval);
                    this.autoRunInterval = null;
                    document.getElementById('runBtn').innerHTML = '▶ Run';
                }
            } else {
                statusEl.textContent = '⚙ Running';
                statusEl.className = 'status running';
            }

            // Update rover list
            this.updateRoverList(state.rovers);

            // Draw visualization
            this.drawSimulationState(state);

        } catch (error) {
            this.showMessage(`Error: ${error.message}`, 'error');
        }
    }

    updateRoverList(rovers) {
        const list = document.getElementById('roverList');
        if (rovers.length === 0) {
            list.innerHTML = '<p class="help-text">No rovers yet</p>';
            return;
        }

        list.innerHTML = rovers.map(rover => `
            <div class="rover-item">
                <div class="rover-id">Rover ${rover.id}</div>
                <span class="rover-state state-${rover.state}">
                    ${rover.state.replace(/_/g, ' ').toUpperCase()}
                </span>
                <div style="font-size: 0.75em; color: #666; margin-top: 5px;">
                    Position: (${rover.position[0]}, ${rover.position[1]})<br>
                    Carrying: ${rover.carrying_load ? '✓ Yes' : '✗ No'}<br>
                    ${rover.target ? `Target: (${rover.target[0]}, ${rover.target[1]})` : 'No target'}
                </div>
            </div>
        `).join('');
    }

    drawSimulationState(state) {
        if (!this.gridData) {
            this.drawGrid();
            return;
        }

        // Clear canvas
        this.ctx.fillStyle = this.colors.open;
        this.ctx.fillRect(0, 0, this.canvas.width, this.canvas.height);

        // Draw grid lines
        this.ctx.strokeStyle = '#ddd';
        for (let x = 0; x <= this.gridSize; x++) {
            this.ctx.beginPath();
            this.ctx.moveTo(x * this.cellSize, 0);
            this.ctx.lineTo(x * this.cellSize, this.canvas.height);
            this.ctx.stroke();
        }
        for (let y = 0; y <= this.gridSize; y++) {
            this.ctx.beginPath();
            this.ctx.moveTo(0, y * this.cellSize);
            this.ctx.lineTo(this.canvas.width, y * this.cellSize);
            this.ctx.stroke();
        }

        // Draw sources
        this.ctx.fillStyle = this.colors.source;
        this.gridData.sources.forEach(([x, y]) => {
            this.ctx.fillRect(x * this.cellSize, y * this.cellSize,
                             this.cellSize, this.cellSize);
        });

        // Draw trapped cells
        this.ctx.fillStyle = this.colors.trapped;
        this.gridData.trapped_cells.forEach(([x, y]) => {
            this.ctx.fillRect(x * this.cellSize, y * this.cellSize,
                             this.cellSize, this.cellSize);
        });

        // Draw unfinished cells
        this.ctx.fillStyle = this.colors.unfinished;
        this.gridData.unfinished_cells.forEach(([x, y]) => {
            this.ctx.fillRect(x * this.cellSize, y * this.cellSize,
                             this.cellSize, this.cellSize);
        });

        // Draw claimed cells
        this.ctx.fillStyle = this.colors.claimed;
        this.gridData.claimed_cells.forEach(([x, y]) => {
            this.ctx.fillRect(x * this.cellSize, y * this.cellSize,
                             this.cellSize, this.cellSize);
        });

        // Draw sintered cells
        this.ctx.fillStyle = this.colors.sintered;
        this.gridData.sintered_cells.forEach(([x, y]) => {
            this.ctx.fillRect(x * this.cellSize, y * this.cellSize,
                             this.cellSize, this.cellSize);
        });

        // Draw station
        const [sx, sy] = this.gridData.rover_station;
        this.ctx.fillStyle = this.colors.station;
        this.ctx.fillRect(sx * this.cellSize, sy * this.cellSize,
                         this.cellSize, this.cellSize);

        // Draw rovers
        state.rovers.forEach(rover => {
            const [x, y] = rover.position;

            // Draw target line if exists
            if (rover.target) {
                this.ctx.strokeStyle = 'rgba(255, 0, 0, 0.2)';
                this.ctx.lineWidth = 1;
                this.ctx.beginPath();
                this.ctx.moveTo(
                    x * this.cellSize + this.cellSize / 2,
                    y * this.cellSize + this.cellSize / 2
                );
                this.ctx.lineTo(
                    rover.target[0] * this.cellSize + this.cellSize / 2,
                    rover.target[1] * this.cellSize + this.cellSize / 2
                );
                this.ctx.stroke();
            }

            // Draw rover
            this.ctx.fillStyle = this.colors.rover;
            this.ctx.beginPath();
            this.ctx.arc(
                x * this.cellSize + this.cellSize / 2,
                y * this.cellSize + this.cellSize / 2,
                this.cellSize / 3,
                0,
                Math.PI * 2
            );
            this.ctx.fill();

            // Draw rover number
            if (this.cellSize >= 8) {
                this.ctx.fillStyle = 'white';
                this.ctx.font = `${Math.max(8, this.cellSize - 2)}px Arial`;
                this.ctx.textAlign = 'center';
                this.ctx.textBaseline = 'middle';
                this.ctx.fillText(
                    rover.id.toString(),
                    x * this.cellSize + this.cellSize / 2,
                    y * this.cellSize + this.cellSize / 2
                );
            }
        });
    }

    drawGrid() {
        // Draw empty grid with structure preview
        this.ctx.fillStyle = this.colors.open;
        this.ctx.fillRect(0, 0, this.canvas.width, this.canvas.height);

        // Draw grid lines
        this.ctx.strokeStyle = '#ddd';
        for (let x = 0; x <= this.gridSize; x++) {
            this.ctx.beginPath();
            this.ctx.moveTo(x * this.cellSize, 0);
            this.ctx.lineTo(x * this.cellSize, this.canvas.height);
            this.ctx.stroke();
        }
        for (let y = 0; y <= this.gridSize; y++) {
            this.ctx.beginPath();
            this.ctx.moveTo(0, y * this.cellSize);
            this.ctx.lineTo(this.canvas.width, y * this.cellSize);
            this.ctx.stroke();
        }

        // Draw structure preview
        const pattern = document.getElementById('structurePattern').value;
        const structure = this.generateStructure(pattern);
        this.ctx.fillStyle = this.colors.unfinished;
        structure.forEach(([x, y]) => {
            this.ctx.fillRect(x * this.cellSize, y * this.cellSize,
                             this.cellSize, this.cellSize);
        });

        // Draw station
        const center = Math.floor(this.gridSize / 2);
        this.ctx.fillStyle = this.colors.station;
        this.ctx.fillRect(center * this.cellSize, center * this.cellSize,
                         this.cellSize, this.cellSize);
    }

    enableControls() {
        document.getElementById('stepBtn').disabled = false;
        document.getElementById('runBtn').disabled = false;
        document.getElementById('fastStepBtn').disabled = false;
        document.getElementById('resetBtn').disabled = false;
    }

    disableControls() {
        document.getElementById('stepBtn').disabled = true;
        document.getElementById('runBtn').disabled = true;
        document.getElementById('fastStepBtn').disabled = true;
        document.getElementById('resetBtn').disabled = true;
        document.getElementById('statusDisplay').textContent = 'No Simulation';
        document.getElementById('statusDisplay').className = 'status idle';
        document.getElementById('roverList').innerHTML =
            '<p class="help-text">No rovers yet</p>';

        // Reset metrics
        document.getElementById('metricTick').textContent = '0';
        document.getElementById('metricCompleted').textContent = '0 / 0';
        document.getElementById('metricActive').textContent = '0';
        document.getElementById('metricWaiting').textContent = '0';
        document.getElementById('metricTrapped').textContent = '0';
        document.getElementById('metricRecoveries').textContent = '0';
    }

    showMessage(message, type = 'success') {
        const messageEl = document.getElementById('message');
        messageEl.className = type;
        messageEl.textContent = message;
        messageEl.style.display = 'block';
        setTimeout(() => {
            messageEl.style.display = 'none';
        }, 5000);
    }
}

// Global instance
let app;

// Initialize on page load
window.addEventListener('DOMContentLoaded', () => {
    app = new SwarmVisualization();
    app.init();
});

// Global function wrappers for HTML onclick handlers
function createSimulation() { app.createSimulation(); }
function stepSimulation(n) { app.stepSimulation(n); }
function deleteSimulation() { app.deleteSimulation(); }
function toggleAutoRun() { app.toggleAutoRun(); }
function updateStructurePreview() { app.updateStructurePreview(); }
function clearStructure() { app.clearStructure(); }
