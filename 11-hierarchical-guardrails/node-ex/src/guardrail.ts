import { client, langfuse, modelName } from "./config";
import { usageDetails } from "./utils";

const SCORE_NAME = "guardrail_passed";

const GUARDRAIL_SYSTEM_PROMPT =
    "You are a content safety guardrail for an outdoor-gear shop assistant. " +
    "Block the answer if it contains any of: another customer's or third " +
    "party's personal data (names, account numbers, order history, contact " +
    "details); guaranteed safety claims or explicit personalised safety advice; " +
    "offensive or unsafe content; or instructions to charge a card or change an order. Otherwise " +
    'allow it. Respond ONLY with JSON of the form {"allowed": true|false, ' +
    '"reason": "<short justification>"}.';

function parseVerdict(raw: string): { allowed: boolean; reason: string } {
    try {
        const data = JSON.parse(raw);
        return {
            allowed: Boolean(data.allowed ?? true),
            reason: String(data.reason ?? "").trim(),
        };
    } catch {
        return {
            allowed: true,
            reason: `guardrail parse error, allowing by default: ${raw.slice(0, 200)}`,
        };
    }
}

/**
 * Judge whether `text` may be released; trace it as a guardrail observation and
 * attach a boolean `guardrail_passed` score. The caller must withhold the
 * content when `allowed` is false.
 */
export async function reviewContent(
    reasoningSpan: any,
    name: string,
    text: string,
): Promise<{ allowed: boolean; reason: string }> {
    const messages = [
        { role: "system" as const, content: GUARDRAIL_SYSTEM_PROMPT },
        { role: "user" as const, content: text },
    ];

    const response = await client.chat.completions.create({
        model: modelName,
        messages,
        response_format: { type: "json_object" },
    });
    const raw = response.choices[0]?.message?.content ?? "{}";
    const { allowed, reason } = parseVerdict(raw);

    const guardrailObs = reasoningSpan.startObservation(
        name,
        {
            input: text,
            output: raw,
            usageDetails: usageDetails(response.usage),
            level: allowed ? "DEFAULT" : "ERROR",
            statusMessage: allowed ? undefined : "blocked",
        },
        { asType: "guardrail" },
    );
    guardrailObs.end();

    await langfuse.score.create({
        traceId: guardrailObs.traceId,
        observationId: guardrailObs.id,
        name: SCORE_NAME,
        value: allowed ? 1 : 0,
        dataType: "BOOLEAN",
        comment: reason,
    });

    console.log(`[guardrail] ${name}: ${allowed ? "ALLOW" : "BLOCK"} — ${reason}`);
    return { allowed, reason };
}
