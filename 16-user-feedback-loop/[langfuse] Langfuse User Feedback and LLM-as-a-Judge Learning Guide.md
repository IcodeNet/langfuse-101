# **Langfuse User Feedback & LLM-as-a-Judge Learning Guide**

> **Source-note status:** This is background/source material, not the runnable
> lesson implementation. It uses Next.js and browser/server SDK examples to
> explain the general feedback-loop pattern. The implemented lesson in this
> repository uses React + FastAPI and writes scores server-side with the
> Langfuse Python SDK. For commands and current architecture, use
> [`README.md`](README.md).

This guide outlines our team's standard approach for implementing user feedback in Langfuse and leveraging those user scores as ground truth for automated LLM-as-a-Judge evaluations. By capturing real user interactions, we establish a robust observability loop that helps us find quality issues, build high-confidence evaluation datasets, and continuously refine our AI application architecture.  
To see these concepts in action, [Master LLM Evaluation with LLM as a Judge using Langfuse](https://www.youtube.com/watch?v=QhrLzKbYaGM) walks through setting up custom evaluators, defining scoring rubrics, and testing automated judgments against live production data.

## **1\. Introduction to User Feedback in Langfuse**

In Langfuse, all feedback is recorded as a **Score**. A score is a typed data point attached to a specific **Trace** (the complete execution log of an AI interaction). Scores can be represented as boolean values (such as thumbs-up or thumbs-down), numeric scales (such as 1 to 5 stars), or categorical labels.

By linking feedback scores directly to execution traces, we gain the ability to filter production logs, isolate failing prompts, spot hallucination patterns, and curate high-quality datasets for automated regression testing.

## **2\. Classifying Feedback Signals**

We gather two primary categories of feedback signals from our application across different touchpoints. Understanding the strengths and trade-offs of each allows us to implement a balanced observability strategy.

| Feedback Type | Common Examples | Our Advantage | Trade-Off   |
| :---- | :---- | :---- | :---- |
| **Explicit Feedback** | Thumbs up/down buttons, star rating components, written text comments | Provides an unambiguous, high-confidence signal regarding user satisfaction. | Typically suffers from low response rates; unhappy users are more likely to respond than satisfied ones. |
| **Implicit Feedback** | Copying output text, accepting code suggestions, closing support tickets automatically | Generates high data volume across every interaction without requiring extra user effort. | Requires careful interpretation; behavioral signals can be noisy or ambiguous. |

 

## **3\. Four-Step Implementation Learning Ladder**

To connect a user's action in our browser client directly to our server-side AI execution logs, we implement a clear four-step pipeline.

### **Step 1: Pass the Trace ID to Our Frontend**

When our backend server generates an AI response, Langfuse wraps that execution in a trace. To allow our frontend client to submit a rating against that exact interaction, our backend API must return the active trace identifier (traceId) alongside the generated text stream.

// app/api/chat/route.ts  
import { getActiveTraceId } from "@langfuse/tracing";

export const POST \= observe(async (req: Request) \=\> {  
  const result \= streamText({  
    model: openai("gpt-4o-mini"),  
    messages: convertToModelMessages(messages),  
  });

  // We attach the active trace ID to our UI response stream so the client can reference it  
  return result.toUIMessageStreamResponse({  
    generateMessageId: () \=\> getActiveTraceId() || "",  
  });  
});

### **Step 2: Send Scores from Our Browser Client**

In our frontend application, we install and configure the @langfuse/browser SDK. This client package authenticates using our public API key, ensuring our secret API keys remain secure on the server. We trigger the scoring method whenever a user interacts with our feedback UI components.

// components/FeedbackButtons.tsx  
import { LangfuseBrowserClient } from "@langfuse/browser";

const langfuse \= new LangfuseBrowserClient({  
  publicKey: process.env.NEXT\_PUBLIC\_LANGFUSE\_PUBLIC\_KEY\!,  
  baseUrl: process.env.NEXT\_PUBLIC\_LANGFUSE\_BASE\_URL,  
});

export function FeedbackButtons({ messageId }: { messageId: string }) {  
  const handleFeedback \= async (value: number, comment?: string) \=\> {  
    // We attach the score directly to the server trace using messageId  
    await langfuse.score({  
      traceId: messageId,  
      id: \`user-feedback-${messageId}\`,  
      name: "user-feedback",  
      value: value, // 1 for positive, 0 for negative  
      dataType: "BOOLEAN",  
      comment: comment,  
    });  
  };

  return (  
    \<div\>  
      \<button onClick={() \=\> handleFeedback(1)}\>👍 Good\</button\>  
      \<button onClick={() \=\> handleFeedback(0)}\>👎 Bad\</button\>  
    \</div\>  
  );  
}

### **Step 3: Track Server-Side and Implicit Feedback**

We do not always have to rely on manual button clicks. We can also capture implicit feedback or downstream business outcomes—such as whether a customer support ticket was resolved without human escalation—directly from our backend services using the Node.js server SDK.

// services/feedbackService.ts  
import { Langfuse } from "langfuse";

const langfuse \= new Langfuse();

export async function logTicketOutcome(ticketId: string, traceId: string, resolved: boolean) {  
  await langfuse.score({  
    traceId: traceId,  
    name: "business-outcome",
    value: resolved ? 1 : 0,  
    comment: resolved ? "Resolved automatically by AI agent" : "Escalated to human agent",  
  });  
}

### **Step 4: Analyze and Act on Scores in Our Dashboard**

Once feedback scores begin flowing into our Langfuse observability platform, our engineering team executes several operational workflows:

* **Failure Isolation:** We filter production traces by user-feedback \< 1 to isolate negatively rated responses and examine the underlying prompt chains and model parameters that caused them.  
* **Human Review Queues:** We route ambiguous or low-scoring traces into an **Annotation Queue** where team members perform manual review and root-cause analysis.  
* **Dataset Curation:** We export validated, high-scoring traces into versioned evaluation datasets to run regression tests before deploying prompt or model upgrades.

## **4\. Using User Feedback as Ground Truth for LLM-as-a-Judge**

When our users provide explicit feedback or submit corrected text, they generate our most valuable quality artifact: **ground truth**. Ground truth represents the definitive human consensus on what a successful AI output looks like for our specific domain.

We wire these user feedback scores directly into our automated **LLM-as-a-Judge** evaluation pipelines in Langfuse to automate regression testing, calibrate our grading rubrics, and continuously improve our system accuracy without manual grading overhead.

## **5\. Core Strategies for Feedback-Driven Evaluation**

We apply user feedback across three distinct stages of our AI evaluation lifecycle:

| Strategy | Where It Runs | How We Use User Feedback | Main Benefit   |
| :---- | :---- | :---- | :---- |
| **Dataset Generation** | Offline Experiments | Convert user-approved production outputs directly into the expected\_output field of a test dataset. | Builds highly realistic regression test suites automatically from production traffic. |
| **Judge Calibration** | Historical Traces | Compare automated LLM judge scores against human-submitted scores across identical traces. | Proves that our automated judge aligns with real human preferences before enabling autonomous monitoring. |
| **Correction Alignment** | Custom Evaluators | Pass user-edited corrections into the judge prompt as the target reference text. | Enables our judge to measure semantic deviation from explicit user intent and categorize error types. |

 

## **6\. Four-Step Ground-Truth Evaluation Pipeline**

To establish a continuous evaluation loop where real user preferences govern our automated testing, our team executes the following four-step operational workflow.

### **Step 1: Turn High-Confidence Traces into Offline Datasets**

Instead of writing synthetic test cases by hand, we let our users build our regression suite. Inside the Langfuse dashboard, we filter production logs for interactions where user-feedback equals 1 (positive) or where a user provided a substantive text correction. We select these traces and click **Add to dataset**, mapping our schema as follows:

* The original user input prompt maps to input.  
* The user-approved AI response (or the edited human correction) maps to expected\_output—our baseline ground truth.

### **Step 2: Map Ground Truth Inside Our LLM-as-a-Judge Configuration**

When configuring an offline experiment in Langfuse, we set up an LLM-as-a-Judge evaluator using a standard template (such as Correctness or Factuality). During the variable mapping phase, we link the evaluator's scoring parameters directly to our stored dataset fields:

* {{input}} maps to the dataset item's input.  
* {{output}} maps to the new experimental trace output generated by our model during the test run.  
* {{ground\_truth}} maps to the dataset item's expected\_output.

Our automated judge now evaluates our new model responses directly against the historical baseline validated by real users.

### **Step 3: Calibrate Our Judge Against Human Baseline Scores**

Before trusting an LLM-as-a-Judge to monitor live production traffic autonomously, we must verify that its scoring rubric correlates with human judgment. If our automated judge assigns high correctness scores to outputs that users consistently rated poorly, our evaluation rubric requires refinement.

To execute calibration:

1. We run our automated judge evaluator across a historical sample of traces that already possess explicit user-feedback scores.  
2. We open the Langfuse **Score Analytics** dashboard to compare the distributions of human scores versus automated judge scores side-by-side.  
3. We isolate divergent traces (e.g., where the judge scored 1.0 but human feedback was 0.0), analyze the failure mode, and append targeted few-shot examples to our evaluator prompt to correct the blind spot.

### **Step 4: Inject User Edits into Our Scoring Rubrics**

When users submit explicit corrections, we utilize custom LLM-as-a-Judge prompts that evaluate the semantic divergence between our AI's original attempt and the human correction. By passing {{input}}, {{output}}, and {{user\_correction}} into our scoring rubric, we instruct our evaluator model to categorize the exact failure mode (such as hallucination, formatting mismatch, or tone misalignment) and assign a precise penalty score based on the severity of the edit.

## **7\. Summary & Next Steps for Our Team**

By systematically capturing frontend user feedback and connecting it to our backend tracing architecture, we transform qualitative user reactions into actionable quantitative metrics. Deploying these scores as ground truth inside our LLM-as-a-Judge evaluation pipelines ensures that our engineering improvements remain firmly aligned with real-world user needs and expectations.