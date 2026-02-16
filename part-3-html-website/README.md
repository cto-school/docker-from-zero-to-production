# Part 3: Dockerize a Static HTML/CSS Website with Nginx

---

## 1. What We Are Building

In this part we will take a simple HTML/CSS website and run it inside a Docker container using **Nginx**.

**What is Nginx?**
Nginx (pronounced "engine-x") is a web server. Its job is to receive requests from a browser and send back website files (HTML, CSS, images, etc.). It is one of the most popular web servers in the world, and it is very fast and lightweight.

By the end of this part you will have a personal portfolio-style web page running inside a Docker container, served by Nginx.

---

## 2. Project Structure

```
part-3-html-website/
|-- index.html      # The web page (HTML)
|-- style.css       # The styling (CSS)
|-- Dockerfile      # Instructions to build the Docker image
|-- README.md       # This file (explanation and guide)
```

That is it. Just four files. Simple.

---

## 3. Understanding the Dockerfile

Open the `Dockerfile` in your editor. Let us go through every line.

### Line: `FROM nginx:alpine`

```dockerfile
FROM nginx:alpine
```

- `FROM` is always the **first instruction** in a Dockerfile.
- It tells Docker: "Start with this existing image as a base."
- Think of it like picking a template. Instead of installing Linux, then installing Nginx, then configuring everything manually, we just say "give me the official Nginx image" and all of that is done for us.
- `nginx:alpine` means we want the Nginx image built on **Alpine Linux**. Alpine is a tiny version of Linux (about 5 MB), so our final image will be very small.

**What is a base image?**
A base image is a pre-made image that someone else has built and shared on Docker Hub. We build our own image on top of it. It is like starting a painting on a canvas that already has a background drawn.

### Lines: `COPY index.html ...` and `COPY style.css ...`

```dockerfile
COPY index.html /usr/share/nginx/html/index.html
COPY style.css  /usr/share/nginx/html/style.css
```

- `COPY` takes a file from **your computer** (left side) and puts it **inside the image** (right side).
- `/usr/share/nginx/html/` is the default folder where Nginx looks for website files. If you put your HTML file there, Nginx will automatically serve it.
- We copy both `index.html` and `style.css` into that folder.

> **Important:** The file paths on the left side are relative to the **build context** (the folder where you run `docker build`). That is why we run the build command from inside the `part-3-html-website` folder.

### Line: `EXPOSE 80`

```dockerfile
EXPOSE 80
```

- `EXPOSE` tells Docker: "This container will listen on port 80."
- **It does NOT actually open the port.** It is just documentation. Think of it as a sticky note saying "hey, this app uses port 80."
- To actually connect to port 80, we need to use the `-p` flag when we run the container (we will do that below).

### What About CMD?

You might notice there is no `CMD` instruction. That is because the base `nginx:alpine` image already includes a `CMD` that starts the Nginx server. We inherit it automatically. No need to write it again.

### Image Layers (Quick Explanation)

Every instruction in a Dockerfile (`FROM`, `COPY`, `EXPOSE`, etc.) creates a **layer**. Think of layers like transparent sheets stacked on top of each other:

```
Layer 3:  EXPOSE 80            (metadata layer)
Layer 2:  COPY style.css ...   (adds our CSS file)
Layer 1:  COPY index.html ...  (adds our HTML file)
Layer 0:  FROM nginx:alpine    (the base - has Linux + Nginx)
```

Docker caches these layers. If you change only `index.html` and rebuild, Docker will reuse the unchanged layers and only redo the layers that changed. This makes rebuilds faster.

---

## 4. Step-by-Step: Build and Run

### Step 1: Open your terminal and navigate to the project folder

```bash
cd part-3-html-website
```

Make sure you are inside the folder that contains `Dockerfile`, `index.html`, and `style.css`.

You can check with:

```bash
ls
```

You should see:

```
Dockerfile    index.html    style.css    README.md
```

### Step 2: Build the Docker image

```bash
docker build -t my-website .
```

Let us break this down:

| Part          | Meaning                                                             |
|---------------|---------------------------------------------------------------------|
| `docker build`| Tell Docker to build a new image                                    |
| `-t my-website`| Give the image a **tag** (name). We are calling it `my-website`.   |
| `.`           | The **dot** means "use the current folder as the build context." Docker will look for a `Dockerfile` in this folder and use the files here for any `COPY` instructions. |

You should see output like this:

```
[+] Building 2.1s (8/8) FINISHED
 => [1/2] COPY index.html /usr/share/nginx/html/index.html
 => [2/2] COPY style.css  /usr/share/nginx/html/style.css
 => exporting to image
 => => naming to docker.io/library/my-website
```

### Step 3: Run the container

```bash
docker run -d -p 8080:80 --name my-site my-website
```

Let us break this down:

| Part              | Meaning                                                          |
|-------------------|------------------------------------------------------------------|
| `docker run`      | Create and start a new container                                 |
| `-d`              | **Detached mode** - run in the background (you get your terminal back) |
| `-p 8080:80`      | **Port mapping** - connect port 8080 on your computer to port 80 inside the container |
| `--name my-site`  | Give the container a name so we can refer to it easily           |
| `my-website`      | The image to use (the one we just built)                         |

**Understanding port mapping (`8080:80`):**

```
Your Computer (Host)          Docker Container
 ___________________          ___________________
|                   |        |                   |
|  localhost:8080  -------->   port 80 (Nginx)  |
|                   |        |                   |
|___________________|        |___________________|
```

- Nginx inside the container listens on port **80** (its default port).
- We map our computer's port **8080** to the container's port **80**.
- So when we visit `localhost:8080` in our browser, the request goes to the container's port 80, and Nginx responds with our website.

> **Why not just use port 80 on the host?** You can! Use `-p 80:80` instead. But port 80 might already be in use on your computer by another program, so 8080 is a safer choice.

### Step 4: Open your browser

Go to:

```
http://localhost:8080
```

You should see your portfolio website with the dark header, the "About Me" section, and the "Skills I'm Learning" list. If you see it, congratulations -- you just served a website from a Docker container!

### Step 5: Verify the container is running

Let's confirm everything is working using the CLI:

```bash
# Check the container is running
docker ps
```

You should see:

```
CONTAINER ID   IMAGE        COMMAND                  STATUS         PORTS                  NAMES
a1b2c3d4e5f6   my-website   "/docker-entrypoint.…"   Up 2 minutes   0.0.0.0:8080->80/tcp   my-site
```

> **What to look for:** STATUS says `Up`, and PORTS shows `0.0.0.0:8080->80/tcp` — that means port 8080 on your computer is forwarding to port 80 in the container. Everything is wired up correctly.

### Step 6: Check the logs

```bash
docker logs my-site
```

You will see Nginx access logs. Every time you refresh the page in your browser, a new log line will appear. It looks something like this:

```
172.17.0.1 - - [07/Feb/2026:10:30:00 +0000] "GET / HTTP/1.1" 200 ...
172.17.0.1 - - [07/Feb/2026:10:30:00 +0000] "GET /style.css HTTP/1.1" 200 ...
```

This tells you that Nginx received requests for `index.html` (the `/` path) and `style.css`, and returned status `200` (which means success).

### Step 7: Stop and remove the container

When you are done, clean up:

```bash
# Stop the container
docker stop my-site

# Remove the container
docker rm my-site
```

Or do both in one command:

```bash
docker rm -f my-site
```

> **Note:** Removing the container does NOT delete the image. The image `my-website` is still on your computer. You can run a new container from it anytime.

---

## 5. Modify and Rebuild

Let us make a change and see what happens.

**Step 1:** Open `index.html` in your editor and change the header text from "Docker Learner" to your actual name.

**Step 2:** Rebuild the image:

```bash
docker build -t my-website .
```

**Step 3:** Remove the old container (if it is still running) and start a new one:

```bash
docker rm -f my-site
docker run -d -p 8080:80 --name my-site my-website
```

**Step 4:** Refresh `http://localhost:8080` in your browser. You should see your updated name.

### Why Do We Need to Rebuild?

Docker images are **immutable** (they do not change after being built). When you change a file on your computer, the old image still has the old version of that file baked into it.

Think of it like printing a book:

- The image is the **printed book**.
- The Dockerfile is the **recipe** for printing the book.
- If you fix a typo in the recipe, the books that are already printed still have the typo. You need to **print a new book** (rebuild the image).

So the workflow is always: **Edit file -> Rebuild image -> Restart container**.

---

## 6. Practice Exercises

Try these on your own to build confidence.

### Exercise 1: Change the Website Content

- Open `index.html`.
- Add a new section called "My Projects" with a list of made-up projects.
- Rebuild the image and run a new container.
- Verify your changes in the browser.

### Exercise 2: Run on a Different Port

Run the website on port 3000 instead of 8080:

```bash
docker run -d -p 3000:80 --name my-site-v2 my-website
```

Now visit `http://localhost:3000` in your browser. It should show the same website.

> **Key takeaway:** The container still uses port 80 internally. We just changed which port on our computer maps to it.

### Exercise 3: Run Two Copies at the Same Time

Run two containers from the same image, on different ports:

```bash
docker run -d -p 8080:80 --name site-copy-1 my-website
docker run -d -p 9090:80 --name site-copy-2 my-website
```

Now visit both:
- `http://localhost:8080`
- `http://localhost:9090`

Both show the same website! This is one of the superpowers of Docker -- you can run multiple copies of the same application easily.

Clean up when done:

```bash
docker rm -f site-copy-1 site-copy-2
```

### Exercise 4: Explore Inside the Container

Start a container and then go inside it:

```bash
docker run -d -p 8080:80 --name my-site my-website
docker exec -it my-site sh
```

Now you are inside the container's shell. Try these commands:

```bash
# See where you are
pwd

# Go to the Nginx HTML folder
cd /usr/share/nginx/html

# List the files
ls

# Look at your HTML file
cat index.html

# Exit the container shell
exit
```

You should see your `index.html` and `style.css` files sitting inside `/usr/share/nginx/html/`. This is where Nginx serves them from.

> **Key takeaway:** `docker exec` lets you go inside a running container and look around. It is very useful for debugging.

---

## 7. What You Learned

After completing this part, you should be able to check off these items:

- [ ] I know what Nginx is (a web server).
- [ ] I can write a simple Dockerfile with `FROM`, `COPY`, and `EXPOSE`.
- [ ] I understand what a base image is and why we use `nginx:alpine`.
- [ ] I can build a Docker image using `docker build -t <name> .`
- [ ] I understand what the `.` (dot) means in the build command.
- [ ] I can run a container using `docker run` with `-d`, `-p`, and `--name`.
- [ ] I understand port mapping (`host_port:container_port`).
- [ ] I can view container logs with `docker logs`.
- [ ] I can stop and remove containers.
- [ ] I understand why images need to be rebuilt after file changes.
- [ ] I can explore inside a container using `docker exec`.

---

## 8. Common Errors and How to Fix Them

### Error: "COPY failed: file not found"

```
COPY failed: file not found in build context
```

**Cause:** Docker cannot find the file you are trying to copy. You are probably running `docker build` from the wrong folder.

**Fix:** Make sure you are inside the `part-3-html-website` folder when you run the build command. The `.` at the end of `docker build -t my-website .` tells Docker to look for files in the current directory.

```bash
# Check your current folder
pwd

# You should see something ending with:
# .../part-3-html-website
```

### Error: "port is already allocated"

```
Error: driver failed programming external connectivity: port is already allocated
```

**Cause:** Another container (or another program) is already using port 8080 on your computer.

**Fix:** Either stop the other container first, or use a different port:

```bash
# Option 1: Stop the other container
docker rm -f my-site

# Option 2: Use a different port
docker run -d -p 9090:80 --name my-site my-website
```

### Error: "name is already in use"

```
Error: Conflict. The container name "/my-site" is already in use
```

**Cause:** A container with the name `my-site` already exists (it might be stopped but not removed).

**Fix:** Remove the old container first:

```bash
docker rm -f my-site
```

Then run your `docker run` command again.

### Error: "no such file or directory" when opening the browser

If you visit `http://localhost:8080` and get a connection error, check:

1. Is the container actually running?
   ```bash
   docker ps
   ```
   If you do not see `my-site` in the list, the container is not running.

2. Did you use the correct port? If you mapped to a different port, use that port in the browser URL.

---

## Next Up

In **Part 4**, we Dockerize a real **Python script** and go deep on Docker images — how layers work, image tagging, pushing to Docker Hub, and building smaller images. You'll go from using images to truly understanding them.

[Go to Part 4: Dockerize a Python Script + Images Deep Dive →](../part-4-docker-images/)

---

*Part of the [Docker from Zero to Production](../README.md) learning series.*
