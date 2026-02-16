# -------------------------------------------------
# app.py - Flask Todo App with SQLite Database
# Part 6: Flask + SQLite with Docker Volumes
# -------------------------------------------------
# This app lets you create, complete, and delete
# tasks (like a todo list). All tasks are saved in
# a SQLite database file so they survive app restarts.
#
# SQLite is a lightweight database that stores
# everything in a single file (tasks.db). No need
# to install a separate database server like MySQL
# or PostgreSQL. Python has built-in support for
# SQLite through the "sqlite3" module.
#
# KEY CONCEPT: We store the database file in
# /app/data/tasks.db (inside the container). When
# we use a Docker Volume, this folder is connected
# to storage OUTSIDE the container, so data survives
# even if we delete and recreate the container.
#
# This app has TWO sets of routes:
#   1. Form-based routes (original) - These use HTML
#      form submissions and page redirects. They
#      work without JavaScript.
#   2. API routes (new) - These return JSON and are
#      used by the JavaScript frontend for a smoother
#      experience (no page reloads). They use the
#      fetch API on the client side.
# -------------------------------------------------

import sqlite3
import os
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, jsonify

# Create the Flask application
app = Flask(__name__)

# -------------------------------------------------
# Database Configuration
# -------------------------------------------------
# The database file will live at /app/data/tasks.db
# inside the container. The /app/data/ folder is
# where we will attach a Docker Volume later.
#
# Why a separate "data" folder?
# - It keeps the database file separate from code
# - We can mount a volume to JUST this folder
# - The app code stays read-only, data stays writable
# -------------------------------------------------
DATABASE_DIR = "/app/data"
DATABASE_PATH = os.path.join(DATABASE_DIR, "tasks.db")


def get_db():
    """
    Connect to the SQLite database.

    sqlite3.connect() opens the database file. If the
    file does not exist yet, SQLite creates it automatically.

    sqlite3.Row makes rows behave like dictionaries,
    so we can access columns by name (row["title"])
    instead of by index (row[0]).
    """
    db = sqlite3.connect(DATABASE_PATH)
    db.row_factory = sqlite3.Row
    return db


def init_db():
    """
    Create the tasks table if it does not exist yet.

    This runs every time the app starts. The
    "IF NOT EXISTS" part means it won't fail if the
    table already exists -- it simply does nothing.

    Our table has 4 columns:
    - id:         Unique number for each task (auto-incremented)
    - title:      The task description (text, required)
    - done:       Is the task completed? (0 = no, 1 = yes)
    - created_at: When the task was added (automatic timestamp)
    """
    # Make sure the data directory exists
    os.makedirs(DATABASE_DIR, exist_ok=True)

    db = get_db()
    db.execute("""
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            done INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    db.commit()
    db.close()
    print(f"Database ready at {DATABASE_PATH}")


# -------------------------------------------------
# Helper function: Convert a database row to a dict
# -------------------------------------------------
# sqlite3.Row objects cannot be directly converted
# to JSON. We need to turn them into plain Python
# dictionaries first. This helper does that.
#
# We also convert the "done" field from an integer
# (0 or 1) to a proper Python boolean (True/False)
# so the JSON output looks clean: {"done": true}
# instead of {"done": 1}.
# -------------------------------------------------
def task_to_dict(task):
    """Convert a sqlite3.Row task into a JSON-friendly dictionary."""
    return {
        "id": task["id"],
        "title": task["title"],
        "done": bool(task["done"]),
        "created_at": task["created_at"]
    }


# ===================================================
# FORM-BASED ROUTES (original, work without JavaScript)
# ===================================================
# These routes use traditional HTML form submissions.
# When a user submits a form or clicks a link, the
# browser sends a request and the server responds
# with a full page redirect. This causes the entire
# page to reload every time.
#
# We keep these routes as a fallback. If someone
# has JavaScript disabled, the app still works
# through these routes.
# ===================================================


# -------------------------------------------------
# Route 1: Home page - Show all tasks
# URL: http://localhost:5000/
# Method: GET
# -------------------------------------------------
# This is the main page. It shows:
# - A form to add new tasks
# - A list of all existing tasks
# - Buttons to mark tasks done or delete them
# -------------------------------------------------
@app.route("/")
def home():
    db = get_db()
    # Fetch all tasks, newest first
    tasks = db.execute(
        "SELECT * FROM tasks ORDER BY created_at DESC"
    ).fetchall()
    db.close()

    # Count total and completed tasks for the summary
    total = len(tasks)
    done_count = sum(1 for task in tasks if task["done"])

    return render_template(
        "index.html",
        tasks=tasks,
        total=total,
        done_count=done_count
    )


# -------------------------------------------------
# Route 2: Add a new task
# URL: http://localhost:5000/add
# Method: POST (form submission)
# -------------------------------------------------
# When the user types a task in the form and clicks
# "Add Task", the browser sends a POST request here.
# We grab the task title from the form, save it to
# the database, and redirect back to the home page.
# -------------------------------------------------
@app.route("/add", methods=["POST"])
def add_task():
    # request.form["title"] gets the value from
    # the form input field named "title"
    title = request.form.get("title", "").strip()

    if title:
        db = get_db()
        db.execute("INSERT INTO tasks (title) VALUES (?)", (title,))
        db.commit()
        db.close()

    # Redirect back to the home page to see the new task.
    # redirect(url_for("home")) is safer than redirect("/")
    # because it uses the function name, not a hardcoded URL.
    return redirect(url_for("home"))


# -------------------------------------------------
# Route 3: Mark a task as done
# URL: http://localhost:5000/done/1  (where 1 is the task id)
# Method: GET
# -------------------------------------------------
# When the user clicks "Mark Done", we update the
# task's "done" column to 1 (true) in the database.
# -------------------------------------------------
@app.route("/done/<int:task_id>")
def mark_done(task_id):
    db = get_db()
    db.execute("UPDATE tasks SET done = 1 WHERE id = ?", (task_id,))
    db.commit()
    db.close()
    return redirect(url_for("home"))


# -------------------------------------------------
# Route 4: Delete a task
# URL: http://localhost:5000/delete/1  (where 1 is the task id)
# Method: GET
# -------------------------------------------------
# When the user clicks "Delete", we remove the task
# from the database entirely. This cannot be undone!
# -------------------------------------------------
@app.route("/delete/<int:task_id>")
def delete_task(task_id):
    db = get_db()
    db.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
    db.commit()
    db.close()
    return redirect(url_for("home"))


# ===================================================
# API ROUTES (new, used by JavaScript frontend)
# ===================================================
# These routes return JSON instead of HTML. They are
# called by JavaScript using the fetch API. Because
# they return data (not a full page), the browser
# can update JUST the parts of the page that changed
# without reloading everything.
#
# This is how modern web apps work:
#   1. Browser loads the page once (with HTML/CSS/JS)
#   2. JavaScript makes API calls in the background
#   3. JavaScript updates the page dynamically
#   4. No full page reloads needed!
#
# Each API route follows REST conventions:
#   GET    /api/tasks          -> list all tasks
#   POST   /api/tasks          -> create a new task
#   PUT    /api/tasks/<id>/toggle -> toggle done status
#   DELETE /api/tasks/<id>     -> delete a task
#
# REST (Representational State Transfer) is a style
# of designing APIs where:
#   - URLs represent resources (like /api/tasks)
#   - HTTP methods represent actions (GET, POST, etc.)
#   - Data is exchanged as JSON
# ===================================================


# -------------------------------------------------
# API Route 1: Get all tasks
# URL: http://localhost:5000/api/tasks
# Method: GET
# Returns: JSON array of all tasks
# -------------------------------------------------
# This is called when the JavaScript frontend needs
# to refresh the task list (for example, after adding
# a new task). It returns all tasks as a JSON array.
#
# Example response:
# {
#   "tasks": [
#     {
#       "id": 1,
#       "title": "Learn Docker",
#       "done": false,
#       "created_at": "2025-01-15 10:30:00"
#     },
#     ...
#   ]
# }
# -------------------------------------------------
@app.route("/api/tasks", methods=["GET"])
def api_get_tasks():
    db = get_db()
    tasks = db.execute(
        "SELECT * FROM tasks ORDER BY created_at DESC"
    ).fetchall()
    db.close()

    # Convert each sqlite3.Row to a dictionary, then
    # wrap them in a JSON response using jsonify().
    # jsonify() does two things:
    #   1. Converts Python dicts/lists to a JSON string
    #   2. Sets the Content-Type header to "application/json"
    return jsonify({"tasks": [task_to_dict(t) for t in tasks]})


# -------------------------------------------------
# API Route 2: Create a new task
# URL: http://localhost:5000/api/tasks
# Method: POST
# Expects: JSON body with {"title": "My new task"}
# Returns: The created task as JSON
# -------------------------------------------------
# The JavaScript frontend sends a POST request with
# a JSON body containing the task title. We save it
# to the database and return the full task object
# (including the auto-generated id and timestamp)
# so the frontend can display it immediately.
#
# request.get_json() parses the JSON body from the
# request. It returns a Python dictionary.
#
# We return a 201 status code which means "Created".
# HTTP status codes tell the client what happened:
#   200 = OK (success)
#   201 = Created (new resource was made)
#   400 = Bad Request (client sent invalid data)
#   404 = Not Found (resource does not exist)
# -------------------------------------------------
@app.route("/api/tasks", methods=["POST"])
def api_create_task():
    # Parse the JSON body from the request
    data = request.get_json()

    # Validate: make sure we got a title
    if not data or not data.get("title", "").strip():
        return jsonify({"error": "Title is required"}), 400

    title = data["title"].strip()

    db = get_db()
    cursor = db.execute(
        "INSERT INTO tasks (title) VALUES (?)", (title,)
    )
    db.commit()

    # Get the task we just created so we can return it.
    # cursor.lastrowid gives us the id of the row we
    # just inserted. We use it to fetch the full task
    # (including the auto-generated created_at timestamp).
    new_task = db.execute(
        "SELECT * FROM tasks WHERE id = ?", (cursor.lastrowid,)
    ).fetchone()
    db.close()

    # Return the created task with a 201 status code
    return jsonify({"task": task_to_dict(new_task)}), 201


# -------------------------------------------------
# API Route 3: Toggle task done status
# URL: http://localhost:5000/api/tasks/1/toggle
# Method: PUT
# Returns: The updated task as JSON
# -------------------------------------------------
# Unlike the form-based route (which only marks tasks
# as done), this API route TOGGLES the status. If a
# task is not done, it becomes done. If it is already
# done, it becomes not done. This is more useful
# because users can undo mistakes.
#
# The SQL trick here is:
#   SET done = NOT done
# In SQLite, NOT 0 = 1 and NOT 1 = 0. So this
# flips the value each time it is called.
#
# We use the PUT method because we are UPDATING an
# existing resource (changing its done status).
# -------------------------------------------------
@app.route("/api/tasks/<int:task_id>/toggle", methods=["PUT"])
def api_toggle_task(task_id):
    db = get_db()

    # First, check if the task exists
    task = db.execute(
        "SELECT * FROM tasks WHERE id = ?", (task_id,)
    ).fetchone()

    if not task:
        db.close()
        return jsonify({"error": "Task not found"}), 404

    # Toggle the done status: 0 becomes 1, 1 becomes 0
    db.execute(
        "UPDATE tasks SET done = NOT done WHERE id = ?", (task_id,)
    )
    db.commit()

    # Fetch the updated task to return it
    updated_task = db.execute(
        "SELECT * FROM tasks WHERE id = ?", (task_id,)
    ).fetchone()
    db.close()

    return jsonify({"task": task_to_dict(updated_task)})


# -------------------------------------------------
# API Route 4: Delete a task
# URL: http://localhost:5000/api/tasks/1
# Method: DELETE
# Returns: Success message as JSON
# -------------------------------------------------
# The JavaScript frontend calls this when the user
# clicks "Delete". We remove the task from the
# database and return a confirmation message.
#
# We use the DELETE HTTP method because we are
# removing a resource. This is standard REST
# convention: DELETE /resource/<id>.
# -------------------------------------------------
@app.route("/api/tasks/<int:task_id>", methods=["DELETE"])
def api_delete_task(task_id):
    db = get_db()

    # First, check if the task exists
    task = db.execute(
        "SELECT * FROM tasks WHERE id = ?", (task_id,)
    ).fetchone()

    if not task:
        db.close()
        return jsonify({"error": "Task not found"}), 404

    db.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
    db.commit()
    db.close()

    return jsonify({"message": f"Task {task_id} deleted"})


# -------------------------------------------------
# Start the Flask server
# -------------------------------------------------
# init_db() creates the table on first run.
#
# host="0.0.0.0" is REQUIRED for Docker.
# Without it, Flask only listens inside the container
# and your browser cannot reach it.
#
# debug=True gives helpful error messages and auto-
# reloads when you change code. Turn it off in
# production.
# -------------------------------------------------
if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=5000, debug=True)
