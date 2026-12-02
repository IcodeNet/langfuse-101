import React from "react";
import { ChevronDown, Cpu, ExternalLink, FileText, MessageSquare, RotateCcw } from "lucide-react";
import { FloLogo } from "./FloLogo.jsx";

const QUEUE_DROPDOWN_META = {
  compliance_queue: { dot: "🔴", label: "Compliance" },
  tone_queue: { dot: "🟠", label: "Tone" },
  tool_queue: { dot: "🔵", label: "Tool" },
  support_queue: { dot: "🟢", label: "Support" },
};

export function RunSettingsCard({
  runSettings,
  setRunSettings,
  modelOptions,
  modelStatus,
  promptOptions,
  promptStatus,
  promptLink,
  langfuseConfig,
  loading,
  resetSaving,
  resetMessage,
  onDemoQuestionSelect,
  onStartFresh,
  fallbackPrompt,
  demoQuestions,
  toolQuestions,
}) {
  const selectedPrompt = promptOptions.find((prompt) => prompt.name === runSettings.promptName && prompt.label === runSettings.promptLabel)
    || promptOptions[0]
    || fallbackPrompt;
  const [promptOpen, setPromptOpen] = React.useState(false);
  const [questionOpen, setQuestionOpen] = React.useState(false);
  const [selectedQuestionLabel, setSelectedQuestionLabel] = React.useState("");
  const questionMenuRef = React.useRef(null);
  const selectedPromptKey = `${selectedPrompt.name}:${selectedPrompt.label}`;
  const status = langfuseConfig?.status || "unknown";
  const statusLabel = status === "connected" ? "Connected" : status === "error" ? "Error" : "Not running";
  const sourceLabels = langfuseConfig?.source_labels || {};
  const sources = langfuseConfig?.sources || {};
  const normalizedDemoQuestions = (demoQuestions || []).map((item) => {
    if (typeof item === "string") {
      return { question: item, group: "FAQ", queues: [] };
    }
    return item;
  });
  const normalizedToolQuestions = (toolQuestions || []).map((item) => {
    if (typeof item === "string") {
      return { question: item, group: "Support", queues: ["tool_queue"] };
    }
    return { ...item, group: "Support" };
  });

  const groupedQuestions = {
    "FAQ": normalizedDemoQuestions.filter((question) => question.group === "FAQ"),
    "Support": [
      ...normalizedDemoQuestions.filter((question) => question.group === "Support"),
      ...normalizedToolQuestions,
    ],
    "Delivery optimisation": normalizedDemoQuestions.filter((question) => question.group === "Delivery optimisation"),
  };
  const questionGroupOrder = ["FAQ", "Support", "Delivery optimisation"];

  const sourceBadge = (field) => {
    const sourceKey = sources[field] || "fallback";
    return sourceLabels[sourceKey] || sourceKey;
  };

  React.useEffect(() => {
    const handleClickOutside = (event) => {
      if (questionMenuRef.current && !questionMenuRef.current.contains(event.target)) {
        setQuestionOpen(false);
      }
    };

    document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, []);

  const handlePromptChange = (promptKey) => {
    const prompt = promptOptions.find((item) => `${item.name}:${item.label}` === promptKey) || promptOptions[0];
    setRunSettings((prev) => ({
      ...prev,
      promptName: prompt?.name || prev.promptName,
      promptLabel: prompt?.label || prev.promptLabel,
      promptVersion: prompt?.version || null,
      promptDisplayName: prompt?.display_name || prev.promptDisplayName,
      systemPrompt: prompt?.preview || prev.systemPrompt,
    }));
  };

  return (
    <aside className={`run-settings-card${questionOpen ? " run-settings-card--menu-open" : ""}`}>
      <div className="mb-3 flex items-center gap-3">
        <FloLogo compact />
        <div>
          <div className="text-[11px] font-bold uppercase tracking-[0.18em] text-amber-600">
            Run setup
          </div>
          <h3 className="m-0 text-sm font-semibold text-slate-950">Model & prompt</h3>
        </div>
      </div>

      <div className="run-settings-card__grid">
        <div className="run-settings-card__field run-settings-card__field--model">
          <label className="run-settings-card__label">
            <Cpu size={13} /> Model
          </label>
          <select
            className="run-settings-card__control"
            value={runSettings.model}
            onChange={(event) => setRunSettings((prev) => ({ ...prev, model: event.target.value }))}
            disabled={loading || modelStatus === "loading"}
          >
            {modelOptions.map((model) => (
              <option key={model} value={model}>{model}</option>
            ))}
          </select>
          <p className="run-settings-card__hint">
            {modelStatus === "loading"
              ? "Reading models from OpenAI URL..."
              : modelStatus === "error"
                ? "Using fallback models."
                : "Loaded from configured OpenAI URL."}
          </p>
        </div>

        <div className="run-settings-card__field run-settings-card__field--prompt">
          {promptLink ? (
            <a className="run-settings-card__label run-settings-card__label-link" href={promptLink} target="_blank" rel="noreferrer">
              <FileText size={13} /> Prompt <ExternalLink size={11} />
            </a>
          ) : (
            <label className="run-settings-card__label">
              <FileText size={13} /> Prompt
            </label>
          )}
          <select
            className="run-settings-card__control"
            value={selectedPromptKey}
            onChange={(event) => handlePromptChange(event.target.value)}
            disabled={loading || promptStatus === "loading"}
          >
            {promptOptions.map((prompt) => (
              <option key={`${prompt.name}:${prompt.label}`} value={`${prompt.name}:${prompt.label}`}>
                {prompt.display_name} · {prompt.label}{prompt.version ? ` · v${prompt.version}` : ""}
              </option>
            ))}
          </select>
          <p className="run-settings-card__hint">
            {promptStatus === "loading"
              ? "Seeding prompts in Langfuse..."
              : promptStatus === "error"
                ? "Using local fallback prompt."
                : "Loaded from Langfuse Prompt Management."}
          </p>
        </div>

        <div className="run-settings-card__field run-settings-card__field--question">
          <label className="run-settings-card__label">
            <MessageSquare size={13} /> Demo question
          </label>
          <div className="run-settings-card__question-picker" ref={questionMenuRef}>
            {questionOpen && (
              <button
                type="button"
                className="run-settings-card__question-backdrop"
                onClick={() => setQuestionOpen(false)}
                aria-label="Close question menu"
              />
            )}
            <button
              type="button"
              className="run-settings-card__control run-settings-card__control--demo-question run-settings-card__question-trigger"
              onClick={() => setQuestionOpen((open) => !open)}
              disabled={loading}
              aria-expanded={questionOpen}
              aria-haspopup="listbox"
            >
              <span className="run-settings-card__question-trigger-text">
                {selectedQuestionLabel || "FAQ / Support / Delivery optimisation"}
              </span>
            </button>
            {questionOpen && (
              <div className="run-settings-card__question-menu" role="listbox" aria-label="Demo question options">
                {questionGroupOrder.map((groupName) => {
                  const groupItems = groupedQuestions[groupName] || [];
                  if (!groupItems.length) return null;
                  return (
                    <div key={groupName} className="run-settings-card__question-group">
                      <div className="run-settings-card__question-group-label">{groupName}</div>
                      {groupItems.map((item) => (
                        <button
                          key={item.question}
                          type="button"
                          className="run-settings-card__question-item"
                          onClick={() => {
                            onDemoQuestionSelect(item);
                            setSelectedQuestionLabel(item.question);
                            setQuestionOpen(false);
                          }}
                        >
                          <span className="run-settings-card__question-item-text">{item.question}</span>
                          <span className="run-settings-card__question-item-queues">
                            {item.queues?.map((queueName) => {
                              const queueMeta = QUEUE_DROPDOWN_META[queueName] || { dot: "⚪", label: queueName };
                              return (
                                <span key={queueName} className="run-settings-card__question-item-queue-tag">
                                  {queueMeta.dot} {queueName}
                                </span>
                              );
                            })}
                          </span>
                        </button>
                      ))}
                    </div>
                  );
                })}
              </div>
            )}
          </div>
          <div className="run-settings-card__queue-legend" aria-label="Queue color legend">
            {Object.entries(QUEUE_DROPDOWN_META).map(([queueName, queueMeta]) => (
              <span key={queueName} className="run-settings-card__queue-legend-item">
                <span aria-hidden="true">{queueMeta.dot}</span> {queueName}
              </span>
            ))}
          </div>
        </div>
      </div>

      <div className="run-settings-card__prompt" aria-label="Managed prompt preview">
        <button
          type="button"
          className="run-settings-card__prompt-header"
          onClick={() => setPromptOpen((open) => !open)}
          aria-expanded={promptOpen}
        >
          <span className="run-settings-card__prompt-title">
            <FileText size={14} /> Managed prompt
          </span>
          <span className="run-settings-card__prompt-meta">
            {selectedPrompt.name} · {selectedPrompt.label}{selectedPrompt.version ? ` · version ${selectedPrompt.version}` : ""}
          </span>
          <ChevronDown className={`run-settings-card__prompt-chevron${promptOpen ? " run-settings-card__prompt-chevron--open" : ""}`} size={17} />
        </button>
        {promptOpen ? (
          <div className="run-settings-card__prompt-body">
            <pre className="m-0 whitespace-pre-wrap font-inherit text-sm text-slate-700">{selectedPrompt.preview}</pre>
          </div>
        ) : null}
      </div>

      <div className="run-settings-card__langfuse" aria-label="Current Langfuse configuration">
        <div className="run-settings-card__langfuse-head">
          <span>Current Langfuse config</span>
          <span className={`run-settings-card__status-pill run-settings-card__status-pill--${status}`}>
            {statusLabel}
          </span>
        </div>
        <div className="run-settings-card__langfuse-list">
          <span className="run-settings-card__langfuse-item">
            <small>Org</small>
            <strong>{langfuseConfig?.organization_name || "Unknown"}</strong>
            <em>{sourceBadge("organization_name")}</em>
          </span>
          <span className="run-settings-card__langfuse-item">
            <small>Project</small>
            <strong>{langfuseConfig?.project_name || "Unknown"}</strong>
            <em>{sourceBadge("project_name")}</em>
          </span>
          <span className="run-settings-card__langfuse-item">
            <small>ID</small>
            <strong>{langfuseConfig?.project_id || "Unknown"}</strong>
            <em>{sourceBadge("project_id")}</em>
          </span>
          <span className="run-settings-card__langfuse-item run-settings-card__langfuse-item--wide">
            <small>Host</small>
            <strong>{langfuseConfig?.host || "Unknown"}</strong>
          </span>
        </div>
        <p className="run-settings-card__langfuse-source-note">
          Loaded from: {langfuseConfig?.loaded_from_summary || "fallback value"}
        </p>
        {status === "unknown" && (
          <p className="run-settings-card__langfuse-advice">
            Langfuse does not appear to be running. Start it, then refresh this page.
          </p>
        )}
      </div>

      <div className="mt-3 flex justify-between gap-2">
        <button
          type="button"
          className="run-settings-card__fresh"
          onClick={onStartFresh}
          disabled={loading || resetSaving}
        >
          <RotateCcw size={14} />
          {resetSaving ? "Resetting..." : "Start fresh"}
        </button>
        <button
          type="button"
          className="run-settings-card__reset"
          onClick={() => setRunSettings((prev) => ({
            ...prev,
            promptName: fallbackPrompt.name,
            promptLabel: fallbackPrompt.label,
            promptVersion: null,
            promptDisplayName: fallbackPrompt.display_name,
            systemPrompt: fallbackPrompt.preview,
          }))}
          disabled={loading}
          title="Reset prompt"
        >
          <RotateCcw size={14} />
        </button>
      </div>
      {resetMessage && (
        <p className="run-settings-card__status">
          {resetMessage}
        </p>
      )}
    </aside>
  );
}
