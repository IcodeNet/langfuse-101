import { client, langfuse, modelName } from "./config";
import { usageDetails } from "./utils";

const SCORE_NAME = "answer_quality";

const JUDGE_SYSTEM_PROMPT =
    "You are a strict but fair evaluator of an AI assistant's answers. " +
    "Given a question and the assistant's answer, judge how correct, relevant " +
    "and helpful the answer is. If retrieved context is provided, treat it as " +
    "the ground truth: judge whether the answer is faithful to and supported by " +
    "that context, and do NOT penalize the answer for lacking external " +
    "citations or independent verification. Respond ONLY with a JSON object of " +
    'the form {"score": <float between 0 and 1>, "reason": "<short justification>"}.';

function parseVerdict(raw: string): { score: number; reason: string } {
    try {
        const data = JSON.parse(raw);
        let score = Number(data.score ?? 0);
        if (Number.isNaN(score)) score = 0;
        score = Math.max(0, Math.min(1, score));
        return { score, reason: String(data.reason ?? "").trim() };
    } catch {
        return {
            score: 0,
            reason: `Could not parse judge output: ${raw.slice(0, 200)}`,
        };
    }
}

/**
 * Run a judge LLM call, trace it as a nested generation, and attach a numeric
 * `answer_quality` score to the evaluated generation. When `context` is given,
 * the judge grades faithfulness to that source instead of guessing.
 */
export async function judgeAnswer(
    reasoningSpan: any,
    targetGeneration: any,
    judgeName: string,
    question: string,
    answer: string,
    context?: string,
): Promise<{ score: number; reason: string }> {
    let userContent = `Question:\n${question}\n\nAnswer:\n${answer}`;
    if (context) {
        userContent += `\n\nRetrieved context the answer should be grounded in:\n${context}`;
    }
    const messages = [
        { role: "system" as const, content: JUDGE_SYSTEM_PROMPT },
        { role: "user" as const, content: userContent },
    ];

    const response = await client.chat.completions.create({
        model: modelName,
        messages,
        response_format: { type: "json_object" },
    });
    const raw = response.choices[0]?.message?.content ?? "{}";
    const { score, reason } = parseVerdict(raw);

    const judgeGen = reasoningSpan.startObservation(
        judgeName,
        {
            model: modelName,
            input: messages,
            output: raw,
            usageDetails: usageDetails(response.usage),
        },
        { asType: "generation" },
    );
    judgeGen.end();

    await langfuse.score.create({
        traceId: targetGeneration.traceId,
        observationId: targetGeneration.id,
        name: SCORE_NAME,
        value: score,
        dataType: "NUMERIC",
        comment: reason,
    });

    console.log(`[judge] ${judgeName}: ${score} — ${reason}`);
    return { score, reason };
}
