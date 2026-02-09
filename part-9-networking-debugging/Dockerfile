# -------------------------------------------------
# Dockerfile for Part 9: Networking & Debugging
# Builds a Python Flask app for exploring Docker
# networking concepts from inside a container.
# -------------------------------------------------

# -------------------------------------------------
# STEP 1: Start from Python 3.11 slim image
# -------------------------------------------------
# Slim image is ~150 MB instead of ~900 MB.
# We also install networking tools (ping, ip, nslookup)
# because they are useful for debugging and our app
# needs them to demonstrate networking concepts.
# -------------------------------------------------
FROM python:3.11-slim

# -------------------------------------------------
# STEP 2: Install networking tools for debugging
# -------------------------------------------------
# These tools are NOT included in the slim image
# but are essential for network debugging:
#   iputils-ping  -> gives us the "ping" command
#   dnsutils      -> gives us "nslookup" and "dig"
#   net-tools     -> gives us "ifconfig" and "netstat"
#   curl          -> for testing HTTP endpoints
# -------------------------------------------------
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
        iputils-ping \
        dnsutils \
        net-tools \
        curl && \
    rm -rf /var/lib/apt/lists/*

# -------------------------------------------------
# STEP 3: Set working directory
# -------------------------------------------------
WORKDIR /app

# -------------------------------------------------
# STEP 4: Copy requirements and install dependencies
# -------------------------------------------------
# Copy requirements.txt first (layer caching trick).
# If requirements.txt hasn't changed, Docker skips
# the pip install step on rebuild -- saving time.
# -------------------------------------------------
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# -------------------------------------------------
# STEP 5: Copy the rest of the application
# -------------------------------------------------
COPY . .

# -------------------------------------------------
# STEP 6: Document the port this app listens on
# -------------------------------------------------
EXPOSE 5000

# -------------------------------------------------
# STEP 7: Set environment variables
# -------------------------------------------------
ENV FLASK_APP=app.py

# -------------------------------------------------
# STEP 8: Start the Flask application
# -------------------------------------------------
# Using exec form (square brackets) so the Python
# process receives signals properly (clean shutdown).
# -------------------------------------------------
CMD ["python", "app.py"]
