# -------------------------------------------------
# app.py - A simple Flask web application
# Part 5: Dockerizing a Flask App
# -------------------------------------------------
# Flask is a lightweight Python web framework.
# It lets you create web pages and APIs with
# just a few lines of code.
# -------------------------------------------------

from flask import Flask, render_template, jsonify
from datetime import datetime

# Create a Flask application instance.
# __name__ tells Flask where to find templates
# and static files (in the same folder as this file).
app = Flask(__name__)


# -------------------------------------------------
# Route 1: Home page
# When someone visits http://localhost:5000/
# Flask will run this function and show index.html
# -------------------------------------------------
@app.route("/")
def home():
    # Get the current server time to display on the page.
    current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    # render_template looks inside the "templates" folder
    # for a file called "index.html" and sends it back.
    return render_template("index.html", current_time=current_time)


# -------------------------------------------------
# Route 2: About page (returns JSON data)
# When someone visits http://localhost:5000/about
# Flask will return JSON — useful for APIs.
# -------------------------------------------------
@app.route("/about")
def about():
    return jsonify({
        "app": "Flask Docker Demo",
        "version": "1.0",
        "docker": True
    })


# -------------------------------------------------
# Route 3: Greeting page with a dynamic name
# When someone visits http://localhost:5000/greet/Alice
# Flask captures "Alice" and passes it to the function.
# The <name> part in the URL is a variable.
# -------------------------------------------------
@app.route("/greet/<name>")
def greet(name):
    return f"Hello, {name}! Welcome to Docker!"


# -------------------------------------------------
# Start the Flask server
# -------------------------------------------------
# host="0.0.0.0" is VERY IMPORTANT for Docker.
#
# By default, Flask runs on 127.0.0.1 (localhost).
# That means it only accepts connections from INSIDE
# the container. Nobody outside can reach it.
#
# Setting host="0.0.0.0" tells Flask:
#   "Accept connections from ANY network interface"
# This lets traffic from your computer reach Flask
# running inside the Docker container.
#
# port=5000 is the default Flask port.
# debug=True gives helpful error messages during
# development (turn it off in production!).
# -------------------------------------------------
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
