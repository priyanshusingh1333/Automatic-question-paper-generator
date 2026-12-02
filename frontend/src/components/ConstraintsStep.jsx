import React from "react";
import {
  AlertTriangle,
  CheckCircle2,
  FolderCheck,
  Send,
  Sliders,
  Zap,
} from "lucide-react";

const DIFFICULTY_PRESETS = [
  { label: "Balanced (30/45/25)", easy_pct: 30, medium_pct: 45, hard_pct: 25 },
  { label: "Foundational (50/35/15)", easy_pct: 50, medium_pct: 35, hard_pct: 15 },
  { label: "Rigorous (20/40/40)", easy_pct: 20, medium_pct: 40, hard_pct: 40 },
];

const BLUEPRINT_PRESETS = [
  {
    label: "Standard (22 Qs • 60M)",
    duration: 180,
    types: [
      { question_type: "MCQ", count: 8, marks_each: 1 },
      { question_type: "True/False", count: 4, marks_each: 1 },
      { question_type: "Fill in the Blank", count: 4, marks_each: 2 },
      { question_type: "Short Answer", count: 4, marks_each: 5 },
      { question_type: "Long Answer", count: 2, marks_each: 10 },
    ],
  },
  {
    label: "Final Exam (25 Qs • 100M)",
    duration: 180,
    types: [
      { question_type: "MCQ", count: 10, marks_each: 1 },
      { question_type: "True/False", count: 5, marks_each: 1 },
      { question_type: "Fill in the Blank", count: 3, marks_each: 2 },
      { question_type: "Short Answer", count: 4, marks_each: 6 },
      { question_type: "Long Answer", count: 3, marks_each: 18 },
    ],
  },
  {
    label: "Quick Quiz (20 Qs • 30M)",
    duration: 45,
    types: [
      { question_type: "MCQ", count: 10, marks_each: 1 },
      { question_type: "True/False", count: 5, marks_each: 1 },
      { question_type: "Fill in the Blank", count: 3, marks_each: 2 },
      { question_type: "Short Answer", count: 2, marks_each: 4 },
      { question_type: "Long Answer", count: 0, marks_each: 10 },
    ],
  },
];

export default function ConstraintsStep({
  chapters,
  constraints,
  setConstraints,
  loading,
  onBack,
  onGenerate,
}) {
  const totalQuestions = constraints.question_types.reduce(
    (sum, item) => sum + Number(item.count || 0),
    0
  );
  const totalMarks = constraints.question_types.reduce(
    (sum, item) => sum + Number(item.count || 0) * Number(item.marks_each || 0),
    0
  );
  const diffSum =
    Number(constraints.difficulty_mix.easy_pct) +
    Number(constraints.difficulty_mix.medium_pct) +
    Number(constraints.difficulty_mix.hard_pct);

  const canGenerate =
    !loading &&
    totalQuestions >= 20 &&
    diffSum === 100 &&
    constraints.selected_chapters.length > 0;

  const updateTypeSpec = (index, field, value) => {
    const next = constraints.question_types.map((spec, i) =>
      i === index ? { ...spec, [field]: Math.max(0, Number(value) || 0) } : spec
    );
    setConstraints({ ...constraints, question_types: next });
  };

  const updateDifficulty = (field, value) => {
    const clamped = Math.max(0, Math.min(100, Number(value) || 0));
    setConstraints({
      ...constraints,
      difficulty_mix: { ...constraints.difficulty_mix, [field]: clamped },
    });
  };

  const toggleChapter = (chapterId) => {
    const exists = constraints.selected_chapters.includes(chapterId);
    const next = exists
      ? constraints.selected_chapters.filter((id) => id !== chapterId)
      : [...constraints.selected_chapters, chapterId];
    setConstraints({ ...constraints, selected_chapters: next });
  };

  const allChaptersSelected = constraints.selected_chapters.length === chapters.length;

  return (
    <div className="grid-2">
      <div>
        <div className="card">
          <div className="card-header">
            <h2 className="card-title">
              <Sliders size={17} style={{ color: "var(--brand)" }} />
              Exam Structure &amp; Marks Blueprint
            </h2>
            <span className={`status-chip ${totalQuestions >= 20 ? "ok" : "warn"}`}>
              {totalQuestions >= 20 ? (
                <>
                  <CheckCircle2 size={13} /> {totalQuestions} Questions ({totalMarks} Marks)
                </>
              ) : (
                <>
                  <AlertTriangle size={13} /> {totalQuestions}/20 Minimum
                </>
              )}
            </span>
          </div>

          <div className="card-body">
            <div className="preset-strip">
              <span
                style={{
                  fontSize: "11.5px",
                  fontWeight: 700,
                  color: "var(--muted)",
                  display: "inline-flex",
                  alignItems: "center",
                  gap: 4,
                }}
              >
                <Zap size={13} /> PRESETS:
              </span>
              {BLUEPRINT_PRESETS.map((preset) => (
                <button
                  key={preset.label}
                  type="button"
                  className="btn btn-sm btn-secondary"
                  onClick={() =>
                    setConstraints({
                      ...constraints,
                      duration_minutes: preset.duration,
                      question_types: preset.types,
                    })
                  }
                >
                  {preset.label}
                </button>
              ))}
            </div>

            <div className="grid-3">
              <div className="field">
                <label>Paper Title</label>
                <input
                  className="input"
                  value={constraints.title}
                  onChange={(e) => setConstraints({ ...constraints, title: e.target.value })}
                />
              </div>
              <div className="field">
                <label>Subject / Course</label>
                <input
                  className="input"
                  value={constraints.subject}
                  onChange={(e) => setConstraints({ ...constraints, subject: e.target.value })}
                />
              </div>
              <div className="field">
                <label>Duration (Minutes)</label>
                <input
                  className="input"
                  type="number"
                  min={15}
                  max={360}
                  value={constraints.duration_minutes}
                  onChange={(e) =>
                    setConstraints({
                      ...constraints,
                      duration_minutes: Math.max(15, Number(e.target.value) || 60),
                    })
                  }
                />
              </div>
            </div>

            <div className="field">
              <label>General Exam Instructions</label>
              <input
                className="input"
                value={constraints.instructions}
                onChange={(e) => setConstraints({ ...constraints, instructions: e.target.value })}
              />
            </div>

            <table className="data-table responsive-blueprint-table">
              <thead>
                <tr>
                  <th>Question Type</th>
                  <th style={{ width: 110 }}>Count</th>
                  <th style={{ width: 120 }}>Marks Each</th>
                  <th style={{ width: 110 }}>Subtotal</th>
                </tr>
              </thead>
              <tbody>
                {constraints.question_types.map((spec, idx) => (
                  <tr key={spec.question_type}>
                    <td className="bp-type-cell" data-label="Type">
                      <strong>{spec.question_type}</strong>
                    </td>
                    <td data-label="Count">
                      <input
                        className="input"
                        type="number"
                        min={0}
                        max={60}
                        value={spec.count}
                        onChange={(e) => updateTypeSpec(idx, "count", e.target.value)}
                      />
                    </td>
                    <td data-label="Marks Each">
                      <input
                        className="input"
                        type="number"
                        min={1}
                        max={25}
                        value={spec.marks_each}
                        onChange={(e) => updateTypeSpec(idx, "marks_each", e.target.value)}
                      />
                    </td>
                    <td className="bp-sub-cell" data-label="Subtotal">
                      <strong>{spec.count * spec.marks_each}</strong> Marks
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>

      {/* Right Configuration Column */}
      <div>
        <div className="card">
          <div className="card-header">
            <h2 className="card-title">
              <Send size={15} style={{ color: "var(--brand)" }} />
              Generate Paper
            </h2>
            <span className={`status-chip ${canGenerate ? "ok" : "warn"}`}>
              {canGenerate ? "Ready" : "Check Rules"}
            </span>
          </div>
          <div className="card-body">
            <div style={{ fontSize: "13px", color: "var(--ink-2)", marginBottom: 14 }}>
              <div>
                • Questions: <strong>{totalQuestions}</strong> (minimum 20 required)
              </div>
              <div>
                • Total Marks: <strong>{totalMarks}</strong>
              </div>
              <div>
                • Difficulty Sum: <strong>{diffSum}%</strong> (must equal 100%)
              </div>
              <div>
                • Topics Selected: <strong>{constraints.selected_chapters.length}</strong> of{" "}
                {chapters.length}
              </div>
            </div>

            <div style={{ display: "flex", justifyContent: "space-between", gap: 8 }}>
              <button type="button" className="btn btn-secondary" onClick={onBack}>
                ← Back
              </button>
              <button
                type="button"
                className="btn btn-primary"
                disabled={!canGenerate}
                onClick={onGenerate}
              >
                {loading ? "Generating..." : `Generate ${totalQuestions}-Q Paper`}
              </button>
            </div>
          </div>
        </div>

        <div className="card">
          <div className="card-header">
            <h2 className="card-title">Difficulty Distribution</h2>
            <span className={`status-chip ${diffSum === 100 ? "ok" : "warn"}`}>
              Sum: {diffSum}%
            </span>
          </div>
          <div className="card-body">
            <div className="diff-stack-bar" title="Easy / Medium / Hard ratio">
              <div
                className="diff-seg-easy"
                style={{ width: `${Math.min(100, constraints.difficulty_mix.easy_pct)}%` }}
              />
              <div
                className="diff-seg-medium"
                style={{ width: `${Math.min(100, constraints.difficulty_mix.medium_pct)}%` }}
              />
              <div
                className="diff-seg-hard"
                style={{ width: `${Math.min(100, constraints.difficulty_mix.hard_pct)}%` }}
              />
            </div>

            <div className="btn-row" style={{ marginBottom: 12 }}>
              {DIFFICULTY_PRESETS.map((preset) => (
                <button
                  key={preset.label}
                  type="button"
                  className="btn btn-sm btn-secondary"
                  onClick={() =>
                    setConstraints({
                      ...constraints,
                      difficulty_mix: {
                        easy_pct: preset.easy_pct,
                        medium_pct: preset.medium_pct,
                        hard_pct: preset.hard_pct,
                      },
                    })
                  }
                >
                  {preset.label}
                </button>
              ))}
            </div>

            <div className="grid-3">
              <div className="field" style={{ marginBottom: 0 }}>
                <label>Easy (%)</label>
                <input
                  className="input"
                  type="number"
                  min={0}
                  max={100}
                  value={constraints.difficulty_mix.easy_pct}
                  onChange={(e) => updateDifficulty("easy_pct", e.target.value)}
                />
              </div>
              <div className="field" style={{ marginBottom: 0 }}>
                <label>Medium (%)</label>
                <input
                  className="input"
                  type="number"
                  min={0}
                  max={100}
                  value={constraints.difficulty_mix.medium_pct}
                  onChange={(e) => updateDifficulty("medium_pct", e.target.value)}
                />
              </div>
              <div className="field" style={{ marginBottom: 0 }}>
                <label>Hard (%)</label>
                <input
                  className="input"
                  type="number"
                  min={0}
                  max={100}
                  value={constraints.difficulty_mix.hard_pct}
                  onChange={(e) => updateDifficulty("hard_pct", e.target.value)}
                />
              </div>
            </div>
          </div>
        </div>

        <div className="card">
          <div className="card-header">
            <h2 className="card-title">
              <FolderCheck size={15} style={{ color: "var(--brand)" }} />
              Topics ({constraints.selected_chapters.length}/{chapters.length})
            </h2>
            <button
              type="button"
              className="btn btn-sm btn-secondary"
              onClick={() =>
                setConstraints({
                  ...constraints,
                  selected_chapters: allChaptersSelected ? [] : chapters.map((c) => c.id),
                })
              }
            >
              {allChaptersSelected ? "Clear All" : "Select All"}
            </button>
          </div>
          <div className="card-body">
            <div className="checklist-box">
              {chapters.map((ch) => {
                const checked = constraints.selected_chapters.includes(ch.id);
                return (
                  <label key={ch.id}>
                    <input
                      type="checkbox"
                      checked={checked}
                      onChange={() => toggleChapter(ch.id)}
                    />
                    <span>{ch.title}</span>
                  </label>
                );
              })}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
