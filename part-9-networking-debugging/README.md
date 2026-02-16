# Part 9: Docker Networking & Debugging

In this part, we learn how Docker containers talk to each other (networking) and how to figure out what's going wrong when things break (debugging). These are two of the most important skills for anyone using Docker in real projects.

---

## What We're Learning

Docker containers are isolated by default. They run in their own little world. But most real applications need multiple containers that work together -- a web server talks to a database, a frontend talks to a backend API, and so on.

**Docker networking** is how we connect these containers. And **debugging** is how we figure out what went wrong when a container is not working.

By the end of this part, you will be able to:
- Understand the different Docker network types
- Create custom networks to control which containers can talk to each other
- Use DNS to let containers find each other by name
- Debug containers that are misbehaving
- Read logs, inspect containers, and troubleshoot connectivity issues

---

## Project Structure

```
part-9-networking-debugging/
├── app.py               # Flask app showing network info
├── requirements.txt     # Python dependencies
├── templates/
│   └── index.html       # Network dashboard (terminal theme)
├── Dockerfile           # Build instructions (includes network tools)
├── docker-compose.yml   # 3 services, 2 networks (isolation demo)
├── .dockerignore        # Files to exclude from the image
└── README.md            # You are here
```

---

## Docker Network Types

Docker has four network types. Think of them like different ways to set up phone lines between rooms.

### 1. Bridge (Default)

**Analogy:** A private room with an intercom system. Containers in the room can call each other. People outside the room can only reach containers if you explicitly set up a connection (port mapping).

```
┌─────────────── Bridge Network ────────────────┐
│                                                │
│   [Container A]  <──────>  [Container B]       │
│        │                        │              │
│    172.17.0.2               172.17.0.3         │
│                                                │
└──────────────────────┬─────────────────────────┘
                       │
                  port mapping
                    -p 8080:80
                       │
                  [Your Computer]
```

This is the most common network type. When you run `docker run` without specifying a network, the container goes on the default bridge.

### 2. Host

**Analogy:** No room at all -- the container sits directly on your desk. It shares your computer's network. No port mapping needed because the container IS on your network.

```bash
# No -p flag needed! The container uses your ports directly.
docker run --network host nginx
# Nginx is now on YOUR port 80, not a container's port 80
```

**When to use:** When you need maximum network performance and do not care about isolation. Common for monitoring tools.

**Note:** Host networking works differently on Mac and Windows (Docker Desktop uses a VM, so "host" means the VM's network, not your actual computer).

### 3. None

**Analogy:** A soundproof room with no doors. The container has no network access at all. It cannot talk to the internet, other containers, or even your computer.

```bash
docker run --network none alpine ping google.com
# FAILS - no network available
```

**When to use:** When running untrusted code or processing sensitive data that should never touch the network.

### 4. Overlay

**Analogy:** An intercom system that works across multiple buildings. It connects containers running on different physical machines (Docker Swarm or Kubernetes).

**When to use:** Multi-host setups. We will not use this in this tutorial, but it is good to know it exists.

### Comparison Table

| Network Type | Containers Talk to Each Other? | Internet Access? | Port Mapping Needed? | When to Use |
|---|---|---|---|---|
| **bridge** | Yes (same network) | Yes | Yes (`-p`) | Most applications (default) |
| **host** | N/A (uses host network) | Yes | No | High-performance, monitoring |
| **none** | No | No | No | Security-sensitive workloads |
| **overlay** | Yes (across machines) | Yes | Depends | Docker Swarm / multi-host |

---

## Default Bridge vs Custom Bridge

This is one of the most important things to understand. Docker has two kinds of bridge networks, and they behave very differently.

### Default Bridge (named `bridge`)

Every Docker installation comes with a network called `bridge`. When you run a container without specifying a network, it goes here.

**The problem:** Containers on the default bridge can only find each other by IP address. They CANNOT use names.

```bash
# Start two containers on the default bridge
docker run -d --name box1 alpine sleep 3600
docker run -d --name box2 alpine sleep 3600

# Get inside box1 and try to ping box2 by name
docker exec -it box1 ping box2
# FAILS! "ping: bad address 'box2'"

# But pinging by IP works (find IP with docker inspect)
docker inspect box2 --format '{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}'
# Output: 172.17.0.3

docker exec -it box1 ping 172.17.0.3
# WORKS! But who wants to remember IP addresses?
```

### Custom Bridge (you create it)

When you create your own bridge network, Docker adds a built-in DNS server. Containers can find each other by name.

```bash
# Create a custom network
docker network create mynetwork

# Start two containers on our custom network
docker run -d --name box1 --network mynetwork alpine sleep 3600
docker run -d --name box2 --network mynetwork alpine sleep 3600

# Now try pinging by name
docker exec -it box1 ping box2
# WORKS! "64 bytes from 172.19.0.3: seq=0 ttl=64 time=0.123 ms"
```

### Why This Matters for Docker Compose

When you run `docker compose up`, Compose automatically creates a **custom bridge network** for all the services in that file. That is why your services can find each other by name (e.g., `app2` or `db`) in Docker Compose -- it just works.

```
┌────────── Default Bridge ──────────┐    ┌────── Custom Bridge ─────────┐
│                                     │    │                              │
│  [box1]         [box2]              │    │  [box1]  <--DNS-->  [box2]   │
│  172.17.0.2     172.17.0.3          │    │  "box1"            "box2"   │
│                                     │    │                              │
│  No DNS! Must use IP addresses.     │    │  DNS works! Use names.      │
│  ping box2 -> FAILS                 │    │  ping box2 -> WORKS         │
│  ping 172.17.0.3 -> works           │    │                              │
└─────────────────────────────────────┘    └──────────────────────────────┘
```

**Rule of thumb:** Always use custom bridge networks. Never rely on the default bridge in real projects.

### Cleanup

```bash
# Stop and remove the test containers
docker stop box1 box2
docker rm box1 box2

# Remove the custom network
docker network rm mynetwork
```

---

## Network Commands Reference

Here are all the Docker network commands you need to know.

### List all networks

```bash
docker network ls
```

Output looks like:
```
NETWORK ID     NAME      DRIVER    SCOPE
a1b2c3d4e5f6   bridge    bridge    local    # <-- default bridge
b2c3d4e5f6a1   host      host      local    # <-- host network
c3d4e5f6a1b2   none      null      local    # <-- no network
```

### Create a custom network

```bash
docker network create mynetwork
```

This creates a custom bridge network with DNS support. You can also specify the driver:

```bash
docker network create --driver bridge mynetwork
```

### Inspect a network (see details)

```bash
docker network inspect mynetwork
```

This shows everything: subnet, gateway, and which containers are connected. Very useful for debugging.

### Connect a running container to a network

```bash
# Container is already running. Add it to another network.
docker network connect mynetwork my-container
```

The container now has access to BOTH its original network AND the new one. A container can be on multiple networks at the same time.

### Disconnect a container from a network

```bash
docker network disconnect mynetwork my-container
```

### Remove a network

```bash
docker network rm mynetwork
```

You can only remove a network if no containers are connected to it.

### Remove all unused networks

```bash
docker network prune
```

This deletes every custom network that has zero containers connected. The default `bridge`, `host`, and `none` networks are never removed.

---

## Our Network Isolation Demo

The `docker-compose.yml` in this folder sets up three services on two networks to show how network isolation works.

### The Setup

```
  frontend network              backend network
 +------------------+        +------------------+
 |                  |        |                  |
 |  app1 --------  app2  --------  app3        |
 |  (port 5001)    |  (port 5002)  |  (port 5003)  |
 |                  |        |                  |
 +------------------+        +------------------+

 app1 is ONLY on frontend  -->  can reach app2, CANNOT reach app3
 app2 is on BOTH networks  -->  can reach app1 AND app3
 app3 is ONLY on backend   -->  can reach app2, CANNOT reach app1
```

In a real application:
- **app1** = web frontend (only talks to the API)
- **app2** = API / middleware (talks to both frontend and database)
- **app3** = database (only the API can reach it, not the frontend)

This is a common security pattern. The database is never directly accessible from the frontend.

### Step-by-Step: Run the Demo

**Step 1:** Build and start all three services

```bash
cd part-9-networking-debugging
docker compose up -d --build
```

**Step 2:** Visit each service in your browser

| URL | Service | Networks |
|-----|---------|----------|
| [http://localhost:5001](http://localhost:5001) | app1 | frontend only |
| [http://localhost:5002](http://localhost:5002) | app2 | frontend + backend |
| [http://localhost:5003](http://localhost:5003) | app3 | backend only |

Each dashboard shows its container's hostname and IP address.

**Step 3:** Test connectivity from app1

```bash
# Get inside app1
docker exec -it app1 sh

# Try to ping app2 (should WORK - same network)
ping -c 2 app2
# PING app2 (172.20.0.3): 56 data bytes
# 64 bytes from 172.20.0.3: seq=0 ttl=64 time=0.123 ms

# Try to ping app3 (should FAIL - different network)
ping -c 2 app3
# ping: bad address 'app3'

# Exit the container
exit
```

**Step 4:** Test connectivity from app2 (the bridge)

```bash
# Get inside app2
docker exec -it app2 sh

# Ping app1 (should WORK - shares frontend network)
ping -c 2 app1

# Ping app3 (should WORK - shares backend network)
ping -c 2 app3

# app2 can reach BOTH because it's on both networks!
exit
```

**Step 5:** Test using the web dashboard

- Visit [http://localhost:5001/ping/app2](http://localhost:5001/ping/app2) -- should show "reachable: true"
- Visit [http://localhost:5001/ping/app3](http://localhost:5001/ping/app3) -- should show "reachable: false"
- Visit [http://localhost:5002/ping/app1](http://localhost:5002/ping/app1) -- should show "reachable: true"
- Visit [http://localhost:5002/ping/app3](http://localhost:5002/ping/app3) -- should show "reachable: true"

**Step 6:** Inspect the networks

```bash
# See all networks (you'll find the two custom ones)
docker network ls

# Inspect the frontend network
docker network inspect part-9-networking-debugging_frontend

# Inspect the backend network
docker network inspect part-9-networking-debugging_backend
```

**Step 7:** Clean up

```bash
docker compose down
```

---

## Debugging Containers - The Complete Guide

When something goes wrong with a container, here is your debugging toolkit. Go through these steps in order.

### 1. Check if the container is running

```bash
docker ps
```

This shows only running containers. If your container is not listed, it might have crashed:

```bash
docker ps -a
```

The `-a` flag shows ALL containers, including stopped ones. Look at the STATUS column:
- `Up 5 minutes` = running fine
- `Exited (0)` = stopped normally (exit code 0 = success)
- `Exited (1)` = crashed with an error (exit code 1 = general error)
- `Exited (137)` = killed (out of memory or `docker kill`)

### 2. Read the logs

This is usually the fastest way to find out what went wrong.

```bash
# See all logs from a container
docker logs my-container

# Follow logs in real-time (like tail -f)
docker logs -f my-container

# Show only logs from the last 5 minutes
docker logs --since 5m my-container

# Show only the last 50 lines
docker logs --tail 50 my-container

# Show timestamps on each line
docker logs -t my-container

# Combine: last 20 lines with timestamps
docker logs --tail 20 -t my-container
```

### 3. Get inside the container

If the container is running, you can open a shell inside it:

```bash
# Open a shell (sh for slim/alpine images, bash for full images)
docker exec -it my-container sh

# Or if bash is available:
docker exec -it my-container bash
```

Once inside, you can look around:
```bash
ls                      # See files
cat /etc/hosts          # See DNS entries
env                     # See environment variables
ps aux                  # See running processes
whoami                  # See which user you are
```

### 4. Check processes inside the container

Without getting inside:

```bash
docker top my-container
```

Shows all processes running in the container. If you expect a process to be running and it is not listed, that is your problem.

### 5. Monitor resource usage

```bash
docker stats
```

This shows a live view of CPU, memory, network, and disk I/O for all running containers. Press `Ctrl+C` to exit.

```
CONTAINER ID   NAME   CPU %   MEM USAGE / LIMIT     MEM %   NET I/O
a1b2c3d4e5f6   app1   0.15%   24.5MiB / 7.766GiB    0.31%   1.5kB / 0B
b2c3d4e5f6a1   app2   0.10%   22.1MiB / 7.766GiB    0.28%   1.2kB / 0B
```

For a one-time snapshot (no live updates):

```bash
docker stats --no-stream
```

### 6. Inspect everything about a container

```bash
docker inspect my-container
```

This outputs a giant JSON blob with every detail about the container. To find specific info:

```bash
# Find the container's IP address
docker inspect my-container --format '{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}'

# Find the container's MAC address
docker inspect my-container --format '{{range .NetworkSettings.Networks}}{{.MacAddress}}{{end}}'

# Find environment variables
docker inspect my-container --format '{{.Config.Env}}'

# Find mounted volumes
docker inspect my-container --format '{{.Mounts}}'

# Find the container's restart count
docker inspect my-container --format '{{.RestartCount}}'
```

### 7. Copy files out of a container

Sometimes you need to grab a log file or config file from inside a container:

```bash
# Copy a file FROM the container TO your computer
docker cp my-container:/app/logs/error.log ./error.log

# Copy a file FROM your computer TO the container
docker cp ./fix.py my-container:/app/fix.py

# Copy an entire directory
docker cp my-container:/app/data ./local-data
```

### 8. Check Docker events

See what Docker has been doing (containers starting, stopping, dying):

```bash
# Watch events in real-time
docker events

# See events from the last hour
docker events --since 1h

# Filter events for a specific container
docker events --filter container=my-container
```

### 9. Check disk usage

```bash
docker system df
```

Shows how much disk space is used by images, containers, volumes, and build cache. If your machine is running out of disk, this tells you where the space went.

```
TYPE            TOTAL   ACTIVE  SIZE      RECLAIMABLE
Images          15      3       4.2GB     3.1GB (73%)
Containers      5       3       120MB     50MB (41%)
Local Volumes   8       2       500MB     350MB (70%)
Build Cache     20      0       1.5GB     1.5GB (100%)
```

---

## Common Debugging Scenarios

These are real problems you will encounter. Here is how to solve each one.

### Scenario 1: Container keeps restarting

**Symptoms:** `docker ps` shows the container going Up/Down repeatedly, or status says `Restarting`.

**Debug steps:**
```bash
# Check the exit code
docker inspect my-container --format '{{.State.ExitCode}}'

# Read the logs to see the error
docker logs my-container

# Common exit codes:
#   0   = Normal exit (app finished its job)
#   1   = Application error (bug in code, missing file, etc.)
#   137 = Killed (out of memory, or someone ran docker kill)
#   139 = Segmentation fault (bug in C code or native extension)
```

**Common causes:**
- Missing environment variable that the app requires
- Database not ready yet (app starts before DB is ready)
- File not found (missing config file, wrong path)
- Syntax error in the code

### Scenario 2: Container cannot connect to database

**Symptoms:** Logs say "Connection refused" or "Could not connect to host."

**Debug steps:**
```bash
# Step 1: Are both containers on the same network?
docker network inspect mynetwork

# Step 2: Can the app container resolve the database hostname?
docker exec -it app ping db
# If "bad address 'db'" -> they are on different networks

# Step 3: Is the database actually running and accepting connections?
docker exec -it app wget -qO- http://db:5432
# Or try connecting with a database client
```

**Common causes:**
- Containers on different networks (check `docker-compose.yml`)
- Using `localhost` instead of the service name (inside Docker, `localhost` means THIS container, not the host machine)
- Database not ready yet (use `depends_on` with health checks)

### Scenario 3: "Connection refused" errors

**Symptoms:** Your browser says "Connection refused" or `curl` fails.

**Debug steps:**
```bash
# Step 1: Is the container running?
docker ps

# Step 2: Is the port mapped correctly?
docker port my-container
# Output: 5000/tcp -> 0.0.0.0:5001

# Step 3: Is the app listening on 0.0.0.0 (not 127.0.0.1)?
docker logs my-container
# Look for: "Running on http://0.0.0.0:5000" (good)
#       NOT: "Running on http://127.0.0.1:5000" (bad!)
```

**Common causes:**
- App listens on `127.0.0.1` instead of `0.0.0.0`
- Port mapping is wrong (`-p HOST:CONTAINER` -- order matters)
- The app hasn't started yet (still loading)
- Another program is using the host port

### Scenario 4: Container runs out of memory

**Symptoms:** Container suddenly stops. Exit code 137.

**Debug steps:**
```bash
# Check memory usage
docker stats --no-stream

# Check if it was killed for using too much memory
docker inspect my-container --format '{{.State.OOMKilled}}'
# Output: true = yes, it was killed for using too much memory

# Set a memory limit to prevent it from taking down the whole machine
docker run -m 256m my-image
```

### Scenario 5: Works locally but not in Docker

**Symptoms:** App runs fine with `python app.py` on your machine but fails in Docker.

**Debug checklist:**
```bash
# 1. Is host set to 0.0.0.0?
#    app.run(host="0.0.0.0")    <- correct
#    app.run()                   <- wrong (defaults to 127.0.0.1)

# 2. Is the port EXPOSEd and mapped?
#    Dockerfile: EXPOSE 5000
#    Run: docker run -p 5000:5000

# 3. Are environment variables set?
docker exec -it my-container env

# 4. Are all files actually in the container?
docker exec -it my-container ls -la /app

# 5. Check if .dockerignore is excluding needed files
cat .dockerignore
```

---

## Useful Debug Commands Inside a Container

Once you are inside a container (`docker exec -it my-container sh`), these commands help you debug.

### Basic info

```bash
# See this container's hostname (usually the container ID)
hostname

# See DNS entries Docker has set up
cat /etc/hosts

# See all environment variables
env

# See which user the process runs as
whoami

# See the current working directory
pwd
```

### Network debugging

```bash
# Test if another container is reachable
ping -c 3 app2

# Resolve a hostname to IP
nslookup app2

# Test an HTTP endpoint (when curl is not installed)
wget -qO- http://app2:5000/health

# Test an HTTP endpoint (when curl IS installed)
curl http://app2:5000/health

# See network interfaces and IPs
ifconfig
# or (newer systems):
ip addr

# See open connections
netstat -tlnp
```

### Install debugging tools

The slim Python image does not come with networking tools. If you need them:

```bash
# Debian/Ubuntu-based images (like python:3.11-slim):
apt-get update && apt-get install -y curl iputils-ping dnsutils net-tools

# Alpine-based images (like python:3.11-alpine):
apk add --no-cache curl bind-tools
```

**Note:** Our Dockerfile for this part already installs these tools so you do not need to install them manually.

---

## Port Mapping Deep Dive

Port mapping is how traffic from your computer reaches a container. Let's look at all the options.

### Standard mapping: `-p 8080:80`

```
Your Computer                    Docker Container
┌──────────┐                    ┌──────────┐
│          │    -p 8080:80      │          │
│  :8080   │ ───────────────>   │  :80     │
│          │                    │  (nginx) │
└──────────┘                    └──────────┘

You visit localhost:8080 --> Docker forwards to container's port 80
```

The format is `-p HOST_PORT:CONTAINER_PORT`. The left side is YOUR computer, the right side is INSIDE the container.

### Bind to localhost only: `-p 127.0.0.1:8080:80`

```bash
docker run -p 127.0.0.1:8080:80 nginx
```

This means ONLY your computer can reach the container. Other machines on your network cannot. Useful for development when you do not want to expose services to the network.

```
Your Computer     Other Computers
┌──────────┐      ┌──────────┐
│ :8080    │      │ :8080    │
│ WORKS    │      │ BLOCKED  │
└──────────┘      └──────────┘
```

### Random host port: `-p 80`

```bash
docker run -p 80 nginx
```

Docker picks a random available port on the host and maps it to port 80 in the container. Find out which port it picked:

```bash
docker port my-container
# Output: 80/tcp -> 0.0.0.0:32768
```

### Publish all exposed ports: `-P`

```bash
docker run -P nginx
```

Maps ALL ports listed in `EXPOSE` to random host ports. Useful for quick testing.

### See all port mappings

```bash
docker port my-container
```

Shows every port mapping for the container:
```
5000/tcp -> 0.0.0.0:5001
```

---

## Practice Exercises

Try these exercises to reinforce what you learned. Do them in order.

### Exercise 1: Run the network isolation demo

Build and run the compose setup. Verify that app1 can reach app2 but NOT app3.

```bash
cd part-9-networking-debugging
docker compose up -d --build

# Test from app1
docker exec -it app1 ping -c 2 app2    # Should work
docker exec -it app1 ping -c 2 app3    # Should fail

# Test from app2
docker exec -it app2 ping -c 2 app1    # Should work
docker exec -it app2 ping -c 2 app3    # Should work

docker compose down
```

### Exercise 2: Create a custom network manually

Create a custom network, run two containers on it, and verify they can talk by name.

```bash
# Create the network
docker network create testnet

# Run two containers
docker run -d --name c1 --network testnet alpine sleep 3600
docker run -d --name c2 --network testnet alpine sleep 3600

# Test connectivity
docker exec -it c1 ping -c 2 c2

# Clean up
docker stop c1 c2 && docker rm c1 c2
docker network rm testnet
```

### Exercise 3: Find a container's IP address using inspect

Run a container and use `docker inspect` to find its IP address without getting inside the container.

```bash
docker run -d --name finder alpine sleep 3600
docker inspect finder --format '{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}'

# Clean up
docker stop finder && docker rm finder
```

### Exercise 4: Use docker logs with time filters

Run the compose setup, visit some pages to generate logs, then view only recent logs.

```bash
docker compose up -d --build

# Visit http://localhost:5001 in your browser a few times

# See logs from the last 2 minutes only
docker logs --since 2m app1

# Follow logs in real-time (press Ctrl+C to stop)
docker logs -f app1

docker compose down
```

### Exercise 5: Copy a file out of a container

Copy the `app.py` file from a running container to your local machine.

```bash
docker compose up -d --build

# Copy app.py from app1 to your current directory
docker cp app1:/app/app.py ./copied-app.py

# View the copied file
cat copied-app.py

# Clean up
rm copied-app.py
docker compose down
```

### Exercise 6: Monitor resource usage

Run the compose setup and watch how much CPU and memory each container uses.

```bash
docker compose up -d --build

# Watch live stats (press Ctrl+C to stop)
docker stats

# Or get a one-time snapshot
docker stats --no-stream

docker compose down
```

### Exercise 7: Debug a broken container

Run a container with a wrong command and use logs to find the error.

```bash
# This will fail because "nonexistent.py" doesn't exist
docker run --name broken python:3.11-slim python nonexistent.py

# Check the status (it should show Exited)
docker ps -a --filter name=broken

# Read the logs to see the error
docker logs broken
# Output: "can't open file '/nonexistent.py': [Errno 2] No such file or directory"

# Clean up
docker rm broken
```

### Exercise 8: Connect a running container to a new network

Start a container on one network, then add it to a second network while it is running.

```bash
# Create two networks
docker network create net-a
docker network create net-b

# Start a container on net-a only
docker run -d --name multi --network net-a alpine sleep 3600

# Start a container on net-b only
docker run -d --name target --network net-b alpine sleep 3600

# Try to ping target from multi (should FAIL -- different networks)
docker exec -it multi ping -c 2 target
# Output: ping: bad address 'target'

# Now connect multi to net-b as well
docker network connect net-b multi

# Try again (should WORK now!)
docker exec -it multi ping -c 2 target

# Clean up
docker stop multi target && docker rm multi target
docker network rm net-a net-b
```

### Exercise 9: Inspect network details

List all networks, then inspect one to see which containers are connected.

```bash
docker compose up -d --build

# List all networks
docker network ls

# Inspect the frontend network (find the name with docker network ls)
docker network inspect part-9-networking-debugging_frontend

# Look for the "Containers" section in the output.
# You should see app1 and app2 listed (but NOT app3).

docker compose down
```

### Exercise 10: Check disk usage

See how much disk space Docker is using on your machine.

```bash
docker system df

# For detailed breakdown:
docker system df -v
```

---

## Common Errors

### Error: "network not found"

```
Error response from daemon: network mynetwork not found
```

**Cause:** You are trying to connect to a network that does not exist.

**Fix:**
```bash
# List existing networks
docker network ls

# Create the network if it doesn't exist
docker network create mynetwork
```

### Error: "address already in use"

```
Error: listen tcp4 0.0.0.0:5000: bind: address already in use
```

**Cause:** Another container (or program) is already using that port on your host.

**Fix:**
```bash
# Find what's using port 5000
docker ps --filter "publish=5000"

# Stop the other container, or use a different port
docker run -p 5001:5000 my-image
```

On Mac, AirPlay Receiver sometimes uses port 5000. Go to System Settings > General > AirDrop & Handoff and turn off AirPlay Receiver.

### Error: DNS resolution failed inside container

```
ping: bad address 'myservice'
```

**Cause:** The containers are not on the same custom bridge network. Either they are on the default bridge (no DNS) or on different networks.

**Fix:**
```bash
# Check which network the container is on
docker inspect my-container --format '{{json .NetworkSettings.Networks}}' | python -m json.tool

# Make sure both containers are on the same custom network
docker network connect mynetwork my-container
```

### Error: "could not connect to server: Connection refused"

**Cause:** The target service is not running, not listening on the expected port, or is on a different network.

**Fix:**
```bash
# Step 1: Is the target container running?
docker ps

# Step 2: Are they on the same network?
docker network inspect mynetwork

# Step 3: Is the target listening on 0.0.0.0 (not 127.0.0.1)?
docker logs target-container
```

### Error: Container exits immediately with code 0

```bash
docker run -d alpine
docker ps   # Nothing listed!
docker ps -a  # Shows: Exited (0)
```

**Cause:** The container's main process finished. Alpine's default command is `/bin/sh`, which exits immediately when there is no terminal attached.

**Fix:** Give it a command that keeps running:
```bash
docker run -d alpine sleep 3600    # Stays alive for 1 hour
docker run -d alpine tail -f /dev/null   # Stays alive forever
```

Or for interactive use:
```bash
docker run -it alpine sh    # Opens a shell (stays alive because of -it)
```

---

## What You Learned

After completing this part, you should be able to check off these items:

- [ ] What the four Docker network types are (bridge, host, none, overlay)
- [ ] The difference between default bridge and custom bridge (DNS!)
- [ ] Why Docker Compose networking "just works" (custom bridge)
- [ ] How to create, inspect, connect, and remove networks
- [ ] How network isolation works (our 3-service demo)
- [ ] How to read container logs (`docker logs`, `-f`, `--since`)
- [ ] How to get inside a container (`docker exec -it`)
- [ ] How to inspect containers (`docker inspect` with format strings)
- [ ] How to monitor resources (`docker stats`)
- [ ] How to copy files in/out (`docker cp`)
- [ ] How port mapping works (`-p HOST:CONTAINER`)
- [ ] How to debug common Docker problems (restart loops, connection refused, DNS failures)
- [ ] Useful commands to run inside a container for debugging

---

---

## What's Next?

**Part 10** → Multi-stage Builds and Image Optimization — learn to make your Docker images drastically smaller, faster, and more secure for production. We build the same app three ways and compare.

[Go to Part 10: Multi-stage Builds & Optimization →](../part-10-multistage-optimization/)

---

*Part of the [Docker from Zero to Production](../README.md) learning series.*
