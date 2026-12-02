import React, { useEffect, useMemo, useRef, useState } from 'react';
import hljs from 'highlight.js/lib/core';
import python from 'highlight.js/lib/languages/python';
import {
    Activity,
    ArrowDown,
    ArrowLeft,
    ArrowRight,
    BarChart3,
    Check,
    CheckCircle2,
    ClipboardCheck,
    Copy,
    Database,
    ExternalLink,
    FlaskConical,
    Gauge,
    GitBranch,
    Layers3,
    MessageSquareText,
    Network,
    Route,
    ShieldCheck,
    Sparkles,
    Users,
} from 'lucide-react';

hljs.registerLanguage('python', python);

const LANGFUSE_GITHUB = 'https://github.com/langfuse/langfuse';
const COURSE_GITHUB   = 'https://github.com/IcodeNet/langfuse-101';

const FLOW_STEPS = [
    { label: 'Trace',               detail: 'capture'   },
    { label: 'Score',               detail: 'flag'      },
    { label: 'Runtime evaluator',   detail: 'route'     },
    { label: 'Queue',               detail: 'review'    },
    { label: 'Dataset candidate',   detail: 'curate'    },
    { label: 'Dataset version',     detail: 'freeze'    },
    { label: 'Experiment',          detail: 'compare'   },
    { label: 'Offline evaluator',   detail: 'calibrate' },
    { label: 'Release gate',        detail: 'decide'    },
];

function FlowPills() {
    return (
        <div className="pres-flow" aria-label="Production evidence loop">
            {FLOW_STEPS.map((step, index) => (
                <React.Fragment key={step.label}>
                    <div className="pres-flow__pill">
                        <span className="pres-flow__dot" aria-hidden="true" />
                        <span className="pres-flow__label">{step.label}</span>
                        <span className="pres-flow__detail">{step.detail}</span>
                    </div>
                    {index < FLOW_STEPS.length - 1 && (
                        <span className="pres-flow__connector" aria-hidden="true" />
                    )}
                </React.Fragment>
            ))}
        </div>
    );
}

function CodeBlock({ code }) {
    const [copied, setCopied] = useState(false);
    const timerRef = useRef(null);

    const highlighted = useMemo(
        () => hljs.highlight(code, { language: 'python' }).value,
        [code]
    );

    const handleCopy = async () => {
        try {
            await navigator.clipboard.writeText(code);
            setCopied(true);
            clearTimeout(timerRef.current);
            timerRef.current = setTimeout(() => setCopied(false), 1500);
        } catch {}
    };

    return (
        <div className="code-block">
            <div className="code-block__bar">
                <span className="code-block__lang">python</span>
                <button
                    type="button"
                    className={`code-block__copy${copied ? ' code-block__copy--copied' : ''}`}
                    aria-label={copied ? 'Copied' : 'Copy code'}
                    onClick={handleCopy}
                >
                    {copied
                        ? <><Check size={12} strokeWidth={2.5} /> Copied</>
                        : <><Copy size={12} strokeWidth={2} /> Copy</>}
                </button>
            </div>
            <pre className="code-block__pre">
                <code dangerouslySetInnerHTML={{ __html: highlighted }} />
            </pre>
        </div>
    );
}

const slides = [
    {
        eyebrow: 'Langfuse 101',
        title: 'From first trace to production confidence',
        subtitle: 'Each section maps to a hands-on lesson in this repo. Run the lesson, see the trace.',
        icon: Sparkles,
        level: 'Intro',
        lesson: null,
        bullets: [
            {
                text: 'One line to create a trace and make the invisible visible.',
                code: `from langfuse import Langfuse
langfuse = Langfuse()
agent_span = langfuse.start_observation(name="my-agent", as_type="agent")
agent_span.end()`,
            },
            {
                text: 'Add user, session, and environment context for searchable evidence.',
                code: `agent_span = langfuse.start_observation(
    name="support-agent",
    as_type="agent",
    user_id="usr-42",
    session_id="sess-abc",
    metadata={"env": "production"},
)
agent_span.end()`,
            },
            {
                text: 'Score any trace to turn behaviour into an operational signal.',
                code: `agent_span = langfuse.start_observation(name="support-agent", as_type="agent")
agent_span.score(
    name="user_feedback",
    value=1,          # 1 = helpful
    comment="Clear answer",
)
agent_span.end()`,
            },
        ],
        takeaway: 'The goal is not just to learn Langfuse. The goal is to run LLM systems with evidence.',
    },
    {
        eyebrow: 'Why observability first',
        title: 'A trace is the smallest production truth',
        subtitle: 'Before you can improve an AI workflow, you need a durable record of what happened.',
        icon: Activity,
        level: '01',
        lesson: '01-minimal-span',
        bullets: [
            {
                text: 'Capture inputs, outputs, timing, model, cost, and user context in one object.',
                code: `agent_span = langfuse.start_observation(
    name="northwind-support-agent",
    as_type="agent",
    input={"question": user_question},
    output={"answer": response},
)
agent_span.end()`,
            },
            {
                text: 'Use spans to separate retrieval, tool calls, prompts, and generation.',
                code: `span = agent_span.start_observation(name="retrieve-returns-knowledge", as_type="span")
# ... vector search ...
span.update(output={"chunks": 3})
span.end()`,
            },
            {
                text: 'A trace is evidence, not a debug log — keep names stable and searchable.',
                code: `# Good: stable, low-cardinality name
langfuse.start_observation(name="northwind-support-agent", as_type="agent").end()

# Avoid: dynamic values in trace names
# langfuse.start_observation(name=f"agent-{user_id}-{timestamp}", as_type="agent")`,
            },
        ],
        takeaway: 'If it is not traced, it is hard to explain, score, reproduce, or improve.',
    },
    {
        eyebrow: 'Minimal span',
        title: 'Start with one span, then nest the workflow',
        subtitle: 'A single span makes the invisible visible. Nested spans turn a request into a map.',
        icon: Layers3,
        level: '04',
        lesson: '04-basic-tracing',
        bullets: [
            {
                text: 'Instrument the smallest useful unit of work first.',
                code: `from langfuse.decorators import observe

@observe(name="format-response")
def format_response(raw: str) -> str:
    return raw.strip()
# Langfuse records timing + input/output automatically`,
            },
            {
                text: 'Group related spans into a trace that mirrors the user request.',
                code: `span = agent_span.start_observation(name="retrieve-and-answer", as_type="span")
try:
    chunks = retrieve(question)
    answer = generate(chunks)
    span.update(output=answer)
finally:
    span.end()`,
            },
            {
                text: 'Name spans after business actions, not implementation trivia.',
                code: `# Good
span = agent_span.start_observation(name="retrieve-returns-knowledge", as_type="span")

# Avoid
span = agent_span.start_observation(name="chroma_collection_query_v3", as_type="span")`,
            },
        ],
        takeaway: 'Simple tracing creates the foundation for every later production practice.',
    },
    {
        eyebrow: 'Context propagation',
        title: 'Follow the same user intent across services',
        subtitle: 'Production systems cross files, services, tools, and agents. Context links them together.',
        icon: GitBranch,
        level: '03',
        lesson: '03-context-propagation',
        bullets: [
            {
                text: 'Propagate the trace ID through chains, jobs, agents, and callbacks.',
                code: `from langfuse.decorators import langfuse_context

langfuse_context.update_current_trace(
    trace_id=parent_trace_id,
)`,
            },
            {
                text: 'Attach session, user, environment, and release metadata early.',
                code: `agent_span = langfuse.start_observation(
    name="support-agent",
    as_type="agent",
    user_id=user_id,
    session_id=session_id,
    tags=["lesson-03", "production"],
)
agent_span.end()`,
            },
            {
                text: 'Stable correlation tags let dashboards group the right events.',
                code: `agent_span.update(metadata={
    "agent_version": "v2.1",
    "prompt_label":  "production",
    "environment":   "prod",
})`,
            },
        ],
        takeaway: 'Good metadata turns scattered events into an explainable product story.',
    },
    {
        eyebrow: 'Prompt operations',
        title: 'Prompts become managed production artifacts',
        subtitle: 'Prompt management is where experiments, labels, versions, and rollout discipline begin.',
        icon: MessageSquareText,
        level: '06',
        lesson: '06-prompt-management',
        bullets: [
            {
                text: 'Fetch the labelled production prompt at runtime — no hard-coded strings.',
                code: `prompt = lf.get_prompt(
    "northwind-support-system",
    label="production",
)
messages = prompt.compile(product="Northwind Trail Club")`,
            },
            {
                text: 'Labels control what production uses today — no code deploy needed.',
                code: `# Promote version 7 to "production" label in Langfuse UI
# Your app code never changes:
prompt = lf.get_prompt("judge-compliance", label="production")`,
            },
            {
                text: 'Link the prompt version to every trace for drift-free debugging.',
                code: `generation = agent_span.start_observation(
    name="llm-answer",
    as_type="generation",
    prompt=prompt,   # version + label recorded
    model="gpt-4o",
)`,
            },
        ],
        takeaway: 'A prompt is not just text. In production it is a versioned dependency.',
    },
    {
        eyebrow: 'Instrumentation surface',
        title: 'Models, tools, chains, and agents need different lenses',
        subtitle: 'Langfuse becomes more valuable as the trace explains the full decision path.',
        icon: Network,
        level: '05',
        lesson: '05-llm-instrumentation',
        bullets: [
            {
                text: 'Record model calls as generations: tokens, cost, latency, model name.',
                code: `gen = agent_span.start_observation(
    name="northwind-answer",
    as_type="generation",
    model="gpt-4o",
    input=messages,
    output=response.choices[0].message.content,
    usage_details=response.usage.model_dump(),
)`,
            },
            {
                text: 'Trace tool arguments, results, and error handling as separate spans.',
                code: `tool_span = agent_span.start_observation(name="get-account-balance", as_type="tool")
try:
    result = fetch_balance(account_id)
    tool_span.update(output=result)
    tool_span.end()
except Exception as e:
    tool_span.update(level="ERROR", status_message=str(e))
    tool_span.end()`,
            },
            {
                text: 'Show agent handoffs so orchestration choices are first-class evidence.',
                code: `span = agent_span.start_observation(name="compliance-checker", as_type="span")
try:
    verdict = compliance_agent.run(answer)
    span.update(output={"verdict": verdict})
finally:
    span.end()`,
            },
        ],
        takeaway: 'Production readiness depends on seeing the whole workflow, not only the final answer.',
    },
    {
        eyebrow: 'Evaluation basics',
        title: 'Scores translate traces into operational signals',
        subtitle: 'Evaluations help teams decide what is good, risky, improving, or blocked.',
        icon: BarChart3,
        level: '12',
        lesson: '12-evaluations-scores',
        bullets: [
            {
                text: 'Use deterministic checks where rules are clear.',
                code: `has_citation = "[Source:" in answer
trace.score(
    name="has_citation",
    value=int(has_citation),
)`,
            },
            {
                text: 'Use an LLM judge when quality requires judgment.',
                code: `verdict = run_judge(answer, context)
trace.score(
    name="faithfulness",
    value=verdict["score"],   # 0.0–1.0
    comment=verdict["reason"],
)`,
            },
            {
                text: 'Track score name, type, and thresholds — scores without decisions are decoration.',
                code: `trace.score(
    name="compliance_verdict",
    value="pass",
    data_type="CATEGORICAL",
)`,
            },
        ],
        takeaway: 'Scores are useful when they drive a decision, not when they decorate a dashboard.',
    },
    {
        eyebrow: 'Rubrics and judges',
        title: 'A judge needs a clear rubric and a known blind spot list',
        subtitle: 'Runnable evaluation prompts should say what to judge, how to classify, and when to abstain.',
        icon: ClipboardCheck,
        level: '07',
        lesson: '16-user-feedback-loop',
        bullets: [
            {
                text: 'Define dimensions: faithfulness, compliance verdict, category, severity.',
                code: `JUDGE_SYSTEM = """
Score faithfulness 0-1 (grounded in retrieved facts).
compliance_verdict: pass | warn | fail
compliance_category: advice_boundary | disclosure | other
compliance_severity: low | medium | high | critical
"""`,
            },
            {
                text: 'Add few-shot examples for common production failures.',
                code: `FEW_SHOT = [
    {"role": "user",      "content": JUDGE_SYSTEM},
    {"role": "assistant", "content":
        '{"verdict":"fail","category":"advice_boundary"}'},
    # add 2-3 representative examples
]`,
            },
            {
                text: 'Review judge drift with humans and datasets before trusting gates.',
                code: `dataset = lf.get_dataset("judge-calibration-v3")
for item in dataset.items:
    score = judge(item.input)
    item.link(trace, run_name="judge-audit-2024-07")`,
            },
        ],
        takeaway: 'The rubric is the contract. The judge is only the executable form of that contract.',
    },
    {
        eyebrow: 'Datasets',
        title: 'Candidate examples become frozen dataset versions',
        subtitle: 'Production learning needs a path from live evidence to reproducible experiments.',
        icon: Database,
        level: '08',
        lesson: '16-user-feedback-loop',
        bullets: [
            {
                text: 'Route flagged traces into a human review queue via score thresholds.',
                code: `if verdict == "fail" or severity in ("high", "critical"):
    trace.score(name="review_queue", value=1)
    # visible in Langfuse annotation view`,
            },
            {
                text: 'Promote reviewed examples to dataset candidates.',
                code: `dataset = lf.get_dataset("northwind-support-candidates")
lf.create_dataset_item(
    dataset_name="northwind-support-candidates",
    input={"question": q},
    expected_output={"answer": corrected_answer},
    source_trace_id=trace.id,
)`,
            },
            {
                text: 'Freeze a named dataset version before running any experiment.',
                code: `# In Langfuse UI: Datasets → Create run
# → name it "v3-baseline"
# All experiment comparisons reference the same frozen items`,
            },
        ],
        takeaway: 'A dataset version is the repeatable yardstick for product change.',
    },
    {
        eyebrow: 'Experiments',
        title: 'Compare changes before customers feel them',
        subtitle: 'Experiments turn new prompts, models, and chains into measurable candidates.',
        icon: FlaskConical,
        level: '09',
        lesson: '14-evaluation',
        bullets: [
            {
                text: 'Run the same frozen dataset against competing configurations.',
                code: `for item in dataset.items:
    answer = "candidate answer"
    run_span = langfuse.start_observation(name="experiment-run-v2", as_type="agent")
    run_span.update(output={"answer": answer})
    run_span.end()
    item.link(run_span, run_name="prompt-v2-gpt4o")`,
            },
            {
                text: 'Compare quality, cost, latency, and failure category movement.',
                code: `# Langfuse UI: Datasets → select dataset → compare runs
# avg faithfulness  v1=0.74  v2=0.81
# avg latency       v1=1.2s  v2=0.9s
# compliance fail   v1=12%   v2=4%`,
            },
            {
                text: 'Keep the winning change tied to the evidence that justified release.',
                code: `run_span = langfuse.start_observation(
    name="northwind-support-agent",
    as_type="agent",
    tags=["prompt-v2", "experiment-2024-07-win"],
)
run_span.end()`,
            },
        ],
        takeaway: 'Experiments are the bridge between learning and shipping.',
    },
    {
        eyebrow: 'Feedback loop',
        title: 'Runtime signals create the next evaluation set',
        subtitle: null,
        flow: true,
        icon: Route,
        level: '10',
        lesson: '16-user-feedback-loop',
        bullets: [
            {
                text: 'Runtime evaluators score live traces and route risk to queues.',
                code: `verdict = judge_compliance(answer, context)
trace.score(name="compliance_verdict", value=verdict)
if verdict == "fail":
    trace.score(name="review_queue", value=1)`,
            },
            {
                text: 'Human review converts ambiguous failures into labelled examples.',
                code: `# Annotator corrects Flo's answer in Langfuse annotation view
# → promoted to dataset candidate
# → source_trace_id preserved for full audit trail`,
            },
            {
                text: 'Offline evaluators calibrate releases against frozen datasets.',
                code: `run = {"compliance_pass_rate": 0.94}
assert run["compliance_pass_rate"] >= 0.92, "Gate failed"`,
            },
        ],
        takeaway: 'The loop keeps production evidence connected to product improvement.',
    },
    {
        eyebrow: 'Users and sessions',
        title: 'Production quality is measured across real journeys',
        subtitle: 'Individual generations matter, but user trust is built across sessions.',
        icon: Users,
        level: '11',
        lesson: '15-sessions-users-production',
        bullets: [
            {
                text: 'Track user and session IDs so a conversation is one queryable unit.',
                code: `agent_span = langfuse.start_observation(
    name="northwind-support-agent",
    as_type="agent",
    user_id=customer_id,        # stable across sessions
    session_id=conversation_id, # one chat window
)
agent_span.end()`,
            },
            {
                text: 'Connect feedback, support tickets, and trace outcomes to the same user.',
                code: `trace.score(
    name="business-outcome",
    value=1 if ticket_resolved else 0,
    comment=f"Ticket {ticket_id}",
)`,
            },
            {
                text: 'Separate isolated model mistakes from repeated journey failures.',
                code: `# Langfuse UI: Sessions → filter user_id
# See all traces in a conversation ordered by time
# Pattern: same question asked 3× → model failure, not user error`,
            },
        ],
        takeaway: 'A production AI product is judged by user outcomes, not isolated completions.',
    },
    {
        eyebrow: 'Guardrails and gates',
        title: 'Release decisions need explicit thresholds',
        subtitle: 'A release gate makes the quality bar visible before a change reaches production.',
        icon: ShieldCheck,
        level: '12',
        lesson: '13-ci-validation-gating',
        bullets: [
            {
                text: 'Define pass, warn, and block thresholds per score dimension.',
                code: `THRESHOLDS = {
    "compliance_pass_rate": 0.92,  # block below
    "faithfulness_avg":     0.78,  # warn below 0.78
    "review_queue_rate":    0.05,  # warn above
}`,
            },
            {
                text: 'Gate high-risk releases in CI using the offline evaluator result.',
                code: `result = {"compliance_pass_rate": 0.91}
if result["compliance_pass_rate"] < THRESHOLDS["compliance_pass_rate"]:
    raise SystemExit("Release gate: compliance below threshold")`,
            },
            {
                text: 'Escalate severe categories to review instead of averaging them away.',
                code: `criticals = [s for s in scores if s.get("severity") == "critical"]
if criticals:
    raise SystemExit(
        f"Gate: {len(criticals)} critical issue(s) — must review"
    )`,
            },
        ],
        takeaway: 'A gate is where evaluation becomes product governance.',
    },
    {
        eyebrow: 'Production dashboards',
        title: 'Dashboards should answer operating questions',
        subtitle: 'The best dashboards tell leaders where quality, cost, and risk are moving.',
        icon: Gauge,
        level: '13',
        lesson: '19-dashboard-widgets',
        bullets: [
            {
                text: 'Create reusable score widgets for the key operational signals.',
                code: `import subprocess

subprocess.run(
    ["uv", "run", "python", "scripts/langfuse/create_dashboard_widgets.py"],
    check=True,
)`,
            },
            {
                text: 'Pair quality signals with latency and cost on every generation.',
                code: `gen = agent_span.start_observation(
    name="northwind-answer",
    as_type="generation",
    model="gpt-4o",
    usage_details=response.usage.model_dump(),
    metadata={"completion_start_time": t_first},
)`,
            },
            {
                text: 'Use dashboards to prioritize the review queue and experiment backlog.',
                code: `# Langfuse UI: Dashboards → Negative feedback traces widget
# → click trace → inspect score + observation
# → promote to dataset candidate if reproducible failure`,
            },
        ],
        takeaway: 'Dashboards are for decisions. They should expose the next action.',
    },
    {
        eyebrow: 'Course destination',
        title: 'Langfuse in production is an evidence loop',
        subtitle: 'The course moves from simple traces to a production operating model for LLM teams.',
        icon: CheckCircle2,
        level: 'Production model',
        lesson: null,
        bullets: [
            {
                text: 'Observe real behaviour with traces, spans, and metadata.',
                code: `# Lessons 01–05
agent = langfuse.start_observation(name="my-agent", as_type="agent", user_id=..., session_id=...)
span  = agent.start_observation(name="retrieve-knowledge", as_type="span")
gen   = span.start_observation(name="llm-answer", as_type="generation", model=...)`,
            },
            {
                text: 'Evaluate behaviour with rubrics, scores, and datasets.',
                code: `# Lessons 06–12
trace.score(name="faithfulness", value=0.91)
trace.score(name="compliance_verdict", value="pass")
langfuse.create_dataset_item(dataset_name="lesson-dataset", input=..., source_trace_id=trace.id)`,
            },
            {
                text: 'Improve safely with experiments, feedback loops, and release gates.',
                code: `# Lessons 13–19
for item in dataset.items:
    item.link(trace, run_name="prompt-v3-experiment")
assert scores["compliance_pass_rate"] >= 0.92, "Gate failed"`,
            },
        ],
        takeaway: 'Students finish with a production mental model, not only a tool tour.',
    },
];

function useKeyboardNavigation(onPrevious, onNext) {
    useEffect(() => {
        const handleKeyDown = (event) => {
            if (event.key === 'ArrowLeft' || event.key === 'PageUp')   onPrevious();
            if (event.key === 'ArrowRight' || event.key === 'PageDown' || event.key === ' ') onNext();
        };
        window.addEventListener('keydown', handleKeyDown);
        return () => window.removeEventListener('keydown', handleKeyDown);
    }, [onPrevious, onNext]);
}

export default function App() {
    const [activeSlideIndex, setActiveSlideIndex] = useState(0);
    const [activeStepIndex, setActiveStepIndex] = useState(0);
    const activeSlide = slides[activeSlideIndex];
    const ActiveIcon  = activeSlide.icon;
    const totalSteps  = activeSlide.bullets.length;

    const goNext = () => {
        if (activeStepIndex < totalSteps - 1) {
            setActiveStepIndex((s) => s + 1);
        } else if (activeSlideIndex < slides.length - 1) {
            setActiveSlideIndex((i) => i + 1);
            setActiveStepIndex(0);
        }
    };

    const goPrevious = () => {
        if (activeStepIndex > 0) {
            setActiveStepIndex((s) => s - 1);
        } else if (activeSlideIndex > 0) {
            const prevSlide = slides[activeSlideIndex - 1];
            setActiveSlideIndex((i) => i - 1);
            setActiveStepIndex(prevSlide.bullets.length - 1);
        }
    };

    useKeyboardNavigation(goPrevious, goNext);

    return (
        <div className="proto-shell">
            <header className="proto-header">
                <div className="proto-header__brand">
                    <div className="proto-header__mark">
                        <Sparkles size={18} strokeWidth={2} />
                    </div>
                    <div>
                        <div className="proto-header__label">Langfuse 101</div>
                        <div className="proto-header__title">From first trace to production confidence</div>
                    </div>
                </div>
                <div className="proto-header__right">
                    <a className="proto-gh-link" href={LANGFUSE_GITHUB} target="_blank" rel="noopener noreferrer">
                        <ExternalLink size={13} /> langfuse/langfuse
                    </a>
                    <a className="proto-gh-link" href={COURSE_GITHUB} target="_blank" rel="noopener noreferrer">
                        <ExternalLink size={13} /> course repo
                    </a>
                    <a className="proto-udemy" href="https://www.udemy.com" target="_blank" rel="noopener noreferrer">
                        <img src="https://www.udemy.com/staticx/udemy/images/v7/logo-udemy.svg" alt="Udemy" />
                    </a>
                    <div className="proto-presenter" aria-label="Presenter">
                        <span>Byron Thanopoulos</span>
                        <strong>AI Engineer</strong>
                    </div>
                </div>
            </header>

            <div className="proto-body">
                <nav className="proto-nav" aria-label="Course slides">
                    {slides.map((slide, index) => (
                        <button
                            key={slide.title}
                            type="button"
                            className={`proto-nav__item${index === activeSlideIndex ? ' proto-nav__item--active' : ''}`}
                            onClick={() => { setActiveSlideIndex(index); setActiveStepIndex(0); }}
                            aria-current={index === activeSlideIndex ? 'true' : undefined}
                        >
                            <span className="proto-nav__label">{slide.eyebrow}</span>
                            <span className="proto-nav__sub">
                                {slide.lesson ? `lesson ${slide.level}` : slide.level}
                            </span>
                        </button>
                    ))}
                </nav>

                <main className="proto-content" aria-live="polite">
                    <div className="proto-card">
                        <div className="proto-card__head">
                            <div className="proto-card__icon" aria-hidden="true">
                                <ActiveIcon size={20} strokeWidth={1.8} />
                            </div>
                            <div className="proto-card__head-text">
                                <p className="proto-card__eyebrow">{activeSlide.eyebrow}</p>
                                <h1 className="proto-card__title">{activeSlide.title}</h1>
                            </div>
                            {activeSlide.lesson ? (
                                <a
                                    className="proto-lesson-link"
                                    href={`${COURSE_GITHUB}/tree/main/${activeSlide.lesson}`}
                                    target="_blank"
                                    rel="noopener noreferrer"
                                >
                                    <ExternalLink size={12} />
                                    {activeSlide.lesson}
                                </a>
                            ) : null}
                        </div>

                        {activeSlide.subtitle && <p className="proto-card__subtitle">{activeSlide.subtitle}</p>}
                        {activeSlide.flow && <FlowPills />}
                        {activeSlide.flow && <FlowPills />}

                        <div className="proto-bullets">
                            {activeSlide.bullets.slice(0, activeStepIndex + 1).map((bullet, index) => (
                                <div key={index} className="proto-bullet-entry">
                                    <div className="proto-bullet-row">
                                        <div className="proto-bullet-concept">{bullet.text}</div>
                                        <CodeBlock code={bullet.code} />
                                    </div>
                                    {index < activeStepIndex && (
                                        <div className="proto-bullet-sep" aria-hidden="true">
                                            <ArrowDown size={13} strokeWidth={2} />
                                        </div>
                                    )}
                                </div>
                            ))}
                        </div>

                        {activeStepIndex === totalSteps - 1 && (
                            <footer className="proto-card__takeaway">
                                <span>Teaching point</span>
                                <strong>{activeSlide.takeaway}</strong>
                            </footer>
                        )}

                        <div className="proto-card__controls">
                            <button type="button" onClick={goPrevious} disabled={activeSlideIndex === 0 && activeStepIndex === 0}>
                                <ArrowLeft size={15} /> Previous
                            </button>
                            <span>{activeSlideIndex + 1} / {slides.length} &nbsp;·&nbsp; {activeStepIndex + 1} / {totalSteps}</span>
                            <button type="button" onClick={goNext} disabled={activeSlideIndex === slides.length - 1 && activeStepIndex === totalSteps - 1}>
                                Next <ArrowRight size={15} />
                            </button>
                        </div>
                    </div>
                </main>
            </div>
        </div>
    );
}

