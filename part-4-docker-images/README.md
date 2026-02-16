# Part 4: Dockerize a Python Script + Docker Images Deep Dive

In Part 3, you Dockerized a static HTML/CSS website using Nginx. Now it is time to do something more powerful -- run actual **Python code** inside a Docker container. And along the way, we are going to crack open Docker images and truly understand how they work inside.

By the end of this part, you will:
- Dockerize a real Python script (no web framework yet, just pure Python)
- Understand what Docker images really are and how layers work
- Read and write Dockerfiles confidently
- Know the difference between CMD, RUN, and ENTRYPOINT
- Tag, inspect, and push images to Docker Hub
- Build smaller, faster images using optimization tricks

---

## Table of Contents

1. [What We Are Building](#1-what-we-are-building)
2. [Project Structure](#2-project-structure)
3. [Step-by-Step: Write, Build, Run](#3-step-by-step-write-build-run)
4. [What Just Happened? -- Understanding Images](#4-what-just-happened----understanding-images)
5. [Image Layers Explained](#5-image-layers-explained)
6. [Understanding Our Dockerfile](#6-understanding-our-dockerfile)
7. [CMD vs RUN vs ENTRYPOINT](#7-cmd-vs-run-vs-entrypoint)
8. [Image Tags and Versions](#8-image-tags-and-versions)
9. [.dockerignore Explained](#9-dockerignore-explained)
10. [Inspecting Images](#10-inspecting-images)
11. [Push to Docker Hub](#11-push-to-docker-hub)
12. [Optimized Dockerfile](#12-optimized-dockerfile)
13. [Practice Exercises](#13-practice-exercises)
14. [Common Errors and Fixes](#14-common-errors-and-fixes)

---

## 1. What We Are Building

We are building a **Python script that runs entirely inside a Docker container**.

No Flask. No web server. Just pure Python -- printing information, reading files, and proving that your code is running inside an isolated container, not on your host machine.

**Why does this matter?** Think about it. You do not need Python installed on your computer to run Python code. Docker provides the Python runtime. Your friend on a Mac, your coworker on Linux, the intern on Windows -- they all run the exact same thing. Same Python version. Same files. Same output. Every. Single. Time.

This is the project where Docker starts to feel like a superpower.

After we get it running, we will slow down and understand *how* it all works -- what images really are, how layers and caching make builds fast, and how to make your images smaller and better.

---

## 2. Project Structure

```
part-4-docker-images/
|-- app.py               # Our Python script (prints container info)
|-- config.txt           # A config file the script reads
|-- Dockerfile           # Instructions to build the Docker image
|-- Dockerfile.optimized # A smaller, smarter version (we will get to this)
|-- .dockerignore        # Tells Docker which files to skip
|-- README.md            # You are here
```

That is it. A Python script, a config file, and two Dockerfiles. Let us get it running.

---

## 3. Step-by-Step: Write, Build, Run

Enough talking. Let us build something.

### Step 1: Navigate to the Project Folder

Open your terminal and go to the `part-4-docker-images` folder.

```bash
cd part-4-docker-images
```

Verify you are in the right place:

```bash
ls
```

You should see:

```
app.py    config.txt    Dockerfile    Dockerfile.optimized    .dockerignore    README.md
```

### Step 2: Look at the Python Script

Before we Dockerize anything, let us peek at what `app.py` does. Open it in your editor. You will see that it:

1. Prints a greeting
2. Shows the current date and time
3. Shows the Python version
4. Lists all files in the current directory (inside the container)
5. Reads and displays `config.txt`
6. Prints a success message

It is a simple script, but it is going to prove something important: your code is running *inside* a container, not on your host machine.

### Step 3: Look at the Dockerfile

Open `Dockerfile` in your editor. Here is what it looks like:

```dockerfile
FROM python:3.11-slim
LABEL maintainer="your-name@example.com"
LABEL description="Part 4 - Docker Images Deep Dive"
LABEL version="1.0"
WORKDIR /app
COPY . .
CMD ["python", "app.py"]
```

Seven lines. That is all it takes to package a Python script into a Docker image. We will break down every line later in Section 6, but for now, the gist is:

- Start with an image that has Python pre-installed
- Set up a working folder
- Copy our files in
- Tell Docker to run `python app.py` when the container starts

### Step 4: Build the Image

This is the moment. Run this command:

```bash
docker build -t image-demo .
```

Let us break this down:

| Part | Meaning |
|------|---------|
| `docker build` | Tell Docker to build a new image |
| `-t image-demo` | Give the image a name (tag). `-t` stands for "tag" |
| `.` | The build context -- "use the current folder." Docker sends all files here to the engine |

You will see output like this:

```
[+] Building 12.5s (8/8) FINISHED
 => [1/3] FROM python:3.11-slim@sha256:abc123...       10.2s
 => [2/3] WORKDIR /app                                   0.1s
 => [3/3] COPY . .                                       0.1s
 => exporting to image                                    0.1s
 => => naming to docker.io/library/image-demo             0.0s
```

The first time you build, Docker downloads the `python:3.11-slim` base image. This takes a minute or two. After that, it is cached and future builds are lightning fast.

### Step 5: Run the Container

Here we go:

```bash
docker run image-demo
```

You should see output like this:

```
==================================================
  Hello from Docker Image Deep Dive!
==================================================

Current Date & Time : 2025-01-15 10:30:45

Python Version      : 3.11.7 (main, Dec 15 2024, ...)

Files in current directory (/app):
----------------------------------------
  [FILE] app.py (1542 bytes)
  [FILE] config.txt (186 bytes)

Reading config.txt:
----------------------------------------
  app_name=DockerImageDemo
  version=1.0
  message=Learning Docker Images is fun!

==================================================
  Container is running successfully!
==================================================
```

**You just ran Python code inside a Docker container.** Read that output carefully:

- The Python version is 3.11.x -- it came from the Docker image, not your computer.
- The working directory is `/app` -- a folder inside the container, not your project folder.
- The only files visible are `app.py` and `config.txt` -- the `.dockerignore` file kept everything else out.

If you see that output, congratulations. You have Dockerized your first Python application. Take a moment to appreciate that -- this is the workflow that runs most of the internet.

### Step 6: Run It Again

Run the same command again:

```bash
docker run image-demo
```

Notice the date and time changed. Every `docker run` creates a **brand new container**. Each one is isolated and independent. When the script finishes, the container stops.

Check your stopped containers:

```bash
docker ps -a
```

You will see two stopped containers, both from the `image-demo` image. Each `docker run` created a separate one.

---

## 4. What Just Happened? -- Understanding Images

Alright, you built and ran it. It worked. But what actually happened behind the scenes? Let us slow down and understand every piece.

### What Is a Docker Image?

Think of it like cooking:

| Cooking | Docker |
|---------|--------|
| Recipe (written instructions) | **Dockerfile** |
| Finished meal (the actual food) | **Docker Image** |
| A plate of that meal being served | **Container** |

A **recipe** tells you exactly what ingredients to use and what steps to follow. But the recipe itself is not food -- you cannot eat it. You have to **cook it** to get the finished meal.

Same with Docker:
- A **Dockerfile** is the recipe -- the written instructions.
- An **image** is the finished product built from those instructions. It is a read-only template that contains the OS, your files, your Python runtime, and everything needed to run your app.
- A **container** is what you get when you "run" that image. It is a living, running instance.

### Key Facts About Images

```
Dockerfile = Instructions (text file you write)
Image      = Read-only template (built from the Dockerfile)
Container  = Running instance of an image

One image can create MANY containers.
Deleting a container does NOT delete the image.
```

Think of an image like a stamp. You can press the same stamp on 100 different papers (100 containers), but the stamp itself (the image) stays the same.

### Where Do Images Come From?

Images come from three places:

1. **Docker Hub** -- A public library of pre-made images (like `python`, `nginx`, `ubuntu`)
2. **You build them** -- Using a Dockerfile (what we just did)
3. **Someone shares them** -- Exported as `.tar` files or pushed to a private registry

When we wrote `FROM python:3.11-slim`, we used option 1 to grab a pre-made image, and then we built our own image on top of it using option 2.

---

## 5. Image Layers Explained

This is one of the most important concepts in Docker. Read this carefully.

### Every Instruction Creates a Layer

When Docker builds an image from a Dockerfile, each instruction (`FROM`, `COPY`, `RUN`, etc.) creates a new **layer**. Think of layers like transparent sheets stacked on top of each other.

Here are the layers created by our Dockerfile:

```
    +---------------------------+
    |  Layer 5: CMD python app  |  <- What to run
    +---------------------------+
    |  Layer 4: COPY . .        |  <- Your app files
    +---------------------------+
    |  Layer 3: WORKDIR /app    |  <- Set directory
    +---------------------------+
    |  Layer 2: LABEL ...       |  <- Metadata
    +---------------------------+
    |  Layer 1: FROM python:3.11|  <- Base OS + Python
    +---------------------------+
```

Each layer only stores the *changes* from the layer below it. Layer 1 is a full operating system with Python. Layer 3 adds an empty `/app` folder. Layer 4 adds your files. The final image is all these layers combined.

### Why Layers Matter

This is not just a technical detail. Layers directly affect your daily Docker experience in three important ways:

**1. Caching -- Fast Rebuilds**

If a layer has not changed, Docker reuses the cached version. This makes rebuilds FAST. Only the changed layer and everything after it gets rebuilt.

Try this: edit `config.txt` (change the message) and rebuild:

```bash
docker build -t image-demo .
```

Watch the output. You will see Docker say `CACHED` for the `FROM` and `WORKDIR` layers, and only redo the `COPY` layer. That is layer caching in action. Instead of downloading Python again (10+ seconds), Docker skips straight to copying your files (0.1 seconds).

**2. Sharing -- Save Disk Space**

If two images both use `python:3.11-slim` as their base, Docker stores that base layer only ONCE on your computer. Ten images using the same base? Still stored once.

**3. Efficiency -- Smaller = Faster**

Smaller layers = smaller image = faster downloads and deployments. This is why we will learn about optimized Dockerfiles later in this chapter.

### See the Layers Yourself

Run this command to see every layer in your image:

```bash
docker history image-demo
```

You will see output like this:

```
IMAGE          CREATED        CREATED BY                                      SIZE
a1b2c3d4e5     2 minutes ago  CMD ["python" "app.py"]                         0B
b2c3d4e5f6     2 minutes ago  COPY . .                                        1.2kB
c3d4e5f6g7     2 minutes ago  WORKDIR /app                                    0B
d4e5f6g7h8     2 minutes ago  LABEL maintainer=your-name@example.com          0B
<base layers>  2 weeks ago    ...                                             150MB
```

**How to read this:**

| Column | Meaning |
|--------|---------|
| IMAGE | Short ID of that layer |
| CREATED | When it was built |
| CREATED BY | The Dockerfile instruction that made it |
| SIZE | How much space that layer adds |

Notice: `CMD` and `LABEL` add **0 bytes**. They are just metadata -- instructions and sticky notes. The `COPY` layer is tiny (just our two files). The **base image** is the biggest part (~150 MB for `python:3.11-slim`). That tells you where the real weight is.

> **Key takeaway:** If you want to make your image smaller, changing the base image has the biggest impact. We will do exactly that in Section 12.

---

## 6. Understanding Our Dockerfile

Now that you have built and run the image, and you understand layers, let us go through the Dockerfile line by line. This time, each line should make much more sense.

### The Full Dockerfile

```dockerfile
FROM python:3.11-slim
LABEL maintainer="your-name@example.com"
LABEL description="Part 4 - Docker Images Deep Dive"
LABEL version="1.0"
WORKDIR /app
COPY . .
CMD ["python", "app.py"]
```

### Line-by-Line Breakdown

#### `FROM python:3.11-slim`

- **What it does:** Sets the base image. Every Dockerfile MUST start with `FROM`.
- **Think of it as:** "Start with a computer that already has Python 3.11 installed."
- **Why `slim`?** The full `python:3.11` image is ~1 GB. The `slim` version removes extra tools we do not need, bringing it down to ~150 MB. That is roughly 85% smaller.
- **What is inside it?** A minimal Debian Linux operating system + Python 3.11 + pip. Nothing else.

#### `LABEL maintainer="your-name@example.com"`

- **What it does:** Adds metadata (information) to the image.
- **Think of it as:** Sticking a label on a box that says who packed it.
- **Does it affect the app?** No. Labels are just notes. They add 0 bytes to the image size.
- **Who reads them?** Other developers, automated tools, and Docker registries.

#### `WORKDIR /app`

- **What it does:** Sets the working directory inside the container to `/app`.
- **Think of it as:** Opening a terminal and typing `cd /app`.
- **Bonus:** If `/app` does not exist, Docker creates it automatically.
- **Why do this?** Without it, your files would be dumped into the root (`/`) directory of the container, mixed in with system files. That is messy. `/app` keeps things organized.

#### `COPY . .`

- **What it does:** Copies files from your project folder into the container.
- **Left dot (`.`):** Everything in your project folder (the build context).
- **Right dot (`.`):** The current WORKDIR inside the container (`/app`).
- **Important:** Files listed in `.dockerignore` are skipped. That is why you only saw `app.py` and `config.txt` inside the container -- the `Dockerfile`, `README.md`, and other files were excluded.

#### `CMD ["python", "app.py"]`

- **What it does:** Tells Docker what command to run when the container starts.
- **Format:** This is the "exec form" (preferred). Each part goes in its own quotes.
- **Only one CMD:** If you write multiple CMDs, only the LAST one counts.
- **When does it run?** Not during `docker build`. Only during `docker run`.

---

## 7. CMD vs RUN vs ENTRYPOINT

Beginners often confuse these three. They all look like commands, but they run at completely different times and serve completely different purposes.

### The Quick Comparison

| Instruction | When Does It Run? | Purpose | Example |
|-------------|-------------------|---------|---------|
| `RUN` | During **build** time (`docker build`) | Install software, create folders, download files | `RUN pip install flask` |
| `CMD` | At **run** time (`docker run`) | The default command the container runs | `CMD ["python", "app.py"]` |
| `ENTRYPOINT` | At **run** time (`docker run`) | Like CMD, but harder to override | `ENTRYPOINT ["python", "app.py"]` |

### Think of It This Way

- **`RUN`** = "Do this while you are building the house." (Install plumbing, paint the walls.)
- **`CMD`** = "When someone moves in, this is what they should do first." (A suggestion -- the tenant can ignore it.)
- **`ENTRYPOINT`** = "When someone moves in, they MUST do this." (A requirement -- locked in.)

### RUN Examples (Runs During Build)

```dockerfile
RUN pip install flask
RUN mkdir /data
RUN apt-get update && apt-get install -y curl
```

Every `RUN` instruction creates a new layer in the image. The results of `RUN` are baked into the image permanently. You can have as many `RUN` instructions as you need.

### CMD Example (Runs When Container Starts)

```dockerfile
CMD ["python", "app.py"]
```

This is what our Dockerfile uses. When you run `docker run image-demo`, Docker executes `python app.py` inside the container.

But here is the thing -- `CMD` can be easily overridden:

```bash
docker run image-demo echo "hello"
# This REPLACES the CMD. It runs "echo hello" instead of "python app.py".
```

```bash
docker run image-demo python -c "print('override!')"
# This runs a different Python command entirely.
```

### ENTRYPOINT Example (Also Runs When Container Starts)

```dockerfile
ENTRYPOINT ["python", "app.py"]
```

This looks the same as `CMD`, but it behaves differently:

```bash
docker run image-demo echo "hello"
# This APPENDS "echo hello" as arguments to the ENTRYPOINT.
# So it actually runs: python app.py echo hello
```

To override an `ENTRYPOINT`, you need the `--entrypoint` flag:

```bash
docker run --entrypoint echo image-demo "hello"
```

### CMD vs ENTRYPOINT Summary

| Feature | CMD | ENTRYPOINT |
|---------|-----|------------|
| Purpose | Default command (a suggestion) | Fixed command (a requirement) |
| Override | Easy -- just add a command after the image name | Hard -- need `--entrypoint` flag |
| Best for | General-purpose images | Single-purpose images (like a CLI tool) |

**Rule of thumb for beginners:** Just use `CMD`. You will need `ENTRYPOINT` later when you build more advanced images, but `CMD` works perfectly for now.

---

## 8. Image Tags and Versions

When we built our image, we named it `image-demo`. But Docker images also have **tags** -- version labels that help you track different versions of the same image.

### What is `:latest`?

When you build or pull an image without specifying a tag, Docker automatically uses `:latest`:

```bash
docker build -t image-demo .     # Same as image-demo:latest
docker pull python                # Same as python:latest
```

But here is a common misconception: **`:latest` does NOT mean "newest."** It is just the default tag name. It points to whatever was last built or pushed without a specific tag. It could be outdated.

### Building with a Version Tag

Let us build a versioned image:

```bash
docker build -t image-demo:v2 .
```

Now you have two tags:
- `image-demo:latest` (from the first build)
- `image-demo:v2` (explicitly tagged)

Check them:

```bash
docker images | findstr image-demo
```

(On Mac/Linux, use `grep` instead of `findstr`.)

### Adding Tags to Existing Images

You can add a new tag to an existing image without rebuilding:

```bash
docker tag image-demo:latest image-demo:v1
```

This does NOT create a copy. Both tags point to the same image (same IMAGE ID). It is like giving someone a nickname -- same person, different name.

### Naming Convention for Docker Hub

If you want to push an image to Docker Hub, it must follow this format:

```
username/image-name:tag
```

Examples:

```bash
docker tag image-demo:v1 johndoe/image-demo:v1
docker tag image-demo:v1 johndoe/image-demo:latest
```

| Part | Meaning |
|------|---------|
| `johndoe` | Your Docker Hub username |
| `image-demo` | The image name (you choose this) |
| `v1` | The version tag (you choose this) |

### Tagging Best Practices

```
DO:     myapp:1.0, myapp:1.1, myapp:2.0       (version numbers)
DO:     myapp:stable, myapp:beta               (release stages)
DO:     myapp:20250115                         (date-based)

DON'T:  Only use :latest for everything
        (you will lose track of which version is which)
```

> **Why does this matter?** Imagine you deploy `myapp:latest` to production. It works great. Two weeks later, someone pushes a broken version. Now `:latest` points to the broken version, and your production server pulls it. If you had used `myapp:1.0` and `myapp:1.1`, you would know exactly which version is deployed and could roll back instantly.

---

## 9. .dockerignore Explained

### Why It Matters

When you run `docker build .`, Docker sends every file in your folder to the Docker engine. This is called the **build context**.

Without a `.dockerignore`:
- Your `.git` folder (could be 100+ MB) gets sent
- Your `.env` file with secrets gets sent
- Your `__pycache__` junk gets sent
- Your `node_modules` (if any) gets sent

This makes builds **slower** and images **bigger**. Worse, you might accidentally bake secrets (passwords, API keys) into your image for the world to see.

### Our .dockerignore File

Open the `.dockerignore` file in your editor. Here is what each line does:

```
__pycache__       # Python cache files (not needed in the container)
*.pyc             # Compiled Python files (not needed)
*.pyo             # Optimized Python files (not needed)
.git              # Git history (can be huge, not needed)
.gitignore        # Git config (not needed)
.env              # Secret environment variables (NEVER include!)
.env.local        # More secrets
.env.production   # Even more secrets
README.md         # Documentation (container does not need it)
LICENSE           # License file (not needed in container)
Dockerfile        # The recipe is not an ingredient
Dockerfile.*      # Optimized Dockerfile too
.vscode           # Editor config
.idea             # Editor config
*.swp             # Vim temp files
*.swo             # Vim temp files
.DS_Store         # macOS junk
Thumbs.db         # Windows junk
```

### Remember the Output?

Go back and look at the output from Step 5. The file listing showed:

```
Files in current directory (/app):
----------------------------------------
  [FILE] app.py (1542 bytes)
  [FILE] config.txt (186 bytes)
```

Only two files. Not the Dockerfile, not the README, not the `.dockerignore` itself. They were all excluded. That is `.dockerignore` doing its job.

### The .dockerignore Experiment

Want to see the difference? Try this:

1. Build with `.dockerignore` present:
   ```bash
   docker build -t demo:with-ignore .
   ```

2. Temporarily rename `.dockerignore` and rebuild:
   ```bash
   ren .dockerignore .dockerignore.bak
   docker build -t demo:without-ignore .
   ren .dockerignore.bak .dockerignore
   ```

   (On Mac/Linux, use `mv` instead of `ren`.)

3. Compare sizes:
   ```bash
   docker images | findstr demo
   ```

You will see the image without `.dockerignore` is slightly larger because it includes the Dockerfile, README, and other unnecessary files.

---

## 10. Inspecting Images

Docker gives you several commands to look inside images. These are your detective tools.

### `docker images` -- List All Images

```bash
docker images
```

Output:

```
REPOSITORY    TAG       IMAGE ID       CREATED          SIZE
image-demo    latest    a1b2c3d4e5f6   5 minutes ago    155MB
image-demo    v2        a1b2c3d4e5f6   5 minutes ago    155MB
python        3.11-slim 9876543210ab   2 weeks ago      150MB
```

**How to read it:**

| Column | Meaning |
|--------|---------|
| REPOSITORY | The name of the image |
| TAG | The version label |
| IMAGE ID | A unique 12-character ID |
| CREATED | When the image was built |
| SIZE | Total size of the image |

**Notice:** `image-demo:latest` and `image-demo:v2` have the **same IMAGE ID**. That means they are the same image with two different names. Docker does not store it twice.

### `docker history` -- See Image Layers

```bash
docker history image-demo
```

This shows every layer in the image, what instruction created it, and how much size it added. This is the command you use to understand WHY an image is big.

**Tip:** Use `--no-trunc` to see the full commands (they get cut off by default):

```bash
docker history --no-trunc image-demo
```

### `docker inspect` -- Detailed Metadata

```bash
docker inspect image-demo
```

This dumps a big JSON blob with everything about the image: labels, environment variables, the CMD command, layer hashes, creation date, and more.

**Tip:** Use `--format` to extract specific info instead of reading the whole blob:

```bash
# Get the CMD
docker inspect --format='{{.Config.Cmd}}' image-demo

# Get all labels
docker inspect --format='{{json .Config.Labels}}' image-demo
```

The labels command should return something like:

```json
{"description":"Part 4 - Docker Images Deep Dive","maintainer":"your-name@example.com","version":"1.0"}
```

Those are the three `LABEL` instructions from our Dockerfile.

### Compare Base Image Sizes

This is worth seeing at least once. Different variants of the Python image have wildly different sizes:

```
python:3.11         ~1.0 GB    Full image with lots of tools
python:3.11-slim    ~150 MB    Stripped down, most tools removed
python:3.11-alpine  ~50 MB     Tiny Alpine Linux base
```

You can pull and compare them:

```bash
docker pull python:3.11
docker pull python:3.11-slim
docker pull python:3.11-alpine
docker images | findstr python
```

That is a **20x size difference** between the full image and Alpine. For a simple script like ours, the smaller variants work perfectly.

---

## 11. Push to Docker Hub

Docker Hub is like GitHub, but for Docker images. It is where you share your images with the world (or with your team). Let us push our image there.

### Step 1: Create a Docker Hub Account

Go to [https://hub.docker.com](https://hub.docker.com) and sign up for a free account.

### Step 2: Log In from the Terminal

```bash
docker login
```

It will ask for your username and password. Type them in (the password will not show as you type -- that is normal).

```
Login with your Docker ID to push and pull images from Docker Hub.
Username: yourusername
Password:
Login Succeeded
```

### Step 3: Tag Your Image for Docker Hub

Docker Hub needs the image name to include your username:

```bash
docker tag image-demo:latest yourusername/image-demo:v1
```

Replace `yourusername` with your actual Docker Hub username.

### Step 4: Push the Image

```bash
docker push yourusername/image-demo:v1
```

You will see Docker uploading each layer:

```
The push refers to repository [docker.io/yourusername/image-demo]
5f70bf18a086: Pushed
a1b2c3d4e5f6: Pushed
...
v1: digest: sha256:abc123... size: 1234
```

Notice that Docker pushes **individual layers**. If the base `python:3.11-slim` layer already exists on Docker Hub (which it does, because it is a public image), Docker skips uploading it. It only uploads the layers you added. This is layer sharing in action.

### Step 5: Verify on Docker Hub

1. Go to [https://hub.docker.com](https://hub.docker.com)
2. Log in
3. Click on your profile -> "My Repositories"
4. You should see `yourusername/image-demo` listed there

### Step 6: Anyone Can Now Pull Your Image

```bash
docker pull yourusername/image-demo:v1
```

Anyone in the world can run this command to download and use your image. They do not need your source code, your Dockerfile, or even Python installed. They just pull and run.

That is the power of container images. You ship the entire runtime -- code, dependencies, configuration, everything -- in one package.

---

## 12. Optimized Dockerfile

We included a second Dockerfile called `Dockerfile.optimized`. Let us see how small we can make our image.

### Regular Dockerfile

```dockerfile
FROM python:3.11-slim       # ~150 MB base
WORKDIR /app
COPY . .                    # Copies everything at once
CMD ["python", "app.py"]
```

### Optimized Dockerfile

```dockerfile
FROM python:3.11-alpine     # ~50 MB base (3x smaller!)
WORKDIR /app
COPY config.txt .           # Rarely changes -> cached
COPY app.py .               # Changes often -> copy last
CMD ["python", "app.py"]
```

### What Changed and Why

| Change | Why |
|--------|-----|
| `python:3.11-slim` -> `python:3.11-alpine` | Alpine Linux is ~100 MB smaller. Less attack surface, faster downloads. |
| `COPY . .` -> individual `COPY` commands | Better layer caching. If only `app.py` changes, the `config.txt` layer is reused from cache. |

### The Layer Caching Trick in Detail

This deserves extra attention because it is a pattern you will use in every Dockerfile you write.

With `COPY . .`, any file change invalidates the entire COPY layer. Docker has to redo it.

With individual COPYs ordered by change frequency:

```dockerfile
COPY config.txt .    # Layer 1: rarely changes -> almost always cached
COPY app.py .        # Layer 2: changes often -> only this layer rebuilds
```

When you edit `app.py` and rebuild, Docker says:
- `FROM python:3.11-alpine` -- CACHED
- `WORKDIR /app` -- CACHED
- `COPY config.txt .` -- CACHED (config.txt did not change)
- `COPY app.py .` -- Changed! Rebuild from here.

Result: the rebuild takes less than a second instead of re-copying everything.

### Build and Compare

```bash
# Build the regular version
docker build -t demo:regular .

# Build the optimized version
docker build -t demo:optimized -f Dockerfile.optimized .

# Compare sizes
docker images | findstr demo
```

Expected output:

```
REPOSITORY   TAG          IMAGE ID       SIZE
demo         regular      a1b2c3d4e5f6   155MB
demo         optimized    f6g7h8i9j0k1   55MB
```

That is roughly a **100 MB difference** just from changing the base image. In production, this means faster deployments, less bandwidth, and less storage costs.

### When NOT to Use Alpine

Alpine uses `musl libc` instead of `glibc`. Some Python packages that rely on C extensions (like `numpy`, `pandas`, `scipy`) may fail to install or take a very long time to compile on Alpine.

| Use Case | Recommendation |
|----------|----------------|
| Simple scripts (no C extensions) | Alpine is great |
| Web apps with Flask/Django | Alpine usually works fine |
| Data science (numpy, pandas, scipy) | Stick with `slim` |
| Machine learning (tensorflow, pytorch) | Stick with `slim` or full |

For our simple script, Alpine is perfect.

---

## 13. Practice Exercises

Time to fly on your own. These exercises reinforce everything you learned. Try them without looking at the answers first.

### Exercise 1: Rebuild and Observe Caching

1. Build the image:
   ```bash
   docker build -t image-demo .
   ```
2. Immediately build it again (change nothing):
   ```bash
   docker build -t image-demo .
   ```
3. Watch the output. Every step should say `CACHED`. The second build should take under 1 second.

**Question:** Why was the second build so fast?

### Exercise 2: Break the Cache

1. Open `config.txt` and change the message to `message=I broke the cache!`
2. Rebuild:
   ```bash
   docker build -t image-demo .
   ```
3. Watch the output. Which steps are cached and which are rebuilt?
4. Run it and verify:
   ```bash
   docker run image-demo
   ```

### Exercise 3: Check the Image Size

```bash
docker images
```

Find `image-demo`. Write down: How big is it? ______ MB

### Exercise 4: View the Layers

```bash
docker history image-demo
```

**Question:** Which layer adds the most size? Why?

### Exercise 5: Build the Optimized Version

```bash
docker build -t demo:optimized -f Dockerfile.optimized .
docker images | findstr demo
```

**Question:** How much smaller is the optimized version compared to the regular version?

### Exercise 6: Modify and Tag

1. Open `app.py` and change the greeting to `"Hello from Version 2!"`
2. Rebuild with a new tag:
   ```bash
   docker build -t image-demo:v2 .
   ```
3. Run both versions:
   ```bash
   docker run image-demo:latest
   docker run image-demo:v2
   ```
4. Do they show different messages? (Careful -- this might surprise you.)

### Exercise 7: Override the CMD

Run the container but override the default command:

```bash
docker run image-demo echo "I just overrode the CMD!"
```

**Question:** What happened? Did `app.py` run? Why or why not?

Now try:

```bash
docker run image-demo python -c "print('Hello from inline Python!')"
```

**Question:** What does this tell you about how `CMD` works?

### Exercise 8: Inspect the Image

Run these commands and study the output:

```bash
docker inspect --format='{{.Config.Cmd}}' image-demo
docker inspect --format='{{json .Config.Labels}}' image-demo
```

**Question:** Can you find the three labels we set in the Dockerfile?

### Exercise 9: Push to Docker Hub

1. Create a Docker Hub account (if you do not have one)
2. Log in: `docker login`
3. Tag your image: `docker tag image-demo yourusername/image-demo:v1`
4. Push it: `docker push yourusername/image-demo:v1`
5. Check it on [https://hub.docker.com](https://hub.docker.com)

### Exercise 10: The .dockerignore Experiment

1. Rename `.dockerignore`:
   ```bash
   ren .dockerignore .dockerignore.bak
   ```
2. Build without it:
   ```bash
   docker build -t demo:no-ignore .
   ```
3. Rename it back:
   ```bash
   ren .dockerignore.bak .dockerignore
   ```
4. Build with it:
   ```bash
   docker build -t demo:with-ignore .
   ```
5. Run the version without `.dockerignore`:
   ```bash
   docker run demo:no-ignore
   ```
6. Look at the file listing in the output. Do you see extra files that should not be there?

---

## 14. Common Errors and Fixes

### Error: "COPY failed: file not found"

```
COPY failed: file not found in build context
```

**Cause:** The file you are trying to COPY does not exist in your project folder, or it is listed in `.dockerignore`.

**Fix:**
- Make sure the file exists: `dir` (Windows) or `ls -la` (Mac/Linux)
- Check `.dockerignore` -- is the file accidentally excluded?
- Make sure you are running `docker build` from the correct folder

### Error: "build context too large"

```
Sending build context to Docker daemon  500MB
```

**Cause:** Docker is sending too many files. You probably have large files (like `.git`, `node_modules`, or data files) in your project folder.

**Fix:**
- Add a `.dockerignore` file
- List large folders and unnecessary files in it

### Error: Docker Hub authentication failed

```
denied: requested access to the resource is denied
```

**Cause:** You are not logged in, or the image name does not include your username.

**Fix:**
1. Log in first: `docker login`
2. Make sure the image tag starts with your username:
   ```bash
   # Wrong:
   docker push image-demo:v1

   # Right:
   docker push yourusername/image-demo:v1
   ```

### Error: "no matching manifest for windows"

```
no matching manifest for windows/amd64
```

**Cause:** You are running Docker on Windows and the image only supports Linux.

**Fix:** Make sure Docker Desktop is set to use **Linux containers**. Right-click the Docker icon in your system tray and select "Switch to Linux containers."

### Error: "Cannot connect to the Docker daemon"

```
Cannot connect to the Docker daemon at unix:///var/run/docker.sock
```

**Cause:** Docker is not running.

**Fix:** Start Docker Desktop (on Windows/Mac) or run `sudo systemctl start docker` (on Linux).

### Error: "tag does not exist"

```
Error: No such image: image-demo:v3
```

**Cause:** You are trying to run or tag a version that does not exist.

**Fix:** Check what tags you have:
```bash
docker images | findstr image-demo
```

Use a tag that actually exists, or build a new one.

---

## What Is Next?

In **Part 5**, we will Dockerize a **Flask web application** -- a real Python web server with routes, HTML templates, and `requirements.txt`. You will learn how to install Python packages inside a Docker image using `RUN pip install`, and how to map ports so you can visit the app in your browser.

The jump from "Python script" to "Python web app" is where Docker starts to feel truly essential. See you there.

---

**You just Dockerized a Python script, understood image layers, pushed to Docker Hub, and built an optimized image. That is a lot. Take your time with the exercises before moving on.**

[Go to Part 5: Dockerize a Flask App →](../part-5-flask-app/)

---

*Part of the [Docker from Zero to Production](../README.md) learning series.*
