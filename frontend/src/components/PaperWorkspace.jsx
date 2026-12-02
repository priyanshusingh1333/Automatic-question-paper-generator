import React, { useMemo, useState } from "react";
import {
  BarChart3,
  CheckCircle2,
  Copy,
  Download,
  Edit3,
  Eye,
  FileCode2,
  FileText,
  Printer,
  Save,
  Search,
  Trash2,
  X,
} from "lucide-react";

const BLOOM_LEVELS = ["Remember", "Understand", "Apply", "Analyze", "Evaluate", "Create"];
const DIFFICULTIES = ["Easy", "Medium", "Hard"];

function bloomClass(level) {
  return `tag bloom-${String(level || "").toLowerCase()}`;
}

function diffClass(diff) {
  return `tag diff-${String(diff || "").toLowerCase()}`;
}

function recomputePaperMetrics(paper, updatedQuestions) {
  const renumbered = updatedQuestions.map((q, idx) => ({ ...q, number: idx + 1 }));
  const totalQuestions = renumbered.length;
  const totalMarks = renumbered.reduce((sum, q) => sum + Number(q.marks || 0), 0);

  const diffActual = { Easy: 0, Medium: 0, Hard: 0 };
  const typeActual = {};
  const chapterDist = {};
  const bloomDist = {};

  for (const q of renumbered) {
    diffActual[q.difficulty] = (diffActual[q.difficulty] || 0) + 1;
    typeActual[q.question_type] = (typeActual[q.question_type] || 0) + 1;
    chapterDist[q.chapter] = (chapterDist[q.chapter] || 0) + 1;
    bloomDist[q.bloom_level] = (bloomDist[q.bloom_level] || 0) + 1;
  }

  return {
    ...paper,
    total_questions: totalQuestions,
    total_marks: totalMarks,
    questions: renumbered,
    compliance: {
      ...paper.compliance,
      total_questions: totalQuestions,
      total_marks: totalMarks,
      meets_min_questions: totalQuestions >= 20,
      difficulty_actual: diffActual,
      question_type_actual: typeActual,
      chapter_distribution: chapterDist,
      bloom_distribution: bloomDist,
    },
  };
}

export default function PaperWorkspace({
  paper,
  setPaper,
  onBackToConstraints,
  onExportPdf,
  onExportMarkdown,
  onNotify,
}) {
  const [viewMode, setViewMode] = useState("paper"); // paper | answer_key | split
  const [showBloomTags, setShowBloomTags] = useState(true);
  const [editingId, setEditingId] = useState(null);
  const [draft, setDraft] = useState(null);
  const [filterText, setFilterText] = useState("");
  const [filterDiff, setFilterDiff] = useState("All");
  const [filterBloom, setFilterBloom] = useState("All");

  const filteredQuestions = useMemo(() => {
    const qLower = filterText.trim().toLowerCase();
    return paper.questions.filter((q) => {
      if (filterDiff !== "All" && q.difficulty !== filterDiff) return false;
      if (filterBloom !== "All" && q.bloom_level !== filterBloom) return false;
      if (!qLower) return true;
      return `${q.question_text} ${q.chapter} ${q.correct_answer}`
        .toLowerCase()
        .includes(qLower);
    });
  }, [paper.questions, filterText, filterDiff, filterBloom]);

  const sections = useMemo(() => {
    const grouped = new Map();
    for (const q of filteredQuestions) {
      if (!grouped.has(q.section)) grouped.set(q.section, []);
      grouped.get(q.section).push(q);
    }
    return Array.from(grouped.entries());
  }, [filteredQuestions]);

  const startEdit = (q) => {
    setEditingId(q.id);
    setDraft({
      ...q,
      optionsText: q.options ? q.options.join("\n") : "",
      markingText: (q.marking_scheme || []).join("\n"),
    });
  };

  const saveEdit = () => {
    if (!draft) return;
    const updatedQ = {
      ...draft,
      marks: Math.max(1, Number(draft.marks) || 1),
      options:
        draft.question_type === "MCQ" || draft.question_type === "True/False"
          ? draft.optionsText
              .split("\n")
              .map((line) => line.trim())
              .filter(Boolean)
          : null,
      marking_scheme: draft.markingText
        .split("\n")
        .map((line) => line.trim())
        .filter(Boolean),
    };
    delete updatedQ.optionsText;
    delete updatedQ.markingText;

    const nextQuestions = paper.questions.map((q) => (q.id === updatedQ.id ? updatedQ : q));
    setPaper(recomputePaperMetrics(paper, nextQuestions));
    setEditingId(null);
    setDraft(null);
    onNotify?.(`Updated Q${updatedQ.number}`);
  };

  const deleteQuestion = (id) => {
    const nextQuestions = paper.questions.filter((q) => q.id !== id);
    setPaper(recomputePaperMetrics(paper, nextQuestions));
    onNotify?.("Deleted question and updated marks");
  };

  const copyQuestion = async (q) => {
    const lines = [`Q${q.number}. (${q.marks}m) ${q.question_text}`];
    if (q.options?.length) lines.push(...q.options);
    lines.push(`Answer: ${q.correct_answer}`);
    try {
      await navigator.clipboard.writeText(lines.join("\n"));
      onNotify?.(`Copied Q${q.number} to clipboard`);
    } catch {
      onNotify?.("Clipboard copy blocked by browser", "err");
    }
  };

  const exportJson = () => {
    const blob = new Blob([JSON.stringify(paper, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${paper.paper_id}.json`;
    a.click();
    URL.revokeObjectURL(url);
    onNotify?.("Downloaded JSON paper");
  };

  const { compliance } = paper;

  return (
    <div>
      {/* Analytics Card */}
      <div className="card no-print">
        <div className="card-header">
          <h2 className="card-title">
            <BarChart3 size={17} style={{ color: "var(--brand)" }} />
            Blueprint Analytics &amp; Compliance
          </h2>
          <div className="btn-row">
            <span className={`status-chip ${compliance.all_constraints_satisfied ? "ok" : "warn"}`}>
              <CheckCircle2 size={13} />
              {compliance.meets_min_questions
                ? "All Constraints Verified (≥20 Qs)"
                : "Below 20 Questions"}
            </span>
          </div>
        </div>

        <div className="card-body">
          <div className="grid-4" style={{ marginBottom: 18 }}>
            <div className="stat-box">
              <div className="stat-label">Total Questions</div>
              <div className="stat-value">{paper.total_questions}</div>
            </div>
            <div className="stat-box">
              <div className="stat-label">Total Marks</div>
              <div className="stat-value">{paper.total_marks}</div>
            </div>
            <div className="stat-box">
              <div className="stat-label">Source Grounding</div>
              <div className="stat-value">
                {Math.round(compliance.average_grounding_score * 100)}%
              </div>
            </div>
            <div className="stat-box">
              <div className="stat-label">Topics Covered</div>
              <div className="stat-value">
                {Object.keys(compliance.chapter_distribution).length}
              </div>
            </div>
          </div>

          <div className="split-grid">
            <div>
              <div
                style={{
                  fontSize: "11.5px",
                  fontWeight: 700,
                  textTransform: "uppercase",
                  letterSpacing: "0.06em",
                  marginBottom: 8,
                  color: "var(--muted)",
                }}
              >
                Bloom&apos;s Taxonomy Distribution
              </div>
              {BLOOM_LEVELS.map((level) => {
                const count = compliance.bloom_distribution[level] || 0;
                const pct = paper.total_questions
                  ? Math.round((count / paper.total_questions) * 100)
                  : 0;
                return (
                  <div key={level} className="bar-row">
                    <span style={{ width: 90, fontWeight: 500 }}>{level}</span>
                    <div className="bar-track">
                      <div className="bar-fill" style={{ width: `${pct}%` }} />
                    </div>
                    <span
                      style={{
                        width: 56,
                        textAlign: "right",
                        fontFamily: "JetBrains Mono, monospace",
                        fontSize: 12,
                      }}
                    >
                      {count} ({pct}%)
                    </span>
                  </div>
                );
              })}
            </div>
            <div>
              <div
                style={{
                  fontSize: "11.5px",
                  fontWeight: 700,
                  textTransform: "uppercase",
                  letterSpacing: "0.06em",
                  marginBottom: 8,
                  color: "var(--muted)",
                }}
              >
                Difficulty Mix (Actual vs Target)
              </div>
              {DIFFICULTIES.map((diff) => {
                const actual = compliance.difficulty_actual[diff] || 0;
                const target = compliance.difficulty_target[diff] ?? actual;
                const pct = paper.total_questions
                  ? Math.round((actual / paper.total_questions) * 100)
                  : 0;
                return (
                  <div key={diff} className="bar-row">
                    <span style={{ width: 90, fontWeight: 500 }}>{diff}</span>
                    <div className="bar-track">
                      <div className="bar-fill" style={{ width: `${pct}%` }} />
                    </div>
                    <span
                      style={{
                        width: 82,
                        textAlign: "right",
                        fontFamily: "JetBrains Mono, monospace",
                        fontSize: 12,
                      }}
                    >
                      {actual}/{target} ({pct}%)
                    </span>
                  </div>
                );
              })}
            </div>
          </div>
        </div>
      </div>

      {/* Studio Toolbar & Filters */}
      <div className="card no-print">
        <div className="card-body">
          <div
            style={{
              display: "flex",
              flexWrap: "wrap",
              justifyContent: "space-between",
              alignItems: "center",
              gap: 12,
              marginBottom: 14,
            }}
          >
            <div className="btn-row">
              <button
                type="button"
                className={`btn btn-sm ${viewMode === "paper" ? "btn-primary" : "btn-secondary"}`}
                onClick={() => setViewMode("paper")}
              >
                <FileText size={14} /> Question Paper
              </button>
              <button
                type="button"
                className={`btn btn-sm ${viewMode === "answer_key" ? "btn-primary" : "btn-secondary"}`}
                onClick={() => setViewMode("answer_key")}
              >
                <CheckCircle2 size={14} /> Answer Key &amp; Rubrics
              </button>
              <button
                type="button"
                className={`btn btn-sm ${viewMode === "split" ? "btn-primary" : "btn-secondary"}`}
                onClick={() => setViewMode("split")}
              >
                <Eye size={14} /> Side-by-Side
              </button>
              <label
                style={{
                  display: "inline-flex",
                  alignItems: "center",
                  gap: 6,
                  fontSize: "12.5px",
                  color: "var(--ink-2)",
                  marginLeft: 6,
                  cursor: "pointer",
                }}
              >
                <input
                  type="checkbox"
                  checked={showBloomTags}
                  onChange={(e) => setShowBloomTags(e.target.checked)}
                />
                Show Bloom &amp; Difficulty Badges
              </label>
            </div>

            <div className="btn-row">
              <button
                type="button"
                className="btn btn-sm"
                onClick={() =>
                  onExportPdf(
                    {
                      include_paper: true,
                      include_answer_key: false,
                      include_bloom_tags: showBloomTags,
                    },
                    "question-paper"
                  )
                }
              >
                <Download size={14} /> Paper PDF
              </button>
              <button
                type="button"
                className="btn btn-sm"
                onClick={() =>
                  onExportPdf(
                    {
                      include_paper: false,
                      include_answer_key: true,
                      include_bloom_tags: true,
                    },
                    "answer-key"
                  )
                }
              >
                <Download size={14} /> Answer Key PDF
              </button>
              <button
                type="button"
                className="btn btn-sm btn-primary"
                onClick={() =>
                  onExportPdf(
                    {
                      include_paper: true,
                      include_answer_key: true,
                      include_bloom_tags: true,
                    },
                    "combined"
                  )
                }
              >
                <Download size={14} /> Combined PDF
              </button>
              <button
                type="button"
                className="btn btn-sm btn-secondary"
                onClick={() =>
                  onExportMarkdown({
                    include_paper: true,
                    include_answer_key: true,
                    include_bloom_tags: true,
                  })
                }
              >
                <FileCode2 size={14} /> Markdown
              </button>
              <button type="button" className="btn btn-sm btn-secondary" onClick={exportJson}>
                JSON
              </button>
              <button type="button" className="btn btn-sm btn-secondary" onClick={() => window.print()}>
                <Printer size={14} /> Print
              </button>
              <button type="button" className="btn btn-sm btn-secondary" onClick={onBackToConstraints}>
                ← Adjust Blueprint
              </button>
            </div>
          </div>

          <div
            style={{
              display: "flex",
              flexWrap: "wrap",
              gap: 10,
              alignItems: "center",
              paddingTop: 12,
              borderTop: "1px solid var(--border)",
            }}
          >
            <div style={{ position: "relative", flex: "1 1 240px" }}>
              <Search
                size={14}
                style={{
                  position: "absolute",
                  left: 11,
                  top: "50%",
                  transform: "translateY(-50%)",
                  color: "var(--muted)",
                }}
              />
              <input
                className="input"
                style={{ paddingLeft: 32 }}
                value={filterText}
                onChange={(e) => setFilterText(e.target.value)}
                placeholder="Filter questions by keyword, topic, or answer..."
              />
            </div>
            <select
              className="select"
              style={{ width: "auto", minWidth: 145 }}
              value={filterDiff}
              onChange={(e) => setFilterDiff(e.target.value)}
            >
              <option value="All">All Difficulties</option>
              {DIFFICULTIES.map((d) => (
                <option key={d} value={d}>
                  {d}
                </option>
              ))}
            </select>
            <select
              className="select"
              style={{ width: "auto", minWidth: 155 }}
              value={filterBloom}
              onChange={(e) => setFilterBloom(e.target.value)}
            >
              <option value="All">All Bloom Levels</option>
              {BLOOM_LEVELS.map((b) => (
                <option key={b} value={b}>
                  Bloom: {b}
                </option>
              ))}
            </select>
            {(filterText || filterDiff !== "All" || filterBloom !== "All") && (
              <button
                type="button"
                className="btn btn-sm btn-secondary"
                onClick={() => {
                  setFilterText("");
                  setFilterDiff("All");
                  setFilterBloom("All");
                }}
              >
                Reset ({filteredQuestions.length}/{paper.questions.length})
              </button>
            )}
          </div>
        </div>
      </div>

      {/* Paper & Answer Key Canvas */}
      <div className={viewMode === "split" ? "split-grid" : ""}>
        {(viewMode === "paper" || viewMode === "split") && (
          <div className="paper-sheet">
            <div className="paper-masthead">
              <h2>{paper.title}</h2>
              <div style={{ fontSize: "13.5px", color: "var(--ink-2)", marginBottom: 6 }}>
                <strong>Subject:</strong> {paper.subject} &nbsp;|&nbsp;{" "}
                <strong>Duration:</strong> {paper.duration_minutes} mins &nbsp;|&nbsp;{" "}
                <strong>Max Marks:</strong> {paper.total_marks} &nbsp;|&nbsp;{" "}
                <strong>Questions:</strong> {paper.total_questions}
              </div>
              <div style={{ fontSize: "13px", color: "var(--muted)" }}>
                <strong>Instructions:</strong> {paper.instructions}
              </div>
            </div>

            {sections.length === 0 ? (
              <div className="notice notice-warning">
                No questions match your current filter. Clear filters above to view all questions.
              </div>
            ) : (
              sections.map(([sectionTitle, items]) => {
                const secMarks = items.reduce((sum, q) => sum + q.marks, 0);
                return (
                  <div key={sectionTitle} style={{ marginBottom: 24 }}>
                    <h3 className="section-heading">
                      {sectionTitle} ({secMarks} Marks)
                    </h3>
                    {items.map((q, idx) => {
                      const isEditing = editingId === q.id;
                      return (
                        <div
                          key={q.id}
                          className="question-card anim-card"
                          style={{ animationDelay: `${Math.min(idx * 30, 220)}ms` }}
                        >
                          {isEditing && draft ? (
                            <div>
                              <div className="grid-3">
                                <div className="field">
                                  <label>Marks</label>
                                  <input
                                    className="input"
                                    type="number"
                                    min={1}
                                    value={draft.marks}
                                    onChange={(e) => setDraft({ ...draft, marks: e.target.value })}
                                  />
                                </div>
                                <div className="field">
                                  <label>Difficulty</label>
                                  <select
                                    className="select"
                                    value={draft.difficulty}
                                    onChange={(e) =>
                                      setDraft({ ...draft, difficulty: e.target.value })
                                    }
                                  >
                                    {DIFFICULTIES.map((d) => (
                                      <option key={d} value={d}>
                                        {d}
                                      </option>
                                    ))}
                                  </select>
                                </div>
                                <div className="field">
                                  <label>Bloom&apos;s Level</label>
                                  <select
                                    className="select"
                                    value={draft.bloom_level}
                                    onChange={(e) =>
                                      setDraft({ ...draft, bloom_level: e.target.value })
                                    }
                                  >
                                    {BLOOM_LEVELS.map((b) => (
                                      <option key={b} value={b}>
                                        {b}
                                      </option>
                                    ))}
                                  </select>
                                </div>
                              </div>
                              <div className="field">
                                <label>Question Text</label>
                                <textarea
                                  className="textarea"
                                  value={draft.question_text}
                                  onChange={(e) =>
                                    setDraft({ ...draft, question_text: e.target.value })
                                  }
                                />
                              </div>
                              {(draft.question_type === "MCQ" ||
                                draft.question_type === "True/False") && (
                                <div className="field">
                                  <label>Options (one per line)</label>
                                  <textarea
                                    className="textarea"
                                    value={draft.optionsText}
                                    onChange={(e) =>
                                      setDraft({ ...draft, optionsText: e.target.value })
                                    }
                                  />
                                </div>
                              )}
                              <div className="field">
                                <label>Correct Answer</label>
                                <textarea
                                  className="textarea"
                                  value={draft.correct_answer}
                                  onChange={(e) =>
                                    setDraft({ ...draft, correct_answer: e.target.value })
                                  }
                                />
                              </div>
                              <div className="field">
                                <label>Answer Explanation</label>
                                <input
                                  className="input"
                                  value={draft.answer_explanation}
                                  onChange={(e) =>
                                    setDraft({ ...draft, answer_explanation: e.target.value })
                                  }
                                />
                              </div>
                              <div className="btn-row">
                                <button
                                  type="button"
                                  className="btn btn-sm btn-primary"
                                  onClick={saveEdit}
                                >
                                  <Save size={14} /> Update Question
                                </button>
                                <button
                                  type="button"
                                  className="btn btn-sm btn-secondary"
                                  onClick={() => {
                                    setEditingId(null);
                                    setDraft(null);
                                  }}
                                >
                                  <X size={14} /> Cancel
                                </button>
                              </div>
                            </div>
                          ) : (
                            <>
                              <div className="question-header">
                                <div className="btn-row" style={{ gap: 6 }}>
                                  <span className="status-chip">
                                    {q.marks} {q.marks === 1 ? "Mark" : "Marks"}
                                  </span>
                                  {showBloomTags && (
                                    <>
                                      <span className={bloomClass(q.bloom_level)}>
                                        Bloom: {q.bloom_level}
                                      </span>
                                      <span className={diffClass(q.difficulty)}>
                                        {q.difficulty}
                                      </span>
                                    </>
                                  )}
                                  <span className="tag">{q.chapter}</span>
                                </div>
                                <div className="btn-row no-print" style={{ gap: 6 }}>
                                  <button
                                    type="button"
                                    className="btn btn-sm btn-secondary"
                                    onClick={() => copyQuestion(q)}
                                    title="Copy question & answer"
                                  >
                                    <Copy size={13} />
                                  </button>
                                  <button
                                    type="button"
                                    className="btn btn-sm btn-secondary"
                                    onClick={() => startEdit(q)}
                                  >
                                    <Edit3 size={13} /> Edit
                                  </button>
                                  <button
                                    type="button"
                                    className="btn btn-sm btn-danger"
                                    onClick={() => deleteQuestion(q.id)}
                                    title="Delete question"
                                  >
                                    <Trash2 size={13} />
                                  </button>
                                </div>
                              </div>

                              <p className="question-text">
                                <strong>Q{q.number}.</strong> {q.question_text}
                              </p>

                              {q.options && q.options.length > 0 && (
                                <ul className="options-list">
                                  {q.options.map((opt, oIdx) => (
                                    <li key={oIdx} className="option-item">
                                      {opt}
                                    </li>
                                  ))}
                                </ul>
                              )}
                            </>
                          )}
                        </div>
                      );
                    })}
                  </div>
                );
              })
            )}
          </div>
        )}

        {(viewMode === "answer_key" || viewMode === "split") && (
          <div className="card">
            <div className="card-header">
              <h2 className="card-title">
                Answer Key, Bloom&apos;s Rationale &amp; Source Grounding
              </h2>
              <span className="status-chip ok">{filteredQuestions.length} Solutions</span>
            </div>

            <div className="card-body">
              {filteredQuestions.map((q, idx) => (
                <div
                  key={q.id}
                  className="question-card anim-card"
                  style={{ animationDelay: `${Math.min(idx * 30, 220)}ms` }}
                >
                  <div className="question-header">
                    <div className="btn-row" style={{ gap: 6 }}>
                      <strong>Q{q.number}</strong>
                      <span className="tag">{q.question_type}</span>
                      <span className="tag">
                        {q.marks} {q.marks === 1 ? "Mark" : "Marks"}
                      </span>
                      <span className={bloomClass(q.bloom_level)}>
                        Bloom: {q.bloom_level}
                      </span>
                      <span className={diffClass(q.difficulty)}>{q.difficulty}</span>
                    </div>
                  </div>

                  <div
                    style={{
                      fontSize: "13px",
                      color: "var(--ink-2)",
                      marginBottom: 8,
                    }}
                  >
                    {q.question_text}
                  </div>

                  <div className="answer-box">
                    <div>
                      <strong>Answer:</strong>{" "}
                      <span style={{ whiteSpace: "pre-line" }}>{q.correct_answer}</span>
                    </div>
                    <div style={{ marginTop: 6 }}>
                      <strong>Explanation:</strong> {q.answer_explanation}
                    </div>
                    <div style={{ marginTop: 6 }}>
                      <strong>Bloom&apos;s Tag Rationale:</strong> {q.bloom_rationale}
                    </div>
                    {q.marking_scheme && q.marking_scheme.length > 0 && (
                      <div style={{ marginTop: 6 }}>
                        <strong>Marking Scheme:</strong>
                        <ul style={{ margin: "4px 0 0 18px", padding: 0 }}>
                          {q.marking_scheme.map((step, i) => (
                            <li key={i}>{step}</li>
                          ))}
                        </ul>
                      </div>
                    )}
                  </div>

                  <div className="excerpt-box">
                    <strong>Source Grounding ({q.chapter}):</strong> &ldquo;{q.source_excerpt}&rdquo;
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
