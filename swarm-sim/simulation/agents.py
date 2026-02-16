"""
Rover Agent Implementation

This module contains the RoverAgent class with complete state machine
for autonomous construction behavior.
"""

from typing import List, Optional, Tuple

import mesa

from .model import RoverState


class RoverAgent(mesa.Agent):
    """
    Autonomous rover agent with state machine for construction tasks

    States: IDLE, TRAVELLING_TO_SOURCE, EXCAVATING, TRAVELLING_TO_SITE,
            DEPOSITING, WAITING
    """

    # Stuck detection threshold
    STUCK_THRESHOLD = 5

    def __init__(self, unique_id: int, model):
        """
        Initialize rover agent

        Args:
            unique_id: Unique identifier for this rover
            model: Reference to ConstructionModel
        """
        super().__init__(unique_id, model)

        # State
        self.state = RoverState.IDLE

        # Position tracking
        self.last_position = None

        # Cargo
        self.carrying_load = False

        # Task tracking
        self.target_source: Optional[Tuple[int, int]] = None
        self.target_cell: Optional[Tuple[int, int]] = None

        # Navigation
        self.path: List[Tuple[int, int]] = []

        # Timers
        self.excavation_timer = 0
        self.deposit_timer = 0

        # Deadlock prevention
        self.blocked_count = 0
        self.waiting_timer = 0

    def step(self):
        """
        Main behavior loop - called each tick by scheduler

        Executes state-specific behavior and handles state transitions
        """
        # Record position for stuck detection
        current_pos = self.pos
        if current_pos == self.last_position and self.state not in [
            RoverState.IDLE,
            RoverState.EXCAVATING,
            RoverState.DEPOSITING,
            RoverState.WAITING
        ]:
            self.blocked_count += 1
        else:
            self.blocked_count = 0

        self.last_position = current_pos

        # Check if stuck
        if self.blocked_count >= self.STUCK_THRESHOLD:
            self.handle_stuck()
            return

        # Execute state-specific behavior
        if self.state == RoverState.IDLE:
            self._state_idle()
        elif self.state == RoverState.TRAVELLING_TO_SOURCE:
            self._state_travelling_to_source()
        elif self.state == RoverState.EXCAVATING:
            self._state_excavating()
        elif self.state == RoverState.TRAVELLING_TO_SITE:
            self._state_travelling_to_site()
        elif self.state == RoverState.DEPOSITING:
            self._state_depositing()
        elif self.state == RoverState.WAITING:
            self._state_waiting()

    # ========================================================================
    # STATE HANDLERS
    # ========================================================================

    def _state_idle(self):
        """
        IDLE state: Request task and prepare for construction cycle

        Transitions:
            -> TRAVELLING_TO_SOURCE (if task and source available)
            -> WAITING (if task but no source available)
            -> IDLE (if no task available)
        """
        # Request construction task
        target_cell = self.model.get_task_for_rover(self)

        if target_cell is None:
            # No tasks available
            return

        # Attempt to claim cell
        if not self.model.claim_cell(target_cell, self.unique_id):
            # Cell already claimed
            return

        self.target_cell = target_cell

        # Get available source
        available_source = self.model.get_available_source(self.pos)

        if available_source is None:
            # No sources available - enter WAITING
            self.state = RoverState.WAITING
            self.waiting_timer = 0
            return

        # Plan path to source
        self.target_source = available_source
        path = self.model.pathfinder.find_path(self.pos, self.target_source)

        if path is None:
            # Cannot reach source - abandon task
            self.abandon_task()
            return

        self.path = path
        self.state = RoverState.TRAVELLING_TO_SOURCE

    def _state_travelling_to_source(self):
        """
        TRAVELLING_TO_SOURCE state: Navigate to regolith source

        Transitions:
            -> EXCAVATING (on arrival at source)
            -> IDLE (if path blocked and replan fails)
        """
        # Check if arrived
        if self.pos == self.target_source:
            self.state = RoverState.EXCAVATING
            self.excavation_timer = 3
            self.path = []
            return

        # Check if path is valid
        if self.is_path_blocked():
            # Attempt replan
            if not self.replan_path(self.target_source):
                # Cannot replan - abandon task
                self.abandon_task()
                if self.model.metrics:
                    self.model.metrics.record_recovery()
                return

        # Move along path
        self.move_along_path()

    def _state_excavating(self):
        """
        EXCAVATING state: Extract regolith from source

        Transitions:
            -> TRAVELLING_TO_SITE (when excavation complete)
        """
        self.excavation_timer -= 1

        if self.excavation_timer <= 0:
            # Excavation complete
            self.carrying_load = True

            # Plan path to construction site
            path = self.model.pathfinder.find_path(self.pos, self.target_cell)

            if path is None:
                # Cannot reach target - abandon task
                self.abandon_task()
                if self.model.metrics:
                    self.model.metrics.record_recovery()
                return

            self.path = path
            self.target_source = None
            self.state = RoverState.TRAVELLING_TO_SITE

    def _state_travelling_to_site(self):
        """
        TRAVELLING_TO_SITE state: Navigate to construction site with load

        Transitions:
            -> DEPOSITING (on arrival at target cell)
            -> IDLE (if path blocked and replan fails)
        """
        # Check if arrived
        if self.pos == self.target_cell:
            self.state = RoverState.DEPOSITING
            self.deposit_timer = 1
            self.path = []
            return

        # Check if path is valid
        if self.is_path_blocked():
            # Attempt replan
            if not self.replan_path(self.target_cell):
                # Cannot replan - abandon task
                self.abandon_task()
                if self.model.metrics:
                    self.model.metrics.record_recovery()
                return

        # Move along path
        self.move_along_path()

    def _state_depositing(self):
        """
        DEPOSITING state: Place regolith and sinter cell

        Transitions:
            -> IDLE (when deposition complete)
        """
        self.deposit_timer -= 1

        if self.deposit_timer <= 0:
            # Deposition complete
            self.carrying_load = False

            # Mark cell as sintered
            self.model.mark_cell_sintered(self.target_cell)

            # Release claim
            self.model.release_claim(self.target_cell, self.unique_id)

            # Reset and return to IDLE
            self.target_cell = None
            self.state = RoverState.IDLE

    def _state_waiting(self):
        """
        WAITING state: Wait for source availability

        Transitions:
            -> TRAVELLING_TO_SOURCE (when source becomes available)
            -> IDLE (if timeout or target cell claimed by another)
        """
        self.waiting_timer += 1

        # Check for timeout (prevent infinite waiting)
        if self.waiting_timer > 50:  # 50 ticks max wait
            self.abandon_task()
            return

        # Check if target cell still available
        if self.target_cell not in self.model.unfinished_cells:
            # Cell completed by another rover
            self.abandon_task()
            return

        if self.target_cell in self.model.cell_claims and \
           self.model.cell_claims[self.target_cell] != self.unique_id:
            # Cell claimed by another rover (shouldn't happen, but defensive)
            self.target_cell = None
            self.state = RoverState.IDLE
            return

        # Check for available source
        available_source = self.model.get_available_source(self.pos)

        if available_source is not None:
            # Source available - plan path
            self.target_source = available_source
            path = self.model.pathfinder.find_path(self.pos, self.target_source)

            if path is None:
                # Cannot reach source - abandon task
                self.abandon_task()
                if self.model.metrics:
                    self.model.metrics.record_recovery()
                return

            self.path = path
            self.state = RoverState.TRAVELLING_TO_SOURCE
            self.waiting_timer = 0

    # ========================================================================
    # MOVEMENT & NAVIGATION
    # ========================================================================

    def move_along_path(self):
        """
        Execute next step in planned path

        Moves rover to next position if unoccupied, otherwise waits
        """
        if not self.path:
            return

        # Get next position (path includes current position as first element)
        if len(self.path) > 1:
            next_pos = self.path[1]
        else:
            return

        # Check if next position is occupied by another rover
        if not self.model.grid.is_cell_empty(next_pos):
            # Cell occupied - wait
            return

        # Move to next position
        self.model.grid.move_agent(self, next_pos)

        # Remove first element from path
        self.path.pop(0)

    def replan_path(self, target: Tuple[int, int]) -> bool:
        """
        Recalculate path to target when blocked

        Args:
            target: Target position

        Returns:
            True if replan successful, False if no path exists
        """
        new_path = self.model.pathfinder.find_path(self.pos, target)

        if new_path is None:
            return False

        self.path = new_path
        self.blocked_count = 0
        return True

    def is_path_blocked(self) -> bool:
        """
        Check if current path is blocked by new obstacles

        Returns:
            True if path blocked, False otherwise
        """
        if not self.path or len(self.path) <= 1:
            return False

        # Check each position in path (except current position)
        for pos in self.path[1:]:
            # Check if position has become impassable
            if pos in self.model.sintered_cells:
                return True

            # Check if position is claimed (except our target)
            if pos != self.target_cell and pos in self.model.cell_claims:
                return True

        return False

    # ========================================================================
    # TASK MANAGEMENT
    # ========================================================================

    def abandon_task(self):
        """
        Abandon current task and return to IDLE

        Releases claims and resets state
        """
        # Release cell claim
        if self.target_cell:
            self.model.release_claim(self.target_cell, self.unique_id)

        # Reset state
        self.target_cell = None
        self.target_source = None
        self.path = []
        self.carrying_load = False
        self.state = RoverState.IDLE
        self.blocked_count = 0
        self.waiting_timer = 0

    def handle_stuck(self):
        """
        Handle stuck condition (no movement for STUCK_THRESHOLD ticks)

        Abandons task and records recovery event
        """
        self.abandon_task()

        if self.model.metrics:
            self.model.metrics.record_recovery()

        # Reset blocked count
        self.blocked_count = 0
