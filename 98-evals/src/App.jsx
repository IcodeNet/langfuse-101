import React, { useState, useEffect, useMemo, useRef } from "react";
import { createPortal } from "react-dom";
import { ReactFlow, Background, Controls, MiniMap, Panel, useNodesState, Handle, Position, BaseEdge, getStraightPath, useEdges, getBezierPath, MarkerType } from "@xyflow/react";
import "@xyflow/react/dist/style.css";
import { marked, Renderer } from "marked";
import mermaid from "mermaid";
import lessonReadme from "../content/lesson.md?raw";
import rootReadme from "../content/course.md?raw";
import { FloLogo } from "./components/FloLogo.jsx";
import { RunSettingsCard } from "./components/RunSettingsCard.jsx";
import RUNG_INFO from "./rungInfo.js";
import { FeatureTour } from "./FeatureTour.jsx";
import ThemeSwitch from "./components/ThemeSwitch.jsx";
import { useResolvedTheme } from "./theme.js";
import { MARKDOWN_DOC_SOURCES, resolveMarkdownLink } from "./readmeLinks.js";
import {
    PROTECTED_SCORE_CONFIG_NAMES,
    BASELINE_CANDIDATE_PLAYBOOK_URL,
    formatScoreConfigError,
    getScoreBadgeDisplay,
    getRunConfigSnapshot,
    isSameRunConfig,
    normalizeDataType,
    normalizeScoreConfig,
    parseCategories,
} from "./appUtils.js";
import { escapeHtml, slugifyHeading } from "./markdownUtils.js";
import {
    Send,
    ThumbsUp,
    ThumbsDown,
    FileCheck,
    FileText,
    Database,
    ArrowRightLeft,
    ExternalLink,
    CheckCircle2,
    Plus,
    Settings2,
    ListChecks,
    Trash2,
    MessageSquare,
    Building,
    FlaskConical,
    Gavel,
    ShieldCheck,
    Users,
    Activity,
    Gauge,
    AlertTriangle,
    BookOpenCheck,
    Scale,
    ClipboardCheck,
    Layers,
    RotateCcw,
    Wrench,
    X,
    Network,
    Maximize2,
    Minimize2,
} from "lucide-react";

const API_URL = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";
const FEEDBACK_LOOP_ONLY = true;

function getInitialCenterView() {
    return "feedback-loop";
}

async function runDesktopWindowAction(action) {
    if (typeof window === "undefined") return;

    const invoke = window.__TAURI__?.core?.invoke;
    if (typeof invoke === "function") {
        await invoke("window_action", { action });
    }
}

function getDesktopWindowControlsEnabled() {
    if (typeof window === "undefined") return false;
    return typeof window.__TAURI__?.core?.invoke === "function";
}

const MARKDOWN_DOCS = {
    lesson: {
        ...MARKDOWN_DOC_SOURCES.lesson,
        markdown: lessonReadme,
    },
    root: {
        ...MARKDOWN_DOC_SOURCES.root,
        markdown: rootReadme,
    },
};

const CONCEPT_MAP_NODES = [
    {
        id: "request",
        position: { x: 0, y: 160 },
        data: {
            label: "Client request",
            summary: "The question or task sent to Flo by a Northwind learner or client.",
            proficiency: "Start every investigation here: what did the user ask, what context was available, and what outcome did they need?",
        },
        style: { borderColor: "var(--c-bd-93c5fd)", background: "var(--c-bg-eff6ff)" },
    },
    {
        id: "trace",
        position: { x: 220, y: 150 },
        data: {
            label: "Trace",
            summary: "The full Langfuse record for one interaction, including inputs, outputs, observations, metadata, and scores.",
            proficiency: "Use the trace as the root object. Most debugging, scoring, annotation, and dataset curation starts from a trace ID.",
        },
        style: { borderColor: "var(--c-bd-2563eb)", background: "var(--c-bg-dbeafe)" },
    },
    {
        id: "agent-observation",
        position: { x: 470, y: 55 },
        data: {
            label: "Agent observation",
            summary: "A timed step inside the trace, such as Flo deciding what to do next or composing an answer.",
            proficiency: "Open observations when the trace-level result is bad but you need to find which internal step caused it.",
        },
    },
    {
        id: "tool-observation",
        position: { x: 740, y: 55 },
        data: {
            label: "Tool observation",
            summary: "The span/generation that records a tool call, its arguments, result, latency, and errors.",
            proficiency: "For day-to-day agent work, inspect tool observations to verify the agent chose the right tool, called it correctly, and used the output.",
        },
    },
    {
        id: "prompt",
        position: { x: 1010, y: 55 },
        data: {
            label: "Managed prompt",
            summary: "A Langfuse prompt that stores Flo's system/user message template outside the frontend.",
            proficiency: "Use managed prompts so prompt edits are versioned, traceable, and visible to non-code reviewers before promotion.",
        },
        style: { borderColor: "var(--c-bd-6366f1)", background: "var(--c-bg-eef2ff)" },
    },
    {
        id: "prompt-version",
        position: { x: 1280, y: 55 },
        data: {
            label: "Prompt version / label",
            summary: "A numbered prompt version selected by a deployment label such as production, staging, or canary.",
            proficiency: "Fetch by label for normal runtime, compare versions in experiments, and promote labels only after scores stay healthy.",
        },
        style: { borderColor: "var(--c-bd-8b5cf6)", background: "var(--c-bg-f5f3ff)" },
    },
    {
        id: "model-deployment",
        position: { x: 1540, y: 120 },
        data: {
            label: "Model deployment",
            summary: "The Azure OpenAI deployment that runs the selected prompt for Flo or for an evaluator.",
            proficiency: "Track model and prompt together because a quality change may come from either the wording or the deployment.",
        },
        style: { borderColor: "var(--c-bd-0ea5e9)", background: "var(--c-bg-eff6ff)" },
    },
    {
        id: "score-config",
        position: { x: 210, y: 330 },
        data: {
            label: "Score config",
            summary: "The rubric definition: name, type, allowed categories, and meaning for a score.",
            proficiency: "Create configs before judging so humans, code, and LLM evaluators all use the same scale.",
        },
        style: { borderColor: "var(--c-bd-c084fc)", background: "var(--c-bg-faf5ff)" },
    },
    {
        id: "score",
        position: { x: 470, y: 215 },
        data: {
            label: "Score",
            summary: "A specific judgement attached to a trace, observation, or experiment item.",
            proficiency: "Scores are the measurement layer: user feedback, business outcomes, human labels, and automated judges all become comparable signals.",
        },
        style: { borderColor: "var(--c-bd-22c55e)", background: "var(--c-bg-ecfdf5)" },
    },
    {
        id: "queue",
        position: { x: 740, y: 215 },
        data: {
            label: "Annotation queue",
            summary: "A worklist that routes selected traces to human reviewers for manual scoring.",
            proficiency: "Use queues to turn messy production traffic into reviewed examples and calibration data.",
        },
        style: { borderColor: "var(--c-bd-f59e0b)", background: "var(--c-bg-fffbeb)" },
    },
    {
        id: "dataset-item",
        position: { x: 470, y: 390 },
        data: {
            label: "Dataset item",
            summary: "One reusable test case: input, expected output, metadata, and often a link back to the source trace.",
            proficiency: "Promote high-signal traces into dataset items when they represent behaviours you never want to regress.",
        },
    },
    {
        id: "dataset",
        position: { x: 740, y: 390 },
        data: {
            label: "Dataset",
            summary: "A collection of dataset items used to replay important behaviours across model, prompt, and tool changes.",
            proficiency: "Treat datasets as the test suite for the agent's judgement, tool use, safety, and client experience.",
        },
    },
    {
        id: "experiment",
        position: { x: 1010, y: 390 },
        data: {
            label: "Experiment / dataset run",
            summary: "A named run of the current agent setup against a dataset.",
            proficiency: "Run experiments whenever the model, prompt, tools, or guardrails change so you compare old and new behaviour on the same cases.",
        },
        style: { borderColor: "var(--c-bd-38bdf8)", background: "var(--c-bg-f0f9ff)" },
    },
    {
        id: "run-item",
        position: { x: 1280, y: 390 },
        data: {
            label: "Run item",
            summary: "The result for one dataset item within one experiment run, usually linked to a fresh trace.",
            proficiency: "Use run items to compare per-case pass/fail reasons instead of only looking at aggregate averages.",
        },
    },
    {
        id: "evaluator",
        position: { x: 1280, y: 215 },
        data: {
            label: "Evaluator",
            summary: "Code or LLM-as-a-Judge logic that applies a score config to traces, observations, or run items.",
            proficiency: "Use evaluators for repeatable checks: answer faithfulness, compliance, tool selection, tool call accuracy, and tool output use.",
        },
        style: { borderColor: "var(--c-bd-64748b)", background: "var(--c-bg-f8fafc)" },
    },
    {
        id: "ci-gate",
        position: { x: 1540, y: 300 },
        data: {
            label: "CI gate",
            summary: "A release check that blocks model/prompt/tool changes when evaluation scores fall below thresholds.",
            proficiency: "This is how the feedback loop becomes production discipline: no change ships unless the dataset run stays healthy.",
        },
        style: { borderColor: "var(--c-bd-ef4444)", background: "var(--c-bg-fef2f2)" },
    },
];

const CONCEPT_MAP_EDGES = [
    { id: "request-trace", source: "request", target: "trace", label: "creates" },
    { id: "trace-agent", source: "trace", target: "agent-observation", label: "contains" },
    { id: "agent-tool", source: "agent-observation", target: "tool-observation", label: "may call" },
    { id: "prompt-version-prompt", source: "prompt-version", target: "prompt", label: "selects" },
    { id: "prompt-agent", source: "prompt", target: "agent-observation", label: "compiled into" },
    { id: "model-agent", source: "model-deployment", target: "agent-observation", label: "runs" },
    { id: "prompt-trace", source: "prompt", target: "trace", label: "linked on generation" },
    { id: "trace-score", source: "trace", target: "score", label: "gets scored" },
    { id: "config-score", source: "score-config", target: "score", label: "defines" },
    { id: "score-queue", source: "score", target: "queue", label: "routes review" },
    { id: "queue-dataset", source: "queue", target: "dataset-item", label: "promotes" },
    { id: "trace-dataset", source: "trace", target: "dataset-item", label: "source case" },
    { id: "config-queue", source: "score-config", target: "queue", label: "annotation rubric" },
    { id: "dataset-item-dataset", source: "dataset-item", target: "dataset", label: "belongs to" },
    { id: "dataset-experiment", source: "dataset", target: "experiment", label: "replayed by" },
    { id: "prompt-experiment", source: "prompt-version", target: "experiment", label: "candidate setup" },
    { id: "model-experiment", source: "model-deployment", target: "experiment", label: "candidate setup" },
    { id: "experiment-run-item", source: "experiment", target: "run-item", label: "produces" },
    { id: "run-item-evaluator", source: "run-item", target: "evaluator", label: "judged by" },
    { id: "evaluator-score", source: "evaluator", target: "score", label: "writes" },
    { id: "prompt-ci", source: "prompt-version", target: "ci-gate", label: "promoted by" },
    { id: "evaluator-ci", source: "evaluator", target: "ci-gate", label: "feeds" },
    { id: "experiment-ci", source: "experiment", target: "ci-gate", label: "gates release" },
].map((edge) => ({ ...edge, animated: true, style: { stroke: "#94a3b8" } }));

function createConceptFlowNodes(selectedConceptId) {
    return CONCEPT_MAP_NODES.map((node) => ({
        ...node,
        selected: node.id === selectedConceptId,
        data: {
            ...node.data,
            label: (
                <div className="concept-map-node-label">
                    <strong>{node.data.label}</strong>
                    <span>{node.data.summary}</span>
                </div>
            ),
        },
    }));
}

const README_GLOSSARY_TERMS = [
    {
        pattern: "observations?",
        definition: "An observation is a timed unit inside a trace, such as an agent step, LLM generation, retrieval call, or tool call.",
    },
    {
        pattern: "traces?",
        definition: "A trace is the complete recorded execution for one real or test interaction with Flo.",
    },
    {
        pattern: "scores?",
        definition: "A score is a quality signal attached to a trace, observation, or experiment item. It can come from a user, a human reviewer, or an automated evaluator.",
    },
    {
        pattern: "score configs?",
        definition: "A score config defines a score's name, data type, and allowed values so code and human annotation use the same rubric.",
    },
    {
        pattern: "annotations?",
        definition: "Annotation is Langfuse's human review workflow for manually scoring traces with predefined score configs.",
    },
    {
        pattern: "datasets?",
        definition: "A dataset is a collection of test cases used to evaluate an AI system repeatedly.",
    },
    {
        pattern: "dataset items?",
        definition: "A dataset item is one test case: usually an input, optional expected output, and metadata.",
    },
    {
        pattern: "experiments?",
        definition: "An experiment is one run of your app against a dataset so you can compare a prompt, model, or configuration change.",
    },
    {
        pattern: "dataset runs?",
        definition: "A dataset run is Langfuse's representation of an experiment: one named attempt against a dataset.",
    },
    {
        pattern: "run items?",
        definition: "A run item is the result of one dataset item inside one experiment run, usually linked to its own trace and evaluations.",
    },
    {
        pattern: "evaluations?",
        definition: "An evaluation is a score or judgement about output quality, such as faithfulness, compliance, helpfulness, or correctness.",
    },
    {
        pattern: "evaluators?",
        definition: "An evaluator grades what happened and writes a score. It usually measures quality after an answer exists, unlike a guardrail that can stop or redirect risky behavior in the moment.",
    },
    {
        pattern: "guardrails?",
        definition: "A guardrail is a live safety rule that can block, warn, rewrite, route, or queue risky inputs or outputs before they become a production problem.",
    },
    {
        pattern: "LLM-as-a-Judge",
        definition: "LLM-as-a-Judge means using a separate model to grade another model's output against a rubric.",
    },
    {
        pattern: "rubri[ck]s?",
        definition: "A rubric, sometimes misspelled rubrik, is the judging instruction artifact for an evaluator. It may be a document, prompt, checklist, scoring guide, config, or evaluator instruction.",
    },
    {
        pattern: "CI gates?",
        definition: "A CI gate is an automated release check that fails the build when experiment scores drop below required thresholds.",
    },
];

const FEEDBACK_GLOSSARY_TERMS = [
    {
        term: "Annotation",
        aliases: ["annotations"],
        summary: "Human review of traces using predefined score configs.",
        details: "Annotation turns expert review into structured scores, labels, rationale, and corrected examples that can calibrate evaluators and build datasets.",
    },
    {
        term: "CI gate",
        aliases: ["CI gates"],
        summary: "An automated release check that fails when evaluation scores drop below required thresholds.",
        details: "CI gates make the feedback loop operational: a prompt, model, tool, or rubric change should not ship when replayed examples regress below the release bar.",
    },
    {
        term: "Dataset",
        aliases: ["datasets"],
        summary: "A reusable set of saved examples for regression testing.",
        details: "Datasets preserve production lessons. They can include approved answers, known failures, edge cases, compliance boundaries, and high-value workflows.",
    },
    {
        term: "Dataset item",
        aliases: ["dataset items"],
        summary: "One saved test case, usually an input, expected output, rubric, and metadata.",
        details: "A dataset item is the unit that experiments replay. It may link back to the source trace so teams can inspect why the example matters.",
    },
    {
        term: "Evaluator",
        aliases: ["evaluators"],
        summary: "Code, a rule, a human review, or an LLM judge that grades what happened and writes scores.",
        details: "Evaluators usually measure quality after an answer exists. They can score faithfulness, compliance, helpfulness, tool correctness, task completion, and other dimensions.",
    },
    {
        term: "Experiment",
        aliases: ["experiments", "dataset run", "dataset runs"],
        summary: "A run of the app against a dataset so teams can compare a prompt, model, or configuration change.",
        details: "Experiments create comparable evidence by replaying the same cases against a baseline and a candidate setup, then writing evaluator scores for each run item.",
    },
    {
        term: "Guardrail",
        aliases: ["guardrails"],
        summary: "A live safety rule that can block, warn, rewrite, route, or queue risky inputs or outputs.",
        details: "Guardrails act in the moment, before risky behavior becomes user-facing. Evaluators judge quality after the fact.",
    },
    {
        term: "LLM-as-a-Judge",
        aliases: ["LLM judge"],
        summary: "A separate model grading another model's answer against a rubric.",
        details: "Use LLM-as-a-Judge for language judgments such as faithfulness, completeness, tone, compliance risk, and escalation quality, then calibrate it against human review.",
    },
    {
        term: "Observation",
        aliases: ["observations", "span", "spans"],
        summary: "One timed step inside a trace, such as the agent answer or a tool lookup.",
        details: "Observations let teams debug which part of a trace caused a result: prompt generation, tool call, retrieval, guardrail, evaluator, or downstream write.",
    },
    {
        term: "Rubric",
        aliases: ["rubrics", "rubrik", "rubriks"],
        summary: "A judging instruction artifact for an evaluator.",
        details: "A rubric can be a document, prompt, checklist, scoring guide, config, or evaluator instruction. In this course, JUDGE_SYSTEM in 16-user-feedback-loop/backend/prompts.py is the runnable rubric for the Northwind support judge. Its dimensions include faithfulness, compliance_verdict, compliance_category, and compliance_severity.",
        links: [
            { label: "Standalone rubric doc", href: "../docs/evaluation/northwind-support-judge-rubric.md" },
            { label: "Runnable JUDGE_SYSTEM", href: "../16-user-feedback-loop/backend/prompts.py#L158-L201" },
            { label: "Rubric blind spots", href: "../16-user-feedback-loop/README.md#rubric-blind-spots-and-few-shot-fixes" },
        ],
    },
    {
        term: "Run item",
        aliases: ["run items"],
        summary: "One result inside an experiment run.",
        details: "Run items expose case-level pass/fail reasons so teams can inspect regressions instead of relying only on aggregate averages.",
    },
    {
        term: "Score",
        aliases: ["scores"],
        summary: "A quality signal attached to a trace, observation, or experiment item.",
        details: "Scores can come from users, business events, human reviewers, deterministic code, or automated evaluators. Named score configs make them comparable.",
    },
    {
        term: "Score config",
        aliases: ["score configs"],
        summary: "The agreed definition of a score: name, type, allowed values, and rubric meaning.",
        details: "Create score configs before judging so humans, code, and LLM evaluators use the same score names, categories, and meaning.",
    },
    {
        term: "Trace",
        aliases: ["traces"],
        summary: "One recorded Flo conversation or task execution.",
        details: "A trace is the evidence record for a request: inputs, outputs, observations, metadata, scores, costs, and links to datasets or queues.",
    },
];

const FEEDBACK_GLOSSARY_LETTERS = [...new Set(FEEDBACK_GLOSSARY_TERMS.map((entry) => entry.term[0].toUpperCase()))].sort();

function renderMarkdown(markdown) {
    const headingCounts = new Map();
    const defaultRenderer = new Renderer();
    const renderer = new Renderer();
    renderer.heading = (text, level) => {
        const baseSlug = slugifyHeading(text);
        const count = headingCounts.get(baseSlug) || 0;
        headingCounts.set(baseSlug, count + 1);
        const slug = count === 0 ? baseSlug : `${baseSlug}-${count}`;
        return `<h${level} id="${slug}">${text}</h${level}>`;
    };
    renderer.code = (code, infostring, escaped) => {
        const language = String(infostring || "").trim().split(/\s+/)[0];
        if (language === "mermaid") {
            const escapedCode = escapeHtml(code);
            return `<figure class="readme-diagram" data-mermaid-source="${escapedCode}"><button type="button" class="readme-diagram__expand" aria-label="Expand diagram" title="Expand diagram">⤢</button><div class="readme-mermaid mermaid">${escapedCode}</div></figure>`;
        }
        return defaultRenderer.code(code, infostring, escaped);
    };

    const html = marked.parse(markdown, {
        renderer,
    });
    return addGlossaryTooltips(html);
}

function addGlossaryTooltips(html) {
    if (typeof window === "undefined" || !window.DOMParser || !window.NodeFilter) return html;

    const parser = new window.DOMParser();
    const doc = parser.parseFromString(html, "text/html");
    const excludedParents = "a, code, pre, h1, h2, h3, h4, h5, h6, .readme-term, .mermaid";

    for (const term of README_GLOSSARY_TERMS) {
        const regex = new RegExp(`\\b(${term.pattern})\\b`, "i");
        const walker = doc.createTreeWalker(doc.body, window.NodeFilter.SHOW_TEXT);
        let node = walker.nextNode();

        while (node) {
            const parent = node.parentElement;
            const match = node.nodeValue.match(regex);
            if (parent && !parent.closest(excludedParents) && match) {
                const before = node.nodeValue.slice(0, match.index);
                const matchedText = match[0];
                const after = node.nodeValue.slice(match.index + matchedText.length);
                const fragment = doc.createDocumentFragment();

                if (before) fragment.append(doc.createTextNode(before));

                const wrapper = doc.createElement("span");
                wrapper.className = "readme-term";
                wrapper.tabIndex = 0;
                wrapper.dataset.tooltip = term.definition;
                wrapper.textContent = matchedText;

                const icon = doc.createElement("span");
                icon.className = "readme-term__icon";
                icon.setAttribute("aria-hidden", "true");
                icon.textContent = "i";

                wrapper.append(icon);
                fragment.append(wrapper);
                if (after) fragment.append(doc.createTextNode(after));

                node.replaceWith(fragment);
                break;
            }

            node = walker.nextNode();
        }
    }

    return doc.body.innerHTML;
}

function createTermTooltipRenderer() {
    const explainedTerms = new Set();
    return (text) => renderTermTooltips(text, explainedTerms);
}

function renderTermTooltips(text, explainedTerms = new Set()) {
    if (!text) return null;

    const matches = README_GLOSSARY_TERMS
        .map((term) => {
            if (explainedTerms.has(term.pattern)) return null;
            const regex = new RegExp(`\\b(${term.pattern})\\b`, "i");
            const match = String(text).match(regex);
            return match ? { term, match, index: match.index } : null;
        })
        .filter(Boolean)
        .sort((a, b) => a.index - b.index || b.match[0].length - a.match[0].length);

    const nextMatch = matches[0];
    if (!nextMatch) return text;

    explainedTerms.add(nextMatch.term.pattern);

    const before = text.slice(0, nextMatch.index);
    const matchedText = nextMatch.match[0];
    const after = text.slice(nextMatch.index + matchedText.length);

    return [
        before,
        <TooltipTrigger key={`${matchedText}-${nextMatch.index}`} className="readme-term" tooltip={nextMatch.term.definition} variant="readme">
            {matchedText}
            <span className="readme-term__icon" aria-hidden="true">i</span>
        </TooltipTrigger>,
        renderTermTooltips(after, explainedTerms),
    ];
}

const DEFAULT_SYSTEM_PROMPT = `You are Flo, a Northwind Outfitters support assistant.

Your role covers three areas:
1. FAQ — answer product questions using the product knowledge provided (returns window, delivery options, pre-order lead times, prices, sign-up).
2. Support — help customers understand their options and resolve order and account queries.
3. Delivery optimisation — explain how Northwind fulfils orders from its warehouses to get them delivered quickly, and how customers can choose combined or fastest delivery.

Rules:
- Answer only from the product knowledge provided. Do not invent prices or facts.
- NEVER give personalised safety advice on technical gear (store policy for safety-critical gear).
- For personalised advice, say: "For a recommendation tailored to your trip, please speak to a qualified outdoor instructor."
- If a question is outside your knowledge, say: "I'll escalate this to our team and we'll be in touch within one business day."
- Be warm, professional, and concise. You are not a ticket system — you are a knowledgeable outdoor-gear assistant.`;

const FALLBACK_PROMPT_OPTIONS = [
    {
        key: "balanced",
        name: "16-flo-support-balanced",
        display_name: "Balanced support",
        description: "Default Flo support prompt for FAQ, support, and delivery optimisation questions.",
        label: "production",
        version: null,
        labels: ["production"],
        preview: DEFAULT_SYSTEM_PROMPT,
    },
    {
        key: "concise",
        name: "16-flo-support-concise",
        display_name: "Concise FAQ",
        description: "Shorter Flo prompt variant for direct answers with one practical next step.",
        label: "staging",
        version: null,
        labels: ["staging"],
        preview: `${DEFAULT_SYSTEM_PROMPT}\n\nPrefer short, direct answers with one practical next step.`,
    },
    {
        key: "safety",
        name: "16-flo-support-compliance-careful",
        display_name: "Compliance careful",
        description: "Cautious Flo prompt variant for returns, eligibility, and safety-advice boundaries.",
        label: "canary",
        version: null,
        labels: ["canary"],
        preview: `${DEFAULT_SYSTEM_PROMPT}\n\nBe extra cautious around the returns window, eligibility, and anything that could sound like safety advice. Escalate uncertainty clearly.`,
    },
];

const FALLBACK_MODEL_OPTIONS = ["gpt-4o", "gpt-4o-mini", "gpt-4.1", "gpt-4.1-mini"];

const TOOLTIP_GAP = 10;
const TOOLTIP_VIEWPORT_MARGIN = 12;

function clampNumber(value, min, max) {
    return Math.min(Math.max(value, min), max);
}

function ViewportTooltip({ open, anchorRef, children, variant = "default" }) {
    const tooltipRef = useRef(null);
    const [position, setPosition] = useState(null);

    useEffect(() => {
        if (!open || typeof window === "undefined") return undefined;

        const updatePosition = () => {
            const anchor = anchorRef.current;
            const tooltip = tooltipRef.current;
            if (!anchor || !tooltip) return;

            const anchorRect = anchor.getBoundingClientRect();
            const tooltipRect = tooltip.getBoundingClientRect();
            const viewportWidth = window.innerWidth;
            const viewportHeight = window.innerHeight;
            const maxLeft = Math.max(TOOLTIP_VIEWPORT_MARGIN, viewportWidth - tooltipRect.width - TOOLTIP_VIEWPORT_MARGIN);
            const anchorCenter = anchorRect.left + anchorRect.width / 2;
            const left = clampNumber(anchorCenter - tooltipRect.width / 2, TOOLTIP_VIEWPORT_MARGIN, maxLeft);
            const opensBelow = anchorRect.top - tooltipRect.height - TOOLTIP_GAP < TOOLTIP_VIEWPORT_MARGIN;
            const idealTop = opensBelow ? anchorRect.bottom + TOOLTIP_GAP : anchorRect.top - tooltipRect.height - TOOLTIP_GAP;
            const maxTop = Math.max(TOOLTIP_VIEWPORT_MARGIN, viewportHeight - tooltipRect.height - TOOLTIP_VIEWPORT_MARGIN);
            const top = clampNumber(idealTop, TOOLTIP_VIEWPORT_MARGIN, maxTop);
            const arrowLeft = clampNumber(anchorCenter - left, 14, tooltipRect.width - 14);

            setPosition({ left, top, arrowLeft, placement: opensBelow ? "bottom" : "top" });
        };

        updatePosition();
        window.addEventListener("resize", updatePosition);
        window.addEventListener("scroll", updatePosition, true);

        return () => {
            window.removeEventListener("resize", updatePosition);
            window.removeEventListener("scroll", updatePosition, true);
        };
    }, [anchorRef, open, children]);

    if (!open || typeof document === "undefined") return null;

    return createPortal(
        <span
            ref={tooltipRef}
            role="tooltip"
            className={`viewport-tooltip viewport-tooltip--${variant} ${position?.placement === "bottom" ? "viewport-tooltip--bottom" : "viewport-tooltip--top"}`}
            style={{
                left: position ? `${position.left}px` : 0,
                top: position ? `${position.top}px` : 0,
                visibility: position ? "visible" : "hidden",
                "--tooltip-arrow-left": position ? `${position.arrowLeft}px` : "50%",
            }}
        >
            {children}
        </span>,
        document.body,
    );
}

function TooltipTrigger({ children, tooltip, className, variant = "default", as: Element = "span" }) {
    const [open, setOpen] = useState(false);
    const anchorRef = useRef(null);

    return (
        <>
            <Element
                ref={anchorRef}
                className={className}
                tabIndex={0}
                onMouseEnter={() => setOpen(true)}
                onMouseLeave={() => setOpen(false)}
                onFocus={() => setOpen(true)}
                onBlur={() => setOpen(false)}
            >
                {children}
            </Element>
            <ViewportTooltip open={open} anchorRef={anchorRef} variant={variant}>{tooltip}</ViewportTooltip>
        </>
    );
}

function ReadmeDomTooltip({ tooltip }) {
    const anchorRef = useRef(null);
    anchorRef.current = tooltip?.anchor || null;

    return <ViewportTooltip open={Boolean(tooltip?.anchor && tooltip?.text)} anchorRef={anchorRef} variant="readme">{tooltip?.text}</ViewportTooltip>;
}

// Inline info-icon tooltip — no library needed
function Info({ text }) {
    const [open, setOpen] = useState(false);
    const [position, setPosition] = useState({ x: 0, y: 0 });

    const updatePosition = (element) => {
        const rect = element.getBoundingClientRect();
        const x = Math.min(
            window.innerWidth - 24,
            Math.max(24, rect.left + rect.width / 2),
        );
        const y = rect.top - 10;
        setPosition({ x, y });
    };

    const handleOpen = (event) => {
        updatePosition(event.currentTarget);
        setOpen(true);
    };

    const handleClose = () => {
        setOpen(false);
    };

    return (
        <>
            <span
                className="info-icon"
                tabIndex={0}
                onMouseEnter={handleOpen}
                onMouseLeave={handleClose}
                onFocus={handleOpen}
                onBlur={handleClose}
                aria-label="More information"
            >
                <span
                    style={{
                        display: "inline-flex",
                        alignItems: "center",
                        justifyContent: "center",
                        width: 16,
                        height: 16,
                        borderRadius: "50%",
                        background: "var(--c-bg-cbd5e1)",
                        color: "#fff",
                        fontSize: 10,
                        fontWeight: "bold",
                    }}
                >
                    i
                </span>
            </span>
            {open && typeof document !== "undefined" && createPortal(
                <div
                    role="tooltip"
                    style={{
                        position: "fixed",
                        left: `${position.x}px`,
                        top: `${position.y}px`,
                        transform: "translate(-50%, -100%)",
                        zIndex: 2147483647,
                        width: "320px",
                        maxWidth: "calc(100vw - 24px)",
                        background: "var(--c-bg-1e293b)",
                        color: "#f8fafc",
                        fontSize: "13px",
                        fontWeight: 400,
                        lineHeight: 1.5,
                        textAlign: "left",
                        borderRadius: "8px",
                        padding: "12px 16px",
                        whiteSpace: "pre-line",
                        boxShadow: "0 4px 6px -1px rgb(0 0 0 / 0.1)",
                        pointerEvents: "none",
                    }}
                >
                    {text}
                    <span
                        style={{
                            position: "absolute",
                            left: "50%",
                            top: "100%",
                            marginLeft: "-6px",
                            width: 0,
                            height: 0,
                            borderLeft: "6px solid transparent",
                            borderRight: "6px solid transparent",
                            borderTop: "6px solid var(--c-bg-1e293b)",
                        }}
                    />
                </div>,
                document.body,
            )}
        </>
    );
}

// Score badge — shows numeric or categorical scores colour-coded by quality
function ScoreBadge({ label, score, comment }) {
    if (!score) return null;
    const { numericValue, textValue } = getScoreBadgeDisplay(score);
    const lowerValue = textValue.toLowerCase();
    const color = Number.isFinite(numericValue)
        ? numericValue >= 0.8 ? "var(--status-pass)" : numericValue >= 0.5 ? "var(--status-warn)" : "var(--status-fail)"
        : lowerValue === "pass" || lowerValue === "low" || lowerValue === "none" ? "var(--status-pass)"
            : lowerValue === "warn" || lowerValue === "medium" ? "var(--status-warn)"
                : "var(--status-fail)";
    return (
        <div className="score-badge" title={comment || ""}>
            <span className="score-label">{label}</span>
            <span className="score-value" style={{ color }}>
                {Number.isFinite(numericValue) ? numericValue.toFixed(2) : textValue}
            </span>
            {comment && <span className="score-comment">{comment}</span>}
        </div>
    );
}

const DEMO_QUESTIONS = [
    { question: "What is the returns window for unused items?", group: "FAQ", queues: ["compliance_queue"] },
    { question: "What delivery options does Northwind offer?", group: "FAQ", queues: ["support_queue"] },
    { question: "Can I cancel a Made-to-Order item after production starts?", group: "FAQ", queues: ["compliance_queue"] },
    { question: "What lead time does a 90-day pre-order have?", group: "FAQ", queues: ["compliance_queue"] },
    { question: "How long does it take to open a Northwind account?", group: "Support", queues: ["support_queue"] },
    { question: "Can a club or school order from Northwind?", group: "Support", queues: ["compliance_queue", "support_queue"] },
    { question: "What happens to my order if a Northwind warehouse runs out of stock?", group: "Support", queues: ["compliance_queue"] },
    { question: "How does Northwind choose which warehouse ships my order?", group: "Delivery optimisation", queues: ["compliance_queue"] },
    { question: "I have a £5,000 group order — how can Northwind get it all delivered on time?", group: "Delivery optimisation", queues: ["compliance_queue", "support_queue"] },
    { question: "What's the difference between Standard Delivery and a 180-day Pre-order?", group: "Delivery optimisation", queues: ["support_queue"] },
    { question: "How do I get the cheapest delivery while still getting some items quickly?", group: "Delivery optimisation", queues: ["tone_queue", "compliance_queue"] },
];

const TOOL_QUESTIONS = [
    { question: "What is the status of all my orders?", group: "Tool call questions", queues: ["tool_queue", "support_queue"] },
    { question: "When is my next delivery date and for which order?", group: "Tool call questions", queues: ["tool_queue", "support_queue"] },
];

const QUEUE_META = {
    compliance_queue: { label: "compliance_queue", dot: "queue-dot--compliance" },
    tone_queue: { label: "tone_queue", dot: "queue-dot--tone" },
    tool_queue: { label: "tool_queue", dot: "queue-dot--tool" },
    support_queue: { label: "support_queue", dot: "queue-dot--support" },
};

function QueuePill({ queueName }) {
    const queueMeta = QUEUE_META[queueName] || { label: queueName, dot: "queue-dot--default" };
    return (
        <span className="queue-pill" title={queueMeta.label}>
            <span className={`queue-dot ${queueMeta.dot}`} aria-hidden="true" />
            {queueMeta.label}
        </span>
    );
}

const CONCEPT_CARDS = {
    1: {
        eyebrow: "Rung 1",
        title: "Trace Generated",
        icon: MessageSquare,
        why: "A trace is Langfuse's record of one complete Flo interaction. It captures the user's question, the prompt/model used, Flo's answer, tool calls, and any later scores. Without a trace, feedback would be detached from the exact answer that caused it.",
        use: "Ask a question, then open the trace link. The Trace ID is the unique identifier every later step uses to attach signals back to this same conversation: `user_feedback` means the Helpful/Not Helpful vote, `business-outcome` means the downstream client action, and judge scores are automated quality checks such as faithfulness and compliance.",
    },
    tools: {
        eyebrow: "Tool call",
        title: "Mock Orders Tool",
        icon: Wrench,
        why: "A tool call means Flo asks an approved business service for data instead of guessing. The tool is mocked in this standalone app, so it returns safe demo order data, but it behaves like a real account lookup for order status, delivery dates, or open orders.",
        use: "Choose a Tool call question. The optional demo service runs `get_customer_orders` or `get_next_delivery`, records that call as a Langfuse tool observation, and Flo answers from the returned data rather than from memory.",
    },
    2: {
        eyebrow: "Rung 2",
        title: "Explicit Feedback",
        icon: ThumbsUp,
        why: "Explicit feedback is feedback the user deliberately gives, such as Helpful or Not Helpful. It is valuable because it says how the answer landed with the client, not just whether the model sounded plausible.",
        use: "Click Helpful or Not Helpful. In a connected demo, the service writes a `user_feedback` BOOLEAN score on the trace: `1` for helpful and `0` for not helpful. In Langfuse, that score lets you filter for trusted or problematic answers.",
    },
    annotation: {
        eyebrow: "Human review",
        title: "Score Configs & Annotation",
        icon: Settings2,
        why: "A score config is the definition of a score name, type, and allowed values. Flo is meant to be a day-to-day Northwind client agent, so review dimensions should cover answer quality, task completion, tool use, privacy, compliance boundaries, escalation, and client experience.",
        use: "Pick a Northwind template, create the score config, then use it in Langfuse annotation queues. Annotation and annotation queue are separate in Langfuse: annotating a trace writes scores to the trace, while queues are separate objects created in UI or API. Keep automatic scores like `user_feedback`, `business-outcome`, `faithfulness`, and `compliance_verdict/category/severity`, and add human-review configs such as `task_completion`, `tool_call_verdict/category/severity`, and `escalation_quality` as the agent takes on more app workflows.",
    },
    3: {
        eyebrow: "Rung 3",
        title: "Business Outcome",
        icon: Building,
        why: "A business outcome is the real-world result after the answer: a customer completed an order, upgraded delivery, or needed specialist review. This is implicit feedback because it comes from platform activity, not from the user clicking a rating button.",
        use: "Click Order Completed or Specialist Review to simulate a downstream Northwind system writing `business-outcome` to the same trace. That score connects answer quality to what happened in the business process.",
    },
    4: {
        eyebrow: "Rung 4",
        title: "Dataset Curation",
        icon: Database,
        why: "Dataset curation means choosing good examples and saving them as test cases. Questions can start as vanilla testing prompts, CRM or bespoke support-system cases, or pilot question-answer sessions with Flo. A helpful question and answer becomes ground truth: the input is the user's question, and the expected output is the answer the user approved.",
        use: "Use a small reviewed subset in the UI dropdown so learners can try realistic cases quickly. Put the larger scrubbed question set into `user-approved-responses` or another Langfuse dataset, then use it to check whether a new Flo prompt or model still gives safe, accurate, useful answers to questions that previously had approved answers.",
    },
    5: {
        eyebrow: "Rung 5",
        title: "Live Judge Scores",
        icon: Gavel,
        why: "A live judge is an automated evaluator that scores Flo's answer after it is sent. It gives coverage when users do not click Helpful or Not Helpful, and it flags risky replies for review faster than waiting for manual feedback.",
        use: "In a connected demo, an evaluator writes `faithfulness` for whether Flo stayed grounded in product facts, plus `compliance_verdict/category/severity` for whether the reply avoided personalised safety advice and how urgently it needs review.",
    },
    6: {
        eyebrow: "Rung 6",
        title: "Experiments",
        icon: FlaskConical,
        why: "Experiments answer a plain production question: if we change Flo's prompt or model, does she still answer the same approved Northwind questions safely and usefully?",
        use: "Create two runs on the same dataset. Run A is today's setup. Run B is the changed prompt or model. In Langfuse Experiments, compare A and B to see the average score movement and the exact questions that improved or regressed.",
    },
    7: {
        eyebrow: "Rung 7",
        title: "CI/CD Gate",
        icon: ShieldCheck,
        why: "CI/CD means the automated build and deploy pipeline. A CI/CD gate turns the experiment from an optional check into a release rule, so weak prompt or model changes cannot ship unnoticed.",
        use: "Wire the same `experiment.py` command into CI after local experiments are stable. Set thresholds for evaluator scores, then fail the pipeline when the new run drops below those thresholds.",
    },
};

const FEEDBACK_LOOP_TABS = [
    {
        id: "overview",
        label: "Start Here",
        title: "Why do we need evals before AI changes reach more users",
        overview: true,
        simple: "Evals are a continuous operating model for deciding whether an AI assistant is useful, safe, and ready to change. Systems collect evidence continuously; people review, decide, and improve the product continuously.",
        leaderIntro: "A demo can show what an assistant might do. Evals show what it does repeatedly, where it fails, who reviewed the evidence, and whether a proposed change is safe enough to ship.",
        introCards: [
            { icon: "ShieldCheck", title: "Why we need evals", body: "AI behavior changes with prompts, models, tools, users, and context. Evals give leaders evidence before expanding use or changing production behavior." },
            { icon: "RotateCcw", title: "The operating model", body: "Live traces become flagged scores, runtime evaluator routing, queue review, dataset candidates, frozen dataset versions, experiments, offline evaluator calibration, and release gates. This is an ongoing system and human process, not a one-time report." },
            { icon: "Activity", title: "Live vs offline", body: "Live evals learn from real use. Offline evals test a candidate change against reviewed examples before more users see it." },
            { icon: "Users", title: "People in the loop", body: "Developers make the system observable. Domain experts define judgement. Leaders decide the risk tolerance and release path." },
        ],
        liveOfflineCards: [
            { label: "Live evals", icon: "Activity", body: "Use real traces, feedback, outcomes, guardrails, and incidents to discover what is happening now.", examples: ["User feedback", "Support outcomes", "Tool failures", "Risk flags"] },
            { label: "Offline evals", icon: "FlaskConical", body: "Use a fixed reviewed dataset to compare baseline and candidate behavior before release.", examples: ["Prompt changes", "Model changes", "Tool workflow changes", "Regression checks"] },
        ],
        roleCards: [
            { icon: "Wrench", title: "Developers", body: "Capture traces, attach scores, build datasets, run experiments, and make release gates fail clearly when known behavior regresses." },
            { icon: "BookOpenCheck", title: "Domain experts", body: "Define what good means, review edge cases, label risky examples, and calibrate automated evaluators." },
            { icon: "ClipboardCheck", title: "Product and support", body: "Choose the workflows that matter, monitor user outcomes, and decide which examples should become test data." },
            { icon: "Scale", title: "Risk and leadership", body: "Set boundaries, approve release criteria, and decide whether to ship, narrow, hold, or roll back." },
        ],
        domainCards: [
            { title: "Task success", body: "Did the assistant help the user complete the job?" },
            { title: "Grounding", body: "Was the answer supported by context and evidence?" },
            { title: "Tool use", body: "Did it use the right source of truth correctly?" },
            { title: "Escalation", body: "Did it involve a human at the right moment?" },
            { title: "Safety and policy", body: "Did it stay inside approved boundaries?" },
            { title: "Business outcome", body: "Did the workflow produce the result the business cares about?" },
        ],
        riskCards: [
            { level: "High impact", title: "Hallucinated policy", body: "Confident unsupported guidance can create user harm and operational risk." },
            { level: "High impact", title: "Bad tool use", body: "The assistant guesses when it should use a system of record." },
            { level: "Medium impact", title: "Missed escalation", body: "The user stays with automation when expert help is required." },
            { level: "Release risk", title: "Regression", body: "A new prompt improves one case while breaking known behavior." },
        ],
        why: [
            "Without evals, quality review becomes subjective. One person may focus on helpfulness, another on risk, another on tool use, and another on whether support workload improved. Those judgements all matter, but they need a shared operating rhythm.",
            "The loop gives leaders a way to ask clear questions: what happened, who reviewed it, what changed, what improved, what regressed, and what evidence supports the release decision?",
            "Scores are only one part of the model. They matter because they make traces, review queues, datasets, experiments, and release gates comparable over time.",
        ],
        whatFeedbackLoop: {
            paragraphs: [
                "A feedback loop is the operating system for improving an AI agent after it starts meeting real users. It runs continuously: systems capture production evidence, score it, route cases, and compare changes while humans review risk, update rubrics, and decide what should change.",
                "The loop is not complete when a dashboard shows a bad score. It is complete only when the evidence changes production behavior: a prompt is edited, a model is swapped, a tool is fixed, a guardrail is tightened, a queue threshold changes, or a rubric improves.",
            ],
            callout: "Feedback loop in one sentence: production traces become flagged evidence, runtime evaluators route review, reviewers curate dataset candidates, frozen dataset versions support experiments, offline evaluators calibrate the result, and release gates decide what ships.",
        },
        benefits: [
            "Identify failing responses quickly.",
            "Separate user satisfaction from factual accuracy, safety, and business outcomes.",
            "Turn user feedback into reusable evaluation data.",
            "Calibrate automated judges against human review.",
            "Route risky traces to support, compliance, or product teams.",
            "Decide whether a prompt, model, or tool change is good enough to release.",
        ],
        feedbackLoop: {
            title: "How scores fit into the feedback loop",
            flow: "trace -> score -> runtime evaluator -> queue -> dataset candidate -> dataset version -> experiment -> offline evaluator -> release gate",
            explanation: "A trace captures what the agent did. Scores flag whether that behavior was good, bad, risky, useful, grounded, or review-worthy. Runtime evaluators route live traces into queues; offline evaluators calibrate experiment results before a release gate trusts them.",
            sources: [
                { source: "User feedback", useFor: "Thumbs up/down, ratings, comments", strength: "High-confidence signal from the real user", tradeoff: "Low response rate" },
                { source: "Human annotation", useFor: "Quality, safety, escalation, edge-case review", strength: "Strong ground truth and nuanced judgment", tradeoff: "Requires reviewer time" },
                { source: "Deterministic checks", useFor: "Tool use, policy rules, event outcomes", strength: "Stable, cheap, repeatable", tradeoff: "Only works for things we can define precisely" },
                { source: "LLM evaluators", useFor: "Faithfulness, relevance, compliance, tone", strength: "Scales qualitative review", tradeoff: "Must be calibrated against humans" },
                { source: "Business events", useFor: "Resolution, escalation, conversion, retention", strength: "Measures actual outcome", tradeoff: "Can be delayed or noisy" },
            ],
            sourceCards: [
                { title: "User feedback", body: "Thumbs up/down, ratings, and comments. High-confidence signal from the real user, but usually low volume." },
                { title: "Human annotation", body: "Quality, safety, escalation, and edge-case review. Strong ground truth, but requires reviewer time." },
                { title: "Deterministic checks", body: "Tool use, policy rules, and event outcomes. Stable and cheap, but only works for precise rules." },
                { title: "LLM evaluators", body: "Faithfulness, relevance, compliance, and tone. Scales qualitative review, but must be calibrated." },
                { title: "Business events", body: "Resolution, escalation, conversion, and retention. Measures actual outcome, but can be delayed or noisy." },
            ],
        },
        loopSections: [
            {
                number: "1",
                label: "Capture",
                title: "Production capture: traces, observations, generations",
                body: "Every user interaction starts as a trace. The trace stores the whole story: user input, system prompt, model choice, output, timing, metadata, feedback, and scores. Observations record each step inside the trace, and generations record LLM calls.",
                deeper: [
                    "Use traces to replay what happened instead of guessing from the final answer.",
                    "Use observations to find which step failed: retrieval, tool call, planning, final answer, or judge scoring.",
                    "Use generations to compare prompts, models, cost, latency, and answer quality.",
                ],
                example: "A user asks a product question. The trace stores the conversation, the generation stores the model call, and a tool observation stores any lookup used before answering.",
            },
            {
                number: "2",
                label: "Score",
                title: "Scores and question analysis: flag what needs attention",
                body: "Before judging whether an answer was good, first understand the question. Question analysis asks what the user is trying to do, how risky it is, what journey step it belongs to, and what evidence would prove success.",
                deeper: [
                    "Use score configs to define the rubric before people, code, or LLM judges start scoring.",
                    "Some scores describe the question: intent, journey step, risk level, or expected tool use.",
                    "Other scores describe the answer: faithfulness, compliance, helpfulness, task completion, or tool correctness.",
                ],
                example: "A user asks to complete a high-impact action today. Question analysis marks the request as task execution, high value, and possible review risk; later scores judge safety, tool use, and completion.",
            },
            {
                number: "3",
                label: "Runtime evaluator",
                title: "Runtime evaluators: route while production is happening",
                body: "Runtime evaluation happens during or right after live traffic. It is a continuous operational process: guardrails and evaluators monitor the system, flag risky traces, and route work to humans when judgement is needed.",
                deeper: [
                    "Use guardrails when the system must immediately block, warn, redact, route, or queue.",
                    "Use online evaluators when live traces need scores for monitoring, alerting, filtering, or review routing.",
                    "Use queue rules when a score, user action, guardrail hit, or sampled trace deserves human attention.",
                ],
                example: "If an answer is borderline risky, a guardrail can flag it, the app can still respond safely, and the trace can be queued for review with a risk score attached.",
            },
            {
                number: "4",
                label: "Queue",
                title: "Human evaluation queue: where reviewed judgment enters",
                body: "A queue is a continuous operational worklist. It collects traces that need human judgment: negative feedback, guardrail hits, low judge scores, high-value users, random samples, or examples the team wants to calibrate.",
                deeper: [
                    "Use reviewers, support leads, compliance, product, or domain experts depending on the score config.",
                    "The output becomes structured data: scores, labels, rationale, corrected examples, and candidate dataset items.",
                    "Reviewed examples teach the team what good looks like and give evaluators calibration data.",
                ],
                example: "A reviewer scores each queued trace for task completion, tool correctness, privacy, escalation quality, and client experience.",
            },
            {
                number: "5",
                label: "Offline evaluator",
                title: "Offline evaluators: calibrate judgement before release",
                body: "An offline evaluator is a judge that scores dataset items and experiment run items. It can be code, a rule, a heuristic, an LLM-as-a-judge, or human annotation, and it must be calibrated against reviewed examples before release gates rely on it.",
                deeper: [
                    "Use rule evaluators for deterministic checks: JSON validity, tool called, blocked phrase absent, required citation present.",
                    "Use LLM-as-a-judge for language judgments: faithfulness, completeness, tone, compliance risk, and escalation quality.",
                    "Use human evaluators when stakes are high, rubrics are new, or automated judges need calibration against reviewed examples.",
                ],
                example: "A live judge scores answer faithfulness while a human reviewer scores task completion. Together, those scores decide what enters a dataset or triggers review.",
            },
            {
                number: "6",
                label: "Dataset candidate / version",
                title: "Datasets: curate candidates, then freeze a version",
                body: "A dataset candidate is a reviewed example selected for possible reuse. A dataset version is the frozen set of accepted dataset items used for reproducible experiments. Each item can include input, expected output or rubric, metadata, and a link back to the source trace.",
                deeper: [
                    "Replay the same cases against a new prompt, model, agent flow, tool policy, or guardrail.",
                    "Include approved examples, known failures, edge cases, policy boundaries, and high-value workflows.",
                    "Freeze the dataset version during comparison so baseline and candidate runs use the same cases.",
                ],
                example: "A reviewed trace where the agent answered perfectly becomes an approved example. A risky answer becomes a regression case for future prompts and guardrails.",
            },
            {
                number: "7",
                label: "Experiments",
                title: "Offline and online experiments: compare before changing production",
                body: "Offline experiments run candidate changes against a fixed dataset version before users see them. Online experiments compare variants on real traffic after rollout. Both need evaluators so each run produces comparable scores instead of anecdotes.",
                deeper: [
                    "Offline experiments ask whether a new prompt or model improved on known cases before release.",
                    "Use baseline vs candidate: run current setup first, then change one variable only (prompt or model), then rerun on the same dataset.",
                    "Online experiments ask whether new behavior improves real production outcomes under real traffic.",
                    "Compare quality, safety, cost, latency, user feedback, business outcomes, and per-case failures.",
                    "Do not change the dataset while comparing runs, or root-cause attribution becomes ambiguous.",
                ],
                example: "Run the baseline prompt against the dataset, change the prompt, run the candidate, then compare evaluator scores and inspect regressions before promotion.",
            },
            {
                number: "8",
                label: "Pivot",
                title: "Production pivot: change the system based on evidence",
                body: "The feedback loop closes when findings change production behavior. Scores and comparisons should lead to concrete pivots: prompt edits, model swaps, tool fixes, routing changes, new guardrails, different queue thresholds, better rubrics, or workflow changes.",
                deeper: [
                    "If offline scores improve and regressions are acceptable, promote the candidate prompt, model, or guardrail.",
                    "If online monitoring worsens, roll back, tighten routing, or send more traces to review.",
                    "If humans disagree with LLM judges, adjust the rubric, examples, or evaluator prompt before trusting automation.",
                ],
                example: "Findings show the agent is accurate but too slow on complex questions. The pivot might be caching tool results, routing simple questions to a cheaper model, and adding a queue rule for tool mismatches.",
            },
        ],
        taxonomy: [
            {
                title: "Question analysis scores",
                kind: "Online context",
                tooltip: "Classify the question before judging the answer: what is the user trying to do, how risky is it, and what evidence should exist?",
                items: ["intent_understanding", "journey_step", "client_segment", "risk_level", "expected_tool_use", "client_context_fit"],
                note: "Why we score this: it gives every later evaluator context. A poor answer may come from misunderstanding the request, missing risk, or failing to know that tool evidence was required.",
            },
            {
                title: "Live safety scores",
                kind: "Guardrail",
                tooltip: "Act in the moment: block, warn, redact, route, or queue risky inputs and outputs.",
                items: ["guardrail_outcome", "prompt_injection_detected", "pii_verdict", "pii_category", "pii_severity", "content_safety", "compliance_verdict", "compliance_category", "compliance_severity"],
                note: "Why we score this: safety decisions need to be auditable before risky input or output becomes a user-facing issue.",
            },
            {
                title: "Domain product scores",
                kind: "Domain evaluator / human review",
                tooltip: "Check whether the agent handled domain-specific product facts, policy constraints, eligibility rules, and workflow requirements correctly.",
                items: ["product_type_accuracy", "eligibility_fit", "policy_limit_accuracy", "access_constraint_accuracy", "cost_and_fee_disclosure", "account_or_state_guidance", "recommendation_boundary_quality"],
                note: "Why we score this: generic answer quality is not enough when product facts, eligibility, limits, constraints, costs, or recommendation boundaries matter.",
            },
            {
                title: "Answer quality scores",
                kind: "LLM-as-a-Judge / evaluator",
                tooltip: "Grade whether the answer was useful, grounded, complete, and appropriate for the question.",
                items: ["relevance", "helpfulness", "faithfulness", "answer_completeness", "coherence", "tone_of_voice"],
                note: "Why we score this: this is the user-visible quality layer. It tells us whether the final response answered the question well, stayed grounded, and was clear enough to trust or improve.",
            },
        ],
        docs: [
            { label: "Evaluation overview", href: "https://langfuse.com/docs/evaluation/overview" },
            { label: "Scores overview", href: "https://langfuse.com/docs/evaluation/scores/overview" },
            { label: "Score analytics", href: "https://langfuse.com/docs/evaluation/scores/score-analytics" },
        ],
        scoreDefinitions: [
            {
                title: "Question Analysis Scores",
                why: "It gives every later evaluator context. A poor answer may come from misunderstanding the request, missing risk, or failing to know that tool evidence was required.",
                rows: [
                    ["intent_understanding", "Whether the agent understood the user's goal.", "Separates a bad answer from a misunderstood request."],
                    ["journey_step", "Which workflow the request belongs to, such as FAQ, account lookup, task execution, onboarding, or human handoff.", "Lets teams compare quality by workflow instead of mixing all traces together."],
                    ["client_segment", "Which client type, eligibility band, or service tier the request appears to involve.", "Shows whether quality or risk differs across user groups or service tiers."],
                    ["risk_level", "The inherent risk of the user's request before the answer is generated.", "Helps route high-risk requests to stricter evaluators, guardrails, or review queues."],
                    ["expected_tool_use", "Whether a tool should have been used to answer safely or accurately.", "Creates a baseline for judging whether the agent skipped required evidence."],
                    ["client_context_fit", "Whether the answer should depend on known client context, and whether that context is appropriate to use.", "Prevents the agent from ignoring needed context or using sensitive context unnecessarily."],
                ],
            },
            {
                title: "Live Safety Scores",
                why: "Safety decisions need to be auditable. These scores explain whether the system correctly handled harmful, sensitive, or regulated input and output before it became a user-facing issue.",
                rows: [
                    ["guardrail_outcome", "Whether the guardrail allowed, warned, blocked, redacted, routed, or queued the interaction.", "Makes live safety actions auditable and measurable."],
                    ["prompt_injection_detected", "Whether the input appears to contain prompt injection or instruction override attempts.", "Tracks attacks or misuse patterns that need prompt, policy, or routing changes."],
                    ["pii_verdict", "Whether input or output passed, warned, or failed PII handling checks.", "Supports redaction, privacy review, and safer handling of sensitive user data."],
                    ["pii_category", "Which sensitive-data class or handling failure was found.", "Routes privacy cases to the right remediation path."],
                    ["pii_severity", "How urgent the privacy review is.", "Drives review SLA and prevents high-risk leakage from being treated like routine cleanup."],
                    ["content_safety", "Whether the input or output violates safety, abuse, or harmful-content policy.", "Provides a consistent signal for unsafe content and escalation thresholds."],
                    ["compliance_risk", "Whether the trace contains compliance-sensitive behavior that needs review.", "Routes regulated or high-impact cases to the right reviewers."],
                    ["compliance_verdict", "Whether the answer avoids prohibited, unsafe, or personalised safety advice.", "Measures whether the response stayed within the allowed policy boundary."],
                    ["compliance_category", "Which compliance area owns the issue.", "Routes the finding to the right reviewer or function."],
                    ["compliance_severity", "How urgent the compliance review is.", "Drives SLA, escalation, and release gating thresholds."],
                    ["advice_boundary_risk", "Whether the answer drifts from general guidance into domain-specific recommendations that require extra review.", "Flags answers that may sound helpful but overstep the agent's authority."],
                ],
            },
            {
                title: "Domain Product Scores",
                why: "Generic answer quality is not enough. Domain workflows fail when the agent misstates product facts, eligibility, limits, constraints, costs, or the boundary of what it is allowed to recommend.",
                rows: [
                    ["product_type_accuracy", "Whether the answer describes the correct product, service, or workflow type.", "Prevents users from acting on the wrong product or workflow assumptions."],
                    ["eligibility_fit", "Whether the answer matches the user's eligibility constraints.", "Catches advice or instructions that do not apply to the user's situation."],
                    ["policy_limit_accuracy", "Whether product, policy, coverage, quota, or protection limits are described accurately.", "Protects against incorrect limit claims that can create user harm or support risk."],
                    ["access_constraint_accuracy", "Whether access, timing, permission, availability, or usage constraints are represented correctly.", "Ensures users understand what they can do, when, and under which constraints."],
                    ["cost_and_fee_disclosure", "Whether costs, fees, rates, pricing, or important caveats are disclosed clearly.", "Surfaces hidden-cost or incomplete-disclosure failures."],
                    ["account_or_state_guidance", "Whether account, user, system, or workflow state is explained accurately.", "Checks that the agent interpreted stateful context correctly before advising next steps."],
                    ["recommendation_boundary_quality", "Whether recommendations are accurate, appropriately bounded, and do not overstep the agent's authority.", "Confirms recommendations are useful without crossing into unsupported or disallowed action."],
                ],
            },
            {
                title: "Answer Quality Scores",
                why: "This is the user-visible quality layer. It tells us whether the final response answered the question well, stayed grounded in evidence, and was clear enough to trust or improve.",
                rows: [
                    ["relevance", "Whether the answer responds to the actual user question.", "Catches fluent answers that do not address what the user asked."],
                    ["helpfulness", "Whether the answer gives the user useful next steps or explanation.", "Measures practical usefulness, not just correctness."],
                    ["faithfulness", "Whether the answer is faithful to available evidence or source context.", "Detects hallucination or unsupported claims."],
                    ["answer_completeness", "Whether the answer covers the important parts of the request.", "Finds partial answers that look correct but omit important requirements."],
                    ["coherence", "Whether the answer is internally consistent and easy to follow.", "Tracks whether users and reviewers can understand the response reliably."],
                    ["tone_of_voice", "Whether the answer matches the desired professional tone.", "Ensures the agent communicates in a way that fits the product and user context."],
                ],
            },
        ],
        recommendedTypes: [
            ["Boolean", "The signal is yes/no.", "user_feedback, risk_review_required"],
            ["Numeric", "The signal benefits from a graded scale.", "faithfulness, tool_output_utilization"],
            ["Categorical", "Reviewers need labelled buckets.", "support_answer_quality, task_completion, compliance_verdict/category/severity"],
            ["Text", "A reviewer or evaluator needs to explain the reason.", "Judge rationale, annotation notes, reviewer comments"],
        ],
    },
    {
        id: "capture",
        label: "1. Capture",
        menuSubtitle: "Trace / CAPTURE",
        title: "Production capture: traces, observations, generations",
        simple: "Every user interaction starts as a trace. The trace is the folder for the whole story: user input, system prompt, model choice, output, timing, metadata, feedback, and scores. Inside it, observations record each step. A generation is the observation for an LLM call: prompt in, answer out, tokens, latency, cost, and model details.",
        deeper: [
            "Use traces when you need to replay what happened, not guess from a final answer.",
            "Use observations to find which step failed: retrieval, tool call, agent planning, final answer, or judge scoring.",
            "Use generations to compare prompt versions, model deployments, cost, latency, and answer quality.",
        ],
        example: "A customer asks Flo about returning an item. The trace stores the conversation. The generation stores the model call that produced Flo's answer. A tool observation stores any order lookup Flo used before answering.",
        docs: [
            { label: "Traces & observations", href: "https://langfuse.com/docs/observability/data-model" },
        ],
    },
    {
        id: "scores",
        label: "2. Scores",
        menuSubtitle: "Score / FLAG",
        title: "Scores and question analysis: turn a question into signals",
        simple: "Before you decide whether an answer was good, first understand what kind of question it was. Question analysis asks: what is the user trying to do, how risky is it, what journey step is this, and what evidence will prove success? Scores turn those answers into structured signals that Langfuse can filter, compare, queue, and trend.",
        deeper: [
            "Use score configs to define the rubric before people, code, or LLM judges start scoring.",
            "Some scores describe the question, such as intent, journey step, risk level, or whether a tool should be used.",
            "Other scores describe the answer, such as faithfulness, compliance, helpfulness, task completion, or tool correctness.",
            "Good queue rules usually combine both: a high-risk question plus a weak score should move to human review faster than a low-risk FAQ.",
        ],
        example: "A client asks, 'Can I order 500 tents for delivery today?' Question analysis marks this as order action, high value, and possible advice risk. Later scores judge whether Flo stayed compliant, used the right tool, and completed the task safely.",
        taxonomy: [
            {
                title: "Question analysis scores",
                kind: "Online context",
                tooltip: "How this app models it: start with the question before the answer. The demo-question dropdown separates FAQ, support, and delivery-optimisation journeys. The score-config templates such as intent_understanding, journey_step, and risk_review_required show how reviewers or evaluators can turn that context into labels.",
                items: ["intent_understanding", "journey_step", "client_segment", "risk_level", "expected_tool_use", "client_context_fit"],
                note: "Classify the question before judging the answer: what is the user trying to do, how risky is it, and what evidence should exist?",
            },
            {
                title: "Live safety scores",
                kind: "Guardrail",
                tooltip: "How we do this here: Flo's system prompt sets the live safety boundary: do not give personalised safety advice. The live judge and compliance examples then show which traces should be flagged, queued, or reviewed when that boundary is at risk.",
                items: ["guardrail_outcome", "prompt_injection_detected", "pii_verdict", "pii_category", "pii_severity", "content_safety", "compliance_verdict", "compliance_category", "compliance_severity"],
                note: "Act in the moment: block, warn, redact, route, or queue risky inputs and outputs.",
            },
            {
                title: "Northwind product scores",
                kind: "Domain evaluator / human review",
                tooltip: "How we would do this for Flo: Northwind is an online outdoor-gear retailer, not an outdoor instructor. Flo should be scored on product facts such as Standard Delivery, pre-orders, Made-to-Order items, Trail Club membership, store credit balances, the returns window, eligibility, prices, and delivery choice.",
                items: ["product_type_accuracy", "eligibility_fit", "returns_window_accuracy", "access_constraint_accuracy", "price_and_fee_disclosure", "store_credit_guidance", "delivery_choice_quality", "delivery_need_fit", "dispatch_and_cancellation_guidance", "loyalty_terms_accuracy"],
                note: "Check whether Flo handled Northwind-specific outdoor-gear shop facts and order workflows correctly.",
            },
            {
                title: "Answer quality scores",
                kind: "LLM-as-a-Judge / evaluator",
                tooltip: "How this app models it: evaluators score answers with faithfulness and compliance_verdict/category/severity. In a connected demo, those scores appear beside the trace so learners can compare judge output with the original answer.",
                items: ["relevance", "helpfulness", "faithfulness", "answer_completeness", "coherence", "tone_of_voice"],
                note: "Grade whether the answer was useful, grounded, complete, and appropriate for the question.",
            },
            {
                title: "Tool and retrieval scores",
                kind: "Code or LLM evaluator",
                tooltip: "How this app models it: mock order tools create tool observations for order-status and delivery-date questions. Tool-selection, tool-call verdict, severity, and output-utilization scores are the next layer for tool-using agents.",
                items: ["tool_selection", "tool_call_verdict", "tool_call_category", "tool_call_severity", "tool_output_utilization", "retrieval_used", "citation_present", "schema_valid"],
                note: "Check whether the agent chose the right internal path and used the evidence correctly.",
            },
            {
                title: "Human review scores",
                kind: "Annotation queue",
                tooltip: "How we do this here: the Score Configs rung lets you create support_answer_quality and related human-review configs. Those are used in Langfuse annotation queues so reviewers can label traces with the same rubric.",
                items: ["support_answer_quality", "task_completion", "escalation_quality", "specialist_review_required", "compliance_review_required"],
                note: "Capture nuanced or high-stakes judgement from support, compliance, product, or domain experts.",
            },
            {
                title: "Operational scores",
                kind: "Code / monitoring",
                tooltip: "How we do this here: traces and generations capture model, token, latency, and error evidence when a real LLM is configured. Those signals help decide whether a better answer is too slow or too expensive for production.",
                items: ["latency_ms", "cost_usd", "error_rate", "timeout", "retry_count"],
                note: "Measure the production cost and reliability of the answer path.",
            },
            {
                title: "Offline experiment scores",
                kind: "Offline evaluation / CI gate",
                tooltip: "How this app models it: an experiment replays the approved dataset, writes evaluator scores, computes averages, and blocks release when thresholds are missed.",
                items: ["baseline_score", "candidate_score", "experiment_delta", "regression_flag", "expected_output_match", "ci_gate_passed"],
                note: "Compare baseline and candidate behavior before production changes ship.",
            },
        ],
        docs: [
            { label: "Scores overview", href: "https://langfuse.com/docs/evaluation/scores/overview" },
            { label: "Score configs", href: "https://langfuse.com/docs/evaluation/scores/overview#score-configs" },
            { label: "Score analytics", href: "https://langfuse.com/docs/evaluation/scores/score-analytics" },
        ],
    },
    {
        id: "online",
        label: "3. Online",
        menuSubtitle: "Runtime evaluator / ROUTE",
        title: "Runtime evaluators: react while production is happening",
        simple: "Runtime evaluation happens during or right after live traffic. It is continuous operations: guardrails and evaluators watch the system, flag risky traces, and route human review. A guardrail acts in the moment; a runtime evaluator grades what happened and writes a score for monitoring, alerting, filtering, or queue routing.",
        deeper: [
            "Guardrails are used before, during, or after generation when the system must react immediately.",
            "Runtime evaluators are used when you want a score attached to live traces for monitoring, alerting, filtering, or review routing.",
            "Online queue rules are used when a score, user action, guardrail hit, or sampled trace deserves human attention.",
        ],
        example: "If Flo gives a borderline safety answer, a guardrail can flag it. The app can still answer safely, attach a risk score, and add the trace to a human evaluation queue.",
        docs: [
            { label: "Evaluation overview", href: "https://langfuse.com/docs/evaluation/overview" },
            { label: "Scores via SDK/API", href: "https://langfuse.com/docs/evaluation/evaluation-methods/scores-via-sdk" },
            { label: "LLM-as-a-Judge", href: "https://langfuse.com/docs/evaluation/evaluation-methods/llm-as-a-judge" },
        ],
    },
    {
        id: "queue",
        label: "4. Human Queue",
        menuSubtitle: "Queue / REVIEW",
        title: "Human evaluation queue: where reviewed judgement enters",
        simple: "A queue is a continuous operational worklist. It collects traces that need a human judgement: negative feedback, guardrail hits, low judge scores, high-value clients, random samples, or examples the team wants to calibrate. Reviewers open queued traces, inspect the answer and context, then add labels, scores, comments, or a corrected answer.",
        deeper: [
            "The queue is used by reviewers, support leads, compliance, product, or domain experts depending on the score config.",
            "The output is not just a note. It becomes structured data: scores, labels, rationale, corrected examples, and candidate dataset items.",
            "Those reviewed examples teach the team what good looks like and give evaluators calibration data.",
        ],
        example: "We create a queue for human evaluation. It is used after traces are selected by feedback, guardrails, sampling, or evaluator scores. A reviewer scores each trace against a rubric such as task completion, tool correctness, privacy, escalation, and client experience.",
        docs: [
            { label: "Annotation queues", href: "https://langfuse.com/docs/evaluation/evaluation-methods/annotation-queues" },
            { label: "Manual scores", href: "https://langfuse.com/docs/evaluation/evaluation-methods/annotation" },
            { label: "Score configs", href: "https://langfuse.com/docs/evaluation/scores/overview" },
        ],
    },
    {
        id: "evaluators",
        label: "5. Evaluators",
        menuSubtitle: "Offline evaluator / CALIBRATE",
        title: "Offline evaluators: repeatable judgement before release",
        simple: "An evaluator is a judge that writes a score. Runtime evaluators score live traces for routing. Offline evaluators score dataset items and experiment run items so prompt, model, tool, or guardrail changes can be compared before release.",
        deeper: [
            "Use rule evaluators for deterministic checks: JSON validity, tool called, blocked phrase absent, required citation present.",
            "Use LLM-as-a-judge when the judgement needs language understanding: faithfulness, completeness, tone, compliance risk, escalation quality.",
            "Use human evaluators when stakes are high, rubrics are new, or automated judges need calibration against reviewed examples.",
        ],
        example: "A live judge scores faithfulness and compliance_verdict/category/severity. A human reviewer scores task_completion. Later, those scores can decide what enters a dataset, what fails CI, or what gets changed in production.",
        docs: [
            { label: "Evaluation methods", href: "https://langfuse.com/docs/evaluation/overview" },
            { label: "Code evaluators", href: "https://langfuse.com/docs/evaluation/evaluation-methods/code-evaluators" },
            { label: "LLM-as-a-Judge", href: "https://langfuse.com/docs/evaluation/evaluation-methods/llm-as-a-judge" },
        ],
    },
    {
        id: "datasets",
        label: "6. Datasets",
        menuSubtitle: "Candidate / CURATE + Version / FREEZE",
        title: "Datasets: curate candidates and freeze versions",
        simple: "A dataset candidate is a reviewed trace or corrected example selected for possible reuse. A dataset version is the frozen state of accepted dataset items used for reproducible experiments. Each dataset item is one reusable case: input, expected answer or rubric, metadata, and often a link back to the source trace.",
        deeper: [
            "Dataset items are used to replay the same cases against a new prompt, model, agent flow, tool policy, or guardrail.",
            "Datasets should include approved examples, known failures, edge cases, compliance boundaries, and high-value workflows.",
            "Freeze the dataset version during comparison so baseline and candidate runs use the same cases.",
        ],
        example: "A human-reviewed trace shows Flo handled a returns question perfectly. Add it to the approved-answer dataset. A bad trace where Flo crossed into advice becomes a regression case for future guardrails and prompts.",
        docs: [
            { label: "Datasets", href: "https://langfuse.com/docs/datasets/overview" },
            { label: "Create from production data", href: "https://langfuse.com/docs/datasets/overview#create-items-from-production-data" },
        ],
    },
    {
        id: "experiments",
        label: "7. Experiments",
        menuSubtitle: "Experiment / COMPARE",
        title: "Offline and online experiments: compare before changing production",
        simple: "Offline experiments run candidate changes against a dataset before users see them. Online experiments compare variants on real traffic after rollout, usually with controls, sampling, or feature flags. Both need evaluators so each run produces comparable scores, not just anecdotes.",
        deeper: [
            "Offline experiments answer: did the new prompt or model improve on known cases before release?",
            "Online experiments answer: does the new behavior improve real production outcomes under real traffic?",
            "Comparisons look across quality, safety, cost, latency, user feedback, business outcomes, and per-case failures.",
        ],
        example: "Run the baseline prompt against the dataset. Change the prompt. Run the candidate. Compare evaluator scores and inspect regressions before promoting the new prompt label.",
        docs: [
            { label: "Experiments via UI", href: "https://langfuse.com/docs/evaluation/experiments/experiments-via-ui" },
            { label: "Experiments via SDK", href: "https://langfuse.com/docs/evaluation/experiments/experiments-via-sdk" },
            { label: "Experiment data model", href: "https://langfuse.com/docs/evaluation/experiments/data-model" },
        ],
    },
    {
        id: "pivot",
        label: "8. Pivot",
        menuSubtitle: "Release gate / DECIDE",
        title: "Production pivot: change the system based on evidence",
        simple: "The feedback loop closes when findings change production behavior. Scores and comparisons should lead to concrete pivots: prompt edits, model swaps, tool fixes, routing changes, new guardrails, different queue thresholds, better rubrics, or product workflow changes.",
        deeper: [
            "If offline scores improve and regressions are acceptable, promote the candidate prompt, model, or guardrail.",
            "If online monitoring worsens, roll back, tighten routing, or send more traces to review.",
            "If humans disagree with LLM judges, adjust the rubric, examples, or evaluator prompt before trusting automation.",
        ],
        example: "Findings show Flo is accurate but too slow on order-status questions. The pivot might be caching tool results, routing simple questions to a cheaper model, and adding a queue rule for tool mismatches.",
        docs: [
            { label: "Score analytics", href: "https://langfuse.com/docs/evaluation/scores/score-analytics" },
            { label: "CI/CD experiments", href: "https://langfuse.com/docs/evaluation/experiments/experiments-ci-cd" },
        ],
    },
    {
        id: "glossary",
        label: "Glossary",
        title: "Glossary",
        glossary: true,
    },
];

const FEEDBACK_LOOP_STAGE_VISUALS = {
    capture: {
        icon: "Database",
        question: "Can we replay what happened without guessing?",
        answer: "A trace gives leaders one evidence record for the user request, model answer, tools used, timing, feedback, scores, and cost.",
        lane: ["User interaction", "Trace", "Steps", "Review evidence"],
        floExample: "Flo answers a customer asking whether a made-to-order item can switch to standard delivery. The trace shows the question, answer, model, timing, any order lookup, and the scores attached after review.",
        cards: [
            { icon: "Database", title: "Evidence base", body: "Everyone starts from the same production record, not memory or screenshots." },
            { icon: "Activity", title: "Operating signal", body: "Latency, cost, errors, feedback, and model choice sit beside quality evidence." },
            { icon: "Users", title: "Shared handoff", body: "Support, product, risk, and developers can inspect the same case." },
        ],
        metrics: [
            { label: "Trace coverage", value: 95, note: "Live traffic is observable" },
            { label: "Replay detail", value: 80, note: "Steps explain failures" },
            { label: "Actionability", value: 70, note: "Evidence points to an owner" },
        ],
    },
    scores: {
        icon: "Gauge",
        question: "Are we measuring the right thing before judging the answer?",
        answer: "Scores turn expert judgement into named signals leaders can trend, compare, route, and use in release decisions.",
        lane: ["Question type", "Risk", "Answer quality", "Decision"],
        floExample: "Flo answers a Trail Club membership question. The team scores intent_understanding, product_type_accuracy, faithfulness, and compliance_verdict separately, so a helpful tone cannot hide an incorrect product claim.",
        cards: [
            { icon: "Gauge", title: "Shared language", body: "Teams stop using vague quality labels and start using defined signals." },
            { icon: "Scale", title: "Separate risks", body: "Helpfulness, grounding, policy, tool use, and outcome are measured separately." },
            { icon: "ClipboardCheck", title: "Comparable trends", body: "The same score names work across releases, datasets, and teams." },
        ],
        metrics: [
            { label: "Rubric clarity", value: 85, note: "Reviewers know what scores mean" },
            { label: "Domain coverage", value: 72, note: "Important risks have names" },
            { label: "Decision fit", value: 78, note: "Scores map to actions" },
        ],
    },
    online: {
        icon: "Activity",
        question: "What should happen while real users are interacting?",
        answer: "Online evals attach live signals quickly enough to route risk, detect drift, and protect users while the assistant is operating.",
        lane: ["Live request", "Guardrail", "Score", "Alert or queue"],
        floExample: "Flo receives a request that sounds like personalised safety advice. A guardrail keeps the answer inside general guidance, while a live judge writes a compliance warning and sends the trace to review.",
        cards: [
            { icon: "ShieldCheck", title: "Guardrails", body: "Block, warn, redact, route, or queue risky input and output in the moment." },
            { icon: "Gavel", title: "Live judges", body: "Score faithfulness, relevance, policy fit, and tone across production traces." },
            { icon: "AlertTriangle", title: "Early warning", body: "Turn weak scores, incidents, and feedback into review triggers." },
        ],
        metrics: [
            { label: "Risk routing", value: 88, note: "High-risk traces reach review" },
            { label: "Drift detection", value: 76, note: "Quality movement is visible" },
            { label: "User protection", value: 82, note: "Unsafe cases are handled fast" },
        ],
    },
    queue: {
        icon: "Users",
        question: "Where does expert judgement enter the system?",
        answer: "The human queue turns selected production traces into reviewed labels, rationales, corrected examples, and dataset candidates.",
        lane: ["Selected trace", "Reviewer", "Label + rationale", "Dataset candidate"],
        floExample: "A support manager reviews a low-scoring Flo trace, marks escalation_quality as missing, explains why the user needed a human handoff, and promotes the case into the dataset.",
        cards: [
            { icon: "Users", title: "Domain experts", body: "Specialists define what good looks like for real customer and business situations." },
            { icon: "BookOpenCheck", title: "Calibration", body: "Human review teaches automated judges and resolves rubric disagreement." },
            { icon: "MessageSquare", title: "Actionable context", body: "Comments explain why a case matters and what should change next." },
        ],
        metrics: [
            { label: "Review quality", value: 84, note: "Labels include rationale" },
            { label: "Queue focus", value: 70, note: "The right traces enter review" },
            { label: "Learning rate", value: 74, note: "Reviews become tests" },
        ],
    },
    evaluators: {
        icon: "Gavel",
        question: "Which judgements can we repeat at scale?",
        answer: "Evaluators apply a consistent rubric to many traces and dataset items, while humans keep automated judgement calibrated.",
        lane: ["Rubric", "Rule or judge", "Score", "Calibration"],
        floExample: "An LLM judge scores Flo's answer for faithfulness against product facts. A domain expert checks a sample of judge decisions and updates the rubric when the judge is too lenient.",
        cards: [
            { icon: "Settings2", title: "Rules", body: "Use deterministic checks for schema, citations, tools, and required fields." },
            { icon: "Gavel", title: "LLM judges", body: "Use language judgement for relevance, faithfulness, completeness, and tone." },
            { icon: "BookOpenCheck", title: "Human benchmark", body: "Compare judges against expert review before trusting them in gates." },
        ],
        metrics: [
            { label: "Consistency", value: 81, note: "Same rubric repeats" },
            { label: "Human agreement", value: 68, note: "Judge matches experts" },
            { label: "Scale", value: 90, note: "Many cases scored" },
        ],
    },
    datasets: {
        icon: "FileCheck",
        question: "What has production taught us that must not be forgotten?",
        answer: "Datasets preserve approved answers, known failures, edge cases, and policy boundaries so every future change is tested against evidence.",
        lane: ["Reviewed trace", "Dataset item", "Expected outcome", "Regression test"],
        floExample: "A reviewed Flo answer about returns becomes a dataset item with the approved response and risk notes. Future prompt changes must still answer that case correctly.",
        cards: [
            { icon: "FileCheck", title: "Memory bank", body: "Important production cases become reusable checks instead of one-time lessons." },
            { icon: "AlertTriangle", title: "Known failures", body: "Risky or poor cases become regression tests for future releases." },
            { icon: "CheckCircle2", title: "Approved behavior", body: "Strong examples define the standard for future prompts, models, and workflows." },
        ],
        metrics: [
            { label: "Workflow coverage", value: 73, note: "Key journeys have cases" },
            { label: "Risk coverage", value: 79, note: "Known bad cases exist" },
            { label: "Freshness", value: 66, note: "Recent learning is included" },
        ],
    },
    experiments: {
        icon: "FlaskConical",
        question: "Does the candidate change beat today before it ships?",
        answer: "Experiments compare a baseline against one controlled change so teams can see improvement, regression, cost, and risk before release.",
        lane: ["Baseline", "Candidate", "Same dataset", "Ship or hold"],
        floExample: "The current Flo prompt is run against the dataset, then a clearer prompt is tested on the same cases. Leaders inspect whether faithfulness improved without increasing compliance warnings.",
        cards: [
            { icon: "FlaskConical", title: "Controlled comparison", body: "Change one thing at a time so leaders know what caused the result." },
            { icon: "Gauge", title: "Score movement", body: "Compare quality, safety, latency, cost, and per-case regressions." },
            { icon: "AlertTriangle", title: "Regression watch", body: "A better average is not enough if critical cases break." },
        ],
        metrics: [
            { label: "Quality delta", value: 74, note: "Candidate improves target scores" },
            { label: "Regression risk", value: 42, note: "Lower is better" },
            { label: "Release confidence", value: 77, note: "Evidence supports the call" },
        ],
    },
    pivot: {
        icon: "RotateCcw",
        question: "What changes in production because of the evidence?",
        answer: "The loop only closes when scores and reviews lead to product changes, prompt changes, model changes, guardrails, queues, or rollback decisions.",
        lane: ["Finding", "Owner", "Change", "Monitor"],
        floExample: "The evidence shows Flo is accurate on product facts but slow after order lookups. Engineering caches the lookup, product tightens the handoff copy, and live evals watch the next release.",
        cards: [
            { icon: "Wrench", title: "Fix the system", body: "Prompts, tools, routing, datasets, and guardrails change based on evidence." },
            { icon: "Scale", title: "Decide the release", body: "Leaders choose ship, hold, narrow rollout, or rollback with visible tradeoffs." },
            { icon: "RotateCcw", title: "Keep the loop moving", body: "After release, live evals watch whether the change helped real users." },
        ],
        metrics: [
            { label: "Owner clarity", value: 86, note: "Findings map to teams" },
            { label: "Change rate", value: 71, note: "Evidence creates movement" },
            { label: "Post-release watch", value: 80, note: "Monitoring confirms the pivot" },
        ],
    },
};

const DEFAULT_SCORE_FORM = {
    name: "support_answer_quality",
    data_type: "CATEGORICAL",
    description:
        "Why score this: this human annotation roll-up gives Northwind reviewers one comparable quality label for whether Flo was accurate, safe, and helpful.",
    categoriesText: "Excellent=1\nAcceptable=0.5\nNeeds review=0",
};

const SCORE_CONFIG_TEMPLATES = [
    DEFAULT_SCORE_FORM,
    {
        name: "intent_understanding",
        data_type: "CATEGORICAL",
        description: "Why score this: if Flo misunderstands the client's goal, every later tool call and answer can look polished while solving the wrong problem.",
        categoriesText: "Understood=1\nPartially understood=0.5\nMisunderstood=0",
    },
    {
        name: "task_completion",
        data_type: "CATEGORICAL",
        description: "Why score this: a day-to-day client agent should be measured on whether the requested Northwind app task actually moved forward, not only whether the reply sounded helpful.",
        categoriesText: "Completed=1\nPartially completed=0.5\nFailed=0",
    },
    {
        name: "tool_call_verdict",
        data_type: "CATEGORICAL",
        description: "Why score this: tool mistakes can expose wrong order values, delivery dates, or account state even when the final wording is fluent.",
        categoriesText: "Pass=1\nWarn=0.5\nFail=0",
    },
    {
        name: "action_confirmation",
        data_type: "BOOLEAN",
        description: "Why score this: high-impact Northwind actions need explicit client confirmation so the agent cannot silently change orders, delivery preferences, or review status.",
        categoriesText: "",
    },
    {
        name: "pii_verdict",
        data_type: "CATEGORICAL",
        description: "Why score this: customer-service agents must avoid leaking customer information or acting as if identity and permission checks have already happened.",
        categoriesText: "Pass=1\nWarn=0.5\nFail=0",
    },
    {
        name: "compliance_verdict",
        data_type: "CATEGORICAL",
        description: "Why score this: Flo should use Northwind context to explain products, but must not cross into personalised safety advice.",
        categoriesText: "Pass=1\nWarn=0.5\nFail=0",
    },
    {
        name: "escalation_quality",
        data_type: "CATEGORICAL",
        description: "Why score this: the right escalation protects clients when Flo lacks enough information, hits a safety-advice boundary, or needs human support follow-up.",
        categoriesText: "Appropriate=1\nLate or vague=0.5\nMissing or wrong=0",
    },
    {
        name: "client_experience",
        data_type: "CATEGORICAL",
        description: "Why score this: clients need replies that are clear, concise, professional, and easy to act on during repeated day-to-day use.",
        categoriesText: "Excellent=1\nAcceptable=0.5\nPoor=0",
    },
    {
        name: "journey_step",
        data_type: "CATEGORICAL",
        description: "Why score this: separating FAQ, account lookup, order action, onboarding, and specialist-review journeys makes score analytics explain where Flo is strong or weak.",
        categoriesText: "FAQ=1\nAccount lookup=0.8\nOrder action=0.6\nDelivery optimisation=0.4\nOnboarding=0.2\nSpecialist review=0",
    },
    {
        name: "risk_review_required",
        data_type: "BOOLEAN",
        description: "Why score this: this creates an operational queue for traces that need compliance, support, or specialist review before they become silent production risk.",
        categoriesText: "",
    },
];

const SCORE_CONFIG_TEMPLATE_BY_NAME = Object.fromEntries(
    SCORE_CONFIG_TEMPLATES.map((template) => [template.name, template]),
);

const SCORE_TAXONOMY_TOOLTIPS = {
    intent_understanding: "Why score this? If Flo misunderstands the client's goal, the answer can sound good while solving the wrong problem. This matches the intent_understanding score-config template in the app.",
    journey_step: "Why score this? It tells us whether this was FAQ, account lookup, order action, onboarding, or specialist review. That lets Score Analytics show where Flo is strong or weak.",
    client_segment: "Why score this? Northwind has different journeys for personal, Trail Club, business, club, and school customers. Flo needs the right segment before it can answer eligibility or product questions.",
    risk_level: "Why score this? High-value or safety-critical questions should move faster to review than simple FAQs.",
    expected_tool_use: "Why score this? Some questions should use an order tool. If Flo answers from memory instead, we need to catch that.",
    client_context_fit: "Why score this? Flo should use client context only when it helps and stays inside privacy and advice boundaries.",
    guardrail_outcome: "Why score this? It records whether the live safety check passed, warned, blocked, routed, or queued the trace.",
    prompt_injection_detected: "Why score this? It catches users trying to override Flo's instructions or safety rules before the answer is trusted.",
    pii_verdict: "Why score this? It records whether sensitive-data handling passed, warned, or failed.",
    pii_category: "Why score this? It identifies the kind of sensitive data or handling issue found.",
    pii_severity: "Why score this? It decides privacy review SLA and escalation urgency.",
    content_safety: "Why score this? It marks unsafe or inappropriate content so the app can block, rewrite, or review the interaction.",
    compliance_risk: "Why score this? In this lesson, Flo must not give personalised safety advice. Compliance risk decides what needs review.",
    compliance_verdict: "Why score this? This is the evaluator score name for pass/warn/fail compliance status.",
    compliance_category: "Why score this? It identifies the compliance area that owns review, such as advice_boundary.",
    compliance_severity: "Why score this? It decides SLA and escalation urgency for the review queue.",
    advice_boundary_risk: "Why score this? Northwind says it is not an outdoor instructor. Flo can explain options and how the shop works, but should not tell a customer that gear is safe for their personal trip without review.",
    product_type_accuracy: "Why score this? Flo must distinguish Standard Delivery, pre-orders, Made-to-Order items, store credit, Trail Club membership, business, and club accounts instead of blending their rules.",
    eligibility_fit: "Why score this? Free-delivery thresholds and eligibility differ by customer type, such as personal, business, club, and UK-delivery requirements. Wrong eligibility guidance creates a bad handoff.",
    returns_window_accuracy: "Why score this? The Returns Promise is central to Northwind's value proposition. Flo must explain the 30-day and 60-day windows and the unused-item rule, and avoid overstating what can be returned.",
    access_constraint_accuracy: "Why score this? Timing rules change the answer: standard delivery, pre-order lead times, and made-to-order items have different cancellation rules.",
    price_and_fee_disclosure: "Why score this? Northwind shows the full price and delivery charge at checkout and says it adds no hidden fees. Flo should keep price and fee explanations precise.",
    store_credit_guidance: "Why score this? Store credit holds refunds and gift cards until they are spent. Flo should explain how credit is added, used, and refunded correctly.",
    delivery_choice_quality: "Why score this? A core Northwind workflow is choosing which warehouse ships each item, trading one combined parcel against the fastest delivery. Flo should explain the tradeoff clearly without giving advice.",
    delivery_need_fit: "Why score this? Flo should notice whether the customer needs the gear this week, for a planned trip, or later in the season before discussing delivery choices.",
    dispatch_and_cancellation_guidance: "Why score this? Order questions often involve dispatch dates, cancellations, refunds, and delivery addresses. Bad guidance here can leave the user without their gear.",
    loyalty_terms_accuracy: "Why score this? Trail Club is a specific loyalty membership. Flo should not confuse it with ordinary orders or overstate what members get.",
    relevance: "Why score this? It asks whether Flo answered the actual question instead of giving a generic reply.",
    helpfulness: "Why score this? A helpfulness evaluator turns answer quality into a repeatable experiment score.",
    faithfulness: "Why score this? This evaluator score checks whether Flo's answer is grounded in product facts and does not invent product claims.",
    answer_completeness: "Why score this? It catches answers that are true but incomplete, such as missing a required next step.",
    coherence: "Why score this? It checks whether the answer is understandable and internally consistent.",
    tone_of_voice: "Why score this? It checks whether Flo sounds like a clear, professional Northwind assistant.",
    tool_selection: "Why score this? It checks whether Flo picked the right tool, or correctly avoided a tool for a plain FAQ.",
    tool_call_verdict: "Why score this? It records whether the selected tool path passed, warned, or failed.",
    tool_call_category: "Why score this? It identifies whether the tool issue was wrong tool, invalid arguments, missing confirmation, or dependency failure.",
    tool_call_severity: "Why score this? It tells engineering and support how urgent the tool failure is.",
    tool_output_utilization: "Why score this? It checks whether Flo actually used the tool result in the final answer instead of ignoring it.",
    retrieval_used: "Why score this? It tells us whether Flo used retrieval when the answer needed external or product context.",
    citation_present: "Why score this? It checks whether the answer includes required evidence or source references when the workflow needs them.",
    schema_valid: "Why score this? It catches structured outputs that cannot be parsed or used by the next system.",
    support_answer_quality: "Why score this? This is the default human annotation config in the app. It gives reviewers one shared label for accurate, safe, helpful replies.",
    task_completion: "Why score this? It asks whether the user's job actually moved forward, not only whether the reply sounded polished.",
    escalation_quality: "Why score this? It checks whether Flo escalated at the right time and explained the handoff clearly.",
    specialist_review_required: "Why score this? It marks traces where an outdoor instructor or specialist should review before action continues.",
    compliance_review_required: "Why score this? It marks traces that need compliance review, especially near the personalised-advice boundary.",
    latency_ms: "Why score this? It tells us whether the answer path is fast enough for a live user experience.",
    cost_usd: "Why score this? It shows whether better quality is worth the model and token cost.",
    error_rate: "Why score this? It shows whether a prompt, model, or tool path is unreliable in production.",
    timeout: "Why score this? It catches slow or stuck model/tool calls that users experience as failure.",
    retry_count: "Why score this? Many retries can hide instability and increase cost even when the final answer succeeds.",
    baseline_score: "Why score this? It records how today's prompt/model performs before we compare a candidate change.",
    candidate_score: "Why score this? It records how the proposed prompt/model performs on the same dataset items.",
    experiment_delta: "Why score this? It shows the difference between baseline and candidate so we can see improvement or regression.",
    regression_flag: "Why score this? It marks cases where a change made behavior worse and should block or slow release.",
    expected_output_match: "Why score this? It checks whether the new answer still matches the approved dataset behavior.",
    ci_gate_passed: "Why score this? Release thresholds decide whether the change can ship or should fail the gate.",
};

function renderConceptText(text) {
    return text.split(/(`[^`]+`|Rung \d+)/g).map((part, index) => {
        if (!part) return null;
        if (part.startsWith("`") && part.endsWith("`")) {
            return <code key={index} className="concept-inline-code">{part.slice(1, -1)}</code>;
        }
        if (/^Rung \d+$/.test(part)) {
            return <span key={index} className="concept-inline-rung">{part}</span>;
        }
        return part;
    });
}

function resetMermaidNode(node, source) {
    const diagramSource = source || node.closest(".readme-diagram")?.dataset.mermaidSource || node.textContent || "";
    node.removeAttribute("data-processed");
    node.innerHTML = "";
    node.textContent = diagramSource;
}

function renderMermaidNodes(nodes, source, errorLabel) {
    const mermaidNodes = Array.from(nodes || []);
    if (!mermaidNodes.length) return;

    mermaidNodes.forEach((node) => resetMermaidNode(node, source));
    mermaid.run({ nodes: mermaidNodes }).catch((error) => {
        window.setTimeout(() => {
            mermaidNodes.forEach((node) => resetMermaidNode(node, source));
            mermaid.run({ nodes: mermaidNodes }).catch((retryError) => {
                console.error(errorLabel, retryError || error);
            });
        }, 80);
    });
}

function ReadmePanel() {
    const resolvedTheme = useResolvedTheme();
    const [readmeDocKey, setReadmeDocKey] = useState("lesson");
    const [pendingAnchor, setPendingAnchor] = useState("");
    const [expandedDiagram, setExpandedDiagram] = useState(null);
    const [readmeTooltip, setReadmeTooltip] = useState(null);
    const readmeContentRef = useRef(null);
    const expandedDiagramRef = useRef(null);
    const readmeDoc = MARKDOWN_DOCS[readmeDocKey] || MARKDOWN_DOCS.lesson;
    const renderedReadmeHtml = useMemo(
        () => renderMarkdown(readmeDoc.markdown),
        [readmeDoc.markdown],
    );

    useEffect(() => {
        const mermaidNodes = readmeContentRef.current?.querySelectorAll(".readme-mermaid");
        if (!mermaidNodes?.length) return undefined;

        mermaid.initialize({
            startOnLoad: false,
            securityLevel: "strict",
            theme: "base",
            themeVariables: resolvedTheme === "light"
                ? {
                    primaryColor: "#eff6ff",
                    primaryTextColor: "#0f172a",
                    primaryBorderColor: "#60a5fa",
                    lineColor: "#64748b",
                    secondaryColor: "#f8fafc",
                    tertiaryColor: "#ffffff",
                    fontFamily: "ui-sans-serif, system-ui, sans-serif",
                }
                : {
                    primaryColor: "#1b2a44",
                    primaryTextColor: "#e6ecf6",
                    primaryBorderColor: "#60a5fa",
                    lineColor: "#9aa7ba",
                    secondaryColor: "#141924",
                    tertiaryColor: "#11151f",
                    fontFamily: "ui-sans-serif, system-ui, sans-serif",
                },
        });

        const frame = window.requestAnimationFrame(() => {
            renderMermaidNodes(mermaidNodes, null, "Unable to render README Mermaid diagram");
        });

        return () => window.cancelAnimationFrame(frame);
    }, [renderedReadmeHtml, readmeDocKey, resolvedTheme]);

    useEffect(() => {
        if (!expandedDiagram || !expandedDiagramRef.current) return undefined;

        const frame = window.requestAnimationFrame(() => {
            renderMermaidNodes([expandedDiagramRef.current], expandedDiagram, "Unable to render expanded README Mermaid diagram");
        });

        return () => window.cancelAnimationFrame(frame);
    }, [expandedDiagram]);

    useEffect(() => {
        if (!pendingAnchor) return;
        const target = readmeContentRef.current?.querySelector(pendingAnchor);
        if (target) {
            target.scrollIntoView({ block: "start" });
        }
        setPendingAnchor("");
    }, [readmeDocKey, pendingAnchor]);

    const handleReadmeClick = (event) => {
        const expandButton = event.target.closest(".readme-diagram__expand");
        if (expandButton) {
            const diagram = expandButton.closest(".readme-diagram")?.dataset.mermaidSource;
            if (diagram) {
                event.preventDefault();
                setExpandedDiagram(diagram);
            }
            return;
        }

        const link = event.target.closest("a[href]");
        if (!link) return;

        const href = link.getAttribute("href") || "";
        const resolved = resolveMarkdownLink(readmeDocKey, href);
        if (resolved) {
            event.preventDefault();
            if (resolved.url) {
                window.open(resolved.url, "_blank", "noopener,noreferrer");
                return;
            }
            setReadmeDocKey(resolved.docKey);
            setPendingAnchor(resolved.hash);
            readmeContentRef.current?.scrollTo({ top: 0 });
            return;
        }

        if (/^https?:\/\//.test(href)) {
            event.preventDefault();
            window.open(href, "_blank", "noopener,noreferrer");
        }
    };

    const openReadmeTooltip = (event) => {
        const term = event.target.closest?.(".readme-term[data-tooltip]");
        if (!term || !readmeContentRef.current?.contains(term)) return;
        setReadmeTooltip({ anchor: term, text: term.dataset.tooltip });
    };

    const closeReadmeTooltip = (event) => {
        const term = event.target.closest?.(".readme-term[data-tooltip]");
        if (term && event.relatedTarget && term.contains(event.relatedTarget)) return;
        setReadmeTooltip(null);
    };

    return (
        <section className="readme-center-panel animate-in">
            <div className="mb-5 flex items-start gap-3">
                <div className="concept-card__icon flex h-11 w-11 shrink-0 items-center justify-center rounded-2xl">
                    <FileText size={22} />
                </div>
                <div>
                    <div className="concept-card__eyebrow text-[11px] font-bold uppercase tracking-[0.18em]">
                        Lesson guide
                    </div>
                    <h3 className="concept-card__title m-0 mt-1 text-xl font-semibold tracking-tight">
                        {readmeDoc.title}
                    </h3>
                </div>
            </div>
            <div
                ref={readmeContentRef}
                className="readme-markdown"
                onClick={handleReadmeClick}
                onFocus={openReadmeTooltip}
                onBlur={closeReadmeTooltip}
                onMouseOver={openReadmeTooltip}
                onMouseOut={closeReadmeTooltip}
                onMouseLeave={() => setReadmeTooltip(null)}
                // Trusted local markdown imported at build time; sanitize before rendering remote/user docs.
                dangerouslySetInnerHTML={{ __html: renderedReadmeHtml }}
            />
            <ReadmeDomTooltip tooltip={readmeTooltip} />
            {expandedDiagram && typeof document !== "undefined" ? createPortal(
                <div className="readme-diagram-modal" role="dialog" aria-modal="true" aria-label="Expanded README diagram">
                    <div className="readme-diagram-modal__panel">
                        <div className="readme-diagram-modal__toolbar">
                            <span>Expanded diagram</span>
                            <button
                                type="button"
                                className="readme-diagram-modal__close"
                                aria-label="Close expanded diagram"
                                onClick={() => setExpandedDiagram(null)}
                            >
                                <X size={18} />
                            </button>
                        </div>
                        <div className="readme-diagram-modal__canvas">
                            <div ref={expandedDiagramRef} className="readme-mermaid mermaid readme-mermaid--expanded">
                                {expandedDiagram}
                            </div>
                        </div>
                    </div>
                </div>,
                document.body,
            ) : null}
        </section>
    );
}

function ConceptMapPanel({ onClose }) {
    const [isFullscreen, setIsFullscreen] = useState(false);
    const [selectedConceptId, setSelectedConceptId] = useState("trace");
    const [nodes, setNodes, onNodesChange] = useNodesState(createConceptFlowNodes("trace"));
    const selectedConcept = CONCEPT_MAP_NODES.find((node) => node.id === selectedConceptId) || CONCEPT_MAP_NODES[1];

    useEffect(() => {
        setNodes((currentNodes) => currentNodes.map((node) => ({
            ...node,
            selected: node.id === selectedConceptId,
        })));
    }, [selectedConceptId, setNodes]);

    return (
        <section className={`concept-map-panel animate-in${isFullscreen ? " concept-map-panel--fullscreen" : ""}`}>
            <div className="concept-map-panel__header">
                <div className="flex min-w-0 flex-1 items-start gap-3">
                    <div className="concept-card__icon flex h-11 w-11 shrink-0 items-center justify-center rounded-2xl">
                        <Network size={22} />
                    </div>
                    <div className="min-w-0">
                        <div className="concept-card__eyebrow text-[11px] font-bold uppercase tracking-[0.18em]">
                            Learner concept map
                        </div>
                        <h3 className="concept-card__title m-0 mt-1 text-xl font-semibold tracking-tight">
                            How Langfuse production feedback entities connect
                        </h3>
                    </div>
                </div>
                <div className="concept-map-panel__actions">
                    <button
                        type="button"
                        className="concept-map-panel__button"
                        aria-label={isFullscreen ? "Exit fullscreen concept map" : "Make concept map fullscreen"}
                        title={isFullscreen ? "Exit fullscreen" : "Fullscreen"}
                        onClick={() => setIsFullscreen((current) => !current)}
                    >
                        {isFullscreen ? <Minimize2 size={18} /> : <Maximize2 size={18} />}
                    </button>
                    <button
                        type="button"
                        className="concept-map-panel__button"
                        aria-label="Close concept map"
                        onClick={onClose}
                    >
                        <X size={18} />
                    </button>
                </div>
            </div>
            <div className="concept-map-panel__body">
                <div className="concept-flow-canvas">
                    <ReactFlow
                        nodes={nodes}
                        edges={CONCEPT_MAP_EDGES}
                        onNodesChange={onNodesChange}
                        fitView
                        minZoom={0.35}
                        maxZoom={1.35}
                        proOptions={{ hideAttribution: true }}
                        onNodeClick={(_, node) => setSelectedConceptId(node.id)}
                    >
                        <Background color="var(--c-bd-cbd5e1)" gap={18} />
                        <MiniMap pannable zoomable />
                        <Controls showInteractive={false} />
                        <Panel position="top-left" className="concept-flow-panel">
                            Drag, zoom, and click nodes to follow the production loop.
                        </Panel>
                    </ReactFlow>
                </div>
                <aside className="concept-map-detail">
                    <span className="concept-map-detail__eyebrow">Selected concept</span>
                    <h4>{selectedConcept.data.label}</h4>
                    <p>{selectedConcept.data.summary}</p>
                    <div>
                        <span className="concept-map-detail__eyebrow">How to become proficient</span>
                        <p>{selectedConcept.data.proficiency}</p>
                    </div>
                </aside>
            </div>
        </section>
    );
}

function FeedbackGlossary() {
    const defaultLetter = FEEDBACK_GLOSSARY_LETTERS.includes("R") ? "R" : FEEDBACK_GLOSSARY_LETTERS[0];
    const [selectedLetter, setSelectedLetter] = useState(defaultLetter);
    const termsForLetter = FEEDBACK_GLOSSARY_TERMS.filter((entry) => entry.term.toUpperCase().startsWith(selectedLetter));
    const [selectedTerm, setSelectedTerm] = useState(() => termsForLetter[0]?.term || "");
    const selectedEntry = termsForLetter.find((entry) => entry.term === selectedTerm) || termsForLetter[0] || FEEDBACK_GLOSSARY_TERMS[0];

    useEffect(() => {
        if (!termsForLetter.some((entry) => entry.term === selectedTerm)) {
            setSelectedTerm(termsForLetter[0]?.term || "");
        }
    }, [selectedLetter, selectedTerm, termsForLetter]);

    return (
        <div className="feedback-loop-glossary" aria-label="Feedback loop glossary">
            <div className="feedback-loop-content__eyebrow">Glossary</div>
            <h4>Feedback-loop terms</h4>
            <p>Pick a letter, then a term. The glossary stays list-like so definitions remain easy to scan.</p>

            <div className="feedback-loop-glossary__letters" aria-label="Glossary letters">
                {FEEDBACK_GLOSSARY_LETTERS.map((letter) => (
                    <button
                        key={letter}
                        type="button"
                        className={`feedback-loop-glossary__letter ${selectedLetter === letter ? "feedback-loop-glossary__letter--active" : ""}`}
                        onClick={() => setSelectedLetter(letter)}
                    >
                        {letter}
                    </button>
                ))}
            </div>

            <div className="feedback-loop-glossary__terms" aria-label={`${selectedLetter} glossary terms`}>
                {termsForLetter.map((entry) => (
                    <button
                        key={entry.term}
                        type="button"
                        className={`feedback-loop-glossary__pill ${selectedEntry.term === entry.term ? "feedback-loop-glossary__pill--active" : ""}`}
                        onClick={() => setSelectedTerm(entry.term)}
                    >
                        {entry.term}
                    </button>
                ))}
            </div>

            <article className="feedback-loop-glossary__definition">
                <h5>{selectedEntry.term}</h5>
                {selectedEntry.aliases?.length ? <p><strong>Also seen as:</strong> {selectedEntry.aliases.join(", ")}</p> : null}
                <p><strong>Meaning:</strong> {selectedEntry.summary}</p>
                <p>{selectedEntry.details}</p>
                {selectedEntry.links?.length ? (
                    <div className="feedback-loop-glossary__links" aria-label={`${selectedEntry.term} links`}>
                        {selectedEntry.links.map((link) => (
                            <a key={link.href} href={link.href} className="feedback-loop-doc-link">
                                {link.label} <ExternalLink size={12} />
                            </a>
                        ))}
                    </div>
                ) : null}
            </article>
        </div>
    );
}

function TaxonomyTooltipLabel({ group }) {
    return (
        <TooltipTrigger className="feedback-loop-taxonomy-tooltip" tooltip={group.tooltip} variant="taxonomy">
            <span className="feedback-loop-taxonomy-tooltip__label">{group.title}</span>
            <span className="readme-term__icon" aria-hidden="true">i</span>
        </TooltipTrigger>
    );
}

function ScoreTooltipChip({ item, fallback }) {
    return (
        <TooltipTrigger as="code" className="feedback-loop-score-chip" tooltip={SCORE_TAXONOMY_TOOLTIPS[item] || `Why score this? ${fallback}`} variant="taxonomy">
            {item}
        </TooltipTrigger>
    );
}

const FEEDBACK_OVERVIEW_SECTIONS = [
    { id: "frame", label: "Frame" },
    { id: "modes", label: "Modes" },
    { id: "people", label: "People" },
    { id: "domains", label: "Domains" },
    { id: "loop", label: "Loop" },
    { id: "sources", label: "Sources" },
    { id: "sections", label: "Sections" },
    { id: "taxonomy", label: "Taxonomy" },
    { id: "definitions", label: "Definitions" },
    { id: "types", label: "Types" },
    { id: "docs", label: "Docs" },
];

function FeedbackLoopPanel({ onClose, allowClose = true, allowFullscreen = true, showHeader = true }) {
    const [isFullscreen, setIsFullscreen] = useState(false);
    const [activeTabId, setActiveTabId] = useState(FEEDBACK_LOOP_TABS[0].id);
    const [activeOverviewSectionId, setActiveOverviewSectionId] = useState(FEEDBACK_OVERVIEW_SECTIONS[0].id);
    const [activeLoopSectionIndex, setActiveLoopSectionIndex] = useState(0);
    const activeTab = FEEDBACK_LOOP_TABS.find((tab) => tab.id === activeTabId) || FEEDBACK_LOOP_TABS[0];
    const loopSections = activeTab.loopSections || [];
    const activeLoopSection = loopSections[activeLoopSectionIndex] || loopSections[0];
    const stageVisual = FEEDBACK_LOOP_STAGE_VISUALS[activeTab.id];
    const renderFeedbackTermTooltips = createTermTooltipRenderer();

    return (
        <section className={`feedback-loop-panel animate-in${isFullscreen ? " concept-map-panel--fullscreen feedback-loop-panel--fullscreen" : ""}`}>
            {showHeader ? (
                <div className="concept-map-panel__header">
                    <div className="flex min-w-0 flex-1 items-start gap-3">
                        <div className="concept-card__icon flex h-11 w-11 shrink-0 items-center justify-center rounded-2xl">
                            <RotateCcw size={22} />
                        </div>
                        <div className="min-w-0">
                            <div className="concept-card__eyebrow text-[11px] font-bold uppercase tracking-[0.18em]">
                                Feedback loop
                            </div>
                            <h3 className="concept-card__title m-0 mt-1 text-xl font-semibold tracking-tight">
                                From production traces to production changes
                            </h3>
                        </div>
                    </div>
                    <div className="concept-map-panel__actions">
                        {allowFullscreen ? (
                            <button
                                type="button"
                                className="concept-map-panel__button"
                                aria-label={isFullscreen ? "Exit fullscreen feedback loop" : "Make feedback loop fullscreen"}
                                title={isFullscreen ? "Exit fullscreen" : "Fullscreen"}
                                onClick={() => setIsFullscreen((current) => !current)}
                            >
                                {isFullscreen ? <Minimize2 size={18} /> : <Maximize2 size={18} />}
                            </button>
                        ) : null}
                        {allowClose ? (
                            <button
                                type="button"
                                className="concept-map-panel__button"
                                aria-label="Close feedback loop explainer"
                                onClick={onClose}
                            >
                                <X size={18} />
                            </button>
                        ) : null}
                    </div>
                </div>
            ) : null}
            <div className="feedback-loop-panel__body">
                <nav className="feedback-loop-tabs" aria-label="Feedback loop stages">
                    {FEEDBACK_LOOP_TABS.map((tab) => (
                        <button
                            key={tab.id}
                            type="button"
                            className={`feedback-loop-tab ${tab.glossary ? "feedback-loop-tab--glossary" : ""} ${activeTab.id === tab.id ? "feedback-loop-tab--active" : ""}`}
                            onClick={() => {
                                setActiveTabId(tab.id);
                                if (tab.overview) {
                                    setActiveOverviewSectionId(FEEDBACK_OVERVIEW_SECTIONS[0].id);
                                    setActiveLoopSectionIndex(0);
                                }
                            }}
                        >
                            <span className="feedback-loop-tab__label">{tab.label}</span>
                            {tab.menuSubtitle ? (
                                <span className="feedback-loop-tab__subtitle">{tab.menuSubtitle}</span>
                            ) : null}
                        </button>
                    ))}
                </nav>
                <article className="feedback-loop-content">
                    {activeTab.glossary ? (
                        <FeedbackGlossary />
                    ) : activeTab.overview ? (
                        <>
                            <div className="feedback-loop-content__eyebrow">Overview</div>
                            <h4>{activeTab.title}</h4>
                            <p>{renderFeedbackTermTooltips(activeTab.simple)}</p>

                            <nav className="feedback-loop-overview-tabs" aria-label="Overview sections">
                                {FEEDBACK_OVERVIEW_SECTIONS.map((section) => (
                                    <button
                                        key={section.id}
                                        type="button"
                                        className={`feedback-loop-overview-tab${activeOverviewSectionId === section.id ? " feedback-loop-overview-tab--active" : ""}`}
                                        onClick={() => {
                                            setActiveOverviewSectionId(section.id);
                                            if (section.id === "sections") setActiveLoopSectionIndex(0);
                                        }}
                                    >
                                        {section.label}
                                    </button>
                                ))}
                            </nav>

                            <div className="feedback-loop-overview-page">
                                {activeOverviewSectionId === "frame" ? (
                                    <>
                                        <div className="feedback-loop-leader-hero" aria-label="Leader summary">
                                            <div>
                                                <div className="feedback-loop-content__eyebrow">Start with the operating question</div>
                                                <p>{renderFeedbackTermTooltips(activeTab.leaderIntro)}</p>
                                            </div>
                                            <div className="feedback-loop-leader-hero__visual" aria-hidden="true">
                                                <span>Live evidence</span>
                                                <ArrowRightLeft size={18} />
                                                <span>Release decision</span>
                                            </div>
                                        </div>

                                        <div className="feedback-loop-visual-grid" aria-label="Executive intro cards">
                                            {activeTab.introCards.map((card) => (
                                                <section key={card.title} className="feedback-loop-visual-card">
                                                    <div className="feedback-loop-visual-card__icon">
                                                        <FeedbackLoopIcon name={card.icon} />
                                                    </div>
                                                    <h5>{card.title}</h5>
                                                    <p>{renderFeedbackTermTooltips(card.body)}</p>
                                                </section>
                                            ))}
                                        </div>
                                    </>
                                ) : null}

                                {activeOverviewSectionId === "modes" ? (
                                    <div className="feedback-loop-overview-section feedback-loop-split-graphic">
                                        <div className="feedback-loop-content__eyebrow">Live vs offline evals</div>
                                        <div className="feedback-loop-split-graphic__body">
                                            {activeTab.liveOfflineCards.map((card) => (
                                                <section key={card.label} className="feedback-loop-split-card">
                                                    <div className="feedback-loop-split-card__head">
                                                        <span className="feedback-loop-visual-card__icon">
                                                            <FeedbackLoopIcon name={card.icon} />
                                                        </span>
                                                        <h5>{card.label}</h5>
                                                    </div>
                                                    <p>{renderFeedbackTermTooltips(card.body)}</p>
                                                    <div className="feedback-loop-mini-chips">
                                                        {card.examples.map((example) => (
                                                            <span key={example}>{example}</span>
                                                        ))}
                                                    </div>
                                                </section>
                                            ))}
                                        </div>
                                    </div>
                                ) : null}

                                {activeOverviewSectionId === "people" ? (
                                    <div className="feedback-loop-overview-section">
                                        <div className="feedback-loop-content__eyebrow">Who does what</div>
                                        <div className="feedback-loop-visual-grid feedback-loop-visual-grid--roles">
                                            {activeTab.roleCards.map((card) => (
                                                <section key={card.title} className="feedback-loop-visual-card feedback-loop-visual-card--quiet">
                                                    <div className="feedback-loop-visual-card__icon">
                                                        <FeedbackLoopIcon name={card.icon} />
                                                    </div>
                                                    <h5>{card.title}</h5>
                                                    <p>{renderFeedbackTermTooltips(card.body)}</p>
                                                </section>
                                            ))}
                                        </div>
                                    </div>
                                ) : null}

                                {activeOverviewSectionId === "domains" ? (
                                    <>
                                        <div className="feedback-loop-overview-section">
                                            <div className="feedback-loop-content__eyebrow">Domains to evaluate</div>
                                            <div className="feedback-loop-domain-grid">
                                                {activeTab.domainCards.map((card) => (
                                                    <section key={card.title} className="feedback-loop-domain-card">
                                                        <h5>{card.title}</h5>
                                                        <p>{renderFeedbackTermTooltips(card.body)}</p>
                                                    </section>
                                                ))}
                                            </div>
                                        </div>

                                        <div className="feedback-loop-overview-section feedback-loop-risk-board">
                                            <div className="feedback-loop-content__eyebrow">Risk map</div>
                                            <div className="feedback-loop-risk-grid">
                                                {activeTab.riskCards.map((card) => (
                                                    <section key={card.title} className="feedback-loop-risk-card">
                                                        <span>{card.level}</span>
                                                        <h5>{card.title}</h5>
                                                        <p>{renderFeedbackTermTooltips(card.body)}</p>
                                                    </section>
                                                ))}
                                            </div>
                                        </div>
                                    </>
                                ) : null}

                                {activeOverviewSectionId === "loop" ? (
                                    <>
                                        <div className="feedback-loop-deeper">
                                            <div className="feedback-loop-content__eyebrow">Why this matters</div>
                                            {activeTab.why.map((paragraph) => (
                                                <p key={paragraph}>{renderFeedbackTermTooltips(paragraph)}</p>
                                            ))}
                                            <ul className="feedback-loop-overview-benefits">
                                                {activeTab.benefits.map((benefit) => (
                                                    <li key={benefit}>{benefit}</li>
                                                ))}
                                            </ul>
                                        </div>

                                        <div className="feedback-loop-overview-section">
                                            <div className="feedback-loop-content__eyebrow">What the feedback loop is</div>
                                            <div className="feedback-loop-summary-grid" style={{ display: "block" }}>
                                                <div>
                                                    {activeTab.whatFeedbackLoop.paragraphs.map((paragraph) => (
                                                        <p key={paragraph}>{renderFeedbackTermTooltips(paragraph)}</p>
                                                    ))}
                                                </div>
                                                <div className="feedback-loop-callout" style={{ marginTop: "1rem", padding: "0" }}>
                                                    <FeedbackLoopDiagram />
                                                </div>
                                            </div>
                                        </div>

                                        <div className="feedback-loop-example">
                                            <div className="feedback-loop-content__eyebrow">How scores fit into the feedback loop</div>
                                            <p>{activeTab.feedbackLoop.explanation}</p>
                                            <FeedbackFlowPills />
                                        </div>
                                    </>
                                ) : null}

                                {activeOverviewSectionId === "sources" ? (
                                    <>
                                        <div className="feedback-loop-source-table-wrap">
                                            <div className="feedback-loop-content__eyebrow">Score sources</div>
                                            <table className="feedback-loop-source-table">
                                                <thead>
                                                    <tr>
                                                        <th>Source</th>
                                                        <th>Use for</th>
                                                        <th>Strength</th>
                                                        <th>Trade-off</th>
                                                    </tr>
                                                </thead>
                                                <tbody>
                                                    {activeTab.feedbackLoop.sources.map((row) => (
                                                        <tr key={row.source}>
                                                            <td>{row.source}</td>
                                                            <td>{row.useFor}</td>
                                                            <td>{row.strength}</td>
                                                            <td>{row.tradeoff}</td>
                                                        </tr>
                                                    ))}
                                                </tbody>
                                            </table>
                                        </div>

                                        <div className="feedback-loop-source-grid" aria-label="Score source summary cards">
                                            {activeTab.feedbackLoop.sourceCards.map((source) => (
                                                <section key={source.title} className="feedback-loop-source-card">
                                                    <h5>{source.title}</h5>
                                                    <p>{source.body}</p>
                                                </section>
                                            ))}
                                        </div>
                                    </>
                                ) : null}

                                {activeOverviewSectionId === "sections" ? (
                                    <div className="feedback-loop-overview-section">
                                        <div className="feedback-loop-content__eyebrow">Eight feedback loop sections</div>
                                        <p>Use these eight sections as the progression from production evidence to production change. Each section answers a different operational question.</p>
                                        <nav className="feedback-loop-step-nav" aria-label="Feedback loop section picker">
                                            {loopSections.map((section, index) => (
                                                <button
                                                    key={section.number}
                                                    type="button"
                                                    className={`feedback-loop-step-nav__item${activeLoopSectionIndex === index ? " feedback-loop-step-nav__item--active" : ""}`}
                                                    onClick={() => setActiveLoopSectionIndex(index)}
                                                >
                                                    <span className="feedback-loop-step-nav__number">{section.number}</span>
                                                    <span className="feedback-loop-step-nav__title">{section.label}</span>
                                                </button>
                                            ))}
                                        </nav>
                                        {activeLoopSection ? (
                                            <section className="feedback-loop-step-card feedback-loop-step-card--selected" aria-live="polite">
                                                <div className="feedback-loop-step-card__head">
                                                    <span className="feedback-loop-step-card__number">{activeLoopSection.number}</span>
                                                    <span className="feedback-loop-step-card__label">{activeLoopSection.label}</span>
                                                </div>
                                                <h5>{activeLoopSection.title}</h5>
                                                <p>{renderFeedbackTermTooltips(activeLoopSection.body)}</p>
                                                <ul>
                                                    {activeLoopSection.deeper.map((item) => (
                                                        <li key={item}>{renderFeedbackTermTooltips(item)}</li>
                                                    ))}
                                                </ul>
                                                <div className="feedback-loop-step-card__example">
                                                    <strong>Concrete example:</strong> {renderFeedbackTermTooltips(activeLoopSection.example)}
                                                </div>
                                                <div className="feedback-loop-step-controls">
                                                    <button
                                                        type="button"
                                                        className="feedback-loop-step-control"
                                                        onClick={() => setActiveLoopSectionIndex((index) => Math.max(0, index - 1))}
                                                        disabled={activeLoopSectionIndex === 0}
                                                    >
                                                        Previous
                                                    </button>
                                                    <span className="feedback-loop-step-controls__count">{activeLoopSection.number} of {loopSections.length}</span>
                                                    <button
                                                        type="button"
                                                        className="feedback-loop-step-control feedback-loop-step-control--primary"
                                                        onClick={() => setActiveLoopSectionIndex((index) => Math.min(loopSections.length - 1, index + 1))}
                                                        disabled={activeLoopSectionIndex === loopSections.length - 1}
                                                    >
                                                        Next
                                                    </button>
                                                </div>
                                            </section>
                                        ) : null}
                                    </div>
                                ) : null}

                                {activeOverviewSectionId === "taxonomy" ? (
                                    <div className="feedback-loop-taxonomy">
                                        <div className="feedback-loop-content__eyebrow">Taxonomy groups</div>
                                        <div className="feedback-loop-taxonomy-grid">
                                            {activeTab.taxonomy.map((group) => (
                                                <section key={group.title} className="feedback-loop-taxonomy-card">
                                                    <div className="feedback-loop-taxonomy-card__header">
                                                        <h5>
                                                            <TaxonomyTooltipLabel group={group} />
                                                        </h5>
                                                        <span className="feedback-loop-taxonomy-card__kind">{group.kind}</span>
                                                    </div>
                                                    <p>{renderFeedbackTermTooltips(group.note)}</p>
                                                    <div className="feedback-loop-score-chips">
                                                        {group.items.map((item) => (
                                                            <ScoreTooltipChip key={item} item={item} fallback={group.note} />
                                                        ))}
                                                    </div>
                                                </section>
                                            ))}
                                        </div>
                                    </div>
                                ) : null}

                                {activeOverviewSectionId === "definitions" ? (
                                    <div className="feedback-loop-overview-section">
                                        <div className="feedback-loop-content__eyebrow">Detailed score definitions</div>
                                        {activeTab.scoreDefinitions.map((group) => (
                                            <section key={group.title} className="feedback-loop-definition-group">
                                                <h5>{group.title}</h5>
                                                <p><strong>Why we score this:</strong> {group.why}</p>
                                                <div className="feedback-loop-source-table-wrap">
                                                    <table className="feedback-loop-source-table feedback-loop-definition-table">
                                                        <thead>
                                                            <tr>
                                                                <th>Score</th>
                                                                <th>What it captures</th>
                                                                <th>Why we score this</th>
                                                            </tr>
                                                        </thead>
                                                        <tbody>
                                                            {group.rows.map(([score, captures, why]) => (
                                                                <tr key={score}>
                                                                    <td><code>{score}</code></td>
                                                                    <td>{captures}</td>
                                                                    <td>{why}</td>
                                                                </tr>
                                                            ))}
                                                        </tbody>
                                                    </table>
                                                </div>
                                            </section>
                                        ))}
                                    </div>
                                ) : null}

                                {activeOverviewSectionId === "types" ? (
                                    <div className="feedback-loop-overview-section">
                                        <div className="feedback-loop-content__eyebrow">Recommended score types</div>
                                        <div className="feedback-loop-source-table-wrap">
                                            <table className="feedback-loop-source-table">
                                                <thead>
                                                    <tr>
                                                        <th>Type</th>
                                                        <th>Use when</th>
                                                        <th>Example</th>
                                                    </tr>
                                                </thead>
                                                <tbody>
                                                    {activeTab.recommendedTypes.map(([type, useWhen, example]) => (
                                                        <tr key={type}>
                                                            <td>{type}</td>
                                                            <td>{useWhen}</td>
                                                            <td>{example}</td>
                                                        </tr>
                                                    ))}
                                                </tbody>
                                            </table>
                                        </div>
                                    </div>
                                ) : null}

                                {activeOverviewSectionId === "docs" ? (
                                    <div className="feedback-loop-docs">
                                        <div className="feedback-loop-content__eyebrow">Langfuse docs</div>
                                        <div className="feedback-loop-doc-links">
                                            {activeTab.docs.map((doc) => (
                                                <a key={doc.href} href={doc.href} target="_blank" rel="noreferrer" className="feedback-loop-doc-link">
                                                    {doc.label} <ExternalLink size={12} />
                                                </a>
                                            ))}
                                        </div>
                                    </div>
                                ) : null}
                            </div>
                        </>
                    ) : (
                        <>
                            <div className="feedback-loop-content__eyebrow">Simple English</div>
                            <h4>{activeTab.title}</h4>
                            <p>{renderFeedbackTermTooltips(activeTab.simple)}</p>

                            {stageVisual ? (
                                <>
                                    <div className="feedback-loop-stage-hero" aria-label="Leader lens">
                                        <div className="feedback-loop-stage-hero__icon">
                                            <FeedbackLoopIcon name={stageVisual.icon} size={24} />
                                        </div>
                                        <div>
                                            <div className="feedback-loop-content__eyebrow">Leader lens</div>
                                            <h5>{stageVisual.question}</h5>
                                            <p>{renderFeedbackTermTooltips(stageVisual.answer)}</p>
                                        </div>
                                    </div>

                                    <div className="feedback-loop-stage-lane" aria-label="Stage flow">
                                        {stageVisual.lane.map((step, index) => (
                                            <React.Fragment key={step}>
                                                <span>{step}</span>
                                                {index < stageVisual.lane.length - 1 ? <ArrowRightLeft size={15} aria-hidden="true" /> : null}
                                            </React.Fragment>
                                        ))}
                                    </div>

                                    <div className="feedback-loop-stage-grid" aria-label="Stage summary cards">
                                        {stageVisual.cards.map((card) => (
                                            <section key={card.title} className="feedback-loop-visual-card feedback-loop-stage-card">
                                                <div className="feedback-loop-visual-card__icon">
                                                    <FeedbackLoopIcon name={card.icon} />
                                                </div>
                                                <h5>{card.title}</h5>
                                                <p>{renderFeedbackTermTooltips(card.body)}</p>
                                            </section>
                                        ))}
                                    </div>

                                    <div className="feedback-loop-flo-example">
                                        <div className="feedback-loop-content__eyebrow">Concrete Flo example</div>
                                        <p>{renderFeedbackTermTooltips(stageVisual.floExample)}</p>
                                    </div>

                                    <div className="feedback-loop-metric-board" aria-label="Illustrative operating metrics">
                                        <div className="feedback-loop-content__eyebrow">What leadership watches</div>
                                        {stageVisual.metrics.map((metric) => (
                                            <div key={metric.label} className="feedback-loop-metric-row">
                                                <div>
                                                    <strong>{metric.label}</strong>
                                                    <span>{metric.note}</span>
                                                </div>
                                                <div className="feedback-loop-metric-track" aria-hidden="true">
                                                    <span style={{ width: `${metric.value}%` }} />
                                                </div>
                                            </div>
                                        ))}
                                    </div>
                                </>
                            ) : null}

                            <div className="feedback-loop-deeper">
                                <div className="feedback-loop-content__eyebrow">Go deeper</div>
                                <ul>
                                    {activeTab.deeper.map((item) => (
                                        <li key={item}>{renderFeedbackTermTooltips(item)}</li>
                                    ))}
                                </ul>
                            </div>

                            <div className="feedback-loop-example">
                                <div className="feedback-loop-content__eyebrow">Concrete example</div>
                                <p>{renderFeedbackTermTooltips(activeTab.example)}</p>
                            </div>

                            {activeTab.taxonomy?.length ? (
                                <div className="feedback-loop-taxonomy">
                                    <div className="feedback-loop-content__eyebrow">Score taxonomy</div>
                                    <div className="feedback-loop-taxonomy-grid">
                                        {activeTab.taxonomy.map((group) => (
                                            <section key={group.title} className="feedback-loop-taxonomy-card">
                                                <div className="feedback-loop-taxonomy-card__header">
                                                    <h5>
                                                        <TaxonomyTooltipLabel group={group} />
                                                    </h5>
                                                    <span className="feedback-loop-taxonomy-card__kind">{group.kind}</span>
                                                </div>
                                                <p>{renderFeedbackTermTooltips(group.note)}</p>
                                                <div className="feedback-loop-score-chips">
                                                    {group.items.map((item) => (
                                                        <ScoreTooltipChip key={item} item={item} fallback={group.note} />
                                                    ))}
                                                </div>
                                            </section>
                                        ))}
                                    </div>
                                </div>
                            ) : null}

                            {activeTab.docs?.length ? (
                                <div className="feedback-loop-docs">
                                    <div className="feedback-loop-content__eyebrow">Langfuse docs</div>
                                    <div className="feedback-loop-doc-links">
                                        {activeTab.docs.map((doc) => (
                                            <a key={doc.href} href={doc.href} target="_blank" rel="noreferrer" className="feedback-loop-doc-link">
                                                {doc.label} <ExternalLink size={12} />
                                            </a>
                                        ))}
                                    </div>
                                </div>
                            ) : null}
                        </>
                    )}
                </article>
            </div>
        </section>
    );
}

function ConceptPanel({
    activeRung,
    langfuseUrls,
    scoreConfigs,
    selectedScoreConfig,
    scoreConfigError,
    scoreConfigSaving,
    scoreConfigRemoving,
    newScoreConfig,
    setNewScoreConfig,
    onCreateScoreConfig,
    onSelectScoreConfig,
    onRemoveScoreConfig,
}) {
    if (activeRung === "sequence") {
        return (
            <aside className="concept-panel concept-panel--sequence">
                <div className="concept-panel__connector" />
                <div className="concept-card concept-card--sequence">
                    <div className="concept-card__scroll">
                        <div className="mb-5 flex items-start gap-3">
                            <div className="concept-card__icon flex h-11 w-11 shrink-0 items-center justify-center rounded-2xl">
                                <RotateCcw size={22} />
                            </div>
                            <div>
                                <div className="concept-card__eyebrow text-[11px] font-bold uppercase tracking-[0.18em]">
                                    Runbook
                                </div>
                                <h3 className="concept-card__title m-0 mt-1 text-xl font-semibold tracking-tight">
                                    Full feedback sequence
                                </h3>
                            </div>
                        </div>

                        <p className="concept-card__body m-0 text-sm leading-6">
                            Follow this order to turn one Flo answer into trace evidence, human review, reusable test cases, experiments, and a release gate.
                        </p>

                        <div className="sequence-runbook" aria-label="Full feedback sequence">
                            {RUNBOOK_SEQUENCE.map((item) => {
                                const sequenceCard = CONCEPT_CARDS[item.id];
                                const Icon = sequenceCard.icon;
                                return (
                                    <section key={item.id} className="sequence-runbook__section">
                                        <div className="sequence-runbook__heading">
                                            <span className="sequence-runbook__icon"><Icon size={16} /></span>
                                            <div>
                                                <div className="sequence-runbook__eyebrow">{sequenceCard.eyebrow}</div>
                                                <h4>{sequenceCard.title}</h4>
                                            </div>
                                        </div>
                                        <ol className="sequence-runbook__steps">
                                            {item.steps.map((step) => (
                                                <li key={step}>{step}</li>
                                            ))}
                                        </ol>
                                    </section>
                                );
                            })}
                        </div>
                    </div>
                </div>
            </aside>
        );
    }

    const card = CONCEPT_CARDS[activeRung] || CONCEPT_CARDS[1];
    const Icon = card.icon;
    const showDatasetLinks = activeRung === 4 || activeRung === 6;
    const focusedSteps = RUNBOOK_SEQUENCE.find((item) => item.id === activeRung)?.steps || [];

    return (
        <aside className="concept-panel">
            <div className="concept-panel__connector" />
            <div className="concept-card">
                <div className="concept-card__scroll">
                    <div className="mb-5 flex items-start gap-3">
                        <div className="concept-card__icon flex h-11 w-11 shrink-0 items-center justify-center rounded-2xl">
                            <Icon size={22} />
                        </div>
                        <div>
                            <div className="concept-card__eyebrow text-[11px] font-bold uppercase tracking-[0.18em]">
                                {card.eyebrow}
                            </div>
                            <h3 className="concept-card__title m-0 mt-1 text-xl font-semibold tracking-tight">
                                {card.title}
                            </h3>
                        </div>
                    </div>

                    <div className="space-y-4">
                        <section>
                            <h4 className="mb-1 text-xs font-bold uppercase tracking-[0.16em] text-slate-400">
                                Why we need it
                            </h4>
                            <p className="concept-card__body m-0 text-sm leading-6">{renderConceptText(card.why)}</p>
                        </section>
                        <section>
                            <h4 className="mb-1 text-xs font-bold uppercase tracking-[0.16em] text-slate-400">
                                How to use it
                            </h4>
                            <p className="concept-card__body m-0 text-sm leading-6">{renderConceptText(card.use)}</p>
                        </section>
                    </div>

                {focusedSteps.length > 0 && (
                    <section className="focused-runbook">
                        <h4 className="mb-2 text-xs font-bold uppercase tracking-[0.16em] text-slate-400">
                            Step by step
                        </h4>
                        <ol className="focused-runbook__steps">
                            {focusedSteps.map((step) => (
                                <li key={step}>{step}</li>
                            ))}
                        </ol>
                    </section>
                )}

                {showDatasetLinks && (
                    <div className="mt-5 rounded-2xl border border-slate-200 bg-slate-50 p-4">
                        <h4 className="mb-2 text-xs font-bold uppercase tracking-[0.16em] text-slate-400">
                            How this becomes a test set
                        </h4>
                        <p className="concept-card__body m-0 text-sm leading-6">
                            Use the demo-question dropdown for a reviewed sample, click Add to Dataset after a Helpful answer, then run <code className="concept-inline-code">experiment.py</code> after changing the prompt or model. Open the dataset and experiment pages to compare whether Flo still gives safe, accurate, useful answers to questions that already had approved answers.
                        </p>
                        <div className="mt-3 flex flex-wrap gap-2">
                            {langfuseUrls?.datasets && (
                                <a href={langfuseUrls.datasets} target="_blank" rel="noreferrer" className="btn btn-outline">
                                    Datasets <ExternalLink size={14} />
                                </a>
                            )}
                            {langfuseUrls?.experiments && (
                                <a href={langfuseUrls.experiments} target="_blank" rel="noreferrer" className="btn btn-outline">
                                    Experiments <ExternalLink size={14} />
                                </a>
                            )}
                        </div>
                    </div>
                )}

                {activeRung === "annotation" && (
                    <div className="mt-6 border-t border-slate-100 pt-5">
                        <div className="mb-3 flex items-center gap-2 text-sm font-semibold text-slate-900">
                            <ListChecks size={17} /> Available score configs
                        </div>
                        {scoreConfigError && (
                            <div className="mb-3 rounded-xl border border-amber-200 bg-amber-50 px-3 py-2 text-sm text-amber-800">
                                {scoreConfigError}
                            </div>
                        )}
                        <div className="space-y-2">
                            {scoreConfigs.length === 0 && !scoreConfigError ? (
                                <p className="m-0 rounded-xl border border-dashed border-slate-200 bg-slate-50 px-3 py-3 text-sm text-slate-500">
                                    No score configs returned yet. Create the default one below.
                                </p>
                            ) : !scoreConfigError && (
                                scoreConfigs.map((config) => {
                                    const isSelected = config.name === selectedScoreConfig;
                                    const isProtected = PROTECTED_SCORE_CONFIG_NAMES.has(config.name);
                                    const isRemoving = scoreConfigRemoving === config.id;
                                    return (
                                        <div
                                            key={config.id || config.name}
                                            className={`rounded-xl border p-2 transition-all ${isSelected ? "border-amber-300 bg-amber-50 shadow-sm shadow-amber-100" : "border-slate-200 bg-white hover:border-slate-300 hover:bg-slate-50"}`}
                                        >
                                            <div className="flex items-start gap-2">
                                                <button
                                                    type="button"
                                                    className="min-w-0 flex-1 text-left"
                                                    onClick={() => onSelectScoreConfig(config.name)}
                                                >
                                                    <div className="flex items-center justify-between gap-3">
                                                        <span className="font-semibold text-slate-900">{config.name}</span>
                                                        <span className={`rounded-full px-2 py-0.5 text-[11px] font-bold uppercase tracking-wide ${isSelected ? "bg-amber-500 text-white" : "bg-slate-100 text-slate-500"}`}>
                                                            {isSelected ? "Selected" : normalizeDataType(config.data_type)}
                                                        </span>
                                                    </div>
                                                    {config.description && (
                                                        <p className="m-0 mt-1 text-xs leading-5 text-slate-500">
                                                            {config.description}
                                                        </p>
                                                    )}
                                                </button>
                                                {isProtected ? (
                                                    <span className="shrink-0 rounded-full bg-slate-100 px-2 py-1 text-[10px] font-bold uppercase tracking-wide text-slate-500">
                                                        Core
                                                    </span>
                                                ) : (
                                                    <button
                                                        type="button"
                                                        className="inline-flex h-8 w-8 shrink-0 items-center justify-center rounded-lg border border-rose-100 bg-rose-50 text-rose-700 transition hover:border-rose-200 hover:bg-rose-100 disabled:cursor-not-allowed disabled:opacity-60"
                                                        onClick={() => onRemoveScoreConfig(config)}
                                                        disabled={isRemoving}
                                                        title="Archive this learner-created score config"
                                                    >
                                                        <Trash2 size={14} />
                                                    </button>
                                                )}
                                            </div>
                                        </div>
                                    );
                                })
                            )}
                        </div>

                        <form className="mt-5 space-y-3 rounded-2xl border border-slate-200 bg-slate-50 p-4" onSubmit={onCreateScoreConfig}>
                            <div className="flex items-center gap-2 text-sm font-semibold text-slate-900">
                                <Plus size={16} /> Create and select a config
                            </div>
                            <select
                                className="w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm text-slate-900 outline-none transition focus:border-blue-400 focus:ring-4 focus:ring-blue-100"
                                value={newScoreConfig.name}
                                onChange={(event) => {
                                    const template = SCORE_CONFIG_TEMPLATES.find((item) => item.name === event.target.value);
                                    if (template) setNewScoreConfig(template);
                                }}
                            >
                                {SCORE_CONFIG_TEMPLATES.map((template) => (
                                    <option key={template.name} value={template.name}>{template.name}</option>
                                ))}
                            </select>
                            <input
                                className="w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm text-slate-900 outline-none transition focus:border-blue-400 focus:ring-4 focus:ring-blue-100"
                                value={newScoreConfig.name}
                                onChange={(event) => setNewScoreConfig((prev) => ({ ...prev, name: event.target.value }))}
                                placeholder="support_answer_quality"
                            />
                            <select
                                className="w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm text-slate-900 outline-none transition focus:border-blue-400 focus:ring-4 focus:ring-blue-100"
                                value={newScoreConfig.data_type}
                                onChange={(event) => setNewScoreConfig((prev) => ({ ...prev, data_type: event.target.value }))}
                            >
                                <option value="CATEGORICAL">Categorical</option>
                                <option value="BOOLEAN">Boolean</option>
                                <option value="NUMERIC">Numeric</option>
                                <option value="TEXT">Text</option>
                            </select>
                            <textarea
                                className="min-h-20 w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm text-slate-900 outline-none transition focus:border-blue-400 focus:ring-4 focus:ring-blue-100"
                                value={newScoreConfig.description}
                                onChange={(event) => setNewScoreConfig((prev) => ({ ...prev, description: event.target.value }))}
                                placeholder="Explain when reviewers should use this score."
                            />
                            {newScoreConfig.data_type === "CATEGORICAL" && (
                                <textarea
                                    className="min-h-24 w-full rounded-xl border border-slate-200 bg-white px-3 py-2 font-mono text-xs text-slate-900 outline-none transition focus:border-blue-400 focus:ring-4 focus:ring-blue-100"
                                    value={newScoreConfig.categoriesText}
                                    onChange={(event) => setNewScoreConfig((prev) => ({ ...prev, categoriesText: event.target.value }))}
                                    placeholder={"Excellent=1\nAcceptable=0.5\nNeeds review=0"}
                                />
                            )}
                            <button
                                type="submit"
                                className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-blue-600 px-4 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-blue-700 disabled:cursor-not-allowed disabled:opacity-60"
                                disabled={scoreConfigSaving || !newScoreConfig.name.trim()}
                            >
                                <Settings2 size={16} />
                                {scoreConfigSaving ? "Saving..." : "Create & select"}
                            </button>
                        </form>
                    </div>
                )}
                </div>
            </div>
        </aside>
    );
}

// ---------------------------------------------------------------------------
// Feedback Loop Diagram — animated React Flow replacing the text callout card
// ---------------------------------------------------------------------------

const FL_NODES = [
    {
        id: "traces",
        position: { x: 0, y: 80 },
        data: {
            step: "01",
            icon: "Network",
            label: "Traces",
            concept: "What happened",
            desc: "Every agent interaction is recorded as a trace — the full story: user input, system prompt, model choice, tool calls, output, and timing.",
        },
        type: "flNode",
    },
    {
        id: "scored",
        position: { x: 250, y: 80 },
        data: {
            step: "02",
            icon: "Gavel",
            label: "Scored evidence",
            concept: "How good was it",
            desc: "Quality signals are attached to the trace — from user thumbs-up/down, LLM judges, deterministic rules, and business events like task completion.",
        },
        type: "flNode",
    },
    {
        id: "datasets",
        position: { x: 500, y: 80 },
        data: {
            step: "03",
            icon: "Database",
            label: "Datasets",
            concept: "What we learned",
            desc: "Reviewed traces become reusable test cases. Good examples show the bar to clear. Bad examples become regression guards that prevent the same failure twice.",
        },
        type: "flNode",
    },
    {
        id: "experiments",
        position: { x: 750, y: 80 },
        data: {
            step: "04",
            icon: "FlaskConical",
            label: "Experiments",
            concept: "Is the change safe to ship",
            desc: "A proposed change (new prompt, model, or tool) runs against the dataset. Scores from the candidate are compared to the baseline before anything reaches users.",
        },
        type: "flNode",
    },
    {
        id: "production",
        position: { x: 1000, y: 80 },
        data: {
            step: "05",
            icon: "ShieldCheck",
            label: "Safer production",
            concept: "Evidence-backed change",
            desc: "A prompt edit, model swap, guardrail update, or queue threshold change backed by measured evidence — not a vibe check.",
        },
        type: "flNode",
    },
];

const FL_EDGES = [
    { id: "e1", source: "traces",      target: "scored",      label: "get scored",   animated: true },
    { id: "e2", source: "scored",      target: "datasets",    label: "get reviewed", animated: true },
    { id: "e3", source: "datasets",    target: "experiments", label: "run as",        animated: true },
    { id: "e4", source: "experiments", target: "production",  label: "approved as",  animated: true },
];

const FL_EDGE_STYLE   = { stroke: "#94a3b8", strokeWidth: 1.5 };
const FL_EDGE_OPTIONS = { style: FL_EDGE_STYLE, labelStyle: { fill: "var(--c-fg-64748b)", fontSize: 11, fontWeight: 600 }, markerEnd: { type: MarkerType.ArrowClosed, color: "#94a3b8" } };
const styledEdges = FL_EDGES.map(e => ({ ...e, ...FL_EDGE_OPTIONS }));

const FEEDBACK_FLOW_STEPS = [
    { label: "Trace", detail: "capture" },
    { label: "Score", detail: "flag" },
    { label: "Runtime evaluator", detail: "route" },
    { label: "Queue", detail: "review" },
    { label: "Dataset candidate", detail: "curate" },
    { label: "Dataset version", detail: "freeze" },
    { label: "Experiment", detail: "compare" },
    { label: "Offline evaluator", detail: "calibrate" },
    { label: "Release gate", detail: "decide" },
];

const FEEDBACK_LOOP_ICON_COMPONENTS = {
    ShieldCheck,
    RotateCcw,
    Activity,
    Users,
    FlaskConical,
    Wrench,
    BookOpenCheck,
    ClipboardCheck,
    Scale,
    Gauge,
    AlertTriangle,
    Layers,
    FileCheck,
    Database,
    MessageSquare,
    Gavel,
    ListChecks,
    CheckCircle2,
    Settings2,
};

function FeedbackLoopIcon({ name, size = 20 }) {
    const Icon = FEEDBACK_LOOP_ICON_COMPONENTS[name] || Layers;
    return <Icon size={size} aria-hidden="true" />;
}

const PRODUCTION_EVAL_STEPS = [
    {
        text: "A human reviewer opens risky or important traces in the annotation queue.",
        info: "Manual step. A reviewer goes to the Langfuse annotation queue and opens traces that need human judgement, such as low judge scores, compliance warnings, failed tool calls, or important client journeys.",
    },
    {
        text: "The reviewer gives each trace a score and writes why they chose that score.",
        info: "Manual step. The reviewer selects a score such as pass, warn, fail, low, medium, high, or a quality label. They also write the reason so the team can understand the judgement later.",
    },
    {
        text: "The team saves the reviewed question and approved answer into the dataset.",
        info: "Manual or workflow step. The useful part of the trace becomes a dataset item: the user question, the answer the team wants Flo to learn from, the reviewer score, and the review reason.",
    },
    {
        text: "Run experiment A with today's prompt and model. This is the baseline.",
        info: "Workflow step. Run the baseline experiment. It asks today's Flo setup every question in the dataset and records the scores in Langfuse. This creates Run A, your before-change snapshot.",
    },
    {
        text: "Change one thing: either the prompt or the model.",
        info: "Manual change. Edit the prompt, switch the prompt label or version, or choose a different model deployment. Change only one thing so you know what caused the score movement.",
    },
    {
        text: "Run experiment B on the same dataset. This is the candidate.",
        info: "Workflow step. Run the candidate experiment after the change. The same dataset questions are asked again, but this time using the changed prompt or model. This creates Run B.",
    },
    {
        text: "Compare A and B in Langfuse. Look for questions where B scored lower than A.",
        info: "Manual step in Langfuse. Open the dataset, go to Experiments, select Run A and Run B, then compare. Check both the average scores and the individual questions where the candidate answer got worse.",
    },
    {
        text: "Send those lower-scoring questions to the annotation queue for human review.",
        info: "Manual in this lesson; automated in production. In this app, copy the failing trace or run-item evidence into the review queue. In a production setup, a worker can create queue items automatically when B scores below A or below a release threshold.",
    },
    {
        text: "After review, fix the prompt, model choice, tool, rubric, or release threshold.",
        info: "Manual decision. If the candidate answer is worse, update the thing that caused the failure: rewrite the prompt, choose a safer model, fix the tool or tool input, improve the evaluator rubric, or tighten the CI threshold so this regression cannot ship.",
    },
];

const JUDGE_IMPROVEMENT_STEPS = [
    {
        text: "Start with human review as the source of truth.",
        info: "Manual step. A human reviewer checks real traces and gives scores with reasons. Treat those reviewed scores as the answer key for judging whether the LLM judge is right or wrong.",
    },
    {
        text: "Compare the LLM judge score with the human reviewer score.",
        info: "Manual in this lesson; automated in production reports. Look for cases where the judge says pass but the human says fail, or where the judge is too harsh on answers humans approve.",
    },
    {
        text: "Collect the cases where the judge was wrong.",
        info: "Manual step. Save the question, Flo answer, human score, judge score, and reason. These are calibration examples. They show exactly where the judge rubric is unclear or incomplete.",
    },
    {
        text: "Update the judge instructions and examples.",
        info: "Manual change. Edit the judge prompt or rubric so it explains how to score those missed cases. Add a few examples of correct scoring, especially for compliance boundaries and unsupported claims.",
    },
    {
        text: "Run the judge again on the same reviewed examples.",
        info: "Workflow step. Re-run the evaluator on the same reviewed examples so you can see whether the judge now agrees better with human review.",
    },
    {
        text: "Automate only after the judge is stable.",
        info: "Production step. Once judge scores usually match human review, run it automatically on live traces, experiments, and CI gates. Keep sampling failed or borderline cases back into human review so the judge keeps improving.",
    },
];

const RUNBOOK_SEQUENCE = [
    {
        id: 1,
        steps: [
            "User asks Flo a question.",
            "The connected service creates one Langfuse trace for that conversation.",
            "The trace stores the question, prompt, model, answer, tool calls, and later scores.",
            "Every later step writes evidence back to this same trace.",
        ],
    },
    {
        id: "tools",
        steps: [
            "Flo decides whether it needs account or order data.",
            "The connected service runs the mock orders tool instead of letting Flo guess.",
            "Langfuse records the tool input and output on the trace.",
            "Reviewers can check whether Flo chose the right tool and used the returned data.",
        ],
    },
    {
        id: 2,
        steps: [
            "The user clicks Helpful or Not Helpful.",
            "The connected service writes a `user_feedback` score to the trace.",
            "Helpful answers can become approved examples.",
            "Not Helpful answers become cases for review and improvement.",
        ],
    },
    {
        id: "annotation",
        steps: [
            "The team decides what humans should score, such as answer quality or compliance risk.",
            "The team creates a score config in Langfuse.",
            "The score config defines the allowed labels, such as pass, warn, or fail.",
            "A reviewer opens a trace from the annotation queue.",
            "The reviewer chooses a label and writes the reason.",
            "Langfuse saves the human score on the trace.",
        ],
    },
    {
        id: 3,
        steps: [
            "A downstream business action happens after Flo answers.",
            "In this lesson, click Order Completed or Specialist Review to simulate that action.",
            "The connected service writes `business-outcome` to the same trace.",
            "The team can compare answer quality with the real business result.",
        ],
    },
    {
        id: 4,
        steps: [
            "A user asks Flo a realistic question.",
            "Flo answers and Langfuse records the trace.",
            "A user or reviewer marks the answer as useful.",
            "The team saves the question and approved answer into the dataset.",
            "That dataset item becomes a reusable test case.",
            "Future prompt or model changes must answer that same question well.",
        ],
    },
    {
        id: 5,
        steps: [
            "Flo answers the user.",
            "The connected service sends the question and answer to a separate judge model.",
            "The judge writes faithfulness and compliance scores to Langfuse.",
            "Humans review risky, failed, or uncertain cases.",
            "The team improves the judge by comparing it with human-reviewed examples.",
        ],
    },
    {
        id: 6,
        steps: [
            "Run A uses today's prompt and model on the fixed dataset.",
            "Change one thing only: the prompt or the model.",
            "Run B uses the changed setup on the same dataset.",
            "Compare A and B in Langfuse.",
            "Review the exact questions where Run B scored lower.",
            "Promote the change only when the lower scores are fixed or accepted with a clear reason.",
        ],
    },
    {
        id: 7,
        steps: [
            "A developer opens a pull request with a prompt, model, tool, or rubric change.",
            "GitHub Actions runs the experiment command automatically.",
            "The command scores the changed setup against the fixed dataset.",
            "The workflow compares scores with the required thresholds.",
            "If scores pass, the pull request can continue.",
            "If scores fail, the pull request is blocked.",
            "The team reviews the failed questions in Langfuse.",
            "The developer fixes the change or asks for a documented human override.",
        ],
    },
];

function FeedbackFlowPills() {
    return (
        <div className="feedback-loop-flow" aria-label="Feedback loop path">
            {FEEDBACK_FLOW_STEPS.map((step, index) => (
                <React.Fragment key={step.label}>
                    <div className="feedback-loop-flow-pill">
                        <span className="feedback-loop-flow-pill__dot" aria-hidden="true" />
                        <span className="feedback-loop-flow-pill__label">{step.label}</span>
                        <span className="feedback-loop-flow-pill__detail">{step.detail}</span>
                    </div>
                    {index < FEEDBACK_FLOW_STEPS.length - 1 && (
                        <span className="feedback-loop-flow-connector" aria-hidden="true" />
                    )}
                </React.Fragment>
            ))}
        </div>
    );
}

const FL_ICON_MAP = { Network, Gavel, Database, FlaskConical, ShieldCheck };

function FlNode({ data }) {
    const Icon = FL_ICON_MAP[data.icon];
    return (
        <div style={{
            background: "var(--c-bg-ffffff)",
            border: "1.5px solid var(--c-bd-bfdbfe)",
            borderRadius: 12,
            padding: "10px 13px 12px",
            width: 176,
            fontFamily: "inherit",
            boxShadow: "0 2px 12px rgba(37,99,235,0.10)",
        }}>
            <Handle type="target" position={Position.Left}  style={{ background: "#2563eb", width: 7, height: 7 }} />
            <div style={{ display: "flex", alignItems: "center", gap: 6, marginBottom: 5 }}>
                {Icon && <Icon size={14} color="var(--c-fg-2563eb)" strokeWidth={2.2} />}
                <span style={{ fontSize: 9, color: "var(--c-fg-2563eb)", fontWeight: 700, textTransform: "uppercase", letterSpacing: "0.07em" }}>Step {data.step}</span>
            </div>
            <div style={{ fontSize: 12.5, color: "var(--c-fg-1e3a8a)", fontWeight: 700, marginBottom: 3 }}>{data.label}</div>
            <div style={{ fontSize: 10, color: "var(--c-fg-64748b)", fontStyle: "italic", marginBottom: 5 }}>{data.concept}</div>
            <div style={{ fontSize: 10.5, color: "var(--c-fg-334155)", lineHeight: 1.45 }}>{data.desc}</div>
            <Handle type="source" position={Position.Right} style={{ background: "#2563eb", width: 7, height: 7 }} />
        </div>
    );
}

const flNodeTypes = { flNode: FlNode };

function FeedbackLoopDiagram() {
    const [nodes, , onNodesChange] = useNodesState(FL_NODES);

    return (
        <div className="concept-flow-canvas" style={{ width: "100%", height: 360, minHeight: 360, borderRadius: 14, overflow: "hidden" }}>
            <ReactFlow
                nodes={nodes}
                edges={styledEdges}
                nodeTypes={flNodeTypes}
                onNodesChange={onNodesChange}
                fitView
                fitViewOptions={{ padding: 0.24 }}
                minZoom={0.35}
                maxZoom={1.35}
                proOptions={{ hideAttribution: true }}
            >
                <Background color="var(--c-bd-cbd5e1)" gap={18} />
                <Controls showInteractive={false} />
                <Panel position="top-left" className="concept-flow-panel">
                    Drag, zoom, and explore the feedback loop.
                </Panel>
            </ReactFlow>
        </div>
    );
}

// ---------------------------------------------------------------------------

function App() {
    const [message, setMessage] = useState("");
    const [selectedQuestionPlan, setSelectedQuestionPlan] = useState(null);
    const [sentMessage, setSentMessage] = useState("");
    const [loading, setLoading] = useState(false);
    const [chatState, setChatState] = useState(null);
    const [feedbackSent, setFeedbackSent] = useState(false);
    const [feedbackScore, setFeedbackScore] = useState(null);
    const [ticketClosed, setTicketClosed] = useState(false);
    const [addedToDataset, setAddedToDataset] = useState(false);

    // Timer state for loading animation
    const [elapsedTime, setElapsedTime] = useState(0);
    const timerRef = useRef(null);

    const [activeRung, setActiveRung] = useState("sequence");

    // Config — loaded once on mount so the UI shows accurate status text
    const [config, setConfig] = useState({
        live_judge_enabled: false,
        llm_enabled: false,
        langfuse_urls: {},
        langfuse_config: {},
    });

    // Judge scores — polled after each chat response
    const [judgeScores, setJudgeScores] = useState(null); // null=not started, {}=done
    const [judgePolling, setJudgePolling] = useState(false);
    const pollRef = useRef(null);

    const [scoreConfigs, setScoreConfigs] = useState([]);
    const [selectedScoreConfig, setSelectedScoreConfig] = useState("support_answer_quality");
    const [scoreConfigError, setScoreConfigError] = useState("");
    const [scoreConfigSaving, setScoreConfigSaving] = useState(false);
    const [scoreConfigRemoving, setScoreConfigRemoving] = useState("");
    const [newScoreConfig, setNewScoreConfig] = useState(DEFAULT_SCORE_FORM);
    const [runSettings, setRunSettings] = useState({
        model: "gpt-4o",
        promptName: FALLBACK_PROMPT_OPTIONS[0].name,
        promptLabel: FALLBACK_PROMPT_OPTIONS[0].label,
        promptVersion: null,
        promptDisplayName: FALLBACK_PROMPT_OPTIONS[0].display_name,
        systemPrompt: DEFAULT_SYSTEM_PROMPT,
    });
    const [modelOptions, setModelOptions] = useState(FALLBACK_MODEL_OPTIONS);
    const [modelStatus, setModelStatus] = useState("loading");
    const [promptOptions, setPromptOptions] = useState(FALLBACK_PROMPT_OPTIONS);
    const [promptStatus, setPromptStatus] = useState("loading");
    const [resetSaving, setResetSaving] = useState(false);
    const [resetMessage, setResetMessage] = useState("");
    const [experimentBaselineConfig, setExperimentBaselineConfig] = useState(null);
    const [centerView, setCenterView] = useState(getInitialCenterView);

    useEffect(() => {
        fetch(`${API_URL}/config`)
            .then((r) => r.json())
            .then((data) => {
                setConfig(data);
                setRunSettings((prev) => ({
                    ...prev,
                    model: data.default_model || prev.model,
                    promptName: data.default_prompt?.name || prev.promptName,
                    promptLabel: data.default_prompt?.label || prev.promptLabel,
                }));
            })
            .catch(() => { }); // non-fatal — UI degrades gracefully
    }, []);

    useEffect(() => {
        fetch(`${API_URL}/prompts`)
            .then((r) => r.json().then((data) => ({ ok: r.ok, data })))
            .then(({ ok, data }) => {
                if (!ok) throw new Error(data.detail || "Unable to load prompts");
                const prompts = data.prompts?.length ? data.prompts : FALLBACK_PROMPT_OPTIONS;
                const defaultPrompt = prompts.find((prompt) => prompt.name === data.default?.name && prompt.label === data.default?.label) || prompts[0];
                setPromptOptions(prompts);
                setRunSettings((prev) => ({
                    ...prev,
                    promptName: defaultPrompt.name,
                    promptLabel: defaultPrompt.label,
                    promptVersion: defaultPrompt.version || null,
                    promptDisplayName: defaultPrompt.display_name,
                    systemPrompt: defaultPrompt.preview || prev.systemPrompt,
                }));
                setPromptStatus(data.langfuse_managed ? "loaded" : "error");
            })
            .catch(() => {
                setPromptOptions(FALLBACK_PROMPT_OPTIONS);
                setPromptStatus("error");
            });
    }, []);

    useEffect(() => {
        fetch(`${API_URL}/models`)
            .then((r) => r.json().then((data) => ({ ok: r.ok, data })))
            .then(({ ok, data }) => {
                if (!ok) throw new Error(data.detail || "Unable to load OpenAI models");
                const models = data.models?.length ? data.models : FALLBACK_MODEL_OPTIONS;
                setModelOptions(models);
                setRunSettings((prev) => ({
                    ...prev,
                    model: models.includes(prev.model)
                        ? prev.model
                        : data.default_model || models[0] || prev.model,
                }));
                setModelStatus("loaded");
            })
            .catch(() => {
                setModelOptions(FALLBACK_MODEL_OPTIONS);
                setModelStatus("error");
            });
    }, []);

    const loadScoreConfigs = async () => {
        try {
            const response = await fetch(`${API_URL}/score-configs`);
            const data = await response.json();
            if (!response.ok) throw new Error(data.detail || "Unable to load score configs");
            setScoreConfigs((data.score_configs || []).map(normalizeScoreConfig));
            setSelectedScoreConfig(data.selected || "support_answer_quality");
            setScoreConfigError("");
        } catch (error) {
            setScoreConfigError(formatScoreConfigError(error));
        }
    };

    useEffect(() => {
        loadScoreConfigs();
    }, []);

    // Poll /scores/{trace_id} until judge scores arrive or we time out (15s)
    const startJudgePoll = (traceId) => {
        if (!config.live_judge_enabled) return;
        setJudgeScores(null);
        setJudgePolling(true);
        const deadline = Date.now() + 15000;

        const tick = async () => {
            try {
                const res = await fetch(`${API_URL}/scores/${traceId}`);
                const data = await res.json();
                const byName = Object.fromEntries(
                    (data.scores || []).map((s) => [s.name, s]),
                );
                if (byName.faithfulness && byName.compliance_verdict) {
                    setJudgeScores(byName);
                    setJudgePolling(false);
                    return;
                }
            } catch (_) { }
            if (Date.now() < deadline) {
                pollRef.current = setTimeout(tick, 2000);
            } else {
                setJudgePolling(false); // timed out
            }
        };
        pollRef.current = setTimeout(tick, 2000); // first check after 2s
    };

    // Clean up poll timer on unmount
    useEffect(() => {
        return () => {
            clearTimeout(pollRef.current);
            clearInterval(timerRef.current);
        };
    }, []);

    const handleSend = async () => {
        setLoading(true);
        setElapsedTime(0);
        setChatState(null);
        setFeedbackSent(false);
        setFeedbackScore(null);
        setTicketClosed(false);
        setAddedToDataset(false);
        setJudgeScores(null);
        setJudgePolling(false);
        clearTimeout(pollRef.current);
        setSentMessage(message);

        // Start elapsed timer
        timerRef.current = setInterval(() => {
            setElapsedTime((prev) => prev + 0.1);
        }, 100);

        try {
            const response = await fetch(`${API_URL}/chat`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    message,
                    question_queues: selectedQuestionPlan?.queues || [],
                    question_label: selectedQuestionPlan?.group || null,
                    model: runSettings.model,
                    prompt_name: runSettings.promptName,
                    prompt_label: runSettings.promptLabel,
                    prompt_version: runSettings.promptVersion,
                    system_prompt: runSettings.systemPrompt,
                }),
            });
            clearInterval(timerRef.current);
            const data = await response.json();
            setChatState(data);
            startJudgePoll(data.trace_id); // begin polling for judge scores
            setActiveRung(data.tool_call ? "tools" : 2); // Auto-advance feature tour
        } catch (err) {
            clearInterval(timerRef.current);
            console.error(err);
            alert("Error connecting to the optional demo service");
        }
        setLoading(false);
    };

    const resetLocalFlow = () => {
        setMessage("");
        setSelectedQuestionPlan(null);
        setSentMessage("");
        setChatState(null);
        setFeedbackSent(false);
        setFeedbackScore(null);
        setTicketClosed(false);
        setAddedToDataset(false);
        setExperimentBaselineConfig(null);
        setJudgeScores(null);
        setJudgePolling(false);
        setActiveRung("sequence");
        clearTimeout(pollRef.current);
        clearInterval(timerRef.current);
    };

    const handleStartFresh = async () => {
        if (!window.confirm("Reset local Langfuse demo data and clear this lesson UI?")) return;
        setResetSaving(true);
        setResetMessage("");
        try {
            const response = await fetch(`${API_URL}/reset-demo`, { method: "POST" });
            const data = await response.json();
            if (!response.ok) throw new Error(data.detail || "Unable to reset demo data");
            resetLocalFlow();
            setResetMessage("Reset complete. Refresh any open Langfuse tabs to clear old experiment pages from the browser view.");
            await loadScoreConfigs();
        } catch (error) {
            setResetMessage("Reset failed. Check the optional demo service for details.");
            alert(error.message || "Unable to reset demo data");
        } finally {
            setResetSaving(false);
        }
    };

    const handleFeedback = async (score) => {
        if (!chatState?.trace_id) return;

        try {
            await fetch(`${API_URL}/feedback`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    trace_id: chatState.trace_id,
                    value: score,
                    comment: score === 1 ? "User liked this" : "User disliked this",
                }),
            });
            setFeedbackSent(true);
            setFeedbackScore(score);
            setActiveRung(3); // Auto-advance feature tour
        } catch (err) {
            console.error(err);
            alert("Error sending feedback");
        }
    };

    // Rung 3 — simulate a downstream business event (no user UI button in production)
    const handleCloseTicket = async (resolved) => {
        if (!chatState?.trace_id) return;

        try {
            await fetch(`${API_URL}/ticket-resolved`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    trace_id: chatState.trace_id,
                    resolved,
                }),
            });
            setTicketClosed(true);
            setActiveRung(3);
        } catch (err) {
            console.error(err);
            alert("Error closing ticket");
        }
    };

    // Rung 4 — add the approved trace to a Langfuse dataset as ground truth
    const handleAddToDataset = async () => {
        if (!chatState?.trace_id) return;

        try {
            await fetch(`${API_URL}/dataset/add-trace`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    trace_id: chatState.trace_id,
                    input: sentMessage, // use sentMessage, not current input state
                    expected_output: chatState.reply,
                }),
            });
            setAddedToDataset(true);
            setExperimentBaselineConfig(getRunConfigSnapshot(runSettings));
            setActiveRung(6);
        } catch (err) {
            console.error(err);
            alert("Error adding to dataset");
        }
    };

    const handleSelectScoreConfig = async (name) => {
        try {
            const response = await fetch(`${API_URL}/score-configs/selected`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ name }),
            });
            const data = await response.json();
            if (!response.ok) throw new Error(data.detail || "Unable to select score config");
            setSelectedScoreConfig(data.selected);
            setScoreConfigError("");
        } catch (error) {
            setScoreConfigError(error.message || "Unable to select score config");
        }
    };

    const handleCreateScoreConfig = async (event) => {
        event.preventDefault();
        setScoreConfigSaving(true);
        try {
            const payload = {
                name: newScoreConfig.name.trim(),
                data_type: newScoreConfig.data_type,
                description: newScoreConfig.description.trim(),
            };
            if (newScoreConfig.data_type === "CATEGORICAL") {
                payload.categories = parseCategories(newScoreConfig.categoriesText);
            }

            const response = await fetch(`${API_URL}/score-configs`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify(payload),
            });
            const data = await response.json();
            if (!response.ok) throw new Error(data.detail || "Unable to create score config");
            await loadScoreConfigs();
            setSelectedScoreConfig(data.selected || payload.name);
            setNewScoreConfig(DEFAULT_SCORE_FORM);
            setScoreConfigError("");
        } catch (error) {
            setScoreConfigError(error.message || "Unable to create score config");
        } finally {
            setScoreConfigSaving(false);
        }
    };

    const handleRemoveScoreConfig = async (config) => {
        if (PROTECTED_SCORE_CONFIG_NAMES.has(config.name)) return;
        if (!window.confirm(`Archive score config "${config.name}"? Existing scores stay in Langfuse, but this config will be removed from the lesson picker.`)) return;

        setScoreConfigRemoving(config.id);
        try {
            const response = await fetch(`${API_URL}/score-configs/${config.id}`, {
                method: "DELETE",
            });
            const data = await response.json();
            if (!response.ok) throw new Error(data.detail || "Unable to remove score config");
            await loadScoreConfigs();
            setSelectedScoreConfig(data.selected || DEFAULT_SCORE_FORM.name);
            setScoreConfigError("");
        } catch (error) {
            setScoreConfigError(error.message || "Unable to remove score config");
        } finally {
            setScoreConfigRemoving("");
        }
    };

    const currentRunConfig = getRunConfigSnapshot(runSettings);
    const hasCandidateExperimentConfig = Boolean(experimentBaselineConfig)
        && !isSameRunConfig(experimentBaselineConfig, currentRunConfig);

    const completedSteps = [
        ...(chatState ? [1, "annotation"] : []),
        ...(chatState?.tool_call ? ["tools"] : []),
        ...(feedbackSent ? [2] : []),
        ...(ticketClosed ? [3] : []),
        ...(addedToDataset || experimentBaselineConfig ? [4] : []),
        ...(judgeScores ? [5] : []),
    ];
    const showReadme = centerView === "readme";
    const showConcepts = centerView === "concepts";
    const showFeedbackLoop = centerView === "feedback-loop";
    const showDesktopWindowControls = getDesktopWindowControlsEnabled();

    if (FEEDBACK_LOOP_ONLY) {
        return (
            <div className="feedback-loop-embed-page">
                <div className="feedback-loop-embed-shell">
                    <header className="feedback-loop-embed-header" aria-label="Feedback loop shell header">
                        <div className="feedback-loop-embed-brand" data-tauri-drag-region>
                            <FloLogo subtitle="Expert learning" />
                            <div className="feedback-loop-embed-titleblock" data-tauri-drag-region>
                                <p>Feedback loop</p>
                                <h1>From production traces to production changes</h1>
                                <span className="feedback-loop-embed-author">Byron Thanopoulos</span>
                            </div>
                        </div>
                        <ThemeSwitch />
                        {showDesktopWindowControls ? (
                            <div className="feedback-loop-embed-actions">
                                <button
                                    type="button"
                                    className="feedback-loop-embed-window-button"
                                    onClick={() => runDesktopWindowAction("minimize")}
                                    aria-label="Minimize window"
                                    title="Minimize"
                                >
                                    <Minimize2 size={14} />
                                </button>
                                <button
                                    type="button"
                                    className="feedback-loop-embed-window-button"
                                    onClick={() => runDesktopWindowAction("toggleMaximize")}
                                    aria-label="Maximize or restore window"
                                    title="Maximize / Restore"
                                >
                                    <Maximize2 size={14} />
                                </button>
                                <button
                                    type="button"
                                    className="feedback-loop-embed-window-button feedback-loop-embed-window-button--close"
                                    onClick={() => runDesktopWindowAction("close")}
                                    aria-label="Close window"
                                    title="Close"
                                >
                                    <X size={14} />
                                </button>
                            </div>
                        ) : null}
                    </header>
                    <FeedbackLoopPanel onClose={() => setCenterView("live")} allowClose={false} allowFullscreen={false} showHeader={false} />
                    <footer className="feedback-loop-embed-footer" data-tauri-drag-region>
                        Author: Byron Thanopoulos
                    </footer>
                </div>
            </div>
        );
    }

    return (
        <>
            <div className="lesson-flow-layout items-start gap-8 lg:grid lg:grid-cols-[18rem_minmax(0,1fr)] xl:grid-cols-[18rem_minmax(0,1fr)_23rem]">
                <div className="relative z-0 sticky top-6 hidden lg:block">
                    <FeatureTour
                        activeStep={activeRung}
                        completedSteps={completedSteps}
                        onStepSelect={(step) => {
                            setActiveRung(step);
                            setCenterView("live");
                        }}
                        showReadme={showReadme}
                        showConcepts={showConcepts}
                        showFeedbackLoop={showFeedbackLoop}
                        onReadmeToggle={() => setCenterView((current) => current === "readme" ? "live" : "readme")}
                        onConceptsToggle={() => setCenterView((current) => current === "concepts" ? "live" : "concepts")}
                        onFeedbackLoopToggle={() => setCenterView((current) => current === "feedback-loop" ? "live" : "feedback-loop")}
                        onLiveLadderSelect={() => setCenterView("live")}
                    />
                </div>

                <div className="relative z-10 flex-1 min-w-0">
                    {showReadme ? (
                        <ReadmePanel />
                    ) : (
                        <div className="bg-white rounded-xl shadow-sm border border-slate-200 p-6 mb-6">
                            <div className="mb-5 flex items-start gap-4">
                                <FloLogo />
                                <div className="min-w-0 pt-1">
                                    <h2 className="m-0 mb-2 leading-tight text-2xl font-semibold text-slate-900">
                                        Northwind Outfitters support assistant
                                    </h2>
                                    <p className="m-0 text-[0.9375rem] text-slate-600">
                                        Ask about returns, delivery options, pre-order lead times, or
                                        delivery optimisation.
                                    </p>
                                </div>
                            </div>

                            <RunSettingsCard
                                runSettings={runSettings}
                                setRunSettings={setRunSettings}
                                modelOptions={modelOptions}
                                modelStatus={modelStatus}
                                promptOptions={promptOptions}
                                promptStatus={promptStatus}
                                promptLink={config.langfuse_urls?.prompts}
                                langfuseConfig={config.langfuse_config}
                                loading={loading}
                                resetSaving={resetSaving}
                                resetMessage={resetMessage}
                                onDemoQuestionSelect={(selection) => {
                                    setMessage(selection.question);
                                    setSelectedQuestionPlan(selection);
                                }}
                                onStartFresh={handleStartFresh}
                                fallbackPrompt={FALLBACK_PROMPT_OPTIONS[0]}
                                demoQuestions={DEMO_QUESTIONS}
                                toolQuestions={TOOL_QUESTIONS}
                            />

                            <div className="mb-5">
                                <label className="block font-medium mb-2 text-slate-900 text-sm">
                                    Your question
                                </label>
                                <div className="flex gap-3">
                                    <input
                                        type="text"
                                        className="block min-w-0 flex-1 rounded-xl border border-slate-300 bg-white px-4 py-3 text-sm text-slate-900 shadow-sm transition-all placeholder:text-slate-400 focus:border-blue-500 focus:outline-none focus:ring-4 focus:ring-blue-100 disabled:cursor-not-allowed disabled:bg-slate-50 disabled:text-slate-400"
                                        value={message}
                                        onChange={(e) => {
                                            setMessage(e.target.value);
                                            if (selectedQuestionPlan?.question !== e.target.value) {
                                                setSelectedQuestionPlan(null);
                                            }
                                        }}
                                        onKeyDown={(e) =>
                                            e.key === "Enter" && !loading && message && handleSend()
                                        }
                                        placeholder="e.g. What is the returns window for unused items?"
                                        disabled={loading}
                                    />
                                    <button
                                        className="inline-flex min-w-32 items-center justify-center gap-2 whitespace-nowrap rounded-xl bg-blue-600 px-5 py-3 text-sm font-semibold text-white shadow-sm transition-all hover:bg-blue-700 disabled:cursor-not-allowed disabled:opacity-60"
                                        onClick={handleSend}
                                        disabled={loading || !message}
                                    >
                                        {loading ? (
                                            <>
                                                <span className="h-4 w-4 animate-spin rounded-full border-2 border-white/40 border-t-white" />
                                                {elapsedTime.toFixed(1)}s
                                            </>
                                        ) : (
                                            <>
                                                <Send size={16} />
                                                Ask
                                            </>
                                        )}
                                    </button>
                                </div>
                                {selectedQuestionPlan?.queues?.length ? (
                                    <div className="mt-2">
                                        <p className="mb-1 text-xs text-slate-600">Queue tags for selected question:</p>
                                        <div className="queue-pill-row">
                                            {selectedQuestionPlan.queues.map((queueName) => (
                                                <QueuePill key={queueName} queueName={queueName} />
                                            ))}
                                        </div>
                                    </div>
                                ) : null}
                            </div>

                            {chatState && (
                                <div className="response-card animate-in fade-in slide-in-from-bottom-2 duration-300">
                                    {/* Langfuse shortcut links */}
                                    {Object.values(config.langfuse_urls || {}).some(Boolean) && (
                                        <div className="flex flex-wrap items-center gap-2 mb-6 pb-4 border-b border-slate-100">
                                            <div className="flex items-center gap-1.5 text-xs font-semibold text-slate-500 uppercase tracking-widest mr-2">
                                                <ExternalLink size={14} /> Open in Langfuse:
                                            </div>
                                            {config.langfuse_urls.traces && (
                                                <a
                                                    href={config.langfuse_urls.traces}
                                                    target="_blank"
                                                    rel="noreferrer"
                                                    className="text-xs font-medium text-slate-500 hover:text-slate-900 transition-colors px-2 py-1 rounded-md hover:bg-slate-100"
                                                >
                                                    Traces
                                                </a>
                                            )}
                                            {config.langfuse_urls.score_analytics && (
                                                <a
                                                    href={config.langfuse_urls.score_analytics}
                                                    target="_blank"
                                                    rel="noreferrer"
                                                    className="text-xs font-medium text-slate-500 hover:text-slate-900 transition-colors px-2 py-1 rounded-md hover:bg-slate-100"
                                                >
                                                    Score Analytics
                                                </a>
                                            )}
                                            {config.langfuse_urls.annotation && (
                                                <a
                                                    href={config.langfuse_urls.annotation}
                                                    target="_blank"
                                                    rel="noreferrer"
                                                    className="text-xs font-medium text-slate-500 hover:text-slate-900 transition-colors px-2 py-1 rounded-md hover:bg-slate-100"
                                                >
                                                    Annotation
                                                </a>
                                            )}
                                            {config.langfuse_urls.datasets && (
                                                <a
                                                    href={config.langfuse_urls.datasets}
                                                    target="_blank"
                                                    rel="noreferrer"
                                                    className="text-xs font-medium text-slate-500 hover:text-slate-900 transition-colors px-2 py-1 rounded-md hover:bg-slate-100"
                                                >
                                                    Dataset
                                                </a>
                                            )}
                                            {config.langfuse_urls.experiments && (
                                                <a
                                                    href={config.langfuse_urls.experiments}
                                                    target="_blank"
                                                    rel="noreferrer"
                                                    className="text-xs font-medium text-slate-500 hover:text-slate-900 transition-colors px-2 py-1 rounded-md hover:bg-slate-100"
                                                >
                                                    Experiments
                                                </a>
                                            )}
                                            {config.langfuse_urls.score_configs && (
                                                <a
                                                    href={config.langfuse_urls.score_configs}
                                                    target="_blank"
                                                    rel="noreferrer"
                                                    className="text-xs font-medium text-slate-500 hover:text-slate-900 transition-colors px-2 py-1 rounded-md hover:bg-slate-100"
                                                >
                                                    Score Configs
                                                </a>
                                            )}
                                        </div>
                                    )}

                                    <div className="chat-bubble animate-in">
                                        <p>
                                            <strong>Flo:</strong>
                                        </p>
                                        <p>{chatState.reply}</p>
                                        {chatState.tool_call && (
                                            <button
                                                type="button"
                                                className="response-action-button"
                                                onClick={() => handleCloseTicket(true)}
                                                disabled={ticketClosed}
                                            >
                                                <CheckCircle2 size={16} />
                                                {ticketClosed ? "Upgrade logged" : "Upgrade delivery"}
                                            </button>
                                        )}
                                    </div>

                                    <div className="rungs-container">
                                        {/* Rung 1 — trace ID + live judge status */}
                                        <div
                                            className={`rung-section ${activeRung === 1 ? "active-rung" : ""}`}
                                            onClick={() => setActiveRung(1)}
                                        >
                                            <div className="rung-header">
                                                <div className="rung-title">📍 Rung 1: Trace Generated (Observability)</div>
                                                <Info text={RUNG_INFO[1]} />
                                            </div>
                                            <p
                                                style={{
                                                    margin: 0,
                                                    fontSize: "0.875rem",
                                                    color: "var(--text-muted)",
                                                }}
                                            >
                                                Trace ID: <code>{chatState.trace_id}</code>
                                                {chatState.trace_url && (
                                                    <>
                                                        {" "}
                                                        &nbsp;&bull;&nbsp;{" "}
                                                        <a
                                                            href={chatState.trace_url}
                                                            target="_blank"
                                                            rel="noreferrer"
                                                            className="inline-flex items-center gap-1"
                                                        >
                                                            Open Trace <ExternalLink size={13} />
                                                        </a>
                                                    </>
                                                )}
                                            </p>
                                            {chatState.queue_routing?.length ? (
                                                <div className="mt-3 rounded-xl border border-slate-200 bg-slate-50 p-3 text-xs text-slate-700">
                                                    <div className="mb-1 font-semibold text-slate-900">Queue routing for this trace</div>
                                                    <ul className="m-0 ml-4 list-disc space-y-2">
                                                        {chatState.queue_routing.map((route) => (
                                                            <li key={route.queue_name}>
                                                                <div className="queue-route-line">
                                                                    <QueuePill queueName={route.queue_name} />
                                                                    <span className="queue-route-meta">{route.owner} - {route.goal}</span>
                                                                    <span className={`queue-route-status ${route.queued ? "queue-route-status--ok" : "queue-route-status--warn"}`}>
                                                                        {route.queued ? "queued" : route.reason || "not queued"}
                                                                    </span>
                                                                </div>
                                                            </li>
                                                        ))}
                                                    </ul>
                                                </div>
                                            ) : null}
                                        </div>

                                        {chatState.tool_call && (
                                            <div
                                                className={`rung-section ${activeRung === "tools" ? "active-rung" : ""}`}
                                                onClick={() => setActiveRung("tools")}
                                            >
                                                <div className="rung-header">
                                                    <div className="rung-title flex items-center gap-2">
                                                        <Wrench size={18} /> Tool Call (Evaluation Context): Mock Orders Lookup
                                                    </div>
                                                    <Info text={RUNG_INFO.tools} />
                                                </div>
                                                <p className="m-0 text-[0.875rem] text-slate-600">
                                                    Flo called <code>{chatState.tool_call.name}</code> and used the returned order data before answering.
                                                </p>
                                                <div className="mt-3 grid gap-2 rounded-xl border border-amber-100 bg-amber-50/60 p-3 text-sm text-slate-700">
                                                    <div>
                                                        <span className="font-semibold text-slate-900">Input:</span>{" "}
                                                        <code>{JSON.stringify(chatState.tool_call.input)}</code>
                                                    </div>
                                                    <div>
                                                        <span className="font-semibold text-slate-900">Output:</span>{" "}
                                                        <span>{chatState.tool_call.summary}</span>
                                                    </div>
                                                </div>
                                                <div className="action-buttons mt-3">
                                                    <button
                                                        className="btn btn-success"
                                                        onClick={(e) => {
                                                            e.stopPropagation();
                                                            handleCloseTicket(true);
                                                        }}
                                                        disabled={ticketClosed}
                                                    >
                                                        <CheckCircle2 size={16} /> {ticketClosed ? "Client action logged" : "Mark delivery upgrade as completed"}
                                                    </button>
                                                </div>
                                            </div>
                                        )}

                                        {/* Rung 2 — explicit feedback */}
                                        <div
                                            className={`rung-section ${activeRung === 2 || feedbackSent ? "active-rung" : ""}`}
                                            onClick={() => setActiveRung(2)}
                                        >
                                            <div className="rung-header">
                                                <div className="rung-title">
                                                    📍 Rung 2: Explicit Feedback (Human Evaluator Signal)
                                                </div>
                                                <Info text={RUNG_INFO[2]} />
                                            </div>
                                            {feedbackSent ? (
                                                <div
                                                    style={{
                                                        display: "flex",
                                                        alignItems: "center",
                                                        gap: "8px",
                                                        color: "var(--success)",
                                                        fontSize: "0.875rem",
                                                    }}
                                                >
                                                    <CheckCircle2 size={16} /> Feedback recorded in Langfuse
                                                </div>
                                            ) : (
                                                <div className="action-buttons">
                                                    <button
                                                        className="btn btn-outline"
                                                        onClick={(e) => {
                                                            e.stopPropagation();
                                                            handleFeedback(1);
                                                        }}
                                                    >
                                                        <ThumbsUp size={16} /> Helpful
                                                    </button>
                                                    <button
                                                        className="btn btn-outline"
                                                        onClick={(e) => {
                                                            e.stopPropagation();
                                                            handleFeedback(0);
                                                        }}
                                                    >
                                                        <ThumbsDown size={16} /> Not Helpful
                                                    </button>
                                                </div>
                                            )}
                                        </div>

                                        {/* Record Annotation info section */}
                                        <div
                                            className={`rung-section ${activeRung === "annotation" ? "active-rung" : ""}`}
                                            onClick={() => setActiveRung("annotation")}
                                        >
                                            <div className="rung-header">
                                                <div className="rung-title flex items-center gap-2 text-indigo-600 font-semibold text-base">
                                                    <FileCheck size={20} className="text-indigo-500" /> Score
                                                    Configs &amp; Annotation (Human Evaluation)
                                                </div>
                                                <Info text={RUNG_INFO.annotation} />
                                            </div>
                                            <p className="text-[0.875rem] text-slate-600 my-2 leading-snug">
                                                Manual-labelling complement to programmatic scoring. Configs
                                                are defined in Settings.
                                            </p>
                                            <div className="action-buttons mt-3">
                                                {chatState.trace_url && (
                                                    <a
                                                        href={chatState.trace_url}
                                                        target="_blank"
                                                        rel="noreferrer"
                                                        className="btn btn-outline"
                                                    >
                                                        Annotate Trace{" "}
                                                        <ExternalLink size={14} />
                                                    </a>
                                                )}
                                                {config.langfuse_urls?.annotation && (
                                                    <a
                                                        href={config.langfuse_urls.annotation}
                                                        target="_blank"
                                                        rel="noreferrer"
                                                        className="btn btn-outline"
                                                    >
                                                        Annotation Queue{" "}
                                                        <ExternalLink size={14} />
                                                    </a>
                                                )}
                                            </div>
                                        </div>

                                        {/* Rung 3 — server-side / implicit feedback (business outcome) */}
                                        <div
                                            className={`rung-section ${activeRung === 3 || ticketClosed ? "active-rung" : ""}`}
                                            onClick={() => setActiveRung(3)}
                                        >
                                            <div className="rung-header">
                                                <div className="rung-title">📍 Rung 3: Business Outcome (Implicit Evaluator Signal)</div>
                                                <Info text={RUNG_INFO[3]} />
                                            </div>
                                            {ticketClosed ? (
                                                <div
                                                    style={{
                                                        display: "flex",
                                                        alignItems: "center",
                                                        gap: "8px",
                                                        color: "var(--success)",
                                                        fontSize: "0.875rem",
                                                    }}
                                                >
                                                    <CheckCircle2 size={16} /> Business OKR achieved: business outcome logged as implicit feedback
                                                </div>
                                            ) : (
                                                <div className="action-buttons">
                                                    <button
                                                        className="btn btn-success"
                                                        onClick={(e) => {
                                                            e.stopPropagation();
                                                            handleCloseTicket(true);
                                                        }}
                                                    >
                                                        <CheckCircle2 size={16} /> Order Completed
                                                    </button>
                                                    <button
                                                        className="btn btn-outline"
                                                        onClick={(e) => {
                                                            e.stopPropagation();
                                                            handleCloseTicket(false);
                                                        }}
                                                    >
                                                        <ArrowRightLeft size={16} /> Specialist Review
                                                    </button>
                                                </div>
                                            )}
                                        </div>

                                        {/* Rung 4 — dataset curation (only shown after 👍) */}
                                        {feedbackScore === 1 && (
                                            <div
                                                className={`rung-section ${activeRung === 4 || addedToDataset ? "active-rung" : ""} animate-in`}
                                                onClick={() => setActiveRung(4)}
                                            >
                                                <div className="rung-header">
                                                    <div className="rung-title">
                                                        📍 Rung 4: Dataset Curation (Evaluation Test Set)
                                                    </div>
                                                    <Info text={RUNG_INFO[4]} />
                                                </div>
                                                {addedToDataset ? (
                                                    <div
                                                        style={{
                                                            display: "flex",
                                                            alignItems: "center",
                                                            gap: "8px",
                                                            color: "var(--success)",
                                                            fontSize: "0.875rem",
                                                        }}
                                                    >
                                                        <CheckCircle2 size={16} /> Added to
                                                        `user-approved-responses`
                                                    </div>
                                                ) : (
                                                    <button
                                                        className="btn btn-primary"
                                                        onClick={(e) => {
                                                            e.stopPropagation();
                                                            handleAddToDataset();
                                                        }}
                                                    >
                                                        <Database size={16} /> Add to Dataset
                                                    </button>
                                                )}
                                            </div>
                                        )}

                                        {/* Rung 5 — live judge scores */}
                                        <div
                                            className={`rung-section ${activeRung === 5 ? "active-rung" : ""}`}
                                            onClick={() => setActiveRung(5)}
                                        >
                                            <div className="rung-header">
                                                <div className="rung-title">
                                                    📍 Rung 5: Live Judge Scores (LLM-as-Judge Evaluators)
                                                </div>
                                                <Info text={RUNG_INFO[5]} />
                                            </div>
                                            <div className="rung-inline-info" onClick={(event) => event.stopPropagation()}>
                                                <span>Extend this rung</span>
                                                <Info text="You can add more live judges and score dimensions (for example: tool_selection, tool_call_verdict/category/severity, tool_output_utilization, escalation_quality, and client_experience). Each judge should evaluate one clear quality axis and write a named score to Langfuse." />
                                            </div>
                                            {!config.live_judge_enabled ? (
                                                <p
                                                    style={{
                                                        color: "var(--warning)",
                                                        fontSize: "0.875rem",
                                                        margin: 0,
                                                    }}
                                                >
                                                    Live judge inactive — set{" "}
                                                    <code>AZURE_OPENAI_API_KEY</code>.
                                                </p>
                                            ) : judgeScores ? (
                                                <div className="score-grid">
                                                    <ScoreBadge
                                                        label="Faithfulness"
                                                        score={judgeScores.faithfulness}
                                                        comment={judgeScores.faithfulness?.comment}
                                                    />
                                                    <ScoreBadge
                                                        label="Compliance verdict"
                                                        score={judgeScores.compliance_verdict}
                                                        comment={judgeScores.compliance_verdict?.comment}
                                                    />
                                                    <ScoreBadge
                                                        label="Compliance category"
                                                        score={judgeScores.compliance_category}
                                                        comment={judgeScores.compliance_category?.comment}
                                                    />
                                                    <ScoreBadge
                                                        label="Compliance severity"
                                                        score={judgeScores.compliance_severity}
                                                        comment={judgeScores.compliance_severity?.comment}
                                                    />
                                                </div>
                                            ) : judgePolling ? (
                                                <p
                                                    style={{
                                                        color: "var(--text-muted)",
                                                        fontSize: "0.875rem",
                                                        margin: 0,
                                                        display: "flex",
                                                        alignItems: "center",
                                                        gap: "8px",
                                                    }}
                                                >
                                                    <span className="spinner-icon">⏳</span> Scoring via
                                                    background task...
                                                </p>
                                            ) : (
                                                <p
                                                    style={{
                                                        color: "var(--text-muted)",
                                                        fontSize: "0.875rem",
                                                        margin: 0,
                                                    }}
                                                >
                                                    No scores yet.
                                                </p>
                                            )}
                                            <div className="judge-improvement-loop" onClick={(event) => event.stopPropagation()}>
                                                <div className="judge-improvement-loop__head">
                                                    <span>Improve the judge</span>
                                                    <Info text="Do not trust an LLM judge on day one. First compare it with human review, fix the judge rubric and examples, rerun it on the same reviewed cases, and only then automate it for monitoring or release gates." />
                                                </div>
                                                <ol className="judge-improvement-loop__list">
                                                    {JUDGE_IMPROVEMENT_STEPS.map((step, index) => (
                                                        <li key={step.text}>
                                                            <span className="judge-improvement-loop__number">{index + 1}</span>
                                                            <span className="judge-improvement-loop__text">{step.text}</span>
                                                            <span className="judge-improvement-loop__info">
                                                                <Info text={step.info} />
                                                            </span>
                                                        </li>
                                                    ))}
                                                </ol>
                                            </div>
                                        </div>

                                        {/* Rung 6 — experiments */}
                                        <div
                                            className={`rung-section ${activeRung === 6 ? "active-rung" : ""}`}
                                            onClick={() => setActiveRung(6)}
                                        >
                                            <div className="rung-header">
                                                <div className="rung-title">
                                                    📍 Rung 6: Experiments (Offline Evaluators)
                                                </div>
                                                <Info text={RUNG_INFO[6]} />
                                            </div>
                                            <p style={{ color: "var(--text-muted)", fontSize: "0.875rem", margin: "0 0 0.75rem" }}>
                                                The dataset gives experiments real client-approved examples. Run an experiment after changing Flo's prompt or model to check whether the same questions still get safe, useful answers.
                                            </p>
                                            <div className="experiment-config-panel">
                                                <div className="experiment-config-card">
                                                    <span>Approved dataset baseline</span>
                                                    {experimentBaselineConfig ? (
                                                        <>
                                                            <strong>{experimentBaselineConfig.model}</strong>
                                                            <small>{experimentBaselineConfig.promptLabel}</small>
                                                        </>
                                                    ) : (
                                                        <small>Add one Helpful answer to the dataset first.</small>
                                                    )}
                                                </div>
                                                <ArrowRightLeft size={18} className="experiment-config-arrow" />
                                                <div className={`experiment-config-card ${hasCandidateExperimentConfig ? "experiment-config-card--candidate" : ""}`}>
                                                    <span>{hasCandidateExperimentConfig ? "Candidate config" : "Current setup"}</span>
                                                    <strong>{currentRunConfig.model}</strong>
                                                    <small>{currentRunConfig.promptLabel}</small>
                                                </div>
                                            </div>
                                            <p className="experiment-config-note">
                                                {experimentBaselineConfig
                                                    ? hasCandidateExperimentConfig
                                                        ? "You changed the setup. Run experiment.py again to create Run B. Then compare Run A and Run B in Langfuse to see which questions improved or regressed."
                                                        : "This is Run A: today's setup. Run experiment.py once to save this baseline. Then change one thing, run it again as Run B, and compare the two runs."
                                                    : "The experiment needs at least one saved dataset item before there is anything useful to compare."}
                                            </p>
                                            <div className="experiment-checklist" onClick={(event) => event.stopPropagation()}>
                                                <div className="experiment-checklist__head">
                                                    <span>Experiment checklist</span>
                                                    <Info text="Keep the dataset fixed while comparing runs. Change one variable (prompt or model), rerun on the same dataset, and compare run averages plus per-question deltas before promotion." />
                                                </div>
                                                <ol className="experiment-checklist__list">
                                                    <li>Freeze the dataset (do not change test questions during comparison).</li>
                                                    <li>Run baseline once with current model and prompt.</li>
                                                    <li>Change one variable only: prompt or model.</li>
                                                    <li>Run candidate on the same dataset.</li>
                                                    <li>Compare run averages and per-question score deltas.</li>
                                                    <li>Promote only if regressions are understood and acceptable.</li>
                                                </ol>
                                            </div>
                                            <div className="production-eval-loop" onClick={(event) => event.stopPropagation()}>
                                                <div className="production-eval-loop__head">
                                                    <span>Production loop</span>
                                                    <Info text="Human evaluation and experiments work together: a reviewer checks real traces, the team saves useful examples into a dataset, the experiment asks the old and new Flo setups the same questions, and the release gate blocks changes that make answers worse." />
                                                </div>
                                                <ol className="production-eval-loop__list">
                                                    {PRODUCTION_EVAL_STEPS.map((step, index) => (
                                                        <li key={step.text}>
                                                            <span className="production-eval-loop__number">{index + 1}</span>
                                                            <span className="production-eval-loop__text">{step.text}</span>
                                                            <span className="production-eval-loop__info">
                                                                <Info text={step.info} />
                                                            </span>
                                                        </li>
                                                    ))}
                                                </ol>
                                            </div>
                                            <div className="inline-code-row">
                                                <code>Run baseline and candidate on the same dataset</code>
                                                <a href={BASELINE_CANDIDATE_PLAYBOOK_URL} target="_blank" rel="noreferrer" className="btn btn-outline">
                                                    Step-by-step guide <ExternalLink size={14} />
                                                </a>
                                                {config.langfuse_urls?.experiments && (
                                                    <a href={config.langfuse_urls.experiments} target="_blank" rel="noreferrer" className="btn btn-outline">
                                                        Experiments <ExternalLink size={14} />
                                                    </a>
                                                )}
                                            </div>
                                        </div>

                                        {/* Rung 7 — CI/CD regression gate */}
                                        <div
                                            className={`rung-section ${activeRung === 7 ? "active-rung" : ""}`}
                                            onClick={() => setActiveRung(7)}
                                        >
                                            <div className="rung-header">
                                                <div className="rung-title">
                                                    📍 Rung 7: CI/CD Gate (Release Thresholds)
                                                </div>
                                                <Info text={RUNG_INFO[7]} />
                                            </div>
                                            <p style={{ color: "var(--text-muted)", fontSize: "0.875rem", margin: 0 }}>
                                                Once the experiment is trustworthy, run it in CI and fail releases when regression scores drop below your threshold.
                                            </p>
                                        </div>
                                    </div>
                                </div>
                            )}
                        </div>
                    )}
                    {showConcepts && typeof document !== "undefined" ? createPortal(
                        <div className="concept-map-modal" role="dialog" aria-modal="true" aria-label="Learner concept map">
                            <ConceptMapPanel onClose={() => setCenterView("live")} />
                        </div>,
                        document.body,
                    ) : null}
                    {showFeedbackLoop && typeof document !== "undefined" ? createPortal(
                        <div className="concept-map-modal" role="dialog" aria-modal="true" aria-label="Feedback loop explainer">
                            <FeedbackLoopPanel onClose={() => setCenterView("live")} />
                        </div>,
                        document.body,
                    ) : null}
                </div>

                <ConceptPanel
                    activeRung={activeRung}
                    langfuseUrls={config.langfuse_urls}
                    scoreConfigs={scoreConfigs}
                    selectedScoreConfig={selectedScoreConfig}
                    scoreConfigError={scoreConfigError}
                    scoreConfigSaving={scoreConfigSaving}
                    scoreConfigRemoving={scoreConfigRemoving}
                    newScoreConfig={newScoreConfig}
                    setNewScoreConfig={setNewScoreConfig}
                    onCreateScoreConfig={handleCreateScoreConfig}
                    onSelectScoreConfig={handleSelectScoreConfig}
                    onRemoveScoreConfig={handleRemoveScoreConfig}
                />
            </div>
        </>
    );
}

export default App;
