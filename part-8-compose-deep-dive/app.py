# -------------------------------------------------
# app.py - Flask app for Part 8: Compose Deep Dive
# -------------------------------------------------
# This app demonstrates how Docker Compose features
# work together in a real application.
#
# It connects to TWO external services:
#   1. PostgreSQL (database)
#   2. Redis (in-memory cache / counter)
#
# ALL configuration comes from environment variables.
# This is a best practice -- your code should never
# contain hardcoded passwords or hostnames. Docker
# Compose sets these variables for us.
# -------------------------------------------------

import os
import json
from flask import Flask, render_template, jsonify

# -------------------------------------------------
# psycopg2 is the most popular PostgreSQL adapter
# for Python. It lets us connect to a Postgres
# database and run SQL queries.
# -------------------------------------------------
import psycopg2

# -------------------------------------------------
# redis-py is the Python client for Redis.
# Redis is an in-memory data store -- think of it
# as a super-fast dictionary that lives outside
# your app. Perfect for counters, caches, sessions.
# -------------------------------------------------
import redis

# Create the Flask app
app = Flask(__name__)

# -------------------------------------------------
# READ ALL CONFIG FROM ENVIRONMENT VARIABLES
# -------------------------------------------------
# os.environ.get("VAR_NAME", "default_value") reads
# an environment variable. If it doesn't exist, it
# uses the default value.
#
# In Docker Compose, these variables come from:
#   - The .env file (via env_file directive)
#   - The environment: section in docker-compose.yml
#   - The host machine's environment
#
# We will learn about all of these in this part.
# -------------------------------------------------
APP_NAME = os.environ.get("APP_NAME", "ComposeApp")
APP_ENV = os.environ.get("APP_ENV", "development")
SECRET_KEY = os.environ.get("SECRET_KEY", "default-secret")
DB_HOST = os.environ.get("DB_HOST", "db")
DB_PORT = os.environ.get("DB_PORT", "5432")
DB_NAME = os.environ.get("DB_NAME", "composedb")
DB_USER = os.environ.get("DB_USER", "admin")
DB_PASSWORD = os.environ.get("DB_PASSWORD", "admin123")
REDIS_HOST = os.environ.get("REDIS_HOST", "redis")


# -------------------------------------------------
# HELPER: Get a PostgreSQL connection
# -------------------------------------------------
# We wrap this in a function because we may need
# to connect multiple times. If the database is
# not ready yet, this will raise an exception --
# that is why healthchecks are important!
# -------------------------------------------------
def get_db_connection():
    """Create and return a new PostgreSQL connection."""
    return psycopg2.connect(
        host=DB_HOST,
        port=DB_PORT,
        dbname=DB_NAME,
        user=DB_USER,
        password=DB_PASSWORD,
    )


# -------------------------------------------------
# HELPER: Get a Redis connection
# -------------------------------------------------
# Redis runs on port 6379 by default. We connect
# using the hostname "redis" which Docker Compose
# resolves to the Redis container's IP address.
# This is Docker's built-in DNS at work.
# -------------------------------------------------
def get_redis_connection():
    """Create and return a new Redis connection."""
    return redis.Redis(host=REDIS_HOST, port=6379, decode_responses=True)


# -------------------------------------------------
# HELPER: Check if PostgreSQL is reachable
# -------------------------------------------------
def check_db_health():
    """
    Try to connect to PostgreSQL and run a simple
    query. Returns True if successful, False if not.
    """
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("SELECT 1;")  # Simplest possible query
        cur.close()
        conn.close()
        return True
    except Exception:
        return False


# -------------------------------------------------
# HELPER: Check if Redis is reachable
# -------------------------------------------------
def check_redis_health():
    """
    Try to ping the Redis server.
    Returns True if successful, False if not.
    """
    try:
        r = get_redis_connection()
        r.ping()
        return True
    except Exception:
        return False


# -------------------------------------------------
# HELPER: Get the current visit counter from Redis
# -------------------------------------------------
def get_visit_count():
    """
    Read the visit counter from Redis.
    Returns the count as an integer, or 0 if Redis
    is not available.
    """
    try:
        r = get_redis_connection()
        count = r.get("visit_counter")
        return int(count) if count else 0
    except Exception:
        return 0


# ===================================================
# ROUTES
# ===================================================


# -------------------------------------------------
# Route 1: Home page -- Dashboard
# Shows app info, health status, and visit counter
# -------------------------------------------------
@app.route("/")
def home():
    # Check health of both services
    db_healthy = check_db_health()
    redis_healthy = check_redis_health()

    # Get the current visit count from Redis
    visit_count = get_visit_count()

    # Build a dictionary of non-sensitive config
    # to display on the dashboard. We do NOT show
    # SECRET_KEY or DB_PASSWORD -- never show
    # secrets in a UI!
    config = {
        "APP_NAME": APP_NAME,
        "APP_ENV": APP_ENV,
        "DB_HOST": DB_HOST,
        "DB_PORT": DB_PORT,
        "DB_NAME": DB_NAME,
        "DB_USER": DB_USER,
        "REDIS_HOST": REDIS_HOST,
    }

    return render_template(
        "index.html",
        app_name=APP_NAME,
        app_env=APP_ENV,
        db_healthy=db_healthy,
        redis_healthy=redis_healthy,
        visit_count=visit_count,
        config=config,
    )


# -------------------------------------------------
# Route 2: Health check endpoint
# Returns JSON with the health of each service.
#
# This is useful for monitoring tools and load
# balancers. They can hit /health to check if the
# app is working properly.
#
# If everything is healthy, we return HTTP 200.
# If something is down, we return HTTP 503
# (Service Unavailable).
# -------------------------------------------------
@app.route("/health")
def health():
    db_healthy = check_db_health()
    redis_healthy = check_redis_health()

    status = {
        "status": "healthy" if (db_healthy and redis_healthy) else "unhealthy",
        "services": {
            "database": "connected" if db_healthy else "disconnected",
            "redis": "connected" if redis_healthy else "disconnected",
        },
        "app_name": APP_NAME,
        "environment": APP_ENV,
    }

    # Return 200 if healthy, 503 if not
    http_status = 200 if (db_healthy and redis_healthy) else 503
    return jsonify(status), http_status


# -------------------------------------------------
# Route 3: Visit counter
# Increments a counter in Redis every time you
# visit this endpoint. This demonstrates Redis
# as a fast in-memory data store.
#
# Redis INCR command is atomic -- even if 100
# users hit this endpoint at the same time, the
# counter will be correct. No race conditions.
# -------------------------------------------------
@app.route("/counter")
def counter():
    try:
        r = get_redis_connection()

        # INCR increments the value by 1.
        # If the key doesn't exist, Redis creates it
        # with value 0 first, then increments to 1.
        count = r.incr("visit_counter")

        return jsonify({
            "visit_counter": count,
            "message": f"This page has been visited {count} times!",
        })
    except Exception as e:
        return jsonify({
            "error": "Could not connect to Redis",
            "details": str(e),
        }), 503


# -------------------------------------------------
# Route 4: API config endpoint
# Returns non-sensitive configuration as JSON.
# Useful for debugging -- you can see which
# environment variables the app is actually using.
#
# IMPORTANT: Never expose secrets (passwords, keys)
# through an API. Only show safe values.
# -------------------------------------------------
@app.route("/api/config")
def api_config():
    return jsonify({
        "APP_NAME": APP_NAME,
        "APP_ENV": APP_ENV,
        "DB_HOST": DB_HOST,
        "DB_PORT": DB_PORT,
        "DB_NAME": DB_NAME,
        "DB_USER": DB_USER,
        "REDIS_HOST": REDIS_HOST,
        # SECRET_KEY and DB_PASSWORD are NOT included!
    })


# -------------------------------------------------
# Start the Flask server
# -------------------------------------------------
# host="0.0.0.0" -- accept connections from outside
# the container (required for Docker).
#
# port=5000 -- the port Flask listens on.
#
# debug -- controlled by APP_ENV. In development
# mode we enable debug for auto-reload and better
# error messages. In production we disable it.
# -------------------------------------------------
if __name__ == "__main__":
    debug_mode = APP_ENV == "development"
    print(f"Starting {APP_NAME} in {APP_ENV} mode...")
    print(f"Database: {DB_USER}@{DB_HOST}:{DB_PORT}/{DB_NAME}")
    print(f"Redis: {REDIS_HOST}")
    app.run(host="0.0.0.0", port=5000, debug=debug_mode)
