"""
FastAPI REST API Application

Provides HTTP endpoints for creating and controlling swarm robotics simulations.
"""

import uuid
from datetime import datetime
from typing import Dict, List

from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware

from simulation.model import ConstructionModel, TaskAllocationHeuristic

from .schemas import (
    CreateSimulationRequest,
    StepRequest,
    RunRequest,
    SimulationResponse,
    SimulationDetailResponse,
    SimulationStateResponse,
    MetricsResponse,
    RoverStateResponse,
    ErrorResponse,
    MessageResponse
)


# ============================================================================
# APPLICATION SETUP
# ============================================================================

app = FastAPI(
    title="Swarm Robotics Construction API",
    description="REST API for controlling autonomous rover swarm simulations",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Enable CORS for frontend integration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify actual origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================================================
# IN-MEMORY STORAGE
# ============================================================================

# Store active simulations {simulation_id: {model, metadata}}
simulations: Dict[str, Dict] = {}


# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def get_simulation(sim_id: str):
    """Get simulation by ID or raise 404"""
    if sim_id not in simulations:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Simulation {sim_id} not found"
        )
    return simulations[sim_id]


def heuristic_from_string(heuristic_str: str) -> TaskAllocationHeuristic:
    """Convert string to TaskAllocationHeuristic enum"""
    mapping = {
        'nearest': TaskAllocationHeuristic.H1_NEAREST,
        'distance_optimized': TaskAllocationHeuristic.H2_DISTANCE_OPTIMIZED,
        'least_contested': TaskAllocationHeuristic.H3_LEAST_CONTESTED,
        'completion_gradient': TaskAllocationHeuristic.H4_COMPLETION_GRADIENT,
        'random': TaskAllocationHeuristic.H5_RANDOM
    }
    return mapping[heuristic_str]


def simulation_to_response(sim_id: str, sim_data: Dict) -> SimulationResponse:
    """Convert simulation data to response model"""
    model = sim_data['model']
    return SimulationResponse(
        id=sim_id,
        status=sim_data['status'],
        heuristic=sim_data['heuristic'],
        n_rovers=model.n_rovers,
        total_cells=len(model.structure_target),
        current_tick=model.tick_count,
        completed_cells=len(model.sintered_cells),
        created_at=sim_data['created_at']
    )


def get_state_response(model: ConstructionModel) -> SimulationStateResponse:
    """Get current simulation state as response model"""
    state = model.get_state()

    rovers = [
        RoverStateResponse(
            id=r['id'],
            state=r['state'],
            position=r['position'],
            carrying_load=r['carrying_load'],
            target=r['target']
        )
        for r in state['rovers']
    ]

    return SimulationStateResponse(
        tick=state['tick'],
        completed=state['completed'],
        total_targets=state['total_targets'],
        trapped=state['trapped'],
        active_rovers=state['active_rovers'],
        waiting_rovers=state['waiting_rovers'],
        recovery_events=state['recovery_events'],
        is_complete=state['is_complete'],
        rovers=rovers
    )


def get_metrics_response(model: ConstructionModel) -> MetricsResponse:
    """Get simulation metrics as response model"""
    metrics = model.metrics.get_final_metrics()
    return MetricsResponse(**metrics)


# ============================================================================
# API ENDPOINTS
# ============================================================================

@app.get("/", response_model=MessageResponse)
async def root():
    """API root endpoint"""
    return MessageResponse(
        message="Swarm Robotics Construction API",
        detail="Visit /docs for interactive API documentation"
    )


@app.post("/simulations", response_model=SimulationResponse, status_code=status.HTTP_201_CREATED)
async def create_simulation(request: CreateSimulationRequest):
    """
    Create a new simulation

    Creates and initializes a new swarm robotics simulation with the specified parameters.
    Returns a unique simulation ID that can be used to control and monitor the simulation.
    """
    try:
        # Generate unique ID
        sim_id = str(uuid.uuid4())

        # Convert structure from list of tuples to set
        structure = set(tuple(cell) for cell in request.structure)

        # Get heuristic enum
        heuristic = heuristic_from_string(request.heuristic)

        # Create model
        model = ConstructionModel(
            n_rovers=request.n_rovers,
            heuristic=heuristic,
            structure_blueprint=structure,
            grid_size=request.grid_size,
            n_sources=request.n_sources or 5,
            source_positions=[tuple(pos) for pos in request.source_positions] if request.source_positions else None,
            rover_station=tuple(request.rover_station),
            random_seed=request.random_seed
        )

        # Store simulation
        simulations[sim_id] = {
            'model': model,
            'status': 'running',
            'heuristic': request.heuristic,
            'created_at': datetime.utcnow().isoformat()
        }

        return simulation_to_response(sim_id, simulations[sim_id])

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to create simulation: {str(e)}"
        )


@app.get("/simulations", response_model=List[SimulationResponse])
async def list_simulations():
    """
    List all simulations

    Returns a list of all active simulations with their current status.
    """
    return [
        simulation_to_response(sim_id, sim_data)
        for sim_id, sim_data in simulations.items()
    ]


@app.get("/simulations/{sim_id}", response_model=SimulationDetailResponse)
async def get_simulation_detail(sim_id: str):
    """
    Get detailed simulation information

    Returns complete information about a simulation including current state and metrics.
    """
    sim_data = get_simulation(sim_id)
    model = sim_data['model']

    return SimulationDetailResponse(
        id=sim_id,
        status=sim_data['status'],
        heuristic=sim_data['heuristic'],
        n_rovers=model.n_rovers,
        grid_size=model.grid_size,
        n_sources=len(model.source_locations),
        total_cells=len(model.structure_target),
        current_tick=model.tick_count,
        completed_cells=len(model.sintered_cells),
        is_complete=model.is_structure_complete(),
        created_at=sim_data['created_at'],
        state=get_state_response(model),
        metrics=get_metrics_response(model) if model.is_structure_complete() else None
    )


@app.get("/simulations/{sim_id}/state", response_model=SimulationStateResponse)
async def get_simulation_state(sim_id: str):
    """
    Get current simulation state

    Returns the current state of the simulation including rover positions and status.
    """
    sim_data = get_simulation(sim_id)
    return get_state_response(sim_data['model'])


@app.get("/simulations/{sim_id}/metrics", response_model=MetricsResponse)
async def get_simulation_metrics(sim_id: str):
    """
    Get simulation metrics

    Returns performance metrics for the simulation.
    """
    sim_data = get_simulation(sim_id)
    return get_metrics_response(sim_data['model'])


@app.post("/simulations/{sim_id}/step", response_model=SimulationStateResponse)
async def step_simulation(sim_id: str, request: StepRequest = StepRequest()):
    """
    Step simulation forward

    Advances the simulation by the specified number of ticks and returns the new state.
    """
    sim_data = get_simulation(sim_id)
    model = sim_data['model']

    if sim_data['status'] == 'completed':
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Simulation already completed"
        )

    try:
        # Step simulation
        for _ in range(request.n_steps):
            if model.is_structure_complete():
                sim_data['status'] = 'completed'
                break
            model.step()

        # Update status if completed
        if model.is_structure_complete():
            sim_data['status'] = 'completed'

        return get_state_response(model)

    except Exception as e:
        sim_data['status'] = 'failed'
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Simulation step failed: {str(e)}"
        )


@app.post("/simulations/{sim_id}/run", response_model=SimulationDetailResponse)
async def run_simulation(sim_id: str, request: RunRequest = RunRequest()):
    """
    Run simulation to completion

    Runs the simulation until completion or timeout. Returns final state and metrics.
    """
    sim_data = get_simulation(sim_id)
    model = sim_data['model']

    if sim_data['status'] == 'completed':
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Simulation already completed"
        )

    try:
        # Run simulation
        while not model.is_structure_complete() and model.tick_count < request.max_ticks:
            model.step()

        # Update status
        sim_data['status'] = 'completed' if model.is_structure_complete() else 'timeout'

        # Return detailed response
        return SimulationDetailResponse(
            id=sim_id,
            status=sim_data['status'],
            heuristic=sim_data['heuristic'],
            n_rovers=model.n_rovers,
            grid_size=model.grid_size,
            n_sources=len(model.source_locations),
            total_cells=len(model.structure_target),
            current_tick=model.tick_count,
            completed_cells=len(model.sintered_cells),
            is_complete=model.is_structure_complete(),
            created_at=sim_data['created_at'],
            state=get_state_response(model),
            metrics=get_metrics_response(model)
        )

    except Exception as e:
        sim_data['status'] = 'failed'
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Simulation run failed: {str(e)}"
        )


@app.delete("/simulations/{sim_id}", response_model=MessageResponse)
async def delete_simulation(sim_id: str):
    """
    Delete a simulation

    Removes a simulation from memory. This cannot be undone.
    """
    get_simulation(sim_id)  # Verify exists
    del simulations[sim_id]

    return MessageResponse(
        message=f"Simulation {sim_id} deleted successfully"
    )


@app.delete("/simulations", response_model=MessageResponse)
async def delete_all_simulations():
    """
    Delete all simulations

    Removes all simulations from memory. This cannot be undone.
    """
    count = len(simulations)
    simulations.clear()

    return MessageResponse(
        message=f"Deleted {count} simulation(s)"
    )


@app.get("/simulations/{sim_id}/grid")
async def get_grid_data(sim_id: str):
    """
    Get grid visualization data

    Returns complete grid state including sources, sintered cells, and structure.
    """
    sim_data = get_simulation(sim_id)
    model = sim_data['model']

    return {
        "grid_size": model.grid_size,
        "rover_station": model.rover_station,
        "sources": list(model.source_locations),
        "sintered_cells": list(model.sintered_cells),
        "unfinished_cells": list(model.unfinished_cells),
        "structure_target": list(model.structure_target),
        "trapped_cells": list(model.trapped_cells),
        "claimed_cells": list(model.cell_claims.keys())
    }


# ============================================================================
# HEALTH CHECK
# ============================================================================

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "active_simulations": len(simulations),
        "timestamp": datetime.utcnow().isoformat()
    }
