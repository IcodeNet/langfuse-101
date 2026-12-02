import { startObservation } from "@langfuse/tracing";
import { NORTHWIND_ACCOUNTS, extractFirstAccount } from "./northwind";
import { accountDetails } from "./steps/accountDetails";
import { discoverAccounts } from "./steps/discoverAccounts";

// Root span name — doubles as the trace name in the Langfuse UI.
export const TRACE_NAME =
    "node-ex · Customer asks what accounts Northwind offers";

export async function runAgent(blockScenario = false): Promise<void> {
    const agentSpan = startObservation(
        TRACE_NAME,
        {
            input: "What accounts does northwind.example offer?",
            metadata: {
                env: "local Development",
                user: process.env.USER ?? "unknown",
                block_scenario: blockScenario,
            },
        },
        { asType: "agent" },
    );

    try {
        const accountsAnswer = await discoverAccounts(agentSpan);

        const firstAccount =
            extractFirstAccount(accountsAnswer) ?? NORTHWIND_ACCOUNTS[0].name;

        const details = await accountDetails(agentSpan, firstAccount, blockScenario);

        agentSpan.update({ output: details });
    } catch (err) {
        agentSpan.update({ level: "ERROR", statusMessage: String(err) });
        throw err;
    } finally {
        agentSpan.end();
    }
}
