# -------------------------------------------------
# Dockerfile - Multi-Stage Production Build
# Part 11: Flask Notes App
# -------------------------------------------------
# This Dockerfile uses a MULTI-STAGE BUILD:
#
#   Stage 1 (builder): Install all Python dependencies
#     into a virtual environment. This stage has all
#     the build tools needed to compile packages.
#
#   Stage 2 (production): Copy ONLY the virtual env
#     from Stage 1 into a clean, slim image. No build
#     tools, no cache files, no extra stuff.
#
# WHY MULTI-STAGE?
#   - Final image is much smaller (less disk, faster pulls)
#   - No build tools in production (smaller attack surface)
#   - Dependencies are compiled once, then just copied
#
# The final image runs as a non-root user for security
# and uses Gunicorn as the production WSGI server.
# -------------------------------------------------


# ==========================================
# STAGE 1: Builder
# ==========================================
# This stage installs all Python dependencies.
# We use the full python image (not slim) because
# some packages (like psycopg2-binary) may need
# build tools during installation.
# ==========================================
FROM python:3.11-slim AS builder

# Set the working directory inside the container
WORKDIR /app

# Copy only requirements.txt first (for better caching).
# Docker caches each layer. If requirements.txt hasn't
# changed, Docker skips reinstalling dependencies.
# This saves a LOT of time during rebuilds.
COPY requirements.txt .

# Create a virtual environment and install dependencies
# into it. We use a venv so we can copy JUST the
# installed packages to the final image cleanly.
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"
RUN pip install --no-cache-dir -r requirements.txt


# ==========================================
# STAGE 2: Production
# ==========================================
# This is the final, clean image that will actually run.
# It contains ONLY:
#   - Python runtime (slim = minimal OS packages)
#   - Our installed dependencies (from Stage 1)
#   - Our application code
#   - A non-root user for security
# ==========================================
FROM python:3.11-slim AS production

# Install only the runtime library needed by psycopg2.
# libpq5 is the PostgreSQL client library. We need it
# at runtime to connect to PostgreSQL, but we don't
# need the full build tools (libpq-dev, gcc, etc.).
RUN apt-get update && \
    apt-get install -y --no-install-recommends libpq5 curl && \
    rm -rf /var/lib/apt/lists/*

# Copy the virtual environment from the builder stage.
# This is the key step of multi-stage builds: we get
# all the installed packages without the build tools.
COPY --from=builder /opt/venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Create a non-root user for security.
# Running as root inside a container is a security risk.
# If an attacker breaks into the app, they would have
# root access to the container. By using a non-root
# user, we limit what they can do.
RUN useradd --create-home --shell /bin/bash appuser

# Set the working directory
WORKDIR /app

# Copy the application code into the image.
# This is done AFTER installing dependencies so that
# code changes don't invalidate the dependency cache.
COPY . .

# Change ownership of the app directory to our non-root user
RUN chown -R appuser:appuser /app

# Switch to the non-root user
USER appuser

# Tell Docker this container listens on port 5000.
# This is documentation only -- it doesn't actually
# open the port. The port is opened by docker-compose.
EXPOSE 5000

# Start the application with Gunicorn (production server).
#
# Gunicorn flags explained:
#   --bind 0.0.0.0:5000  : Listen on all interfaces, port 5000
#   --workers 2          : Run 2 worker processes (handles 2 requests simultaneously)
#   --timeout 120        : Kill workers that take longer than 120 seconds
#   --access-logfile -   : Print access logs to stdout (Docker captures stdout)
#   --error-logfile -    : Print error logs to stdout
#   app:app              : Import "app" object from "app.py" file
#
# WHY GUNICORN INSTEAD OF FLASK'S DEV SERVER?
#   - Flask's server handles only ONE request at a time
#   - Gunicorn handles MANY requests simultaneously (via workers)
#   - Flask's server is not designed for production load
#   - Gunicorn is battle-tested and used by thousands of production apps
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "2", "--timeout", "120", "--access-logfile", "-", "--error-logfile", "-", "app:app"]
