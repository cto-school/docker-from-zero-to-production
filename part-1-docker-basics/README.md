# Part 1: Docker Basics

> **Goal:** Understand what Docker is, install it, and run your first container.

---

## Table of Contents

1. [What is Docker?](#1-what-is-docker)
2. [Why Use Docker?](#2-why-use-docker)
3. [Docker vs Virtual Machine](#3-docker-vs-virtual-machine)
4. [Key Terms](#4-key-terms)
5. [Install Docker](#5-install-docker)
6. [Verify & First Container](#6-verify--first-container)
7. [Practice](#7-practice)
8. [Quick Reference](#8-quick-reference)

> Something broke? See [TROUBLESHOOTING.md](./TROUBLESHOOTING.md) — covers 19 common errors with fixes.

---

## 1. What is Docker?

Imagine you cook a meal and want your friend to taste **exactly** the same food. You pack everything — rice, curry, spoon, plate — into a **lunchbox**. Your friend opens it and eats the same meal. No missing items.

**Docker is that lunchbox — but for software.**

Your app needs Python, libraries, configs, environment variables. Docker packs **all of it** into one box called a **container**. Give that container to anyone — it runs the same everywhere.

### The Problem Docker Solves

```
Developer:  "The app works perfectly on my laptop!"
Tester:     "It's crashing on mine."
Developer:  "But... it works on MY machine..."
```

**Why?** Different machines have different Python versions, different libraries, different OS. Docker fixes this — the container carries everything it needs.

```
Without Docker:                          With Docker:
  Install Python      ← might fail        docker run my-app  ← done
  Install packages    ← version clash
  Set env variables   ← forgot one
  Run app             ← crashes
```

---

## 2. Why Use Docker?

| Benefit | Example |
|---|---|
| **Same everywhere** | Works on your Windows, teammate's Mac, Linux server — identically |
| **No dependency hell** | Project A needs Python 3.8, Project B needs 3.11 — no conflict |
| **Setup in seconds** | New team member runs `docker compose up` instead of a 2-page setup guide |
| **Easy to share** | Give your professor a Dockerfile — one command runs your ML model |
| **Industry standard** | Google, Amazon, Netflix, Uber — all use Docker |

---

## 3. Docker vs Virtual Machine

| Feature | Docker Container | Virtual Machine |
|---|---|---|
| Startup time | Seconds | Minutes |
| Size | MBs | GBs |
| Performance | Near-native | Slower (overhead) |
| OS | Shares host kernel | Full guest OS |
| RAM usage | Low | High |

**Simple analogy:**
- **VM** = Renting an entire apartment just to eat lunch
- **Docker** = Sitting at a food court table — you get exactly what you need

---

## 4. Key Terms

| Term | What It Means |
|---|---|
| **Image** | Blueprint for a container (like a recipe) |
| **Container** | A running instance of an image (the cooked dish) |
| **Dockerfile** | Instructions to build an image (the recipe on paper) |
| **Docker Hub** | Online library of images (like GitHub but for Docker) |
| **Docker Engine** | Software that runs containers on your machine |
| **Docker Desktop** | GUI app for Windows/Mac that includes Docker Engine |

```
Dockerfile  →  build  →  Image  →  run  →  Container
```

---

## 5. Install Docker

### Pre-Checks (Windows — do this FIRST)

Before installing, check these 3 things. **Skipping this = hours of debugging later.**

| Check | How | What You Need |
|---|---|---|
| Windows version | Run `winver` in PowerShell | Windows 10 Build 19041+ or Windows 11 |
| RAM | Task Manager → Performance | At least 4 GB |
| Virtualization | Task Manager → Performance → CPU → bottom-right | Must say **"Enabled"** |

> If Virtualization says "Disabled" → you must enable it in BIOS. See [TROUBLESHOOTING.md → Error 4](./TROUBLESHOOTING.md#error-4-virtualization-not-enabled-windows) for step-by-step instructions.

---

### Windows Installation

#### Step 1: Install WSL2

Open **PowerShell as Administrator** (right-click → Run as administrator) and run:

```powershell
wsl --install
```

**Restart your computer.** After restart, a terminal opens — create a Linux username and password (remember them).

**Verify:**
```powershell
wsl --list --verbose
```
VERSION column must say **2**. If it says 1: `wsl --set-default-version 2`

#### Step 2: Install Docker Desktop

1. Download from: **https://docs.docker.com/desktop/setup/install/windows-install/**
2. Run the installer → check **"Use WSL 2 instead of Hyper-V"** → OK
3. **Restart** if prompted

#### Step 3: Start Docker Desktop

1. Open **Docker Desktop** from Start menu
2. Accept terms, skip tutorial
3. Wait for green **"Engine running"** indicator (bottom-left)

> **IMPORTANT:** Docker Desktop must be running every time you use `docker` commands. It runs in the background (system tray) — you don't need to keep the window open. But it must be started.

---

### Mac Installation

1. Check your chip: Apple logo → About This Mac → **Chip** (Apple Silicon or Intel)
2. Download from: **https://docs.docker.com/desktop/setup/install/mac-install/** (pick the correct version!)
3. Open `.dmg` → drag Docker to Applications → open Docker
4. Grant permissions → wait for whale icon to stop animating

---

### Linux Installation (Ubuntu)

```bash
# Remove old versions
sudo apt-get remove -y docker docker-engine docker.io containerd runc 2>/dev/null

# Install
sudo apt-get update
sudo apt-get install -y ca-certificates curl gnupg
sudo install -m 0755 -d /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/ubuntu/gpg | sudo gpg --dearmor -o /etc/apt/keyrings/docker.gpg
sudo chmod a+r /etc/apt/keyrings/docker.gpg

echo \
  "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/ubuntu \
  $(. /etc/os-release && echo "$VERSION_CODENAME") stable" | \
  sudo tee /etc/apt/sources.list.d/docker.list > /dev/null

sudo apt-get update
sudo apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin

# Allow running without sudo
sudo usermod -aG docker $USER
newgrp docker
```

Full guide: https://docs.docker.com/engine/install/

---

## 6. Verify & First Container

Open a terminal (PowerShell on Windows) and run these 3 commands:

### Step 1: Check Docker is installed

```bash
docker --version
```

```
Docker version 29.2.0, build 0b9d198     ← GOOD (version number may differ)
```

If you see `'docker' is not recognized` → see [TROUBLESHOOTING.md](./TROUBLESHOOTING.md#error-1-docker-is-not-recognized-windows)

---

### Step 2: Run your first container

> **Before running:** Make sure **Docker Desktop is open and running** (green "Engine running" at bottom-left). If it's not running, every docker command will fail with a `npipe` error. Start it from the Start menu and wait for the green indicator.

```bash
docker run hello-world
```

You should see:

```
Hello from Docker!
This message shows that your installation appears to be working correctly.
```

**What just happened:**
1. Docker looked for the `hello-world` image on your machine — didn't find it
2. Downloaded it from Docker Hub (internet)
3. Created a container from that image
4. Container printed the message and exited

If you see an error → see [TROUBLESHOOTING.md](./TROUBLESHOOTING.md)

---

### Step 3: Check your containers

```bash
docker ps -a
```

```
CONTAINER ID   IMAGE         COMMAND    CREATED          STATUS                     NAMES
a1b2c3d4e5f6   hello-world   "/hello"   30 seconds ago   Exited (0) 29 seconds ago  happy_newton
```

- `Exited (0)` = finished successfully (0 means no errors)
- The container name (`happy_newton`) is randomly generated — yours will be different

**All 3 steps passed? Docker is working. You're ready!**

---

## 7. Practice

### Task 1: Run Ubuntu inside Docker

```bash
docker run -it ubuntu bash
```

- `-it` = interactive terminal (so you can type inside)
- `ubuntu` = the image to use
- `bash` = run the bash shell

You'll see a prompt like `root@a1b2c3d4:/#` — you're inside Ubuntu! Try:

```bash
whoami                  # → root
cat /etc/os-release     # → shows Ubuntu version
echo "I'm in Docker!"  # → prints the message
exit                    # → back to your normal terminal
```

You just ran a full Linux system inside your Windows/Mac in seconds.

---

### Task 2: Explore Docker Desktop

1. Open Docker Desktop
2. **Containers** tab → see your hello-world and ubuntu containers
3. **Images** tab → see the downloaded images
4. Click a container → read its **Logs**

---

### Task 3: Clean up

```bash
docker ps -a              # see all containers
docker rm <container_id>  # remove a stopped container
docker images             # see all images
docker rmi hello-world    # remove an image
```

---

## 8. Quick Reference

```
docker --version              Check Docker version
docker run hello-world        Run your first container
docker run -it ubuntu bash    Run Ubuntu interactively
docker ps                     List running containers
docker ps -a                  List ALL containers (including stopped)
docker images                 List downloaded images
docker rm <id>                Remove a stopped container
docker rmi <image>            Remove an image
docker info                   Show Docker system info
```

```
Key Concept:
Dockerfile → (build) → Image → (run) → Container
```

---

## What's Next?

**Part 2** → Write your first Dockerfile, build a custom image, run a Python app in a container.

---

*Something not working? See [TROUBLESHOOTING.md](./TROUBLESHOOTING.md) for 19 common errors with step-by-step fixes.*

*Part of the [Docker from Zero to Production](../README.md) learning series.*
