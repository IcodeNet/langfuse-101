# Langfuse — Local Setup

Need OS, Python, Node, Docker, or VS Code setup? Start with the [platform setup guide](../00a-platform-setup/).

## Concept introduced

Run Langfuse self-hosted on your machine so every lesson writes traces to a local project.
Docs: [Self-host Langfuse](https://langfuse.com/self-hosting), [Get Started with Tracing](https://langfuse.com/docs/observability/get-started).

For OS, Python, Node, VS Code, and IntelliSense setup, start with the learner
platform checklist: [`../00a-platform-setup`](../00a-platform-setup/).

This folder is a clone of the [Langfuse](https://github.com/langfuse/langfuse)
repository, used to run a **full Langfuse stack locally** with Docker Compose.
The other `lfNNN` examples in this course point at this local instance via
`LANGFUSE_HOST=http://localhost:3000`.

> The original Langfuse project README is kept as
> [`README.langfuse-upstream.md`](README.langfuse-upstream.md).

## Prerequisites

- **Docker** and **Docker Compose v2** — see [Platform Setup](#platform-setup) below.
- Ports free on `localhost`: `3000` (web), `3030` (worker), `8123`, `9000` (clickhouse), `5432` (postgres), `6379` (redis), `9090`, `9091` (minio).
- **git** (to clone this repo).

## 1. Start the stack

From this folder, bring everything up in the background:

```bash
docker compose pull
docker compose up -d
```

`docker compose pull` refreshes the self-hosted Langfuse v3 images before a class
or demo. The first run pulls images and may take a few minutes. It starts six
containers:

| Container | Image | Ports (host:container) |
|---|---|---|
| `langfuse-web` | `langfuse/langfuse:3` | `3000:3000` |
| `langfuse-worker` | `langfuse/langfuse-worker:3` | `3030:3030` |
| `clickhouse` | `clickhouse/clickhouse-server` | `8123:8123`, `9000:9000` |
| `minio` | `cgr.dev/chainguard/minio` | `9090:9000`, `9091:9001` |
| `postgres` | `postgres:17` | `5432:5432` |
| `redis` | `redis:7` | `6379:6379` |

## 2. Verify everything is running

```bash
docker compose ps
```

All services should show `running`. You should see something like this:

![Expected running containers](images/expected-containers.png)

You can also confirm which Langfuse image digest you are running:

```bash
docker compose images langfuse-web langfuse-worker
```

Run `docker compose pull && docker compose up -d` again when preparing a fresh
workshop to pick up current v3 patch images.

## 3. Open Langfuse

Open <http://localhost:3000>. On first launch:

1. Create a local user account (stored in your local Postgres).
2. Create an **Organization** and a **Project**.
3. Go to **Project Settings → API Keys** and create a key pair.
4. Copy the **public** and **secret** keys into the `.env` of whichever example
   you're running (see each example's `.env.example`):

   ```
   LANGFUSE_PUBLIC_KEY=pk-lf-...
   LANGFUSE_SECRET_KEY=sk-lf-...
   LANGFUSE_HOST=http://localhost:3000
   ```

## 4. Stop / reset

```bash
docker compose stop        # stop containers, keep data
docker compose down        # stop and remove containers, keep named volumes
docker compose down -v     # stop and DELETE all data (fresh start)
```

## Platform Setup

Pick your platform and follow the steps to get Docker and git ready, then
continue with [Step 1 — Start the stack](#1-start-the-stack) above.

---

### Windows 11 — WSL2 + Ubuntu

All course tooling runs inside **Ubuntu on WSL2** — no Docker Desktop licence
needed; you install Docker Engine directly inside the Linux environment.

#### 1 — Enable WSL2 and install Ubuntu

Open **PowerShell as Administrator** and run:

```powershell
wsl --install
```

This enables WSL2 and installs the latest Ubuntu LTS in one step. Reboot when
prompted, then open the **Ubuntu** app from the Start menu and create your Unix
username and password.

> Already have WSL2 but no Ubuntu? Run: `wsl --install -d Ubuntu`

#### 2 — Install Docker Engine inside Ubuntu

Inside the **Ubuntu** terminal:

```bash
# Add Docker's official GPG key and apt repository
sudo apt-get update
sudo apt-get install -y ca-certificates curl
sudo install -m 0755 -d /etc/apt/keyrings
sudo curl -fsSL https://download.docker.com/linux/ubuntu/gpg \
  -o /etc/apt/keyrings/docker.asc
sudo chmod a+r /etc/apt/keyrings/docker.asc

echo \
  "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] \
  https://download.docker.com/linux/ubuntu \
  $(. /etc/os-release && echo "$VERSION_CODENAME") stable" | \
  sudo tee /etc/apt/sources.list.d/docker.list > /dev/null

sudo apt-get update
sudo apt-get install -y docker-ce docker-ce-cli containerd.io \
  docker-buildx-plugin docker-compose-plugin

# Add your user to the docker group so you can run docker without sudo
sudo usermod -aG docker $USER
```

Apply the group change **without logging out** by running:

```bash
newgrp docker
```

> `newgrp docker` opens a new shell with the group active. All subsequent
> commands (including `docker run`) work immediately in that shell. Logging
> out and back in to Ubuntu has the same effect permanently.

Verify: `docker run --rm hello-world`

#### 3 — Auto-start the Docker daemon

WSL2 does not run systemd by default on older Ubuntu versions. If `docker ps`
fails, start the daemon manually:

```bash
sudo service docker start
```

To start it automatically on every WSL2 session, add this to `~/.bashrc`:

```bash
# Auto-start Docker in WSL2
if ! pgrep -x dockerd > /dev/null; then
  sudo service docker start &>/dev/null
fi
```

Then reload: `source ~/.bashrc`

> **Ubuntu 22.04+ with systemd enabled:** `sudo systemctl enable --now docker`
> is all you need — skip the `.bashrc` workaround.

#### 4 — Clone the course repo

Keep files **inside the WSL2 filesystem** (`~/…`), not under `/mnt/c/` — Docker
volume mounts are significantly slower from the Windows NTFS filesystem.

```bash
cd ~
git clone https://github.com/IcodeNet/langfuse-101.git langfuse-course
cd langfuse-course/00b-langfuse-local-setup
```

Ports exposed inside WSL2 (e.g. `localhost:3000`) are **automatically forwarded**
to the same port in your Windows browser — no extra configuration needed.

---

### macOS

#### 1 — Install Homebrew (if not already installed)

```bash
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
```

Follow the printed instructions to add Homebrew to your `PATH`.

#### 2 — Install Docker

The simplest option is **Docker Desktop** (free for personal use):

```bash
brew install --cask docker
open /Applications/Docker.app
```

Wait for the whale icon in the menu bar to show "Docker Desktop is running".

> **Prefer a CLI-only approach?** Use [OrbStack](https://orbstack.dev) (free for
> personal use, faster than Docker Desktop):
> `brew install orbstack` — it starts automatically and needs no extra steps.

#### 3 — Install git (if not already installed)

```bash
brew install git
```

(Alternatively, running any `git` command prompts macOS to install Xcode
Command Line Tools, which includes git.)

#### 4 — Clone the course repo

```bash
cd ~
git clone https://github.com/IcodeNet/langfuse-101.git langfuse-course
cd langfuse-course/00b-langfuse-local-setup
```

---

### Linux (native)

#### 1 — Install Docker Engine

The commands below are for **Ubuntu/Debian**. For other distros see
[docs.docker.com/engine/install](https://docs.docker.com/engine/install/).

```bash
sudo apt-get update
sudo apt-get install -y ca-certificates curl
sudo install -m 0755 -d /etc/apt/keyrings
sudo curl -fsSL https://download.docker.com/linux/ubuntu/gpg \
  -o /etc/apt/keyrings/docker.asc
sudo chmod a+r /etc/apt/keyrings/docker.asc

echo \
  "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] \
  https://download.docker.com/linux/ubuntu \
  $(. /etc/os-release && echo "$VERSION_CODENAME") stable" | \
  sudo tee /etc/apt/sources.list.d/docker.list > /dev/null

sudo apt-get update
sudo apt-get install -y docker-ce docker-ce-cli containerd.io \
  docker-buildx-plugin docker-compose-plugin

# Add your user to the docker group, then enable Docker on boot
sudo usermod -aG docker $USER
sudo systemctl enable --now docker
```

Apply the group change **without logging out** by running:

```bash
newgrp docker
```

Verify: `docker run --rm hello-world`

#### 2 — Clone the course repo

```bash
cd ~
git clone https://github.com/IcodeNet/langfuse-101.git langfuse-course
cd langfuse-course/00b-langfuse-local-setup
```

---

## Updating the vendored Langfuse source

The `00b-langfuse-local-setup/` folder is a vendored snapshot of the upstream
[langfuse/langfuse](https://github.com/langfuse/langfuse) repository. To sync
it with the latest upstream release, run from the repo root:

```bash
./scripts/update-langfuse.sh
```

The script will:
1. Shallow-clone the latest upstream into a temp directory.
2. Sync all files into `00b-langfuse-local-setup/`, **preserving** the
   course-specific `README.md` and `images/`.
3. Refresh `README.langfuse-upstream.md` with the new upstream README.
4. Print a `git diff --stat` summary for review.

Review the diff, then commit:

```bash
git add 00b-langfuse-local-setup/
git commit -m "chore: update vendored Langfuse to <version>"
```

> The Docker images (`langfuse/langfuse:3`, `langfuse-worker:3`) are versioned
> independently. To pull the latest images without updating source files:
> `docker compose pull && docker compose up -d`

---

## Troubleshooting

- **Port already in use:** find and stop whatever owns the port, or remap it.

  Find what is using a port (e.g. `3000`):
  ```bash
  # Linux / WSL2 / macOS
  sudo lsof -i :3000
  # or
  sudo ss -tlnp | grep 3000
  ```
  Kill the process by PID shown above:
  ```bash
  sudo kill <PID>
  ```
  Or, to remap the port permanently, edit [`docker-compose.yml`](docker-compose.yml)
  and change the **host** side of the mapping (left of the `:`):
  ```yaml
  # change 3000 → 3001 on the host, container still uses 3000 internally
  ports:
    - "3001:3000"
  ```
  Then update `LANGFUSE_HOST=http://localhost:3001` in your `.env` files.
- **`langfuse-web` unhealthy on first boot:** it waits for Postgres/ClickHouse
  migrations — give it a minute, then `docker compose logs -f langfuse-web`.
- **Reset a broken stack:** `docker compose down -v && docker compose up -d`
  (this wipes all local Langfuse data).
- **WSL2 — `Cannot connect to Docker daemon`:** run `sudo service docker start`
  and make sure your user is in the `docker` group (`groups $USER`).
