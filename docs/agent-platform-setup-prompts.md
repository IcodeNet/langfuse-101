# Agent Prompts For Course Platform Setup

Use these prompts with Copilot, Claude, Cursor, or another coding agent when you want help preparing a machine to run the full Langfuse 101 course.

These prompts are written for an agent working in the repository. They tell the agent to use the course setup docs as the source of truth, verify each step, and avoid handling secrets directly.

They support the three course setup paths:

- Windows 11 with WSL2 and Ubuntu. Course commands should run inside the Ubuntu shell after WSL is installed.
- Native Ubuntu or Debian Linux.
- macOS with Homebrew plus Docker Desktop or OrbStack.

## Before You Start

Open the repository root in your editor. The agent should read these docs first:

- [00a-platform-setup/README.md](../00a-platform-setup/README.md)
- [00b-langfuse-local-setup/README.md](../00b-langfuse-local-setup/README.md)
- [docs/course-story.md](course-story.md)

Do not paste API keys, passwords, or tokens into chat. When a prompt asks for Langfuse or model-provider keys, type them directly into your local `.env` file or terminal.

## Prompt 1: Platform Readiness Audit

Use this first. It asks the agent to inspect your machine and tell you exactly what is missing before installing or changing anything.

```text
You are helping me prepare this repository to run the full Langfuse 101 course end to end.

Read 00a-platform-setup/README.md and 00b-langfuse-local-setup/README.md. Treat those files as the source of truth.

First, detect my OS and shell. Classify the setup as exactly one of these course-supported paths:
- Windows 11 with WSL2 and Ubuntu
- Native Ubuntu or Debian Linux
- macOS

If I am on Windows, confirm whether I am already inside the Ubuntu WSL shell. Course commands should run inside Ubuntu, not in PowerShell, except for the initial WSL install command.

Then check whether the required tools are installed and usable:
- git
- Python 3.12
- uv and uvx
- Node.js 20 LTS or newer
- npm
- Docker
- Docker Compose v2
- VS Code command-line launcher, if available

Run only safe read-only checks first, such as version commands and Docker status commands. Do not install anything until you show me a short gap report.

Return:
1. What is already ready.
2. What is missing or on the wrong version.
3. The exact next commands for my OS, copied from or consistent with the setup docs.
4. Any decision I must make, such as Docker Desktop vs OrbStack on macOS.
5. Any warning if I appear to be in the wrong shell for my OS path.

Do not ask me for secrets. Do not run destructive Docker commands such as docker compose down -v.
```

## Prompt 2: Install The Missing Platform Tools

Use this after Prompt 1, once you know what is missing.

```text
Continue preparing this machine for the full Langfuse 101 course.

Use the gap report from the previous step and the setup docs in 00a-platform-setup/README.md and 00b-langfuse-local-setup/README.md.

Use only the command family for my detected path:
- Windows 11: WSL setup may start in PowerShell, then all course commands run inside Ubuntu on WSL2.
- Linux: use apt-based Ubuntu/Debian commands from the setup guide.
- macOS: use Homebrew commands and ask me to choose Docker Desktop or OrbStack if needed.

Do not mix macOS, Linux, and Windows commands in the same install plan.

Install only the missing platform tools for my OS:
- git
- Python 3.12 and venv support
- uv and uvx
- Node.js 20 LTS or newer
- npm
- Docker and Docker Compose v2

After each install section, run the relevant verification command before moving on. Use the smallest safe command that proves the tool is usable, for example:
- python3.12 --version
- uv --version
- uvx --version
- node --version
- npm --version
- docker --version
- docker compose version

If a command asks for a password, stop and tell me to type it directly into the terminal. Do not ask me to paste passwords or API keys into chat.

Do not reset Docker data, delete volumes, rewrite shell profiles without showing the exact change, or modify unrelated files.

When finished, give me a short report with the commands that passed and any commands I still need to run manually.
```

## Prompt 3: Start Local Langfuse And Create Lesson Env Files

Use this when the platform tools are installed and you want the local Langfuse stack ready for lessons.

```text
Help me start the local Langfuse stack for the Langfuse 101 course and prepare lesson environment files.

Read 00b-langfuse-local-setup/README.md and the root README.md. Treat those files as the source of truth.

Run the safe setup path:
1. Go to 00b-langfuse-local-setup.
2. Run docker compose pull.
3. Run docker compose up -d.
4. Run docker compose ps and confirm the Langfuse web, worker, Postgres, Redis, ClickHouse, and MinIO services are running.
5. Tell me to open http://localhost:3000 and create a local organization/project.
6. Tell me exactly where to paste LANGFUSE_PUBLIC_KEY, LANGFUSE_SECRET_KEY, and LANGFUSE_HOST in lesson .env files, but do not ask me to paste key values into chat.

Do not run docker compose down -v. Do not delete local Langfuse data. If ports are already in use, show me the conflict and ask before stopping anything.

When the stack is running, verify one simple lesson setup by running:
cd 01-minimal-span
uv sync

Then tell me the next lesson command from that lesson README.
```

## Prompt 4: Full Course Smoke Test

Use this after local Langfuse is running and the first lesson `.env` file has valid local Langfuse keys.

```text
Run a smoke test that proves this machine can run the Langfuse 101 course path.

Use README.md, 00a-platform-setup/README.md, 00b-langfuse-local-setup/README.md, and docs/course-story.md as context.

Do not ask me to paste secrets into chat. If a lesson needs LANGFUSE_PUBLIC_KEY, LANGFUSE_SECRET_KEY, provider keys, or other secrets, tell me the exact local file to edit and wait for me to confirm it is ready.

Verify in this order:
1. Root course guide app:
   cd 00-course-guide
   npm install
   npm test
   npm run build

2. Local Langfuse stack:
   cd ../00b-langfuse-local-setup
   docker compose ps

3. First Python lesson:
   cd ../01-minimal-span
   uv sync
   uv run python main.py

4. Lesson 16 backend static readiness:
   cd ../16-user-feedback-loop/backend
   uv sync
   uv run python -m py_compile seed_dataset.py seed_calibration_traces.py tool_eval.py experiment.py judge_eval.py

5. Lesson 16 frontend static readiness:
   cd ../frontend
   npm install
   npm run build

Stop at the first real failure, explain what failed in simple English, and fix only setup-related problems. Do not change lesson behavior unless I explicitly ask.

At the end, report what is ready, what is unverified, and which lesson I should run next.
```

## What Good Looks Like

After these prompts succeed, you should have:

- The repository cloned outside slow mounted folders such as `/mnt/c/...` on WSL.
- Python 3.12, `uv`, Node 20+, npm, Docker, and Docker Compose available.
- Local Langfuse running at <http://localhost:3000>.
- A local Langfuse project with API keys copied into lesson `.env` files.
- The course guide tests and build passing.
- At least lesson 01 synced and ready to run.
- Lesson 16 backend and frontend dependencies installable.

Then continue with the course guide and follow the ladder from [docs/course-story.md](course-story.md) into platform setup, local Langfuse, and lesson 01.
