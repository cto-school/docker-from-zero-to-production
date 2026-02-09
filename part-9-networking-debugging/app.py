# -------------------------------------------------
# app.py - Network Info & Debugging Dashboard
# Part 9: Docker Networking & Debugging
# -------------------------------------------------
# This Flask app helps you explore Docker networking.
# It shows container network info, lets you ping
# other services, resolve DNS names, and view
# environment variables -- all from your browser.
# -------------------------------------------------

from flask import Flask, render_template, jsonify
import socket
import os
import requests

# Create our Flask app.
# __name__ tells Flask where to find templates.
app = Flask(__name__)


# -------------------------------------------------
# Route 1: Home page - Network Dashboard
# Shows the container's hostname and IP address.
# -------------------------------------------------
@app.route("/")
def home():
    # socket.gethostname() returns the container's hostname.
    # In Docker, this is usually the short container ID
    # (like "a1b2c3d4e5f6") unless you set a custom one.
    hostname = socket.gethostname()

    # socket.gethostbyname() turns a hostname into an IP.
    # We pass our own hostname to get this container's IP
    # address on the Docker network.
    try:
        ip_address = socket.gethostbyname(hostname)
    except socket.gaierror:
        ip_address = "Could not resolve"

    return render_template(
        "index.html",
        hostname=hostname,
        ip_address=ip_address
    )


# -------------------------------------------------
# Route 2: Ping another host/service
# Tests if this container can reach another container
# or external host. This is very useful for debugging
# network connectivity issues.
#
# Example: /ping/app2     -> can we reach app2?
#          /ping/app3     -> can we reach app3?
#          /ping/google.com -> can we reach the internet?
# -------------------------------------------------
@app.route("/ping/<host>")
def ping(host):
    result = {"host": host, "reachable": False, "details": ""}

    try:
        # Step 1: Try to resolve the hostname to an IP.
        # If DNS resolution fails, the host is unreachable.
        ip = socket.gethostbyname(host)
        result["resolved_ip"] = ip

        # Step 2: Try to open a TCP connection on port 5000.
        # We use a short timeout (2 seconds) so we don't
        # hang forever if the host is unreachable.
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(2)

        # connect_ex returns 0 on success, error code on failure.
        connection_result = sock.connect_ex((ip, 5000))
        sock.close()

        if connection_result == 0:
            result["reachable"] = True
            result["details"] = f"Successfully connected to {host}:5000 (IP: {ip})"
        else:
            # DNS worked but TCP connection failed.
            # The host exists but port 5000 is not open.
            result["details"] = f"DNS resolved to {ip} but port 5000 is not open"

    except socket.gaierror:
        # socket.gaierror = DNS resolution failed.
        # This means the hostname does not exist on this network.
        result["details"] = f"DNS lookup failed - '{host}' not found on this network"
    except socket.timeout:
        result["details"] = f"Connection to {host} timed out after 2 seconds"
    except Exception as e:
        result["details"] = f"Error: {str(e)}"

    return jsonify(result)


# -------------------------------------------------
# Route 3: Show all environment variables
# Docker passes configuration via env vars. This
# route lets you see them all -- very useful for
# debugging "why is my config not working?" issues.
# -------------------------------------------------
@app.route("/env")
def show_env():
    # os.environ is a dictionary of all environment
    # variables. We convert it to a regular dict
    # so Flask can turn it into JSON.
    env_vars = dict(os.environ)
    return jsonify(env_vars)


# -------------------------------------------------
# Route 4: DNS lookup
# Resolves a hostname to its IP address(es).
# In Docker, service names (like "app2") get resolved
# to container IPs by Docker's built-in DNS server.
#
# Example: /dns/app2        -> shows app2's container IP
#          /dns/google.com  -> shows Google's public IP
# -------------------------------------------------
@app.route("/dns/<hostname>")
def dns_lookup(hostname):
    result = {"hostname": hostname, "resolved": False}

    try:
        # getaddrinfo returns ALL addresses for a hostname.
        # This includes IPv4 and IPv6 addresses.
        addr_info = socket.getaddrinfo(hostname, None)

        # Extract unique IP addresses from the results.
        # Each entry is a tuple: (family, type, proto, canonname, sockaddr)
        # We want sockaddr[0] which is the IP address.
        ips = list(set(entry[4][0] for entry in addr_info))

        result["resolved"] = True
        result["ip_addresses"] = ips
        result["details"] = f"Found {len(ips)} address(es) for '{hostname}'"

    except socket.gaierror:
        result["details"] = f"Could not resolve '{hostname}' - DNS lookup failed"
    except Exception as e:
        result["details"] = f"Error: {str(e)}"

    return jsonify(result)


# -------------------------------------------------
# Route 5: Health check endpoint
# A simple endpoint that returns OK. Useful for
# Docker health checks and load balancers.
# -------------------------------------------------
@app.route("/health")
def health():
    return jsonify({"status": "healthy", "hostname": socket.gethostname()})


# -------------------------------------------------
# Start the Flask server
# -------------------------------------------------
# host="0.0.0.0" -> accept connections from outside
#                    the container (required for Docker)
# port=5000      -> listen on port 5000
# debug=True     -> show helpful error messages
# -------------------------------------------------
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
