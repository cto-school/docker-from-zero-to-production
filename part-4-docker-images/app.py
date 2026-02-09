# -------------------------------------------------
# Part 4: Docker Images Deep Dive
# A simple Python script to run inside a container.
# This is NOT a web app (no Flask yet).
# -------------------------------------------------

import os
import sys
from datetime import datetime


def main():
    """Main function that prints useful info about our container."""

    # 1. Greeting
    print("=" * 50)
    print("  Hello from Docker Image Deep Dive!")
    print("=" * 50)
    print()

    # 2. Current date and time
    now = datetime.now()
    print(f"Current Date & Time : {now.strftime('%Y-%m-%d %H:%M:%S')}")
    print()

    # 3. Python version
    print(f"Python Version      : {sys.version}")
    print()

    # 4. List files in the current directory
    print("Files in current directory (/app):")
    print("-" * 40)
    for item in sorted(os.listdir(".")):
        # Show whether each item is a file or a folder
        if os.path.isdir(item):
            print(f"  [DIR]  {item}")
        else:
            # Show file size in bytes
            size = os.path.getsize(item)
            print(f"  [FILE] {item} ({size} bytes)")
    print()

    # 5. Read config.txt if it exists
    config_file = "config.txt"
    if os.path.exists(config_file):
        print(f"Reading {config_file}:")
        print("-" * 40)
        with open(config_file, "r") as f:
            for line in f:
                line = line.strip()
                # Skip empty lines and comments
                if line and not line.startswith("#"):
                    print(f"  {line}")
        print()
    else:
        print(f"No {config_file} found. Skipping config.\n")

    print("=" * 50)
    print("  Container is running successfully!")
    print("=" * 50)


if __name__ == "__main__":
    main()
