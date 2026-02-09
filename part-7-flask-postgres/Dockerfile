# -------------------------------------------------
# Dockerfile for Part 7: Flask + PostgreSQL App
# -------------------------------------------------
# This file tells Docker how to build an image
# for our Flask web application. The PostgreSQL
# database runs in a SEPARATE container (defined
# in docker-compose.yml), not in this image.
# -------------------------------------------------

# -------------------------------------------------
# STEP 1: Choose the base image
# -------------------------------------------------
# python:3.11-slim is a lightweight Python image.
# "slim" means it only includes what's needed to
# run Python (no compilers or extra tools).
# This keeps our image small (~150 MB vs ~900 MB).
# -------------------------------------------------
FROM python:3.11-slim

# -------------------------------------------------
# STEP 2: Set the working directory
# -------------------------------------------------
# All following commands will run inside /app.
# If /app does not exist, Docker creates it.
# -------------------------------------------------
WORKDIR /app

# -------------------------------------------------
# STEP 3: Copy requirements.txt FIRST (layer caching)
# -------------------------------------------------
# We copy requirements.txt separately BEFORE the
# rest of the code. Why? Docker caches each layer.
# If requirements.txt hasn't changed, Docker skips
# the pip install step on rebuilds (much faster!).
#
# If we copied everything at once, changing even
# one line in app.py would force a full reinstall
# of all Python packages.
# -------------------------------------------------
COPY requirements.txt .

# -------------------------------------------------
# STEP 4: Install Python dependencies
# -------------------------------------------------
# pip install reads requirements.txt and installs
# flask and psycopg2-binary (PostgreSQL driver).
#
# --no-cache-dir: Don't save pip's download cache.
#   Inside a Docker image there's no future use
#   for the cache, so this keeps the image smaller.
# -------------------------------------------------
RUN pip install --no-cache-dir -r requirements.txt

# -------------------------------------------------
# STEP 5: Copy the rest of the application code
# -------------------------------------------------
# Now we copy app.py, templates/, and everything
# else into the container. This layer rebuilds
# whenever you change your code, but the pip
# install layer above stays cached (fast!).
# -------------------------------------------------
COPY . .

# -------------------------------------------------
# STEP 6: Document which port the app uses
# -------------------------------------------------
# EXPOSE is documentation. It tells anyone reading
# this Dockerfile: "The app listens on port 5000."
# It does NOT actually open the port -- you still
# need the "ports" section in docker-compose.yml
# or -p flag with docker run.
# -------------------------------------------------
EXPOSE 5000

# -------------------------------------------------
# STEP 7: Set the startup command
# -------------------------------------------------
# When the container starts, run "python app.py".
# This starts our Flask web server.
#
# We use exec form ["python", "app.py"] instead
# of shell form (CMD python app.py) because:
# - Exec form runs the process directly as PID 1
# - It handles shutdown signals (Ctrl+C) properly
# - The container stops cleanly and quickly
# -------------------------------------------------
CMD ["python", "app.py"]
