# ── Stage 1: builder ─────────────────────────────────────────────────
FROM python:3.12-slim AS builder

# Install uv
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

WORKDIR /app

# Enable uv to use system Python and cache efficiently
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never

# Copy dependency manifests first (layer cache)
COPY pyproject.toml uv.lock* ./

# Install dependencies into /app/.venv (without project source)
RUN uv sync --frozen --no-install-project --no-dev

# Copy project source
COPY src/ ./src/

# Install the project itself
RUN uv sync --frozen --no-dev

# ── Stage 2: runtime ─────────────────────────────────────────────────
FROM python:3.12-slim

# System libraries required by opencv-headless
RUN apt-get update && apt-get install -y --no-install-recommends \
    libglib2.0-0 \
    libsm6 \
    libxext6 \
    libxrender1 \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Copy the pre-built venv and source from builder
COPY --from=builder /app/.venv /app/.venv
COPY --from=builder /app/src   /app/src

# Activate venv by prepending it to PATH
ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONPATH=/app \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

EXPOSE 7860

COPY entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

ENTRYPOINT ["/entrypoint.sh"]
CMD ["python", "src/app.py"]
