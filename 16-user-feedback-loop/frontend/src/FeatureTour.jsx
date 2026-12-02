import {
    CheckCircle2,
    MessageSquare,
    ThumbsUp,
    Database,
    Building,
    FlaskConical,
    Gavel,
    ShieldCheck,
    Wrench,
    FileText,
    ChevronRight,
    CircleDot,
    Network,
    RotateCcw,
} from 'lucide-react';

const STEPS = [
    { id: 1, title: 'Trace Generated (Observability)', icon: MessageSquare, rung: 1 },
    { id: 'tools', title: 'Mock Tool Call (Evaluation Context)', icon: Wrench, rung: 'tools' },
    { id: 2, title: 'Explicit Feedback (Human Evaluator Signal)', icon: ThumbsUp, rung: 2 },
    { id: 'annotation', title: 'Score Configs (Human Evaluation)', icon: CheckCircle2, rung: 'annotation' },
    { id: 3, title: 'Business Outcome (Implicit Evaluator Signal)', icon: Building, rung: 3 },
    { id: 4, title: 'Dataset Curation (Evaluation Test Set)', icon: Database, rung: 4 },
    { id: 5, title: 'Live LLM Judge (Evaluator)', icon: Gavel, rung: 5 },
    { id: 6, title: 'Experiments (Offline Evaluators)', icon: FlaskConical, rung: 6 },
    { id: 7, title: 'CI/CD Gate (Release Thresholds)', icon: ShieldCheck, rung: 7 }
];

const stepPosition = (id) => STEPS.findIndex((step) => step.id === id);

export function FeatureTour({ activeStep, completedSteps = [], onStepSelect, showReadme = false, showConcepts = false, showFeedbackLoop = false, onReadmeToggle, onConceptsToggle, onFeedbackLoopToggle, onLiveLadderSelect }) {
    const isLive = !showReadme && !showConcepts && !showFeedbackLoop;
    const isSequenceActive = activeStep === 'sequence';

    return (
        <div className="relative h-full rounded-2xl border border-slate-200 bg-white/95 p-5 shadow-sm shadow-slate-200/70 backdrop-blur sticky top-6">
            <div className="mb-6 border-b border-slate-100 pb-5">
                <div className="mb-2 flex flex-wrap items-center gap-2">
                    <button
                        type="button"
                        className={`inline-flex items-center gap-2 rounded-full px-3 py-1 text-[11px] font-semibold uppercase tracking-[0.18em] transition ${isLive ? 'border border-transparent bg-slate-100 text-slate-500' : 'border border-slate-200 bg-white text-slate-500 hover:border-slate-300 hover:bg-slate-50 hover:text-slate-800'}`}
                        onClick={onLiveLadderSelect}
                    >
                        <CircleDot size={12} /> Live ladder
                    </button>
                    <button
                        type="button"
                        className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-[11px] font-semibold uppercase tracking-[0.14em] transition ${showReadme ? 'border-blue-200 bg-blue-50 text-blue-700' : 'border-slate-200 bg-white text-slate-500 hover:border-slate-300 hover:bg-slate-50 hover:text-slate-800'}`}
                        onClick={onReadmeToggle}
                    >
                        <FileText size={12} /> {showReadme ? 'Hide README' : 'README'}
                    </button>
                    <button
                        type="button"
                        className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-[11px] font-semibold uppercase tracking-[0.14em] transition ${showConcepts ? 'border-emerald-200 bg-emerald-50 text-emerald-700' : 'border-slate-200 bg-white text-slate-500 hover:border-slate-300 hover:bg-slate-50 hover:text-slate-800'}`}
                        onClick={onConceptsToggle}
                    >
                        <Network size={12} /> {showConcepts ? 'Hide concepts' : 'Concepts'}
                    </button>
                    <button
                        type="button"
                        className={`feature-tour__feedback-loop-toggle${showFeedbackLoop ? ' feature-tour__feedback-loop-toggle--active' : ''} inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-[11px] font-semibold uppercase tracking-[0.14em] transition ${showFeedbackLoop ? 'border-amber-200 bg-amber-50 text-amber-700' : 'border-slate-200 bg-white text-slate-500 hover:border-slate-300 hover:bg-slate-50 hover:text-slate-800'}`}
                        onClick={onFeedbackLoopToggle}
                    >
                        <RotateCcw size={12} /> {showFeedbackLoop ? 'Hide loop' : 'Feedback Loop'}
                    </button>
                </div>
                <h3 className="m-0 mb-2 text-xl font-semibold tracking-tight text-slate-950">Feedback flow</h3>
                <p className="m-0 text-sm leading-relaxed text-slate-500">Start with the full sequence on the right, then select any step to inspect its matching card.</p>
            </div>

            <div className="flex flex-col">
                <button
                    type="button"
                    className={`group relative mb-5 flex w-full cursor-pointer items-start rounded-2xl border p-3 text-left transition-all duration-300 ${isSequenceActive ? 'border-amber-200 bg-amber-50/80 shadow-[inset_0_0_0_1px_rgba(217,119,6,0.14)]' : 'border-slate-200 bg-slate-50/70 hover:border-slate-300 hover:bg-white'}`}
                    onClick={() => onStepSelect('sequence')}
                >
                    <div className={`mr-3 flex h-9 w-9 shrink-0 items-center justify-center rounded-full border-2 transition-all duration-300 ${isSequenceActive ? 'scale-110 border-amber-500 bg-amber-500 text-white shadow-[0_0_0_6px_rgba(217,119,6,0.10)]' : 'border-blue-100 bg-white text-blue-600 group-hover:border-blue-200'}`}>
                        <RotateCcw size={18} />
                    </div>
                    <div className="min-w-0 flex-1 pt-0.5">
                        <span className="block text-[11px] font-bold uppercase tracking-[0.16em] text-slate-400">Start here</span>
                        <span className={`block leading-tight font-semibold ${isSequenceActive ? 'text-amber-700' : 'text-slate-800'}`}>Full feedback sequence</span>
                        {isSequenceActive && (
                            <span className="-ml-2 mt-2 inline-flex items-center gap-0.5 whitespace-nowrap rounded-full bg-white px-2.5 py-1 text-[11px] font-semibold text-amber-700 shadow-sm ring-1 ring-amber-100">
                                Runbook open on the right <ChevronRight size={14} />
                            </span>
                        )}
                    </div>
                </button>
                {STEPS.map((step, index) => {
                    const isActive = activeStep === step.id;
                    const isComplete = completedSteps.includes(step.id) || stepPosition(step.id) < stepPosition(activeStep);
                    const Icon = step.icon;

                    return (
                        <div
                            key={step.id}
                            className={`group relative flex cursor-pointer rounded-2xl pb-9 transition-all duration-300 ${isActive ? 'bg-amber-50/70 pl-2 shadow-[inset_0_0_0_1px_rgba(217,119,6,0.14)]' : ''} ${!isActive && !isComplete ? 'opacity-70 hover:opacity-100' : ''} ${index === STEPS.length - 1 ? 'pb-0' : ''}`}
                            onClick={() => onStepSelect(step.id)}
                        >
                            {isActive && (
                                <>
                                    <div className="absolute left-full top-5 -z-10 hidden h-1 w-12 rounded-full bg-gradient-to-r from-amber-500 via-amber-300 to-transparent md:block" />
                                    <div className="absolute -right-2 top-3 -z-10 hidden h-5 w-5 rounded-full border-4 border-white bg-amber-500 shadow-lg shadow-amber-500/30 md:block" />
                                </>
                            )}
                            <div className="relative z-10 mr-4 flex flex-col items-center">
                                <div className={`z-10 flex h-9 w-9 items-center justify-center rounded-full border-2 transition-all duration-300 ${isActive ? 'scale-110 border-amber-500 bg-amber-500 text-white shadow-[0_0_0_6px_rgba(217,119,6,0.10)]' : isComplete ? 'border-emerald-600 bg-emerald-600 text-white' : 'border-slate-200 bg-slate-50 text-slate-500 group-hover:border-slate-300 group-hover:bg-white'}`}>
                                    <Icon size={18} />
                                </div>
                                {index < STEPS.length - 1 && <div className={`absolute top-9 -bottom-4 left-1/2 z-0 w-[2px] -translate-x-1/2 transition-colors duration-500 ${isComplete ? 'bg-emerald-500' : 'bg-slate-200'}`} />}
                            </div>
                            <div className="relative z-10 flex-1 pt-1">
                                <div className={`mb-1 flex flex-col items-start gap-1 font-semibold transition-colors ${isActive ? 'text-amber-700' : isComplete ? 'text-emerald-700' : 'text-slate-800'}`}>
                                    <span className="text-[11px] font-bold uppercase tracking-[0.16em] text-slate-400">{step.id === 'tools' ? 'Tool' : typeof step.id === 'number' ? `Rung ${step.id}` : 'Human'}</span>
                                    <span className="leading-tight">{step.title}</span>
                                </div>
                                {isActive && (
                                    <div className="-ml-2 mt-3 inline-flex items-center gap-0.5 whitespace-nowrap rounded-full bg-white px-2.5 py-1 text-[11px] font-semibold text-amber-700 shadow-sm ring-1 ring-amber-100">
                                        Details open on the right <ChevronRight size={14} />
                                    </div>
                                )}
                            </div>
                        </div>
                    );
                })}
            </div>
        </div>
    );
}