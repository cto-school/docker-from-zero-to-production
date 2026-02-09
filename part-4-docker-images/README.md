# Part 4: Docker Images Deep Dive

In Part 3, you built your first Docker image. Now let's truly understand what images are, how they work inside, and how to make them better.

By the end of this part, you will:
- Understand what Docker images really are
- Know how image layers work
- Read and write Dockerfiles confidently
- Tag, inspect, and push images to Docker Hub
- Build smaller, faster images using optimization tricks

---

## Table of Contents

1. [What Are Docker Images?](#1-what-are-docker-images)
2. [Image Layers Explained](#2-image-layers-explained)
3. [Understanding Our Dockerfile](#3-understanding-our-dockerfile)
4. [Building the Image](#4-building-the-image)
5. [Image Tags and Versions](#5-image-tags-and-versions)
6. [.dockerignore Explained](#6-dockerignore-explained)
7. [Inspecting Images](#7-inspecting-images)
8. [Push to Docker Hub](#8-push-to-docker-hub)
9. [Optimized Dockerfile](#9-optimized-dockerfile)
10. [Practice Exercises](#10-practice-exercises)
11. [Common Errors and Fixes](#11-common-errors-and-fixes)

---

## 1. What Are Docker Images?

### The Simple Analogy

Think of it like cooking:

| Cooking | Docker |
|---------|--------|
| Recipe (written instructions) | **Docker Image** |
| Cooked dish (the actual food) | **Container** |
| Kitchen | Docker Engine |

A **recipe** tells you exactly what ingredients to use and what steps to follow. But the recipe itself is not food -- you cannot eat it. You have to **cook it** to get the actual dish.

Same with Docker:
- An **image** is a set of instructions (read-only template). It tells Docker what OS to use, what files to include, what software to install, and what command to run.
- A **container** is what you get when you "run" that image. It is a living, running instance.

### Key Facts About Images

```
Image = Read-only template
Container = Running instance of an image

One image can create MANY containers.
Deleting a container does NOT delete the image.
```

Think of an image like a stamp. You can press the same stamp on 100 different papers (100 containers), but the stamp itself (the image) stays the same.

### Where Do Images Come From?

Images come from three places:

1. **Docker Hub** -- A public library of pre-made images (like `python`, `nginx`, `ubuntu`)
2. **You build them** -- Using a Dockerfile (what we are doing in this part)
3. **Someone shares them** -- Exported as `.tar` files or pushed to a private registry

---

## 2. Image Layers Explained

This is one of the most important concepts in Docker. Read this carefully.

### Every Instruction Creates a Layer

When Docker builds an image from a Dockerfile, each instruction (`FROM`, `COPY`, `RUN`, etc.) creates a new **layer**. Think of layers like transparent sheets stacked on top of each other.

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

### Why Layers Matter

1. **Caching** -- If a layer has not changed, Docker reuses the cached version. This makes rebuilds FAST. Only the changed layer and everything after it gets rebuilt.

2. **Sharing** -- If two images both use `python:3.11-slim` as their base, Docker stores that base layer only ONCE on your computer. This saves disk space.

3. **Efficiency** -- Smaller layers = smaller image = faster downloads and deployments.

### See the Layers Yourself

After building your image (we will do this in Section 4), run:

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

Notice: `CMD` and `LABEL` add **0 bytes**. They are just metadata. The `COPY` layer is small (just our files). The **base image** is the biggest part (150 MB for python:3.11-slim).

---

## 3. Understanding Our Dockerfile

Let's go through our Dockerfile line by line.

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
- **Why slim?** The full `python:3.11` image is ~1 GB. The `slim` version removes extra tools we do not need, bringing it down to ~150 MB.

#### `LABEL maintainer="your-name@example.com"`

- **What it does:** Adds metadata (information) to the image.
- **Think of it as:** Sticking a label on a box that says who packed it.
- **Does it affect the app?** No. Labels are just notes. They add 0 bytes to the image.

#### `WORKDIR /app`

- **What it does:** Sets the working directory inside the container to `/app`.
- **Think of it as:** Opening a terminal and typing `cd /app`.
- **Bonus:** If `/app` does not exist, Docker creates it automatically.

#### `COPY . .`

- **What it does:** Copies files from your project folder into the container.
- **Left dot (.):** Everything in your project folder (the build context).
- **Right dot (.):** The current WORKDIR inside the container (`/app`).
- **Important:** Files listed in `.dockerignore` are skipped.

#### `CMD ["python", "app.py"]`

- **What it does:** Tells Docker what command to run when the container starts.
- **Format:** This is the "exec form" (preferred). Each part goes in its own quotes.
- **Only one CMD:** If you write multiple CMDs, only the LAST one counts.

### CMD vs ENTRYPOINT vs RUN

Beginners often confuse these three. Here is the simple version:

| Instruction | When Does It Run? | Purpose |
|-------------|-------------------|---------|
| `RUN` | During **build** time (when building the image) | Install software, create folders, download files |
| `CMD` | At **run** time (when starting a container) | The default command the container runs |
| `ENTRYPOINT` | At **run** time (when starting a container) | Like CMD, but harder to override |

**RUN example** (runs during build):
```dockerfile
RUN pip install flask
RUN mkdir /data
```

**CMD example** (runs when container starts):
```dockerfile
CMD ["python", "app.py"]
```

**ENTRYPOINT example** (also runs when container starts):
```dockerfile
ENTRYPOINT ["python", "app.py"]
```

**The difference between CMD and ENTRYPOINT:**

- `CMD` can be easily overridden:
  ```bash
  docker run image-demo echo "hello"
  # This REPLACES the CMD. It runs "echo hello" instead of "python app.py".
  ```

- `ENTRYPOINT` is harder to override:
  ```bash
  docker run image-demo echo "hello"
  # This APPENDS "echo hello" as arguments to the ENTRYPOINT.
  ```

**Rule of thumb for beginners:** Just use `CMD`. You will need `ENTRYPOINT` later, but `CMD` works perfectly for now.

---

## 4. Building the Image

Time to build! Make sure you are in the `part-4-docker-images` folder.

### Step 1: Navigate to the Folder

```bash
cd part-4-docker-images
```

### Step 2: Build the Image

```bash
docker build -t image-demo .
```

**Breaking this down:**

| Part | Meaning |
|------|---------|
| `docker build` | Tell Docker to build an image |
| `-t image-demo` | Give the image a name (tag). `-t` stands for "tag" |
| `.` | The build context. The dot means "use the current folder" |

**What is the build context?**

The dot (`.`) at the end is NOT just "where the Dockerfile is". It means: "Send ALL files in this folder to the Docker engine so it can use them during the build." That is why `.dockerignore` is important -- it keeps unnecessary files out of this context.

### Step 3: Watch the Build Output

You will see something like:

```
[+] Building 12.5s (8/8) FINISHED
 => [1/3] FROM python:3.11-slim@sha256:abc123...       10.2s
 => [2/3] WORKDIR /app                                   0.1s
 => [3/3] COPY . .                                       0.1s
 => exporting to image                                    0.1s
 => => naming to docker.io/library/image-demo             0.0s
```

**What each step means:**

- `[1/3] FROM python:3.11-slim` -- Docker downloads the base image (first time only; cached after that).
- `[2/3] WORKDIR /app` -- Docker creates the /app directory.
- `[3/3] COPY . .` -- Docker copies your files into the image.
- `exporting to image` -- Docker saves the final image.

### Step 4: Run the Container

```bash
docker run image-demo
```

You should see output like:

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

### Step 5: Build with a Version Tag

```bash
docker build -t image-demo:v2 .
```

Now you have two tags:
- `image-demo:latest` (from the first build, Docker adds `:latest` automatically)
- `image-demo:v2` (explicitly tagged)

---

## 5. Image Tags and Versions

### What is `:latest`?

When you build or pull an image without specifying a tag:

```bash
docker build -t image-demo .     # Same as image-demo:latest
docker pull python                # Same as python:latest
```

Docker automatically uses `:latest`. But **`latest` does NOT mean "newest"**. It is just a default tag name. It is whatever was last built or pushed without a specific tag.

### How to Tag an Image

You can add a new tag to an existing image:

```bash
docker tag image-demo:latest image-demo:v1
```

This does NOT create a copy. Both tags point to the same image (same IMAGE ID).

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

---

## 6. .dockerignore Explained

### Why It Matters

When you run `docker build .`, Docker sends every file in your folder to the Docker engine. This is called the **build context**.

Without a `.dockerignore`:
- Your `.git` folder (could be 100+ MB) gets sent
- Your `.env` file with secrets gets sent
- Your `__pycache__` junk gets sent
- Your `node_modules` (if any) gets sent

This makes builds **slower** and images **bigger**.

### Our .dockerignore File

```
__pycache__       # Python cache files (not needed)
*.pyc             # Compiled Python files (not needed)
.git              # Git history (can be huge)
.env              # Secret environment variables (NEVER include!)
README.md         # Documentation (container does not need it)
Dockerfile*       # The recipe is not an ingredient
```

### How to See the Difference

Try this experiment:

1. Build with `.dockerignore` present:
   ```bash
   docker build -t demo:with-ignore .
   ```

2. Temporarily rename `.dockerignore` and rebuild:
   ```bash
   mv .dockerignore .dockerignore.bak
   docker build -t demo:without-ignore .
   mv .dockerignore.bak .dockerignore
   ```

3. Compare sizes:
   ```bash
   docker images | grep demo
   ```

You will see the image without `.dockerignore` is slightly larger because it includes the Dockerfile, README, and other junk files.

---

## 7. Inspecting Images

Docker gives you several commands to look inside images.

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

**Tip:** Use `--no-trunc` to see the full commands:

```bash
docker history --no-trunc image-demo
```

### `docker inspect` -- Detailed Metadata

```bash
docker inspect image-demo
```

This dumps a huge JSON blob with everything about the image:
- Labels
- Environment variables
- Exposed ports
- The CMD command
- Layer hashes
- Creation date

**Tip:** Use `--format` to extract specific info:

```bash
# Get the CMD
docker inspect --format='{{.Config.Cmd}}' image-demo

# Get all labels
docker inspect --format='{{json .Config.Labels}}' image-demo
```

### Compare Image Sizes

This is a very useful exercise. Let's see how the base image choice affects size:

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
docker images | grep python
```

That is a **20x size difference** between the full image and Alpine. For a simple script like ours, Alpine works perfectly.

---

## 8. Push to Docker Hub

Docker Hub is like GitHub, but for Docker images. Let's push our image there.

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

### Step 5: Verify on Docker Hub

1. Go to [https://hub.docker.com](https://hub.docker.com)
2. Log in
3. Click on your profile -> "My Repositories"
4. You should see `yourusername/image-demo` listed there

### Step 6: Anyone Can Now Pull Your Image

```bash
docker pull yourusername/image-demo:v1
```

Anyone in the world can run this command to download and use your image.

---

## 9. Optimized Dockerfile

We included a second Dockerfile called `Dockerfile.optimized`. Let's compare the two.

### Regular Dockerfile

```dockerfile
FROM python:3.11-slim       # 150 MB base
WORKDIR /app
COPY . .                    # Copies everything at once
CMD ["python", "app.py"]
```

### Optimized Dockerfile

```dockerfile
FROM python:3.11-alpine     # 50 MB base (3x smaller!)
WORKDIR /app
COPY config.txt .           # Rarely changes -> cached
COPY app.py .               # Changes often -> last
CMD ["python", "app.py"]
```

### What Changed and Why

| Change | Why |
|--------|-----|
| `python:3.11-slim` -> `python:3.11-alpine` | Alpine is ~100 MB smaller |
| `COPY . .` -> individual `COPY` commands | Better layer caching. If only `app.py` changes, the `config.txt` layer is reused from cache |

### Build and Compare

```bash
# Build the regular version
docker build -t demo:regular .

# Build the optimized version
docker build -t demo:optimized -f Dockerfile.optimized .

# Compare sizes
docker images | grep demo
```

Expected output:

```
REPOSITORY   TAG          IMAGE ID       SIZE
demo         regular      a1b2c3d4e5f6   155MB
demo         optimized    f6g7h8i9j0k1   55MB
```

That is roughly a **100 MB difference** just from changing the base image. In production, this means faster deployments, less bandwidth, and less storage.

### When NOT to Use Alpine

Alpine uses `musl libc` instead of `glibc`. Some Python packages that rely on C extensions (like `numpy`, `pandas`, `scipy`) may not install easily on Alpine. For data science or machine learning projects, stick with `slim`. For simple apps, Alpine is great.

---

## 10. Practice Exercises

Try these on your own. They will help you remember what you learned.

### Exercise 1: Build and Run

Build the image and run the container. Make sure you see the correct output from `app.py`.

```bash
docker build -t image-demo .
docker run image-demo
```

### Exercise 2: Check the Image Size

List all images and find the size of `image-demo`.

```bash
docker images
```

Write down: How big is it? ______ MB

### Exercise 3: View the Layers

Look at the layers of your image. Find which layer is the biggest.

```bash
docker history image-demo
```

Question: Which layer adds the most size? Why?

### Exercise 4: Modify and Rebuild

1. Open `app.py` and change the greeting to "Hello from version 2!"
2. Rebuild with a new tag:
   ```bash
   docker build -t image-demo:v2 .
   ```
3. Run both versions:
   ```bash
   docker run image-demo:latest
   docker run image-demo:v2
   ```
4. Do they show different messages?

### Exercise 5: Build the Optimized Version

Build using the optimized Dockerfile and compare sizes:

```bash
docker build -t demo:optimized -f Dockerfile.optimized .
docker images | grep demo
```

Question: How much smaller is the optimized version?

### Exercise 6: Push to Docker Hub

1. Create a Docker Hub account (if you do not have one)
2. Log in: `docker login`
3. Tag your image: `docker tag image-demo yourusername/image-demo:v1`
4. Push it: `docker push yourusername/image-demo:v1`
5. Check it on [https://hub.docker.com](https://hub.docker.com)

### Exercise 7: Test .dockerignore

1. Rename `.dockerignore` to `.dockerignore.bak`
2. Build: `docker build -t demo:no-ignore .`
3. Rename back: `mv .dockerignore.bak .dockerignore`
4. Build: `docker build -t demo:with-ignore .`
5. Compare: `docker images | grep demo`

### Exercise 8: Inspect the Image

Run these commands and look at the output:

```bash
docker inspect image-demo
docker inspect --format='{{.Config.Cmd}}' image-demo
docker inspect --format='{{json .Config.Labels}}' image-demo
```

Question: Can you find the labels we set in the Dockerfile?

---

## 11. Common Errors and Fixes

### Error: "COPY failed: file not found"

```
COPY failed: file not found in build context
```

**Cause:** The file you are trying to COPY does not exist in your project folder, or it is listed in `.dockerignore`.

**Fix:**
- Make sure the file exists: `ls -la`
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
- Run `du -sh *` to find what is taking up space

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

**Fix:** Make sure Docker Desktop is set to use **Linux containers** (right-click the Docker icon in your system tray -> "Switch to Linux containers").

### Error: "Cannot connect to the Docker daemon"

```
Cannot connect to the Docker daemon at unix:///var/run/docker.sock
```

**Cause:** Docker is not running.

**Fix:** Start Docker Desktop (on Windows/Mac) or run `sudo systemctl start docker` (on Linux).

---

## What is Next?

In **Part 5**, we will Dockerize a **Flask web application** -- a real Python web server with routes, HTML templates, and `requirements.txt`. You will learn how to install Python packages inside a Docker image using `RUN pip install`.

---

**Happy learning! Take your time with the exercises before moving on.**
