FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1

WORKDIR /app

# system deps
RUN apt-get update && apt-get install -y --no-install-recommends \
    ca-certificates tzdata curl \
 && rm -rf /var/lib/apt/lists/*

# install uv
RUN curl -LsSf https://astral.sh/uv/install.sh | sh
ENV PATH="/root/.cargo/bin:${PATH}"

# copy metadata first for caching
COPY pyproject.toml uv.lock /app/

# install deps into system
RUN uv sync --frozen --no-dev --system

# copy source + configs
COPY src/ /app/src/
COPY config/ /app/config/
COPY README.md /app/

# non-root
RUN useradd -m appuser && mkdir -p /app/data && chown -R appuser:appuser /app
USER appuser

ENV PYTHONPATH=/app/src
VOLUME ["/app/data"]

CMD ["python", "-m", "gunpost_watcher.discord_app.bot"]
