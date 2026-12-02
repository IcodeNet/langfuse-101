import "dotenv/config";
import OpenAI from "openai";
import { LangfuseClient } from "@langfuse/client";

// The Langfuse JS SDK reads LANGFUSE_BASE_URL; our shared .env uses LANGFUSE_HOST.
process.env.LANGFUSE_BASE_URL ||=
    process.env.LANGFUSE_HOST || "http://localhost:3000";

function requireEnv(name: string): string {
    const value = process.env[name];
    if (!value) throw new Error(`Missing required environment variable: ${name}`);
    return value;
}

function resolveAzureOpenAIBaseURL(): string {
    const raw =
        process.env.AZURE_OPENAI_BASE_URL || process.env.AZURE_OPENAI_ENDPOINT;
    if (!raw) {
        throw new Error(
            "Missing required environment variable: AZURE_OPENAI_BASE_URL or AZURE_OPENAI_ENDPOINT",
        );
    }

    let url = raw.replace(/\/+$/, "");
    const host = new URL(url).host.toLowerCase();

    if (host.endsWith("services.ai.azure.com")) {
        throw new Error(
            "AZURE_OPENAI_BASE_URL points to an Azure AI Foundry project endpoint. " +
            "Use the Azure OpenAI resource endpoint instead, for example: " +
            "https://<resource>.openai.azure.com/openai/v1/",
        );
    }

    if (
        (host.endsWith("openai.azure.com") ||
            host.endsWith("cognitiveservices.azure.com")) &&
        !url.endsWith("/openai/v1")
    ) {
        url = `${url}/openai/v1`;
    }

    return `${url}/`;
}

// OpenAI client pointed at the Azure OpenAI v1 endpoint.
export const client = new OpenAI({
    apiKey: requireEnv("AZURE_OPENAI_API_KEY"),
    baseURL: resolveAzureOpenAIBaseURL(),
});

// Langfuse client for prompt management and scores (reads env vars).
export const langfuse = new LangfuseClient();

export const modelName = process.env.AZURE_OPENAI_MODEL || "gpt-4o";
