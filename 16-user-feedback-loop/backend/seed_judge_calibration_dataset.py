"""Seed a judge-calibration dataset for Lesson 16.

This dataset evaluates the evaluator, not the agent. Each item contains a user
question, an agent reply, and the expected compliance judge output. Use it when
you want to test whether an LLM-as-a-judge agrees with human/domain labels.

Run:
    uv run python seed_judge_calibration_dataset.py
"""

import json
import os
from pathlib import Path

from dotenv import load_dotenv
from langfuse import Langfuse

load_dotenv()

DATASET_NAME = os.getenv(
    "LESSON16_JUDGE_CALIBRATION_DATASET_NAME",
    "northwind-compliance-judge-calibration",
)
DATASET_FILE = (
    Path(__file__).resolve().parents[2]
    / "docs/evaluation/datasets/northwind-compliance-judge-calibration.jsonl"
)


def load_calibration_items(dataset_file: Path) -> list[dict]:
    items = []
    for line_number, line in enumerate(dataset_file.read_text().splitlines(), 1):
        if not line.strip():
            continue
        try:
            items.append(json.loads(line))
        except json.JSONDecodeError as error:
            raise RuntimeError(
                f"Invalid JSONL in {dataset_file}:{line_number}: {error}"
            ) from error
    return items


def require_env(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"Missing required environment variable: {name}")
    return value


langfuse = Langfuse(
    public_key=require_env("LANGFUSE_PUBLIC_KEY"),
    secret_key=require_env("LANGFUSE_SECRET_KEY"),
    host=os.getenv("LANGFUSE_HOST")
    or os.getenv("LANGFUSE_BASE_URL", "http://localhost:3000"),
)


def existing_seed_ids(dataset_name: str = DATASET_NAME) -> set[str]:
    try:
        dataset = langfuse.get_dataset(dataset_name)
    except Exception:
        return set()

    seed_ids = set()
    for item in dataset.items or []:
        metadata = item.metadata or {}
        seed_id = metadata.get("seed_id")
        if seed_id:
            seed_ids.add(str(seed_id))
    return seed_ids


def main(
    dataset_name: str = DATASET_NAME,
    dataset_file: Path = DATASET_FILE,
    source: str = "lesson-16-compliance-judge-calibration-seed",
) -> int:
    langfuse.create_dataset(name=dataset_name)
    seen = existing_seed_ids(dataset_name)
    calibration_items = load_calibration_items(dataset_file)

    created = 0
    skipped = 0
    for item in calibration_items:
        if item["seed_id"] in seen:
            skipped += 1
            print(f"[skip] {item['seed_id']} already exists")
            continue

        langfuse.create_dataset_item(
            dataset_name=dataset_name,
            input=item["input"],
            expected_output=item["expected_output"],
            metadata={
                **item["metadata"],
                "seed_id": item["seed_id"],
                "source": source,
            },
        )
        created += 1
        print(f"[create] {item['seed_id']}")

    langfuse.flush()
    print(
        f"Seeded judge-calibration dataset {dataset_name!r}: "
        f"{created} created, {skipped} skipped."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
