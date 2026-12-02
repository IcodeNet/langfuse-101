import type OpenAI from "openai";
import { client, modelName } from "../config";
import { NORTHWIND_TOOLS, searchNorthwindWeb } from "../northwind";
import { reviewContent } from "../guardrail";
import { judgeAnswer } from "../judge";
import { streamCompletion, usageDetails } from "../utils";

type Messages = OpenAI.Chat.Completions.ChatCompletionMessageParam[];

// Narrative names so the Langfuse tree reads like a story.
const SPAN_NAME = "Step 1 · Find out which accounts Northwind offers";
const DECISION_GEN_NAME = "Step 1.1 · Decide to search the web";
const TOOL_NAME = "Step 1.2 · Search northwind.example";
const ANSWER_GEN_NAME = "Step 1.3 · Summarise the accounts for the customer";
const GUARDRAIL_NAME = "Step 1.4 · Guardrail check the summary";
const JUDGE_GEN_NAME = "Step 1.5 · Grade the summary";

/**
 * Step 1: discover which accounts northwind.example offers, using the web tool.
 * The summary is generic product info, so it is streamed live for perceived
 * speed, then guardrail-checked and graded.
 */
export async function discoverAccounts(agentSpan: any): Promise<string> {
    const reasoningSpan = agentSpan.startObservation(
        SPAN_NAME,
        {},
        { asType: "span" },
    );

    const prompt1 =
        "What accounts does northwind.example offer? Use the web search tool.";
    const messages: Messages = [{ role: "user", content: prompt1 }];

    // 1a. Let the model decide whether to call the web search tool.
    const decision = await client.chat.completions.create({
        model: modelName,
        messages,
        tools: NORTHWIND_TOOLS,
        tool_choice: "auto",
    });
    const decisionMessage = decision.choices[0].message;

    const decisionGen = reasoningSpan.startObservation(
        DECISION_GEN_NAME,
        {
            model: modelName,
            input: messages,
            output: decisionMessage,
            usageDetails: usageDetails(decision.usage),
        },
        { asType: "generation" },
    );
    decisionGen.end();

    // 1b. Execute any tool calls the model requested, tracing each one.
    messages.push(decisionMessage);
    const toolContextParts: string[] = [];
    for (const toolCall of decisionMessage.tool_calls ?? []) {
        if (toolCall.type !== "function") continue;
        const args = JSON.parse(toolCall.function.arguments || "{}");

        const toolObs = reasoningSpan.startObservation(
            TOOL_NAME,
            { input: args },
            { asType: "tool" },
        );
        const toolResult = searchNorthwindWeb(args.query);
        toolObs.update({ output: toolResult }).end();

        toolContextParts.push(toolResult);
        messages.push({
            role: "tool",
            tool_call_id: toolCall.id,
            content: toolResult,
        });
    }
    const toolContext = toolContextParts.join("\n\n");

    // 1c. Stream the summary live — safe to show tokens as they arrive.
    console.log("--- Step 1: streaming the accounts summary ---");
    const { text: accountsAnswer, usage } = await streamCompletion(messages, {
        echo: true,
    });

    const answerGen = reasoningSpan.startObservation(
        ANSWER_GEN_NAME,
        { model: modelName, input: messages },
        { asType: "generation" },
    );
    answerGen.update({ output: accountsAnswer, usageDetails: usage });

    // 1d. Guardrail check (the summary is generic, so it should pass).
    const { allowed } = await reviewContent(
        reasoningSpan,
        GUARDRAIL_NAME,
        accountsAnswer,
    );
    let surfaced = accountsAnswer;
    if (!allowed) {
        answerGen.update({ level: "ERROR", statusMessage: "blocked by guardrail" });
        surfaced = "[Summary withheld by the content guardrail.]";
    }
    answerGen.end();

    // 1e. LLM-as-judge grades faithfulness to the retrieved tool context.
    await judgeAnswer(
        reasoningSpan,
        answerGen,
        JUDGE_GEN_NAME,
        prompt1,
        surfaced,
        toolContext,
    );

    reasoningSpan.update({ output: surfaced }).end();
    return surfaced;
}
