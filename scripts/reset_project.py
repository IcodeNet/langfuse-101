#!/usr/bin/env python3
"""reset_project.py — Full reset of a local Langfuse project to a clean state.

Deletes everything created by the course examples:
  • Traces (and their observations / scores by cascade)
  • Standalone scores
  • Prompts
  • Datasets, dataset items, and dataset runs
    • Learner-created score configs (archived; core lesson configs are kept)
    • ClickHouse analytics/event rows backing Langfuse dashboards

The project itself and its API credentials are left intact.

Usage
-----
    cd /home/byron/langfuse-course
    uv run --with requests python scripts/reset_project.py

    # Then re-run any example:
    cd 04-basic-tracing && uv run python 01_simple_trace.py
"""

import os
import subprocess
import sys
from pathlib import Path

# ---------------------------------------------------------------------------
# Load credentials from the nearest .env  (02-trace-openai-call is reliable).
# ---------------------------------------------------------------------------
env_path = Path(__file__).parent.parent / "02-trace-openai-call" / ".env"
if env_path.exists():
    for line in env_path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = k.strip()
        v = v.strip().strip('"').strip("'")
        if k not in os.environ:
            os.environ[k] = v

import requests
from requests.auth import HTTPBasicAuth

HOST = "http://localhost:3000"
PK = os.environ.get("LANGFUSE_PUBLIC_KEY", "")
SK = os.environ.get("LANGFUSE_SECRET_KEY", "")

if not PK or not SK:
    sys.exit("Missing LANGFUSE_PUBLIC_KEY or LANGFUSE_SECRET_KEY in .env")

auth = HTTPBasicAuth(PK, SK)


def _container_name(service: str, fallbacks: list[str]) -> str:
    override = os.environ.get(f"LANGFUSE_{service.upper()}_CONTAINER")
    if override:
        return override

    for candidate in fallbacks:
        result = subprocess.run(
            ["docker", "ps", "--filter", f"name={candidate}", "--format", "{{.Names}}"],
            capture_output=True,
            text=True,
        )
        names = [line.strip() for line in result.stdout.splitlines() if line.strip()]
        if names:
            return names[0]

    return fallbacks[0]


POSTGRES_CONTAINER = _container_name(
    "postgres",
    ["00b-langfuse-local-setup-postgres-1", "00-langfuse-local-setup-postgres-1"],
)
CLICKHOUSE_CONTAINER = _container_name(
    "clickhouse",
    ["00b-langfuse-local-setup-clickhouse-1", "00-langfuse-local-setup-clickhouse-1"],
)

totals: dict[str, int] = {}

PROTECTED_SCORE_CONFIG_NAMES = {
    "support_answer_quality",
    "user_feedback",
    "business-outcome",
    "answer_faithfulness",
    "regulatory_compliance",
    "tool_selection",
    "tool_call_accuracy",
    "tool_output_utilization",
}


def _delete_all_paged(resource: str, id_field: str, delete_url_fn) -> int:
    """Page through a LIST endpoint and DELETE every item. Returns count deleted."""
    deleted = 0
    errors = 0
    page = 1
    while True:
        r = requests.get(
            f"{HOST}/api/public/{resource}",
            params={"limit": 50, "page": page},
            auth=auth,
            timeout=15,
        )
        r.raise_for_status()
        body = r.json()
        items = body.get("data", [])
        if not items:
            break
        for item in items:
            item_id = item[id_field]
            dr = requests.delete(delete_url_fn(item_id), auth=auth, timeout=10)
            if dr.status_code in (200, 202, 204, 404):
                deleted += 1
            else:
                errors += 1
                print(f"  WARN: DELETE {item_id} → {dr.status_code} {dr.text[:80]}")
        meta = body.get("meta", {})
        total_pages = meta.get("totalPages", 1)
        if page >= total_pages:
            break
        page += 1
    if errors:
        print(f"  ({errors} errors)")
    return deleted


# ---------------------------------------------------------------------------
# 1. Traces  (cascade-deletes observations and trace-level scores)
# ---------------------------------------------------------------------------
print("── Traces ──────────────────────────────────────")
n = _delete_all_paged("traces", "id", lambda tid: f"{HOST}/api/public/traces/{tid}")
totals["traces"] = n
print(f"  deleted {n}")

# ---------------------------------------------------------------------------
# 2. Standalone scores  (any scores not already removed by trace cascade)
# ---------------------------------------------------------------------------
print("── Scores ──────────────────────────────────────")
n = _delete_all_paged("scores", "id", lambda sid: f"{HOST}/api/public/scores/{sid}")
totals["scores"] = n
print(f"  deleted {n}")

# ---------------------------------------------------------------------------
# 3. Prompts
# ---------------------------------------------------------------------------
print("── Prompts ─────────────────────────────────────")
deleted = 0
errors = 0
page = 1
while True:
    r = requests.get(
        f"{HOST}/api/public/v2/prompts",
        params={"limit": 50, "page": page},
        auth=auth,
        timeout=15,
    )
    r.raise_for_status()
    body = r.json()
    items = body.get("data", [])
    if not items:
        break
    for prompt in items:
        name = prompt["name"]
        dr = requests.delete(
            f"{HOST}/api/public/v2/prompts/{name}", auth=auth, timeout=10
        )
        if dr.status_code in (200, 204, 404) or dr.content == b"":
            deleted += 1
            print(f"  deleted prompt: {name}")
        else:
            errors += 1
            print(f"  WARN: DELETE prompt {name!r} → {dr.status_code} {dr.text[:80]}")
    meta = body.get("meta", {})
    if page >= meta.get("totalPages", 1):
        break
    page += 1
totals["prompts"] = deleted
print(f"  deleted {deleted}")

# ---------------------------------------------------------------------------
# 4. Datasets  (items and runs via public API, dataset record via SQL)
# ---------------------------------------------------------------------------
print("── Datasets ────────────────────────────────────")
dataset_names: list[str] = []
page = 1
while True:
    r = requests.get(
        f"{HOST}/api/public/datasets",
        params={"limit": 50, "page": page},
        auth=auth,
        timeout=15,
    )
    r.raise_for_status()
    body = r.json()
    items = body.get("data", [])
    if not items:
        break
    dataset_names.extend(d["name"] for d in items)
    meta = body.get("meta", {})
    if page >= meta.get("totalPages", 1):
        break
    page += 1

items_deleted = 0
runs_deleted = 0

for ds_name in dataset_names:
    # Delete all runs for this dataset
    r = requests.get(
        f"{HOST}/api/public/datasets/{ds_name}/runs",
        params={"limit": 100},
        auth=auth,
        timeout=15,
    )
    if r.ok:
        for run in r.json().get("data", []):
            run_name = run["name"]
            dr = requests.delete(
                f"{HOST}/api/public/datasets/{ds_name}/runs/{run_name}",
                auth=auth,
                timeout=10,
            )
            if dr.status_code in (200, 204, 404) or dr.ok:
                runs_deleted += 1

    # Delete all items for this dataset
    r = requests.get(
        f"{HOST}/api/public/datasets/{ds_name}/items",
        params={"limit": 100},
        auth=auth,
        timeout=15,
    )
    if r.ok:
        for item in r.json().get("data", []):
            dr = requests.delete(
                f"{HOST}/api/public/dataset-items/{item['id']}",
                auth=auth,
                timeout=10,
            )
            if dr.status_code in (200, 204, 404) or dr.ok:
                items_deleted += 1

print(
    f"  deleted {runs_deleted} runs, {items_deleted} items across {len(dataset_names)} datasets"
)

# Delete the dataset records themselves via SQL (no public DELETE endpoint)
if dataset_names:
    sql = "DELETE FROM datasets;"
    result = subprocess.run(
        [
            "docker",
            "exec",
            POSTGRES_CONTAINER,
            "psql",
            "-U",
            "postgres",
            "-d",
            "postgres",
            "-c",
            sql,
        ],
        capture_output=True,
        text=True,
    )
    if result.returncode == 0:
        print(f"  SQL: deleted {len(dataset_names)} dataset record(s)")
    else:
        print(f"  WARN: SQL dataset delete failed: {result.stderr.strip()}")

totals["datasets"] = len(dataset_names)

# ---------------------------------------------------------------------------
# 5. Score configs  (archive learner-created configs; keep lesson defaults)
# ---------------------------------------------------------------------------
print("── Score configs ───────────────────────────────")
archived_configs = 0
protected_configs = 0
page = 1
while True:
    r = requests.get(
        f"{HOST}/api/public/score-configs",
        params={"limit": 50, "page": page},
        auth=auth,
        timeout=15,
    )
    r.raise_for_status()
    body = r.json()
    items = body.get("data", [])
    if not items:
        break
    for config in items:
        if config.get("isArchived"):
            continue
        if config.get("name") in PROTECTED_SCORE_CONFIG_NAMES:
            protected_configs += 1
            continue
        dr = requests.patch(
            f"{HOST}/api/public/score-configs/{config['id']}",
            json={"isArchived": True},
            auth=auth,
            timeout=10,
        )
        if dr.status_code in (200, 204) or dr.ok:
            archived_configs += 1
        else:
            print(
                f"  WARN: archive score config {config.get('name')!r} → {dr.status_code} {dr.text[:80]}"
            )
    meta = body.get("meta", {})
    if page >= meta.get("totalPages", 1):
        break
    page += 1

totals["score_configs_archived"] = archived_configs
print(
    f"  archived {archived_configs} learner-created config(s), kept {protected_configs} core config(s)"
)

# ---------------------------------------------------------------------------
# 6. ClickHouse analytics/event tables
# ---------------------------------------------------------------------------
print("── ClickHouse analytics ───────────────────────")
clickhouse_tables = [
    "scores",
    "traces",
    "observations",
    "dataset_run_items",
    "dataset_run_items_rmt",
]
clickhouse_deleted = 0
for table in clickhouse_tables:
    result = subprocess.run(
        [
            "docker",
            "exec",
            CLICKHOUSE_CONTAINER,
            "clickhouse-client",
            "--query",
            f"TRUNCATE TABLE IF EXISTS {table}",
        ],
        capture_output=True,
        text=True,
    )
    if result.returncode == 0:
        clickhouse_deleted += 1
    else:
        print(f"  WARN: ClickHouse truncate {table} failed: {result.stderr.strip()}")

totals["clickhouse"] = clickhouse_deleted
print(f"  truncated {clickhouse_deleted}/{len(clickhouse_tables)} event table(s)")

# ---------------------------------------------------------------------------
# Summary
# ---------------------------------------------------------------------------
print()
print("═══════════════════════════════════════════════")
print("Langfuse reset complete. Everything was wiped:")
for key, val in totals.items():
    print(f"  {key:<12} {val}")
print("Start fresh — run your examples and refresh the UI.")
