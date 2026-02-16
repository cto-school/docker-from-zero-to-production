# Part 2: Essential Docker Commands

> **Goal:** Learn the commands you'll use every day. Each command = explanation + hands-on. Type everything yourself.

**Before you start:** Make sure Docker Desktop is running (check the system tray for the whale icon). Then verify:

```bash
docker --version
```

If you get an error → go back to [Part 1](../part-1-docker-basics/).

---

## Table of Contents

1. [Run a Web Server](#1-run-a-web-server)
2. [Manage Containers](#2-manage-containers)
3. [Logs & Getting Inside](#3-logs--getting-inside)
4. [Images](#4-images)
5. [Interactive Containers](#5-interactive-containers)
6. [Cleanup](#6-cleanup)
7. [Quick Reference](#7-quick-reference)

---

## 1. Run a Web Server

Let's start with something real — run Nginx (a web server) and see it in your browser.

### `docker run` — Run a container

```bash
docker run nginx
```

What happens:
- Docker downloads the `nginx` image from Docker Hub (first time only)
- Starts a container running Nginx
- Your terminal gets "stuck" — the container is running in the **foreground**

Press `Ctrl + C` to stop it. That's not ideal. Let's fix that.

---

### `-d` — Run in background (detached)

```bash
docker run -d nginx
```

```
a1b2c3d4e5f6...    ← this is the container ID
```

Now the container runs in the **background** and you get your terminal back. But you can't access the web server in your browser yet. Why? Because the container is **isolated** — we need to map its port.

---

### `-p` — Map ports

```bash
docker run -d -p 8080:80 nginx
```

**What `-p 8080:80` means:**

```
Your Computer          Container
port 8080     →→→→     port 80 (Nginx)
```

- Left side (8080) = port on YOUR machine
- Right side (80) = port INSIDE the container

Now open your browser → **http://localhost:8080**

You should see the **"Welcome to nginx!"** page. That's a web server running inside Docker!

---

### `--name` — Give your container a name

By default Docker gives random names like `sleepy_einstein`. Let's give our own:

```bash
docker run -d --name my-web -p 8080:80 nginx
```

> **Wait!** If you still have the previous nginx container using port 8080, this will fail with "port already allocated". Let's clean up first, then run this:

```bash
docker rm -f $(docker ps -aq)           # remove all containers
docker run -d --name my-web -p 8080:80 nginx
```

Now you can use `my-web` instead of the container ID:

```bash
docker stop my-web
docker start my-web
docker logs my-web
```

Much easier to remember. **Always name your containers.**

---

## 2. Manage Containers

### `docker ps` — See what's running

```bash
docker ps
```

```
CONTAINER ID   IMAGE   COMMAND                  STATUS         PORTS                  NAMES
a1b2c3d4e5f6   nginx   "/docker-entrypoint.…"   Up 2 minutes   0.0.0.0:8080->80/tcp   my-web
```

| Column | Meaning |
|---|---|
| CONTAINER ID | Unique ID (use first few chars) |
| IMAGE | What image the container was made from |
| STATUS | `Up` = running, `Exited` = stopped |
| PORTS | `0.0.0.0:8080->80/tcp` = your port 8080 maps to container port 80 |
| NAMES | Container name |

### `docker ps -a` — See ALL containers (including stopped)

```bash
docker ps -a
```

This shows running + stopped containers. Containers you stopped are still there — they just aren't running.

---

### `docker stop` / `docker start` / `docker restart`

```bash
docker stop my-web       # stop it
docker ps                # not in the list anymore
docker ps -a             # still there, just "Exited"

docker start my-web      # start it again
docker ps                # back in the list, "Up"

docker restart my-web    # stop + start in one command
```

> **Key difference:** `docker run` creates a **NEW** container every time. `docker start` starts an **EXISTING** stopped container. This confuses many beginners.

---

### `docker rm` — Remove a container

Stopped containers take up disk space. Remove them:

```bash
docker stop my-web       # stop first
docker rm my-web         # then remove
```

**Can't remove a running container?** Two options:

```bash
docker stop my-web && docker rm my-web    # stop then remove
docker rm -f my-web                        # force remove (kills it instantly)
```

---

## 3. Logs & Getting Inside

First, let's create a fresh container to work with:

```bash
docker run -d --name my-web -p 8080:80 nginx
```

### `docker logs` — See container output

```bash
docker logs my-web
```

Shows everything the container has printed since it started.

**Follow logs in real time** (new lines appear as they happen):

```bash
docker logs -f my-web
```

Open your browser → visit http://localhost:8080 → watch new log lines appear!

Press `Ctrl + C` to stop following.

**Show only last 10 lines:**

```bash
docker logs --tail 10 my-web
```

---

### `docker exec` — Get inside a running container

This lets you open a terminal **inside** a running container without stopping it.

```bash
docker exec -it my-web bash
```

You're now inside the Nginx container! Try:

```bash
cat /usr/share/nginx/html/index.html    # see the web page HTML
cat /etc/os-release                      # what OS is inside?
exit                                     # leave (container keeps running!)
```

**Change the web page from inside:**

```bash
docker exec -it my-web bash
echo "<h1>Hello from Docker!</h1>" > /usr/share/nginx/html/index.html
exit
```

Now refresh http://localhost:8080 — you'll see **"Hello from Docker!"** instead of the default page.

> **Note:** This change is temporary. If you remove the container and create a new one, the default page comes back. You'll learn permanent changes (Dockerfiles) in Part 3.

**If `bash` doesn't work** (some small images don't have it):

```bash
docker exec -it my-web sh     # sh works on almost every container
```

---

## 4. Images

Images are the **blueprints** that containers are created from.

### `docker images` — See downloaded images

```bash
docker images
```

```
REPOSITORY   TAG       IMAGE ID       CREATED        SIZE
nginx        latest    a1b2c3d4e5f6   2 weeks ago    192MB
ubuntu       latest    b2c3d4e5f6g7   3 weeks ago    78.1MB
```

| Column | Meaning |
|---|---|
| REPOSITORY | Image name |
| TAG | Version (`latest` = newest) |
| SIZE | Disk space used |

### `docker pull` — Download an image (without running it)

```bash
docker pull python:3.12
```

Downloads the image but does NOT start a container. Useful when you want to pre-download images.

> `docker run` already pulls automatically if the image isn't found. So `docker pull` is optional in most cases.

### `docker rmi` — Remove an image

```bash
docker rmi python:3.12
```

**Can't remove?** It means a container (running or stopped) is using that image. Remove the containers first.

---

## 5. Interactive Containers

Sometimes you want to use a container like a mini computer. The `-it` flag gives you an interactive terminal.

```bash
docker run -it ubuntu bash
```

- `-i` = interactive (keep input open)
- `-t` = terminal (give me a prompt)

```
root@a1b2c3d4:/#      ← you're inside Ubuntu!
```

Try:

```bash
whoami                  # → root
pwd                     # → /
ls                      # → list files
apt update              # → update package list
apt install -y curl     # → install curl
curl --version          # → verify it worked
exit                    # → leave (container stops)
```

> **Why does the container stop when you exit?** Because `bash` was the main process. When it ends, the container has nothing left to do.

---

## 6. Cleanup

Docker eats disk space over time. Old containers, unused images, build cache — it all piles up.

### Check disk usage

```bash
docker system df
```

```
TYPE            TOTAL     ACTIVE    SIZE      RECLAIMABLE
Images          3         1         350MB     270MB (77%)
Containers      2         1         5MB       2MB (40%)
```

### Remove stopped containers

```bash
docker container prune
```

### Remove unused images

```bash
docker image prune -a
```

### Remove EVERYTHING unused (containers + images + networks + cache)

```bash
docker system prune -a
```

Type `y` to confirm. This is the "clean slate" command.

> **Warning:** This removes all stopped containers and all images not currently in use. You'll need to re-download images next time.

---

### Let's clean up our practice

```bash
docker rm -f my-web         # remove our nginx container
docker system prune -a      # clean everything else
docker ps -a                # should be empty
docker images               # should be empty (or minimal)
```

---

## 7. Quick Reference

### Containers

```
docker run -d -p 8080:80 --name web nginx    Run container (background, port mapped, named)
docker run -it ubuntu bash                    Run interactive container
docker ps                                     List running containers
docker ps -a                                  List ALL containers
docker stop <name>                            Stop a container
docker start <name>                           Start a stopped container
docker restart <name>                         Restart a container
docker rm <name>                              Remove a stopped container
docker rm -f <name>                           Force remove (even if running)
```

### Logs & Debug

```
docker logs <name>                            See container output
docker logs -f <name>                         Follow logs live
docker logs --tail 10 <name>                  Last 10 lines
docker exec -it <name> bash                   Open shell inside container
```

### Images

```
docker images                                 List downloaded images
docker pull <image>                           Download an image
docker rmi <image>                            Remove an image
```

### Cleanup

```
docker system df                              Check disk usage
docker system prune -a                        Remove everything unused
docker container prune                        Remove stopped containers only
docker image prune -a                         Remove unused images only
```

---

## What's Next?

**Part 3** → Write your first **Dockerfile** and build your own custom Docker image to serve an HTML website with Nginx. You'll go from using other people's images to building your own.

[Go to Part 3: Dockerize an HTML/CSS Website →](../part-3-html-website/)

---

*Part of the [Docker from Zero to Production](../README.md) learning series.*
