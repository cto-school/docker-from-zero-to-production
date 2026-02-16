# Part 8: Docker Compose Deep Dive

In Part 7, we used Docker Compose for the first time to run Flask with PostgreSQL. We learned the basics: services, ports, volumes, depends_on.

Now we go **deeper**. This part covers advanced Compose features that you will use in every real project. By the end, you will understand environment variables, healthchecks, override files, resource limits, and more.

---

## What We're Building

A **multi-service application** with three containers:

| Service | What It Does | Image |
|---------|-------------|-------|
| **web** | Flask app (dashboard + API) | Built from our Dockerfile |
| **db** | PostgreSQL database | `postgres:15-alpine` |
| **redis** | In-memory cache / counter | `redis:7-alpine` |

The Flask app shows a dashboard with:
- Service health status (is the database up? is Redis up?)
- A visit counter stored in Redis
- All active configuration displayed on screen
- A JSON health endpoint for monitoring

But the **real focus** of this part is not the app itself -- it is the Docker Compose features we use to wire everything together.

---

## Project Structure

```
part-8-compose-deep-dive/
├── app.py                    # Flask application (reads config from env vars)
├── requirements.txt          # Python dependencies
├── templates/
│   └── index.html            # Dashboard HTML template (dark theme)
├── Dockerfile                # Builds the Flask app image
├── docker-compose.yml        # BASE compose file (all services)
├── docker-compose.dev.yml    # Development OVERRIDE (bind mounts, debug)
├── docker-compose.prod.yml   # Production OVERRIDE (locked down, no debug)
├── .env                      # Environment variables (DO NOT commit to Git)
├── .env.example              # Template showing what variables are needed
├── .dockerignore             # Files Docker should ignore during build
└── README.md                 # You are here
```

---

## Environment Variables Deep Dive

Environment variables are the **standard way** to configure containers. Your code should never contain hardcoded passwords, hostnames, or port numbers. Instead, it reads these values from the environment.

### Method 1: Hardcoded in docker-compose.yml

You can put variables directly in the compose file:

```yaml
services:
  web:
    environment:
      - APP_NAME=MyApp
      - DB_HOST=db
```

**Pros:** Simple, everything in one file.
**Cons:** Secrets are visible in the file. If you commit this to Git, everyone can see your passwords.

### Method 2: The .env File

Create a `.env` file next to your `docker-compose.yml`:

```
APP_NAME=MyApp
DB_PASSWORD=supersecret123
```

Docker Compose **automatically reads** `.env` when you run `docker compose up`. You can reference these variables in your compose file:

```yaml
services:
  db:
    environment:
      POSTGRES_PASSWORD: ${DB_PASSWORD}
```

`${DB_PASSWORD}` gets replaced with `supersecret123` from the `.env` file.

**Pros:** Secrets are in a separate file. Add `.env` to `.gitignore` and it never gets committed.
**Cons:** You need to remember to create the `.env` file on each machine.

### Method 3: env_file Directive

Instead of referencing individual variables with `${...}`, you can load an entire file into a container:

```yaml
services:
  web:
    env_file:
      - .env
```

This passes ALL variables from `.env` directly into the container as environment variables. The app reads them with `os.environ.get("VAR_NAME")`.

**This is what we use in our project.**

### The .env.example Pattern

This is a common pattern in real projects:

1. **`.env`** -- Contains your real secrets. Listed in `.gitignore`. Never committed to Git.
2. **`.env.example`** -- Contains the same variables but with placeholder values. Committed to Git.

When a new developer clones the project, they:
1. See `.env.example` in the repo
2. Copy it: `cp .env.example .env`
3. Edit `.env` with their real values
4. Run the app

This way everyone knows what variables are needed, but nobody's secrets are in Git.

### Priority Order

If the same variable is set in multiple places, which one wins? Docker Compose uses this priority (highest to lowest):

1. **Shell environment** -- Variables set on your host machine
2. **environment: in compose file** -- Hardcoded in docker-compose.yml
3. **env_file:** -- Variables loaded from the .env file
4. **Dockerfile ENV** -- Default values set in the Dockerfile

So if you have `APP_ENV=production` in your shell and `APP_ENV=development` in `.env`, the shell value wins.

---

## Healthchecks Explained

### The Problem: Container Started != Service Ready

When Docker starts a container, it reports the status as "running" immediately. But "running" does not mean the service inside is ready.

Example with PostgreSQL:
```
Time 0s:  Container starts
Time 1s:  PostgreSQL begins initializing
Time 3s:  Reading configuration files...
Time 5s:  Creating shared memory...
Time 8s:  Database system is ready to accept connections  <-- ACTUALLY READY
```

If our Flask app tries to connect at Time 2s, it gets **"connection refused"** and crashes.

### Basic depends_on (Not Enough)

```yaml
services:
  web:
    depends_on:
      - db
```

This only waits for the db container to **start**. It does NOT wait for PostgreSQL to be ready. The web container might start at Time 1s when the database is still initializing.

### Healthchecks + depends_on with Conditions (The Solution)

Step 1: Add a healthcheck to the service:

```yaml
db:
  healthcheck:
    test: ["CMD-SHELL", "pg_isready -U admin -d composedb"]
    interval: 10s
    timeout: 5s
    retries: 5
```

Step 2: Use `condition: service_healthy` in depends_on:

```yaml
web:
  depends_on:
    db:
      condition: service_healthy
```

Now Compose waits until the healthcheck passes before starting the web service.

### Healthcheck Syntax Explained

```yaml
healthcheck:
  test: ["CMD-SHELL", "pg_isready -U admin -d composedb"]
  interval: 10s
  timeout: 5s
  retries: 5
```

| Field | Meaning |
|-------|---------|
| `test` | The command to run. Exit code 0 = healthy, anything else = unhealthy |
| `interval` | How often to run the check (every 10 seconds) |
| `timeout` | Max time to wait for the check to finish |
| `retries` | How many failures in a row before marking as "unhealthy" |

### What Happens Without vs With Healthchecks

**Without healthchecks:**
```
db container starts → web container starts immediately → web tries to connect →
CONNECTION REFUSED → web crashes → you see an error → you restart manually
```

**With healthchecks:**
```
db container starts → healthcheck runs every 10s → first check: not ready yet →
second check: not ready → third check: READY! → NOW web container starts →
web connects successfully → everything works
```

### Healthcheck for Redis

```yaml
redis:
  healthcheck:
    test: ["CMD", "redis-cli", "ping"]
    interval: 10s
    timeout: 5s
    retries: 5
```

Redis responds to `PING` with `PONG`. If this succeeds, Redis is ready.

---

## Multiple Compose Files (Override Pattern)

### The Problem

You need different settings for development and production:

| Setting | Development | Production |
|---------|------------|------------|
| Source code | Bind mount (edit on host) | Baked into image |
| Debug mode | On | Off |
| Database port | Open (for pgAdmin) | Closed (internal only) |
| Restart policy | unless-stopped | always |

You could create two completely separate compose files, but that means duplicating everything.

### The Solution: Base + Override Files

Instead, use one **base file** with common settings and **override files** for differences.

```
docker-compose.yml          ← Base (common settings)
docker-compose.dev.yml      ← Dev overrides
docker-compose.prod.yml     ← Production overrides
```

### How to Run with Overrides

**Development:**
```bash
docker compose -f docker-compose.yml -f docker-compose.dev.yml up --build
```

**Production:**
```bash
docker compose -f docker-compose.yml -f docker-compose.prod.yml up --build -d
```

The `-f` flag tells Compose which files to read, in order. The second file overrides the first.

### How Overrides Merge

**Single values** (like `restart`) are **replaced**:
```yaml
# Base:     restart: unless-stopped
# Override: restart: always
# Result:   restart: always
```

**Lists** (like `environment`, `ports`) are **merged**:
```yaml
# Base:     environment: [APP_NAME=MyApp]
# Override: environment: [DEBUG=true]
# Result:   environment: [APP_NAME=MyApp, DEBUG=true]
```

### See the Final Merged Config

Not sure what the final result looks like? Run:

```bash
docker compose -f docker-compose.yml -f docker-compose.dev.yml config
```

This shows the fully merged compose file. Very useful for debugging.

---

## Resource Limits

### Why Resource Limits Matter

Without limits, a single container can consume all your CPU and memory. If your Flask app has a memory leak, it could eat 8 GB of RAM and freeze your entire computer.

With limits, Docker enforces boundaries. If a container tries to use more than its limit, Docker stops it.

### Setting Limits in Compose

```yaml
services:
  web:
    deploy:
      resources:
        limits:
          memory: 256m       # Maximum 256 megabytes of RAM
          cpus: "0.50"       # Maximum 50% of one CPU core
        reservations:
          memory: 128m       # Docker reserves 128 MB for this container
          cpus: "0.25"       # Docker reserves 25% of one CPU core
```

| Field | Meaning |
|-------|---------|
| `limits.memory` | Maximum RAM the container can use |
| `limits.cpus` | Maximum CPU the container can use (1.0 = one full core) |
| `reservations.memory` | Minimum RAM Docker guarantees for this container |
| `reservations.cpus` | Minimum CPU Docker guarantees for this container |

### Our Resource Allocation

| Service | Memory Limit | CPU Limit |
|---------|-------------|-----------|
| web (Flask) | 256 MB | 0.50 cores |
| db (PostgreSQL) | 256 MB | 0.50 cores |
| redis | 128 MB | 0.25 cores |

Redis gets less because it is lightweight by nature. PostgreSQL and Flask get more because they do heavier work.

---

## Step-by-Step: Build and Run

### Step 1: Navigate to the Project

```bash
cd part-8-compose-deep-dive
```

### Step 2: Check the .env File

Make sure `.env` exists:

```bash
cat .env
```

You should see variables like `APP_NAME=ComposeDeepDive`, `DB_HOST=db`, etc.

### Step 3: Run in Development Mode

```bash
docker compose -f docker-compose.yml -f docker-compose.dev.yml up --build
```

What happens:
1. Docker builds the Flask image from the Dockerfile
2. Docker pulls `postgres:15-alpine` and `redis:7-alpine` (if not cached)
3. PostgreSQL starts, healthcheck runs
4. Redis starts, healthcheck runs
5. Once both are healthy, Flask starts
6. You see logs from all three services

### Step 4: Open the Dashboard

Visit **http://localhost:5000** in your browser.

You should see:
- App name: **ComposeDeepDive**
- Environment badge: **development**
- Green dots for PostgreSQL and Redis (both connected)
- Visit counter showing 0

### Step 5: Test the Counter

Visit **http://localhost:5000/counter** in your browser.

Each visit increments the counter. Refresh the page 5 times and the counter goes to 5. Go back to the dashboard and you will see the updated count.

### Step 6: Test the Health Endpoint

Visit **http://localhost:5000/health**

You should see JSON like:
```json
{
  "status": "healthy",
  "services": {
    "database": "connected",
    "redis": "connected"
  },
  "app_name": "ComposeDeepDive",
  "environment": "development"
}
```

### Step 7: Check Resource Usage

Open a new terminal and run:

```bash
docker stats
```

This shows a live table of CPU and memory usage for each container. You will see the memory limits we configured. Press `Ctrl+C` to exit.

### Step 8: Stop Everything

```bash
docker compose -f docker-compose.yml -f docker-compose.dev.yml down
```

### Step 9: Run in Production Mode

```bash
docker compose -f docker-compose.yml -f docker-compose.prod.yml up --build -d
```

Notice:
- The `-d` flag runs in detached mode (background)
- The environment badge now says **production**
- Database and Redis ports are NOT accessible from your machine (only internally)

Check it is running:
```bash
docker compose -f docker-compose.yml -f docker-compose.prod.yml ps
```

Stop production:
```bash
docker compose -f docker-compose.yml -f docker-compose.prod.yml down
```

---

## Useful Compose Commands

Here are commands you will use regularly. Run them from the project directory.

### Validate and View Merged Config

```bash
docker compose config
```

If you use override files:
```bash
docker compose -f docker-compose.yml -f docker-compose.dev.yml config
```

This shows the **final merged configuration**. Extremely useful when debugging override files.

### Show Running Processes

```bash
docker compose top
```

Shows what processes are running inside each container, like the Linux `top` command but scoped to your Compose project.

### Watch Real-Time Events

```bash
docker compose events
```

Shows a live stream of events: container starts, stops, health checks, etc. Press `Ctrl+C` to stop watching.

### Show Port Mapping

```bash
docker compose port web 5000
```

Shows what host port is mapped to port 5000 in the web service. Useful when you use random port assignment.

### Check Container Resource Usage

```bash
docker stats
```

Live dashboard showing CPU %, memory usage, memory limit, network I/O, and disk I/O for each container. This is how you verify your resource limits are working.

### View Logs

```bash
# All services
docker compose logs

# Specific service
docker compose logs web

# Follow logs (live)
docker compose logs -f web

# Last 50 lines
docker compose logs --tail 50 web
```

### Execute Commands Inside Containers

```bash
# Open a shell in the web container
docker compose exec web sh

# Run a one-off command in the db container
docker compose exec db psql -U admin -d composedb

# Connect to Redis
docker compose exec redis redis-cli
```

---

## Practice Exercises

Try these exercises to solidify your understanding. Do them in order.

### Exercise 1: Live Reload with Bind Mounts

1. Start in development mode:
   ```bash
   docker compose -f docker-compose.yml -f docker-compose.dev.yml up --build
   ```
2. Open http://localhost:5000 -- note the app name
3. Open `app.py` in your text editor
4. Change `APP_NAME` default value from `"ComposeApp"` to `"My Edited App"`
5. Save the file and refresh the browser
6. You should see the change WITHOUT rebuilding the image!

This works because of the bind mount (`.:/app`) in the dev override file. Your host files are shared with the container.

### Exercise 2: Compare Dev vs Prod

1. Start in dev mode, visit http://localhost:5000, note the environment badge says "development"
2. Stop it: `docker compose -f docker-compose.yml -f docker-compose.dev.yml down`
3. Start in prod mode:
   ```bash
   docker compose -f docker-compose.yml -f docker-compose.prod.yml up --build -d
   ```
4. Visit http://localhost:5000, the badge should say "production"
5. Try connecting to PostgreSQL from your host machine on port 5432 -- it should fail (port is closed in prod)
6. Stop: `docker compose -f docker-compose.yml -f docker-compose.prod.yml down`

### Exercise 3: See the Merged Config

Run these two commands and compare the output:

```bash
docker compose -f docker-compose.yml -f docker-compose.dev.yml config
```

```bash
docker compose -f docker-compose.yml -f docker-compose.prod.yml config
```

Look for differences in: `environment`, `ports`, `volumes`, `restart`.

### Exercise 4: Monitor Resources

1. Start the app (any mode)
2. In another terminal, run `docker stats`
3. Look at the LIMIT column -- you should see 256 MiB for web and db, 128 MiB for redis
4. Visit http://localhost:5000/counter many times quickly
5. Watch the CPU and memory usage change in real time

### Exercise 5: Break Things (and Learn)

1. Rename `.env` to `.env.backup`:
   ```bash
   mv .env .env.backup
   ```
2. Try running:
   ```bash
   docker compose up --build
   ```
3. See what error you get. Docker Compose needs the `.env` file for variable substitution.
4. Fix it:
   ```bash
   mv .env.backup .env
   ```

### Exercise 6: Add a Custom Variable

1. Add a new variable to `.env`:
   ```
   WELCOME_MESSAGE=Hello from Part 8!
   ```
2. In `app.py`, add a line to read it:
   ```python
   WELCOME_MESSAGE = os.environ.get("WELCOME_MESSAGE", "Welcome!")
   ```
3. Add it to the config dictionary in the home route
4. Rebuild and see it on the dashboard

### Exercise 7: Try Scaling

1. First, comment out or remove `container_name: compose-deep-dive-web` from `docker-compose.yml` (container names must be unique, so scaling fails if a name is hardcoded)
2. Remove the fixed host port for web (change `"5000:5000"` to `"5000"`)
3. Run:
   ```bash
   docker compose up --build --scale web=3
   ```
4. Run `docker compose ps` to see three web containers
5. Run `docker compose port --index 1 web 5000` to find the port for each instance
6. Think about: why did we need to remove the fixed port? (Answer: you cannot map port 5000 on your machine to three different containers!)

### Exercise 8: Inspect the Network

1. Start the app
2. List Docker networks:
   ```bash
   docker network ls
   ```
3. Find the network created by Compose (look for `app-network`)
4. Inspect it:
   ```bash
   docker network inspect part-8-compose-deep-dive_app-network
   ```
5. You will see all three containers listed with their IP addresses

---

## Common Errors and How to Fix Them

### Error: ".env file not found"

```
WARN[0000] The ".env" file, is not found.
```

**Cause:** There is no `.env` file in the project directory.
**Fix:** Copy the example file: `cp .env.example .env` and edit it with real values.

### Error: Healthcheck Failing

```
dependency failed to start: container compose-deep-dive-db is unhealthy
```

**Cause:** The database healthcheck is failing. PostgreSQL is not ready or the credentials are wrong.
**Fix:**
1. Check if the db container is running: `docker compose ps`
2. Check db logs: `docker compose logs db`
3. Make sure `DB_USER` and `DB_NAME` in `.env` match the healthcheck command
4. Try increasing the `retries` value in the healthcheck

### Error: Port Already in Use

```
Error: bind: address already in use
```

**Cause:** Port 5000 (or 5432, 6379) is already being used by another program on your machine.
**Fix:**
1. Find what is using the port:
   - Linux/Mac: `lsof -i :5000`
   - Windows: `netstat -ano | findstr :5000`
2. Stop that program, or change the port in `docker-compose.yml`:
   ```yaml
   ports:
     - "8080:5000"    # Use port 8080 on host instead
   ```

### Error: YAML Indentation

```
yaml: line 15: did not find expected key
```

**Cause:** YAML files are very strict about indentation. Using tabs instead of spaces, or wrong indentation level, causes this error.
**Fix:**
1. Always use **spaces, not tabs** in YAML files
2. Use **2 spaces** for each indentation level
3. Check the exact line mentioned in the error
4. Use `docker compose config` to validate your file

### Error: Variable Substitution Warning

```
WARN[0000] The "DB_USER" variable is not set. Defaulting to a blank string.
```

**Cause:** The `.env` file does not contain the variable `DB_USER`, but your compose file uses `${DB_USER}`.
**Fix:** Make sure every `${VARIABLE}` used in your compose files has a matching entry in `.env`.

### Error: Cannot Scale with container_name

```
container name "compose-deep-dive-web" is already in use
```

**Cause:** You set `container_name` in the compose file and tried to scale with `--scale web=3`. Container names must be unique.
**Fix:** Remove the `container_name` line when you want to scale a service.

---

## Key Concepts Summary

| Concept | What It Does |
|---------|-------------|
| **env_file** | Loads variables from a file into the container |
| **${VAR_NAME}** | Substitutes a variable value in the compose file |
| **.env.example** | Template file committed to Git (no real secrets) |
| **healthcheck** | Tests if a service is truly ready (not just running) |
| **depends_on + condition** | Waits for dependencies to be healthy before starting |
| **Override files** | Layer different settings for dev/prod on top of a base file |
| **deploy.resources** | Sets CPU and memory limits for containers |
| **Named volumes** | Docker-managed storage that persists across restarts |
| **Custom networks** | Isolated networks where services find each other by name |
| **restart policy** | What to do when a container crashes |

---

---

## What's Next?

**Part 9** → Docker Networking and Debugging — how containers communicate, how to isolate services on different networks, and the complete debugging toolkit for when things go wrong. These are the skills that make you dangerous (in a good way).

[Go to Part 9: Docker Networking & Debugging →](../part-9-networking-debugging/)

---

*Part of the [Docker from Zero to Production](../README.md) learning series.*
