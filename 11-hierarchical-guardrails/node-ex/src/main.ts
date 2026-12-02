// Import instrumentation first so the OpenTelemetry SDK + Langfuse span
// processor are running before any observation is created.
import "./instrumentation";
import { langfuseSpanProcessor } from "./instrumentation";

import readline from "node:readline/promises";
import { stdin as input, stdout as output } from "node:process";

import { runAgent } from "./agent";
import { langfuse } from "./config";

async function askBlockScenario(): Promise<boolean> {
  const rl = readline.createInterface({ input, output });
  const answer = await rl.question(
    "Show the guardrail BLOCK scenario (tries to leak another customer's data)? [y/N]: ",
  );
  rl.close();
  return ["y", "yes"].includes(answer.trim().toLowerCase());
}

async function main(): Promise<void> {
  const blockScenario = await askBlockScenario();
  await runAgent(blockScenario);

  // Flush scores/prompts and buffered spans before this short-lived process exits.
  await langfuse.flush();
  await langfuseSpanProcessor.forceFlush();
}

main().catch((err) => {
  console.error(err);
  process.exitCode = 1;
});
