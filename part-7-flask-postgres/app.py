# -------------------------------------------------
# app.py - Flask Book Library with PostgreSQL
# Part 7: Flask + PostgreSQL with Docker Compose
# -------------------------------------------------
# This app lets you add, view, and delete books.
# All data is stored in a PostgreSQL database
# running in a SEPARATE Docker container.
#
# In Part 6 we used SQLite (a file-based database).
# Now we upgrade to PostgreSQL, a real production
# database server. PostgreSQL runs as its own
# process (its own container), and our Flask app
# connects to it over the network.
#
# WHY POSTGRESQL INSTEAD OF SQLITE?
# - SQLite is great for small apps and learning
# - PostgreSQL handles many users at the same time
# - PostgreSQL runs as a separate server (scales better)
# - PostgreSQL is what most real apps use in production
# - PostgreSQL supports advanced features (JSON, full-text search, etc.)
#
# KEY CONCEPT: Our Flask app and PostgreSQL run in
# TWO separate containers. Docker Compose connects
# them on the same network so they can talk to each
# other using the service name as the hostname.
# -------------------------------------------------

import os
import time
import json
from datetime import datetime

# Flask is our web framework
from flask import Flask, render_template, request, redirect, url_for, jsonify

# psycopg2 is the most popular Python library for
# connecting to PostgreSQL databases. We use the
# "binary" version (psycopg2-binary) which comes
# pre-compiled so we don't need to install extra
# system libraries.
import psycopg2
from psycopg2.extras import RealDictCursor

# Create the Flask application
app = Flask(__name__)

# -------------------------------------------------
# Database Configuration (from Environment Variables)
# -------------------------------------------------
# We read database settings from ENVIRONMENT VARIABLES
# instead of hardcoding them. This is important because:
#
# 1. SECURITY: Passwords should never be in code
# 2. FLEXIBILITY: We can change settings without
#    changing code (just change the env vars)
# 3. DOCKER WAY: Docker Compose passes env vars
#    to containers, making configuration easy
#
# os.environ.get("NAME", "default") reads the
# environment variable "NAME". If it does not exist,
# it uses "default" as a fallback value.
# -------------------------------------------------
DB_HOST = os.environ.get("DB_HOST", "db")
DB_NAME = os.environ.get("POSTGRES_DB", "bookstore")
DB_USER = os.environ.get("POSTGRES_USER", "myuser")
DB_PASSWORD = os.environ.get("POSTGRES_PASSWORD", "mypassword")
DB_PORT = os.environ.get("DB_PORT", "5432")


def get_db_connection():
    """
    Create and return a connection to PostgreSQL.

    psycopg2.connect() opens a connection to the
    PostgreSQL server. We pass it:
    - host: the hostname of the database server
            (in Docker Compose, this is the service name "db")
    - database: which database to connect to
    - user: the username
    - password: the password
    - port: the port PostgreSQL listens on (default 5432)

    cursor_factory=RealDictCursor makes query results
    return as dictionaries instead of tuples. So we can
    write row["title"] instead of row[0]. Much easier
    to read and work with.
    """
    conn = psycopg2.connect(
        host=DB_HOST,
        database=DB_NAME,
        user=DB_USER,
        password=DB_PASSWORD,
        port=DB_PORT
    )
    return conn


def wait_for_db(max_retries=30, delay=2):
    """
    Wait for PostgreSQL to be ready before starting.

    WHY DO WE NEED THIS?

    When Docker Compose starts both containers, they
    start at roughly the same time. But PostgreSQL
    takes a few seconds to initialize (create files,
    set up users, etc.). Our Flask app starts faster,
    so it might try to connect BEFORE PostgreSQL is
    ready. That would cause a "Connection refused" error.

    SOLUTION: We try to connect in a loop. If it fails,
    we wait a few seconds and try again. After max_retries
    attempts, we give up and raise an error.

    This is called the "retry pattern" and is very common
    when working with multiple containers.

    Parameters:
    - max_retries: how many times to try (default: 30)
    - delay: seconds to wait between tries (default: 2)
    """
    print(f"Waiting for PostgreSQL at {DB_HOST}:{DB_PORT}...")

    for attempt in range(1, max_retries + 1):
        try:
            # Try to connect to PostgreSQL
            conn = psycopg2.connect(
                host=DB_HOST,
                database=DB_NAME,
                user=DB_USER,
                password=DB_PASSWORD,
                port=DB_PORT
            )
            conn.close()
            print(f"PostgreSQL is ready! (connected on attempt {attempt})")
            return True
        except psycopg2.OperationalError as e:
            # Connection failed - PostgreSQL is not ready yet
            print(f"Attempt {attempt}/{max_retries}: PostgreSQL not ready yet. "
                  f"Retrying in {delay} seconds...")
            time.sleep(delay)

    # If we get here, all retries failed
    raise Exception(
        f"Could not connect to PostgreSQL after {max_retries} attempts. "
        f"Check if the database container is running."
    )


def init_db():
    """
    Create the books table if it does not exist yet.

    This runs once when the app starts. The
    "IF NOT EXISTS" part means it won't cause an error
    if the table is already there -- it simply does
    nothing.

    Our books table has 5 columns:
    - id:         Unique number for each book (auto-generated)
                  SERIAL = auto-incrementing integer in PostgreSQL
    - title:      The book title (text, required)
    - author:     The book author (text, required)
    - year:       Publication year (integer, optional)
    - created_at: When the book was added to our library
                  TIMESTAMP DEFAULT NOW() = current time
    """
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS books (
            id SERIAL PRIMARY KEY,
            title VARCHAR(200) NOT NULL,
            author VARCHAR(200) NOT NULL,
            year INTEGER,
            created_at TIMESTAMP DEFAULT NOW()
        )
    """)
    conn.commit()
    cur.close()
    conn.close()
    print("Books table is ready!")


# -------------------------------------------------
# Route 1: Home page - Show all books
# URL: http://localhost:5000/
# Method: GET
# -------------------------------------------------
# This is the main page. It shows:
# - A form to add new books
# - A table of all existing books
# - A delete button for each book
# - The total number of books
# -------------------------------------------------
@app.route("/")
def home():
    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)

    # Fetch all books, newest first
    cur.execute("SELECT * FROM books ORDER BY created_at DESC")
    books = cur.fetchall()

    cur.close()
    conn.close()

    # Count total books for the summary
    total = len(books)

    return render_template("index.html", books=books, total=total)


# -------------------------------------------------
# Route 2: Add a new book
# URL: http://localhost:5000/add
# Method: POST (form submission)
# -------------------------------------------------
# When the user fills out the "Add Book" form and
# clicks submit, the browser sends a POST request
# here. We grab the book details from the form,
# save them to PostgreSQL, and redirect back to
# the home page.
# -------------------------------------------------
@app.route("/add", methods=["POST"])
def add_book():
    # request.form.get() reads values from the HTML form
    title = request.form.get("title", "").strip()
    author = request.form.get("author", "").strip()
    year = request.form.get("year", "").strip()

    # Only add the book if title and author are provided
    if title and author:
        conn = get_db_connection()
        cur = conn.cursor()

        # Use %s placeholders to prevent SQL injection
        # (never put user input directly in SQL strings!)
        # The year might be empty, so we convert it to
        # None (NULL in SQL) if it's not a valid number
        year_value = int(year) if year.isdigit() else None

        cur.execute(
            "INSERT INTO books (title, author, year) VALUES (%s, %s, %s)",
            (title, author, year_value)
        )
        conn.commit()
        cur.close()
        conn.close()

    # Redirect back to the home page to see the new book
    return redirect(url_for("home"))


# -------------------------------------------------
# Route 3: Delete a book
# URL: http://localhost:5000/delete/1  (where 1 is the book id)
# Method: GET
# -------------------------------------------------
# When the user clicks "Delete" next to a book,
# we remove it from the database. This cannot be undone!
# -------------------------------------------------
@app.route("/delete/<int:book_id>")
def delete_book(book_id):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM books WHERE id = %s", (book_id,))
    conn.commit()
    cur.close()
    conn.close()
    return redirect(url_for("home"))


# -------------------------------------------------
# Route 4: JSON API - Get all books
# URL: http://localhost:5000/api/books
# Method: GET
# -------------------------------------------------
# This returns all books as JSON data. This is useful
# if someone wants to build a mobile app or another
# frontend that reads our book data.
#
# JSON stands for JavaScript Object Notation. It's
# the standard format for sending data between
# applications. It looks like this:
# [
#   {"id": 1, "title": "Python Basics", "author": "John"},
#   {"id": 2, "title": "Docker Guide", "author": "Jane"}
# ]
# -------------------------------------------------
@app.route("/api/books")
def api_books():
    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute("SELECT * FROM books ORDER BY created_at DESC")
    books = cur.fetchall()
    cur.close()
    conn.close()

    # Convert books to a JSON-serializable format
    # (datetime objects need to be converted to strings)
    books_list = []
    for book in books:
        books_list.append({
            "id": book["id"],
            "title": book["title"],
            "author": book["author"],
            "year": book["year"],
            "created_at": book["created_at"].isoformat() if book["created_at"] else None
        })

    return jsonify({
        "total": len(books_list),
        "books": books_list
    })


# -------------------------------------------------
# Start the Flask server
# -------------------------------------------------
# 1. wait_for_db() - Wait until PostgreSQL is ready
# 2. init_db()     - Create the books table if needed
# 3. app.run()     - Start the Flask web server
#
# host="0.0.0.0" is REQUIRED for Docker.
# Without it, Flask only listens inside the container
# and your browser cannot reach it.
#
# debug=True gives helpful error messages and auto-
# reloads when you change code. In a real production
# app, you would set debug=False.
# -------------------------------------------------
if __name__ == "__main__":
    # Step 1: Wait for PostgreSQL to be ready
    wait_for_db()

    # Step 2: Create the table if it does not exist
    init_db()

    # Step 3: Start Flask
    print("Starting Flask app on http://0.0.0.0:5000")
    app.run(host="0.0.0.0", port=5000, debug=True)
