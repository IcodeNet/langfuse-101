"""Seed the Lesson 16 tone judge-calibration dataset from JSONL.

Run:
    uv run python seed_tone_judge_calibration_dataset.py
"""

from pathlib import Path

from seed_judge_calibration_dataset import main as seed_judge_calibration_dataset

DATASET_NAME = "northwind-tone-judge-calibration"
DATASET_FILE = (
    Path(__file__).resolve().parents[2]
    / "docs/evaluation/datasets/northwind-tone-judge-calibration.jsonl"
)


if __name__ == "__main__":
    raise SystemExit(
        seed_judge_calibration_dataset(
            dataset_name=DATASET_NAME,
            dataset_file=DATASET_FILE,
            source="lesson-16-tone-judge-calibration-seed",
        )
    )
