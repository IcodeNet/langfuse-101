"""Seed the Lesson 16 dataset with stable Northwind examples.

Use this when a demo, workshop, or CI gate needs the `user-approved-responses`
dataset before anyone has clicked through the UI.

Run:
    uv run python seed_dataset.py
"""

import json
import os
from pathlib import Path

from dotenv import load_dotenv
from langfuse import Langfuse

load_dotenv()

DATASET_NAME = os.getenv("LESSON16_DATASET_NAME", "user-approved-responses")
DATASET_FILE = (
    Path(__file__).resolve().parents[2]
    / "docs/evaluation/datasets/northwind-agent-approved-responses.jsonl"
)


def load_seed_examples() -> list[dict]:
    examples = []
    for line_number, line in enumerate(DATASET_FILE.read_text().splitlines(), 1):
        if not line.strip():
            continue
        try:
            examples.append(json.loads(line))
        except json.JSONDecodeError as error:
            raise RuntimeError(
                f"Invalid JSONL in {DATASET_FILE}:{line_number}: {error}"
            ) from error
    return examples


def require_env(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"Missing required environment variable: {name}")
    return value


langfuse = Langfuse(
    public_key=require_env("LANGFUSE_PUBLIC_KEY"),
    secret_key=require_env("LANGFUSE_SECRET_KEY"),
    host=os.getenv("LANGFUSE_HOST", "http://localhost:3000"),
)


def existing_seed_ids() -> set[str]:
    try:
        dataset = langfuse.get_dataset(DATASET_NAME)
    except Exception:
        return set()

    seed_ids = set()
    for item in dataset.items or []:
        metadata = item.metadata or {}
        seed_id = metadata.get("seed_id")
        if seed_id:
            seed_ids.add(str(seed_id))
    return seed_ids


def main() -> int:
    langfuse.create_dataset(name=DATASET_NAME)
    seen = existing_seed_ids()
    seed_examples = load_seed_examples()

    created = 0
    skipped = 0
    for example in seed_examples:
        if example["seed_id"] in seen:
            skipped += 1
            print(f"[skip] {example['seed_id']} already exists")
            continue

        langfuse.create_dataset_item(
            dataset_name=DATASET_NAME,
            input=example["input"],
            expected_output=example["expected_output"],
            metadata={
                **example["metadata"],
                "seed_id": example["seed_id"],
                "source": "lesson-16-seed-dataset",
            },
        )
        created += 1
        print(f"[create] {example['seed_id']}")

    langfuse.flush()
    print(f"Seeded dataset {DATASET_NAME!r}: {created} created, {skipped} skipped.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
