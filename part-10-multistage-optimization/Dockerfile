# -------------------------------------------------
# Dockerfile - Production-Ready Multi-stage Build
# Part 10: Multi-stage Builds & Image Optimization
# -------------------------------------------------
# This is the DEFAULT Dockerfile for this project.
# It uses a multi-stage build to produce the
# smallest, most secure image possible.
#
# This is the same as Dockerfile.multistage.
# We keep it here as "Dockerfile" (no suffix) so
# that a simple "docker build ." works without
# needing the -f flag.
#
# Build it:  docker build -t flask-api .
# Run it:    docker run -d -p 5000:5000 flask-api
#
# For learning, compare this with:
#   Dockerfile.bad   - The wrong way (every mistake)
#   Dockerfile.good  - Optimized single-stage build
#   Dockerfile.multistage - This file, with extra comments
# -------------------------------------------------


# ===================================================
# STAGE 1: BUILDER
# ===================================================
# Install all Python dependencies into a virtual
# environment. Everything in this stage is temporary
# and gets thrown away -- only the virtual env
# is copied to the final stage.
#
# ANALOGY: Building a house
#   Stage 1 = Construction phase (tools, scaffolding)
#   Stage 2 = Finished house (no construction tools)
# ===================================================
FROM python:3.11-slim AS builder

WORKDIR /build

# Copy requirements first for layer caching.
# If requirements don't change, this layer is reused.
COPY requirements.txt .

# Create a virtual environment and install packages
# into it. The venv is a portable, self-contained
# folder with Python + all dependencies.
RUN python -m venv /build/venv
RUN /build/venv/bin/pip install --no-cache-dir -r requirements.txt


# ===================================================
# STAGE 2: PRODUCTION
# ===================================================
# Start fresh from a clean slim image.
# Copy ONLY what we need: the virtual env and the
# application code. Everything else is discarded.
#
#   STAGE 1 (builder)          STAGE 2 (production)
#   ┌─────────────────┐        ┌─────────────────┐
#   │ python:3.11-slim│        │ python:3.11-slim│
#   │ pip cache       │        │                 │
#   │ build tools     │        │ /app/venv/  <───── COPY --from=builder
#   │ /build/venv/ ───────────>│ app.py          │
#   │ requirements.txt│        │                 │
#   └─────────────────┘        └─────────────────┘
#        DISCARDED              FINAL IMAGE
# ===================================================
FROM python:3.11-slim AS production

WORKDIR /app

# Copy the virtual environment from the builder stage.
# This is the key multi-stage trick: --from=builder
# copies from Stage 1, not from your local machine.
COPY --from=builder /build/venv /app/venv

# Copy the application code.
COPY . .

# Add the virtual environment's bin directory to PATH
# so "gunicorn" and "python" resolve to the venv versions.
ENV PATH="/app/venv/bin:$PATH"

# Create and switch to a non-root user for security.
RUN adduser --disabled-password --gecos "" --no-create-home appuser
USER appuser

# Document the port.
EXPOSE 5000

# Start with gunicorn (production WSGI server).
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "4", "--access-logfile", "-", "app:app"]
