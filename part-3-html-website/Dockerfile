# -------------------------------------------------
# Dockerfile for Part 3: Static HTML/CSS Website
# This file tells Docker how to build our image.
# -------------------------------------------------

# STEP 1: Choose the base image.
# We start FROM the official Nginx image (Alpine version).
# "nginx" is a web server that can serve HTML files.
# "alpine" is a tiny Linux distribution, so the image stays small.
FROM nginx:alpine

# STEP 2: Copy our website files into the image.
# COPY takes files from our computer (left side)
# and puts them inside the image (right side).
# /usr/share/nginx/html/ is the default folder where
# Nginx looks for website files to serve.
COPY index.html /usr/share/nginx/html/index.html
COPY style.css  /usr/share/nginx/html/style.css

# STEP 3: Tell Docker which port the container will use.
# EXPOSE does NOT actually open the port. It is like a
# note for other developers saying "this container
# listens on port 80". We still need -p when we run it.
EXPOSE 80

# NOTE: We do NOT need a CMD instruction here.
# The base nginx:alpine image already has a CMD that
# starts the Nginx server automatically for us.
