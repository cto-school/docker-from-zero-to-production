# -------------------------------------------------
# Dockerfile - Nginx Reverse Proxy
# Part 11: Full-Stack Docker Project
# -------------------------------------------------
# This builds a custom Nginx image with our
# reverse proxy configuration baked in.
#
# We start from nginx:alpine (tiny ~5MB base image)
# and simply replace the default config with ours.
# -------------------------------------------------

# Use the official Nginx image with Alpine Linux.
# Alpine is a minimal Linux distro (~5MB), making
# the final image very small and fast to pull.
FROM nginx:alpine

# Remove the default Nginx configuration file.
# The default config serves a "Welcome to Nginx" page,
# which is not what we want. We replace it with our
# reverse proxy config.
RUN rm /etc/nginx/conf.d/default.conf

# Copy our custom Nginx configuration into the image.
# This file tells Nginx to forward requests to Flask.
COPY nginx.conf /etc/nginx/conf.d/default.conf

# Expose port 80 (standard HTTP port).
# This is the only port the outside world connects to.
EXPOSE 80

# The base nginx:alpine image already has a CMD that
# starts Nginx, so we don't need to specify one here.
# Nginx starts automatically when the container runs.
