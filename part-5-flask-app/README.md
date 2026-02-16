# Part 5: Dockerize a Flask Application

In this part, we take a real Python web application and run it inside a Docker container. No need to install Python on your machine. No need to worry about versions or dependencies. Docker handles everything.

---

## What We're Building

We are building a **Python Flask web app** that runs entirely inside Docker.

**What is Flask?** Flask is a lightweight web framework for Python. It lets you create web pages and APIs (endpoints that return data) with very little code. Think of it as a simple way to make Python talk to web browsers. If you have never used Flask before, don't worry -- you will understand everything by the end of this part.

Our app has three pages:
- A **home page** with a nice design showing the server time
- An **about page** that returns JSON data (like an API)
- A **greeting page** that says hello to any name you put in the URL

---

## Project Structure

```
part-5-flask-app/
├── app.py               # The Flask application (main Python file)
├── requirements.txt     # List of Python packages Flask needs
├── templates/
│   └── index.html       # HTML template for the home page
├── Dockerfile           # Instructions to build the Docker image
├── .dockerignore        # Files Docker should ignore
└── README.md            # You are here
```

---

## Understanding the Code

### app.py -- The Flask Application

This is the heart of our project. Let's walk through what each part does.

```python
from flask import Flask, render_template, jsonify
from datetime import datetime

app = Flask(__name__)
```

- We import Flask and some helper functions.
- `Flask(__name__)` creates our app. The `__name__` variable helps Flask find the `templates` folder.

```python
@app.route("/")
def home():
    current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    return render_template("index.html", current_time=current_time)
```

- `@app.route("/")` means: when someone visits the root URL (`http://localhost:5000/`), run this function.
- We get the current time and pass it to the HTML template.
- `render_template("index.html", ...)` looks in the `templates/` folder for `index.html` and fills in any variables.

```python
@app.route("/about")
def about():
    return jsonify({"app": "Flask Docker Demo", "version": "1.0", "docker": True})
```

- Visiting `/about` returns JSON data. This is how APIs work -- they return data instead of HTML pages.

```python
@app.route("/greet/<name>")
def greet(name):
    return f"Hello, {name}! Welcome to Docker!"
```

- The `<name>` part is a **variable**. Whatever you put in the URL gets captured.
- Visit `/greet/Alice` and you get `Hello, Alice! Welcome to Docker!`
- Visit `/greet/Docker` and you get `Hello, Docker! Welcome to Docker!`

```python
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
```

- This starts the Flask server.
- **`host="0.0.0.0"` is critical for Docker.** By default Flask only listens on `127.0.0.1` (localhost inside the container). That means only processes inside the container can reach it -- your browser on the host machine cannot. Setting `0.0.0.0` tells Flask to accept connections from any network interface, which includes traffic coming in from the Docker port mapping.

### requirements.txt -- Python Dependencies

```
flask==3.1.1
```

This file lists every Python package our app needs. When we run `pip install -r requirements.txt`, pip reads this file and installs Flask version 3.1.1 (and all of its own dependencies automatically).

**Why pin the version?** Writing `flask==3.1.1` instead of just `flask` makes sure everyone gets the exact same version. If a new Flask version comes out with breaking changes, your app still works because Docker installs the version you specified.

### templates/index.html -- The Home Page Template

Flask uses a template engine called **Jinja2**. It lets you put Python-like code inside HTML.

For example, in our template:
```html
<strong>Server Time:</strong> {{ current_time }}
```

The `{{ current_time }}` part gets replaced with the actual time value that `app.py` passes in. When Flask renders the template, it substitutes all `{{ }}` blocks with real data.

Our template has all CSS written directly inside a `<style>` tag (inline CSS). This keeps things simple -- no separate CSS file to worry about.

---

## Understanding the Dockerfile

Here is the complete Dockerfile with a plain-English explanation of every line.

### Line by line:

```dockerfile
FROM python:3.11-slim
```

**Why `python:3.11-slim` and not `python:3.11`?**

| Image | Size | Contains |
|-------|------|----------|
| `python:3.11` | ~900 MB | Full Debian OS, compilers, dev tools, everything |
| `python:3.11-slim` | ~150 MB | Minimal Debian, just enough to run Python |

For a simple Flask app, we do not need compilers or dev tools. The slim image is 6x smaller, downloads faster, and has a smaller attack surface (fewer programs = fewer security risks). Always start with `slim`. Only switch to the full image if a package fails to install because it needs a C compiler.

```dockerfile
WORKDIR /app
```

Sets the working directory inside the container to `/app`. Every command after this runs inside `/app`. If the folder does not exist, Docker creates it.

```dockerfile
COPY requirements.txt .
```

**Why copy `requirements.txt` BEFORE the rest of the code?**

This is the **layer caching trick** -- one of the most important Docker optimization techniques. Here is how it works:

Docker builds images in **layers**. Each instruction (`FROM`, `COPY`, `RUN`, etc.) creates one layer. Docker **caches** these layers. If nothing changed in a layer, Docker reuses the cached version instead of rebuilding it.

```
WITHOUT the trick (slow rebuilds):
┌──────────────────────────────────┐
│  COPY . .                        │ <-- You change app.py
│  RUN pip install -r req...       │ <-- pip runs AGAIN (slow!)
└──────────────────────────────────┘
     Every code change = reinstall all packages

WITH the trick (fast rebuilds):
┌──────────────────────────────────┐
│  COPY requirements.txt .         │ <-- Did NOT change
│  RUN pip install -r req...       │ <-- CACHED! (skip, fast)
│  ─ ─ ─ ─ cache boundary ─ ─ ─ ─ │
│  COPY . .                        │ <-- Changed? Rebuild from here
└──────────────────────────────────┘
     Code change = only re-copy files (seconds, not minutes)
```

**Rule of thumb:** Copy things that change LESS OFTEN first, things that change MORE OFTEN last.

```dockerfile
RUN pip install --no-cache-dir -r requirements.txt
```

**What does `--no-cache-dir` do?**

Normally pip saves downloaded packages in a cache folder so future installs are faster. But inside a Docker image, there is no "future install" -- the image is built once. Keeping that cache just wastes space. `--no-cache-dir` says "don't save the downloads" and keeps the image smaller.

```dockerfile
COPY . .
```

Now copy the rest of the application code (app.py, templates/, etc.) into `/app` inside the container.

```dockerfile
EXPOSE 5000
```

**EXPOSE vs the `-p` flag:**

| | What it does |
|---|---|
| `EXPOSE 5000` in Dockerfile | Documentation only. Like a comment saying "this app uses port 5000." Does NOT actually open the port. |
| `-p 5000:5000` in `docker run` | Actually maps port 5000 on your computer to port 5000 in the container. This is what makes it accessible. |

You need BOTH: `EXPOSE` for documentation, `-p` for it to actually work.

```dockerfile
ENV FLASK_APP=app.py
```

Sets an environment variable inside the container. Flask uses `FLASK_APP` to know which file is the main application.

```dockerfile
CMD ["python", "app.py"]
```

**Exec form vs Shell form:**

| Form | Syntax | How it runs |
|------|--------|-------------|
| Exec form | `CMD ["python", "app.py"]` | Runs `python app.py` directly as PID 1 |
| Shell form | `CMD python app.py` | Runs `/bin/sh -c "python app.py"` (extra shell wrapper) |

Always use **exec form** (the one with square brackets). It runs the process directly without a shell wrapper, which means:
- `docker stop` works properly (sends the signal directly to Python)
- No extra shell process hanging around
- Cleaner process management

---

## Step-by-Step: Build and Run

### Step 1: Open your terminal and go to this folder

```bash
cd part-5-flask-app
```

Make sure you can see `app.py`, `Dockerfile`, and `requirements.txt` when you run `ls` (or `dir` on Windows).

### Step 2: Build the Docker image

```bash
docker build -t flask-app .
```

- `docker build` -- build a new image
- `-t flask-app` -- give it the name (tag) `flask-app`
- `.` -- look for the Dockerfile in the current directory

You will see Docker execute each step: pulling the Python image, copying files, installing Flask. This first build takes a minute or two.

### Step 3: Run the container

```bash
docker run -d -p 5000:5000 --name my-flask flask-app
```

- `-d` -- run in the background (detached mode)
- `-p 5000:5000` -- map port 5000 on your computer to port 5000 inside the container
- `--name my-flask` -- give the container a friendly name
- `flask-app` -- use the image we just built

### Step 4: Test all the routes in your browser

Open your browser and visit these URLs one by one:

| URL | What you should see |
|-----|---------------------|
| [http://localhost:5000/](http://localhost:5000/) | Beautiful home page with "Welcome to Dockerized Flask!" and the server time |
| [http://localhost:5000/about](http://localhost:5000/about) | JSON data: `{"app": "Flask Docker Demo", "docker": true, "version": "1.0"}` |
| [http://localhost:5000/greet/Docker](http://localhost:5000/greet/Docker) | Text: `Hello, Docker! Welcome to Docker!` |

Try changing `Docker` in the last URL to your own name!

### Step 5: Check the container logs

```bash
docker logs my-flask
```

You will see Flask's output -- each request logged with the URL, status code, and response time.

### Step 6: Get inside the running container

```bash
docker exec -it my-flask sh
```

Now you are inside the container. Try these commands:

```bash
ls               # See your files (app.py, requirements.txt, etc.)
python --version # Check the Python version
pip list         # See installed packages (Flask and its dependencies)
cat app.py       # View your application code
exit             # Leave the container
```

### Step 7: Stop and clean up

```bash
# Stop the running container
docker stop my-flask

# Remove the container
docker rm my-flask

# (Optional) Remove the image too
docker rmi flask-app
```

---

## Running Without Docker (Comparison)

Here is how you would normally run this app WITHOUT Docker:

```bash
# Traditional way (without Docker)
# Step 1: Install Python 3.11 on your computer
# Step 2: Create a virtual environment
python -m venv venv
source venv/bin/activate       # (Linux/Mac)
# or: venv\Scripts\activate    # (Windows)
# Step 3: Install dependencies
pip install -r requirements.txt
# Step 4: Run the app
python app.py
```

And here is the Docker way:

```bash
# Docker way
# Step 1: Build
docker build -t flask-app .
# Step 2: Run
docker run -d -p 5000:5000 flask-app
```

**What Docker gives you:**
- No need to install Python on your machine
- No need to create a virtual environment
- No version conflicts with other projects
- Works the same on every computer (Windows, Mac, Linux)
- Share the image with your team -- they run ONE command and it works

---

## Layer Caching Demo

This is the best way to understand why we structured the Dockerfile the way we did. Try it yourself!

### Build 1: First time (slow)

```bash
docker build -t flask-app .
```

Watch the output. Every step says something like:
```
Step 3/8 : COPY requirements.txt .
Step 4/8 : RUN pip install --no-cache-dir -r requirements.txt
```
All steps run from scratch. This takes maybe 30-60 seconds.

### Build 2: Change app.py, then rebuild (fast!)

Open `app.py` and add a comment anywhere, like:
```python
# I changed this file!
```

Now rebuild:
```bash
docker build -t flask-app .
```

Watch the output carefully. You will see:
```
Step 3/8 : COPY requirements.txt .
 ---> Using cache                          <-- CACHED! (not rebuilt)
Step 4/8 : RUN pip install ...
 ---> Using cache                          <-- CACHED! (not rebuilt)
Step 5/8 : COPY . .
 ---> abc123def                            <-- Only this and below rebuilt
```

The pip install step was **skipped** because `requirements.txt` did not change. The rebuild takes only a few seconds.

### Build 3: Change requirements.txt, then rebuild (slow)

Add a package to `requirements.txt`:
```
flask==3.1.1
requests==2.32.3
```

Now rebuild:
```bash
docker build -t flask-app .
```

This time, the pip install step runs again because `requirements.txt` changed. The cache was **invalidated** from that point onwards.

### Why This Matters

In real projects, you change your code (app.py, templates, etc.) hundreds of times a day. You rarely change dependencies (requirements.txt). By structuring the Dockerfile this way, most rebuilds take seconds instead of minutes. Over a day of development, this saves a huge amount of time.

---

## Practice Exercises

Try these on your own to reinforce what you learned:

### Exercise 1: Add a /time route
Add a new route to `app.py` that returns the current server time as plain text. Rebuild the image and test it.

```python
@app.route("/time")
def current_time():
    from datetime import datetime
    return f"Current server time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
```

### Exercise 2: Change the home page
Edit `templates/index.html` -- change the heading text or the background colors. Rebuild and see your changes in the browser.

### Exercise 3: Run on port 8080
Run the container on port 8080 instead of 5000. You only need to change the `docker run` command (not the code):

```bash
docker run -d -p 8080:5000 --name my-flask flask-app
```

Now visit `http://localhost:8080/` in your browser. The `-p 8080:5000` means "map port 8080 on my computer to port 5000 inside the container."

### Exercise 4: Check the logs
Visit all three routes in your browser, then check the logs:

```bash
docker logs my-flask
```

Each request should appear with a timestamp, URL path, and HTTP status code (200 means success).

### Exercise 5: Stop and restart
Stop the container and start it again. Does the app still work?

```bash
docker stop my-flask
docker start my-flask
```

Visit `http://localhost:5000/` -- it should still work! The container kept its state.

### Exercise 6: Run two copies
Can you run two instances of the same app on different ports?

```bash
docker run -d -p 5000:5000 --name flask-1 flask-app
docker run -d -p 5001:5000 --name flask-2 flask-app
```

Visit both `http://localhost:5000/` and `http://localhost:5001/`. Two separate containers running the same app!

### Exercise 7: Check image size
How big is your Flask app image?

```bash
docker images flask-app
```

Compare it with what you would get if you used `python:3.11` instead of `python:3.11-slim` as the base image.

### Exercise 8: Push to Docker Hub
Push your `flask-app` image to Docker Hub so others can use it:

```bash
# Tag the image with your Docker Hub username
docker tag flask-app YOUR_USERNAME/flask-app:1.0

# Log in to Docker Hub
docker login

# Push it
docker push YOUR_USERNAME/flask-app:1.0
```

Replace `YOUR_USERNAME` with your actual Docker Hub username.

---

## What You Learned

After completing this part, you should be able to check off these items:

- [ ] What Flask is and how to create a basic Flask app with routes
- [ ] What `requirements.txt` is and why version pinning matters
- [ ] How Flask templates work (Jinja2 with `{{ variable }}` syntax)
- [ ] Why `host="0.0.0.0"` is needed for Docker
- [ ] Why we use `python:3.11-slim` instead of `python:3.11`
- [ ] The layer caching trick (copy requirements.txt first, then code)
- [ ] What `--no-cache-dir` does in pip install
- [ ] Difference between `EXPOSE` (documentation) and `-p` (actual port mapping)
- [ ] Exec form vs shell form for `CMD`
- [ ] How to build, run, inspect, and clean up a Flask container
- [ ] How Docker eliminates "works on my machine" problems

---

## Common Errors

### ModuleNotFoundError: No module named 'flask'

**Cause:** Flask is not installed. Either `requirements.txt` is missing, or the `RUN pip install` line in the Dockerfile is wrong.

**Fix:** Make sure `requirements.txt` exists in the same folder as the Dockerfile and contains `flask==3.1.1`. Make sure the Dockerfile has:
```dockerfile
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
```

### Address already in use (port 5000)

**Cause:** Something else is already using port 5000. It could be another container or another program.

**Fix:** Either stop what is using port 5000, or use a different port:
```bash
docker run -d -p 8080:5000 --name my-flask flask-app
```
Then visit `http://localhost:8080/` instead.

On Mac, AirPlay Receiver sometimes uses port 5000. Go to System Settings > General > AirDrop & Handoff and turn off AirPlay Receiver.

### TemplateNotFound: index.html

**Cause:** Flask cannot find the template file. This happens when the folder structure is wrong.

**Fix:** Make sure your folder looks like this:
```
part-5-flask-app/
├── app.py
├── templates/          <-- Must be called "templates" (exact name)
│   └── index.html      <-- Must be inside the templates folder
└── Dockerfile
```

Flask looks for a folder called `templates` (not `template`, not `Templates`) in the same directory as `app.py`.

### Site can't be reached / Connection refused

**Cause:** Flask is listening on `127.0.0.1` instead of `0.0.0.0`.

**Fix:** In `app.py`, make sure the last line is:
```python
app.run(host="0.0.0.0", port=5000)
```

Not this:
```python
app.run()  # defaults to 127.0.0.1 -- won't work in Docker!
```

`127.0.0.1` means "only accept connections from inside this machine." Inside a Docker container, "this machine" is the container itself -- your browser on the host computer cannot connect. `0.0.0.0` means "accept connections from anywhere," including from the host via Docker's port mapping.

### Container starts but immediately exits

**Cause:** There is an error in your Python code.

**Fix:** Check the logs:
```bash
docker logs my-flask
```

The error message will tell you exactly what went wrong (syntax error, import error, etc.).

---

---

## What's Next?

**Part 6** → We add a **SQLite database** and **vanilla JavaScript** to build a dynamic todo app — and learn about **Docker Volumes** to make data survive container restarts. This is where your apps start feeling real.

[Go to Part 6: Flask + JS + SQLite with Volumes →](../part-6-flask-sqlite/)

---

*Part of the [Docker from Zero to Production](../README.md) learning series.*
