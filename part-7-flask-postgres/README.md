# Part 7: Flask + PostgreSQL with Docker Compose

In this part, we upgrade from SQLite (Part 6) to **PostgreSQL** and learn **Docker Compose** for running multiple containers together.

---

## What We Are Building

A **Book Library** web application where you can:
- Add books (title, author, year)
- View all books in a table
- Delete books
- Get all books as JSON (API endpoint)

The app has **two parts** running in **two separate containers**:

```
 Your Browser
      |
      v
 +-----------+          +-------------+
 | Flask App | -------> | PostgreSQL  |
 | (Python)  |  network | (Database)  |
 | Port 5000 |          | Port 5432   |
 +-----------+          +-------------+
   Container 1            Container 2
```

### Why PostgreSQL Instead of SQLite?

In Part 6, we used SQLite. It stores everything in a single file. That is great for learning, but has limits:

| Feature | SQLite | PostgreSQL |
|---------|--------|------------|
| Setup | No setup needed | Needs a server |
| Users at same time | One at a time | Many at once |
| Data size | Small datasets | Huge datasets |
| Production use | Rarely | Very common |
| Runs as | A file | A separate server |

**Real applications use PostgreSQL** (or MySQL, or similar). Now you learn to work with a real database server running in its own container.

---

## What is Docker Compose?

### The Problem

Imagine you need to run two containers: a web app and a database. Without Docker Compose, you would type something like:

```bash
# First, create a network
docker network create myapp-network

# Start the database
docker run -d \
  --name db \
  --network myapp-network \
  -e POSTGRES_USER=myuser \
  -e POSTGRES_PASSWORD=mypassword \
  -e POSTGRES_DB=bookstore \
  -v postgres_data:/var/lib/postgresql/data \
  -p 5432:5432 \
  postgres:15-alpine

# Build the web app
docker build -t myflaskapp .

# Start the web app
docker run -d \
  --name web \
  --network myapp-network \
  -e DB_HOST=db \
  -e POSTGRES_USER=myuser \
  -e POSTGRES_PASSWORD=mypassword \
  -e POSTGRES_DB=bookstore \
  -p 5000:5000 \
  myflaskapp
```

That is **painful**. Lots of flags to remember. Easy to make mistakes. And this is only TWO containers. Real apps might have 5-10 containers.

### The Solution: Docker Compose

Docker Compose lets you define **everything** in ONE file: `docker-compose.yml`. Then you start it all with ONE command:

```bash
docker compose up
```

That is it. One command to build images, create containers, set up the network, and start everything.

### Analogy

Think of it like this:

- **Without Docker Compose**: You have to remember every ingredient and every step of a recipe from memory. Every time you cook, you might forget something.
- **With Docker Compose**: You have a written recipe card that lists ALL ingredients and ALL steps. Anyone can follow it and get the same result every time.

The `docker-compose.yml` file IS that recipe card for your application.

---

## Project Structure

```
part-7-flask-postgres/
|-- app.py                 # Flask application (Python code)
|-- requirements.txt       # Python packages to install
|-- templates/
|   |-- index.html         # HTML page for the book library
|-- Dockerfile             # How to build the Flask image
|-- docker-compose.yml     # Defines BOTH containers + network + volume
|-- .env                   # Environment variables (DB credentials)
|-- .dockerignore          # Files to exclude from Docker build
|-- README.md              # You are reading this
```

---

## Understanding docker-compose.yml

Let us walk through the file section by section.

### The Full File (Simplified View)

```yaml
version: "3.8"

services:
  web:
    build: .
    ports:
      - "5000:5000"
    environment:
      - DB_HOST=db
      - POSTGRES_DB=bookstore
      - POSTGRES_USER=myuser
      - POSTGRES_PASSWORD=mypassword
    depends_on:
      - db
    restart: always

  db:
    image: postgres:15-alpine
    environment:
      - POSTGRES_USER=myuser
      - POSTGRES_PASSWORD=mypassword
      - POSTGRES_DB=bookstore
    ports:
      - "5432:5432"
    volumes:
      - postgres_data:/var/lib/postgresql/data
    restart: always

volumes:
  postgres_data:
```

### Line by Line Explanation

**`version: "3.8"`**
- The Docker Compose file format version. Use 3.8 -- it is widely supported.

**`services:`**
- A "service" is a container you want to run. Each service gets its own container.
- Our app has two services: `web` (Flask) and `db` (PostgreSQL).

**`web:` (Our Flask App)**

| Line | What It Does |
|------|--------------|
| `build: .` | Build a Docker image using the Dockerfile in the current folder (`.`) |
| `ports: "5000:5000"` | Map port 5000 on your machine to port 5000 in the container |
| `environment:` | Set environment variables inside the container |
| `DB_HOST=db` | Tell Flask the database hostname is "db" (the OTHER service's name!) |
| `depends_on: - db` | Start the `db` container before starting `web` |
| `restart: always` | Automatically restart if the container crashes |

**`db:` (PostgreSQL)**

| Line | What It Does |
|------|--------------|
| `image: postgres:15-alpine` | Use the official PostgreSQL image (no need to build -- it is pre-made) |
| `environment:` | PostgreSQL reads these to create the user, password, and database on first start |
| `ports: "5432:5432"` | Expose PostgreSQL port (optional, for external tools like pgAdmin) |
| `volumes:` | Attach a named volume so data survives container restarts |
| `restart: always` | Auto-restart if it crashes |

**`build` vs `image`**
- `build: .` = Build an image from your Dockerfile (for YOUR code)
- `image: postgres:15-alpine` = Download a pre-built image from Docker Hub (for third-party software)

**`depends_on` -- Important Caveat!**
- `depends_on` only controls **start order**. It starts `db` before `web`.
- It does **NOT** wait until PostgreSQL is fully ready to accept connections.
- That is why our `app.py` has a `wait_for_db()` function that retries the connection.

**`volumes:` (at the bottom)**
- Named volumes are declared at the bottom of the file.
- Docker manages where the data is actually stored on disk.
- This is like a USB drive that stays plugged in even if you throw away the container.

---

## Understanding the Code

### app.py Walkthrough

**Why environment variables for database config?**

```python
DB_HOST = os.environ.get("DB_HOST", "db")
DB_NAME = os.environ.get("POSTGRES_DB", "bookstore")
DB_USER = os.environ.get("POSTGRES_USER", "myuser")
DB_PASSWORD = os.environ.get("POSTGRES_PASSWORD", "mypassword")
```

We read settings from environment variables because:
1. **Security**: Passwords should never be written directly in code
2. **Flexibility**: Change the database without changing code
3. **Docker way**: Docker Compose passes these variables to the container

**The retry logic (wait_for_db)**

```python
def wait_for_db(max_retries=30, delay=2):
    for attempt in range(1, max_retries + 1):
        try:
            conn = psycopg2.connect(...)
            conn.close()
            return True  # Connected!
        except psycopg2.OperationalError:
            time.sleep(delay)  # Wait and try again
```

Why do we need this? When Docker Compose starts both containers, they start almost at the same time. PostgreSQL takes a few seconds to initialize. Flask starts faster. So Flask might try to connect BEFORE PostgreSQL is ready.

The solution: try to connect in a loop. If it fails, wait 2 seconds and try again. After 30 attempts (60 seconds), give up.

**How Flask talks to PostgreSQL**

```
Flask (app.py)
    |
    | uses psycopg2 library
    |
    v
PostgreSQL (running in "db" container)
    |
    | hostname = "db" (the service name from docker-compose.yml)
    | port = 5432 (PostgreSQL default)
    | database = bookstore
    | user = myuser
```

The key insight: in the Docker Compose network, the service name IS the hostname. So when we write `DB_HOST=db`, Flask connects to the `db` container using "db" as the hostname. Docker Compose handles the networking automatically.

---

## Step-by-Step: Build and Run

### Step 1: Go to the project folder

```bash
cd part-7-flask-postgres
```

### Step 2: Start everything with Docker Compose

```bash
docker compose up --build
```

What this command does:
1. **Reads** `docker-compose.yml`
2. **Builds** the Flask image (because we have `build: .`)
3. **Pulls** the PostgreSQL image from Docker Hub (if not already downloaded)
4. **Creates** a network for the two containers
5. **Creates** a named volume for PostgreSQL data
6. **Starts** the `db` container first (because of `depends_on`)
7. **Starts** the `web` container
8. **Shows logs** from both containers in your terminal

The `--build` flag forces Docker to rebuild the image. Use it when you change code.

### Step 3: Watch the logs

You will see something like this in your terminal:

```
db-1   | PostgreSQL init process complete; ready for start up.
db-1   | LOG:  database system is ready to accept connections
web-1  | Waiting for PostgreSQL at db:5432...
web-1  | Attempt 1/30: PostgreSQL not ready yet. Retrying in 2 seconds...
web-1  | PostgreSQL is ready! (connected on attempt 2)
web-1  | Books table is ready!
web-1  | Starting Flask app on http://0.0.0.0:5000
```

Notice:
- Lines starting with `db-1` come from the PostgreSQL container
- Lines starting with `web-1` come from the Flask container
- The Flask app waited for PostgreSQL to be ready (retry logic working!)

### Step 4: Open the app

Open your browser and go to: **http://localhost:5000**

You will see the Book Library page. Try adding some books:
- "The Docker Book" by James Turnbull, 2023
- "Python Crash Course" by Eric Matthes, 2019
- "Clean Code" by Robert Martin, 2008

### Step 5: Check the JSON API

Open: **http://localhost:5000/api/books**

You will see all your books in JSON format:

```json
{
  "total": 3,
  "books": [
    {
      "id": 3,
      "title": "Clean Code",
      "author": "Robert Martin",
      "year": 2008,
      "created_at": "2025-01-15T10:30:00"
    },
    ...
  ]
}
```

### Step 6: Stop everything

Press `Ctrl + C` in the terminal to stop, then run:

```bash
docker compose down
```

What `docker compose down` does:
1. Stops both containers
2. Removes both containers
3. Removes the network
4. Does **NOT** remove the volume (your data is safe!)

### Step 7: Start again in detached mode

```bash
docker compose up -d
```

The `-d` flag means "detached" -- containers run in the background. Your terminal stays free to use for other things.

To check if they are running:

```bash
docker compose ps
```

---

## Docker Compose Commands

Here is your complete cheat sheet for Docker Compose commands.

### Starting and Stopping

```bash
# Start all services (see logs in terminal)
docker compose up

# Start all services in background (detached)
docker compose up -d

# Start and force rebuild images
docker compose up --build

# Stop all services (Ctrl+C also works if not detached)
docker compose down

# Stop AND delete volumes (DELETES ALL DATA!)
docker compose down -v

# Stop services without removing them
docker compose stop

# Start stopped services (without recreating)
docker compose start

# Restart all services
docker compose restart
```

### Viewing Status and Logs

```bash
# See which services are running
docker compose ps

# See logs from ALL services
docker compose logs

# See logs and keep following (live updates)
docker compose logs -f

# See logs from only the web service
docker compose logs web

# See logs from only the database
docker compose logs -f db

# See last 50 lines of logs
docker compose logs --tail 50
```

### Building

```bash
# Build (or rebuild) images
docker compose build

# Build without using cache (clean build)
docker compose build --no-cache
```

### Running Commands Inside Containers

```bash
# Open a shell inside the web container
docker compose exec web sh

# Open a shell inside the database container
docker compose exec db sh

# Run a single command inside a container
docker compose exec web python --version
docker compose exec db psql --version
```

---

## How Containers Talk to Each Other

This is one of the most important concepts in Docker Compose.

### Docker Compose Creates a Network

When you run `docker compose up`, Docker Compose automatically creates a **bridge network** for your services. All services in the same `docker-compose.yml` file join this network.

### Service Name = Hostname

On this network, each service can be reached by its **service name**. So:
- The Flask app can reach PostgreSQL at hostname `db`
- If we had a third service called `redis`, we could reach it at hostname `redis`

```
+-------------------------------------------------------+
|                Docker Compose Network                  |
|                                                        |
|   +-----------+                   +-------------+      |
|   |    web    |  -- connects to   |     db      |      |
|   |  (Flask)  |  hostname: "db"   | (PostgreSQL)|      |
|   | port 5000 | ----------------> | port 5432   |      |
|   +-----------+                   +-------------+      |
|                                                        |
+-------------------------------------------------------+
         |                                  |
         | port 5000                        | port 5432
         v                                  v
   Your Browser                     pgAdmin / DBeaver
   localhost:5000                   localhost:5432
```

### This Is Why DB_HOST=db Works

In our `docker-compose.yml`, we set `DB_HOST=db`. Our Flask app uses this to connect:

```python
conn = psycopg2.connect(
    host="db",        # <-- This is the service name!
    database="bookstore",
    user="myuser",
    password="mypassword"
)
```

Docker translates "db" to the actual IP address of the PostgreSQL container. You never need to know the IP address.

---

## Connecting to PostgreSQL Directly

Sometimes you want to connect to the database directly to check your data.

### Method 1: From Inside the Container

```bash
# Connect to PostgreSQL using psql (inside the db container)
docker compose exec db psql -U myuser -d bookstore
```

Now you are inside the PostgreSQL command line. Try these SQL commands:

```sql
-- Show all tables
\dt

-- See all books
SELECT * FROM books;

-- Count books
SELECT COUNT(*) FROM books;

-- Find books by a specific author
SELECT * FROM books WHERE author = 'Eric Matthes';

-- Exit psql
\q
```

### Method 2: From Your Computer

Since we exposed port 5432, you can connect using any database tool:

| Tool | Connection Details |
|------|-------------------|
| **Host** | localhost |
| **Port** | 5432 |
| **Database** | bookstore |
| **Username** | myuser |
| **Password** | mypassword |

Popular tools:
- **pgAdmin** (free, official PostgreSQL GUI)
- **DBeaver** (free, works with many databases)
- **DataGrip** (paid, by JetBrains)
- **psql** (command line, if installed on your computer)

---

## Data Persistence: Volumes in Action

This is important to understand. Let us test it.

### Test 1: Data Survives `docker compose down`

```bash
# 1. Start the app
docker compose up -d

# 2. Add some books via the website (http://localhost:5000)

# 3. Stop and remove containers
docker compose down

# 4. Start again
docker compose up -d

# 5. Check the website -- your books are STILL there!
```

Why? Because `docker compose down` removes containers but NOT volumes. The PostgreSQL data lives in the `postgres_data` volume, which survives.

### Test 2: Data Is GONE with `docker compose down -v`

```bash
# 1. Start the app (if not running)
docker compose up -d

# 2. Add some books

# 3. Stop and remove containers AND volumes
docker compose down -v

# 4. Start again
docker compose up -d

# 5. Check the website -- your books are GONE!
```

The `-v` flag removes volumes too. All PostgreSQL data is deleted. The database starts fresh.

---

## Practice Exercises

Try these exercises to make sure you understand Docker Compose.

### Exercise 1: Run the App and Add Books
Start the application and add at least 5 books. Verify they show up in the table and in the JSON API (`/api/books`).

### Exercise 2: Data Persistence Test
1. Add a few books
2. Run `docker compose down` (without `-v`)
3. Run `docker compose up -d`
4. Check that your books are still there
5. Now run `docker compose down -v`
6. Run `docker compose up -d`
7. Verify the books are gone (volume was deleted)

### Exercise 3: View Logs of a Single Service
```bash
# Show only the Flask logs
docker compose logs web

# Show only the database logs
docker compose logs db
```

What do you see in each? Can you spot where Flask waits for PostgreSQL?

### Exercise 4: Connect to the Database Directly
```bash
docker compose exec db psql -U myuser -d bookstore
```

Once inside, run:
```sql
SELECT * FROM books;
\dt
\q
```

### Exercise 5: Get Inside the Flask Container
```bash
docker compose exec web sh
```

Once inside, explore:
```bash
ls
cat requirements.txt
python --version
env | grep POSTGRES
exit
```

Notice how the environment variables are set inside the container.

### Exercise 6: Change the Port
1. Edit `docker-compose.yml`: change `"5000:5000"` to `"8080:5000"`
2. Run `docker compose up --build`
3. Open http://localhost:8080 (not 5000!)
4. Change it back when done

### Exercise 7: Add a New Field (Challenge)
Add a "genre" field to the books:
1. Update the `CREATE TABLE` in `app.py` to include a `genre VARCHAR(100)` column
2. Update the `/add` route to accept genre from the form
3. Update `index.html` to show a genre input field and a genre column in the table
4. Run `docker compose down -v` (to delete old table)
5. Run `docker compose up --build` (to create new table with genre column)

### Exercise 8: Inspect the Volume
```bash
# List all Docker volumes
docker volume ls

# Inspect our PostgreSQL volume
docker volume inspect part-7-flask-postgres_postgres_data
```

Look at the output. Where is Docker storing the data on your computer?

---

## Common Errors and Fixes

### Error: "Connection refused"

```
psycopg2.OperationalError: could not connect to server: Connection refused
```

**Cause**: Flask tried to connect before PostgreSQL was ready.

**Fix**: The `wait_for_db()` function in `app.py` handles this automatically. If you still see this error, the database might need more time. Increase `max_retries` in the code.

### Error: "Password authentication failed"

```
FATAL: password authentication failed for user "myuser"
```

**Cause**: The password in `web` service does not match the password in `db` service.

**Fix**: Make sure `POSTGRES_PASSWORD` is the same in both services in `docker-compose.yml`. If you changed the password, you might need to delete the volume and start fresh:

```bash
docker compose down -v
docker compose up --build
```

### Error: "Port already in use"

```
Error: Bind for 0.0.0.0:5000 failed: port is already allocated
```

**Cause**: Another application (or a previous container) is using port 5000.

**Fix**: Either stop the other application, or change the port:

```yaml
ports:
  - "8080:5000"   # Use 8080 on your machine instead
```

### Error: "Database does not exist"

```
FATAL: database "bookstore" does not exist
```

**Cause**: The volume has old data from a different configuration.

**Fix**: Delete the volume and start fresh:

```bash
docker compose down -v
docker compose up --build
```

### Error: "docker compose command not found"

**Cause**: You might have an older Docker version.

**Fix**: Try using the hyphenated version:
```bash
docker-compose up --build
```

If that also fails, update Docker Desktop to the latest version.

---

## What We Learned

In this part, you learned:

1. **Docker Compose** - Define multi-container apps in one YAML file
2. **Services** - Each container is a "service" in docker-compose.yml
3. **Networking** - Containers talk to each other using service names as hostnames
4. **depends_on** - Controls container start order (but not readiness!)
5. **Retry pattern** - Wait for a service to be ready before connecting
6. **Named volumes** - Persist database data across container restarts
7. **build vs image** - Build your own images vs use pre-built ones
8. **PostgreSQL with Docker** - Run a real production database in a container
9. **Environment variables** - Pass configuration to containers securely

---

---

## What's Next?

**Part 8** → We go deeper into Docker Compose with advanced features — environment variables, healthchecks, override files for dev/prod, resource limits, and more. The tools that separate hobby projects from production setups.

[Go to Part 8: Docker Compose Deep Dive →](../part-8-compose-deep-dive/)

---

*Part of the [Docker from Zero to Production](../README.md) learning series.*
