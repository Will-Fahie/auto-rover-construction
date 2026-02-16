"""
Metrics Collection

This module contains the MetricsCollector class for tracking
simulation performance metrics.
"""

from typing import Dict, List


class MetricsCollector:
    """
    Collects and tracks simulation performance metrics

    Metrics tracked:
    - Completion time (ticks)
    - Trapped cell count
    - Recovery events (replans/abandons)
    - Structure completion status
    """

    def __init__(self, model):
        """
        Initialize metrics collector

        Args:
            model: Reference to ConstructionModel
        """
        self.model = model

        # Core metrics
        self.start_tick = 0
        self.completion_tick = None
        self.recovery_events = 0

        # History tracking
        self.tick_history: List[Dict] = []

    def record_tick(self):
        """
        Record metrics for current tick

        Called at the end of each model.step()
        """
        from .agents import RoverAgent

        # Count rover states
        active_count = 0
        waiting_count = 0
        idle_count = 0

        for agent in self.model.schedule.agents:
            if isinstance(agent, RoverAgent):
                if agent.state.value == "idle":
                    idle_count += 1
                elif agent.state.value == "waiting":
                    waiting_count += 1
                else:
                    active_count += 1

        # Create snapshot
        snapshot = {
            'tick': self.model.tick_count,
            'completed_cells': len(self.model.sintered_cells),
            'trapped_cells': len(self.model.trapped_cells),
            'active_rovers': active_count,
            'waiting_rovers': waiting_count,
            'idle_rovers': idle_count,
            'claims': len(self.model.cell_claims),
            'recovery_events': self.recovery_events
        }

        self.tick_history.append(snapshot)

        # Check for completion
        if self.model.is_structure_complete() and self.completion_tick is None:
            self.completion_tick = self.model.tick_count

    def record_recovery(self):
        """
        Record a recovery event (replan or task abandonment)

        Called by RoverAgent when task is abandoned or replan fails
        """
        self.recovery_events += 1

    def get_final_metrics(self) -> Dict:
        """
        Get final performance metrics

        Returns:
            Dictionary containing:
                - completion_time: Ticks to complete (or None if incomplete)
                - trapped_cell_count: Number of unreachable cells
                - recovery_events: Number of replan/abandon events
                - structure_completed: Boolean completion status
                - completion_rate: Percentage of cells completed
        """
        total_targets = len(self.model.structure_target)
        completed = len(self.model.sintered_cells)

        return {
            'completion_time': self.completion_tick,
            'trapped_cell_count': len(self.model.trapped_cells),
            'recovery_events': self.recovery_events,
            'structure_completed': self.model.is_structure_complete(),
            'completion_rate': completed / total_targets if total_targets > 0 else 0.0,
            'total_ticks': self.model.tick_count,
            'total_targets': total_targets,
            'completed_cells': completed
        }

    def get_history(self) -> List[Dict]:
        """
        Get tick-by-tick history

        Returns:
            List of tick snapshots
        """
        return self.tick_history

    def print_summary(self):
        """Print a summary of metrics to console"""
        metrics = self.get_final_metrics()

        print("=" * 60)
        print("SIMULATION METRICS SUMMARY")
        print("=" * 60)
        print(f"Structure Completed: {metrics['structure_completed']}")
        print(f"Completion Rate: {metrics['completion_rate']:.1%}")
        print(f"Completed Cells: {metrics['completed_cells']}/{metrics['total_targets']}")
        print(f"Completion Time: {metrics['completion_time']} ticks" if metrics['completion_time'] else "Incomplete")
        print(f"Total Ticks Run: {metrics['total_ticks']}")
        print(f"Trapped Cells: {metrics['trapped_cell_count']}")
        print(f"Recovery Events: {metrics['recovery_events']}")
        print("=" * 60)
