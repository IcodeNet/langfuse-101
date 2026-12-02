import type OpenAI from "openai";
import { client, modelName } from "./config";

type Messages = OpenAI.Chat.Completions.ChatCompletionMessageParam[];

export function usageDetails(usage: unknown): Record<string, number> {
    if (!usage) return {};
    const u = usage as {
        prompt_tokens?: number;
        completion_tokens?: number;
        total_tokens?: number;
    };
    return {
        input: u.prompt_tokens ?? 0,
        output: u.completion_tokens ?? 0,
        total: u.total_tokens ?? 0,
    };
}

/**
 * Stream a chat completion, returning the full text and token usage.
 *
 * Tokens are printed live when `echo` is true (the visible streaming effect).
 * `stream_options.include_usage` asks the API to send a final usage chunk so
 * Langfuse can still record token counts.
 */
export async function streamCompletion(
    messages: Messages,
    options: { echo?: boolean } = {},
): Promise<{ text: string; usage: Record<string, number> }> {
    const echo = options.echo ?? true;

    const stream = await client.chat.completions.create({
        model: modelName,
        messages,
        stream: true,
        stream_options: { include_usage: true },
    });

    let text = "";
    let usage: Record<string, number> = {};
    for await (const chunk of stream) {
        if (chunk.usage) usage = usageDetails(chunk.usage);
        const token = chunk.choices[0]?.delta?.content;
        if (token) {
            text += token;
            if (echo) process.stdout.write(token);
        }
    }
    if (echo) process.stdout.write("\n");

    return { text, usage };
}
