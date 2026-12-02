# 000 · Platform Setup

Use this once before running the lessons. It is the learner-facing setup checklist for Windows WSL2/Ubuntu, native Linux, and macOS.

## Version baseline

These versions are the course baseline at the time of these changes: 2026-07-15.

| Tool | Course baseline | Why it matters |
|---|---:|---|
| Python | 3.12 | All Python lesson `pyproject.toml` files declare `requires-python = ">=3.12"`. |
| `uv` / `uvx` | Latest stable | Creates per-lesson virtual environments and respects each lesson lockfile. |
| Langfuse Python SDK | 4.14.0 | Python lessons pin `langfuse==4.14.0` so examples use one SDK surface. |
| Langfuse JS SDK | 5.9.1 family | Lesson 11 TypeScript uses `@langfuse/client`, `@langfuse/otel`, and `@langfuse/tracing` `^5.9.1`. |
| Local Langfuse app | Self-hosted v3 Docker images | `00b-langfuse-local-setup/docker-compose.yml` runs `langfuse/langfuse:3` and `langfuse/langfuse-worker:3`. |
| Node.js | 20 LTS or newer | Required for lesson 11 TypeScript and lesson 16 React/Vite frontend. |
| Docker Compose | v2 plugin | Runs local Langfuse, Postgres, Redis, ClickHouse, and MinIO. |
| Git | Current stable | Clones the repo and lets learners compare changes. |

Do not use the Node 24 requirement inside `00b-langfuse-local-setup/package.json` as the course baseline. That folder contains the upstream Langfuse source tree; learners run it through Docker Compose and do not build Langfuse from source.

## Windows 11 with WSL2 and Ubuntu

All commands for this course should run inside Ubuntu on WSL2.

1. Open PowerShell as Administrator and install WSL2:

   ```powershell
   wsl --install -d Ubuntu
   ```

2. Open the **Ubuntu** app from the Windows Start menu. On first launch,
   Ubuntu asks for a new UNIX username and password. This is your Linux user
   inside WSL; it can be different from your Windows username. When the prompt
   ends at something like `yourname@COMPUTER:~$`, you are in your Ubuntu home
   directory.

3. Install Git, then clone the course inside the Ubuntu home directory:

   ```bash
   sudo apt-get update
   sudo apt-get install -y git
   cd ~
   git clone https://github.com/IcodeNet/langfuse-101.git langfuse-course
   cd langfuse-course
   ```

   Keep the repo under `~/langfuse-course`, not under `/mnt/c/...`. Docker and
   Python environments are much faster and less error-prone from the WSL Linux
   filesystem.

4. Install Python 3.12 helpers and curl:

   ```bash
   sudo apt-get update
   sudo apt-get install -y curl ca-certificates software-properties-common
   sudo add-apt-repository -y ppa:deadsnakes/ppa
   sudo apt-get update
   sudo apt-get install -y python3.12 python3.12-venv
   ```

5. Install `uv`:

   ```bash
   curl -LsSf https://astral.sh/uv/install.sh | sh
   echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.bashrc
   source ~/.bashrc
   uv --version
   uvx --version
   ```

6. Install Node.js 20 LTS with `nvm`:

   ```bash
   curl -o- https://raw.githubusercontent.com/nvm-sh/nvm/v0.40.3/install.sh | bash
   source ~/.bashrc
   nvm install 20
   nvm use 20
   node --version
   npm --version
   ```

7. Install Docker Engine inside Ubuntu using the steps in [00b-langfuse-local-setup](../00b-langfuse-local-setup/README.md#windows-11--wsl2--ubuntu).

Windows browsers can open `http://localhost:3000` even though Langfuse runs inside WSL2.

## Native Ubuntu or Debian Linux

```bash
sudo apt-get update
sudo apt-get install -y git curl ca-certificates software-properties-common
sudo add-apt-repository -y ppa:deadsnakes/ppa
sudo apt-get update
sudo apt-get install -y python3.12 python3.12-venv
curl -LsSf https://astral.sh/uv/install.sh | sh
```

Install Node 20 LTS with `nvm`:

```bash
curl -o- https://raw.githubusercontent.com/nvm-sh/nvm/v0.40.3/install.sh | bash
source ~/.bashrc
nvm install 20
nvm use 20
```

Install Docker Engine using [00b-langfuse-local-setup](../00b-langfuse-local-setup/README.md#linux-native), then clone the repo.

## macOS

```bash
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
brew install git uv node@20
```

Add Node 20 to your shell if Homebrew asks you to. Then install Docker Desktop or OrbStack using [00b-langfuse-local-setup](../00b-langfuse-local-setup/README.md#macos), and clone the repo.

## Start local Langfuse

Before running any lesson:

```bash
cd 00b-langfuse-local-setup
docker compose pull
docker compose up -d
docker compose ps
```

`docker compose pull` keeps the local Langfuse v3 images current at the time you run the course. `docker compose ps` should show web, worker, Postgres, Redis, ClickHouse, and MinIO running. Open <http://localhost:3000>, create a project, and copy the API keys into each lesson `.env` file.

If ports are already in use, stop local services or containers that use `3000`, `3030`, `8123`, `9000`, `5432`, `6379`, `9090`, or `9091` before starting Langfuse.

## VS Code setup

Open the repository root in VS Code from the same shell where your tools are installed:

```bash
cd ~/langfuse-course
code .
```

Install the recommended extensions when VS Code prompts you. The root `.vscode/extensions.json` recommends Python, Pylance, Ruff, Docker, dotenv, ESLint, Prettier, and GitHub Copilot extensions.

For Python IntelliSense:

1. Open the lesson folder you are working in.
2. Run `uv sync`.
3. In VS Code, run **Python: Select Interpreter**.
4. Select that lesson's `.venv/bin/python`.

Each lesson owns its dependencies. Switching lessons may require selecting a different `.venv` interpreter.

For TypeScript/React IntelliSense:

```bash
cd 11-hierarchical-guardrails/node-ex
npm install
# or:
cd ../../16-user-feedback-loop/frontend
npm install
```

VS Code uses the workspace TypeScript and package metadata after `npm install`.

## Quick verification

```bash
python3.12 --version
uv --version
uvx --version
node --version
npm --version
docker compose version
```

Then verify one Python lesson:

```bash
cd 01-minimal-span
uv sync
cp .env.example .env
# Fill LANGFUSE_PUBLIC_KEY, LANGFUSE_SECRET_KEY, LANGFUSE_HOST
uv run python main.py
```

Open Langfuse and confirm a trace from lesson 01 appears.
