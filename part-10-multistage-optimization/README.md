# Part 10: Multi-stage Builds & Image Optimization

In this part, we take the same Flask API and build it three different ways to show how your Dockerfile affects image size, build speed, and security. You will see a bad Dockerfile, a good Dockerfile, and a multi-stage Dockerfile -- then compare them side by side.

---

## What We're Building

We have a simple Flask API with four endpoints:

| Endpoint | What it returns |
|----------|----------------|
| `/` | Welcome message with a list of available endpoints |
| `/api/users` | A list of dummy users (JSON) |
| `/api/time` | The current server time |
| `/health` | Health check status |

The app code is **exactly the same** in all three builds. The only thing that changes is the Dockerfile. This proves that how you write your Dockerfile matters -- a lot.

---

## Project Structure

```
part-10-multistage-optimization/
├── app.py                  # Flask API (same app for all builds)
├── requirements.txt        # Python dependencies (Flask + gunicorn)
├── Dockerfile.bad          # The WRONG way (every mistake possible)
├── Dockerfile.good         # Optimized single-stage build
├── Dockerfile.multistage   # Multi-stage build (smallest image)
├── Dockerfile              # Production-ready (same as multistage)
├── .dockerignore           # Files Docker should ignore
└── README.md               # You are here
```

---

## Why Image Size Matters

Before we look at the Dockerfiles, let's understand why image size is a big deal.

| Problem | Small Image | Large Image |
|---------|-------------|-------------|
| **Build time** | Fast (less to download/process) | Slow (more layers, more data) |
| **Push/Pull speed** | Upload and download quickly | Takes forever on slow networks |
| **Disk usage** | Uses less storage on servers | Fills up disks, especially with many versions |
| **Deploy speed** | New containers start fast | Slow rollouts in production |
| **Security** | Fewer packages = fewer vulnerabilities | More packages = more things that can be exploited |
| **Cost** | Less storage = lower cloud bills | More storage = higher bills |

**Real numbers for our app:**

| Dockerfile | Approximate Size |
|------------|-----------------|
| `Dockerfile.bad` | ~1 GB |
| `Dockerfile.good` | ~200 MB |
| `Dockerfile.multistage` | ~150 MB |

Same app. Same functionality. But the bad image is **6-7x larger** than the multi-stage image.

If you deploy 10 services and each one is 1 GB instead of 150 MB, that is 10 GB vs 1.5 GB. Multiply by multiple environments (dev, staging, production) and multiple versions, and you are wasting hundreds of gigabytes of storage and bandwidth.

---

## Our Three Dockerfiles

We have three Dockerfiles to compare:

| File | Purpose | Image Size |
|------|---------|------------|
| `Dockerfile.bad` | Shows every common mistake | ~1 GB |
| `Dockerfile.good` | Fixes all mistakes (single-stage) | ~200 MB |
| `Dockerfile.multistage` | Uses multi-stage build for minimum size | ~150 MB |
| `Dockerfile` | Production-ready default (same as multistage) | ~150 MB |

Let's walk through each one.

---

## What Makes a Bad Dockerfile?

Open `Dockerfile.bad` and follow along. Here is every mistake it makes:

### Mistake 1: Using the Full Base Image

```dockerfile
FROM python:3.11
```

The full `python:3.11` image is **~900 MB**. It includes the entire Debian operating system, C/C++ compilers, development headers, and many tools your Flask app will never use.

**Fix:** Use `python:3.11-slim` (~150 MB). It has just enough to run Python.

| Image | Size | What's Inside |
|-------|------|---------------|
| `python:3.11` | ~900 MB | Full Debian, compilers, dev tools, everything |
| `python:3.11-slim` | ~150 MB | Minimal Debian, just Python |
| `python:3.11-alpine` | ~50 MB | Alpine Linux, very minimal (can cause issues with some packages) |

### Mistake 2: Installing Unnecessary Packages

```dockerfile
RUN apt-get update && apt-get install -y vim curl wget git
```

Your Flask app does not need vim, curl, wget, or git. Each package adds megabytes and potential security vulnerabilities. If you need to debug inside a container, you can install tools temporarily -- don't bake them into the image.

### Mistake 3: Not Cleaning Up apt Cache

After `apt-get install`, Debian keeps downloaded package files in `/var/lib/apt/lists/`. This cache is useless in a Docker image but takes up 30-50 MB.

**Fix:** Add `&& rm -rf /var/lib/apt/lists/*` at the end of the `RUN` command:

```dockerfile
RUN apt-get update && apt-get install -y some-package \
    && rm -rf /var/lib/apt/lists/*
```

### Mistake 4: No WORKDIR

Without `WORKDIR`, everything runs in the root directory (`/`). This is messy and makes it hard to find your application files.

**Fix:** Always set `WORKDIR /app`.

### Mistake 5: Copying Everything at Once (No Layer Caching)

```dockerfile
COPY . /app
RUN pip install -r /app/requirements.txt
```

When you change `app.py` (which happens constantly during development), Docker sees that the `COPY` layer changed. This invalidates the cache for that layer **and every layer after it** -- including `pip install`. So pip reinstalls all packages from scratch every time you change a single line of code.

**Fix:** Copy `requirements.txt` first, install dependencies, then copy the rest:

```dockerfile
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
```

Now when you change `app.py`, Docker reuses the cached pip install layer.

```
WITHOUT layer caching trick:
┌─────────────────────────────────┐
│  COPY . .                       │ <-- Any file change = redo everything
│  RUN pip install -r req...      │ <-- Reinstalls packages every time!
└─────────────────────────────────┘

WITH layer caching trick:
┌─────────────────────────────────┐
│  COPY requirements.txt .        │ <-- Rarely changes
│  RUN pip install -r req...      │ <-- CACHED (skip, fast!)
│  ─ ─ ─ cache boundary ─ ─ ─ ─  │
│  COPY . .                       │ <-- Rebuild from here only
└─────────────────────────────────┘
```

### Mistake 6: pip Install Without --no-cache-dir

```dockerfile
RUN pip install -r /app/requirements.txt
```

Without `--no-cache-dir`, pip saves downloaded packages in `~/.cache/pip/`. Inside a Docker image, you will never run pip again, so this cache wastes 10-30 MB.

**Fix:** `pip install --no-cache-dir -r requirements.txt`

### Mistake 7: Running as Root

By default, Docker containers run as the root user. If an attacker exploits a vulnerability in your app, they get root access inside the container. Root access can sometimes be escalated to break out of the container and access the host system.

**Fix:** Create a non-root user and switch to it:

```dockerfile
RUN adduser --disabled-password --gecos "" --no-create-home appuser
USER appuser
```

### Mistake 8: Using Flask's Dev Server in Production

```dockerfile
CMD ["python", "/app/app.py"]
```

Flask's built-in server (`app.run()`) is for development only. It handles one request at a time, has no security hardening, and can crash without recovering.

**Fix:** Use gunicorn, a production WSGI server:

```dockerfile
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "4", "app:app"]
```

---

## Optimizing Step by Step

Open `Dockerfile.good` and follow along. This is the optimized single-stage version.

### Step 1: Slim Base Image

```dockerfile
FROM python:3.11-slim
```

Saves ~750 MB compared to `python:3.11`. This one change alone drops the image from ~900 MB to ~150 MB.

### Step 2: Set a Working Directory

```dockerfile
WORKDIR /app
```

Everything runs inside `/app`. Clean and organized.

### Step 3: Layer Caching Trick

```dockerfile
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
```

Requirements change rarely. App code changes constantly. Copy them separately so pip install gets cached.

### Step 4: No pip Cache

```dockerfile
RUN pip install --no-cache-dir -r requirements.txt
```

Saves 10-30 MB by skipping the pip download cache.

### Step 5: Non-root User

```dockerfile
RUN adduser --disabled-password --gecos "" --no-create-home appuser
USER appuser
```

The app runs as `appuser` with limited permissions. Much safer than root.

### Step 6: Gunicorn for Production

```dockerfile
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "4", "--access-logfile", "-", "app:app"]
```

A real production server that handles many requests in parallel.

---

## Multi-stage Builds Explained

Multi-stage builds are the most powerful Dockerfile optimization technique. Let's break it down.

### The House-Building Analogy

Imagine you are building a house:

- **Stage 1 (Construction):** You bring in heavy machinery -- cranes, cement mixers, scaffolding, lumber piles. You use all of these to build the house.
- **Stage 2 (Move-in):** The house is built. You remove ALL the construction equipment. The finished house does not include cranes or cement mixers. It's clean, small, and ready to live in.

Multi-stage Docker builds work the same way:

- **Stage 1 (builder):** You install build tools, compilers, and dependencies. You build everything you need.
- **Stage 2 (production):** You start with a clean image and copy ONLY the finished product (the compiled code or installed packages) from Stage 1. All the build tools are thrown away.

### Walking Through Dockerfile.multistage

Open `Dockerfile.multistage` and follow along.

#### Stage 1: The Builder

```dockerfile
FROM python:3.11-slim AS builder
WORKDIR /build
COPY requirements.txt .
RUN python -m venv /build/venv
RUN /build/venv/bin/pip install --no-cache-dir -r requirements.txt
```

What this does:
1. Start from `python:3.11-slim` and name this stage `builder`
2. Create a working directory `/build`
3. Copy `requirements.txt` (layer caching)
4. Create a Python virtual environment at `/build/venv`
5. Install all packages into that virtual environment

The virtual environment is a self-contained folder. It has its own Python interpreter and all installed packages. Think of it as a portable box containing everything your app needs to run.

#### Stage 2: Production

```dockerfile
FROM python:3.11-slim AS production
WORKDIR /app
COPY --from=builder /build/venv /app/venv
COPY . .
ENV PATH="/app/venv/bin:$PATH"
RUN adduser --disabled-password --gecos "" --no-create-home appuser
USER appuser
EXPOSE 5000
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "4", "--access-logfile", "-", "app:app"]
```

What this does:
1. Start from a **fresh** `python:3.11-slim` (completely clean, no leftover files from Stage 1)
2. Set working directory to `/app`
3. **`COPY --from=builder`** -- This is the key! It copies the virtual environment from Stage 1 into this stage. Nothing else from Stage 1 comes along.
4. Copy the application code from our local machine
5. Set PATH so the system finds Python and gunicorn from the virtual environment
6. Create a non-root user and switch to it
7. Start with gunicorn

### How COPY --from Works

```dockerfile
COPY --from=builder /build/venv /app/venv
```

Normal `COPY` copies files from your local machine into the image. But `COPY --from=builder` copies files **from another stage** in the same Dockerfile.

- `--from=builder` -- Look in the stage named "builder" (Stage 1)
- `/build/venv` -- Copy this folder from Stage 1
- `/app/venv` -- Put it here in Stage 2

Everything else from Stage 1 -- pip's cache, the build directory, any temporary files -- is thrown away. Only the virtual environment survives.

### What Gets Kept vs Discarded

```
STAGE 1 (builder) - TEMPORARY               STAGE 2 (production) - FINAL IMAGE
┌────────────────────────────┐              ┌────────────────────────────┐
│                            │              │                            │
│  python:3.11-slim (~150MB) │              │  python:3.11-slim (~150MB) │
│                            │              │                            │
│  /build/                   │              │  /app/                     │
│    requirements.txt        │    COPY      │    venv/          <────────── Only this
│    venv/  ─────────────────────────────>  │    app.py                  │  gets copied
│      bin/python            │              │    requirements.txt        │
│      bin/gunicorn          │              │                            │
│      lib/flask/            │              │  Non-root user (appuser)   │
│      lib/gunicorn/         │              │                            │
│                            │              └────────────────────────────┘
│  pip cache (DISCARDED)     │                     FINAL IMAGE ~150 MB
│  build artifacts (DISCARD) │
│                            │
└────────────────────────────┘
       ALL DISCARDED
```

### When to Use Multi-stage Builds

Multi-stage builds give the biggest benefit for **compiled languages**:

| Language | Without Multi-stage | With Multi-stage | Savings |
|----------|-------------------|-----------------|---------|
| Go | ~800 MB (Go compiler + binary) | ~10 MB (just the binary) | 99% |
| Java | ~600 MB (JDK + Maven + jar) | ~200 MB (JRE + jar) | 67% |
| C/C++ | ~500 MB (compiler + binary) | ~20 MB (just the binary) | 96% |
| Python | ~200 MB (single-stage good) | ~150 MB (multi-stage) | 25% |

For Python, the savings are smaller because Python is interpreted (not compiled), so you still need the Python interpreter in the final image. But multi-stage still helps by:
- Excluding pip's cache and metadata
- Keeping only the virtual environment (clean separation)
- Making it easier to add build-time dependencies without bloating the final image

For compiled languages like Go, multi-stage is essential. You compile in Stage 1, then copy just the tiny binary to Stage 2. The Go compiler (hundreds of MB) gets thrown away.

---

## Build and Compare All Three

Let's build all three images and see the size difference.

### Step 1: Open your terminal and go to this folder

```bash
cd part-10-multistage-optimization
```

Make sure you can see `app.py`, `Dockerfile`, `Dockerfile.bad`, `Dockerfile.good`, and `Dockerfile.multistage`.

### Step 2: Build all three images

```bash
# Build the BAD image
docker build -f Dockerfile.bad -t app:bad .

# Build the GOOD image (single-stage optimized)
docker build -f Dockerfile.good -t app:good .

# Build the MULTI-STAGE image
docker build -f Dockerfile.multistage -t app:multi .
```

The `-f` flag tells Docker which Dockerfile to use. Without `-f`, Docker uses the default `Dockerfile`.

### Step 3: Compare image sizes

```bash
docker images app
```

You should see something like:

```
REPOSITORY   TAG     IMAGE ID       CREATED          SIZE
app          multi   abc123def456   10 seconds ago   ~150 MB
app          good    def456abc789   30 seconds ago   ~200 MB
app          bad     789abc123def   1 minute ago     ~1.05 GB
```

**Look at that difference!** The bad image is roughly 7x larger than the multi-stage image.

### Step 4: Run any of them and test

All three images run the **exact same app**:

```bash
# Pick any one:
docker run -d -p 5000:5000 --name flask-test app:multi
```

Test all endpoints in your browser or with curl:

```bash
curl http://localhost:5000/
curl http://localhost:5000/api/users
curl http://localhost:5000/api/time
curl http://localhost:5000/health
```

### Step 5: Clean up

```bash
docker stop flask-test
docker rm flask-test
```

---

## Security Best Practices in Dockerfiles

Image optimization is not just about size. It is also about security. Here are the key practices:

### 1. Never Run as Root

Always create a non-root user:

```dockerfile
RUN adduser --disabled-password --gecos "" --no-create-home appuser
USER appuser
```

If an attacker exploits your app, they get the permissions of `appuser` (limited) instead of `root` (unlimited).

### 2. Don't Store Secrets in Images

Never put passwords, API keys, or tokens in your Dockerfile:

```dockerfile
# WRONG -- the secret is baked into the image forever
ENV DATABASE_PASSWORD=mysecretpassword

# RIGHT -- pass secrets at runtime
# docker run -e DATABASE_PASSWORD=mysecretpassword app:multi
```

Anyone who pulls your image can see environment variables set with `ENV`. Use runtime environment variables or Docker secrets instead.

### 3. Use Specific Image Tags

```dockerfile
# BAD -- :latest can change without warning
FROM python:latest

# GOOD -- pinned to a specific version
FROM python:3.11-slim
```

If you use `:latest`, your image might break tomorrow when a new version is released. Pin to a specific version so your builds are reproducible.

### 4. Scan Images for Vulnerabilities

Docker has built-in scanning tools:

```bash
# Using Docker Scout (built into Docker Desktop)
docker scout cves app:multi

# Quick overview of vulnerabilities
docker scout quickview app:multi
```

This shows you known security vulnerabilities (CVEs) in your image. Fewer packages = fewer vulnerabilities.

### 5. Keep Images Updated

Base images get security patches regularly. Rebuild your images periodically to pick up fixes:

```bash
# Pull the latest version of your base image
docker pull python:3.11-slim

# Rebuild your image (it will use the updated base)
docker build -t app:multi .
```

### 6. Use Minimal Base Images

The less software in your image, the fewer things that can be exploited:

```
python:3.11       ~900 MB   Many packages, many CVEs
python:3.11-slim  ~150 MB   Fewer packages, fewer CVEs
python:3.11-alpine ~50 MB   Minimal packages, fewest CVEs
```

Start with `slim`. Use `alpine` only if you are comfortable handling Alpine-specific issues (musl libc vs glibc, missing system libraries).

---

## Production-Ready Dockerfile Checklist

Use this checklist for every Dockerfile you write for production:

- [ ] **Slim or minimal base image** -- Use `-slim` or `-alpine`, not the full image
- [ ] **Specific version tag** -- Pin the base image version (e.g., `python:3.11-slim`, not `python:latest`)
- [ ] **Layer caching** -- Copy dependency files first, install them, then copy the rest of the code
- [ ] **No pip/apt cache** -- Use `--no-cache-dir` for pip and `rm -rf /var/lib/apt/lists/*` for apt
- [ ] **Non-root user** -- Create a user with `adduser` and switch with `USER`
- [ ] **Production server** -- Use gunicorn/uvicorn, not Flask's dev server
- [ ] **EXPOSE the port** -- Document which port the app listens on
- [ ] **.dockerignore file** -- Exclude `.git`, `__pycache__`, `.env`, `venv/`, docs, tests
- [ ] **No secrets in the image** -- Pass secrets at runtime with `-e` or Docker secrets
- [ ] **Multi-stage build** -- Use multi-stage when possible to reduce final image size
- [ ] **HEALTHCHECK instruction** -- (Optional but recommended) Let Docker monitor your app's health
- [ ] **Labels for metadata** -- (Optional) Add `LABEL` instructions for maintainer info and version

---

## Flask Dev Server vs Gunicorn

This is important enough to get its own section.

### Why Flask's Built-in Server Is NOT for Production

When you run `python app.py`, Flask starts its built-in development server. Flask's own documentation says this in big red letters:

> **Do not use the development server in a production deployment.**

Here is why:

| Feature | Flask Dev Server | Gunicorn |
|---------|-----------------|----------|
| Concurrent requests | 1 at a time (single thread) | Many at once (multiple workers) |
| Performance | Slow under load | Handles thousands of requests |
| Crash recovery | Stays dead | Auto-restarts crashed workers |
| Security | No hardening | Production-tested security |
| Purpose | Local development | Production deployment |

### What Is Gunicorn?

Gunicorn (Green Unicorn) is a **WSGI server** for Python web applications. WSGI stands for Web Server Gateway Interface -- it is the standard way Python web apps (Flask, Django) talk to web servers.

Think of it this way:
- **Flask** = Your application (the code that handles requests and returns responses)
- **Gunicorn** = The server that sits in front of Flask, receives requests from the internet, and passes them to Flask

### How Gunicorn Runs Your App

```
                    ┌─── Worker 1 (Flask app) ── handles request
                    │
Internet ── Gunicorn Master ─── Worker 2 (Flask app) ── handles request
                    │
                    ├─── Worker 3 (Flask app) ── handles request
                    │
                    └─── Worker 4 (Flask app) ── handles request
```

Gunicorn starts a **master process** that manages multiple **worker processes**. Each worker is a separate copy of your Flask app. This means 4 workers can handle 4 requests at the same time.

### The Gunicorn Command

```bash
gunicorn --bind 0.0.0.0:5000 --workers 4 --access-logfile - app:app
```

Let's break down each flag:

| Flag | Meaning |
|------|---------|
| `--bind 0.0.0.0:5000` | Listen on all network interfaces, port 5000. Required for Docker (same reason as Flask's `host="0.0.0.0"`). |
| `--workers 4` | Start 4 worker processes. Rule of thumb: `(2 x number_of_cpu_cores) + 1`. For a container with 2 cores, use 5 workers. |
| `--access-logfile -` | Print access logs to stdout (the `-` means stdout). This way `docker logs` shows every request. |
| `app:app` | First `app` = the Python file (`app.py`, without the `.py`). Second `app` = the Flask object inside that file (`app = Flask(__name__)`). |

### When Does `if __name__ == "__main__"` Run?

```python
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
```

- When you run `python app.py` directly, `__name__` is `"__main__"`, so `app.run()` executes. This starts Flask's dev server.
- When gunicorn imports `app.py`, `__name__` is `"app"` (the module name), so `app.run()` does NOT execute. Gunicorn uses the `app` object directly.

This is why we keep the `if __name__` block in our code -- it lets us run the dev server locally for testing, while gunicorn ignores it in production.

---

## Practice Exercises

### Exercise 1: Build and Compare All Three

Build all three Dockerfiles and compare their sizes:

```bash
docker build -f Dockerfile.bad -t app:bad .
docker build -f Dockerfile.good -t app:good .
docker build -f Dockerfile.multistage -t app:multi .
docker images app
```

Write down the sizes. How much larger is the bad image compared to the multi-stage image?

### Exercise 2: Inspect Layers with docker history

Docker images are made of layers. You can see every layer and its size:

```bash
docker history app:bad
docker history app:good
docker history app:multi
```

Look at the output. Which layers are the biggest? Can you identify which Dockerfile instruction created each layer?

### Exercise 3: See the Impact of .dockerignore

Try removing the `.dockerignore` file and rebuilding:

```bash
# Rename .dockerignore temporarily
mv .dockerignore .dockerignore.backup

# Rebuild
docker build -f Dockerfile.good -t app:good-no-ignore .

# Compare sizes
docker images app

# Put it back
mv .dockerignore.backup .dockerignore
```

Is there a size difference? The difference depends on what files are in your directory. In a real project with a large `.git` folder, tests, and documentation, the difference can be significant.

### Exercise 4: Fix Dockerfile.bad One Step at a Time

Start with `Dockerfile.bad` and fix one mistake at a time. Rebuild after each fix and check the size:

1. Change `FROM python:3.11` to `FROM python:3.11-slim` -- rebuild, check size
2. Remove the `apt-get install` line -- rebuild, check size
3. Add the layer caching trick (copy requirements first) -- rebuild, check size
4. Add `--no-cache-dir` to pip -- rebuild, check size
5. Add a non-root user -- rebuild, check size
6. Switch to gunicorn -- rebuild, check size

This exercise shows you exactly how much each optimization saves.

### Exercise 5: Run and Test All Endpoints

Run the multi-stage image and test every endpoint:

```bash
docker run -d -p 5000:5000 --name flask-test app:multi

# Test each endpoint
curl http://localhost:5000/
curl http://localhost:5000/api/users
curl http://localhost:5000/api/time
curl http://localhost:5000/health

# Clean up
docker stop flask-test && docker rm flask-test
```

All four endpoints should return JSON responses.

### Exercise 6: Verify You Are NOT Running as Root

One of our security fixes was creating a non-root user. Let's verify it works:

```bash
# Run the good or multi-stage image
docker run -d -p 5000:5000 --name flask-test app:multi

# Check which user the container is running as
docker exec flask-test whoami
```

You should see `appuser`, not `root`.

Now try the same with the bad image:

```bash
docker run -d -p 5001:5000 --name flask-bad app:bad
docker exec flask-bad whoami
```

This one will show `root`. That's the security risk we fixed.

```bash
# Clean up both
docker stop flask-test flask-bad && docker rm flask-test flask-bad
```

### Exercise 7: Scan for Vulnerabilities

If you have Docker Desktop, use Docker Scout to scan your images:

```bash
docker scout quickview app:bad
docker scout quickview app:multi
```

Compare the number of vulnerabilities. The bad image (with the full base image and extra packages) should have significantly more CVEs than the multi-stage image.

### Exercise 8: Build the Default Dockerfile

The `Dockerfile` (no suffix) is the production-ready default. Build it with a simple command:

```bash
docker build -t flask-api .
docker images flask-api
```

Notice you don't need the `-f` flag this time. Docker automatically uses the file named `Dockerfile`.

---

## Common Errors

### COPY --from: Stage Not Found

```
ERROR: failed to solve: failed to resolve source metadata: stage "builder" not found
```

**Cause:** The stage name in `COPY --from=builder` does not match any `FROM ... AS` line.

**Fix:** Make sure the name matches exactly:

```dockerfile
FROM python:3.11-slim AS builder     # <-- defines "builder"
...
COPY --from=builder /build/venv ...  # <-- must match exactly
```

Common mistakes: typos (`builer` instead of `builder`), wrong capitalization (`Builder` instead of `builder`).

### Permission Denied (Non-root User)

```
PermissionError: [Errno 13] Permission denied: '/app/some-file'
```

**Cause:** The app is running as `appuser` (non-root) but trying to write to a directory owned by root.

**Fix:** Make sure the `USER` instruction comes AFTER you copy files and create directories. If the app needs to write to a specific directory, change ownership before switching users:

```dockerfile
COPY . .
RUN adduser --disabled-password --gecos "" --no-create-home appuser
RUN chown -R appuser:appuser /app
USER appuser
```

### gunicorn: command not found

```
/bin/sh: gunicorn: not found
```

**Cause 1:** Gunicorn is not in `requirements.txt`. Make sure it is listed:

```
flask==3.1.1
gunicorn==23.0.0
```

**Cause 2 (multi-stage):** The PATH is not set correctly. Gunicorn is installed inside the virtual environment, and the system doesn't know to look there.

**Fix:** Add this line to your Dockerfile:

```dockerfile
ENV PATH="/app/venv/bin:$PATH"
```

### Port Already in Use

```
Error: Bind for 0.0.0.0:5000 failed: port is already allocated
```

**Cause:** Something else is already using port 5000. Maybe another container or another program.

**Fix:** Either stop what is using port 5000, or use a different port:

```bash
docker run -d -p 8080:5000 --name flask-test app:multi
```

Then visit `http://localhost:8080/` instead of `http://localhost:5000/`.

On Mac, AirPlay Receiver sometimes uses port 5000. Go to System Settings > General > AirDrop & Handoff and turn off AirPlay Receiver.

### Image Builds But Container Exits Immediately

**Cause:** There is an error in the app or the start command.

**Fix:** Check the logs:

```bash
docker logs <container_name>
```

Common issues:
- Typo in the `CMD` command
- Missing module (forgot to include it in `requirements.txt`)
- Syntax error in `app.py`

### Multi-stage Build Is Slow on First Build

**Cause:** Docker has to download the base image for each stage the first time.

**Fix:** This is normal. After the first build, Docker caches the base image layers. Subsequent builds will be fast. You can also pre-pull the base image:

```bash
docker pull python:3.11-slim
```

---

## What You Learned

After completing this part, you should be able to check off these items:

- [ ] Why Docker image size matters (speed, security, cost)
- [ ] What makes a bad Dockerfile (full base image, no caching, root user, dev server)
- [ ] How layer caching works and why we copy requirements.txt first
- [ ] What `--no-cache-dir` does for pip
- [ ] Why running as root is a security risk
- [ ] What multi-stage builds are and how they work
- [ ] How `COPY --from=<stage>` copies files between stages
- [ ] When multi-stage builds are most useful (compiled languages vs interpreted)
- [ ] Difference between Flask's dev server and gunicorn
- [ ] How gunicorn runs your app with multiple workers
- [ ] The production-ready Dockerfile checklist
- [ ] How to scan images for vulnerabilities with Docker Scout

---

---

## What's Next?

**Part 11** → The grand finale project — build a complete **3-tier full-stack application** (Nginx + Flask + PostgreSQL) using everything you've learned. This is exactly how real companies deploy their web apps.

[Go to Part 11: Full-Stack Docker Project →](../part-11-fullstack-project/)

---

*Part of the [Docker from Zero to Production](../README.md) learning series.*
