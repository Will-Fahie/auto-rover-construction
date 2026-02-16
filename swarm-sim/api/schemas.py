"""
API Schemas

Pydantic models for request/response validation and serialization.
"""

from typing import List, Optional, Tuple
from pydantic import BaseModel, Field, validator


class CreateSimulationRequest(BaseModel):
    """Request to create a new simulation"""
    n_rovers: int = Field(..., ge=1, le=100, description="Number of rovers (1-100)")
    heuristic: str = Field(..., description="Task allocation heuristic: nearest, distance_optimized, least_contested, completion_gradient, random")
    structure: List[Tuple[int, int]] = Field(..., description="List of [x, y] coordinates defining structure cells")
    grid_size: int = Field(100, ge=10, le=200, description="Grid size (10-200)")
    n_sources: Optional[int] = Field(None, ge=1, le=20, description="Number of regolith sources (auto-generated if not specified)")
    source_positions: Optional[List[Tuple[int, int]]] = Field(None, description="Explicit source positions [[x, y], ...]")
    rover_station: Tuple[int, int] = Field((50, 50), description="Rover deployment station position [x, y]")
    random_seed: Optional[int] = Field(None, description="Random seed for reproducibility")

    @validator('heuristic')
    def validate_heuristic(cls, v):
        valid = ['nearest', 'distance_optimized', 'least_contested', 'completion_gradient', 'random']
        if v not in valid:
            raise ValueError(f'Heuristic must be one of: {", ".join(valid)}')
        return v

    @validator('structure')
    def validate_structure(cls, v):
        if len(v) == 0:
            raise ValueError('Structure must contain at least 1 cell')
        if len(v) > 1000:
            raise ValueError('Structure cannot exceed 1000 cells')
        return v

    class Config:
        json_schema_extra = {
            "example": {
                "n_rovers": 5,
                "heuristic": "nearest",
                "structure": [[45, 45], [45, 46], [46, 45], [46, 46]],
                "grid_size": 100,
                "n_sources": 3,
                "random_seed": 42
            }
        }


class StepRequest(BaseModel):
    """Request to step simulation"""
    n_steps: int = Field(1, ge=1, le=1000, description="Number of steps to advance (1-1000)")


class RunRequest(BaseModel):
    """Request to run simulation to completion"""
    max_ticks: int = Field(10000, ge=1, le=100000, description="Maximum ticks before timeout")
    report_interval: int = Field(100, ge=1, description="How often to report progress (in ticks)")


class RoverStateResponse(BaseModel):
    """Rover state information"""
    id: int
    state: str
    position: Tuple[int, int]
    carrying_load: bool
    target: Optional[Tuple[int, int]]


class SimulationStateResponse(BaseModel):
    """Current simulation state"""
    tick: int
    completed: int
    total_targets: int
    trapped: int
    active_rovers: int
    waiting_rovers: int
    recovery_events: int
    is_complete: bool
    rovers: List[RoverStateResponse]


class MetricsResponse(BaseModel):
    """Simulation performance metrics"""
    completion_time: Optional[int]
    trapped_cell_count: int
    recovery_events: int
    structure_completed: bool
    completion_rate: float
    total_ticks: int
    total_targets: int
    completed_cells: int


class SimulationResponse(BaseModel):
    """Simulation information"""
    id: str
    status: str = Field(..., description="Simulation status: running, completed, failed")
    heuristic: str
    n_rovers: int
    total_cells: int
    current_tick: int
    completed_cells: int
    created_at: str


class SimulationDetailResponse(BaseModel):
    """Detailed simulation information"""
    id: str
    status: str
    heuristic: str
    n_rovers: int
    grid_size: int
    n_sources: int
    total_cells: int
    current_tick: int
    completed_cells: int
    is_complete: bool
    created_at: str
    state: SimulationStateResponse
    metrics: Optional[MetricsResponse] = None


class ErrorResponse(BaseModel):
    """Error response"""
    error: str
    detail: Optional[str] = None


class MessageResponse(BaseModel):
    """Simple message response"""
    message: str
    detail: Optional[str] = None
