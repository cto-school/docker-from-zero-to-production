# Part 12: Deployment & Best Practices

## Congratulations! You Made It!

You started from zero -- not knowing what Docker was -- and now you're here at Part 12. That is a real achievement. You've built containers, composed multi-service applications, optimized images, and created a full-stack project.

This final part covers how to take your Docker skills into the real world. You'll learn how to **deploy** your containers, set up **automated pipelines**, and follow **best practices** that professional teams use every day.

After this part, you're production-ready. Let's finish strong.

---

## Table of Contents

1. [Docker Registry & Docker Hub](#1-docker-registry--docker-hub)
2. [Image Tagging Best Practices](#2-image-tagging-best-practices)
3. [CI/CD with Docker (GitHub Actions)](#3-cicd-with-docker-github-actions)
4. [Deployment Options Overview](#4-deployment-options-overview)
5. [Deploy to a Server (Manual Method)](#5-deploy-to-a-server-manual-method)
6. [Docker Security Best Practices](#6-docker-security-best-practices)
7. [Docker Production Checklist](#7-docker-production-checklist)
8. [Monitoring in Production](#8-monitoring-in-production)
9. [What You've Learned - Complete Journey](#9-what-youve-learned---complete-journey)
10. [Where to Go Next](#10-where-to-go-next)
11. [Practice Exercises](#11-practice-exercises)
12. [Common Errors](#12-common-errors)

---

## Files in This Part

```
part-12-deployment-best-practices/
├── app.py                           # Flask app for deployment demo
├── requirements.txt                 # Python dependencies
├── templates/
│   └── index.html                   # Deployment info page
├── Dockerfile                       # Production-ready (multi-stage, non-root, healthcheck)
├── docker-compose.yml               # Local testing setup
├── .dockerignore                    # Files excluded from build
├── .github/
│   └── workflows/
│       └── docker-build.yml         # Example CI/CD pipeline
└── README.md                        # You are here
```

---

## Quick Start

```bash
# Build and run locally
docker compose up --build

# Open in browser
# http://localhost:5000

# Check health
curl http://localhost:5000/health

# Check deployment info
curl http://localhost:5000/info
```

---

## 1. Docker Registry & Docker Hub

### What Is a Registry?

A **Docker registry** is a storage and distribution system for Docker images. Think of it like this:

- **GitHub** stores your **code**
- **Docker Hub** stores your **Docker images**

When you run `docker pull nginx`, Docker downloads the image from a registry. When you run `docker push`, you upload your image to a registry.

### Docker Hub (Public Registry)

[Docker Hub](https://hub.docker.com) is the default public registry. It's free for public images.

- Anyone can pull public images without logging in
- You need an account to push images
- Free tier: unlimited public repos, 1 private repo

### Other Registries (Private)

Companies often use private registries for their images:

| Registry | Provider | Use Case |
|----------|----------|----------|
| Docker Hub | Docker | Public images, small teams |
| Amazon ECR | AWS | Teams already on AWS |
| Google GCR / Artifact Registry | Google Cloud | Teams on GCP |
| Azure ACR | Microsoft Azure | Teams on Azure |
| GitHub Container Registry (ghcr.io) | GitHub | Open source projects, GitHub-heavy teams |
| Self-hosted Registry | You | Full control, air-gapped environments |

### Push Workflow

Here's how you push an image to Docker Hub:

```bash
# Step 1: Log in to Docker Hub
docker login
# Enter your username and password (or access token)

# Step 2: Build your image
docker build -t my-app:v1.0.0 .

# Step 3: Tag it with your Docker Hub username
# Format: username/image-name:tag
docker tag my-app:v1.0.0 yourusername/my-app:v1.0.0

# Step 4: Push it
docker push yourusername/my-app:v1.0.0

# Now anyone can pull it:
docker pull yourusername/my-app:v1.0.0
```

### Tagging Strategy

When pushing images, use a clear tagging strategy:

- **Semantic version**: `v1.0.0`, `v1.2.3` (most common)
- **Git commit SHA**: `abc123f` (for traceability -- you know exactly which code is in the image)
- **latest**: Always points to the most recent build (but don't rely on it in production)
- **Environment**: `staging`, `production` (some teams use this)

You can push the same image with multiple tags:

```bash
# Tag the same image multiple ways
docker tag my-app:v1.2.3 yourusername/my-app:v1.2.3
docker tag my-app:v1.2.3 yourusername/my-app:v1.2
docker tag my-app:v1.2.3 yourusername/my-app:v1
docker tag my-app:v1.2.3 yourusername/my-app:latest

# Push all tags
docker push yourusername/my-app:v1.2.3
docker push yourusername/my-app:v1.2
docker push yourusername/my-app:v1
docker push yourusername/my-app:latest
```

---

## 2. Image Tagging Best Practices

### NEVER Use Only `:latest` in Production

This is one of the most important rules:

```bash
# BAD - Which version is this? Nobody knows.
docker run yourusername/my-app:latest

# GOOD - You know exactly which version is running.
docker run yourusername/my-app:v1.2.3
```

Why? Because `:latest` changes every time you push. If something breaks, you can't tell which version caused it. With `v1.2.3`, you can easily roll back to `v1.2.2`.

### Semantic Versioning (SemVer)

Use the `major.minor.patch` format:

- **Major** (v**2**.0.0): Breaking changes. Things that worked before might not work now.
- **Minor** (v1.**3**.0): New features added. Everything from before still works.
- **Patch** (v1.2.**4**): Bug fixes only. No new features.

### Good vs Bad Tagging Practices

| Practice | Example | Verdict |
|----------|---------|---------|
| Semantic version | `my-app:v1.2.3` | GOOD -- clear, specific |
| Git SHA | `my-app:a1b2c3d` | GOOD -- traceable to exact code |
| Version + latest | Push as both `v1.2.3` and `latest` | GOOD -- best of both worlds |
| Only `:latest` | `my-app:latest` | BAD -- which version is this? |
| No tag at all | `my-app` (defaults to latest) | BAD -- same problem as above |
| Date-based | `my-app:2025-01-15` | OK -- but SemVer is better |
| Random names | `my-app:final-v2-fixed-real` | BAD -- unprofessional, confusing |

---

## 3. CI/CD with Docker (GitHub Actions)

### What Is CI/CD?

**CI/CD** stands for **Continuous Integration / Continuous Deployment**. In plain English:

- **CI (Continuous Integration)**: Every time you push code, it automatically gets built and tested. If tests fail, you know immediately.
- **CD (Continuous Deployment)**: If the build and tests pass, the code automatically gets deployed (pushed to a registry or a server).

Without CI/CD, you have to manually build, test, and deploy every time. That's slow and error-prone. CI/CD automates it.

### The Pipeline

Here's what happens when you push code:

```
                    CI/CD Pipeline
    ┌──────────────────────────────────────────┐
    │                                          │
    │   Push Code   ──>   Build Image          │
    │   to GitHub         (docker build)       │
    │                         │                │
    │                         v                │
    │                    Run Tests             │
    │                  (start container,       │
    │                   check /health)         │
    │                         │                │
    │                    Tests Pass?           │
    │                    /        \            │
    │                  Yes        No           │
    │                  /            \          │
    │           Push Image      Stop!          │
    │          to Docker Hub   Fix the bug     │
    │               │          and push again  │
    │               v                          │
    │          Image ready                     │
    │         to deploy!                       │
    │                                          │
    └──────────────────────────────────────────┘
```

### The GitHub Actions Workflow File

We have an example workflow in `.github/workflows/docker-build.yml`. Let's walk through it:

```yaml
# When does it run?
on:
  push:
    branches:
      - main          # Only when code is pushed to the main branch
```

```yaml
# What does it do?
steps:
  1. Checkout code          # Clone the repo on the runner
  2. Set up Docker Buildx   # Prepare Docker build tools
  3. Log in to Docker Hub   # Authenticate (using secrets)
  4. Build Docker image     # docker build with version tags
  5. Test Docker image      # Start container, curl /health
  6. Push to Docker Hub     # Upload image to registry
  7. Print summary          # Show what was pushed
```

### Setting Up Docker Hub Secrets in GitHub

The workflow needs your Docker Hub credentials. Here's how to add them:

1. Go to your GitHub repository
2. Click **Settings** (top menu)
3. Click **Secrets and variables** > **Actions** (left sidebar)
4. Click **New repository secret**
5. Add two secrets:

| Secret Name | Value |
|-------------|-------|
| `DOCKER_USERNAME` | Your Docker Hub username |
| `DOCKER_PASSWORD` | Your Docker Hub **access token** (not your password!) |

To create a Docker Hub access token:
1. Go to [hub.docker.com](https://hub.docker.com) > Account Settings > Security
2. Click **New Access Token**
3. Give it a name like "GitHub Actions"
4. Copy the token and paste it as the `DOCKER_PASSWORD` secret

---

## 4. Deployment Options Overview

Now that your image is on Docker Hub, where do you actually run it? Here are your options:

### Comparison Table

| Option | Complexity | Monthly Cost | Scalability | Best For |
|--------|-----------|-------------|-------------|----------|
| Single Server (VPS) | Low | $5-20 | Limited | Small projects, learning |
| Docker Swarm | Medium | $15-60+ | Good | Small to medium teams |
| Kubernetes (K8s) | High | $50-200+ | Excellent | Large teams, enterprises |
| PaaS (Railway, Render) | Very Low | $0-25 | Good | Side projects, startups |

### Option 1: Single Server (VPS)

The simplest approach. Rent a server, install Docker, run your container.

- **Providers**: DigitalOcean Droplet ($5/mo), AWS EC2, Linode, Vultr
- **Pros**: Simple, cheap, full control
- **Cons**: You manage everything (updates, backups, scaling)
- **Good for**: Personal projects, small apps, learning

### Option 2: Docker Swarm

Docker's built-in clustering tool. Run containers across multiple servers.

- **What it does**: Distributes containers across multiple nodes (servers)
- **Pros**: Built into Docker (no extra install), simpler than Kubernetes
- **Cons**: Fewer features than Kubernetes, smaller community
- **Good for**: Small teams that need some scaling

### Option 3: Kubernetes (K8s)

The industry standard for container orchestration. Used by Google, Netflix, Spotify.

- **What it does**: Manages thousands of containers across many servers
- **Pros**: Extremely powerful, huge ecosystem, self-healing
- **Cons**: Complex to set up and learn, overkill for small projects
- **Good for**: Large teams, microservices, enterprise applications
- **Note**: Learning Kubernetes is a journey in itself. Master Docker first, then move to K8s.

### Option 4: Platform as a Service (PaaS)

The easiest option. Just push your code or image and the platform handles everything.

- **Providers**: Railway, Render, Fly.io, Google Cloud Run
- **Pros**: Extremely simple, many have free tiers, handles scaling
- **Cons**: Less control, can get expensive at scale
- **Good for**: Side projects, MVPs, hackathons, startups

---

## 5. Deploy to a Server (Manual Method)

Here's a step-by-step guide to deploy your Docker app to a VPS (Virtual Private Server). This is the most fundamental deployment method.

### Step 1: Push Your Image to Docker Hub

First, make sure your image is on Docker Hub (from your local machine):

```bash
# Build the image
docker build -t yourusername/my-app:v1.0.0 .

# Log in to Docker Hub
docker login

# Push the image
docker push yourusername/my-app:v1.0.0
```

### Step 2: Get a Server

Sign up for a VPS provider and create a server:

- **DigitalOcean**: Create a Droplet (Ubuntu, $5/mo plan)
- **AWS**: Launch an EC2 instance (t2.micro is free tier eligible)
- **Linode**: Create a Linode (Nanode plan, $5/mo)

You'll get an IP address like `134.209.100.50`.

### Step 3: SSH into the Server

```bash
# Connect to your server
ssh root@134.209.100.50

# Or if you set up a user:
ssh deploy@134.209.100.50
```

### Step 4: Install Docker on the Server

```bash
# Update packages
sudo apt update

# Install Docker (official convenience script)
curl -fsSL https://get.docker.com | sudo sh

# Add your user to the docker group (so you don't need sudo)
sudo usermod -aG docker $USER

# Log out and log back in for the group change to take effect
exit
ssh deploy@134.209.100.50

# Verify Docker is working
docker --version
```

### Step 5: Pull and Run Your Image

```bash
# Pull your image from Docker Hub
docker pull yourusername/my-app:v1.0.0

# Run it
docker run -d \
  --name my-app \
  -p 80:5000 \
  -e ENVIRONMENT=production \
  --restart unless-stopped \
  yourusername/my-app:v1.0.0
```

Now visit `http://134.209.100.50` in your browser. Your app is live!

### Step 6: Alternative -- Use Docker Compose on the Server

Instead of a long `docker run` command, copy your `docker-compose.yml` to the server:

```bash
# On your local machine, copy the compose file to the server
scp docker-compose.yml deploy@134.209.100.50:~/app/

# SSH into the server
ssh deploy@134.209.100.50

# Go to the app directory and start it
cd ~/app
docker compose up -d
```

### Updating Your App

When you release a new version:

```bash
# On the server:
docker pull yourusername/my-app:v1.1.0
docker stop my-app
docker rm my-app
docker run -d \
  --name my-app \
  -p 80:5000 \
  -e ENVIRONMENT=production \
  --restart unless-stopped \
  yourusername/my-app:v1.1.0
```

Or with Docker Compose, just update the image tag in `docker-compose.yml` and run:

```bash
docker compose pull
docker compose up -d
```

---

## 6. Docker Security Best Practices

Security matters. A container doesn't magically make your app secure. Follow these practices:

### 1. Run as Non-Root User

Never run your app as root inside a container. If an attacker exploits your app, they get root access to the container.

```dockerfile
# In your Dockerfile:
RUN groupadd --gid 1000 appuser && \
    useradd --uid 1000 --gid 1000 --create-home appuser

USER appuser
```

We did this in our Dockerfile for this part.

### 2. Don't Store Secrets in Images

**NEVER** put passwords, API keys, or tokens in your Dockerfile or docker-compose.yml that gets committed to git.

```dockerfile
# BAD -- secret is baked into the image forever
ENV DATABASE_PASSWORD=supersecret123

# GOOD -- pass secrets at runtime
# docker run -e DATABASE_PASSWORD=supersecret123 my-app
```

For Docker Compose, use an `.env` file (and add it to `.gitignore`):

```yaml
# docker-compose.yml
environment:
  - DATABASE_PASSWORD=${DB_PASS}   # Read from .env file
```

### 3. Use Specific Base Image Tags

```dockerfile
# BAD -- "latest" changes unpredictably
FROM python:latest

# GOOD -- pinned to a specific version
FROM python:3.12-slim
```

### 4. Scan for Vulnerabilities

Docker has built-in scanning:

```bash
# Scan your image for known vulnerabilities
docker scout cves yourusername/my-app:v1.0.0

# Quick overview
docker scout quickview yourusername/my-app:v1.0.0
```

### 5. Keep Base Images Updated

Rebuild your images regularly to pick up security patches in the base image:

```bash
# Pull the latest base image
docker pull python:3.12-slim

# Rebuild your image
docker build --no-cache -t my-app:v1.0.1 .
```

### 6. Use Read-Only Filesystem

If your app doesn't need to write files, run it with a read-only filesystem:

```bash
docker run --read-only my-app:v1.0.0
```

If you need a few writable directories (like `/tmp`), use tmpfs:

```bash
docker run --read-only --tmpfs /tmp my-app:v1.0.0
```

### 7. Don't Expose Unnecessary Ports

Only expose the ports your app actually needs:

```dockerfile
# Only expose what you need
EXPOSE 5000

# Don't expose debug ports, database ports, etc.
```

### 8. Use Multi-Stage Builds

We learned this in Part 10. Multi-stage builds mean your final image doesn't contain build tools, compilers, or source code that could be exploited.

### 9. Never Commit Secrets to Git

Add these to your `.gitignore`:

```
.env
*.pem
*.key
credentials.json
```

---

## 7. Docker Production Checklist

Before deploying to production, go through this checklist. Print it out, tape it to your wall, check every box:

### The Checklist

- [ ] **Specific base image tag** -- Not using `:latest` for base image (e.g., `python:3.12-slim`, not `python:latest`)
- [ ] **Multi-stage build** -- Build stage separated from production stage (smaller, more secure image)
- [ ] **.dockerignore file** -- Excludes `.git`, `node_modules`, `.env`, docs, tests, and other unnecessary files
- [ ] **Non-root user** -- Dockerfile has `USER` instruction (not running as root)
- [ ] **Healthcheck defined** -- `HEALTHCHECK` in Dockerfile or healthcheck in docker-compose.yml
- [ ] **Proper logging** -- App logs to stdout/stderr (so `docker logs` works)
- [ ] **No secrets in image** -- No passwords, API keys, or tokens in Dockerfile or committed docker-compose.yml
- [ ] **Resource limits set** -- Memory and CPU limits in docker-compose.yml or `docker run` flags
- [ ] **Restart policy configured** -- `restart: unless-stopped` or `restart: always` so container restarts after crashes
- [ ] **Volumes for persistent data** -- Database data, uploads, etc. stored in named volumes (not inside the container)
- [ ] **Images scanned for vulnerabilities** -- Ran `docker scout cves` and fixed critical issues
- [ ] **CI/CD pipeline set up** -- Automated build, test, and push workflow
- [ ] **Image tagged with version** -- Using semantic versioning (v1.0.0), not just `:latest`
- [ ] **Labels added** -- Image has metadata labels (maintainer, version, description)
- [ ] **Unnecessary ports not exposed** -- Only the ports your app needs

### Quick Self-Test

Run these commands and verify the output:

```bash
# Check your image size (should be reasonable, not 1GB+)
docker images my-app

# Check it runs as non-root
docker run --rm my-app whoami
# Should NOT print "root"

# Check the healthcheck is defined
docker inspect my-app | grep -A 10 "Healthcheck"

# Scan for vulnerabilities
docker scout cves my-app:v1.0.0
```

---

## 8. Monitoring in Production

Your container is deployed. How do you know it's healthy? How do you debug problems?

### Quick Resource Check: `docker stats`

```bash
# See real-time CPU, memory, network usage
docker stats

# Output:
# CONTAINER ID   NAME      CPU %   MEM USAGE / LIMIT   MEM %   NET I/O
# a1b2c3d4e5f6   my-app    0.50%   45MiB / 256MiB      17.58%  1.2kB / 648B
```

This is like Task Manager for your containers.

### Viewing Logs: `docker logs`

```bash
# View logs
docker logs my-app

# Follow logs in real time (like tail -f)
docker logs -f my-app

# Show last 100 lines
docker logs --tail 100 my-app

# Show logs from the last hour
docker logs --since 1h my-app
```

### Log Rotation

By default, Docker stores logs forever and they can fill up your disk. Set up log rotation:

```bash
# With docker run:
docker run -d \
  --log-opt max-size=10m \
  --log-opt max-file=3 \
  my-app:v1.0.0
```

This keeps a maximum of 3 log files, each up to 10MB. When the limit is reached, the oldest file is deleted.

In `docker-compose.yml`:

```yaml
services:
  web:
    image: my-app:v1.0.0
    logging:
      driver: json-file
      options:
        max-size: "10m"
        max-file: "3"
```

### Monitoring Tools

For more advanced monitoring, consider these tools:

| Tool | What It Does | Complexity |
|------|-------------|-----------|
| **Portainer** | Web-based Docker management GUI | Low -- great for beginners |
| **Prometheus + Grafana** | Metrics collection + dashboards | Medium -- industry standard |
| **cAdvisor** | Container resource monitoring | Low -- by Google |
| **Loki** | Log aggregation (like Elasticsearch but simpler) | Medium |

To try Portainer (Docker management GUI):

```bash
docker run -d \
  -p 9000:9000 \
  --name portainer \
  --restart always \
  -v /var/run/docker.sock:/var/run/docker.sock \
  -v portainer_data:/data \
  portainer/portainer-ce:latest
```

Then open `http://localhost:9000` in your browser.

---

## 9. What You've Learned - Complete Journey

Look how far you've come. Here's everything you've learned across all 12 parts:

| Part | Topic | Key Skills Learned |
|------|-------|--------------------|
| **Part 1** | Docker Installation & Basics | What Docker is, containers vs VMs, installing Docker, running your first container |
| **Part 2** | Essential Docker Commands | `run`, `stop`, `start`, `logs`, `exec`, `rm`, `ps`, detached mode |
| **Part 3** | Dockerize HTML Website | Writing a Dockerfile, building images, Nginx, serving static sites |
| **Part 4** | Docker Images Deep Dive | Image layers, build cache, `.dockerignore`, pushing to Docker Hub |
| **Part 5** | Dockerize a Flask App | Python in Docker, `requirements.txt`, port mapping, environment variables |
| **Part 6** | Flask + SQLite with Volumes | Docker volumes, data persistence, bind mounts, `docker volume` commands |
| **Part 7** | Flask + PostgreSQL | Multi-container apps, Docker networking basics, database containers |
| **Part 8** | Docker Compose Deep Dive | `docker-compose.yml`, services, depends_on, environment files, profiles |
| **Part 9** | Networking & Debugging | Docker networks, DNS, bridge/host/overlay, debugging containers |
| **Part 10** | Multi-stage Builds & Optimization | Multi-stage Dockerfiles, image size reduction, build optimization |
| **Part 11** | Full-Stack Docker Project | Real-world project: Flask + PostgreSQL + Nginx, production-like setup |
| **Part 12** | Deployment & Best Practices | Docker Hub, CI/CD, deployment, security, monitoring, production checklist |

That's a **complete Docker education**. You went from "What is Docker?" to deploying production-ready containers with CI/CD pipelines.

---

## 10. Where to Go Next

Docker is a foundation. Here's where you can go from here:

### Container Orchestration

- **Docker Swarm** -- Multi-node Docker clustering. A natural next step from Docker Compose. Built into Docker, simpler than Kubernetes.
- **Kubernetes (K8s)** -- The industry standard. Start with [kubernetes.io/docs/tutorials](https://kubernetes.io/docs/tutorials/). Consider learning with Minikube (local K8s cluster).

### Infrastructure as Code

- **Terraform** -- Define your cloud infrastructure (servers, databases, networks) as code. Works with AWS, GCP, Azure, DigitalOcean.
- **Ansible** -- Automate server configuration and deployment.

### Cloud Platforms

- **AWS ECS / Fargate** -- Run Docker containers on AWS without managing servers.
- **Google Cloud Run** -- Serverless containers. Push an image, Google handles everything.
- **Azure Container Apps** -- Microsoft's serverless container platform.

### Recommended Resources

- [Docker Official Documentation](https://docs.docker.com/) -- The definitive reference
- [Play with Docker](https://labs.play-with-docker.com/) -- Free Docker playground in the browser
- [Docker Curriculum](https://docker-curriculum.com/) -- Comprehensive online tutorial
- [Kubernetes the Hard Way](https://github.com/kelseyhightower/kubernetes-the-hard-way) -- Deep K8s learning (by Kelsey Hightower)
- [The Twelve-Factor App](https://12factor.net/) -- Best practices for building modern apps (Docker aligns with many of these)

---

## 11. Practice Exercises

These are your final exercises. Complete them to solidify everything you've learned.

### Exercise 1: Build and Push to Docker Hub

1. Create a Docker Hub account at [hub.docker.com](https://hub.docker.com) (if you don't have one)
2. Build the app from this part:
   ```bash
   cd part-12-deployment-best-practices
   docker build -t yourusername/deployment-demo:v1.0.0 .
   ```
3. Log in and push:
   ```bash
   docker login
   docker push yourusername/deployment-demo:v1.0.0
   ```
4. Verify it appears on your Docker Hub profile

### Exercise 2: Pull on a Different Machine

1. Go to a different computer (or ask a friend)
2. Run:
   ```bash
   docker pull yourusername/deployment-demo:v1.0.0
   docker run -p 5000:5000 yourusername/deployment-demo:v1.0.0
   ```
3. Open `http://localhost:5000` -- your app is running from an image you built on a completely different machine. That's the power of Docker.

### Exercise 3: Set Up GitHub Actions

1. Push this code to a GitHub repository
2. Go to Settings > Secrets and add `DOCKER_USERNAME` and `DOCKER_PASSWORD`
3. Push a commit and watch the Actions tab
4. Verify the image appears on Docker Hub after the workflow completes

### Exercise 4: Production Checklist for Part 11

1. Go back to your Part 11 full-stack project
2. Go through the [Production Checklist](#7-docker-production-checklist) above
3. Check every box. Fix anything that's missing.
4. How many items did you need to fix?

### Exercise 5: Deploy to a Free Platform

Deploy your app to one of these free platforms:

- **Railway** ([railway.app](https://railway.app)): Connect your GitHub repo, it auto-deploys
- **Render** ([render.com](https://render.com)): Create a new Web Service, point to your Docker image
- **Fly.io** ([fly.io](https://fly.io)): Install the CLI, run `fly launch`

Share the live URL with a friend or on social media. You just deployed a Dockerized app to the internet!

---

## 12. Common Errors

### Error: "denied: requested access to the resource is denied"

```
denied: requested access to the resource is denied
```

**Cause**: You're not logged in to Docker Hub, or the image name doesn't match your username.

**Fix**:
```bash
# Make sure you're logged in
docker login

# Make sure the tag starts with YOUR username
docker tag my-app:v1.0.0 YOUR_ACTUAL_USERNAME/my-app:v1.0.0
docker push YOUR_ACTUAL_USERNAME/my-app:v1.0.0
```

### Error: "tag does not exist"

```
Error: tag does not exist: yourusername/my-app:v2.0.0
```

**Cause**: You're trying to pull a tag that hasn't been pushed.

**Fix**: Check which tags exist on Docker Hub, then pull the correct one:
```bash
# List available tags (using Docker Hub API)
curl -s https://hub.docker.com/v2/repositories/yourusername/my-app/tags | python3 -m json.tool
```

### Error: GitHub Actions workflow fails at "Log in to Docker Hub"

```
Error: Username and password required
```

**Cause**: GitHub secrets are not set up.

**Fix**:
1. Go to your GitHub repo > Settings > Secrets and variables > Actions
2. Make sure you have both `DOCKER_USERNAME` and `DOCKER_PASSWORD` secrets
3. Make sure there are no typos in the secret names
4. For `DOCKER_PASSWORD`, use a Docker Hub **access token**, not your account password

### Error: "manifest unknown" when pulling

```
Error response from daemon: manifest for yourusername/my-app:v1.0.0 not found
```

**Cause**: The image or tag doesn't exist on Docker Hub.

**Fix**: Make sure you pushed the image with that exact tag:
```bash
# Check what you've pushed
docker images | grep my-app

# Push with the correct tag
docker push yourusername/my-app:v1.0.0
```

### Error: Container exits immediately on the server

**Cause**: The container crashes on startup. Usually a missing environment variable or wrong port.

**Fix**:
```bash
# Check the logs
docker logs my-app

# Run without -d to see output directly
docker run -p 80:5000 yourusername/my-app:v1.0.0
```

---

## Final Words

You started with `docker run hello-world` and ended with CI/CD pipelines, production checklists, and deployment strategies. That's a serious accomplishment.

Docker is one of those skills that makes everything else easier. Whether you're building web apps, training machine learning models, or managing infrastructure -- containers simplify your workflow.

Keep building. Keep deploying. Keep learning.

**You're no longer a Docker beginner. You're a Docker practitioner.**

---

---

*Part 12 of 12 — [Docker From Zero to Production](../README.md)*
