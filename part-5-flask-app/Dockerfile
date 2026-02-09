# -------------------------------------------------
# Dockerfile for Part 5: Flask Application
# This file tells Docker how to build an image
# that runs our Python Flask web app.
# -------------------------------------------------

# -------------------------------------------------
# STEP 1: Choose the base image
# -------------------------------------------------
# We use python:3.11-slim instead of python:3.11
#
# python:3.11      = Full image (~900 MB). Includes
#                    compilers, dev tools, extras.
# python:3.11-slim = Slim image (~150 MB). Has only
#                    what's needed to run Python.
#
# For a simple Flask app, slim is enough and
# downloads much faster. Always start with slim
# and only switch to the full image if something
# fails to install.
# -------------------------------------------------
FROM python:3.11-slim

# -------------------------------------------------
# STEP 2: Set the working directory inside container
# -------------------------------------------------
# WORKDIR is like running "cd /app" inside the
# container. If /app doesn't exist, Docker creates
# it automatically.
#
# Every command after this line runs inside /app.
# When you do "docker exec" later, you'll land
# in /app by default.
# -------------------------------------------------
WORKDIR /app

# -------------------------------------------------
# STEP 3: Copy ONLY requirements.txt first
# -------------------------------------------------
# WHY NOT COPY EVERYTHING AT ONCE?
#
# Docker builds images in layers. Each instruction
# (FROM, COPY, RUN, etc.) creates one layer.
# Docker caches these layers. If a layer hasn't
# changed, Docker reuses it instead of rebuilding.
#
# LAYER CACHING TRICK:
#
#   If we did "COPY . ." first, then ANY change in
#   ANY file (even a typo fix in app.py) would
#   invalidate the cache and force Docker to
#   re-run "pip install" — which is slow!
#
#   By copying requirements.txt FIRST and running
#   pip install, that layer gets cached. Next time
#   we change app.py, Docker sees that
#   requirements.txt hasn't changed, skips pip
#   install, and only re-copies the app files.
#
#   BEFORE (slow rebuilds):
#   ┌─────────────────────┐
#   │ COPY . .            │ <-- any change = redo all
#   │ RUN pip install ... │ <-- runs every time (slow)
#   └─────────────────────┘
#
#   AFTER (fast rebuilds):
#   ┌──────────────────────────────┐
#   │ COPY requirements.txt .      │ <-- only changes
#   │ RUN pip install ...          │     if deps change
#   │ ─ ─ ─ cache boundary ─ ─ ─  │
#   │ COPY . .                     │ <-- code changes
#   └──────────────────────────────┘     rebuild from
#                                        here (fast!)
# -------------------------------------------------
COPY requirements.txt .

# -------------------------------------------------
# STEP 4: Install Python dependencies
# -------------------------------------------------
# pip install -r requirements.txt reads the file
# and installs every package listed in it.
#
# --no-cache-dir tells pip: "Don't save downloaded
# packages for future use." Inside a Docker image,
# there IS no future use — so caching wastes space.
# This flag keeps the image smaller.
# -------------------------------------------------
RUN pip install --no-cache-dir -r requirements.txt

# -------------------------------------------------
# STEP 5: Copy the rest of our application code
# -------------------------------------------------
# Now we copy everything else (app.py, templates/,
# and any other files). This layer will be rebuilt
# every time you change your code — but that's
# fast because pip install is already cached above.
# -------------------------------------------------
COPY . .

# -------------------------------------------------
# STEP 6: Tell Docker which port the app uses
# -------------------------------------------------
# EXPOSE is like a label. It tells anyone reading
# this Dockerfile: "The app inside listens on 5000."
#
# IMPORTANT: EXPOSE does NOT actually open the port.
# You still need -p 5000:5000 when running the
# container with "docker run". Think of it as
# documentation, not configuration.
# -------------------------------------------------
EXPOSE 5000

# -------------------------------------------------
# STEP 7: Set environment variable
# -------------------------------------------------
# ENV sets an environment variable inside the
# container. FLASK_APP tells Flask which file
# is the main application file.
# -------------------------------------------------
ENV FLASK_APP=app.py

# -------------------------------------------------
# STEP 8: Define the command to start the app
# -------------------------------------------------
# CMD tells Docker what to run when the container
# starts. Here we run "python app.py".
#
# We use the EXEC FORM: ["python", "app.py"]
# instead of the SHELL FORM: CMD python app.py
#
# Why exec form?
#   - Exec form runs the process directly (PID 1)
#   - Shell form runs via /bin/sh -c "python app.py"
#     which adds an extra shell process
#   - Exec form handles signals properly (like
#     Ctrl+C / docker stop) so the container
#     shuts down cleanly
#
# Always prefer exec form for CMD.
# -------------------------------------------------
CMD ["python", "app.py"]
