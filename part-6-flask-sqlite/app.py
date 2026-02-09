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
# -------------------------------------------------

import sqlite3
import os
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for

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
