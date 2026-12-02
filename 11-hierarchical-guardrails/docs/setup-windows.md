# Setup on Windows 11

Instructions to run both examples (`python-ex/` and `node-ex/`) on Windows 11.

You can use **native Windows (PowerShell)** or **WSL2 (Ubuntu)**. Native is the
simplest; WSL is recommended if you prefer a Linux toolchain.

> All commands below are for **PowerShell** unless noted. Run them from the
> repository root (`11-hierarchical-guardrails/`).

---

## 1. Prerequisites

Install [Git](https://git-scm.com/download/win), then clone the repository:

```powershell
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

```powershell
winget install --id=astral-sh.uv -e
# or, without winget:
# powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

Close and reopen PowerShell so `uv` is on your PATH, then:

```powershell
cd python-ex
Copy-Item .env.example .env    # then edit .env with your credentials
uv sync                        # creates .venv and installs dependencies
uv run python main.py
```

No manual activation step is needed; `uv run` uses the project environment
automatically.

---

## 3. Node example (`node-ex/`)

**Install Node.js LTS (v20+):**

```powershell
winget install --id=OpenJS.NodeJS.LTS -e
# or use nvm-windows: https://github.com/coreybutler/nvm-windows
#   nvm install lts
#   nvm use lts
```

Close and reopen PowerShell so `node` and `npm` are on your PATH, then:

```powershell
cd node-ex
Copy-Item .env.example .env    # then edit .env with your credentials
npm install
npm run build                  # bundle src -> dist with tsup
npm start                      # runs node dist/main.js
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

## 5. Using WSL2 instead (recommended for a Linux toolchain)

If you develop inside WSL2 (e.g. `\\wsl$\Ubuntu\home\<you>\...`), install the
toolchain **inside WSL** — do not rely on the Windows `node`/`npm` on the PATH,
because the Windows binaries under `/mnt/c/...` cannot operate on WSL
(`/home/...`) paths and will fail.

```bash
# uv (Linux)
curl -LsSf https://astral.sh/uv/install.sh | sh

# Node LTS via nvm (Linux, user-space, no sudo)
curl -o- https://raw.githubusercontent.com/nvm-sh/nvm/v0.40.1/install.sh | bash
# restart the shell, then:
nvm install --lts

# If you hit "SSL certificate problem" on curl, install CA certs first:
#   sudo apt-get update && sudo apt-get install -y ca-certificates
```

If `raw.githubusercontent.com` is blocked on your network (the nvm installer
lives there), install Node from the official tarball on `nodejs.org` instead —
no GitHub or sudo required:

```bash
NODE_VER=v22.20.0
wget -q "https://nodejs.org/dist/${NODE_VER}/node-${NODE_VER}-linux-x64.tar.xz" -O /tmp/node.tar.xz
mkdir -p "$HOME/.local/node"
tar -xf /tmp/node.tar.xz -C "$HOME/.local/node" --strip-components=1
echo 'export PATH="$HOME/.local/node/bin:$PATH"' >> ~/.bashrc && source ~/.bashrc
node --version && npm --version
```

Whichever method you use, verify the **Linux** Node wins on PATH (not the Windows
one leaking in via `/mnt/c/...`) before installing dependencies:

```bash
which node   # must be under your home dir, NOT /mnt/c/Program Files/nodejs/...
```

Then follow the Python and Node steps above using the WSL shell.

---

## 6. Troubleshooting

**`SSL certificate problem: unable to get local issuer certificate`**
(common in WSL or behind a corporate TLS-inspection proxy):

- In WSL, install/refresh the CA bundle:
  ```bash
  sudo apt-get update && sudo apt-get install -y ca-certificates && sudo update-ca-certificates
  ```
- If your network injects its own root CA, point the tools at it:
  ```bash
  export NODE_EXTRA_CA_CERTS=/path/to/corp-root-ca.crt
  npm config set cafile /path/to/corp-root-ca.crt
  ```
- Native Windows installs via `winget` use the Windows certificate store and are
  usually unaffected.

**`npm error ... MODULE_NOT_FOUND` with a `C:\...` path while inside WSL:**
you're running the *Windows* `npm` against a Linux (`/home/...`) path. Install
Node inside WSL (section 5) and confirm the Linux binary wins on PATH:

```bash
which node    # should be under ~/.nvm/... not /mnt/c/...
```

**`node` / `npm` / `uv` not found after install:** close and reopen the terminal
(or `source ~/.bashrc`) so PATH updates take effect.

---

See the [root README](../README.md) for what the examples do.
