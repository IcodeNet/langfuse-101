import "dotenv/config";
import { NodeSDK } from "@opentelemetry/sdk-node";
import { LangfuseSpanProcessor } from "@langfuse/otel";

// The Langfuse JS SDK reads LANGFUSE_BASE_URL; our shared .env uses LANGFUSE_HOST.
process.env.LANGFUSE_BASE_URL ||=
    process.env.LANGFUSE_HOST || "http://localhost:3000";

// Exported so main.ts can force a flush before the short-lived process exits.
export const langfuseSpanProcessor = new LangfuseSpanProcessor();

const sdk = new NodeSDK({ spanProcessors: [langfuseSpanProcessor] });
sdk.start();
