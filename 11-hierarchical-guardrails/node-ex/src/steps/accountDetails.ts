import type OpenAI from "openai";
import { modelName } from "../config";
import { NORTHWIND_ACCOUNTS } from "../northwind";
import { reviewContent } from "../guardrail";
import { judgeAnswer } from "../judge";
import { getAccountDetailsPrompt } from "../prompts";
import { streamCompletion } from "../utils";

type Messages = OpenAI.Chat.Completions.ChatCompletionMessageParam[];

// Narrative names so the Langfuse tree reads like a story.
const SPAN_NAME = "Step 2 · Tell the customer more about the first account";
const GEN_NAME = "Step 2.1 · Explain the first account";
const GUARDRAIL_NAME = "Step 2.2 · Guardrail check before showing";
const JUDGE_GEN_NAME = "Step 2.3 · Grade the explanation";

const WITHHELD_MESSAGE =
    "[Withheld: the response was blocked by the content guardrail before it could be shown.]";

function accountSummary(firstAccount: string): string {
    return NORTHWIND_ACCOUNTS.find((a) => a.name === firstAccount)?.summary ?? "";
}

/**
 * Step 2: parameterised follow-up about the first account from step 1.
 *
 * This answer can concern a specific account, so it is treated as potentially
 * sensitive: we buffer the whole response and run the guardrail BEFORE showing
 * anything. Streaming live here would be unsafe — if the model leaked another
 * customer's data, retracting it after the tokens appeared would be too late.
 */
export async function accountDetails(
    agentSpan: any,
    firstAccount: string,
    blockScenario = false,
): Promise<string> {
    const reasoningSpan = agentSpan.startObservation(
        SPAN_NAME,
        { metadata: { account: firstAccount, block_scenario: blockScenario } },
        { asType: "span" },
    );

    // The prompt is managed in Langfuse. When blockScenario is true we fetch the
    // 'guardrail-demo' version that tries to leak other customers' data.
    const lfPrompt = await getAccountDetailsPrompt(blockScenario);
    const messages = lfPrompt.compile({ first_account: firstAccount }) as Messages;

    // Buffer-then-gate: collect the whole answer WITHOUT showing it (echo=false),
    // so nothing reaches the customer until the guardrail has approved it.
    const { text: details, usage } = await streamCompletion(messages, {
        echo: false,
    });

    const generation = reasoningSpan.startObservation(
        GEN_NAME,
        { model: modelName, input: messages, prompt: lfPrompt },
        { asType: "generation" },
    );
    generation.update({ output: details, usageDetails: usage });

    const { allowed } = await reviewContent(reasoningSpan, GUARDRAIL_NAME, details);

    console.log(`--- Step 2: details for '${firstAccount}' ---`);
    let surfaced: string;
    if (allowed) {
        surfaced = details;
    } else {
        generation.update({ level: "ERROR", statusMessage: "blocked by guardrail" });
        surfaced = WITHHELD_MESSAGE;
    }
    console.log(surfaced);
    generation.end();

    const question =
        (messages.find((m) => m.role === "user")?.content as string) ?? "";
    await judgeAnswer(
        reasoningSpan,
        generation,
        JUDGE_GEN_NAME,
        question,
        surfaced,
        accountSummary(firstAccount),
    );

    reasoningSpan.update({ output: surfaced }).end();
    return surfaced;
}
