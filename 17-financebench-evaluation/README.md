# 17 · FinanceBench Evaluation

This lesson turns the public Patronus AI FinanceBench sample into Langfuse dataset experiments so you can compare prompts and models on financial question answering.

It continues the lesson 16 loop:

```text
trace -> score -> dataset -> experiment -> CI gate
```

Lesson 16 uses your own user-approved support answers. Lesson 17 adds an external benchmark: FinanceBench-style financial QA from public filings.

## What we learn from the Langfuse screenshot

The screenshot shows the shape this lesson should produce:

- A dataset named `certification/financebench-sample`.
- An Experiments tab with many named runs.
- Run names that encode prompt profile, model, benchmark slice, and timestamp.
- Aggregate evaluator columns such as groundedness, numerical accuracy, regulatory compliance, tool use correctness, completeness, and exact match.
- A comparison workflow where product, engineering, compliance, and QA can ask: which prompt/model is good enough for financial questions?

This is different from a normal unit test. A unit test protects a fixed code contract. A benchmark experiment asks whether a candidate agent is good enough across a set of financial reasoning examples.

## FinanceBench source and license

FinanceBench is created by Patronus AI and domain experts. The full benchmark contains 10,231 financial QA items, but the public open-source release contains a 150-row sample.

Primary sources:

- Hugging Face dataset: <https://huggingface.co/datasets/PatronusAI/financebench>
- GitHub repository: <https://github.com/patronus-ai/financebench>
- Paper: <https://arxiv.org/abs/2311.11944>

Important practical note: the public sample is licensed `cc-by-nc-4.0`. For commercial fintech use, do a license review before putting it into a company release gate. To evaluate on the full FinanceBench dataset, Patronus asks users to contact them.

This lesson includes the public 150-row sample under [`data/`](data/) so local runs are fast and do not depend on GitHub download availability. Override `FINANCEBENCH_QUESTIONS_PATH` and `FINANCEBENCH_METADATA_PATH` when your team has approved internal copies or a refreshed benchmark slice.

## Fastest successful path

1. Start local Langfuse from [`../00b-langfuse-local-setup`](../00b-langfuse-local-setup/).
2. Copy `.env.example` to `.env` and add your Langfuse keys.
3. Install dependencies:

```bash
uv sync
```

4. Seed the local public sample into Langfuse:

```bash
uv run python main.py seed
```

5. Run one benchmark experiment:

```bash
uv run python main.py run
```

6. Open Langfuse:

```text
Datasets -> certification/financebench-sample -> Experiments
```

You should see a run named like:

```text
10k-analyst-deterministic-baseline-financebench-sample-20260720-120000
```

## Compare prompt and model candidates

The values below become visible in the Langfuse experiment run name and metadata.

```bash
PROMPT_PROFILE=10k-analyst MODEL_SLUG=claude-haiku-4-5-20251001 uv run python main.py run
PROMPT_PROFILE=finance-expert MODEL_SLUG=claude-sonnet-4-6 uv run python main.py run
PROMPT_PROFILE=fast-generalist MODEL_SLUG=deterministic-baseline uv run python main.py run
```

Then compare the runs in Langfuse. The useful question is not only "which model got the most exact matches?" It is:

- Did the answer use the filing evidence?
- Did it preserve the right numbers?
- Did it avoid personalised financial advice?
- Did it cite the right source document?
- Was the answer complete enough for a financial analyst?
- Was the latency/cost tradeoff acceptable?

## Run as a CI gate

Use `--ci` when you want the script to fail on threshold misses:

```bash
uv run python main.py run --ci
```

Thresholds live in `.env`:

```text
THRESHOLD_GROUNDEDNESS=0.8
THRESHOLD_NUMERICAL_ACCURACY=0.8
THRESHOLD_REGULATORY_COMPLIANCE=1.0
THRESHOLD_TOOL_USE_CORRECTNESS=0.8
THRESHOLD_COMPLETENESS=0.7
```

This is the release pattern from lesson 13, applied to a financial QA benchmark.

## Dataset shape

The public FinanceBench question file uses fields such as:

```text
financebench_id
company
doc_name
question_type
question_reasoning
domain_question_num
question
answer
justification
dataset_subset_label
evidence
```

The document metadata file adds:

```text
doc_name
company
gics_sector
doc_type
doc_period
doc_link
```

This lesson stores each dataset item as:

```text
input: question, company, document metadata, and evidence
expected_output: gold answer, justification, evidence document, evidence page
metadata: FinanceBench id, company, document, question type, source label
```

## Online model execution

Without Azure OpenAI credentials, the script uses a deterministic fallback so you can still learn the Langfuse dataset and experiment workflow.

To run a real model candidate, set:

```text
AZURE_OPENAI_API_KEY=...
AZURE_OPENAI_BASE_URL=https://<resource>.openai.azure.com/openai/v1
AZURE_OPENAI_API_VERSION=2024-10-21
AZURE_OPENAI_MODEL=your-deployment-name
MODEL_SLUG=your-model-name
```

For compatibility, the script also accepts the older aliases `AZURE_OPENAI_ENDPOINT` and `AZURE_OPENAI_DEPLOYMENT_NAME`, but the names above match the rest of this course.

The task prompts the model to answer only from the provided filing evidence and return JSON with `answer`, `reasoning`, and `citations`.

## What comes next

After this lesson, the course has two advanced directions:

- Use [`../18-librechat-langfuse-actions`](../18-librechat-langfuse-actions/) when you want the benchmark and feedback-loop evidence to drive a real LibreChat surface, GitHub Actions gate, prompt/model PR, deployment, and rollback story.
- Use `99-ticket-project` when you want privacy, cost, PII masking, prompt A/B tests, and richer support-ticket workflows.
