"""
Swarm Robotics Simulation Model

This module contains the core simulation model, enums, pathfinding logic,
and task allocation heuristics for the autonomous rover construction simulation.
"""

from enum import Enum, IntEnum
import heapq
import random
from typing import Dict, List, Optional, Set, Tuple

import mesa
import numpy as np

from .metrics import MetricsCollector


# ============================================================================
# ENUMS
# ============================================================================

class CellType(IntEnum):
    """Grid cell types"""
    OPEN_TERRAIN = 0
    REGOLITH_SOURCE = 1
    ROVER_STATION = 2
    UNFINISHED_STRUCTURE = 3
    SINTERED_STRUCTURE = 4


class RoverState(Enum):
    """Rover behavior states"""
    IDLE = "idle"
    TRAVELLING_TO_SOURCE = "travelling_to_source"
    EXCAVATING = "excavating"
    TRAVELLING_TO_SITE = "travelling_to_site"
    DEPOSITING = "depositing"
    WAITING = "waiting"


class TaskAllocationHeuristic(Enum):
    """Task allocation strategies"""
    H1_NEAREST = "nearest"
    H2_DISTANCE_OPTIMIZED = "distance_optimized"
    H3_LEAST_CONTESTED = "least_contested"
    H4_COMPLETION_GRADIENT = "completion_gradient"
    H5_RANDOM = "random"


# ============================================================================
# PATHFINDING
# ============================================================================

class AStarPathfinder:
    """A* pathfinding implementation for rover navigation"""

    def __init__(self, model):
        """
        Initialize pathfinder

        Args:
            model: Reference to ConstructionModel
        """
        self.model = model
        self.grid_size = model.grid.width

    def find_path(
        self,
        start: Tuple[int, int],
        goal: Tuple[int, int],
        avoid_claimed: bool = True,
        exclude_goal_from_passability: bool = True
    ) -> Optional[List[Tuple[int, int]]]:
        """
        Find shortest path from start to goal using A* algorithm

        Args:
            start: Starting position (x, y)
            goal: Goal position (x, y)
            avoid_claimed: Whether to treat claimed cells as impassable
            exclude_goal_from_passability: Whether to allow goal even if claimed/sintered

        Returns:
            List of positions forming path from start to goal, or None if no path exists
        """
        if start == goal:
            return [start]

        open_set = []
        heapq.heappush(open_set, (0, start))
        came_from = {}
        g_score = {start: 0}
        f_score = {start: self.heuristic(start, goal)}

        while open_set:
            _, current = heapq.heappop(open_set)

            if current == goal:
                return self.reconstruct_path(came_from, current)

            for neighbor in self.get_neighbors(current):
                # Special handling for goal - always allow if it's the target
                if exclude_goal_from_passability and neighbor == goal:
                    pass  # Always passable
                elif not self.is_passable(neighbor, avoid_claimed):
                    continue

                tentative_g = g_score[current] + 1

                if neighbor not in g_score or tentative_g < g_score[neighbor]:
                    came_from[neighbor] = current
                    g_score[neighbor] = tentative_g
                    f = tentative_g + self.heuristic(neighbor, goal)
                    f_score[neighbor] = f
                    heapq.heappush(open_set, (f, neighbor))

        return None  # No path found

    def is_passable(self, pos: Tuple[int, int], avoid_claimed: bool = True) -> bool:
        """
        Check if a position is passable

        Args:
            pos: Position to check (x, y)
            avoid_claimed: Whether to consider claimed cells as impassable

        Returns:
            True if passable, False otherwise
        """
        x, y = pos

        # Check bounds
        if not (0 <= x < self.grid_size and 0 <= y < self.grid_size):
            return False

        # Check if sintered (impassable)
        if pos in self.model.sintered_cells:
            return False

        # Check if claimed (optional)
        if avoid_claimed and pos in self.model.cell_claims:
            return False

        # Check cell type
        cell_type = self.model.cell_states[x, y]
        if cell_type == CellType.SINTERED_STRUCTURE:
            return False

        return True

    def get_neighbors(self, pos: Tuple[int, int]) -> List[Tuple[int, int]]:
        """
        Get valid neighboring positions (4-directional movement)

        Args:
            pos: Current position (x, y)

        Returns:
            List of neighboring positions
        """
        x, y = pos
        # Cardinal directions only
        neighbors = [
            (x + 1, y),
            (x - 1, y),
            (x, y + 1),
            (x, y - 1)
        ]
        # Filter to valid bounds
        return [
            (nx, ny) for nx, ny in neighbors
            if 0 <= nx < self.grid_size and 0 <= ny < self.grid_size
        ]

    def heuristic(self, pos: Tuple[int, int], goal: Tuple[int, int]) -> float:
        """
        Manhattan distance heuristic

        Args:
            pos: Current position
            goal: Goal position

        Returns:
            Manhattan distance
        """
        return abs(pos[0] - goal[0]) + abs(pos[1] - goal[1])

    def reconstruct_path(
        self,
        came_from: Dict[Tuple[int, int], Tuple[int, int]],
        current: Tuple[int, int]
    ) -> List[Tuple[int, int]]:
        """
        Reconstruct path from A* search results

        Args:
            came_from: Dictionary of position -> previous position
            current: Final position

        Returns:
            List of positions from start to current
        """
        path = [current]
        while current in came_from:
            current = came_from[current]
            path.append(current)
        path.reverse()
        return path


# ============================================================================
# MAIN MODEL
# ============================================================================

class ConstructionModel(mesa.Model):
    """
    Main simulation model for swarm robotics construction

    Manages grid, rovers, task allocation, and metrics collection.
    """

    def __init__(
        self,
        n_rovers: int,
        heuristic: TaskAllocationHeuristic,
        structure_blueprint: Set[Tuple[int, int]],
        grid_size: int = 100,
        n_sources: int = 5,
        source_positions: Optional[List[Tuple[int, int]]] = None,
        rover_station: Tuple[int, int] = (50, 50),
        random_seed: Optional[int] = None
    ):
        """
        Initialize construction model

        Args:
            n_rovers: Number of rovers to deploy
            heuristic: Task allocation strategy to use
            structure_blueprint: Set of (x, y) positions to build
            grid_size: Grid dimensions (default 100x100)
            n_sources: Number of regolith sources (if auto-generating)
            source_positions: Explicit source positions (or None to auto-generate)
            rover_station: Position of rover deployment station
            random_seed: Random seed for reproducibility
        """
        super().__init__()

        # Set random seed
        if random_seed is not None:
            random.seed(random_seed)
            np.random.seed(random_seed)

        # Basic parameters
        self.n_rovers = n_rovers
        self.heuristic = heuristic
        self.grid_size = grid_size
        self.tick_count = 0
        self.rover_station = rover_station

        # Grid and scheduler
        self.grid = mesa.space.MultiGrid(grid_size, grid_size, torus=False)
        self.schedule = mesa.time.RandomActivation(self)

        # Cell state tracking
        self.cell_states = np.full((grid_size, grid_size), CellType.OPEN_TERRAIN, dtype=int)
        self.structure_target = structure_blueprint.copy()
        self.unfinished_cells = structure_blueprint.copy()
        self.sintered_cells: Set[Tuple[int, int]] = set()
        self.trapped_cells: Set[Tuple[int, int]] = set()

        # Cell claiming
        self.cell_claims: Dict[Tuple[int, int], int] = {}  # cell -> rover_id

        # Source management
        if source_positions is None:
            self.source_locations = self._generate_source_positions(n_sources)
        else:
            self.source_locations = source_positions
        self.source_usage: Dict[Tuple[int, int], List[int]] = {
            src: [] for src in self.source_locations
        }

        # Initialize grid
        self._initialize_grid()

        # Pathfinder
        self.pathfinder = AStarPathfinder(self)

        # Metrics
        self.metrics = MetricsCollector(self)

        # Create rovers
        self._create_rovers()

    def _initialize_grid(self):
        """Initialize grid with sources, station, and structure cells"""
        # Place station
        x, y = self.rover_station
        self.cell_states[x, y] = CellType.ROVER_STATION

        # Place sources
        for src_x, src_y in self.source_locations:
            self.cell_states[src_x, src_y] = CellType.REGOLITH_SOURCE

        # Place structure cells
        for struct_x, struct_y in self.structure_target:
            self.cell_states[struct_x, struct_y] = CellType.UNFINISHED_STRUCTURE

    def _generate_source_positions(self, n_sources: int) -> List[Tuple[int, int]]:
        """
        Auto-generate source positions

        Args:
            n_sources: Number of sources to create

        Returns:
            List of source positions
        """
        sources = []
        attempts = 0
        max_attempts = 1000

        while len(sources) < n_sources and attempts < max_attempts:
            x = random.randint(5, self.grid_size - 5)
            y = random.randint(5, self.grid_size - 5)
            pos = (x, y)

            # Ensure not on station or structure
            if pos == self.rover_station:
                attempts += 1
                continue
            if pos in self.structure_target:
                attempts += 1
                continue
            if pos in sources:
                attempts += 1
                continue

            sources.append(pos)

        return sources

    def _create_rovers(self):
        """Create and place rover agents at station"""
        # Import here to avoid circular dependency
        from .agents import RoverAgent

        for i in range(self.n_rovers):
            rover = RoverAgent(i, self)
            self.schedule.add(rover)
            self.grid.place_agent(rover, self.rover_station)

    # ========================================================================
    # SIMULATION STEP
    # ========================================================================

    def step(self) -> Dict:
        """
        Advance simulation by one tick

        Returns:
            Dictionary containing current simulation state
        """
        # Activate all rovers
        self.schedule.step()

        # Check for trapped cells periodically
        if self.tick_count % 50 == 0:
            self.check_trapped_cells()

        # Record metrics
        if self.metrics:
            self.metrics.record_tick()

        # Increment tick
        self.tick_count += 1

        # Return current state
        return self.get_state()

    def get_state(self) -> Dict:
        """
        Get current simulation state

        Returns:
            Dictionary containing state information
        """
        from .agents import RoverAgent

        rovers_data = []
        active_count = 0
        waiting_count = 0

        for agent in self.schedule.agents:
            if isinstance(agent, RoverAgent):
                rovers_data.append({
                    'id': agent.unique_id,
                    'state': agent.state.value,
                    'position': agent.pos,
                    'carrying_load': agent.carrying_load,
                    'target': agent.target_cell
                })

                if agent.state != RoverState.IDLE:
                    active_count += 1
                if agent.state == RoverState.WAITING:
                    waiting_count += 1

        return {
            'tick': self.tick_count,
            'completed': len(self.sintered_cells),
            'total_targets': len(self.structure_target),
            'trapped': len(self.trapped_cells),
            'active_rovers': active_count,
            'waiting_rovers': waiting_count,
            'recovery_events': self.metrics.recovery_events if self.metrics else 0,
            'is_complete': self.is_structure_complete(),
            'rovers': rovers_data
        }

    # ========================================================================
    # CELL MANAGEMENT
    # ========================================================================

    def claim_cell(self, cell: Tuple[int, int], rover_id: int) -> bool:
        """
        Attempt to claim a construction cell

        Args:
            cell: Cell position (x, y)
            rover_id: ID of claiming rover

        Returns:
            True if claim successful, False if already claimed
        """
        if cell in self.cell_claims:
            return False

        self.cell_claims[cell] = rover_id
        return True

    def release_claim(self, cell: Tuple[int, int], rover_id: int):
        """
        Release a claimed cell

        Args:
            cell: Cell position (x, y)
            rover_id: ID of rover releasing claim (for verification)
        """
        if cell in self.cell_claims and self.cell_claims[cell] == rover_id:
            del self.cell_claims[cell]

    def mark_cell_sintered(self, cell: Tuple[int, int]):
        """
        Mark a cell as completed (sintered)

        Args:
            cell: Cell position (x, y)
        """
        x, y = cell
        self.cell_states[x, y] = CellType.SINTERED_STRUCTURE
        self.sintered_cells.add(cell)
        if cell in self.unfinished_cells:
            self.unfinished_cells.remove(cell)

    # ========================================================================
    # SOURCE ALLOCATION
    # ========================================================================

    def get_available_source(self, rover_pos: Tuple[int, int]) -> Optional[Tuple[int, int]]:
        """
        Find nearest available source (capacity < 2)

        Args:
            rover_pos: Rover's current position

        Returns:
            Source position or None if all sources at capacity
        """
        from .agents import RoverAgent

        # Update source usage based on current rover states
        self.source_usage = {src: [] for src in self.source_locations}

        for agent in self.schedule.agents:
            if isinstance(agent, RoverAgent):
                # Count rovers at source
                if agent.pos in self.source_locations:
                    self.source_usage[agent.pos].append(agent.unique_id)
                # Count rovers en-route to source
                elif (agent.target_source and
                      agent.state == RoverState.TRAVELLING_TO_SOURCE):
                    if agent.target_source in self.source_usage:
                        self.source_usage[agent.target_source].append(agent.unique_id)

        # Find nearest available source
        available_sources = [
            src for src, users in self.source_usage.items()
            if len(users) < 2
        ]

        if not available_sources:
            return None

        # Return nearest by Manhattan distance
        return min(
            available_sources,
            key=lambda src: abs(rover_pos[0] - src[0]) + abs(rover_pos[1] - src[1])
        )

    # ========================================================================
    # TASK ALLOCATION
    # ========================================================================

    def get_task_for_rover(self, rover) -> Optional[Tuple[int, int]]:
        """
        Allocate construction task to rover using configured heuristic

        Args:
            rover: RoverAgent requesting task

        Returns:
            Target cell position or None if no tasks available
        """
        if self.heuristic == TaskAllocationHeuristic.H1_NEAREST:
            return self._heuristic_h1(rover)
        elif self.heuristic == TaskAllocationHeuristic.H2_DISTANCE_OPTIMIZED:
            return self._heuristic_h2(rover)
        elif self.heuristic == TaskAllocationHeuristic.H3_LEAST_CONTESTED:
            return self._heuristic_h3(rover)
        elif self.heuristic == TaskAllocationHeuristic.H4_COMPLETION_GRADIENT:
            return self._heuristic_h4(rover)
        elif self.heuristic == TaskAllocationHeuristic.H5_RANDOM:
            return self._heuristic_h5(rover)
        else:
            return None

    def _heuristic_h1(self, rover) -> Optional[Tuple[int, int]]:
        """H1: Nearest unclaimed unfinished reachable cell"""
        candidates = self.unfinished_cells - set(self.cell_claims.keys()) - self.trapped_cells

        if not candidates:
            return None

        best_cell = None
        best_distance = float('inf')

        for cell in candidates:
            path = self.pathfinder.find_path(rover.pos, cell, avoid_claimed=True)
            if path and len(path) < best_distance:
                best_distance = len(path)
                best_cell = cell

        return best_cell

    def _heuristic_h2(self, rover) -> Optional[Tuple[int, int]]:
        """H2: Distance optimized (distance_to_cell + distance_from_cell_to_nearest_source)"""
        candidates = self.unfinished_cells - set(self.cell_claims.keys()) - self.trapped_cells

        if not candidates:
            return None

        best_cell = None
        best_score = float('inf')

        for cell in candidates:
            path = self.pathfinder.find_path(rover.pos, cell, avoid_claimed=True)
            if not path:
                continue

            # Find nearest source from cell
            nearest_source_dist = min(
                abs(cell[0] - src[0]) + abs(cell[1] - src[1])
                for src in self.source_locations
            )

            score = len(path) + nearest_source_dist
            if score < best_score:
                best_score = score
                best_cell = cell

        return best_cell

    def _heuristic_h3(self, rover) -> Optional[Tuple[int, int]]:
        """H3: Least contested (fewest rovers/claims in radius-3 neighborhood)"""
        candidates = self.unfinished_cells - set(self.cell_claims.keys()) - self.trapped_cells

        if not candidates:
            return None

        best_cell = None
        best_density = float('inf')
        best_distance = float('inf')

        for cell in candidates:
            path = self.pathfinder.find_path(rover.pos, cell, avoid_claimed=True)
            if not path:
                continue

            density = self._get_neighborhood_density(cell, radius=3)

            # Sort by: lowest density first, then shortest distance
            if density < best_density or (density == best_density and len(path) < best_distance):
                best_density = density
                best_distance = len(path)
                best_cell = cell

        return best_cell

    def _heuristic_h4(self, rover) -> Optional[Tuple[int, int]]:
        """H4: Completion gradient (nearest cell in least-complete quadrant)"""
        # Calculate quadrant completion
        quadrant_completion = self._calculate_quadrant_completion()

        if not quadrant_completion:
            return None

        least_complete_quadrant = min(quadrant_completion, key=quadrant_completion.get)

        # Get cells in that quadrant
        candidates = self._get_quadrant_cells(least_complete_quadrant)
        candidates = candidates - set(self.cell_claims.keys()) - self.trapped_cells

        if not candidates:
            # Fallback to H1 if no cells in least complete quadrant
            return self._heuristic_h1(rover)

        # Find nearest reachable in that quadrant
        best_cell = None
        best_distance = float('inf')

        for cell in candidates:
            path = self.pathfinder.find_path(rover.pos, cell, avoid_claimed=True)
            if path and len(path) < best_distance:
                best_distance = len(path)
                best_cell = cell

        return best_cell

    def _heuristic_h5(self, rover) -> Optional[Tuple[int, int]]:
        """H5: Random eligible cell"""
        candidates = list(self.unfinished_cells - set(self.cell_claims.keys()) - self.trapped_cells)

        if not candidates:
            return None

        # Shuffle and find first reachable
        random.shuffle(candidates)
        for cell in candidates:
            path = self.pathfinder.find_path(rover.pos, cell, avoid_claimed=True)
            if path:
                return cell

        return None

    def _get_neighborhood_density(self, cell: Tuple[int, int], radius: int = 3) -> int:
        """
        Count rovers and claims in neighborhood

        Args:
            cell: Center cell position
            radius: Neighborhood radius

        Returns:
            Count of rovers + claims in neighborhood
        """
        from .agents import RoverAgent

        count = 0
        for dx in range(-radius, radius + 1):
            for dy in range(-radius, radius + 1):
                neighbor = (cell[0] + dx, cell[1] + dy)

                # Check bounds
                if not (0 <= neighbor[0] < self.grid_size and 0 <= neighbor[1] < self.grid_size):
                    continue

                # Count claims
                if neighbor in self.cell_claims:
                    count += 1

                # Count rovers at position
                if self.grid.is_cell_empty(neighbor):
                    continue
                agents = self.grid.get_cell_list_contents([neighbor])
                count += len([a for a in agents if isinstance(a, RoverAgent)])

        return count

    def _calculate_quadrant_completion(self) -> Dict[int, float]:
        """
        Calculate completion percentage for each quadrant

        Returns:
            Dictionary mapping quadrant ID -> completion ratio
        """
        mid = self.grid_size // 2
        quadrants = {
            0: (0, mid, 0, mid),          # Top-left
            1: (mid, self.grid_size, 0, mid),      # Top-right
            2: (0, mid, mid, self.grid_size),      # Bottom-left
            3: (mid, self.grid_size, mid, self.grid_size)   # Bottom-right
        }

        completion = {}
        for q, (x1, x2, y1, y2) in quadrants.items():
            total = len([
                c for c in self.structure_target
                if x1 <= c[0] < x2 and y1 <= c[1] < y2
            ])
            sintered = len([
                c for c in self.sintered_cells
                if x1 <= c[0] < x2 and y1 <= c[1] < y2
            ])

            completion[q] = sintered / total if total > 0 else 1.0

        return completion

    def _get_quadrant_cells(self, quadrant: int) -> Set[Tuple[int, int]]:
        """
        Get unfinished cells in specified quadrant

        Args:
            quadrant: Quadrant ID (0-3)

        Returns:
            Set of unfinished cell positions in quadrant
        """
        mid = self.grid_size // 2
        quadrant_bounds = {
            0: (0, mid, 0, mid),
            1: (mid, self.grid_size, 0, mid),
            2: (0, mid, mid, self.grid_size),
            3: (mid, self.grid_size, mid, self.grid_size)
        }

        x1, x2, y1, y2 = quadrant_bounds[quadrant]
        return {
            c for c in self.unfinished_cells
            if x1 <= c[0] < x2 and y1 <= c[1] < y2
        }

    # ========================================================================
    # UTILITIES
    # ========================================================================

    def check_trapped_cells(self):
        """Check for cells that have become unreachable and mark as trapped"""
        newly_trapped = set()

        for cell in self.unfinished_cells:
            if cell in self.trapped_cells:
                continue

            # Try to find path from station to cell
            path = self.pathfinder.find_path(
                self.rover_station,
                cell,
                avoid_claimed=False,  # Don't consider claims for trapped detection
                exclude_goal_from_passability=True
            )

            if path is None:
                newly_trapped.add(cell)

        self.trapped_cells.update(newly_trapped)

    def is_structure_complete(self) -> bool:
        """
        Check if all structure cells are sintered

        Returns:
            True if structure complete, False otherwise
        """
        return len(self.sintered_cells) == len(self.structure_target)
