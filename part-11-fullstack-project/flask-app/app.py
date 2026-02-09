# -------------------------------------------------
# app.py - Flask Notes/Blog Application
# Part 11: Full-Stack Docker Project
# Flask + PostgreSQL + Nginx Reverse Proxy
# -------------------------------------------------
# This is a complete Notes/Blog application with:
#   - HTML pages (server-side rendered with Jinja2)
#   - JSON API endpoints (for programmatic access)
#   - PostgreSQL database for persistent storage
#   - Health check endpoint for Docker monitoring
#
# ARCHITECTURE:
#   User -> Nginx (port 80) -> Flask/Gunicorn (port 5000) -> PostgreSQL (port 5432)
#
# In production, Nginx sits in front of Flask as a
# "reverse proxy." Flask never faces the internet
# directly. This is how real applications are deployed.
#
# This app runs behind Gunicorn (a production WSGI
# server) instead of Flask's built-in dev server.
# Gunicorn can handle many requests at once, while
# Flask's dev server can only handle one at a time.
# -------------------------------------------------

import os
import time
from datetime import datetime

# Flask is our web framework
from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    jsonify
)

# psycopg2 is the most popular Python library for
# connecting to PostgreSQL. We use psycopg2-binary
# which comes pre-compiled (no extra system libs needed).
import psycopg2
from psycopg2.extras import RealDictCursor

# -------------------------------------------------
# Create the Flask application
# -------------------------------------------------
app = Flask(__name__)

# -------------------------------------------------
# Database Configuration (from Environment Variables)
# -------------------------------------------------
# We read ALL database settings from environment
# variables. This follows the "12-Factor App" methodology:
#   - No hardcoded passwords in source code
#   - Same code runs in dev, staging, production
#   - Docker Compose passes these via env_file
#
# The .env file contains values like:
#   DB_HOST=db        (service name in docker-compose)
#   DB_PORT=5432      (PostgreSQL default port)
#   DB_NAME=notesdb   (our database name)
#   DB_USER=notesuser (our database user)
#   DB_PASSWORD=notespass123
# -------------------------------------------------
DB_HOST = os.environ.get("DB_HOST", "db")
DB_PORT = os.environ.get("DB_PORT", "5432")
DB_NAME = os.environ.get("DB_NAME", "notesdb")
DB_USER = os.environ.get("DB_USER", "notesuser")
DB_PASSWORD = os.environ.get("DB_PASSWORD", "notespass123")


def get_db_connection():
    """
    Create and return a new connection to PostgreSQL.

    Each request gets its own connection. We use
    RealDictCursor so query results come back as
    dictionaries (e.g., row["title"]) instead of
    tuples (e.g., row[0]). Much easier to work with.

    In Docker Compose, DB_HOST is the service name "db".
    Docker's internal DNS resolves "db" to the IP address
    of the PostgreSQL container automatically.
    """
    conn = psycopg2.connect(
        host=DB_HOST,
        port=DB_PORT,
        database=DB_NAME,
        user=DB_USER,
        password=DB_PASSWORD
    )
    return conn


def wait_for_db(max_retries=30, delay=2):
    """
    Wait for PostgreSQL to be ready before starting the app.

    WHY IS THIS NEEDED?
    When Docker Compose starts all three containers (Nginx,
    Flask, PostgreSQL), they start almost simultaneously.
    But PostgreSQL needs a few seconds to initialize its
    data files, create users, and start accepting connections.
    Flask starts much faster and might try to connect before
    PostgreSQL is ready, causing a "Connection refused" error.

    SOLUTION: We use a retry loop. Try to connect, and if it
    fails, wait a few seconds and try again. This is called
    the "retry pattern" and is standard practice in
    microservices architecture.

    Even though docker-compose has depends_on with a health
    check, this retry logic provides an extra safety net.

    Parameters:
        max_retries (int): Maximum number of connection attempts (default: 30)
        delay (int): Seconds to wait between attempts (default: 2)
    """
    print(f"Waiting for PostgreSQL at {DB_HOST}:{DB_PORT}...")

    for attempt in range(1, max_retries + 1):
        try:
            # Try to open a connection to PostgreSQL
            conn = psycopg2.connect(
                host=DB_HOST,
                port=DB_PORT,
                database=DB_NAME,
                user=DB_USER,
                password=DB_PASSWORD
            )
            # If we get here, connection succeeded!
            conn.close()
            print(f"PostgreSQL is ready! (connected on attempt {attempt})")
            return True
        except psycopg2.OperationalError:
            # Connection failed -- PostgreSQL is not ready yet
            print(
                f"  Attempt {attempt}/{max_retries}: PostgreSQL not ready. "
                f"Retrying in {delay}s..."
            )
            time.sleep(delay)

    # All retries exhausted -- raise an error so the container exits
    # Docker will restart the container (restart: always) and it
    # will try again.
    raise Exception(
        f"Could not connect to PostgreSQL after {max_retries} attempts. "
        f"Is the database container running? Check with: docker compose ps"
    )


def init_db():
    """
    Create the notes table if it does not already exist.

    This runs once when the application starts. The
    IF NOT EXISTS clause means it's safe to run multiple
    times -- it won't error if the table already exists.

    Table schema:
        id         - Auto-incrementing primary key (SERIAL)
        title      - Note title, up to 200 characters, required
        content    - Note body text, unlimited length, required
        author     - Who wrote the note, up to 100 characters, required
        created_at - Timestamp when the note was created (auto-set)

    SERIAL in PostgreSQL automatically generates a unique
    incrementing integer for each new row (1, 2, 3, ...).
    DEFAULT NOW() sets the timestamp to the current time
    when a row is inserted.
    """
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS notes (
            id SERIAL PRIMARY KEY,
            title VARCHAR(200) NOT NULL,
            content TEXT NOT NULL,
            author VARCHAR(100) NOT NULL,
            created_at TIMESTAMP DEFAULT NOW()
        )
    """)
    # commit() saves the changes to the database
    conn.commit()
    cur.close()
    conn.close()
    print("Notes table is ready!")


# -------------------------------------------------
# Route 1: Home Page - Show all notes
# URL: http://localhost/ (through Nginx)
# Method: GET
# -------------------------------------------------
# Displays a page with:
#   - A form to add new notes
#   - All existing notes as cards
#   - Delete button on each card
# Notes are ordered newest-first.
# -------------------------------------------------
@app.route("/")
def home():
    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)

    # Fetch all notes, newest first
    cur.execute("SELECT * FROM notes ORDER BY created_at DESC")
    notes = cur.fetchall()

    cur.close()
    conn.close()

    # Pass notes to the template for rendering
    return render_template("index.html", notes=notes, total=len(notes))


# -------------------------------------------------
# Route 2: Add a new note (form submission)
# URL: http://localhost/add
# Method: POST
# -------------------------------------------------
# The HTML form on the home page submits here.
# We read the form data, validate it, insert into
# the database, and redirect back to the home page.
#
# request.form.get() reads values from the submitted
# HTML form. We use .strip() to remove extra whitespace.
# -------------------------------------------------
@app.route("/add", methods=["POST"])
def add_note():
    # Read form values
    title = request.form.get("title", "").strip()
    content = request.form.get("content", "").strip()
    author = request.form.get("author", "").strip()

    # Only add the note if all required fields are provided
    if title and content and author:
        conn = get_db_connection()
        cur = conn.cursor()

        # IMPORTANT: Always use %s placeholders for user input.
        # Never put user input directly into SQL strings!
        # This prevents SQL injection attacks.
        cur.execute(
            "INSERT INTO notes (title, content, author) VALUES (%s, %s, %s)",
            (title, content, author)
        )

        conn.commit()
        cur.close()
        conn.close()

    # Redirect back to the home page to see the new note
    # (Post/Redirect/Get pattern prevents duplicate submissions)
    return redirect(url_for("home"))


# -------------------------------------------------
# Route 3: View a single note
# URL: http://localhost/note/1 (where 1 is the note id)
# Method: GET
# -------------------------------------------------
# Shows the full content of a single note on its own
# page. Useful for long notes that are truncated on
# the home page.
# -------------------------------------------------
@app.route("/note/<int:note_id>")
def view_note(note_id):
    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)

    # Fetch the specific note by its id
    cur.execute("SELECT * FROM notes WHERE id = %s", (note_id,))
    note = cur.fetchone()

    cur.close()
    conn.close()

    # If the note doesn't exist, show a 404 error
    if note is None:
        return "Note not found", 404

    return render_template("note.html", note=note)


# -------------------------------------------------
# Route 4: Delete a note
# URL: http://localhost/delete/1 (where 1 is the note id)
# Method: GET
# -------------------------------------------------
# Removes a note from the database permanently.
# After deleting, redirects back to the home page.
# -------------------------------------------------
@app.route("/delete/<int:note_id>")
def delete_note(note_id):
    conn = get_db_connection()
    cur = conn.cursor()

    # Delete the note with the given id
    cur.execute("DELETE FROM notes WHERE id = %s", (note_id,))

    conn.commit()
    cur.close()
    conn.close()

    # Redirect back to the home page
    return redirect(url_for("home"))


# -------------------------------------------------
# Route 5: JSON API - Get all notes
# URL: http://localhost/api/notes
# Method: GET
# -------------------------------------------------
# Returns all notes as JSON data. This is useful for:
#   - Mobile apps that need to read notes
#   - Other services that consume our data
#   - Testing with curl or Postman
#
# JSON (JavaScript Object Notation) is the standard
# format for API communication. Example response:
# {
#   "total": 2,
#   "notes": [
#     {"id": 1, "title": "My Note", "author": "Alice", ...},
#     {"id": 2, "title": "Another", "author": "Bob", ...}
#   ]
# }
# -------------------------------------------------
@app.route("/api/notes", methods=["GET"])
def api_get_notes():
    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute("SELECT * FROM notes ORDER BY created_at DESC")
    notes = cur.fetchall()
    cur.close()
    conn.close()

    # Convert to JSON-serializable format
    # (datetime objects need to be converted to strings)
    notes_list = []
    for note in notes:
        notes_list.append({
            "id": note["id"],
            "title": note["title"],
            "content": note["content"],
            "author": note["author"],
            "created_at": note["created_at"].isoformat() if note["created_at"] else None
        })

    return jsonify({
        "total": len(notes_list),
        "notes": notes_list
    })


# -------------------------------------------------
# Route 6: JSON API - Create a note
# URL: http://localhost/api/notes
# Method: POST
# -------------------------------------------------
# Creates a new note from JSON data sent in the
# request body. This is for programmatic access
# (e.g., from curl, Postman, or another application).
#
# Example usage with curl:
#   curl -X POST http://localhost/api/notes \
#     -H "Content-Type: application/json" \
#     -d '{"title": "My Note", "content": "Hello!", "author": "Alice"}'
# -------------------------------------------------
@app.route("/api/notes", methods=["POST"])
def api_create_note():
    # Get JSON data from the request body
    data = request.get_json()

    # Validate that we received JSON data
    if not data:
        return jsonify({"error": "Request body must be JSON"}), 400

    # Extract fields from the JSON data
    title = data.get("title", "").strip()
    content = data.get("content", "").strip()
    author = data.get("author", "").strip()

    # Validate required fields
    if not title or not content or not author:
        return jsonify({
            "error": "Missing required fields: title, content, and author are all required"
        }), 400

    # Insert the new note into the database
    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute(
        "INSERT INTO notes (title, content, author) VALUES (%s, %s, %s) RETURNING *",
        (title, content, author)
    )
    new_note = cur.fetchone()
    conn.commit()
    cur.close()
    conn.close()

    # Return the created note as JSON with 201 Created status
    return jsonify({
        "message": "Note created successfully",
        "note": {
            "id": new_note["id"],
            "title": new_note["title"],
            "content": new_note["content"],
            "author": new_note["author"],
            "created_at": new_note["created_at"].isoformat() if new_note["created_at"] else None
        }
    }), 201


# -------------------------------------------------
# Route 7: Health Check
# URL: http://localhost/health
# Method: GET
# -------------------------------------------------
# Returns the health status of the application.
# Docker uses this endpoint to check if the container
# is healthy. If the database connection fails, the
# status will be "unhealthy."
#
# In docker-compose.yml, we define a healthcheck that
# hits this endpoint periodically. If it returns a
# non-200 response, Docker marks the container as
# unhealthy and can restart it.
# -------------------------------------------------
@app.route("/health")
def health():
    # Check if the database is reachable
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("SELECT 1")  # Simple query to test connection
        cur.close()
        conn.close()
        db_status = "connected"
    except Exception as e:
        db_status = f"error: {str(e)}"

    # Build the health response
    status = "healthy" if db_status == "connected" else "unhealthy"
    status_code = 200 if status == "healthy" else 503

    return jsonify({
        "status": status,
        "database": db_status,
        "service": "flask-notes-app",
        "timestamp": datetime.utcnow().isoformat()
    }), status_code


# -------------------------------------------------
# Application Startup
# -------------------------------------------------
# When this file is run directly (python app.py) or
# when Gunicorn imports it, we need to:
#   1. Wait for PostgreSQL to be ready (retry loop)
#   2. Create the notes table if it doesn't exist
#
# For development:
#   python app.py  (uses Flask's built-in server)
#
# For production (inside Docker):
#   gunicorn --bind 0.0.0.0:5000 app:app
#   (Gunicorn imports "app" from "app.py" and serves it)
# -------------------------------------------------

# These run when the module is first imported (by Gunicorn
# or when run directly). This ensures the database is
# ready before any requests are handled.
wait_for_db()
init_db()

if __name__ == "__main__":
    # This block only runs when you execute:
    #   python app.py
    # It does NOT run when Gunicorn imports this file.
    # (Gunicorn has its own server loop.)
    print("Starting Flask dev server on http://0.0.0.0:5000")
    print("NOTE: In production, use Gunicorn instead!")
    app.run(host="0.0.0.0", port=5000, debug=True)
