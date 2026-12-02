import React from "react";
import { AlertTriangle, CheckCircle2, Cpu, RefreshCw, Sliders } from "lucide-react";

const DIFFICULTY_PRESETS = [
  { label: "Balanced (30 / 45 / 25)", easy_pct: 30, medium_pct: 45, hard_pct: 25 },
  { label: "Foundational (50 / 35 / 15)", easy_pct: 50, medium_pct: 35, hard_pct: 15 },
  { label: "Rigorous (20 / 40 / 40)", easy_pct: 20, medium_pct: 40, hard_pct: 40 },
];

export default function ConstraintsStep({
  chapters,
  constraints,
  setConstraints,
  llmStatus,
  onRefreshLlmStatus,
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

  return (
    <div className="grid-2">
      <div>
        <div className="card">
          <div className="card-title">
            <span>
              <Sliders size={17} style={{ verticalAlign: "middle", marginRight: 8 }} />
              Exam Structure & Marks Blueprint
            </span>
            <span className={`pill ${totalQuestions >= 20 ? "ok" : "warn"}`}>
              {totalQuestions >= 20 ? (
                <>
                  <CheckCircle2 size={14} /> {totalQuestions} Questions ({totalMarks} Marks)
                </>
              ) : (
                <>
                  <AlertTriangle size={14} /> {totalQuestions}/20 Minimum Questions
                </>
              )}
            </span>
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
            <label>General Instructions</label>
            <input
              className="input"
              value={constraints.instructions}
              onChange={(e) => setConstraints({ ...constraints, instructions: e.target.value })}
            />
          </div>

          <table className="table">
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
                  <td>
                    <strong>{spec.question_type}</strong>
                  </td>
                  <td>
                    <input
                      className="input"
                      type="number"
                      min={0}
                      max={60}
                      value={spec.count}
                      onChange={(e) => updateTypeSpec(idx, "count", e.target.value)}
                    />
                  </td>
                  <td>
                    <input
                      className="input"
                      type="number"
                      min={1}
                      max={25}
                      value={spec.marks_each}
                      onChange={(e) => updateTypeSpec(idx, "marks_each", e.target.value)}
                    />
                  </td>
                  <td>{spec.count * spec.marks_each} Marks</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      <div>
        <div className="card">
          <div className="card-title">
            <span>Difficulty Mix & Chapter Scope</span>
            <span className={`pill ${diffSum === 100 ? "ok" : "warn"}`}>
              Sum: {diffSum}%
            </span>
          </div>

          <div className="btn-row" style={{ marginBottom: 12 }}>
            {DIFFICULTY_PRESETS.map((preset) => (
              <button
                key={preset.label}
                type="button"
                className="btn btn-sm"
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
            <div className="field">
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
            <div className="field">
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
            <div className="field">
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

          <div style={{ marginTop: 12 }}>
            <div
              style={{
                display: "flex",
                justifyContent: "space-between",
                alignItems: "center",
                marginBottom: 8,
              }}
            >
              <span style={{ fontSize: "0.84rem", fontWeight: 600, color: "#94a3b8" }}>
                Included Chapters ({constraints.selected_chapters.length}/{chapters.length})
              </span>
              <div className="btn-row">
                <button
                  type="button"
                  className="btn btn-sm"
                  onClick={() =>
                    setConstraints({
                      ...constraints,
                      selected_chapters: chapters.map((c) => c.id),
                    })
                  }
                >
                  Select All
                </button>
              </div>
            </div>
            <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
              {chapters.map((ch) => {
                const checked = constraints.selected_chapters.includes(ch.id);
                return (
                  <label
                    key={ch.id}
                    style={{
                      display: "flex",
                      alignItems: "center",
                      gap: 10,
                      padding: "8px 10px",
                      borderRadius: 8,
                      background: "var(--surface-2)",
                      border: "1px solid var(--border)",
                      cursor: "pointer",
                      fontSize: "0.86rem",
                    }}
                  >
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

        <div className="card">
          <div className="card-title">
            <span>
              <Cpu size={17} style={{ verticalAlign: "middle", marginRight: 8 }} />
              Generation Engine Configuration
            </span>
            <button
              type="button"
              className="btn btn-sm"
              onClick={onRefreshLlmStatus}
              disabled={loading}
              title="Re-check local Ollama models"
            >
              <RefreshCw size={13} /> Refresh
            </button>
          </div>

          <div className="field">
            <label>Generation Engine</label>
            <select
              className="select"
              value={constraints.llm_provider || "fallback"}
              onChange={(e) => {
                const nextProvider = e.target.value;
                setConstraints({
                  ...constraints,
                  llm_provider: nextProvider,
                  use_gemini: nextProvider === "gemini",
                  local_base_url:
                    nextProvider === "openai_compatible" &&
                    constraints.local_base_url === "http://127.0.0.1:11434"
                      ? "http://127.0.0.1:1234"
                      : nextProvider === "ollama" &&
                        constraints.local_base_url === "http://127.0.0.1:1234"
                      ? "http://127.0.0.1:11434"
                      : constraints.local_base_url,
                });
              }}
            >
              <option value="fallback">
                Built-in Grounded NLP Engine (Instant, Offline, No API Key)
              </option>
              <option value="ollama">
                Local Ollama LLM (Optional, Slower, No API Key)
              </option>
              <option value="openai_compatible">
                Local OpenAI-Compatible Server (LM Studio / llama.cpp)
              </option>
              <option value="gemini">
                Google Gemini Cloud API (Requires API Key)
              </option>
            </select>
          </div>

          {(constraints.llm_provider || "fallback") === "ollama" && (
            <div
              style={{
                padding: 12,
                borderRadius: 8,
                background: "var(--surface-2)",
                border: "1px solid var(--border)",
                marginBottom: 10,
              }}
            >
              <div
                style={{
                  display: "flex",
                  justifyContent: "space-between",
                  alignItems: "center",
                  marginBottom: 10,
                  gap: 8,
                }}
              >
                <span style={{ fontSize: "0.84rem", color: "#cbd5e1" }}>Ollama Server Status</span>
                <span
                  className={`pill ${
                    llmStatus?.ollama_running && llmStatus?.installed_models?.length
                      ? "ok"
                      : "warn"
                  }`}
                >
                  {llmStatus?.ollama_running
                    ? llmStatus.installed_models.length
                      ? `Online • ${llmStatus.installed_models.length} model(s)`
                      : "Online • No models pulled yet"
                    : "Offline (will auto-fallback to Grounded NLP)"}
                </span>
              </div>

              <div className="grid-2" style={{ gap: 10 }}>
                <div className="field" style={{ marginBottom: 0 }}>
                  <label>Local Model</label>
                  {llmStatus?.installed_models?.length ? (
                    <select
                      className="select"
                      value={constraints.local_model || llmStatus.recommended_model || ""}
                      onChange={(e) =>
                        setConstraints({ ...constraints, local_model: e.target.value })
                      }
                    >
                      {llmStatus.installed_models.map((m) => (
                        <option key={m} value={m}>
                          {m}
                        </option>
                      ))}
                    </select>
                  ) : (
                    <input
                      className="input"
                      value={constraints.local_model}
                      onChange={(e) =>
                        setConstraints({ ...constraints, local_model: e.target.value })
                      }
                      placeholder="e.g. qwen2.5vl:3b or qwen2.5:3b"
                    />
                  )}
                </div>

                <div className="field" style={{ marginBottom: 0 }}>
                  <label>Ollama Base URL</label>
                  <input
                    className="input"
                    value={constraints.local_base_url}
                    onChange={(e) =>
                      setConstraints({ ...constraints, local_base_url: e.target.value })
                    }
                    placeholder="http://127.0.0.1:11434"
                  />
                </div>
              </div>

              {(!llmStatus?.ollama_running || !llmStatus?.installed_models?.length) && (
                <div style={{ fontSize: "0.78rem", color: "#94a3b8", marginTop: 8 }}>
                  If Ollama is offline or has no model, generation automatically falls back to the
                  built-in Grounded NLP engine so you can still generate papers immediately.
                </div>
              )}
            </div>
          )}

          {constraints.llm_provider === "openai_compatible" && (
            <div className="grid-2" style={{ gap: 10, marginBottom: 10 }}>
              <div className="field" style={{ marginBottom: 0 }}>
                <label>Local Server URL (LM Studio / llama.cpp)</label>
                <input
                  className="input"
                  value={constraints.local_base_url}
                  onChange={(e) =>
                    setConstraints({ ...constraints, local_base_url: e.target.value })
                  }
                  placeholder="http://127.0.0.1:1234"
                />
              </div>
              <div className="field" style={{ marginBottom: 0 }}>
                <label>Model ID</label>
                <input
                  className="input"
                  value={constraints.local_model}
                  onChange={(e) =>
                    setConstraints({ ...constraints, local_model: e.target.value })
                  }
                  placeholder="local-model"
                />
              </div>
            </div>
          )}

          {constraints.llm_provider === "gemini" && (
            <div className="field">
              <label>Gemini API Key (leave empty to use server GEMINI_API_KEY env)</label>
              <input
                className="input"
                type="password"
                value={constraints.api_key}
                onChange={(e) => setConstraints({ ...constraints, api_key: e.target.value })}
                placeholder="AIza..."
              />
            </div>
          )}

          <div
            style={{
              display: "flex",
              justifyContent: "space-between",
              alignItems: "center",
              marginTop: 14,
              gap: 10,
            }}
          >
            <button type="button" className="btn" onClick={onBack}>
              ← Back to Material
            </button>
            <button
              type="button"
              className="btn btn-primary"
              disabled={!canGenerate}
              onClick={onGenerate}
            >
              {loading ? "Generating Paper..." : `Generate ${totalQuestions}-Question Paper`}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
