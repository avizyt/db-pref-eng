FROM python:3.12-slim

# Install PostgreSQL
RUN apt-get update && apt-get install -y postgresql postgresql-contrib && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Copy requirements and install
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy project files
COPY . .

# Initialize Postgres and set up the 'perf_db'
USER postgres
RUN /usr/lib/postgresql/15/bin/initdb -D /var/lib/postgresql/data
COPY server/pg_low_mem.conf /var/lib/postgresql/data/postgresql.conf
RUN /usr/lib/postgresql/15/bin/pg_ctl -D /var/lib/postgresql/data start && \
    psql --command "CREATE USER user WITH SUPERUSER PASSWORD 'pass';" && \
    createdb -O user perf_db && \
    /usr/lib/postgresql/15/bin/pg_ctl -D /var/lib/postgresql/data stop

USER root
# Start Postgres and FastAPI App
CMD service postgresql start && uvicorn server.app:app --host 127.0.0.1 --port 7860