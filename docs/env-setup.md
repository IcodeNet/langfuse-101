# Environment Setup

Every example reads its credentials from a local `.env` file. Create one inside
the example folder by copying its template:

```bash
cp .env.example .env
```

Then fill in the two sets of keys below.

The local Langfuse app runs from self-hosted v3 Docker images. The Python lessons
pin the Langfuse Python SDK to `4.14.0`; use Python 3.12 so the examples and
lockfiles match.

## 1. Langfuse keys (local)

1. Start the local stack: `cd 00b-langfuse-local-setup && docker compose up -d`.
2. Open <http://localhost:3000> and create a local account.
3. Create an **Organization**, then a **Project**.
4. Go to **Project Settings → API Keys → Create**, and copy the pair:

```
LANGFUSE_PUBLIC_KEY=pk-lf-...
LANGFUSE_SECRET_KEY=sk-lf-...
LANGFUSE_HOST=http://localhost:3000
```

## 2. Azure AI Foundry keys (model URL + key)

In the Azure AI Foundry portal, open your deployed model. The **target URI** and
**key** are shown here:

![Where to find the Foundry model URL and key](images/foundry-keys-location.png)

Map them into `.env`:

```
AZURE_OPENAI_API_KEY=<the key from Foundry>
AZURE_OPENAI_BASE_URL=https://<resource>.openai.azure.com/openai/v1
AZURE_OPENAI_MODEL=<your deployment name>
```

Notes:
- `AZURE_OPENAI_BASE_URL` must be the **Azure OpenAI resource** endpoint ending
  in `/openai/v1` — not a Foundry *project* endpoint (`*.services.ai.azure.com`).
- `AZURE_OPENAI_MODEL` is the **deployment name** you gave the model, not the
  base model family.
- Some older examples or notes may say `AZURE_OPENAI_ENDPOINT`. Prefer
  `AZURE_OPENAI_BASE_URL` in this course unless a lesson-specific `.env.example`
  says otherwise.

## 3. Optional Anthropic key

Lesson `05-llm-instrumentation` includes Anthropic examples. Add this only when
running those scripts:

```ini
ANTHROPIC_API_KEY=<your Anthropic key>
ANTHROPIC_MODEL=claude-sonnet-4-5
```

## 4. Verify env loading

From a lesson folder after filling `.env`:

```bash
uv sync
uv run python -c "import os; from dotenv import load_dotenv; load_dotenv(); print(os.getenv('LANGFUSE_HOST'))"
```

Expected output for local lessons:

```text
http://localhost:3000
```

## Never commit `.env`

`.env` files are gitignored. Only the `.env.example` templates are committed.
Lesson `01-minimal-span` only needs the Langfuse keys (it makes no LLM call).
