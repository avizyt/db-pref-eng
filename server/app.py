from openenv.core.env_server import create_fastapi_app
from .environment import DBPerformanceEnvironment
from models import DBPerformanceAction, DBPerformanceObservation

# This single line of code handles the entire OpenEnv API specification.
# It wires up the WebSocket handler and the HTTP endpoints required
# for 'openenv validate' to pass.
app = create_fastapi_app(
    DBPerformanceEnvironment, DBPerformanceAction, DBPerformanceObservation
)
