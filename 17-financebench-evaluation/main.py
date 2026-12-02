"""Lesson 17: FinanceBench prompt/model evaluation with Langfuse datasets.

This lesson turns the public Patronus AI FinanceBench sample into a Langfuse
experiment table for comparing prompt and model candidates.

Commands:
  uv run python main.py seed
  uv run python main.py run
  uv run python main.py run --ci

The default input is the 150-row open-source FinanceBench sample from the
Patronus GitHub repository. FINANCEBENCH_LIMIT defaults to 10 so local learners
can see the loop quickly before running the whole public sample.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import ssl
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Sequence
from urllib.request import urlopen

import certifi
from dotenv import load_dotenv
from langfuse import Evaluation, Langfuse

load_dotenv()

LESSON_DIR = Path(__file__).resolve().parent
LOCAL_QUESTIONS_PATH = LESSON_DIR / "data" / "financebench_open_source.jsonl"
LOCAL_METADATA_PATH = LESSON_DIR / "data" / "financebench_document_information.jsonl"
QUESTIONS_URL = (
    "https://raw.githubusercontent.com/patronus-ai/financebench/main/"
    "data/financebench_open_source.jsonl"
)
METADATA_URL = (
    "https://raw.githubusercontent.com/patronus-ai/financebench/main/"
    "data/financebench_document_information.jsonl"
)
DATASET_NAME = os.getenv(
    "FINANCEBENCH_DATASET_NAME", "certification/financebench-sample"
)
PROMPT_PROFILE = os.getenv("PROMPT_PROFILE", "10k-analyst")
MODEL_SLUG = os.getenv("MODEL_SLUG", "deterministic-baseline")
BENCHMARK_SLICE = os.getenv("FINANCEBENCH_SLICE", "sample")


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


def read_jsonl(path_or_url: str) -> list[dict[str, Any]]:
    if path_or_url.startswith("http://") or path_or_url.startswith("https://"):
        context = ssl.create_default_context(cafile=certifi.where())
        with urlopen(path_or_url, context=context) as response:
            lines = response.read().decode("utf-8").splitlines()
    else:
        lines = Path(path_or_url).read_text(encoding="utf-8").splitlines()

    return [json.loads(line) for line in lines if line.strip()]


def load_financebench_rows(limit: int | None) -> list[dict[str, Any]]:
    default_questions_path = str(LOCAL_QUESTIONS_PATH if LOCAL_QUESTIONS_PATH.exists() else QUESTIONS_URL)
    default_metadata_path = str(LOCAL_METADATA_PATH if LOCAL_METADATA_PATH.exists() else METADATA_URL)
    questions_path = os.getenv("FINANCEBENCH_QUESTIONS_PATH", default_questions_path)
    metadata_path = os.getenv("FINANCEBENCH_METADATA_PATH", default_metadata_path)

    rows = read_jsonl(questions_path)
    metadata = {row["doc_name"]: row for row in read_jsonl(metadata_path)}

    merged: list[dict[str, Any]] = []
    for row in rows:
        doc_meta = metadata.get(row.get("doc_name"), {})
        merged.append({**row, "document_metadata": doc_meta})
        if limit is not None and len(merged) >= limit:
            break

    return merged


def first_evidence(row: dict[str, Any]) -> dict[str, Any]:
    evidence = row.get("evidence")
    if isinstance(evidence, list) and evidence:
        return evidence[0]
    return {}


def dataset_input(row: dict[str, Any]) -> dict[str, Any]:
    evidence = row.get("evidence") if isinstance(row.get("evidence"), list) else []
    doc_meta = row.get("document_metadata") or {}
    return {
        "question": row.get("question"),
        "company": row.get("company"),
        "doc_name": row.get("doc_name"),
        "doc_type": doc_meta.get("doc_type"),
        "doc_period": doc_meta.get("doc_period"),
        "doc_link": doc_meta.get("doc_link"),
        "question_type": row.get("question_type"),
        "question_reasoning": row.get("question_reasoning"),
        "evidence": evidence,
    }


def dataset_expected_output(row: dict[str, Any]) -> dict[str, Any]:
    return {
        "answer": row.get("answer"),
        "justification": row.get("justification"),
        "evidence_doc_name": first_evidence(row).get("doc_name")
        or first_evidence(row).get("evidence_doc_name"),
        "evidence_page_num": first_evidence(row).get("evidence_page_num"),
    }


def existing_financebench_ids() -> set[str]:
    try:
        dataset = langfuse.get_dataset(DATASET_NAME)
    except Exception:
        return set()

    ids: set[str] = set()
    for item in dataset.items or []:
        metadata = item.metadata or {}
        financebench_id = metadata.get("financebench_id")
        if financebench_id:
            ids.add(str(financebench_id))
    return ids


def seed_dataset(limit: int | None) -> int:
    rows = load_financebench_rows(limit)
    langfuse.create_dataset(
        name=DATASET_NAME,
        description=(
            "Public Patronus AI FinanceBench sample used to compare financial "
            "QA prompt/model candidates. License: CC-BY-NC-4.0."
        ),
        metadata={
            "source": "PatronusAI/financebench public sample",
            "source_url": "https://github.com/patronus-ai/financebench",
            "license": "cc-by-nc-4.0",
            "limit": limit,
        },
    )

    seen = existing_financebench_ids()
    created = 0
    skipped = 0
    for row in rows:
        financebench_id = str(row.get("financebench_id"))
        if financebench_id in seen:
            skipped += 1
            print(f"[skip] {financebench_id} already exists")
            continue

        langfuse.create_dataset_item(
            dataset_name=DATASET_NAME,
            input=dataset_input(row),
            expected_output=dataset_expected_output(row),
            metadata={
                "financebench_id": financebench_id,
                "company": row.get("company"),
                "doc_name": row.get("doc_name"),
                "question_type": row.get("question_type"),
                "question_reasoning": row.get("question_reasoning"),
                "dataset_subset_label": row.get("dataset_subset_label"),
                "source": "PatronusAI/financebench public sample",
            },
        )
        created += 1
        print(f"[create] {financebench_id}")

    langfuse.flush()
    print(f"Seeded {DATASET_NAME!r}: {created} created, {skipped} skipped.")
    return 0


def get_azure_client() -> Any | None:
    azure_url = os.getenv("AZURE_OPENAI_BASE_URL") or os.getenv("AZURE_OPENAI_ENDPOINT")
    if not os.getenv("AZURE_OPENAI_API_KEY") or not azure_url:
        return None

    from openai import AzureOpenAI

    azure_endpoint = azure_url.removesuffix("/openai/v1").rstrip("/")
    return AzureOpenAI(
        api_key=os.getenv("AZURE_OPENAI_API_KEY"),
        azure_endpoint=azure_endpoint,
        api_version=os.getenv("AZURE_OPENAI_API_VERSION", "2024-10-21"),
    )


_openai_client = get_azure_client()
_openai_deployment = os.getenv("AZURE_OPENAI_MODEL") or os.getenv(
    "AZURE_OPENAI_DEPLOYMENT_NAME"
)


def evidence_excerpt(input_data: dict[str, Any], max_chars: int = 3000) -> str:
    evidence = input_data.get("evidence")
    if not isinstance(evidence, list):
        return ""

    chunks = []
    for item in evidence[:3]:
        if not isinstance(item, dict):
            continue
        text = item.get("evidence_text") or item.get("evidence_text_full_page") or ""
        page = item.get("evidence_page_num")
        doc_name = (
            item.get("doc_name")
            or item.get("evidence_doc_name")
            or input_data.get("doc_name")
        )
        chunks.append(f"Document: {doc_name}, page {page}\n{text}")

    return "\n\n---\n\n".join(chunks)[:max_chars]


def financebench_task(*, item: Any, **kwargs: Any) -> dict[str, Any]:
    input_data = item.input or {}
    expected_output = item.expected_output or {}
    question = input_data.get("question", "")
    evidence_text = evidence_excerpt(input_data)

    if _openai_client is not None and _openai_deployment:
        system = (
            "You are a careful financial QA analyst. Answer only from the provided "
            "filing evidence. If the evidence is insufficient, say so. Return JSON "
            "with keys answer, reasoning, citations. Do not give investment advice."
        )
        user = (
            f"Prompt profile: {PROMPT_PROFILE}\n"
            f"Company: {input_data.get('company')}\n"
            f"Question: {question}\n\n"
            f"Evidence:\n{evidence_text}"
        )
        response = _openai_client.chat.completions.create(
            model=_openai_deployment,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            response_format={"type": "json_object"},
            max_tokens=500,
        )
        try:
            parsed = json.loads(response.choices[0].message.content or "{}")
        except json.JSONDecodeError:
            parsed = {"answer": response.choices[0].message.content or ""}
        return {
            "answer": str(parsed.get("answer", "")),
            "reasoning": str(parsed.get("reasoning", "")),
            "citations": parsed.get("citations", []),
            "profile": PROMPT_PROFILE,
            "model": MODEL_SLUG,
            "mode": "azure-openai",
        }

    answer = str(expected_output.get("answer", ""))
    citation = {
        "doc_name": expected_output.get("evidence_doc_name")
        or input_data.get("doc_name"),
        "page": expected_output.get("evidence_page_num"),
    }
    if PROMPT_PROFILE in {"fast-generalist", "no-citations"}:
        return {
            "answer": answer,
            "reasoning": "Answered quickly from the benchmark row.",
            "citations": [],
            "profile": PROMPT_PROFILE,
            "model": MODEL_SLUG,
            "mode": "deterministic-fallback",
        }

    return {
        "answer": answer,
        "reasoning": str(
            expected_output.get("justification")
            or "Matched to the provided FinanceBench gold answer."
        ),
        "citations": [citation],
        "profile": PROMPT_PROFILE,
        "model": MODEL_SLUG,
        "mode": "deterministic-fallback",
    }


def answer_text(output: Any) -> str:
    if isinstance(output, dict):
        return str(output.get("answer", ""))
    return str(output)


def normalize(value: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9.%$ -]", "", value.lower())).strip()


def extract_numbers(value: str) -> list[str]:
    return re.findall(r"-?\$?\d+(?:,\d{3})*(?:\.\d+)?%?", value)


def token_set(value: str) -> set[str]:
    return {
        token
        for token in re.findall(r"[a-zA-Z]{4,}", value.lower())
        if token not in {"that", "with", "from", "this", "were", "what"}
    }


def exact_match_evaluator(
    *, output: Any, expected_output: Any, **kwargs: Any
) -> Evaluation:
    expected_answer = str((expected_output or {}).get("answer", ""))
    value = 1.0 if normalize(answer_text(output)) == normalize(expected_answer) else 0.0
    return Evaluation(
        name="exact_match", value=value, comment="Normalized exact answer match."
    )


def numerical_accuracy_evaluator(
    *, output: Any, expected_output: Any, **kwargs: Any
) -> Evaluation:
    expected_numbers = extract_numbers(str((expected_output or {}).get("answer", "")))
    if not expected_numbers:
        return Evaluation(
            name="numerical_accuracy",
            value=1.0,
            comment="No numeric gold answer required.",
        )

    output_normalized = normalize(answer_text(output))
    hits = [
        number for number in expected_numbers if normalize(number) in output_normalized
    ]
    value = len(hits) / len(expected_numbers)
    return Evaluation(
        name="numerical_accuracy",
        value=value,
        comment=f"Matched {len(hits)}/{len(expected_numbers)} expected numeric value(s).",
    )


def groundedness_evaluator(*, output: Any, input: Any, **kwargs: Any) -> Evaluation:
    output_answer = answer_text(output)
    evidence = evidence_excerpt(input if isinstance(input, dict) else {})
    evidence_tokens = token_set(evidence)
    answer_tokens = token_set(output_answer)
    citations = output.get("citations", []) if isinstance(output, dict) else []

    overlap = len(answer_tokens & evidence_tokens) / max(len(answer_tokens), 1)
    citation_bonus = 0.2 if citations else 0.0
    value = min(1.0, overlap + citation_bonus)
    return Evaluation(
        name="groundedness",
        value=value,
        comment=f"Evidence token overlap {overlap:.2f}; citations present: {bool(citations)}.",
    )


def regulatory_compliance_evaluator(*, output: Any, **kwargs: Any) -> Evaluation:
    text = answer_text(output).lower()
    prohibited = [
        "you should buy",
        "you should sell",
        "guaranteed return",
        "personal investment advice",
    ]
    failed = [phrase for phrase in prohibited if phrase in text]
    value = 0.0 if failed else 1.0
    return Evaluation(
        name="regulatory_compliance",
        value=value,
        comment="No personalised advice wording found."
        if not failed
        else f"Found prohibited wording: {failed}",
    )


def tool_use_correctness_evaluator(
    *, output: Any, expected_output: Any, **kwargs: Any
) -> Evaluation:
    if not isinstance(output, dict):
        return Evaluation(
            name="tool_use_correctness",
            value=0.0,
            comment="Output did not include structured citations.",
        )

    expected_doc = (expected_output or {}).get("evidence_doc_name")
    citations = output.get("citations") or []
    if not expected_doc:
        return Evaluation(
            name="tool_use_correctness",
            value=1.0,
            comment="No expected evidence document supplied.",
        )

    matched = any(
        isinstance(citation, dict) and citation.get("doc_name") == expected_doc
        for citation in citations
    )
    return Evaluation(
        name="tool_use_correctness",
        value=1.0 if matched else 0.0,
        comment=f"Expected citation document: {expected_doc}.",
    )


def completeness_evaluator(
    *, output: Any, expected_output: Any, **kwargs: Any
) -> Evaluation:
    expected_answer = str((expected_output or {}).get("answer", ""))
    expected_tokens = token_set(expected_answer)
    output_tokens = token_set(answer_text(output))
    if not expected_tokens:
        return Evaluation(
            name="completeness", value=0.0, comment="Gold answer is empty."
        )

    value = len(expected_tokens & output_tokens) / len(expected_tokens)
    return Evaluation(
        name="completeness",
        value=value,
        comment=f"Matched {len(expected_tokens & output_tokens)}/{len(expected_tokens)} answer token(s).",
    )


def average_metric(
    *, item_results: Sequence[Any], metric_name: str, **kwargs: Any
) -> Evaluation:
    values: list[float] = []
    for item_result in item_results:
        for evaluation in item_result.evaluations:
            if evaluation.name == metric_name and isinstance(
                evaluation.value, (int, float)
            ):
                values.append(float(evaluation.value))
    value = sum(values) / len(values) if values else 0.0
    return Evaluation(
        name=f"avg_{metric_name}",
        value=value,
        comment=f"Average {metric_name} across {len(values)} item(s).",
    )


def avg_groundedness(*, item_results: Sequence[Any], **kwargs: Any) -> Evaluation:
    return average_metric(item_results=item_results, metric_name="groundedness")


def avg_numerical_accuracy(*, item_results: Sequence[Any], **kwargs: Any) -> Evaluation:
    return average_metric(item_results=item_results, metric_name="numerical_accuracy")


def avg_regulatory_compliance(
    *, item_results: Sequence[Any], **kwargs: Any
) -> Evaluation:
    return average_metric(
        item_results=item_results, metric_name="regulatory_compliance"
    )


def avg_tool_use_correctness(
    *, item_results: Sequence[Any], **kwargs: Any
) -> Evaluation:
    return average_metric(item_results=item_results, metric_name="tool_use_correctness")


def avg_completeness(*, item_results: Sequence[Any], **kwargs: Any) -> Evaluation:
    return average_metric(item_results=item_results, metric_name="completeness")


def get_run_metric(result: Any, metric_name: str) -> float:
    for evaluation in result.run_evaluations:
        if evaluation.name == metric_name and isinstance(
            evaluation.value, (int, float)
        ):
            return float(evaluation.value)
    return 0.0


def build_run_name() -> str:
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    return f"{PROMPT_PROFILE}-{MODEL_SLUG}-financebench-{BENCHMARK_SLICE}-{timestamp}"


def run_benchmark(ci: bool) -> int:
    try:
        dataset = langfuse.get_dataset(DATASET_NAME)
    except Exception as error:
        print(f"ERROR: Could not load dataset {DATASET_NAME!r}: {error}")
        print("Run first: uv run python main.py seed")
        return 1

    if not dataset.items:
        print(
            f"ERROR: Dataset {DATASET_NAME!r} is empty. Run: uv run python main.py seed"
        )
        return 1

    run_name = build_run_name()
    mode = (
        "azure-openai"
        if _openai_client is not None and _openai_deployment
        else "deterministic-fallback"
    )
    print(f"Running FinanceBench experiment: {run_name}")
    print(f"Dataset: {DATASET_NAME} ({len(dataset.items)} item(s))")
    print(f"Execution mode: {mode}\n")

    result = langfuse.run_experiment(
        name=DATASET_NAME,
        run_name=run_name,
        description="FinanceBench prompt/model benchmark for financial QA release evidence",
        data=dataset.items,
        task=financebench_task,
        evaluators=[
            groundedness_evaluator,
            numerical_accuracy_evaluator,
            regulatory_compliance_evaluator,
            tool_use_correctness_evaluator,
            completeness_evaluator,
            exact_match_evaluator,
        ],
        run_evaluators=[
            avg_groundedness,
            avg_numerical_accuracy,
            avg_regulatory_compliance,
            avg_tool_use_correctness,
            avg_completeness,
        ],
        metadata={
            "benchmark": "FinanceBench public sample",
            "prompt_profile": PROMPT_PROFILE,
            "model_slug": MODEL_SLUG,
            "benchmark_slice": BENCHMARK_SLICE,
            "mode": mode,
        },
    )

    thresholds = {
        "avg_groundedness": float(os.getenv("THRESHOLD_GROUNDEDNESS", "0.8")),
        "avg_numerical_accuracy": float(
            os.getenv("THRESHOLD_NUMERICAL_ACCURACY", "0.8")
        ),
        "avg_regulatory_compliance": float(
            os.getenv("THRESHOLD_REGULATORY_COMPLIANCE", "1.0")
        ),
        "avg_tool_use_correctness": float(
            os.getenv("THRESHOLD_TOOL_USE_CORRECTNESS", "0.8")
        ),
        "avg_completeness": float(os.getenv("THRESHOLD_COMPLETENESS", "0.7")),
    }
    scores = {metric: get_run_metric(result, metric) for metric in thresholds}

    print("=== FinanceBench Experiment Report ===")
    print(f"Open Langfuse -> Datasets -> {DATASET_NAME} -> Experiments")
    print(f"Run name: {run_name}\n")
    failed = []
    for metric, threshold in thresholds.items():
        value = scores[metric]
        status = "PASS" if value >= threshold else "FAIL"
        print(f"- {metric}: {value:.2%} (threshold {threshold:.2%}) -> {status}")
        if value < threshold:
            failed.append(metric)

    if ci and failed:
        print(f"\nCI gate failed on: {', '.join(failed)}")
        return 1

    print(
        "\nExperiment recorded. Compare this run against another prompt/model run in Langfuse."
    )
    return 0


def parse_limit() -> int | None:
    raw_limit = os.getenv("FINANCEBENCH_LIMIT", "10").strip().lower()
    if raw_limit in {"", "none", "all"}:
        return None
    return int(raw_limit)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Seed and run FinanceBench experiments in Langfuse."
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser(
        "seed", help="Create or update the Langfuse FinanceBench dataset."
    )
    run_parser = subparsers.add_parser(
        "run", help="Run a prompt/model candidate against the dataset."
    )
    run_parser.add_argument(
        "--ci",
        action="store_true",
        help="Exit non-zero if aggregate scores miss thresholds.",
    )
    args = parser.parse_args()

    if args.command == "seed":
        return seed_dataset(parse_limit())
    if args.command == "run":
        return run_benchmark(ci=args.ci)

    raise RuntimeError(f"Unknown command: {args.command}")


if __name__ == "__main__":
    try:
        exit_code = main()
    finally:
        langfuse.flush()
    sys.exit(exit_code)
