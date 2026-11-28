# One image for both services; Railway gives each its own start command.

# The editor (apps/web), built to static files that the API serves at /app.
FROM node:22-slim AS web
WORKDIR /web
COPY apps/web/package.json apps/web/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY apps/web/ ./
RUN npm run build

FROM python:3.12-slim
COPY --from=ghcr.io/astral-sh/uv:0.8 /uv /uvx /bin/

WORKDIR /app
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PROJECT_ENVIRONMENT=/app/.venv \
    PYTHONUNBUFFERED=1 PATH="/app/.venv/bin:$PATH"

# The photo model (M17b): SigLIP's two towers, about 300 MB, every file checked against
# the committed lock (the build fails on a wrong file). Its own layer, downloaded again
# only when infra/models changes; outside /app, so the chown below does not copy it.
COPY infra/models/ /opt/stratum-models/src/
RUN python /opt/stratum-models/src/fetch.py /opt/stratum-models/siglip
ENV STRATUM_SIGLIP_DIR=/opt/stratum-models/siglip \
    STRATUM_SIGLIP_LOCK=/opt/stratum-models/src/siglip.lock.json

# Dependencies first, so a code change does not reinstall numpy and Pillow.
COPY pyproject.toml uv.lock ./
COPY packages/spec/pyproject.toml packages/spec/pyproject.toml
COPY apps/api/pyproject.toml apps/api/pyproject.toml
COPY apps/worker/pyproject.toml apps/worker/pyproject.toml
RUN uv sync --all-packages --frozen --no-dev --no-install-workspace

COPY . .
COPY --from=web /web/dist apps/web/dist
RUN uv sync --all-packages --frozen --no-dev \
 && useradd --create-home app && chown -R app /app
USER app

# The API by default; the worker service overrides this (infra/railway/worker.json).
# Logs as JSON on stdout, so Railway files them by level (stratum_worker/logs.py).
CMD uvicorn stratum_api.main:app --host 0.0.0.0 --port ${PORT:-8000} --proxy-headers \
    --log-config infra/uvicorn-logging.json
