# -------------------------------------------------
# Dockerfile for Part 4: Docker Images Deep Dive
# This file tells Docker how to build our image
# step by step, like a recipe.
# -------------------------------------------------

# STEP 1: Choose the base image.
# FROM sets the starting point for our image.
# python:3.11-slim is a lightweight version of the
# official Python image. "slim" means it has fewer
# extra tools installed, so it is smaller in size.
FROM python:3.11-slim

# STEP 2: Add labels (metadata) to the image.
# LABELs are like sticky notes on your image.
# They do NOT affect how the image works.
# They are just information for humans and tools.
LABEL maintainer="your-name@example.com"
LABEL description="Part 4 - Docker Images Deep Dive"
LABEL version="1.0"

# STEP 3: Set the working directory inside the container.
# WORKDIR is like doing "cd /app" inside the container.
# If the folder does not exist, Docker creates it for us.
# All the commands after this will run inside /app.
WORKDIR /app

# STEP 4: Copy ALL files from our project folder into /app.
# COPY takes files from our computer (the "build context")
# and places them inside the image.
# The dot (.) on the left  = everything in our project folder
# The dot (.) on the right = the current WORKDIR (/app)
COPY . .

# STEP 5: Tell Docker what command to run when the
# container starts. CMD is the default command.
# We use CMD to run our Python script.
# There can only be ONE CMD in a Dockerfile.
# If you write multiple CMDs, only the LAST one counts.
CMD ["python", "app.py"]
