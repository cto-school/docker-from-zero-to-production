"""
Part 12 - Deployment & Best Practices
======================================
A simple Flask application used to demonstrate Docker deployment.

This app has three routes:
  /        -> Welcome page showing deployment info
  /health  -> Health check endpoint (used by Docker HEALTHCHECK)
  /info    -> JSON endpoint returning deployment details

Environment Variables:
  APP_VERSION  -> Version string displayed on the page (default: "1.0.0")
  ENVIRONMENT  -> Deployment environment name (default: "development")

In production, we run this with gunicorn (not Flask's dev server).
Command: gunicorn --bind 0.0.0.0:5000 app:app
"""

import os
import socket
from flask import Flask, render_template, jsonify

# ---------------------------------------------------------------------------
# Create the Flask application
# ---------------------------------------------------------------------------
app = Flask(__name__)

# ---------------------------------------------------------------------------
# Read configuration from environment variables.
# This is a best practice -- never hardcode config values in your code.
# Docker makes it easy to pass env vars with -e or docker-compose.yml.
# ---------------------------------------------------------------------------
APP_VERSION = os.environ.get("APP_VERSION", "1.0.0")
ENVIRONMENT = os.environ.get("ENVIRONMENT", "development")


# ---------------------------------------------------------------------------
# Route: Home Page
# Shows a friendly welcome page with version + environment info.
# The HTML template is in templates/index.html.
# ---------------------------------------------------------------------------
@app.route("/")
def home():
    return render_template(
        "index.html",
        version=APP_VERSION,
        environment=ENVIRONMENT,
        hostname=socket.gethostname(),  # container ID in Docker
    )


# ---------------------------------------------------------------------------
# Route: Health Check
# Returns a simple JSON response so Docker (or a load balancer) can verify
# the app is running. This is used by the HEALTHCHECK instruction in the
# Dockerfile and by orchestrators like Kubernetes.
#
# A healthy response = HTTP 200 + {"status": "healthy"}
# ---------------------------------------------------------------------------
@app.route("/health")
def health():
    return jsonify({
        "status": "healthy",
        "version": APP_VERSION,
    }), 200


# ---------------------------------------------------------------------------
# Route: Deployment Info
# Returns JSON with details about this running instance.
# Useful for debugging which version is deployed and on which host.
# ---------------------------------------------------------------------------
@app.route("/info")
def info():
    return jsonify({
        "app": "Docker Deployment Demo",
        "version": APP_VERSION,
        "environment": ENVIRONMENT,
        "hostname": socket.gethostname(),
    }), 200


# ---------------------------------------------------------------------------
# Run the app directly (development only).
# In production we use gunicorn instead of this built-in server.
# See the CMD instruction in the Dockerfile.
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
