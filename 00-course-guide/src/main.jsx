import React, { useEffect, useMemo, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import { flexRender, getCoreRowModel, useReactTable } from "@tanstack/react-table";
import { Background, Controls, Handle, Position, ReactFlow, useNodesState } from "@xyflow/react";
import ReactMarkdown from "react-markdown";
import { Prism as SyntaxHighlighter } from "react-syntax-highlighter";
import { oneDark } from "react-syntax-highlighter/dist/esm/styles/prism";
import remarkGfm from "remark-gfm";
import {
  Bot,
  Boxes,
  BrainCircuit,
  ChevronRight,
  CheckCircle2,
  CircleDot,
  Clipboard,
  ClipboardCheck,
  CloudCog,
  Database,
  ExternalLink,
  FlaskConical,
  GitBranch,
  Gavel,
  MonitorCog,
  Network,
  Play,
  RefreshCw,
  Route,
  ShieldCheck,
  Sparkles,
  Lightbulb,
  Square,
  TerminalSquare,
  ThumbsUp,
  Wrench,
} from "lucide-react";
import "@xyflow/react/dist/style.css";
import "./tokens.css";
import "./resizeObserverGuard.js";
import "./styles.css";
import { lessons, personaProfiles, scenarioIndex } from "../../course-guide-shared/src/courseData.js";
import { getSelectedLesson, getSelectedPersona, getVisibleLessons } from "../../course-guide-shared/src/courseGuideUtils.js";
import { REPO_FILE_BASE_URL, getLessonDocPath, getLessonDocUrl, resolveRepoAssetLink, resolveRepoMarkdownLink } from "../../course-guide-shared/src/linkResolver.js";
import { readmeContentByLessonId } from "./readmeContent.js";
import approvedResponsesJsonl from "../../docs/evaluation/datasets/northwind-agent-approved-responses.jsonl?raw";
import complianceCalibrationJsonl from "../../docs/evaluation/datasets/northwind-compliance-judge-calibration.jsonl?raw";
import toneCalibrationJsonl from "../../docs/evaluation/datasets/northwind-tone-judge-calibration.jsonl?raw";

const icons = {
  Bot,
  Boxes,
  BrainCircuit,
  CheckCircle2,
  CircleDot,
  Clipboard,
  ClipboardCheck,
  CloudCog,
  Database,
  FlaskConical,
  GitBranch,
  Gavel,
  MonitorCog,
  Network,
  Route,
  ShieldCheck,
  Sparkles,
  TerminalSquare,
  ThumbsUp,
  Wrench,
};

const nodeTypes = {
  concept: ConceptNode,
};

const MIN_COLUMN_WIDTHS = {
  rail: 320,
  lesson: 384,
  concept: 720,
};

const WORKSHOP_DATASETS = [
  {
    id: "northwind-agent-approved-responses",
    label: "Agent approved responses",
    path: "docs/evaluation/datasets/northwind-agent-approved-responses.jsonl",
    description: "Approved answers for the agent to match during Lesson 16 validation.",
    raw: approvedResponsesJsonl,
  },
  {
    id: "northwind-compliance-judge-calibration",
    label: "Compliance judge calibration",
    path: "docs/evaluation/datasets/northwind-compliance-judge-calibration.jsonl",
    description: "Reviewer-labelled compliance examples for calibrating the judge.",
    raw: complianceCalibrationJsonl,
  },
  {
    id: "northwind-tone-judge-calibration",
    label: "Tone judge calibration",
    path: "docs/evaluation/datasets/northwind-tone-judge-calibration.jsonl",
    description: "Reviewer-labelled tone examples for calibrating the judge.",
    raw: toneCalibrationJsonl,
  },
];

function getDisplayedConceptNote(lesson) {
  return lesson.conceptNote || null;
}

function parseJsonl(raw) {
  return raw
    .split("\n")
    .map((line) => line.trim())
    .filter(Boolean)
    .map((line) => JSON.parse(line));
}

function renderDatasetCell(value) {
  if (value == null) return "";
  if (typeof value === "string") return value;
  return JSON.stringify(value, null, 2);
}

function DatasetCell({ value }) {
  const renderedValue = renderDatasetCell(value);
  if (!value || typeof value === "string") {
    return <p className="dataset-text-cell">{renderedValue}</p>;
  }

  return (
    <pre className="dataset-json-block" aria-label="Formatted JSON value">
      {renderedValue.split("\n").map((line, index) => (
        <span key={`${index}-${line}`} className="dataset-json-line">
          <span className="dataset-json-line__number">{index + 1}</span>
          <code>{line || " "}</code>
        </span>
      ))}
    </pre>
  );
}

function getLessonIcon(lesson) {
  if (lesson.icon && icons[lesson.icon]) return icons[lesson.icon];
  if (lesson.id === "guide" || lesson.id === "prep") return Route;
  if (lesson.id === "platform") return MonitorCog;
  if (lesson.id === "local") return CloudCog;
  if (lesson.id === "16") return ThumbsUp;
  if (lesson.id === "99") return Database;
  if (lesson.phase.includes("Prompt")) return ClipboardCheck;
  if (lesson.phase.includes("Agent")) return Network;
  if (lesson.phase.includes("Quality")) return Gavel;
  return CircleDot;
}

function getConceptIcon(concept) {
  if (concept.icon && icons[concept.icon]) return concept.icon;
  const text = `${concept.type} ${concept.label}`.toLowerCase();
  if (concept.kind === "next") return "Route";
  if (text.includes("app") || text.includes("learner") || text.includes("user")) return "Bot";
  if (text.includes("environment") || text.includes("platform")) return "MonitorCog";
  if (text.includes("runtime") || text.includes("model")) return "CloudCog";
  if (text.includes("prompt") || text.includes("rubric")) return "ClipboardCheck";
  if (text.includes("tool") || text.includes("function")) return "Wrench";
  if (text.includes("dataset") || text.includes("project")) return "Database";
  if (text.includes("score") || text.includes("judge")) return "Gavel";
  if (text.includes("guardrail") || text.includes("safety")) return "ShieldCheck";
  if (text.includes("experiment") || text.includes("eval")) return "FlaskConical";
  if (text.includes("trace") || text.includes("session")) return "Network";
  if (text.includes("ci") || text.includes("gate") || text.includes("threshold")) return "CheckCircle2";
  return "CircleDot";
}

function ConceptNode({ data }) {
  const Icon = icons[data.icon] || CircleDot;

  return (
    <div className={`concept-node concept-node--${data.kind || "core"}`} title={data.kind === "next" ? "Go to the next lesson" : undefined}>
      <Handle type="target" position={Position.Left} />
      <div className="concept-node__header">
        <Icon size={15} />
        <p>{data.type}</p>
      </div>
      <strong>{data.label}</strong>
      <span>{data.description}</span>
      {data.simpleEnglish ? (
        <>
          <div className="concept-node__divider" aria-hidden="true" />
          <div className="concept-node__simple">
            <Lightbulb size={13} aria-hidden="true" />
            <span>{data.simpleEnglish}</span>
          </div>
        </>
      ) : null}
      <Handle type="source" position={Position.Right} />
    </div>
  );
}

function simplifyConceptDescription(description) {
  if (!description) return "";

  const replacements = [
    [/telemetry/gi, "tracking data"],
    [/deterministic/gi, "predictable"],
    [/instrumentation/gi, "tracking setup"],
    [/observability/gi, "visibility"],
    [/generation/gi, "model answer"],
    [/evaluation/gi, "quality check"],
  ];

  let text = description.replace(/\([^)]*\)/g, "").trim();
  for (const [pattern, replacement] of replacements) {
    text = text.replace(pattern, replacement);
  }

  const firstSentence = text.split(".")[0]?.trim() || text;
  return firstSentence.length > 120
    ? `${firstSentence.slice(0, 117).trimEnd()}...`
    : firstSentence;
}

function getSimpleEnglish(concept) {
  if (concept.simpleEnglish) return concept.simpleEnglish;
  if (concept.kind === "next") return `After this, you move to ${concept.label}.`;

  const simplified = simplifyConceptDescription(concept.description || "");
  if (!simplified) return "";

  return simplified.charAt(0).toUpperCase() + simplified.slice(1);
}

function FloLogo() {
  return (
    <div className="flo-logo" aria-label="Flo course guide">
      <div className="flo-logo__mark">
        <Bot size={24} />
      </div>
      <div className="flo-logo__wordmark">
        <span>Flo</span>
        <small>Course guide assistant</small>
      </div>
    </div>
  );
}

function buildFlow(selectedLesson) {
  const nodes = selectedLesson.concepts.map((concept, index) => ({
    id: concept.id,
    type: "concept",
    draggable: true,
    position: concept.position || { x: index * 255, y: index % 2 === 0 ? 80 : 230 },
    data: {
      ...concept,
      icon: getConceptIcon(concept),
      simpleEnglish: getSimpleEnglish(concept),
    },
  }));

  const edges = selectedLesson.concepts.slice(1).map((concept, index) => ({
    id: `${selectedLesson.concepts[index].id}-${concept.id}`,
    source: selectedLesson.concepts[index].id,
    target: concept.id,
    label: concept.linkLabel,
    animated: concept.kind === "next",
    style: { stroke: concept.kind === "next" ? "#dc2626" : "#64748b", strokeWidth: concept.kind === "next" ? 3 : 2 },
    labelStyle: { fill: "#334155", fontWeight: 700 },
  }));

  return { nodes, edges };
}

function CopyableCodeBlock({ children, language }) {
  const code = String(children).replace(/\n$/, "");
  const [copied, setCopied] = useState(false);

  const copyCode = async () => {
    await navigator.clipboard.writeText(code);
    setCopied(true);
    window.setTimeout(() => setCopied(false), 1400);
  };

  return (
    <div className="code-block">
      <button type="button" className="code-block__copy" onClick={copyCode} aria-label="Copy code block">
        <Clipboard size={14} />
        {copied ? "Copied" : "Copy"}
      </button>
      <SyntaxHighlighter
        language={language || "text"}
        style={oneDark}
        customStyle={{ margin: 0, padding: "2.35rem 0.85rem 0.85rem", background: "#0f172a" }}
        codeTagProps={{ style: { fontFamily: "IBM Plex Mono, monospace" } }}
      >
        {code}
      </SyntaxHighlighter>
    </div>
  );
}

function MarkdownPreview({ content, docPath, href, title }) {
  return (
    <article className="readme-preview" aria-label={`${title} README preview`}>
      <div className="readme-preview__bar">
        <span>Current README</span>
        <a href={href} target="_blank" rel="noreferrer">Open on GitHub</a>
      </div>
      <div className="readme-preview__body">
        <ReactMarkdown
          remarkPlugins={[remarkGfm]}
          components={{
            a: ({ href: linkHref, children }) => <a href={resolveRepoMarkdownLink(docPath, linkHref)} target="_blank" rel="noreferrer">{children}</a>,
            img: ({ src, alt }) => <img src={resolveRepoAssetLink(docPath, src)} alt={alt || ""} loading="lazy" />,
            code: ({ children, className }) => {
              const language = className?.replace("language-", "");
              if (language) return <CopyableCodeBlock language={language}>{children}</CopyableCodeBlock>;
              return <code>{children}</code>;
            },
            pre: ({ children }) => <>{children}</>,
            table: ({ children }) => <div className="readme-preview__table-wrap"><table>{children}</table></div>,
          }}
        >
          {content}
        </ReactMarkdown>
      </div>
    </article>
  );
}

function ScenarioIndex({ scenarios, lessonsById, onSelectLesson, onSelectFirstExample }) {
  return (
    <article className="scenario-index" aria-label="Scenario to lesson map">
      <div className="scenario-index__bar">
        <span>Find by scenario</span>
        <strong>Start from what you see in Langfuse</strong>
      </div>
      <div className="scenario-index__body">
        {scenarios.map((group) => (
          <section key={group.group} className="scenario-index__group">
            <h3>{group.group}</h3>
            <div className="scenario-index__items">
              {group.items.map((item) => {
                const lesson = lessonsById.get(item.lessonId);
                return (
                  <button key={`${group.group}-${item.scenario}`} type="button" className="scenario-card" onClick={() => lesson && onSelectLesson(lesson.id)}>
                    <span>{item.signal}</span>
                    <strong>{item.scenario}</strong>
                    <p>{item.why}</p>
                    {lesson?.navTags?.length ? (
                      <div className="scenario-card__tags" aria-label="Scenario lesson tags">
                        {lesson.navTags.map((tag) => (
                          <span
                            key={`${lesson.id}-${tag}`}
                            className="scenario-card__tag"
                            onClick={(event) => {
                              event.stopPropagation();
                              onSelectFirstExample(lesson.id);
                            }}
                            role="button"
                            tabIndex={0}
                            onKeyDown={(event) => {
                              if (event.key === "Enter" || event.key === " ") {
                                event.preventDefault();
                                event.stopPropagation();
                                onSelectFirstExample(lesson.id);
                              }
                            }}
                            aria-label={`Open ${lesson.title} first example from ${tag}`}
                            title={`Open first example for ${lesson.title}`}
                          >
                            {tag}
                          </span>
                        ))}
                      </div>
                    ) : null}
                    <em>{lesson ? lesson.title : item.lessonId}</em>
                  </button>
                );
              })}
            </div>
          </section>
        ))}
      </div>
    </article>
  );
}

function PersonaPreview({ persona }) {
  return (
    <article className="persona-preview" aria-label={`${persona.label} guide`}>
      <div className="persona-preview__bar">
        <span>{persona.label}</span>
        <strong>Role guide</strong>
      </div>
      <div className="persona-preview__body">
        <section className="persona-preview__section">
          <h3>How to read this course</h3>
          <p>{persona.description}</p>
        </section>

        <section className="persona-preview__section">
          <h3>{persona.conceptTitle || "Concepts you will learn"}</h3>
          <ol>
            {(persona.concepts || []).map((concept) => (
              <li key={concept.title}>
                <strong>{concept.title}</strong>
                <p>{concept.description}</p>
              </li>
            ))}
          </ol>
        </section>

        {persona.concerns?.length ? (
          <section className="persona-preview__section">
            <h3>{persona.concernTitle || "Cross-cutting concerns"}</h3>
            <ul>
              {persona.concerns.map((concern) => <li key={concern}>{concern}</li>)}
            </ul>
          </section>
        ) : null}

        <section className="persona-preview__section persona-preview__section--docs">
          <h3>{persona.readingTitle}</h3>
          <ul>
            {persona.docs.map((doc) => (
              <li key={doc.path}>
                <a href={encodeURI(`${REPO_FILE_BASE_URL}/${doc.path}`)} target="_blank" rel="noreferrer">{doc.title}</a>
                <p>{doc.description}</p>
              </li>
            ))}
          </ul>
        </section>
      </div>
    </article>
  );
}

function WorkshopDatasetPreview() {
  const datasets = useMemo(
    () => WORKSHOP_DATASETS.map((dataset) => ({ ...dataset, rows: parseJsonl(dataset.raw) })),
    [],
  );
  const [selectedDatasetId, setSelectedDatasetId] = useState(datasets[0].id);
  const selectedDataset = datasets.find((dataset) => dataset.id === selectedDatasetId) || datasets[0];
  const columns = useMemo(
    () => [
      {
        id: "row_number",
        header: "#",
        cell: ({ row }) => String(row.index + 1).padStart(2, "0"),
      },
      {
        header: "Seed ID",
        accessorKey: "seed_id",
      },
      {
        header: "Input",
        accessorKey: "input",
        cell: ({ getValue }) => <DatasetCell value={getValue()} />,
      },
      {
        header: "Expected Output",
        accessorKey: "expected_output",
        cell: ({ getValue }) => <DatasetCell value={getValue()} />,
      },
      {
        header: "Metadata",
        accessorKey: "metadata",
        cell: ({ getValue }) => <DatasetCell value={getValue()} />,
      },
    ],
    [],
  );
  const table = useReactTable({
    data: selectedDataset.rows,
    columns,
    getCoreRowModel: getCoreRowModel(),
  });

  return (
    <article className="dataset-preview" aria-label="Workshop datasets">
      <div className="dataset-preview__bar">
        <div>
          <span>Workshop datasets</span>
          <strong>{selectedDataset.rows.length} JSONL rows</strong>
        </div>
        <label htmlFor="dataset-select">
          <span>Dataset</span>
          <select id="dataset-select" value={selectedDatasetId} onChange={(event) => setSelectedDatasetId(event.target.value)}>
            {datasets.map((dataset) => (
              <option key={dataset.id} value={dataset.id}>{dataset.label}</option>
            ))}
          </select>
        </label>
      </div>
      <div className="dataset-preview__summary">
        <p>{selectedDataset.description}</p>
        <a href={encodeURI(`${REPO_FILE_BASE_URL}/${selectedDataset.path}`)} target="_blank" rel="noreferrer">Open JSONL source</a>
      </div>
      <div className="dataset-preview__table-wrap">
        <table>
          <thead>
            {table.getHeaderGroups().map((headerGroup) => (
              <tr key={headerGroup.id}>
                {headerGroup.headers.map((header) => (
                  <th key={header.id}>{header.isPlaceholder ? null : flexRender(header.column.columnDef.header, header.getContext())}</th>
                ))}
              </tr>
            ))}
          </thead>
          <tbody>
            {table.getRowModel().rows.map((row) => (
              <tr key={row.id}>
                {row.getVisibleCells().map((cell) => (
                  <td key={cell.id}>{flexRender(cell.column.columnDef.cell, cell.getContext())}</td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </article>
  );
}

function getTauriInvoke() {
  if (typeof window === "undefined") return null;
  return window.__TAURI__?.core?.invoke || window.__TAURI__?.invoke || null;
}

function DesktopLauncher() {
  const [invoke, setInvoke] = useState(null);
  const [services, setServices] = useState([]);
  const [busyServiceId, setBusyServiceId] = useState(null);
  const [message, setMessage] = useState("");

  const refreshServices = async (tauriInvoke = invoke) => {
    if (!tauriInvoke) return;
    const nextServices = await tauriInvoke("list_desktop_services");
    setServices(nextServices);
  };

  useEffect(() => {
    const tauriInvoke = getTauriInvoke();
    if (!tauriInvoke) return;
    setInvoke(() => tauriInvoke);
    refreshServices(tauriInvoke).catch((error) => setMessage(error.message || String(error)));
  }, []);

  if (!invoke) return null;

  const runServiceAction = async (service, action) => {
    setBusyServiceId(service.id);
    setMessage("");
    try {
      await invoke(action, { serviceId: service.id });
      await refreshServices();
    } catch (error) {
      setMessage(error.message || String(error));
    } finally {
      setBusyServiceId(null);
    }
  };

  return (
    <section className="desktop-launcher" aria-label="Desktop service launcher">
      <div className="desktop-launcher__heading">
        <span>Desktop launcher</span>
        <button type="button" onClick={() => refreshServices().catch((error) => setMessage(error.message || String(error)))} aria-label="Refresh desktop services">
          <RefreshCw size={14} />
        </button>
      </div>
      <div className="desktop-launcher__services">
        {services.map((service) => {
          const isBusy = busyServiceId === service.id;
          const canStop = service.running && service.managed;
          const canStart = !service.running;
          return (
            <article key={service.id} className="desktop-service">
              <div>
                <strong>{service.label}</strong>
                <p>{service.description}</p>
              </div>
              <div className="desktop-service__actions">
                <a href={service.url} target="_blank" rel="noreferrer" aria-label={`Open ${service.label}`}>
                  <ExternalLink size={14} />
                </a>
                <span className={service.running ? "desktop-service__status desktop-service__status--running" : "desktop-service__status"}>{service.running ? "On" : "Off"}</span>
                {canStop ? (
                  <button type="button" onClick={() => runServiceAction(service, "stop_desktop_service")} disabled={isBusy} aria-label={`Stop ${service.label}`}>
                    <Square size={13} />
                  </button>
                ) : (
                  <button type="button" onClick={() => runServiceAction(service, "start_desktop_service")} disabled={isBusy || !canStart} aria-label={`Start ${service.label}`}>
                    <Play size={13} />
                  </button>
                )}
              </div>
            </article>
          );
        })}
      </div>
      {message ? <p className="desktop-launcher__message">{message}</p> : null}
    </section>
  );
}

function App() {
  const shellRef = useRef(null);
  const railRef = useRef(null);
  const lessonPanelRef = useRef(null);
  const conceptPanelRef = useRef(null);
  const lessonButtonRefs = useRef({});
  const [selectedId, setSelectedId] = useState(lessons[0].id);
  const [selectedPersonaId, setSelectedPersonaId] = useState("pm_sl");
  const [focusMode, setFocusMode] = useState(false);
  const [rightPanelTab, setRightPanelTab] = useState("map");
  const [focusFirstExampleOnSelect, setFocusFirstExampleOnSelect] = useState(false);
  const [railCollapsed, setRailCollapsed] = useState(false);
  const [lessonCollapsed, setLessonCollapsed] = useState(false);
  const [columnLayout, setColumnLayout] = useState(null);
  const [columnMinimums, setColumnMinimums] = useState(null);
  const selectedPersona = getSelectedPersona(personaProfiles, selectedPersonaId);
  const visibleLessons = useMemo(() => getVisibleLessons(lessons, selectedPersona, focusMode), [focusMode, selectedPersona]);
  const lessonsById = useMemo(() => new Map(lessons.map((lesson) => [lesson.id, lesson])), []);

  const selectedLesson = getSelectedLesson(visibleLessons, selectedId, lessons);
  const displayedConceptNote = getDisplayedConceptNote(selectedLesson);
  const workshopDatasetsAvailable = selectedLesson.id === "workshop-scorer";
  const selectedIndex = visibleLessons.findIndex((lesson) => lesson.id === selectedLesson.id);
  const lessonDocPath = getLessonDocPath(selectedLesson);
  const lessonHref = getLessonDocUrl(selectedLesson);
  const readmeContent = readmeContentByLessonId[selectedLesson.id] || "# README not available\n\nOpen the lesson README on GitHub.";
  const flow = useMemo(() => buildFlow(selectedLesson), [selectedLesson]);
  const [nodes, setNodes, onNodesChange] = useNodesState(flow.nodes);
  const edges = flow.edges;
  const allLessonIndex = lessons.findIndex((lesson) => lesson.id === selectedLesson.id);
  const nextLesson = visibleLessons[Math.min(visibleLessons.length - 1, selectedIndex + 1)];
  const previousLesson = visibleLessons[Math.max(0, selectedIndex - 1)];
  const selectedLessonCode = (() => {
    const prefix = selectedLesson.title.split(" · ")[0] || "";
    const numericPrefix = prefix.match(/^\d+/)?.[0];
    return numericPrefix || prefix || selectedLesson.id;
  })();

  useEffect(() => {
    if (!visibleLessons.some((lesson) => lesson.id === selectedId) && visibleLessons.length > 0) {
      setSelectedId(visibleLessons[0].id);
    }
  }, [selectedId, visibleLessons]);

  useEffect(() => {
    setNodes(flow.nodes);
  }, [flow.nodes, setNodes]);

  useEffect(() => {
    if (!workshopDatasetsAvailable && rightPanelTab === "datasets") {
      setRightPanelTab("map");
    }
  }, [rightPanelTab, workshopDatasetsAvailable]);

  useEffect(() => {
    if (!focusFirstExampleOnSelect) return;
    const timer = window.setTimeout(() => {
      const target = document.querySelector("[data-first-example='true']");
      if (target) {
        target.scrollIntoView({ behavior: "smooth", block: "center" });
      }
      setFocusFirstExampleOnSelect(false);
    }, 80);

    return () => window.clearTimeout(timer);
  }, [focusFirstExampleOnSelect, selectedLesson.id]);

  const goToNextLesson = () => {
    if (selectedIndex < visibleLessons.length - 1) {
      setSelectedId(nextLesson.id);
    }
  };

  const goToNextLessonFromFullList = () => {
    if (allLessonIndex >= 0 && allLessonIndex < lessons.length - 1) {
      setFocusMode(false);
      setSelectedId(lessons[allLessonIndex + 1].id);
    }
  };

  const handleLessonJump = (event) => {
    const lessonId = event.target.value;
    if (!lessonId) return;

    if (focusMode && !visibleLessons.some((lesson) => lesson.id === lessonId)) {
      setFocusMode(false);
    }

    setSelectedId(lessonId);
  };

  const handleNodeClick = (_event, node) => {
    if (node.data.kind === "next") {
      if (focusMode) {
        goToNextLessonFromFullList();
        return;
      }
      goToNextLesson();
    }
  };

  const focusSelectedLessonInNav = () => {
    const button = lessonButtonRefs.current[selectedLesson.id];
    if (!button) return;
    button.scrollIntoView({ behavior: "smooth", block: "nearest" });
    button.focus();
  };

  const handleCollapsedLessonBadgeClick = () => {
    setRailCollapsed(false);
    window.requestAnimationFrame(() => {
      window.requestAnimationFrame(() => {
        focusSelectedLessonInNav();
      });
    });
  };

  const getMeasuredColumns = () => ({
    rail: railRef.current?.getBoundingClientRect().width || 320,
    lesson: lessonPanelRef.current?.getBoundingClientRect().width || 384,
    concept: conceptPanelRef.current?.getBoundingClientRect().width || 720,
  });

  const getColumnMinimums = () => {
    const measured = getMeasuredColumns();
    return {
      rail: Math.max(MIN_COLUMN_WIDTHS.rail, measured.rail),
      lesson: Math.max(MIN_COLUMN_WIDTHS.lesson, measured.lesson),
      concept: Math.max(MIN_COLUMN_WIDTHS.concept, measured.concept),
    };
  };

  const startColumnResize = (boundary, event) => {
    if (window.innerWidth <= 1180) return;
    if (lessonCollapsed && boundary === "lesson") return;
    event.preventDefault();
    const startX = event.clientX;
    const startColumns = columnLayout || getMeasuredColumns();
    const minimums = columnMinimums || getColumnMinimums();
    if (!columnMinimums) setColumnMinimums(minimums);

    const onPointerMove = (moveEvent) => {
      const delta = moveEvent.clientX - startX;
      setColumnLayout(() => {
        if (boundary === "rail") {
          return {
            ...startColumns,
            rail: Math.max(minimums.rail, startColumns.rail + delta),
            lesson: Math.max(minimums.lesson, startColumns.lesson - delta),
          };
        }

        return {
          ...startColumns,
          lesson: Math.max(minimums.lesson, startColumns.lesson + delta),
          concept: Math.max(minimums.concept, startColumns.concept - delta),
        };
      });
    };

    const stopResize = () => {
      window.removeEventListener("pointermove", onPointerMove);
      window.removeEventListener("pointerup", stopResize);
    };

    window.addEventListener("pointermove", onPointerMove);
    window.addEventListener("pointerup", stopResize);
  };

  const shellStyle = {
    "--rail-track": railCollapsed ? "4.5rem" : columnLayout ? `${columnLayout.rail}px` : undefined,
    "--lesson-track": lessonCollapsed ? "4.5rem" : columnLayout ? `${columnLayout.lesson}px` : undefined,
    "--concept-track": columnLayout ? `minmax(${columnLayout.concept}px, 1fr)` : undefined,
  };

  return (
    <main ref={shellRef} className={`app-shell${railCollapsed ? " app-shell--rail-collapsed" : ""}${lessonCollapsed ? " app-shell--lesson-collapsed" : ""}`} style={shellStyle}>
      <aside ref={railRef} className={`lesson-rail${railCollapsed ? " lesson-rail--collapsed" : ""}`} aria-label="Course ladder">
        <div className="brand-block">
          <div className="brand-block__topline">
            {!railCollapsed ? <FloLogo /> : null}
            <button type="button" className="rail-collapse-button" onClick={() => setRailCollapsed((collapsed) => !collapsed)} aria-label={railCollapsed ? "Expand course ladder" : "Collapse course ladder"}>
              <ChevronRight className={railCollapsed ? "" : "rail-collapse-button__icon--open"} size={18} />
            </button>
          </div>
          {railCollapsed ? (
            <button
              type="button"
              className="lesson-rail__collapsed-number"
              onClick={handleCollapsedLessonBadgeClick}
              aria-label={`Open course ladder at ${selectedLesson.title}`}
              title={`Open course ladder at ${selectedLesson.title}`}
            >
              {selectedLessonCode}
            </button>
          ) : null}
          {!railCollapsed ? (
            <>
              <span className="brand-block__eyebrow">Langfuse 101</span>
              <h1>Course Guide</h1>
              <p>Start here, then move through setup, local Langfuse, lessons, and capstones.</p>

              <div className="persona-controls">
                <label htmlFor="persona-select">Persona</label>
                <select id="persona-select" value={selectedPersonaId} onChange={(event) => setSelectedPersonaId(event.target.value)}>
                  {Object.values(personaProfiles).map((persona) => (
                    <option key={persona.id} value={persona.id}>{persona.label}</option>
                  ))}
                </select>
                <label className="focus-toggle" htmlFor="focus-toggle">
                  <input id="focus-toggle" type="checkbox" checked={focusMode} onChange={(event) => setFocusMode(event.target.checked)} />
                  Show only persona core lessons
                </label>
              </div>

              <div className="lesson-quick-jump lesson-quick-jump--rail">
                <label htmlFor="lesson-jump-select-rail">Jump to lesson</label>
                <select id="lesson-jump-select-rail" value={selectedLesson.id} onChange={handleLessonJump}>
                  {lessons.map((lesson) => (
                    <option key={lesson.id} value={lesson.id}>
                      {lesson.title}
                    </option>
                  ))}
                </select>
              </div>

              <DesktopLauncher />
            </>
          ) : null}
        </div>

        {railCollapsed ? (
          <div className="lesson-rail__collapsed-summary" title={selectedLesson.title}>
            <div className="lesson-rail__collapsed-title">
              <span>{selectedLesson.phase}</span>
              <strong>{selectedLesson.title}</strong>
            </div>
            <div className="lesson-quick-jump lesson-quick-jump--collapsed">
              <label htmlFor="lesson-jump-select-collapsed">Jump to lesson</label>
              <select id="lesson-jump-select-collapsed" value={selectedLesson.id} onChange={handleLessonJump}>
                {lessons.map((lesson) => (
                  <option key={lesson.id} value={lesson.id}>
                    {lesson.title}
                  </option>
                ))}
              </select>
            </div>
          </div>
        ) : (
          <nav className="lesson-list">
            {visibleLessons.map((lesson, index) => {
              const Icon = getLessonIcon(lesson);
              const isPersonaCore = selectedPersona.lessonIds.includes(lesson.id);
              return (
              <button
                key={lesson.id}
                type="button"
                className={`lesson-button ${lesson.id === selectedLesson.id ? "lesson-button--active" : ""}`}
                onClick={() => setSelectedId(lesson.id)}
                ref={(element) => {
                  lessonButtonRefs.current[lesson.id] = element;
                }}
              >
                <span><Icon size={17} /></span>
                <div>
                  <strong>{lesson.title}</strong>
                  <small>{String(index + 1).padStart(2, "0")} · {lesson.phase}</small>
                  {lesson.navTags?.length ? (
                    <p className="lesson-meta-tags" aria-label="Lesson tags">
                      {lesson.navTags.join(" · ")}
                    </p>
                  ) : null}
                  {!focusMode && isPersonaCore ? <em className="lesson-badge">Core for {selectedPersona.label}</em> : null}
                </div>
              </button>
              );
            })}
          </nav>
        )}
      </aside>

      <div className="app-shell__resize-handle app-shell__resize-handle--rail" role="separator" aria-label="Resize course ladder and lesson columns" onPointerDown={(event) => startColumnResize("rail", event)} />

      <section ref={lessonPanelRef} className={`lesson-panel${lessonCollapsed ? " lesson-panel--collapsed" : ""}`}>
        <div className="lesson-panel__header">
          {!lessonCollapsed ? (
            <div>
              <div className="lesson-kicker">{selectedLesson.phase}</div>
              <h2>{selectedLesson.title}</h2>
            </div>
          ) : (
            <span className="lesson-panel__collapsed-number">{String(selectedIndex + 1).padStart(2, "0")}</span>
          )}
          <button type="button" className="lesson-collapse-button" onClick={() => setLessonCollapsed((collapsed) => !collapsed)} aria-label={lessonCollapsed ? "Expand lesson details" : "Collapse lesson details"}>
            <ChevronRight className={lessonCollapsed ? "lesson-collapse-button__icon--collapsed" : "lesson-collapse-button__icon--open"} size={18} />
          </button>
        </div>

        {lessonCollapsed ? (
          <div className="lesson-panel__collapsed-content" title={selectedLesson.title}>
            <span>Lesson details</span>
            <strong>{selectedLesson.phase} · {selectedLesson.title}</strong>
          </div>
        ) : (
          <>
            <p className="lesson-summary">{selectedLesson.summary}</p>

            {displayedConceptNote ? (
              <article className="concept-note concept-note--lesson" aria-label="Lesson concept note">
                <h4>{displayedConceptNote.title}</h4>
                <p>{displayedConceptNote.summary}</p>
                {displayedConceptNote.items?.length ? (
                  <ul>
                    {displayedConceptNote.items.map((item) => (
                      <li key={item}>{item}</li>
                    ))}
                  </ul>
                ) : null}
                {displayedConceptNote.run ? (
                  <div className="concept-note__run">
                    <span>Run</span>
                    <code data-first-example="true">{displayedConceptNote.run}</code>
                  </div>
                ) : null}
                {displayedConceptNote.runs?.length ? (
                  <div className="concept-note__run concept-note__run--multi">
                    <span>Run</span>
                    {displayedConceptNote.runs.map((command, index) => (
                      <code key={command} data-first-example={index === 0 ? "true" : undefined}>{command}</code>
                    ))}
                  </div>
                ) : null}
              </article>
            ) : null}

            <div className="persona-brief">
              <h3>{selectedPersona.label} lens</h3>
              <p>{selectedPersona.description}</p>
              <p>{selectedPersona.lessonIds.includes(selectedLesson.id) ? "This lesson is in your core path." : "This lesson is optional for your selected persona."}</p>
            </div>

            <div className="action-grid">
              <article>
                <h3>Do This</h3>
                <ol>
                  {selectedLesson.actions.map((action) => <li key={action}>{action}</li>)}
                </ol>
              </article>
              <article>
                <h3>Success Looks Like</h3>
                <ul>
                  {selectedLesson.success.map((item) => <li key={item}>{item}</li>)}
                </ul>
              </article>
            </div>

            <div className="command-card">
              <span>Run path</span>
              <code>{selectedLesson.path}</code>
            </div>

            <div className="pager">
              <button type="button" onClick={() => setSelectedId(previousLesson.id)} disabled={selectedIndex <= 0}>Previous</button>
              <button type="button" onClick={goToNextLesson} disabled={selectedIndex >= visibleLessons.length - 1}>Next lesson</button>
            </div>
          </>
        )}
      </section>

      <div className="app-shell__resize-handle app-shell__resize-handle--lesson" role="separator" aria-label="Resize lesson and concept map columns" aria-disabled={lessonCollapsed} onPointerDown={(event) => startColumnResize("lesson", event)} />

      <aside ref={conceptPanelRef} className="concept-panel" aria-label="Concept map">
        <div className="concept-heading">
          <span>Always-on concept map</span>
          <h2>How this lesson connects</h2>
          <p>The final red node previews the concept that carries you into the next lesson.</p>
        </div>
        <div className="concept-tabs" role="tablist" aria-label="Right panel view">
          <button type="button" role="tab" aria-selected={rightPanelTab === "map"} className={rightPanelTab === "map" ? "concept-tabs__tab concept-tabs__tab--active" : "concept-tabs__tab"} onClick={() => setRightPanelTab("map")}>Concept map</button>
          <button type="button" role="tab" aria-selected={rightPanelTab === "scenario"} className={rightPanelTab === "scenario" ? "concept-tabs__tab concept-tabs__tab--active" : "concept-tabs__tab"} onClick={() => setRightPanelTab("scenario")}>Scenario map</button>
          <button type="button" role="tab" aria-selected={rightPanelTab === "readme"} className={rightPanelTab === "readme" ? "concept-tabs__tab concept-tabs__tab--active" : "concept-tabs__tab"} onClick={() => setRightPanelTab("readme")}>README</button>
          <button type="button" role="tab" aria-selected={rightPanelTab === "persona"} className={rightPanelTab === "persona" ? "concept-tabs__tab concept-tabs__tab--active" : "concept-tabs__tab"} onClick={() => setRightPanelTab("persona")}>Persona</button>
          {workshopDatasetsAvailable ? <button type="button" role="tab" aria-selected={rightPanelTab === "datasets"} className={rightPanelTab === "datasets" ? "concept-tabs__tab concept-tabs__tab--active" : "concept-tabs__tab"} onClick={() => setRightPanelTab("datasets")}>Datasets</button> : null}
        </div>
        <div className="right-panel-card">
          {rightPanelTab === "map" ? (
            <div className="concept-flow-canvas">
              <ReactFlow nodes={nodes} edges={edges} nodeTypes={nodeTypes} onNodesChange={onNodesChange} onNodeClick={handleNodeClick} nodesConnectable={false} fitView minZoom={0.35} maxZoom={1.25} proOptions={{ hideAttribution: true }}>
                <Background color="#dbe7ef" gap={22} />
                <Controls position="top-left" showInteractive={false} />
              </ReactFlow>
            </div>
          ) : rightPanelTab === "scenario" ? (
            <ScenarioIndex
              scenarios={scenarioIndex}
              lessonsById={lessonsById}
              onSelectLesson={(lessonId) => {
                setFocusMode(false);
                setSelectedId(lessonId);
                setRightPanelTab("readme");
              }}
              onSelectFirstExample={(lessonId) => {
                setFocusMode(false);
                setSelectedId(lessonId);
                setRightPanelTab("readme");
                setFocusFirstExampleOnSelect(true);
              }}
            />
          ) : rightPanelTab === "persona" ? (
            <PersonaPreview persona={selectedPersona} />
          ) : rightPanelTab === "datasets" && workshopDatasetsAvailable ? (
            <WorkshopDatasetPreview />
          ) : (
              <MarkdownPreview content={readmeContent} docPath={lessonDocPath} href={lessonHref} title={selectedLesson.title} />
          )}
        </div>
        <div className="concept-copy">
          <h3>{selectedLesson.conceptFocus}</h3>
          <p>{selectedLesson.conceptExplanation}</p>
        </div>
      </aside>
    </main>
  );
}

createRoot(document.getElementById("root")).render(<App />);
