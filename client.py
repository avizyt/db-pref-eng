from openenv.core.env_client import EnvClient
from openenv.core.client_types import StepResult
from models import DBPerformanceAction, DBPerformanceObservation, DBPerformanceState


class DBPerformanceEnv(
    EnvClient[DBPerformanceAction, DBPerformanceObservation, DBPerformanceState]
):
    """Client for the Database Performance environment."""

    def _step_payload(self, action: DBPerformanceAction) -> dict:
        """Converts the typed Action into a dictionary for the wire."""
        return {"sql_command": action.sql_command, "action_type": action.action_type}

    def _parse_result(self, payload: dict) -> StepResult:
        """Parses the JSON response from the server back into typed models."""
        obs_data = payload.get("observation", {})
        return StepResult(
            observation=DBPerformanceObservation(
                done=payload.get("done", False),
                reward=payload.get("reward", 0.0),
                current_schema=obs_data.get("current_schema", ""),
                slow_query=obs_data.get("slow_query", ""),
                latency_ms=obs_data.get("latency_ms", 0.0),
                explain_plan=obs_data.get("explain_plan", ""),
                error_message=obs_data.get("error_message"),
                metadata=obs_data.get("metadata", {}),
            ),
            reward=payload.get("reward", 0.0),
            done=payload.get("done", False),
        )

    def _parse_state(self, payload: dict) -> DBPerformanceState:
        """Parses the environment metadata."""
        return DBPerformanceState(
            episode_id=payload.get("episode_id"),
            step_count=payload.get("step_count", 0),
            initial_latency_ms=payload.get("initial_latency_ms", 0.0),
            target_latency_sla=payload.get("target_latency_sla", 0.0),
            difficulty=payload.get("difficulty", "easy"),
            task_id=payload.get("task_id", 1),
        )
