export const PROTECTED_SCORE_CONFIG_NAMES = new Set([
    "support_answer_quality",
    "user_feedback",
    "business-outcome",
    "faithfulness",
    "compliance_verdict",
    "compliance_category",
    "compliance_severity",
    "tool_selection",
    "tool_call_verdict",
    "tool_call_category",
    "tool_call_severity",
    "tool_output_utilization",
]);

export const BASELINE_CANDIDATE_PLAYBOOK_URL =
    "https://github.com/IcodeNet/langfuse-101/blob/main/16-user-feedback-loop/README.md#baseline-vs-candidate-playbook-simple-english";

export function getScoreBadgeDisplay(score) {
    const isCategorical = String(score?.data_type || "").toUpperCase().includes("CATEGORICAL");
    const displayValue = isCategorical && score?.string_value ? score.string_value : score?.value;
    const numericValue = !isCategorical && typeof score?.value === "number"
        ? score.value
        : parseFloat(displayValue);
    const textValue = isCategorical
        ? String(displayValue ?? "").replaceAll("_", " ")
        : String(displayValue ?? "");
    return { isCategorical, numericValue, textValue };
}

export function getRunConfigSnapshot(settings) {
    return {
        model: settings.model,
        promptName: settings.promptName,
        promptLabel: settings.promptLabel,
        promptVersion: settings.promptVersion,
        promptDisplayName: settings.promptDisplayName,
        systemPrompt: settings.systemPrompt,
    };
}

export function isSameRunConfig(a, b) {
    return Boolean(a && b)
        && a.model === b.model
        && a.promptName === b.promptName
        && a.promptLabel === b.promptLabel
        && a.promptVersion === b.promptVersion
        && a.systemPrompt === b.systemPrompt;
}

export function normalizeDataType(dataType) {
    return String(dataType || "").replace("ScoreConfigDataType.", "");
}

export function normalizeScoreConfig(config, templateByName = {}) {
    const localTemplate = templateByName[config.name];
    return {
        ...config,
        description: localTemplate?.description || config.description,
    };
}

export function formatScoreConfigError(error) {
    if (error instanceof TypeError && error.message === "Failed to fetch") {
        return "Backend is not reachable. Start the Lesson 16 FastAPI server, then reload score configs.";
    }
    return error.message || "Unable to load score configs";
}

export function parseCategories(text) {
    return text
        .split("\n")
        .map((line) => line.trim())
        .filter(Boolean)
        .map((line) => {
            const [label, value] = line.split("=").map((part) => part.trim());
            return { label, value: Number(value) };
        })
        .filter((category) => category.label && Number.isFinite(category.value));
}
