# Part 6: Flask + SQLite with Docker Volumes

In Part 5, we ran a Flask app inside Docker. It worked great -- but it had no memory. Every time the container was removed, everything was gone. There was no database, no saved data, nothing that survived past the container's lifetime.

In this part, we add a **SQLite database** and learn about **Docker Volumes** -- the tool that lets containers store data permanently.

---

## What We're Building

A **Todo App** where you can:
- Add new tasks
- Mark tasks as completed
- Delete tasks

All tasks are saved in a **SQLite database file** (`tasks.db`). SQLite is the simplest database in the world -- it stores everything in a single file. Python has built-in support for it (no extra packages needed).

But here is the problem we need to solve:

**When you delete a Docker container, ALL files inside it are destroyed.** That includes your database. Your users' data, gone. This is not a bug -- it is how Docker is designed. Containers are meant to be disposable.

So how do we keep the data safe? **Docker Volumes.**

---

## The Data Problem in Docker

Let's see the problem before we solve it. This demo uses a simple example.

### Step 1: Run a container and create a file inside it

```bash
docker run -it --name test-container python:3.11-slim bash
```

You are now inside the container. Create a file:

```bash
echo "My important data" > /tmp/mydata.txt
cat /tmp/mydata.txt
# Output: My important data
exit
```

### Step 2: Remove the container

```bash
docker rm test-container
```

### Step 3: Run a new container with the same name

```bash
docker run -it --name test-container python:3.11-slim bash
```

Try to read the file:

```bash
cat /tmp/mydata.txt
# Output: cat: /tmp/mydata.txt: No such file or directory
exit
```

**The file is gone.** The new container is a fresh start. It has no memory of the old container. This is the "data problem" in Docker.

```
Container 1:  Create data  -->  docker rm  -->  DATA GONE!
Container 2:  Fresh start, empty filesystem
```

Now imagine this was your database with thousands of user records. That is why we need volumes.

```bash
# Clean up
docker rm test-container
```

---

## Docker Volumes Explained

A **volume** is a folder on your computer's hard drive that is connected to a folder inside the container. When the container writes data to that folder, the data is actually saved on your computer -- not inside the container. So when the container is deleted, the data remains.

### The Three Types of Storage

Docker offers three ways to persist data:

#### 1. Named Volumes (recommended for most cases)

Docker creates and manages a folder on your computer. You don't need to know (or care) where it is stored -- Docker handles the path for you. You just give it a name.

```bash
docker volume create my-data
docker run -v my-data:/app/data my-image
```

#### 2. Bind Mounts (when you need direct access)

YOU choose the exact folder on your computer. The container sees it as a folder inside itself. This is useful when you want to see the files directly (for example, open the `.db` file with a SQLite viewer).

```bash
docker run -v C:/Users/YourName/my-data:/app/data my-image
```

#### 3. tmpfs Mounts (temporary, in memory)

Data is stored in RAM, not on disk. When the container stops, the data vanishes. Useful for sensitive data like passwords or session tokens that you don't want written to disk. We won't use this in our project, but it's good to know it exists.

```bash
docker run --tmpfs /app/temp my-image
```

### ASCII Diagram: How Volumes Work

```
YOUR COMPUTER (Host)                    DOCKER CONTAINER
========================               ========================

                                       ┌──────────────────────┐
                                       │  /app/               │
┌──────────────────────┐               │  ├── app.py          │
│                      │               │  ├── templates/       │
│  Docker Volume       │ <── mounted ──│  └── data/           │
│  (on your hard drive)│      as       │       └── tasks.db   │
│                      │               │                      │
│  tasks.db            │               └──────────────────────┘
│                      │
└──────────────────────┘
  Survives container
  removal!

Container deleted?  Volume still exists.
New container?      Mount the same volume. Data is back!
```

### Named Volume vs Bind Mount -- Comparison

| Feature | Named Volume | Bind Mount |
|---------|-------------|------------|
| Created by | `docker volume create` | You choose any folder |
| Location on disk | Docker manages it (hidden) | You control it (visible) |
| Command syntax | `-v my-vol:/app/data` | `-v /host/path:/app/data` |
| Can browse files easily? | No (hidden in Docker's internals) | Yes (normal folder on your PC) |
| Portable across machines? | Yes (name-based) | No (path is machine-specific) |
| Works on all OS? | Yes | Path format differs (Windows vs Linux) |
| Best for | Databases, app data | Development, config files |
| Managed by Docker? | Yes (`docker volume ls`) | No |

**Rule of thumb:** Use **named volumes** for databases and app data. Use **bind mounts** for development when you need to edit files directly.

---

## Project Structure

```
part-6-flask-sqlite/
├── app.py               # Flask app with SQLite database
├── requirements.txt     # Python dependencies (just Flask)
├── templates/
│   └── index.html       # HTML page for the todo list
├── Dockerfile           # Build instructions with VOLUME
├── .dockerignore        # Files Docker should ignore
└── README.md            # You are here
```

---

## Understanding the Code

### app.py -- Flask + SQLite

Our app uses Python's built-in `sqlite3` module. No need to install anything extra -- SQLite comes with Python for free.

#### Database Setup

```python
DATABASE_DIR = "/app/data"
DATABASE_PATH = os.path.join(DATABASE_DIR, "tasks.db")
```

We store the database in `/app/data/`. This is the folder we will mount a volume to. Everything else in `/app` (code, templates) is baked into the image. But `/app/data` holds user data that must survive container restarts.

#### Connecting to the Database

```python
def get_db():
    db = sqlite3.connect(DATABASE_PATH)
    db.row_factory = sqlite3.Row
    return db
```

`sqlite3.connect()` opens the database file. If the file does not exist, SQLite creates it automatically. `sqlite3.Row` lets us access columns by name (`row["title"]`) instead of by index (`row[0]`).

#### Creating the Table

```python
def init_db():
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
```

This runs when the app starts. `CREATE TABLE IF NOT EXISTS` is safe to call every time -- if the table already exists, it does nothing. Our table has:

| Column | Type | Purpose |
|--------|------|---------|
| `id` | INTEGER | Unique ID, auto-incrementing (1, 2, 3...) |
| `title` | TEXT | The task description |
| `done` | INTEGER | 0 = not done, 1 = done (SQLite has no boolean type) |
| `created_at` | TIMESTAMP | Automatically set to the current time |

#### The Routes

| Route | Method | What it does |
|-------|--------|-------------|
| `/` | GET | Shows all tasks as an HTML page |
| `/add` | POST | Receives form data and adds a new task |
| `/done/<id>` | GET | Marks a task as completed |
| `/delete/<id>` | GET | Deletes a task permanently |

**SQL queries used:**

```sql
-- Get all tasks, newest first
SELECT * FROM tasks ORDER BY created_at DESC

-- Add a new task
INSERT INTO tasks (title) VALUES (?)

-- Mark task as done
UPDATE tasks SET done = 1 WHERE id = ?

-- Delete a task
DELETE FROM tasks WHERE id = ?
```

The `?` placeholder is important for security. Never put user input directly in SQL strings -- that leads to SQL injection attacks. The `?` lets SQLite handle the escaping safely.

### templates/index.html -- The Todo Page

The template uses Jinja2 (Flask's template engine) to loop through tasks:

```html
{% for task in tasks %}
    <div class="task {{ 'task-done' if task.done else '' }}">
        <span>{{ task.title }}</span>
        <a href="/done/{{ task.id }}">Mark Done</a>
        <a href="/delete/{{ task.id }}">Delete</a>
    </div>
{% endfor %}
```

- `{% for task in tasks %}` loops over every task from the database
- `{{ task.title }}` displays the task text
- `{{ 'task-done' if task.done else '' }}` adds a CSS class for completed tasks (strikethrough style)
- The "Mark Done" and "Delete" links include the task's ID in the URL

---

## The JavaScript Frontend

In the original version of this app, every action (add a task, mark it done, delete it) caused a **full page reload**. Click "Add Task" and the entire page goes blank for a moment, then reloads with the new task. This works, but it feels clunky. Modern web apps update the page *without* reloading -- and that is what we added here.

### Why Add JavaScript?

Without JavaScript, here is what happens when you add a task:

```
1. User types "Learn Docker" and clicks "Add Task"
2. Browser sends a POST request to /add
3. Server adds the task to the database
4. Server sends back a redirect to /
5. Browser requests the home page again (GET /)
6. Server queries ALL tasks from the database
7. Server renders the full HTML page
8. Browser receives and displays the entire page
```

That is **8 steps** and the user sees a white flash while the page reloads. With JavaScript and the fetch API, it looks like this:

```
1. User types "Learn Docker" and clicks "Add Task"
2. JavaScript sends a POST request to /api/tasks
3. Server adds the task and returns it as JSON
4. JavaScript adds the new task card to the page
```

That is **4 steps**, no page reload, and the new task appears instantly. The same improvement applies to toggling and deleting tasks.

### What Is the Fetch API?

The **fetch API** is built into every modern browser. It lets JavaScript send HTTP requests to a server and receive responses -- all without reloading the page. No extra libraries needed (no jQuery, no axios).

Here is the simplest possible fetch call:

```javascript
// Send a GET request and read the JSON response
const response = await fetch('/api/tasks');
const data = await response.json();
console.log(data.tasks);  // Array of task objects
```

`fetch()` returns a **Promise** -- think of it as a placeholder for a value that will arrive later (when the server responds). We use `await` to wait for that value before continuing.

### The API Endpoints

We added four API routes to `app.py` alongside the original form-based routes. The API routes return **JSON** instead of HTML, which makes them easy for JavaScript to work with.

| Endpoint | Method | What It Does | Returns |
|----------|--------|-------------|---------|
| `/api/tasks` | GET | Get all tasks | `{"tasks": [...]}` |
| `/api/tasks` | POST | Create a new task | `{"task": {...}}` |
| `/api/tasks/<id>/toggle` | PUT | Toggle done/not done | `{"task": {...}}` |
| `/api/tasks/<id>` | DELETE | Delete a task | `{"message": "..."}` |

The original routes (`/add`, `/done/<id>`, `/delete/<id>`) still exist and still work. If JavaScript is disabled, the HTML form and links fall back to these routes automatically.

### How Adding a Task Works

When the user submits the form, JavaScript intercepts it:

```javascript
document.getElementById('add-form').addEventListener('submit', async function(event) {
    // Stop the browser from submitting the form normally
    event.preventDefault();

    // Get the title from the input field
    const title = document.getElementById('task-input').value.trim();

    // Send a POST request with JSON data
    const response = await fetch('/api/tasks', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ title: title })
    });

    if (response.ok) {
        const data = await response.json();
        // data.task = { id: 1, title: "Learn Docker", done: false, created_at: "..." }
        // Now add this task to the page dynamically...
    }
});
```

Key things happening here:
- `event.preventDefault()` stops the normal form submission (which would reload the page)
- `method: 'POST'` tells the server we are creating something new
- `headers: { 'Content-Type': 'application/json' }` tells the server the body is JSON (not form data)
- `JSON.stringify()` converts the JavaScript object `{ title: "Learn Docker" }` into the JSON string `'{"title": "Learn Docker"}'`
- `response.ok` is `true` when the server returns a success status code (200-299)
- `response.json()` parses the JSON response body into a JavaScript object

### How Toggling a Task Works

When the user clicks "Mark Done" (or "Undo"), we send a PUT request:

```javascript
async function toggleTask(taskId) {
    const response = await fetch('/api/tasks/' + taskId + '/toggle', {
        method: 'PUT'
    });

    if (response.ok) {
        const data = await response.json();
        // data.task.done is now true or false
        // Update the CSS class and button text...
    }
}
```

The API route **toggles** the status (unlike the original `/done/<id>` route which only marks tasks as done). This means users can undo a completed task by clicking "Undo".

### How Deleting a Task Works

When the user clicks "Delete", we send a DELETE request:

```javascript
async function deleteTask(taskId) {
    const response = await fetch('/api/tasks/' + taskId, {
        method: 'DELETE'
    });

    if (response.ok) {
        // Remove the task card from the page
        const taskElement = document.querySelector('.task[data-id="' + taskId + '"]');
        taskElement.remove();
    }
}
```

The `data-id` attribute on each task card lets JavaScript find the right element to remove. We set this attribute when the page first renders (via Jinja2) and when we dynamically create new task cards (via JavaScript).

### Server-Side Rendering + Client-Side Updates

Our approach combines two techniques:

1. **Server-side rendering (SSR):** When the page first loads, Flask and Jinja2 render the full HTML with all tasks. This means the page works immediately -- the user does not see an empty page while JavaScript loads.

2. **Client-side updates:** After the initial load, JavaScript handles all interactions. Adding, toggling, and deleting tasks happen without page reloads.

This is a common pattern in web development. The server provides the initial HTML, and JavaScript takes over for dynamic updates.

### The Fallback: It Still Works Without JavaScript

If a user has JavaScript disabled (some do for security or accessibility reasons), the app still works through the original form-based routes:

- The form submits to `/add` (normal POST, page reload)
- "Mark Done" links go to `/done/<id>` (page reload)
- "Delete" links go to `/delete/<id>` (page reload)

We use `<noscript>` tags to show the link-based buttons when JavaScript is off, and the JavaScript-powered buttons when it is on. A yellow warning banner also appears to let the user know that the page will reload on each action.

---

## Understanding the Dockerfile

Most of this Dockerfile is the same as Part 5. The new part is the **VOLUME instruction**.

### What's New: RUN mkdir and VOLUME

```dockerfile
RUN mkdir -p /app/data
```

Creates the data directory inside the image. This is where our SQLite database will live.

```dockerfile
VOLUME ["/app/data"]
```

This is the key instruction for this part. It tells Docker:

> "The `/app/data` folder should be treated as external storage. When a container is created from this image, create a volume for this path."

**What VOLUME does:**
- Marks `/app/data` as a mount point
- If you run the container WITHOUT specifying a volume (`-v`), Docker creates an anonymous volume automatically
- If you run WITH `-v`, your named volume or bind mount takes over

**What VOLUME does NOT do:**
- It does NOT create a named volume (you do that with `docker volume create` or `-v`)
- It does NOT back up your data
- It does NOT magically make data persist if you forget the `-v` flag in `docker run`

**Best practice:** Always explicitly use `-v` in your `docker run` command. Don't rely on the VOLUME instruction alone.

---

## Step-by-Step: Build and Run

### Step 1: Go to this folder

```bash
cd part-6-flask-sqlite
```

### Step 2: Build the Docker image

```bash
docker build -t flask-todo .
```

You should see Docker pull the Python image, install Flask, and copy your files. Look for the `mkdir -p /app/data` step.

### Step 3: Method 1 -- Named Volume (recommended)

#### Create a named volume

```bash
docker volume create todo-data
```

This creates a storage area managed by Docker. Think of it as a named USB drive that you can plug into any container.

#### Run the container with the volume

```bash
docker run -d -p 5000:5000 -v todo-data:/app/data --name todo-app flask-todo
```

Let's break this down:

| Flag | Meaning |
|------|---------|
| `-d` | Run in background |
| `-p 5000:5000` | Map port 5000 on your PC to port 5000 in the container |
| `-v todo-data:/app/data` | Connect the `todo-data` volume to `/app/data` in the container |
| `--name todo-app` | Name the container `todo-app` |
| `flask-todo` | Use the image we just built |

The `-v todo-data:/app/data` part is the magic. It says: "Take the volume called `todo-data` and mount it at `/app/data` inside the container." Now when the app writes `tasks.db` to `/app/data`, the file is actually stored in the volume on your computer.

#### Add some tasks

Open your browser and go to: [http://localhost:5000](http://localhost:5000)

Add a few tasks:
- "Learn Docker volumes"
- "Build a real project"
- "Deploy to production"

Mark one as done. You should see it with a strikethrough.

#### Now the real test -- destroy the container

```bash
docker stop todo-app
docker rm todo-app
```

The container is **gone**. In Part 5, this would mean all data is lost. But we used a volume...

#### Run a new container with the same volume

```bash
docker run -d -p 5000:5000 -v todo-data:/app/data --name todo-app flask-todo
```

Open [http://localhost:5000](http://localhost:5000) again.

**Your tasks are still there!** The volume kept the `tasks.db` file safe even after the container was deleted.

### Step 4: Method 2 -- Bind Mount (for direct access)

Stop and remove the previous container first:

```bash
docker stop todo-app
docker rm todo-app
```

Now run with a bind mount instead. Replace the path below with a real folder on your computer:

**Windows (PowerShell):**
```bash
docker run -d -p 5000:5000 -v C:/Users/YourName/todo-data:/app/data --name todo-app flask-todo
```

**Windows (Command Prompt):**
```bash
docker run -d -p 5000:5000 -v C:\Users\YourName\todo-data:/app/data --name todo-app flask-todo
```

**Mac/Linux:**
```bash
docker run -d -p 5000:5000 -v ~/todo-data:/app/data --name todo-app flask-todo
```

Add some tasks in the browser, then go look at the folder you specified. You will see a `tasks.db` file right there on your computer! You can open it with any SQLite viewer (like [DB Browser for SQLite](https://sqlitebrowser.org/)) and see your tasks in a table.

This is the advantage of bind mounts -- you can see and access the files directly.

### Step 5: Clean up

```bash
docker stop todo-app
docker rm todo-app
```

---

## Volume Management Commands

Here are the commands you need to manage Docker volumes.

### List all volumes

```bash
docker volume ls
```

Output looks like:
```
DRIVER    VOLUME NAME
local     todo-data
local     abc123def456    <-- anonymous volume (auto-generated name)
```

### Inspect a volume (see details)

```bash
docker volume inspect todo-data
```

Output:
```json
[
    {
        "CreatedAt": "2025-01-15T10:30:00Z",
        "Driver": "local",
        "Labels": {},
        "Mountpoint": "/var/lib/docker/volumes/todo-data/_data",
        "Name": "todo-data",
        "Options": {},
        "Scope": "local"
    }
]
```

The **Mountpoint** tells you where Docker stores the volume on your computer. On Linux this path works directly. On Windows and Mac, Docker runs inside a lightweight VM, so this path is inside that VM (not directly accessible from your file explorer -- use Docker Desktop to browse it instead).

### Remove a specific volume

```bash
docker volume rm todo-data
```

**Warning:** This deletes all data in the volume permanently! You cannot undo this. Docker will refuse to remove a volume that is currently used by a container -- you must stop and remove the container first.

### Remove all unused volumes

```bash
docker volume prune
```

This deletes every volume that is NOT currently attached to a running container. Docker will ask for confirmation before deleting.

```
WARNING! This will remove all local volumes not used by at least one container.
Are you sure you want to continue? [y/N]
```

**Be careful with this command.** If you have volumes with important data from stopped containers, they will be deleted.

### Where are volumes stored on disk?

| OS | Location |
|----|----------|
| Linux | `/var/lib/docker/volumes/` |
| Mac | Inside Docker Desktop's VM |
| Windows | Inside Docker Desktop's VM |

On Windows and Mac, Docker Desktop runs a hidden Linux VM. Volumes live inside that VM. The easiest way to browse them is using the CLI commands shown in the next section, or by using a bind mount (which stores files directly on your computer).

---

## Checking Volume Data from the CLI

You can verify your data is being saved correctly using Docker commands:

### Inspect a volume

```bash
docker volume inspect todo-data
```

This shows you metadata about the volume, including its mount point on disk.

### Browse files inside a volume

The easiest way to see what's inside a volume is to run a temporary container:

```bash
# List files in the volume
docker run --rm -v todo-data:/data alpine ls -la /data

# View the database file size
docker run --rm -v todo-data:/data alpine ls -lh /data/tasks.db
```

### Check mounts on a running container

```bash
docker inspect todo-app --format '{{json .Mounts}}'
```

This shows which volumes are connected and where they're mounted inside the container.

---

## Practice Exercises

### Exercise 1: See the data problem yourself

Run the app **without** a volume, add some tasks, then remove the container:

```bash
docker run -d -p 5000:5000 --name todo-no-volume flask-todo
```

Add a few tasks in the browser. Then:

```bash
docker stop todo-no-volume
docker rm todo-no-volume
docker run -d -p 5000:5000 --name todo-no-volume flask-todo
```

Visit [http://localhost:5000](http://localhost:5000). The tasks are gone! This is the data problem.

```bash
# Clean up
docker stop todo-no-volume
docker rm todo-no-volume
```

### Exercise 2: Prove named volumes survive container removal

```bash
docker volume create test-data
docker run -d -p 5000:5000 -v test-data:/app/data --name todo-vol flask-todo
```

Add 3 tasks. Then destroy and recreate:

```bash
docker stop todo-vol
docker rm todo-vol
docker run -d -p 5000:5000 -v test-data:/app/data --name todo-vol flask-todo
```

Your 3 tasks should still be there!

```bash
# Clean up
docker stop todo-vol
docker rm todo-vol
docker volume rm test-data
```

### Exercise 3: Use a bind mount and find the database file

```bash
mkdir ~/docker-todo-test
docker run -d -p 5000:5000 -v ~/docker-todo-test:/app/data --name todo-bind flask-todo
```

Add some tasks, then look inside `~/docker-todo-test/`. You should see `tasks.db`. Try opening it with [DB Browser for SQLite](https://sqlitebrowser.org/).

```bash
# Clean up
docker stop todo-bind
docker rm todo-bind
```

### Exercise 4: Share a volume between two containers

Run two containers using the **same** volume:

```bash
docker volume create shared-data
docker run -d -p 5000:5000 -v shared-data:/app/data --name todo-1 flask-todo
docker run -d -p 5001:5000 -v shared-data:/app/data --name todo-2 flask-todo
```

Add a task on [http://localhost:5000](http://localhost:5000), then check [http://localhost:5001](http://localhost:5001). The task appears on both because they share the same database file!

**Note:** In a real app, two processes writing to the same SQLite file can cause locking issues. For production, use a proper database server (PostgreSQL, MySQL) that handles concurrent access. This exercise is just to show how volume sharing works.

```bash
# Clean up
docker stop todo-1 todo-2
docker rm todo-1 todo-2
docker volume rm shared-data
```

### Exercise 5: Backup your volume data

You can copy data from a volume by running a temporary container:

```bash
docker run --rm -v todo-data:/source -v C:/Users/YourName/Desktop:/backup python:3.11-slim cp /source/tasks.db /backup/tasks-backup.db
```

This creates a throwaway container that mounts your volume at `/source` and your Desktop at `/backup`, copies the file, and then removes itself (`--rm`).

Alternatively, if you used a bind mount, the file is already on your PC -- just copy it normally!

### Exercise 6: List and clean up all volumes

```bash
# See all volumes
docker volume ls

# See details about one volume
docker volume inspect todo-data

# Remove a specific volume
docker volume rm todo-data

# Remove ALL unused volumes (be careful!)
docker volume prune
```

### Exercise 7: Check the anonymous volume

Run the app without `-v`:

```bash
docker run -d -p 5000:5000 --name todo-anon flask-todo
```

Now check volumes:

```bash
docker volume ls
```

You should see a volume with a long random name (like `abc123def456...`). This is the **anonymous volume** created by the `VOLUME` instruction in the Dockerfile. It works, but it is hard to find and reuse. This is why named volumes are better.

```bash
# Clean up
docker stop todo-anon
docker rm todo-anon
docker volume prune
```

### Exercise 8: Try running on a different port

Run the todo app on port 8080:

```bash
docker volume create todo-8080
docker run -d -p 8080:5000 -v todo-8080:/app/data --name todo-8080 flask-todo
```

Visit [http://localhost:8080](http://localhost:8080) and verify everything works.

```bash
# Clean up
docker stop todo-8080
docker rm todo-8080
docker volume rm todo-8080
```

---

## Common Errors

### Permission denied when using bind mount

**Error:**
```
sqlite3.OperationalError: unable to open database file
```

**Cause:** The container runs as root by default, but the folder on your computer might have restrictive permissions. On Linux, the container's user might not have permission to write to the host folder.

**Fix:** Make sure the host folder exists and is writable:

```bash
# Linux/Mac
mkdir -p ~/todo-data
chmod 777 ~/todo-data
docker run -v ~/todo-data:/app/data ...
```

On Windows, this is rarely an issue because Docker Desktop handles permissions automatically.

### Volume not found

**Error:**
```
docker: Error response from daemon: No such volume: my-volume
```

**Cause:** You typed a volume name in `docker run -v`, but that volume does not exist.

**Fix:** Create it first:
```bash
docker volume create my-volume
```

Or let Docker create it automatically -- if you use a name that does not exist, `docker run -v` creates the named volume for you:
```bash
docker run -v my-new-volume:/app/data ...
# Docker creates "my-new-volume" automatically
```

### SQLite database is locked

**Error:**
```
sqlite3.OperationalError: database is locked
```

**Cause:** Two processes are trying to write to the same SQLite file at the same time. This happens when you share a volume between two containers (Exercise 4).

**Fix:** SQLite is designed for single-writer scenarios. If you need multiple containers accessing the same database, use a proper database server like PostgreSQL or MySQL instead of SQLite. For learning purposes, just use one container per database file.

### Container data still disappears (forgot the -v flag)

**Symptom:** You set up a volume, but data still vanishes when you remove the container.

**Cause:** You forgot to include `-v` in your `docker run` command.

**Fix:** Always include the volume flag:
```bash
# WRONG - no volume, data will be lost
docker run -d -p 5000:5000 flask-todo

# RIGHT - volume attached, data survives
docker run -d -p 5000:5000 -v todo-data:/app/data flask-todo
```

The `VOLUME` instruction in the Dockerfile creates an anonymous volume, but it has a random name and is easy to lose. Always use `-v` explicitly.

### Port already in use

**Error:**
```
Bind for 0.0.0.0:5000 failed: port is already allocated
```

**Cause:** Another container (or program) is already using port 5000.

**Fix:** Either stop what is using port 5000, or use a different port:
```bash
docker run -d -p 8080:5000 -v todo-data:/app/data flask-todo
```

Then visit `http://localhost:8080` instead.

---

## What You Learned

After completing this part, you should understand:

- [ ] Why containers lose data when removed (the ephemeral filesystem)
- [ ] What Docker Volumes are and why they exist
- [ ] The difference between named volumes, bind mounts, and tmpfs
- [ ] How to use the `VOLUME` instruction in a Dockerfile
- [ ] How to create and use named volumes with `-v`
- [ ] How to use bind mounts for direct file access
- [ ] How to manage volumes (list, inspect, remove, prune)
- [ ] How SQLite works as a simple file-based database
- [ ] How to build a Flask app with database persistence
- [ ] That SQLite is not suitable for multi-container access (use PostgreSQL/MySQL instead)

---

---

## What's Next?

**Part 7** → We upgrade from SQLite to **PostgreSQL** and learn **Docker Compose** for running multiple containers together. Your apps are about to get serious.

[Go to Part 7: Flask + PostgreSQL with Docker Compose →](../part-7-flask-postgres/)

---

*Part of the [Docker from Zero to Production](../README.md) learning series.*
