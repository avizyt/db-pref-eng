Based on the OpenEnv modules and the "Database Performance Engineer" project scope, I have mapped out a professional, 7-step execution plan. This follows the **Types → Server → Client → Docker → Deploy** pipeline used in the notebooks.


### **Step 1: Define the Data Contract (`models.py`)**
Before writing any game logic, we must define the "handshake" between the agent and the database. [cite_start]Following the pattern in **Module 4**, we use Pydantic for type safety[cite: 29, 30].

* **`Action`**: The agent will send SQL strings (e.g., `CREATE INDEX...` or `SELECT...`).
* **`Observation`**: The agent sees the current schema, the target "Slow Query," the last execution time, and the PostgreSQL `EXPLAIN` plan output.
* [cite_start]**`State`**: Tracks the `episode_id`, `step_count`, and the percentage of latency reduction achieved so far[cite: 30].

### **Step 2: Implement the Environment Logic (`server/environment.py`)**
This is the "Engine." We will create a class that manages a live PostgreSQL (or SQLite) instance.
* [cite_start]**`reset()`**: Loads a fresh dataset (e.g., 1 million rows of mock "Sales" data) and returns the "Slow Query" the agent needs to optimize[cite: 30].
* **`step(action)`**: 
    1.  Executes the agent's SQL.
    2.  Runs the "Slow Query" again.
    3.  Captures the new execution time and execution plan.
    4.  [cite_start]Calculates the reward based on the speedup[cite: 35, 36].

### **Step 3: Build the Three-Tier Task System**
[cite_start]To win, we need deterministic graders for three difficulty levels[cite: 13, 33, 34]:
1.  **Easy (Index optimization)**: A large table scan that needs a single B-Tree index.
2.  **Medium (Join optimization)**: A nested loop join that can be converted to a Hash Join by adding foreign key indexes.
3.  [cite_start]**Hard (Query refactoring)**: A correlated subquery that must be rewritten as a Common Table Expression (CTE) or a Join to meet the latency SLA[cite: 34].

### **Step 4: Local Iteration & Validation**
[cite_start]Following **Module 3**, we test without the cloud first[cite: 49].
* Run the server locally using `uvicorn server.app:app --host 0.0.0.0 --port 8000`.
* [cite_start]Run `openenv validate` to ensure the `openenv.yaml` and Pydantic models meet the hackathon's "Pass/Fail" gate[cite: 31, 91].

### **Step 5: Low-Memory Dockerization**
[cite_start]Since we are targeting the **Hugging Face Free Tier (16GB RAM)**, the `Dockerfile` is critical[cite: 42, 49].
* We use a "Lean Postgres" configuration (`shared_buffers=256MB`, `fsync=off`) to ensure the DB doesn't starve the FastAPI app of memory.
* [cite_start]We use **Supervisord** to manage the lifecycle of both the Postgres process and the Python web server within a single container[cite: 49].

### **Step 6: Deployment (`openenv push`)**
Once local tests pass:
1.  [cite_start]Initialize the HF Space with the `openenv` tag[cite: 43].
2.  [cite_start]Use the command `openenv push --repo-id your-username/db-perf-env` to upload the code and trigger the automated build[cite: 17].
3.  [cite_start]Verify the `/health` and `/tasks` endpoints are live[cite: 114, 130].

### **Step 7: The Baseline Inference Script**
[cite_start]The final requirement is a script that proves an LLM can actually solve these tasks[cite: 38, 39, 40].
* We will write a Python script using the `openai` client.
* It will pull the "Slow Query" from the environment's observation, ask a model (like GPT-4o or Claude) for an optimization, and call `env.step()` to apply it.
* [cite_start]The script must output the final 0.0-1.0 score for all three tasks to demonstrate reproducibility[cite: 40, 128].

---

### **Projected Success Metrics**
| Requirement | Strategy |
| :--- | :--- |
| **Real-world Utility** | [cite_start]Direct simulation of a Junior DBA/Performance Engineer role[cite: 57, 58]. |
| **Reward Shaping** | [cite_start]Signals based on "milliseconds saved" rather than just a binary "fast/slow"[cite: 36, 66]. |
| **Deterministic** | [cite_start]Database execution times are measured in a controlled, isolated Docker environment[cite: 34, 62]. |




Why this implementation wins:

Deterministic Latency: 

By using EXPLAIN ANALYZE, we get the execution time directly from the database engine rather than measuring "wall-clock" time in Python, which can be noisy.Partial Progress Reward: The reward is a continuous value based on the percentage of speedup:$$Reward = \max\left(0, \frac{\text{Initial Latency} - \text{Current Latency}}{\text{Initial Latency}}\right)$$This provides "richer gradient information" for the agent.Safety/Realism: We use SQLAlchemy and psycopg2, which are professional-grade Python database tools.