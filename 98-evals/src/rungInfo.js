/**
 * Tooltip content for each feedback-loop rung.
 *
 * This copy is written for the standalone 98-Evals learning resource rather
 * than the engineering lesson runbook it was seeded from.
 */

const RUNG_INFO = {
    1: `Rung 1 - Trace evidence
A trace is the record of one real live interaction: what the user asked, what context was available, what the assistant answered, which tools ran, and what happened afterward.

Leadership question: can we reconstruct important interactions well enough to explain failures, spot patterns, and prove improvement?

Operating outcome: every meaningful answer can be replayed, reviewed, scored, and connected to later product decisions.`,

    tools: `Tool call - Grounding in business systems
Some questions require account, case, policy, or product data. The assistant should use approved tools for that state instead of guessing.

Leadership question: do we know when the assistant used the right source of truth, used it correctly, and avoided inventing facts?

Operating outcome: tool behavior becomes observable evidence that developers can inspect and domain experts can judge.`,

    2: `Rung 2 - Explicit feedback
Explicit feedback is the signal a user or reviewer gives directly: helpful, not helpful, safe, unsafe, resolved, or needs follow-up.

Leadership question: are we collecting feedback in a form that can be tied back to the exact answer, not just to a session or a sentiment score?

Operating outcome: weak answers can be found quickly, and trusted answers can become candidates for future test data.`,

    3: `Rung 3 - Business outcome
Business outcomes are downstream signals: the user completed the task, support escalation was avoided, a review was required, a case reopened, or a risky action was blocked.

Leadership question: are quality metrics connected to the outcomes the business actually cares about?

Operating outcome: the loop can distinguish answers that sound good from answers that help the user and protect the service.`,

    4: `Rung 4 - Dataset curation
Dataset curation turns reviewed production examples into reusable test cases. The input is the original user situation; the expected output is the approved behavior.

Leadership question: are we preserving the cases that matter most, including failures, edge cases, high-value workflows, and domain-risk examples?

Operating outcome: future prompt, model, and workflow changes can be tested offline against known production reality.`,

    5: `Rung 5 - Automated evaluators
Automated evaluators score behaviors such as groundedness, policy fit, escalation quality, tool use, tone, and task completion.

Leadership question: where can automation give broad coverage, and where must human review remain the authority?

Operating outcome: teams get early warning signals without pretending that an automated judge replaces expert accountability.`,

    6: `Rung 6 - Experiments
Experiments compare a baseline against a candidate change on the same dataset. The candidate might be a new prompt, model, retrieval rule, tool workflow, or policy wording.

Leadership question: did the proposed change improve the target behavior without creating regressions elsewhere?

Operating outcome: product changes are judged offline across many representative cases, not by one impressive demo.`,

    7: `Rung 7 - Release gate
A release gate turns evaluation results into a decision: ship, hold, rollback, expand review, or collect more data.

Leadership question: what evidence, expert review, and risk tolerance are required before this assistant behavior reaches users?

Operating outcome: evals become part of the operating rhythm for product change, support quality, and risk management.`,

    annotation: `Score configs and human review
Score configs define the language of quality: which dimensions are scored, which values are allowed, and what each value means.

Good score configs are understandable to reviewers, product owners, support managers, risk owners, and engineers. They should cover business-specific behaviors such as task completion, escalation quality, tool use, safety boundaries, user experience, and outcome quality.

Human review remains essential. It calibrates automated evaluators, resolves ambiguous cases, and decides which examples deserve to become trusted test data.`,
};

export default RUNG_INFO;
