# Railway service image (see plan.md, Phase 2).
#
# Python 3.15 is required: pyproject.toml declares requires-python >=3.15, and
# Railpack's default interpreter (3.13) cannot satisfy it, so the service must
# be built from this Dockerfile rather than auto-detected.
FROM python:3.15-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never

WORKDIR /app

COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

# Dependencies first, so editing source does not reinstall them.
# The dev group (pytest, ruff, boto3) is not needed to serve the API.
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

COPY . .

EXPOSE 8000

# Railway injects PORT. --no-sync keeps the environment installed above as-is
# instead of re-resolving dependencies on every container start.
CMD ["sh", "-c", "uv run --frozen --no-dev --no-sync uvicorn src.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
