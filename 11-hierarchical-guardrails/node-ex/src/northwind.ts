import type OpenAI from "openai";

export interface NorthwindAccount {
    name: string;
    summary: string;
}

// Self-contained demo data. In a real integration searchNorthwindWeb() would
// issue an HTTP request to northwind.example and return scraped text.
export const NORTHWIND_ACCOUNTS: NorthwindAccount[] = [
    {
        name: "Personal",
        summary:
            "Free account for individual shoppers. Order tracking, saved addresses, and the standard 30-day Returns Promise.",
    },
    {
        name: "Trail Club",
        summary:
            "Free loyalty membership: points on every order, member prices, and a 60-day returns window.",
    },
    {
        name: "Club & School",
        summary:
            "Group account for clubs and schools: bulk pricing, one invoice per order, and delivery to a single venue.",
    },
];

// OpenAI function-calling tool definition the model can choose to invoke.
export const NORTHWIND_TOOLS: OpenAI.Chat.Completions.ChatCompletionTool[] = [
    {
        type: "function",
        function: {
            name: "search_northwind_web",
            description:
                "Search northwind.example for information about the customer accounts it offers.",
            parameters: {
                type: "object",
                properties: {
                    query: {
                        type: "string",
                        description: "What to look up on northwind.example.",
                    },
                },
                required: ["query"],
            },
        },
    },
];

export function searchNorthwindWeb(query: string): string {
    const lines = [`Results for '${query}' on northwind.example:`];
    for (const account of NORTHWIND_ACCOUNTS) {
        lines.push(`- ${account.name} account: ${account.summary}`);
    }
    return lines.join("\n");
}

export function extractFirstAccount(answer: string): string | null {
    for (const account of NORTHWIND_ACCOUNTS) {
        const escaped = account.name.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
        if (new RegExp(escaped, "i").test(answer)) return account.name;
    }
    return null;
}
