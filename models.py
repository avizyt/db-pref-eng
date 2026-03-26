from typing import List, Optional, Dict, Any
from openenv.core.env_server import Action, Observation, State


class DBPerformanceAction(Action):
    """The agent provides a SQL command to optimize the database."""

    sql_command: str
    action_type: str = "OPTIMIZE"  # e.g., 'INDEX', 'REWRITE', or 'ANALYZE'


class DBPerformanceObservation(Observation):
    """What the agent sees after taking an action.

    'done' and 'reward' are inherited from the base Observation class.
    """

    current_schema: str  # Current table definitions
    slow_query: str  # The query that needs optimization
    latency_ms: float  # How long the slow query took to run
    explain_plan: str  # The output of EXPLAIN ANALYZE
    error_message: Optional[str] = None  # SQL syntax errors or violations
    metadata: Dict[str, Any] = {}


class DBPerformanceState(State):
    """Persistent metadata about the current optimization episode.

    'episode_id' and 'step_count' are inherited from the base State class.
    """

    initial_latency_ms: float
    target_latency_sla: float  # The 'goal' latency for a 1.0 score
    difficulty: str  # 'easy', 'medium', or 'hard'
    task_id: int
