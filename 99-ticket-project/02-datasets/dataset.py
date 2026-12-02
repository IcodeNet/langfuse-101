"""Langfuse dataset management: create, seed, and retrieve dataset items.

Concept: Datasets.
A Langfuse dataset is a named, versioned collection of (input, expected_output)
pairs stored on the server.  Running your pipeline against a dataset creates a
"dataset run" that is permanently linked to those inputs, letting you compare
runs side-by-side in the UI as you iterate on prompts or models.

Key operations:
  langfuse.get_dataset(name)           — fetch an existing dataset
  langfuse.create_dataset(name=...)    — create a new named dataset
  langfuse.create_dataset_item(...)    — add one (input, expected_output) pair
  item.link(observation, run_name=...) — attach a trace to a dataset item run

Docs: https://langfuse.com/docs/datasets/python-cookbook
"""

from langfuse import Langfuse
from tickets import TICKETS

DATASET_NAME = "support-tickets-v1"


def get_or_seed_dataset(langfuse: Langfuse):
    """Return the dataset, creating and seeding it on first run.

    Concept: Idempotent dataset setup.
    We check whether the dataset already exists before creating it so that
    re-runs don't duplicate items.  Production pipelines typically seed once
    and then only add new items when the evaluation set grows.
    Docs: https://langfuse.com/docs/datasets/python-cookbook#create-a-dataset
    """
    try:
        # ── Fetch existing dataset ────────────────────────────────────────────
        # Concept: get_dataset — retrieve a named dataset by name.
        # Docs: https://langfuse.com/docs/datasets/python-cookbook
        dataset = langfuse.get_dataset(DATASET_NAME)
        print(
            f"[dataset]  using existing '{DATASET_NAME}' ({len(dataset.items)} items)"
        )
        return dataset
    except Exception:
        pass  # dataset does not exist yet — create and seed it below

    # ── Create the dataset ────────────────────────────────────────────────────
    # Concept: create_dataset — register a named, versioned evaluation set.
    # Docs: https://langfuse.com/docs/datasets/python-cookbook#create-a-dataset
    langfuse.create_dataset(
        name=DATASET_NAME,
        description="Support tickets for automated pipeline evaluation",
    )

    # ── Seed with items ───────────────────────────────────────────────────────
    # Concept: Dataset items — each item is one (input, expected_output) pair.
    # expected_output is optional but enables automatic accuracy evaluation.
    # Docs: https://langfuse.com/docs/datasets/python-cookbook#create-dataset-items
    for ticket in TICKETS:
        langfuse.create_dataset_item(
            dataset_name=DATASET_NAME,
            input=ticket,
            expected_output={"category": ticket["expected_category"]},
            metadata={"priority": ticket["priority"], "channel": ticket["channel"]},
        )

    print(f"[dataset]  created '{DATASET_NAME}' with {len(TICKETS)} items")
    return langfuse.get_dataset(DATASET_NAME)
