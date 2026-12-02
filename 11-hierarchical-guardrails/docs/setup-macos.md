# Setup on macOS

Instructions to run both examples (`python-ex/` and `node-ex/`) on macOS
(Apple Silicon or Intel).

> Run all commands from the repository root (`11-hierarchical-guardrails/`) in **Terminal**.

---

## 1. Prerequisites

Install [Homebrew](https://brew.sh/) if you don't have it:

```bash
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
```

Clone the repository:

```bash
git clone <repository-url>
cd 11-hierarchical-guardrails
```

### What the repo does and doesn't include

To keep it running the same on any machine, generated and secret files are **not**
committed — you recreate them with the steps below:

| Not committed (you generate it) | Committed and reproducible |
|---|---|
| `.env` (secrets) | `.env.example` (template) |
| `python-ex/.venv/` | `python-ex/pyproject.toml` + `uv.lock` (exact Python deps) |
| `node-ex/node_modules/`, `node-ex/dist/` | `node-ex/package.json` (pinned Node deps) |

`uv sync` recreates the Python env exactly from `uv.lock`; `npm install`
recreates the Node deps from `package.json` (writing a `package-lock.json` on
first run).

---

## 2. Python example (`python-ex/`)

The Python example uses [uv](https://docs.astral.sh/uv/) to manage the
environment.

**Install uv:**

```bash
brew install uv
# or, without Homebrew:
# curl -LsSf https://astral.sh/uv/install.sh | sh
```

Then:

```bash
cd python-ex
cp .env.example .env     # then edit .env with your credentials
uv sync                  # creates .venv and installs dependencies
uv run python main.py
```

No manual `source .venv/bin/activate` step is needed; `uv run` uses the
project environment automatically.

---

## 3. Node example (`node-ex/`)

**Install Node.js LTS (v20+):**

```bash
brew install node
# or use nvm (user-space, no sudo):
#   curl -o- https://raw.githubusercontent.com/nvm-sh/nvm/v0.40.1/install.sh | bash
#   nvm install --lts
```

Then:

```bash
cd node-ex
cp .env.example .env     # then edit .env with your credentials
npm install
npm run build            # bundle src -> dist with tsup
npm start                # runs node dist/main.js
```

For an iterative loop use `npm run dev` (tsup watch + re-run).

---

## 4. Environment variables

Fill in `.env` in each folder with the same credentials:

```
LANGFUSE_PUBLIC_KEY=
LANGFUSE_SECRET_KEY=
LANGFUSE_HOST=http://localhost:3000
AZURE_OPENAI_API_KEY=
AZURE_OPENAI_BASE_URL=https://<resource>.openai.azure.com/openai/v1
AZURE_OPENAI_MODEL=gpt-4o
```

---

## 5. Troubleshooting

**`node` / `npm` / `uv` not found after install:** open a new Terminal (or
`source ~/.zshrc`) so PATH updates take effect.

**`SSL certificate problem` behind a corporate TLS-inspection proxy:** point the
tools at your organisation's root CA:

```bash
export NODE_EXTRA_CA_CERTS=/path/to/corp-root-ca.pem
npm config set cafile /path/to/corp-root-ca.pem
```

**Apple Silicon:** Homebrew installs native `arm64` builds of Node and uv, which
is what you want; no extra steps needed.

---

See the [root README](../README.md) for what the examples do.
