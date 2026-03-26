import time
import uuid
import psycopg2
from sqlalchemy import create_engine, text
from typing import Optional
from models import DBPerformanceAction, DBPerformanceObservation, DBPerformanceState


class DBPerformanceEnvironment:
    """Real-world DB optimization environment for OpenEnv."""

    def __init__(self, db_url: str = "postgresql://user:pass@localhost:5432/perf_db"):
        self.engine = create_engine(db_url)
        self._state: Optional[DBPerformanceState] = None
        self.current_task = None

    def reset(self, task_id: int = 1, **kwargs) -> DBPerformanceObservation:
        """Starts a new episode by setting up a specific database bottleneck."""
        self.current_task = self._get_task_scenario(task_id)

        # 1. Reset Database State (Drop and Recreate tables/data)
        self._setup_database_scenario(self.current_task)

        # 2. Measure Baseline Latency
        initial_latency = self._measure_latency(self.current_task["slow_query"])

        # 3. Initialize State
        self._state = DBPerformanceState(
            episode_id=str(uuid.uuid4()),
            step_count=0,
            initial_latency_ms=initial_latency,
            target_latency_sla=self.current_task["target_ms"],
            difficulty=self.current_task["difficulty"],
            task_id=task_id,
        )

        return self._generate_observation(initial_latency)

    def step(self, action: DBPerformanceAction, **kwargs) -> DBPerformanceObservation:
        """Applies agent's SQL and measures performance delta."""
        self._state.step_count += 1
        error = None

        # 1. Execute Agent's SQL (e.g., CREATE INDEX)
        try:
            with self.engine.connect() as conn:
                conn.execute(text(action.sql_command))
                conn.commit()
        except Exception as e:
            error = str(e)

        # 2. Measure New Latency
        new_latency = self._measure_latency(self.current_task["slow_query"])

        # 3. Calculate Reward (Partial Progress)
        # Reward = % reduction in latency relative to initial [cite: 36]
        reward = max(
            0.0,
            (self._state.initial_latency_ms - new_latency)
            / self._state.initial_latency_ms,
        )

        # 4. Check 'Done' Criteria (Deterministic Grader) [cite: 34]
        # Success if we hit the target SLA or exceed 5 steps
        done = (new_latency <= self._state.target_latency_sla) or (
            self._state.step_count >= 5
        )

        # Final grader adjustment: if done and target met, ensure reward is high [cite: 33]
        if done and new_latency <= self._state.target_latency_sla:
            reward = 1.0

        obs = self._generate_observation(new_latency, error)
        obs.done = done
        obs.reward = reward
        return obs

    @property
    def state(self) -> DBPerformanceState:
        return self._state

    def _measure_latency(self, query: str) -> float:
        """Runs EXPLAIN ANALYZE and extracts execution time."""
        with self.engine.connect() as conn:
            # We use EXPLAIN ANALYZE to get deterministic server-side timing
            result = conn.execute(text(f"EXPLAIN ANALYZE {query}"))
            plan = "\n".join([row[0] for row in result])
            # Parse 'Execution Time: X.XXX ms' from Postgres plan
            for line in plan.split("\n"):
                if "Execution Time" in line:
                    return float(line.split(":")[1].strip().split(" ")[0])
        return self._state

    def _get_task_scenario(self, task_id: int):
        """Defines the 3 tasks: Easy, Medium, Hard[cite: 13]."""
        scenarios = {
            1: {
                "difficulty": "easy",
                "slow_query": "SELECT * FROM sales WHERE product_id = 999;",
                "target_ms": 5.0,  # Target 5ms for an indexed lookup
                "setup_sql": "CREATE TABLE sales (id SERIAL, product_id INT, amount DECIMAL); "
                "INSERT INTO sales (product_id, amount) SELECT (random()*1000)::int, random()*100 FROM generate_series(1, 100000);",
            },
            # Medium and Hard scenarios would be added here...
        }
        return scenarios.get(task_id, scenarios[1])

    def _generate_observation(
        self, latency: float, error: str = None
    ) -> DBPerformanceObservation:
        """Generates the observation with the current DB plan[cite: 29]."""
        with self.engine.connect() as conn:
            plan_result = conn.execute(
                text(f"EXPLAIN {self.current_task['slow_query']}")
            )
            plan = "\n".join([row[0] for row in plan_result])

        return DBPerformanceObservation(
            done=False,
            reward=0.0,
            current_schema="Table: sales (id, product_id, amount)",
            slow_query=self.current_task["slow_query"],
            latency_ms=latency,
            explain_plan=plan,
            error_message=error,
        )

    def _get_task_scenario(self, task_id: int):
        """Defines the 3 tasks: Easy, Medium, Hard[cite: 34]."""
        scenarios = {
            1: {
                "difficulty": "easy",
                "name": "Single Table Indexing",
                "slow_query": "SELECT * FROM sales WHERE product_id = 999 ORDER BY sale_date DESC LIMIT 10;",
                "target_ms": 5.0,  # Target 5ms for an indexed lookup
                "setup_sql": """
                    CREATE TABLE sales (id SERIAL, product_id INT, amount DECIMAL, sale_date TIMESTAMP);
                    INSERT INTO sales (product_id, amount, sale_date) 
                    SELECT (random()*1000)::int, random()*100, NOW() - (random() * interval '1 year')
                    FROM generate_series(1, 100000);
                """,
            },
            2: {
                "difficulty": "medium",
                "name": "Join Optimization",
                "slow_query": "SELECT u.email, SUM(o.amount) FROM users u JOIN orders o ON u.id = o.user_id GROUP BY u.email;",
                "target_ms": 50.0,  # Joins are heavier but shouldn't take seconds
                "setup_sql": """
                    CREATE TABLE users (id SERIAL PRIMARY KEY, email TEXT);
                    CREATE TABLE orders (id SERIAL, user_id INT, amount DECIMAL);
                    INSERT INTO users (email) SELECT 'user' || i || '@example.com' FROM generate_series(1, 1000);
                    INSERT INTO orders (user_id, amount) 
                    SELECT (random()*999 + 1)::int, random()*500 FROM generate_series(1, 100000);
                    -- Note: No index on orders.user_id by default!
                """,
            },
            3: {
                "difficulty": "hard",
                "name": "Correlated Subquery Refactor",
                "slow_query": "SELECT name, (SELECT AVG(salary) FROM employees e2 WHERE e2.dept_id = e1.dept_id) FROM employees e1;",
                "target_ms": 20.0,  # A window function or JOIN will hit this easily
                "setup_sql": """
                    CREATE TABLE employees (id SERIAL, name TEXT, dept_id INT, salary INT);
                    INSERT INTO employees (name, dept_id, salary)
                    SELECT 'Employee ' || i, (random()*50)::int, (random()*50000 + 30000)::int
                    FROM generate_series(1, 20000);
                """,
            },
        }
        return scenarios.get(task_id, scenarios[1])
