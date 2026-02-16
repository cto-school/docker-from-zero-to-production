# Part 11: Full-Stack Docker Project

## Flask + PostgreSQL + Nginx Reverse Proxy

Welcome to the grand finale of your Docker journey! In this part, we build
a **complete, production-ready 3-tier web application** from scratch using
Docker Compose. This is exactly how real companies deploy their web apps.

---

## What We're Building

A **Notes/Blog Application** with three services working together:

1. **Nginx** (Reverse Proxy) - The "front door" that receives all user traffic
2. **Flask + Gunicorn** (Application Server) - The "brain" that handles business logic
3. **PostgreSQL** (Database) - The "memory" that stores all data persistently

This 3-tier architecture is the industry standard for deploying web applications.
Whether it's a startup or a Fortune 500 company, this is the pattern they use.

```
                    THE 3-TIER ARCHITECTURE
                    =======================

  +----------+        +-----------+        +------------+
  |          |  :80   |           |  :5000 |            |
  |   User   +------->+   Nginx   +------->+   Flask    |
  | (Browser)|        | (Reverse  |        | (Gunicorn) |
  |          |        |  Proxy)   |        |            |
  +----------+        +-----------+        +-----+------+
                                                 |
                                           :5432 |
                                                 v
                                          +------+-------+
                                          |              |
                                          |  PostgreSQL  |
                                          |  (Database)  |
                                          |              |
                                          +------+-------+
                                                 |
                                          +------+-------+
                                          | Volume:      |
                                          | pgdata       |
                                          | (persistent) |
                                          +--------------+
```

**Key point:** Only Nginx (port 80) is accessible from outside. Flask and
PostgreSQL are completely hidden behind Nginx. This is how security works
in production -- your database is never directly exposed to the internet.

---

## Why Nginx as a Reverse Proxy?

You might wonder: "Why not just let Flask handle everything?"

**Flask/Gunicorn is NOT designed to face the internet directly.** Here's why
we put Nginx in front of it:

| What Nginx Does | Why It Matters |
|---|---|
| **Request Buffering** | Nginx collects the full request before forwarding to Flask. Slow clients don't tie up Flask workers. |
| **Static File Serving** | Nginx serves CSS/JS/images 10x faster than Flask. It's built for this. |
| **SSL/TLS Termination** | Nginx handles HTTPS certificates. Flask never touches encryption. |
| **Load Balancing** | Nginx can distribute traffic to multiple Flask instances. |
| **Rate Limiting** | Nginx can block abusive traffic before it reaches Flask. |
| **Security Hardening** | Nginx is battle-tested against attacks. Flask is not. |

### Simple Analogy

Think of a doctor's office:

- **Nginx = Receptionist**: Greets visitors, checks appointments, handles
  basic questions, directs people to the right specialist.
- **Flask = Doctor (Specialist)**: Focuses only on the important work
  (your application logic). Doesn't waste time on reception duties.
- **PostgreSQL = Medical Records**: Stores all patient data securely,
  accessible only to authorized staff (never to walk-in visitors).

The receptionist (Nginx) ensures that the doctor (Flask) can focus on
what they do best, and visitors (users) never access medical records
(database) directly.

---

## Project Structure

```
part-11-fullstack-project/
|
|-- docker-compose.yml        # Orchestrates all 3 services
|-- .env                      # Environment variables (DB credentials, etc.)
|-- README.md                 # You are here
|
|-- flask-app/                # The Flask application
|   |-- app.py                # Main application code (routes, DB logic)
|   |-- requirements.txt      # Python dependencies
|   |-- Dockerfile            # Multi-stage production Dockerfile
|   |-- .dockerignore         # Files to exclude from Docker build
|   |-- templates/            # HTML templates (Jinja2)
|       |-- index.html        # Home page: note listing + add form
|       |-- note.html         # Single note detail page
|
|-- nginx/                    # The Nginx reverse proxy
    |-- nginx.conf            # Nginx configuration (proxy rules)
    |-- Dockerfile            # Simple Nginx Dockerfile
```

---

## Architecture Diagram (Detailed)

```
                           DOCKER HOST (your computer)
  +------------------------------------------------------------------------+
  |                                                                        |
  |    PUBLISHED PORT                                                      |
  |    (accessible from outside)                                           |
  |                                                                        |
  |         :80                                                            |
  |          |                                                             |
  |    +-----v------+     INTERNAL ONLY      +-----------+                 |
  |    |            |      (port 5000)       |           |                 |
  |    |   Nginx    +----------------------->+   Flask   |                 |
  |    |  (Alpine)  |    proxy_pass          | (Gunicorn)|                 |
  |    |            |                        |  2 workers|                 |
  |    +------------+                        +-----+-----+                 |
  |                                                |                       |
  |                                         INTERNAL ONLY                  |
  |                                          (port 5432)                   |
  |                                                |                       |
  |                                          +-----v-------+              |
  |                                          |             |              |
  |                                          | PostgreSQL  |              |
  |                                          |  15-alpine  |              |
  |                                          |             |              |
  |                                          +------+------+              |
  |                                                 |                      |
  |                                          +------v------+              |
  |                                          |   pgdata    |              |
  |                                          |  (volume)   |              |
  |                                          +-------------+              |
  |                                                                        |
  |                      [notes-network] (bridge)                          |
  +------------------------------------------------------------------------+
```

**What the diagram shows:**
- Only port 80 is published (accessible from your browser)
- Port 5000 (Flask) is internal only -- Nginx reaches it, but you cannot
- Port 5432 (PostgreSQL) is internal only -- Flask reaches it, but you cannot
- All three services share the `notes-network` bridge network
- PostgreSQL data is stored in the `pgdata` volume (persistent)

---

## Understanding Each Component

### 1. Nginx Configuration (`nginx/nginx.conf`)

```nginx
upstream flask_app {
    server web:5000;
}
```

**What is `upstream`?** It defines the backend server(s) that Nginx will
forward requests to. `web` is the Docker Compose service name, and Docker's
internal DNS resolves it to the Flask container's IP automatically. If you
had 3 Flask instances, you'd list them all here for load balancing.

```nginx
location / {
    proxy_pass http://flask_app;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    proxy_set_header X-Forwarded-Proto $scheme;
}
```

**What is `proxy_pass`?** This is the core directive. It tells Nginx:
"Forward this request to the flask_app upstream." Every request that hits
Nginx on port 80 gets forwarded to Flask on port 5000.

**What are `proxy_set_header`s?** When Nginx forwards the request, Flask
would normally see Nginx's IP address instead of the real user's IP. These
headers pass the original client information through to Flask:
- `X-Real-IP`: The actual IP address of the user
- `X-Forwarded-For`: The chain of all proxies the request passed through
- `Host`: The original hostname (e.g., "myapp.com" not "web:5000")

### 2. Flask Dockerfile (Multi-Stage Build)

```dockerfile
# Stage 1: Install dependencies
FROM python:3.11-slim AS builder
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Stage 2: Production image (clean, small)
FROM python:3.11-slim AS production
COPY --from=builder /opt/venv /opt/venv
COPY . .
USER appuser
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "app:app"]
```

**Why multi-stage?** Stage 1 installs all dependencies (which might need
build tools like gcc). Stage 2 copies ONLY the installed packages into a
clean image. The final image has no build tools, no cache files -- just
your app and its dependencies. This makes the image smaller and more secure.

**Why Gunicorn?** Flask's built-in server can only handle one request at
a time. Gunicorn runs multiple "workers" that handle requests simultaneously.
It's the standard way to run Flask in production.

**Why non-root user?** If an attacker somehow breaks into your container,
running as root gives them full control. Running as `appuser` limits the
damage they can do.

### 3. Docker Compose (`docker-compose.yml`)

```yaml
web:
  expose:
    - "5000"    # Internal only! Not published to host.
```

**Why `expose` instead of `ports`?**
- `ports: "5000:5000"` publishes port 5000 to your host machine (anyone can access it)
- `expose: "5000"` makes port 5000 available ONLY to other containers on the same network

This is critical for security. We want ALL traffic to go through Nginx.
If Flask were directly accessible on port 5000, users could bypass Nginx
entirely -- defeating the purpose of having a reverse proxy.

```yaml
depends_on:
  db:
    condition: service_healthy
```

**Why `service_healthy` instead of just `depends_on: db`?** Plain `depends_on`
only waits for the container to START, not for the service INSIDE to be
ready. PostgreSQL takes a few seconds to initialize. The `service_healthy`
condition waits until the health check passes (meaning PostgreSQL is actually
accepting connections).

---

## Step-by-Step: Build & Run

### Step 1: Navigate to the project folder

```bash
cd part-11-fullstack-project
```

### Step 2: Build and start all services

```bash
docker compose up --build
```

The `--build` flag forces Docker to rebuild all images. You'll see output
from all three services being built and started.

**What happens behind the scenes:**
1. Docker builds the Flask image (multi-stage: builder -> production)
2. Docker builds the Nginx image (copies our config into nginx:alpine)
3. Docker pulls postgres:15-alpine (if not cached)
4. Docker creates the `notes-network` bridge network
5. Docker creates the `pgdata` volume (if it doesn't exist)
6. Docker starts PostgreSQL first (no dependencies)
7. Docker waits for PostgreSQL's health check to pass
8. Docker starts Flask (depends on healthy PostgreSQL)
9. Docker waits for Flask's health check to pass
10. Docker starts Nginx (depends on healthy Flask)

### Step 3: Watch the startup sequence

You'll see logs like:
```
notes-db   | PostgreSQL init process complete; ready for start up.
notes-web  | Waiting for PostgreSQL at db:5432...
notes-web  | PostgreSQL is ready! (connected on attempt 1)
notes-web  | Notes table is ready!
notes-web  | [INFO] Starting gunicorn 23.0.0
notes-web  | [INFO] Listening at: http://0.0.0.0:5000
notes-nginx | /docker-entrypoint.sh: Configuration complete; ready for start up
```

### Step 4: Visit the application

Open your browser and go to:

```
http://localhost
```

**NOTE: Use port 80 (the default), NOT port 5000!** Port 80 is the standard
HTTP port, so you don't need to type `:80` explicitly. This traffic goes
through Nginx, which forwards it to Flask.

### Step 5: Add some notes

Use the form on the home page to add a few notes. Try adding notes with
different titles, content, and authors. Click on a note to see its full
content. Try deleting a note.

### Step 6: Test the JSON API

Open a new terminal and use curl to test the API:

```bash
# Get all notes as JSON
curl http://localhost/api/notes

# Create a note via the API
curl -X POST http://localhost/api/notes \
  -H "Content-Type: application/json" \
  -d '{"title": "API Note", "content": "Created via curl!", "author": "Terminal User"}'

# Verify the new note appears
curl http://localhost/api/notes
```

### Step 7: Test the health endpoint

```bash
curl http://localhost/health
```

You should see:
```json
{
  "status": "healthy",
  "database": "connected",
  "service": "flask-notes-app",
  "timestamp": "2025-01-15T10:30:00.000000"
}
```

### Step 8: Check the logs

```bash
# See logs from all services
docker compose logs -f

# Or logs from a specific service
docker compose logs -f nginx
docker compose logs -f web
docker compose logs -f db
```

Press `Ctrl+C` to stop following logs.

---

## Verify the Architecture

This is an important exercise to understand how the reverse proxy works.

### Test 1: Access through Nginx (port 80) -- should WORK

```bash
curl http://localhost
# or
curl http://localhost:80
```

This works because port 80 is published and Nginx forwards to Flask.

### Test 2: Access Flask directly (port 5000) -- should FAIL

```bash
curl http://localhost:5000
```

**This should fail with "Connection refused"!** Port 5000 is NOT published
to the host. Flask is only accessible to other containers on the Docker
network (i.e., Nginx can reach it, but your browser cannot).

### Test 3: Verify the proxy headers

Check Flask logs to see the forwarded headers:

```bash
docker compose logs web
```

You'll see Nginx's access log entries with the real client IP, confirming
that Nginx is properly forwarding the X-Real-IP header.

**This proves that ALL traffic goes through Nginx.** This is exactly how
production deployments work -- the application server is never directly
exposed to the internet.

---

## Monitoring & Logs

### View Nginx Access Logs

```bash
docker compose logs -f nginx
```

You'll see entries like:
```
172.20.0.1 - - [15/Jan/2025:10:30:00 +0000] "GET / HTTP/1.1" 200 ...
172.20.0.1 - - [15/Jan/2025:10:30:05 +0000] "POST /add HTTP/1.1" 302 ...
```

### View Flask Application Logs

```bash
docker compose logs -f web
```

You'll see Gunicorn's worker logs and any print statements from the app.

### View PostgreSQL Logs

```bash
docker compose logs -f db
```

You'll see database startup messages and connection events.

### Check Service Status

```bash
docker compose ps
```

This shows all three services, their status (running, healthy), and port mappings:
```
NAME          SERVICE   STATUS    PORTS
notes-db      db        running   5432/tcp
notes-nginx   nginx     running   0.0.0.0:80->80/tcp
notes-web     web       running   5000/tcp
```

Notice that `notes-db` and `notes-web` show their ports but without
`0.0.0.0:` prefix -- meaning they are exposed internally only, not
published to the host.

### Resource Usage

```bash
docker stats
```

This shows CPU, memory, and network usage for each container in real time.
Press `Ctrl+C` to exit.

---

## Practice Exercises

### Exercise 1: Run the Full Stack

Start the entire stack and add at least 5 notes with different titles,
content, and authors. Visit each note's detail page. Delete one note.
Verify the deletion on the home page.

### Exercise 2: Check Nginx Access Logs

After adding notes and visiting pages, check the Nginx logs:

```bash
docker compose logs nginx
```

Can you identify which log entries correspond to your page visits?
What HTTP status codes do you see? (200 = OK, 302 = Redirect after POST)

### Exercise 3: Test the JSON API with curl

Use curl to interact with the API:

```bash
# List all notes
curl http://localhost/api/notes | python -m json.tool

# Create 3 notes via the API
curl -X POST http://localhost/api/notes \
  -H "Content-Type: application/json" \
  -d '{"title": "First API Note", "content": "Hello from curl!", "author": "CLI User"}'

# Verify they appear on the web page (open http://localhost in browser)
```

### Exercise 4: Simulate Flask Going Down

Stop ONLY the Flask service and see what happens:

```bash
# Stop just the web service
docker compose stop web

# Now try to visit http://localhost in your browser
# What do you see? (Hint: 502 Bad Gateway from Nginx)

# Check Nginx logs to see the error
docker compose logs nginx

# Restart the web service
docker compose start web

# Wait a few seconds, then visit http://localhost again
# Everything should work! Your notes are still there
# because they're stored in PostgreSQL (not in Flask).
```

### Exercise 5: Clean Start

Bring everything down (including the volume), then start fresh:

```bash
# Stop everything AND delete the data volume
docker compose down -v

# Start everything fresh
docker compose up --build

# Visit http://localhost -- the notes are GONE
# because we deleted the PostgreSQL volume (-v flag)
```

This proves that the `pgdata` volume is what keeps your data persistent.
Without `-v`, your data survives restarts. With `-v`, you get a clean slate.

### Exercise 6: Query the Database Directly

Exec into the PostgreSQL container and run SQL queries:

```bash
# Open a psql shell inside the database container
docker exec -it notes-db psql -U notesuser -d notesdb

# Inside psql, run these queries:
SELECT * FROM notes;
SELECT COUNT(*) FROM notes;
SELECT title, author FROM notes ORDER BY created_at DESC;

# Type \q to exit psql
```

### Exercise 7: Change Nginx Port

Modify `docker-compose.yml` to make Nginx listen on port 8080 instead of 80:

```yaml
nginx:
  ports:
    - "8080:80"   # Changed from "80:80"
```

Then restart:
```bash
docker compose up --build
```

Now visit `http://localhost:8080` instead of `http://localhost`.
Can you still access `http://localhost`? (No -- port 80 is no longer published.)

### Exercise 8: Scale Flask (Bonus Challenge)

Try running multiple Flask workers and check if Nginx can reach them all:

```bash
# Check how many workers Gunicorn is running
docker compose exec web ps aux | grep gunicorn
```

The Dockerfile configures 2 Gunicorn workers. Each worker handles requests
independently. This is one level of scaling. For more advanced scaling,
you would run multiple Flask containers and list them all in the Nginx
upstream block.

---

## What You Learned

Congratulations! You've built and deployed a complete production-ready
3-tier web application using Docker. Here's what you now understand:

- **3-Tier Architecture**: Reverse Proxy -> Application -> Database.
  This is the standard pattern for deploying web applications.

- **Reverse Proxy (Nginx)**: Why applications should never face the
  internet directly. Nginx handles security, buffering, static files,
  and load balancing.

- **Production WSGI Server (Gunicorn)**: Why Flask's dev server is not
  suitable for production and how Gunicorn handles concurrent requests.

- **Service Isolation**: Only the reverse proxy is publicly accessible.
  The application and database are internal-only (using `expose` vs `ports`).

- **Health Checks**: How Docker monitors service health and uses it to
  control startup order and detect failures.

- **Named Volumes**: How data persists across container restarts using
  Docker volumes, and how `docker compose down -v` removes that data.

- **Environment Variables**: How to configure services using `.env` files
  instead of hardcoding values in source code.

- **Multi-Stage Builds**: How to create small, secure production images
  by separating the build stage from the runtime stage.

- **Network Isolation**: How Docker's bridge networks keep services
  isolated while allowing them to communicate using service names.

---

## Common Errors and Solutions

### 502 Bad Gateway

**What it means:** Nginx is running, but it can't reach Flask.

**Common causes:**
- Flask hasn't finished starting yet (wait a few seconds)
- Flask crashed (check logs: `docker compose logs web`)
- The upstream name in nginx.conf doesn't match the service name in docker-compose.yml

**Fix:** Check Flask logs first. If Flask is crashing, fix the error and rebuild.

### Connection Refused (curl: connection refused)

**What it means:** Nothing is listening on that port.

**If on port 80:** Nginx isn't running. Check: `docker compose ps`
**If on port 5000:** This is EXPECTED! Port 5000 is not published.
Flask is only accessible through Nginx on port 80.

### Nginx Config Syntax Error

**What it means:** There's a typo or error in nginx.conf.

**Fix:** Test the config before deploying:

```bash
# Exec into the Nginx container and test the config
docker compose exec nginx nginx -t

# You should see: "syntax is ok" and "test is successful"
```

### Database Connection Error (Flask Logs)

**What it means:** Flask can't connect to PostgreSQL.

**Common causes:**
- PostgreSQL hasn't finished starting yet (the retry logic should handle this)
- Wrong credentials in `.env` file
- Database service name doesn't match `DB_HOST` in `.env`

**Fix:** Verify the `.env` file values match what's in docker-compose.yml.

### Port 80 Already in Use

**What it means:** Another program (like Apache or another Nginx) is using port 80.

**Fix:** Either stop the other program, or change the published port:
```yaml
nginx:
  ports:
    - "8080:80"   # Use port 8080 instead
```

### Notes Disappeared After Restart

**Did you use `docker compose down -v`?** The `-v` flag deletes volumes,
which deletes all PostgreSQL data. Use `docker compose down` (without `-v`)
to keep your data.

---

---

## What's Next?

**Part 12** → The final chapter — deployment, CI/CD pipelines, Docker Hub, security best practices, and everything you need to take your Docker skills into the real world. You're almost there.

[Go to Part 12: Deployment & Best Practices →](../part-12-deployment-best-practices/)

---

*Part of the [Docker from Zero to Production](../README.md) learning series.*
