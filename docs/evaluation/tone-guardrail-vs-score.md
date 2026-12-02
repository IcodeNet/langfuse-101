# Tone: Guardrail Or Score

This document defines one concept: deciding whether tone of voice belongs in the live path, offline evaluation, or both.

Tone means how the answer sounds to the user: calm, pressured, supportive, dismissive, clear, or confusing. A guardrail is a check that can block, warn, rewrite, route, or allow an answer before the user relies on it. A score is a structured judgement such as `pass`, `warn`, `fail`, or `0.82`. A human annotation rubric is the rulebook a person uses to label examples. A release gate is an automated check that blocks a prompt, model, or code change before it ships.

Tone can be handled in any of those places. The correct placement depends on what happens when tone fails.

## Decision Table

| Need | Placement | Why |
|---|---|---|
| Stop pressured, salesy, or risky wording before the user sees it | Online guardrail or rewrite path | The user could be harmed or misled immediately. |
| Track style drift over time | Runtime or offline evaluator score | The team needs trend data, not immediate blocking. |
| Improve tone rules | Human annotation plus judge calibration dataset | Humans define the style target before automation is trusted. |
| Block prompt/model release | CI evaluator over release cases | A candidate should not ship if style regressions are known. |

## Recommended Starting Point

Start with human annotation and an offline tone judge unless a tone failure creates immediate compliance, safety, or client-harm risk.

Once the rubric is stable, decide whether specific tone failures should move into an online guardrail. For example, pressured financial wording may be a live guardrail, while minor clarity issues may remain offline scores.

## Example Score Family

| Score | Type | Values |
|---|---|---|
| `tone_verdict` | Categorical | `pass`, `warn`, `fail` |
| `tone_category` | Categorical | `pressure`, `hype`, `legalistic`, `evasive`, `unclear`, `none` |
| `tone_severity` | Categorical | `low`, `medium`, `high`, `critical` |
| `tone_reason` | Text/comment | Evidence from the response. |

## Done Check

A tone evaluator is ready when the team has:

- Written tone rules with examples.
- Human-labelled examples that show pass, warn, and fail.
- A decision about which tone failures block live output.
- A separate decision about which tone failures block release.
