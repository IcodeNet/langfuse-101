import assert from "node:assert/strict";
import test from "node:test";
import {
    BASELINE_CANDIDATE_PLAYBOOK_URL,
    formatScoreConfigError,
    getRunConfigSnapshot,
    getScoreBadgeDisplay,
    isSameRunConfig,
    normalizeDataType,
    normalizeScoreConfig,
    parseCategories,
} from "./appUtils.js";

test("getScoreBadgeDisplay renders categorical string labels instead of numeric buckets", () => {
    assert.deepEqual(
        getScoreBadgeDisplay({ data_type: "CATEGORICAL", value: 0, string_value: "advice_boundary" }),
        { isCategorical: true, numericValue: NaN, textValue: "advice boundary" },
    );
});

test("baseline candidate playbook URL points to the README walkthrough", () => {
    assert.equal(BASELINE_CANDIDATE_PLAYBOOK_URL, "#baseline-vs-candidate-playbook-simple-english");
});

test("getRunConfigSnapshot returns the comparable run fields", () => {
    const snapshot = getRunConfigSnapshot({
        model: "gpt-4o",
        promptName: "prompt-a",
        promptLabel: "production",
        promptVersion: 3,
        promptDisplayName: "Prompt A",
        systemPrompt: "hello",
        ignored: true,
    });

    assert.deepEqual(snapshot, {
        model: "gpt-4o",
        promptName: "prompt-a",
        promptLabel: "production",
        promptVersion: 3,
        promptDisplayName: "Prompt A",
        systemPrompt: "hello",
    });
});

test("isSameRunConfig compares only the intended release fields", () => {
    const baseline = {
        model: "gpt-4o",
        promptName: "prompt-a",
        promptLabel: "production",
        promptVersion: 1,
        systemPrompt: "safe",
    };

    assert.equal(isSameRunConfig(baseline, { ...baseline }), true);
    assert.equal(isSameRunConfig(baseline, { ...baseline, promptVersion: 2 }), false);
    assert.equal(isSameRunConfig(baseline, null), false);
});

test("normalizeDataType strips SDK enum prefixes", () => {
    assert.equal(normalizeDataType("ScoreConfigDataType.CATEGORICAL"), "CATEGORICAL");
    assert.equal(normalizeDataType("BOOLEAN"), "BOOLEAN");
});

test("normalizeScoreConfig prefers local template descriptions and normalizes text", () => {
    const config = { name: "support_answer_quality", description: "Northwind fallback" };
    const normalized = normalizeScoreConfig(config, {
        support_answer_quality: { description: "Northwind rubric" },
    });

    assert.equal(normalized.description, "Northwind rubric");
});

test("formatScoreConfigError maps network failures to operator guidance", () => {
    assert.equal(
        formatScoreConfigError(new TypeError("Failed to fetch")),
        "Live demo services are not reachable. Use the standalone guide, or start the optional evals API before loading score configs.",
    );
    assert.equal(formatScoreConfigError(new Error("Boom")), "Boom");
});

test("parseCategories ignores malformed rows and parses numeric values", () => {
    assert.deepEqual(parseCategories("Excellent=1\nNeeds review=0\nBroken\nNope=x"), [
        { label: "Excellent", value: 1 },
        { label: "Needs review", value: 0 },
    ]);
});
