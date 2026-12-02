import React, { useMemo, useState } from "react";
import {
  CheckCircle2,
  Download,
  Edit3,
  Eye,
  FileCode2,
  FileText,
  Printer,
  Save,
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
}) {
  const [viewMode, setViewMode] = useState("paper"); // paper | answer_key | split
  const [showBloomTags, setShowBloomTags] = useState(true);
  const [editingId, setEditingId] = useState(null);
  const [draft, setDraft] = useState(null);

  const sections = useMemo(() => {
    const grouped = new Map();
    for (const q of paper.questions) {
      if (!grouped.has(q.section)) grouped.set(q.section, []);
      grouped.get(q.section).push(q);
    }
    return Array.from(grouped.entries());
  }, [paper.questions]);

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
  };

  const deleteQuestion = (id) => {
    const nextQuestions = paper.questions.filter((q) => q.id !== id);
    setPaper(recomputePaperMetrics(paper, nextQuestions));
  };

  const exportJson = () => {
    const blob = new Blob([JSON.stringify(paper, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${paper.paper_id}.json`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const { compliance } = paper;

  return (
    <div>
      {/* Compliance & Analytics Summary */}
      <div className="card no-print">
        <div className="card-title">
          <span>Constraint Compliance & Blueprint Analytics</span>
          <div className="btn-row">
            <span className="pill accent">Mode: {paper.generation_mode}</span>
            <span className={`pill ${compliance.all_constraints_satisfied ? "ok" : "warn"}`}>
              <CheckCircle2 size={14} />
              {compliance.meets_min_questions
                ? "All Constraints Verified (≥20 Qs)"
                : "Below 20 Questions"}
            </span>
          </div>
        </div>

        <div className="grid-4" style={{ marginBottom: 14 }}>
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
            <div className="stat-label">Chapters Covered</div>
            <div className="stat-value">
              {Object.keys(compliance.chapter_distribution).length}
            </div>
          </div>
        </div>

        <div className="grid-2">
          <div>
            <div style={{ fontSize: "0.84rem", fontWeight: 600, marginBottom: 8, color: "#94a3b8" }}>
              Bloom's Taxonomy Distribution
            </div>
            {BLOOM_LEVELS.map((level) => {
              const count = compliance.bloom_distribution[level] || 0;
              const pct = paper.total_questions
                ? Math.round((count / paper.total_questions) * 100)
                : 0;
              return (
                <div key={level} className="bar-row">
                  <span style={{ width: 90 }}>{level}</span>
                  <div className="bar-track">
                    <div className="bar-fill" style={{ width: `${pct}%` }} />
                  </div>
                  <span style={{ width: 52, textAlign: "right" }}>
                    {count} ({pct}%)
                  </span>
                </div>
              );
            })}
          </div>
          <div>
            <div style={{ fontSize: "0.84rem", fontWeight: 600, marginBottom: 8, color: "#94a3b8" }}>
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
                  <span style={{ width: 90 }}>{diff}</span>
                  <div className="bar-track">
                    <div className="bar-fill" style={{ width: `${pct}%` }} />
                  </div>
                  <span style={{ width: 78, textAlign: "right" }}>
                    {actual}/{target} ({pct}%)
                  </span>
                </div>
              );
            })}
          </div>
        </div>
      </div>

      {/* View & Export Toolbar */}
      <div className="card no-print">
        <div
          style={{
            display: "flex",
            flexWrap: "wrap",
            justifyContent: "space-between",
            alignItems: "center",
            gap: 12,
          }}
        >
          <div className="btn-row">
            <button
              type="button"
              className={`btn btn-sm ${viewMode === "paper" ? "btn-primary" : ""}`}
              onClick={() => setViewMode("paper")}
            >
              <FileText size={14} /> Question Paper
            </button>
            <button
              type="button"
              className={`btn btn-sm ${viewMode === "answer_key" ? "btn-primary" : ""}`}
              onClick={() => setViewMode("answer_key")}
            >
              <CheckCircle2 size={14} /> Answer Key & Rubrics
            </button>
            <button
              type="button"
              className={`btn btn-sm ${viewMode === "split" ? "btn-primary" : ""}`}
              onClick={() => setViewMode("split")}
            >
              <Eye size={14} /> Side-by-Side
            </button>
            <label
              style={{
                display: "inline-flex",
                alignItems: "center",
                gap: 6,
                fontSize: "0.82rem",
                color: "#cbd5e1",
                marginLeft: 6,
                cursor: "pointer",
              }}
            >
              <input
                type="checkbox"
                checked={showBloomTags}
                onChange={(e) => setShowBloomTags(e.target.checked)}
              />
              Show Bloom & Difficulty Badges
            </label>
          </div>

          <div className="btn-row">
            <button
              type="button"
              className="btn btn-sm"
              onClick={() => onExportPdf({ include_paper: true, include_answer_key: false, include_bloom_tags: showBloomTags }, "question-paper")}
            >
              <Download size={14} /> Paper PDF
            </button>
            <button
              type="button"
              className="btn btn-sm"
              onClick={() => onExportPdf({ include_paper: false, include_answer_key: true, include_bloom_tags: true }, "answer-key")}
            >
              <Download size={14} /> Answer Key PDF
            </button>
            <button
              type="button"
              className="btn btn-sm btn-primary"
              onClick={() => onExportPdf({ include_paper: true, include_answer_key: true, include_bloom_tags: true }, "combined")}
            >
              <Download size={14} /> Combined PDF
            </button>
            <button
              type="button"
              className="btn btn-sm"
              onClick={() => onExportMarkdown({ include_paper: true, include_answer_key: true, include_bloom_tags: true })}
            >
              <FileCode2 size={14} /> Markdown
            </button>
            <button type="button" className="btn btn-sm" onClick={exportJson}>
              JSON
            </button>
            <button type="button" className="btn btn-sm" onClick={() => window.print()}>
              <Printer size={14} /> Print
            </button>
            <button type="button" className="btn btn-sm" onClick={onBackToConstraints}>
              ← Adjust Constraints
            </button>
          </div>
        </div>
      </div>

      {/* Main Content */}
      <div className={viewMode === "split" ? "split-grid" : ""}>
        {(viewMode === "paper" || viewMode === "split") && (
          <div className="card">
            <div style={{ borderBottom: "1px solid var(--border)", paddingBottom: 14, marginBottom: 16 }}>
              <h2 style={{ margin: "0 0 6px" }}>{paper.title}</h2>
              <div style={{ fontSize: "0.88rem", color: "#cbd5e1", marginBottom: 6 }}>
                <strong>Subject:</strong> {paper.subject} &nbsp;|&nbsp;{" "}
                <strong>Duration:</strong> {paper.duration_minutes} mins &nbsp;|&nbsp;{" "}
                <strong>Max Marks:</strong> {paper.total_marks} &nbsp;|&nbsp;{" "}
                <strong>Questions:</strong> {paper.total_questions}
              </div>
              <div style={{ fontSize: "0.84rem", color: "#94a3b8" }}>
                <strong>Instructions:</strong> {paper.instructions}
              </div>
            </div>

            {sections.map(([sectionTitle, items]) => {
              const secMarks = items.reduce((sum, q) => sum + q.marks, 0);
              return (
                <div key={sectionTitle} style={{ marginBottom: 22 }}>
                  <h3 style={{ color: "#c4b5fd", marginBottom: 10 }}>
                    {sectionTitle} ({secMarks} Marks)
                  </h3>
                  {items.map((q) => {
                    const isEditing = editingId === q.id;
                    return (
                      <div key={q.id} className="question-card">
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
                                  onChange={(e) => setDraft({ ...draft, difficulty: e.target.value })}
                                >
                                  {DIFFICULTIES.map((d) => (
                                    <option key={d} value={d}>
                                      {d}
                                    </option>
                                  ))}
                                </select>
                              </div>
                              <div className="field">
                                <label>Bloom's Level</label>
                                <select
                                  className="select"
                                  value={draft.bloom_level}
                                  onChange={(e) => setDraft({ ...draft, bloom_level: e.target.value })}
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
                                onChange={(e) => setDraft({ ...draft, question_text: e.target.value })}
                              />
                            </div>
                            {(draft.question_type === "MCQ" || draft.question_type === "True/False") && (
                              <div className="field">
                                <label>Options (one per line)</label>
                                <textarea
                                  className="textarea"
                                  value={draft.optionsText}
                                  onChange={(e) => setDraft({ ...draft, optionsText: e.target.value })}
                                />
                              </div>
                            )}
                            <div className="field">
                              <label>Correct Answer</label>
                              <textarea
                                className="textarea"
                                value={draft.correct_answer}
                                onChange={(e) => setDraft({ ...draft, correct_answer: e.target.value })}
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
                              <button type="button" className="btn btn-sm btn-primary" onClick={saveEdit}>
                                <Save size={14} /> Save Changes
                              </button>
                              <button
                                type="button"
                                className="btn btn-sm"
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
                                <span className="pill">{q.marks} {q.marks === 1 ? "Mark" : "Marks"}</span>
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
                                  className="btn btn-sm"
                                  onClick={() => startEdit(q)}
                                >
                                  <Edit3 size={13} /> Edit
                                </button>
                                <button
                                  type="button"
                                  className="btn btn-sm"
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
                                {q.options.map((opt, idx) => (
                                  <li key={idx} className="option-item">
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
            })}
          </div>
        )}

        {(viewMode === "answer_key" || viewMode === "split") && (
          <div className="card">
            <div className="card-title">
              <span>Answer Key, Bloom's Rationale & Source Grounding</span>
              <span className="pill ok">{paper.questions.length} Solutions</span>
            </div>

            {paper.questions.map((q) => (
              <div key={q.id} className="question-card">
                <div className="question-header">
                  <div className="btn-row" style={{ gap: 6 }}>
                    <strong>Q{q.number}</strong>
                    <span className="tag">{q.question_type}</span>
                    <span className="tag">{q.marks} {q.marks === 1 ? "Mark" : "Marks"}</span>
                    <span className={bloomClass(q.bloom_level)}>
                      Bloom: {q.bloom_level}
                    </span>
                    <span className={diffClass(q.difficulty)}>{q.difficulty}</span>
                  </div>
                </div>

                <div style={{ fontSize: "0.86rem", color: "#94a3b8", marginBottom: 8 }}>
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
                    <strong>Bloom's Tag Rationale:</strong> {q.bloom_rationale}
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
                  <strong>Source Grounding ({q.chapter}):</strong> "{q.source_excerpt}"
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
