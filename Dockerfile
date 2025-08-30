FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1
WORKDIR /app

# OS deps
RUN apt-get update && apt-get install -y --no-install-recommends \
    ca-certificates tzdata curl \
 && rm -rf /var/lib/apt/lists/*

# Install uv (via pip = reliable on slim)
RUN python -m pip install --no-cache-dir uv

# --- Copy project FIRST so uv can build the local package (@ file:///app) ---
COPY pyproject.toml uv.lock /app/
COPY README.md /app/
COPY src/ /app/src/
COPY config/ /app/config/

# Install dependencies (and your package) from lockfile
RUN uv sync --frozen --no-dev && uv pip install --system -e .

# Runtime user + writable data dir
RUN useradd -m appuser && mkdir -p /data && chown -R appuser:appuser /app /data
USER appuser

ENV PYTHONPATH=/app/src
VOLUME ["/data"]

CMD ["python", "-m", "gunpost_watcher.discord_app.bot"]
