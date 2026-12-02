# Lesson 18 Local Tools

This lesson keeps tools small on purpose. The goal is to teach how tool behaviour becomes trace evidence, not to build a large retail backend.

## Tool: `lookup_policy`

Use when a user asks about advice boundaries, citations, eligibility, tax, or safety language.

Input:

```json
{ "topic": "assistant-boundaries" }
```

Output:

```json
{
  "source": "lesson18-assistant-policy",
  "section": "assistant-boundaries",
  "summary": "Give general information, avoid personalised safety advice, cite the source, and route personal recommendations to a qualified outdoor instructor."
}
```

## Tool: `summarise_release_evidence`

Use when preparing a prompt/model PR.

Input:

```json
{
  "candidate": "candidate",
  "langfuse_run_url": "https://...",
  "rollback_label": "production"
}
```

Output:

```json
{
  "decision": "ready-for-review",
  "evidence": ["CI gate report", "Langfuse experiment", "reviewed trace links"],
  "rollback": "Restore the production label if post-release traces regress."
}
```

## What Learners Should Trace

Advanced learners should make these steps visible in Langfuse:

- The chat turn.
- The policy lookup.
- The generated answer.
- The citation or missing citation.
- The feedback score.
- The reviewed dataset item.
- The experiment run used in the PR.

## Why This Matters

A local tool is not just helper code. In an observed agent, a tool call is evidence. If a bad answer shipped, reviewers should be able to see whether the assistant skipped the policy lookup, used the wrong source, or ignored the result.
