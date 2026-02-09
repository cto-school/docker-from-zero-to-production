# -------------------------------------------------
# Dockerfile for Part 6: Flask + SQLite with Volumes
# This builds an image for our Todo app that uses
# a SQLite database for persistent storage.
# -------------------------------------------------

# -------------------------------------------------
# STEP 1: Choose the base image
# -------------------------------------------------
# Same as Part 5: python:3.11-slim is small (~150 MB)
# and has everything we need to run Flask + SQLite.
# SQLite comes built into Python -- no extra install!
# -------------------------------------------------
FROM python:3.11-slim

# -------------------------------------------------
# STEP 2: Set the working directory
# -------------------------------------------------
WORKDIR /app

# -------------------------------------------------
# STEP 3: Create the data directory
# -------------------------------------------------
# Our SQLite database file will live in /app/data/.
# We create this folder now so it exists when the
# app starts. Later, we will mount a Docker Volume
# to this exact path to make data persistent.
#
# Why a separate data folder?
# - Code lives in /app (read-only, baked into image)
# - Data lives in /app/data (writable, on a volume)
# - This separation is a best practice
# -------------------------------------------------
RUN mkdir -p /app/data

# -------------------------------------------------
# STEP 4: Copy requirements.txt first (layer caching)
# -------------------------------------------------
# Same trick from Part 5: copy the dependency list
# first so Docker caches the pip install layer.
# If you only change app.py, pip install is skipped!
# -------------------------------------------------
COPY requirements.txt .

# -------------------------------------------------
# STEP 5: Install Python dependencies
# -------------------------------------------------
# --no-cache-dir keeps the image smaller by not
# saving pip's download cache.
# Note: We do NOT need to install SQLite because
# Python's sqlite3 module is built-in. It comes
# with every Python installation for free!
# -------------------------------------------------
RUN pip install --no-cache-dir -r requirements.txt

# -------------------------------------------------
# STEP 6: Copy the rest of the application code
# -------------------------------------------------
COPY . .

# -------------------------------------------------
# STEP 7: Tell Docker which port the app uses
# -------------------------------------------------
EXPOSE 5000

# -------------------------------------------------
# STEP 8: Declare a Volume mount point
# -------------------------------------------------
# VOLUME tells Docker: "The /app/data folder should
# be stored OUTSIDE the container's filesystem."
#
# WHAT DOES THIS MEAN?
#
# Normally, everything inside a container is
# TEMPORARY. When you remove the container (docker rm),
# ALL files inside it are deleted -- including your
# database! This is the #1 surprise for Docker
# beginners.
#
# VOLUME ["/app/data"] says: "This folder is special.
# Even if the container is deleted, keep this data."
#
# HOW IT WORKS:
#
# Without volume:
# ┌──────────────────────────────┐
# │        Container             │
# │  /app/app.py                 │
# │  /app/data/tasks.db  <-- GONE when container │
# │                           is removed!        │
# └──────────────────────────────┘
#
# With volume:
# ┌──────────────────────────────┐
# │        Container             │
# │  /app/app.py                 │
# │  /app/data/ ──────────┐     │
# └────────────────────────│─────┘
#                          │
#                  ┌───────▼───────┐
#                  │  Docker Volume │
#                  │  tasks.db      │
#                  │  (on your PC)  │
#                  └───────────────┘
#                  Survives container removal!
#
# IMPORTANT NOTES:
# - VOLUME in the Dockerfile creates an "anonymous"
#   volume if you don't specify one in docker run.
# - For named volumes, use -v in your docker run:
#   docker run -v todo-data:/app/data flask-todo
# - The named volume is better because you control
#   its name and can easily find it later.
# -------------------------------------------------
VOLUME ["/app/data"]

# -------------------------------------------------
# STEP 9: Set environment variable
# -------------------------------------------------
ENV FLASK_APP=app.py

# -------------------------------------------------
# STEP 10: Start the application
# -------------------------------------------------
# Exec form (with brackets) for proper signal handling.
# -------------------------------------------------
CMD ["python", "app.py"]
