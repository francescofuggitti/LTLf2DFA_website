FROM python:3.11-slim-bookworm

# Install MONA and Graphviz
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        mona \
        graphviz \
    && rm -rf /var/lib/apt/lists/*

# Install uv
COPY --from=ghcr.io/astral-sh/uv:0.13.7 /uv /uvx /bin/

WORKDIR /app

# Use the Python interpreter provided by the image
ENV UV_PYTHON_DOWNLOADS=0
ENV UV_NO_DEV=1
ENV UV_NO_CACHE=1
ENV PATH="/app/.venv/bin:$PATH"

# Install locked Python dependencies
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-install-project

# Copy application code
COPY . .

# Run as an unprivileged user
RUN useradd --create-home --uid 10001 appuser \
    && chown -R appuser:appuser /app

USER appuser

EXPOSE 8000

CMD ["gunicorn", \
     "--workers", "1", \
     "--threads", "1", \
     "--bind", "0.0.0.0:8000", \
     "--timeout", "45", \
     "ltlf2dfa_web:app"]
