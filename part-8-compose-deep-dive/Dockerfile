# -------------------------------------------------
# Dockerfile for Part 8: Compose Deep Dive
# -------------------------------------------------
# This Dockerfile builds an image for our Flask app
# that connects to PostgreSQL and Redis.
#
# The image itself is simple -- the real magic
# happens in docker-compose.yml where we wire
# everything together.
# -------------------------------------------------

# -------------------------------------------------
# STEP 1: Start from a slim Python image
# -------------------------------------------------
# python:3.11-slim is a lightweight base image.
# It has Python installed but skips extras like
# compilers and dev tools. This keeps our image
# small (around 150 MB instead of 900 MB).
# -------------------------------------------------
FROM python:3.11-slim

# -------------------------------------------------
# STEP 2: Set the working directory
# -------------------------------------------------
# All commands from this point run inside /app.
# If /app doesn't exist, Docker creates it.
# -------------------------------------------------
WORKDIR /app

# -------------------------------------------------
# STEP 3: Copy requirements first (layer caching)
# -------------------------------------------------
# By copying requirements.txt separately and
# installing dependencies BEFORE copying the rest
# of the code, Docker can cache this layer.
#
# If you only change app.py, Docker skips the
# pip install step -- saving a lot of time.
# -------------------------------------------------
COPY requirements.txt .

# -------------------------------------------------
# STEP 4: Install Python dependencies
# -------------------------------------------------
# --no-cache-dir keeps the image smaller by not
# storing pip's download cache.
#
# psycopg2-binary needs some system libraries to
# work. The "binary" version bundles these so we
# don't need to install extra packages.
# -------------------------------------------------
RUN pip install --no-cache-dir -r requirements.txt

# -------------------------------------------------
# STEP 5: Copy the rest of the application
# -------------------------------------------------
# This includes app.py, templates/, and anything
# else in the build context.
# -------------------------------------------------
COPY . .

# -------------------------------------------------
# STEP 6: Document the port
# -------------------------------------------------
# EXPOSE is documentation -- it tells readers
# that this container listens on port 5000.
# It does NOT actually publish the port. You
# still need "ports:" in docker-compose.yml.
# -------------------------------------------------
EXPOSE 5000

# -------------------------------------------------
# STEP 7: Set the startup command
# -------------------------------------------------
# When the container starts, run our Flask app.
# Using exec form (JSON array) so that Python
# receives signals properly (e.g., docker stop
# sends SIGTERM directly to Python, not to a
# shell wrapper).
# -------------------------------------------------
CMD ["python", "app.py"]
