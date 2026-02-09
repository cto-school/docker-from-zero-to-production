# -------------------------------------------------
# app.py - A Simple Flask API
# Part 10: Multi-stage Builds & Image Optimization
# -------------------------------------------------
# This is a small Flask API with a few endpoints.
# We use this same app with three different
# Dockerfiles (bad, good, multistage) to show how
# the Dockerfile you write affects image size,
# security, and performance -- even when the app
# code is exactly the same.
# -------------------------------------------------

from flask import Flask, jsonify
from datetime import datetime

# Create the Flask application instance.
# __name__ tells Flask where to look for resources.
app = Flask(__name__)


# -------------------------------------------------
# Route 1: Welcome page (root URL)
# Visit: http://localhost:5000/
# Returns a JSON welcome message.
# -------------------------------------------------
@app.route("/")
def home():
    return jsonify({
        "message": "Welcome to the Flask API!",
        "description": "Part 10 - Multi-stage Builds & Image Optimization",
        "endpoints": [
            "/",
            "/api/users",
            "/api/time",
            "/health"
        ]
    })


# -------------------------------------------------
# Route 2: Users API
# Visit: http://localhost:5000/api/users
# Returns a hardcoded list of dummy users.
# In a real app, this data would come from a
# database. Here we use a simple list of dicts
# to keep things focused on Docker, not databases.
# -------------------------------------------------
@app.route("/api/users")
def get_users():
    # Hardcoded list of users (dummy data).
    users = [
        {"id": 1, "name": "Alice", "role": "developer"},
        {"id": 2, "name": "Bob", "role": "designer"},
        {"id": 3, "name": "Charlie", "role": "devops"},
        {"id": 4, "name": "Diana", "role": "manager"}
    ]
    return jsonify({
        "users": users,
        "count": len(users)
    })


# -------------------------------------------------
# Route 3: Server time
# Visit: http://localhost:5000/api/time
# Returns the current server time.
# This is useful to verify that the container is
# running and responding to requests.
# -------------------------------------------------
@app.route("/api/time")
def server_time():
    now = datetime.now()
    return jsonify({
        "server_time": now.strftime("%Y-%m-%d %H:%M:%S"),
        "timezone": "UTC (container default)"
    })


# -------------------------------------------------
# Route 4: Health check
# Visit: http://localhost:5000/health
# Returns a simple "healthy" status.
#
# Health checks are important in production.
# Tools like Docker, Kubernetes, and load balancers
# call this endpoint to know if the app is alive.
# If it stops responding, they can restart the
# container automatically.
# -------------------------------------------------
@app.route("/health")
def health_check():
    return jsonify({
        "status": "healthy",
        "service": "flask-api",
        "version": "1.0.0"
    })


# -------------------------------------------------
# Start the Flask development server.
# -------------------------------------------------
# This block only runs when you execute the file
# directly with "python app.py". It does NOT run
# when gunicorn imports this file.
#
# In production, we use gunicorn (not this dev
# server). Gunicorn is a proper WSGI server that
# can handle many requests at once using multiple
# worker processes. See the Dockerfile for how
# we start gunicorn.
#
# host="0.0.0.0" is required for Docker so that
# traffic from outside the container can reach
# the app.
# -------------------------------------------------
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
