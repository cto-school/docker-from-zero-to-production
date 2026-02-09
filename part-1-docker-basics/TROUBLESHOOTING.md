# Part 1: Troubleshooting Guide

> Something not working? Find your error below. Each entry has: the **exact error message**, what it means in **simple words**, and a **step-by-step fix**.

---

## Quick Error Lookup Table

| You see this error | Go to |
|---|---|
| `'docker' is not recognized` | [Error 1](#error-1-docker-is-not-recognized-windows) |
| `Cannot connect to the Docker daemon` | [Error 2](#error-2-docker-daemon-is-not-running) |
| `npipe:////./pipe/dockerDesktopLinuxEngine` | [Error 3](#error-3-npipe-connection-failed-windows) |
| `Hardware assisted virtualization` | [Error 4](#error-4-virtualization-not-enabled-windows) |
| `WSL 2 requires an update to its kernel` | [Error 5](#error-5-wsl-2-kernel-update-needed-windows) |
| `WSL 2 installation is incomplete` | [Error 6](#error-6-wsl-2-incomplete-windows) |
| `must be in the 'docker-users' group` | [Error 7](#error-7-docker-users-group-windows) |
| Docker Desktop stuck on "Starting..." | [Error 8](#error-8-docker-desktop-stuck-starting-windows) |
| `no matching manifest for windows/amd64` | [Error 9](#error-9-wrong-container-mode-windows) |
| VirtualBox/VMware conflict | [Error 10](#error-10-hyper-v--virtualbox--vmware-conflict-windows) |
| `permission denied...docker.sock` | [Error 11](#error-11-permission-denied-linux) |
| `Docker.app is damaged` or Rosetta error | [Error 12](#error-12-docker-damaged-or-rosetta-mac) |
| `pull access denied` or `image not found` | [Error 13](#error-13-image-not-found) |
| `Client.Timeout` or `no such host` | [Error 14](#error-14-network-timeout) |
| `port is already allocated` | [Error 15](#error-15-port-already-allocated) |
| `container name already in use` | [Error 16](#error-16-container-name-conflict) |
| `no space left on device` | [Error 17](#error-17-disk-full) |
| Docker commands hang / slow | [Error 18](#error-18-docker-hanging--slow) |
| Docker Desktop keeps crashing | [Error 19](#error-19-docker-desktop-crashing-windows) |

---

## WINDOWS ERRORS

---

### Error 1: `docker` is not recognized (Windows)

```
'docker' is not recognized as an internal or external command,
operable program or batch file.
```

**Means:** Docker is not installed, or Windows cannot find it in PATH.

**Fix:**

1. Search Start menu for "Docker Desktop". If not found → install it from [Section 5 of README](./README.md#5-install-docker)
2. If Docker Desktop IS installed → close terminal, open a **new** PowerShell, try again
3. Still failing → restart your computer
4. Still failing → uninstall Docker Desktop, restart, reinstall

---

### Error 2: Docker daemon is not running

**Linux/Mac:**
```
Cannot connect to the Docker daemon at unix:///var/run/docker.sock.
Is the docker daemon running?
```

**Windows:**
```
error during connect: in the default daemon configuration on Windows,
the docker client must be run with elevated privileges to connect
```

**Means:** Docker Engine is not started.

**Fix on Windows/Mac:**
1. Open **Docker Desktop** from Start menu
2. Wait 30-60 seconds for the green "Engine running" indicator
3. Then try your command again

**Fix on Linux:**
```bash
sudo systemctl start docker
sudo systemctl enable docker   # auto-start on boot
```

---

### Error 3: npipe connection failed (Windows)

```
failed to connect to the docker API at npipe:////./pipe/dockerDesktopLinuxEngine;
open //./pipe/dockerDesktopLinuxEngine: The system cannot find the file specified.
```

**Means:** Docker CLI is installed but Docker Desktop is **not running**.

**Fix:**
1. Open Docker Desktop → wait for green "Engine running"
2. If already open → right-click tray icon → **Restart**
3. If still failing → Settings → General → toggle **"Use the WSL 2 based engine"** → Apply & restart
4. Last resort → close Docker Desktop, open Task Manager, end all Docker processes, reopen

---

### Error 4: Virtualization not enabled (Windows)

```
Hardware assisted virtualization and data execution protection
must be enabled in the BIOS.
```

**Means:** Your CPU's virtualization feature is turned OFF in BIOS.

**Fix:**
1. Restart your computer
2. While restarting, press the BIOS key **repeatedly**:

   | Laptop Brand | BIOS Key |
   |---|---|
   | HP | F10 |
   | Dell | F2 |
   | Lenovo | F1 or F2 |
   | Asus | F2 or Del |
   | Acer | F2 or Del |
   | MSI | Del |

3. Navigate to **Advanced** or **Security** tab
4. Find **"Intel Virtualization Technology"** or **"Intel VT-x"** or **"SVM Mode"** (AMD)
5. Change to **Enabled**
6. Press **F10** to Save and Exit

**Verify:** Task Manager → Performance → CPU → should say **"Virtualization: Enabled"**

> Cannot find it? Search YouTube: "enable virtualization [your laptop model]"

---

### Error 5: WSL 2 kernel update needed (Windows)

```
WSL 2 requires an update to its kernel component.
```

**Fix:**
```powershell
# Run in PowerShell as Administrator:
wsl --update
```

If that fails → download manually from: **https://aka.ms/wsl2kernel**

Restart your computer after updating.

---

### Error 6: WSL 2 incomplete (Windows)

```
WSL 2 installation is incomplete.
```

**Fix:**
```powershell
# Run in PowerShell as Administrator:
wsl --install
wsl --set-default-version 2
wsl --update
```

Restart your computer.

**Verify:** `wsl --list --verbose` → VERSION column should say **2**.

---

### Error 7: docker-users group (Windows)

```
You are not allowed to use Docker, you must be in the "docker-users" group.
```

**Fix:**
```powershell
# Run in PowerShell as Administrator:
net localgroup docker-users "%USERNAME%" /add
```

Log out and log back in (or restart).

---

### Error 8: Docker Desktop stuck starting (Windows)

Docker Desktop shows "Starting the Docker Engine..." for 5+ minutes.

**Fix (try in order):**

1. **Quit and reopen:** Right-click tray icon → Quit → reopen
2. **Restart WSL:** `wsl --shutdown` (PowerShell as Admin) → wait 10 sec → reopen Docker
3. **Reset:** Docker Desktop → Settings → Troubleshoot → Reset to factory defaults
4. **Reinstall:** Uninstall → restart → install fresh

---

### Error 9: Wrong container mode (Windows)

```
no matching manifest for windows/amd64 in the manifest list entries
```

**Means:** Docker is in "Windows containers" mode but 99% of images are Linux.

**Fix:** Right-click Docker whale tray icon → **"Switch to Linux containers..."**

---

### Error 10: Hyper-V / VirtualBox / VMware conflict (Windows)

```
Raw-mode is unavailable courtesy of Hyper-V.
```

**Fix:**
- Make sure Docker Desktop uses **WSL 2 backend** (Settings → General → check "Use the WSL 2 based engine")
- Update VirtualBox to **6.1.28+** or VMware to **16.2+** (these versions support Hyper-V)

---

## LINUX ERRORS

---

### Error 11: Permission denied (Linux)

```
Got permission denied while trying to connect to the Docker daemon socket
```

**Fix:**
```bash
sudo usermod -aG docker $USER
# Log out and back in, then verify:
groups   # should include "docker"
```

Quick temporary fix: `newgrp docker`

---

## MAC ERRORS

---

### Error 12: Docker damaged or Rosetta (Mac)

**"Docker is damaged and can't be opened"** → You downloaded the wrong version (Intel vs Apple Silicon). Check: Apple logo → About This Mac → Chip.

**"You need to install Rosetta"** → Run:
```bash
softwareupdate --install-rosetta
```

---

## GENERAL ERRORS (ANY OS)

---

### Error 13: Image not found

```
pull access denied for my-app, repository does not exist
```

**Fix:**
1. Check for typos in image name (`helo-world` vs `hello-world`)
2. Search on https://hub.docker.com/ to confirm image exists
3. Check internet connection

---

### Error 14: Network timeout

```
net/http: request canceled while waiting for connection
(Client.Timeout exceeded while awaiting headers)
```

**Means:** No internet or Docker Hub is blocked.

**Fix:**
1. Check internet: `ping google.com`
2. If on college/company network → try mobile hotspot
3. If behind proxy → Docker Desktop → Settings → Resources → Proxies
4. Restart Docker Desktop and try again

---

### Error 15: Port already allocated

```
Bind for 0.0.0.0:8080 failed: port is already allocated
```

**Fix — use a different port:**
```bash
docker run -p 8081:80 my-app    # use 8081 instead of 8080
```

**Or find and stop what's using the port:**
```powershell
# Windows:
netstat -ano | findstr :8080
taskkill /PID <PID_number> /F
```

---

### Error 16: Container name conflict

```
Conflict. The container name "/my-container" is already in use
```

**Fix:**
```bash
docker rm my-container                              # remove old container
docker run --name my-container my-app               # now it works
```

---

### Error 17: Disk full

```
no space left on device
```

**Fix:**
```bash
docker system prune -a     # removes all unused images, containers, cache
docker system df            # check how much space Docker is using
```

---

### Error 18: Docker hanging / slow

**Fix (try in order):**
1. Right-click Docker tray icon → Quit → reopen
2. `wsl --shutdown` (Windows) → wait 10 sec → reopen Docker
3. Check RAM in Task Manager — close programs if above 90%
4. Docker Desktop → Settings → Resources → increase Memory

---

### Error 19: Docker Desktop crashing (Windows)

**Fix (try in order):**
1. `wsl --shutdown` → reopen Docker
2. Docker Desktop → Settings → Troubleshoot → **Reset to factory defaults**
3. Full reinstall: Uninstall → delete `C:\Users\<You>\AppData\Local\Docker` and `...\Roaming\Docker` → restart → reinstall

---

*Back to [Part 1 README](./README.md)*
