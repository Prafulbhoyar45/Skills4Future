# ─────────────────────────────────────────────────────────────
# server/Dockerfile — multi-stage (SIDA §6 container security).
# Secure defaults: pinned base, non-root user, no secrets baked, minimal surface.
# Phase 2.1: builds the engineering-platform package. No web server process is
# started yet (no FastAPI app until the Backend phase). The prod stage entrypoint
# is a placeholder that will be replaced by `uvicorn app.main:app` in that phase.
# ─────────────────────────────────────────────────────────────

# ---- Base ----
FROM python:3.14-slim AS base
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1
WORKDIR /app

# ---- Builder ----
FROM base AS builder
COPY pyproject.toml ./
# Install RUNTIME deps + the 'ingestion-pdf' runtime extra (pypdf / python-docx / python-pptx).
# These power the Document-Intelligence upload feature (PDF/DOCX/PPTX). They are a runtime
# dependency, NOT dev tooling, so the production image must include them — omitting them makes
# Ask-PDF crash on non-plaintext uploads. Dev-only tooling ([dev]) is still excluded from prod.
RUN pip install --upgrade pip && pip install ".[ingestion-pdf]"

# ---- Development image (includes dev tooling; used by docker-compose app profile) ----
FROM base AS development
COPY pyproject.toml ./
# Deployment fix (Verification Sprint): the knowledge bootstrap (scripts/bootstrap_kb.sh,
# shipped in this image) ingests committed PDFs via the PdfConnector, which requires the
# 'ingestion-pdf' extra (pypdf). Without it the bootstrap fails immediately with
# "PdfConnector requires the 'ingestion-pdf' extra". Include it here.
RUN pip install --upgrade pip && pip install -e ".[dev,ingestion-pdf]"
COPY . .
# Non-root
RUN useradd --create-home --uid 10001 appuser && chown -R appuser /app
USER appuser
# Health: hit the liveness endpoint (Phase 2.3 — app now serves HTTP).
HEALTHCHECK --interval=30s --timeout=5s --retries=3 \
  CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://localhost:8000/health/live').status==200 else 1)" || exit 1
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]

# ---- Production image (minimal, non-root) ----
FROM base AS production
COPY --from=builder /usr/local/lib/python3.12/site-packages /usr/local/lib/python3.12/site-packages
COPY --from=builder /usr/local/bin /usr/local/bin
COPY app ./app
RUN useradd --create-home --uid 10001 appuser && chown -R appuser /app
USER appuser
HEALTHCHECK --interval=30s --timeout=5s --retries=3 \
  CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://localhost:8000/health/live').status==200 else 1)" || exit 1
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
