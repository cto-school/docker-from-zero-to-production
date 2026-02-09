# =============================================================================
# Part 12 - Production-Ready Dockerfile
# =============================================================================
# This Dockerfile demonstrates ALL the best practices we've learned:
#   - Multi-stage build (smaller final image)
#   - Build arguments for versioning
#   - Non-root user for security
#   - HEALTHCHECK instruction
#   - LABELs for metadata
#   - .dockerignore to exclude unnecessary files
#   - Specific base image tags (never just :latest)
#   - Minimal final image with only what's needed
# =============================================================================


# ---- Stage 1: Build Stage ----
# We install dependencies here. If we had compiled packages (like C extensions),
# we would compile them in this stage and copy only the results to the final stage.
FROM python:3.12-slim AS builder

# Set working directory for the build stage
WORKDIR /build

# Copy ONLY requirements.txt first.
# This takes advantage of Docker layer caching:
# If requirements.txt hasn't changed, Docker reuses the cached layer
# and skips the pip install step (which is slow).
COPY requirements.txt .

# Install Python dependencies into a specific directory.
# --no-cache-dir  -> Don't store pip's download cache (saves space)
# --prefix        -> Install into /build/deps so we can copy just these files
RUN pip install --no-cache-dir --prefix=/build/deps -r requirements.txt


# ---- Stage 2: Production Stage ----
# This is the final, lean image that will actually run in production.
# It contains ONLY the application code and its dependencies.
FROM python:3.12-slim

# ---------------------------------------------------------------------------
# Build arguments
# These can be set at build time:  docker build --build-arg APP_VERSION=2.0.0
# ---------------------------------------------------------------------------
ARG APP_VERSION=1.0.0

# ---------------------------------------------------------------------------
# Labels - metadata about this image
# Anyone who pulls the image can see these with:  docker inspect <image>
# These follow the OCI image spec label conventions.
# ---------------------------------------------------------------------------
LABEL maintainer="your-name@example.com"
LABEL version="${APP_VERSION}"
LABEL description="Docker Deployment Demo - Part 12 of Docker From Zero to Production"
LABEL org.opencontainers.image.source="https://github.com/yourusername/docker-from-zero-to-production"

# ---------------------------------------------------------------------------
# Environment variables
# APP_VERSION is baked into the image from the build arg.
# ENVIRONMENT defaults to "production" but can be overridden at runtime
# with:  docker run -e ENVIRONMENT=staging ...
# PYTHONUNBUFFERED=1 makes Python print output immediately (important for
# docker logs to work in real time).
# PYTHONDONTWRITEBYTECODE=1 prevents Python from writing .pyc files
# (not needed in a container).
# ---------------------------------------------------------------------------
ENV APP_VERSION=${APP_VERSION}
ENV ENVIRONMENT=production
ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1

# ---------------------------------------------------------------------------
# Create a non-root user
# SECURITY BEST PRACTICE: Never run your app as root inside a container.
# If an attacker exploits your app, they get limited permissions.
# ---------------------------------------------------------------------------
RUN groupadd --gid 1000 appuser && \
    useradd --uid 1000 --gid 1000 --create-home appuser

# Set the working directory
WORKDIR /app

# ---------------------------------------------------------------------------
# Copy dependencies from the build stage
# We only copy the installed Python packages, not pip cache or build tools.
# This keeps the final image small.
# ---------------------------------------------------------------------------
COPY --from=builder /build/deps /usr/local

# ---------------------------------------------------------------------------
# Copy application code
# We copy this AFTER dependencies so that code changes don't invalidate
# the dependency cache layer.
# ---------------------------------------------------------------------------
COPY . .

# ---------------------------------------------------------------------------
# Change ownership of app files to the non-root user
# ---------------------------------------------------------------------------
RUN chown -R appuser:appuser /app

# ---------------------------------------------------------------------------
# Switch to the non-root user
# Everything after this line runs as "appuser", not root.
# ---------------------------------------------------------------------------
USER appuser

# ---------------------------------------------------------------------------
# Expose the port
# This is documentation -- it tells people which port the app listens on.
# You still need -p 5000:5000 when running the container.
# ---------------------------------------------------------------------------
EXPOSE 5000

# ---------------------------------------------------------------------------
# Healthcheck
# Docker will run this command every 30 seconds to check if the app is alive.
# If the curl fails 3 times in a row, Docker marks the container as unhealthy.
#
#   --interval=30s   -> Check every 30 seconds
#   --timeout=10s    -> Wait up to 10 seconds for a response
#   --start-period=5s -> Give the app 5 seconds to start before checking
#   --retries=3      -> Mark unhealthy after 3 consecutive failures
# ---------------------------------------------------------------------------
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:5000/health')" || exit 1

# ---------------------------------------------------------------------------
# Start the application with gunicorn (production WSGI server)
#
#   --bind 0.0.0.0:5000  -> Listen on all interfaces, port 5000
#   --workers 2          -> 2 worker processes (adjust for your server's CPUs)
#   --access-logfile -   -> Print access logs to stdout (so docker logs works)
#   app:app              -> Module "app", Flask variable "app"
# ---------------------------------------------------------------------------
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "2", "--access-logfile", "-", "app:app"]
