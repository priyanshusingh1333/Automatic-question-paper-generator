import React, { useCallback, useEffect, useState } from "react";
import { BookCheck, CheckCircle2, Cpu, Sparkles } from "lucide-react";
import {
  checkHealth,
  downloadExportFile,
  generatePaper,
  getLlmStatus,
  loadSampleCourse,
  parseCourseFile,
  parseCourseText,
} from "./api";
import ConstraintsStep from "./components/ConstraintsStep";
import PaperWorkspace from "./components/PaperWorkspace";
import UploadStep from "./components/UploadStep";

const DEFAULT_CONSTRAINTS = {
  title: "End-Semester Examination",
  subject: "Natural Language Processing & Large Language Models",
  duration_minutes: 180,
  instructions:
    "All questions are compulsory. Figures to the right indicate full marks. Support answers with concepts from the course material.",
  question_types: [
    { question_type: "MCQ", count: 8, marks_each: 1 },
    { question_type: "True/False", count: 4, marks_each: 1 },
    { question_type: "Fill in the Blank", count: 4, marks_each: 2 },
    { question_type: "Short Answer", count: 4, marks_each: 5 },
    { question_type: "Long Answer", count: 2, marks_each: 10 },
  ],
  difficulty_mix: { easy_pct: 30, medium_pct: 45, hard_pct: 25 },
  selected_chapters: [],
  llm_provider: "fallback",
  local_base_url: "http://127.0.0.1:11434",
  local_model: "",
  use_gemini: false,
  gemini_model: "gemini-2.5-flash",
  api_key: "",
  enforce_min_questions: true,
};

export default function App() {
  const [step, setStep] = useState(1);
  const [backendOnline, setBackendOnline] = useState(false);
  const [llmStatus, setLlmStatus] = useState(null);
  const [ocrMode, setOcrMode] = useState("auto");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [parsedDoc, setParsedDoc] = useState(null);
  const [constraints, setConstraints] = useState(DEFAULT_CONSTRAINTS);
  const [generatedPaper, setGeneratedPaper] = useState(null);

  const refreshLlmStatus = useCallback(async (baseUrl) => {
    try {
      const status = await getLlmStatus(baseUrl);
      setLlmStatus(status);
      setConstraints((prev) => {
        if (
          prev.llm_provider === "ollama" &&
          (!prev.local_model ||
            (status.installed_models.length > 0 &&
              !status.installed_models.includes(prev.local_model)))
        ) {
          return {
            ...prev,
            local_model: status.recommended_model || "",
          };
        }
        return prev;
      });
    } catch {
      setLlmStatus(null);
    }
  }, []);

  useEffect(() => {
    checkHealth()
      .then(() => {
        setBackendOnline(true);
        refreshLlmStatus();
      })
      .catch(() => setBackendOnline(false));
  }, [refreshLlmStatus]);

  const applyParsedDocument = (doc) => {
    setParsedDoc(doc);
    setConstraints((prev) => ({
      ...prev,
      subject: doc.filename
        .replace(/\s*\(\+\d+\s+more\)$/i, "")
        .replace(/\.(pdf|png|jpe?g|webp|bmp|tiff?|txt|md)$/i, ""),
      selected_chapters: doc.chapters.map((c) => c.id),
    }));
    setError("");
  };

  const handleUploadFile = async (files) => {
    setLoading(true);
    setError("");
    try {
      const doc = await parseCourseFile(files, {
        ocrMode,
        localBaseUrl: constraints.local_base_url,
        localModel: llmStatus?.recommended_vision_model || constraints.local_model,
      });
      applyParsedDocument(doc);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleParseText = async (title, text) => {
    setLoading(true);
    setError("");
    try {
      const doc = await parseCourseText(title, text);
      applyParsedDocument(doc);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleLoadSample = async (courseId = "nlp-llms", autoGenerate = false) => {
    setLoading(true);
    setError("");
    try {
      const doc = await loadSampleCourse(courseId);
      const subjectName = doc.filename
        .replace(/\s*\(\+\d+\s+more\)$/i, "")
        .replace(/\.(pdf|png|jpe?g|webp|bmp|tiff?|txt|md)$/i, "");
      const nextConstraints = {
        ...constraints,
        subject: subjectName,
        selected_chapters: doc.chapters.map((c) => c.id),
      };
      setParsedDoc(doc);
      setConstraints(nextConstraints);
      if (autoGenerate) {
        const paper = await generatePaper(doc.chapters, nextConstraints);
        setGeneratedPaper(paper);
        setStep(3);
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleGenerate = async () => {
    if (!parsedDoc) return;
    setLoading(true);
    setError("");
    try {
      const paper = await generatePaper(parsedDoc.chapters, constraints);
      setGeneratedPaper(paper);
      setStep(3);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleExportPdf = async (options, suffix) => {
    if (!generatedPaper) return;
    try {
      await downloadExportFile(
        "/export/pdf",
        generatedPaper,
        options,
        `${generatedPaper.paper_id}-${suffix}.pdf`
      );
    } catch (err) {
      setError(err.message);
    }
  };

  const handleExportMarkdown = async (options) => {
    if (!generatedPaper) return;
    try {
      await downloadExportFile(
        "/export/markdown",
        generatedPaper,
        options,
        `${generatedPaper.paper_id}.md`
      );
    } catch (err) {
      setError(err.message);
    }
  };

  return (
    <div className="app-shell">
      <header className="topbar no-print">
        <div className="brand">
          <h1>
            <BookCheck
              size={22}
              style={{ verticalAlign: "middle", marginRight: 8, color: "#a78bfa" }}
            />
            Automatic Question Paper Generator
          </h1>
          <p>
            Upload course material, enforce exam constraints, and export a Bloom-tagged paper with
            grounded answer keys.
          </p>
        </div>
        <div className="status-pills">
          <span className={`pill ${backendOnline ? "ok" : "warn"}`}>
            <CheckCircle2 size={14} />
            {backendOnline ? "FastAPI Engine Online" : "Backend Offline"}
          </span>
          <span className="pill ok">
            <Sparkles size={14} />
            {constraints.llm_provider === "fallback"
              ? "Grounded NLP Engine (Instant)"
              : constraints.llm_provider === "ollama"
              ? `Ollama: ${constraints.local_model || llmStatus?.recommended_model || "Auto"}`
              : constraints.llm_provider === "openai_compatible"
              ? "Local OpenAI Server"
              : "Gemini Cloud API"}
          </span>
        </div>
      </header>

      <nav className="stepper no-print">
        <button
          type="button"
          className={`step-btn ${step === 1 ? "active" : ""}`}
          onClick={() => setStep(1)}
        >
          <span className="step-num">1</span>
          <div>
            <div style={{ fontWeight: 600 }}>Course Material</div>
            <div style={{ fontSize: "0.78rem", color: "#94a3b8" }}>
              {parsedDoc ? `${parsedDoc.chapters.length} chapters parsed` : "Upload PDF, Image, or text"}
            </div>
          </div>
        </button>

        <button
          type="button"
          className={`step-btn ${step === 2 ? "active" : ""}`}
          disabled={!parsedDoc}
          onClick={() => setStep(2)}
        >
          <span className="step-num">2</span>
          <div>
            <div style={{ fontWeight: 600 }}>Exam Constraints</div>
            <div style={{ fontSize: "0.78rem", color: "#94a3b8" }}>
              Marks, difficulty, types, chapters
            </div>
          </div>
        </button>

        <button
          type="button"
          className={`step-btn ${step === 3 ? "active" : ""}`}
          disabled={!generatedPaper}
          onClick={() => setStep(3)}
        >
          <span className="step-num">3</span>
          <div>
            <div style={{ fontWeight: 600 }}>Paper & Answer Key</div>
            <div style={{ fontSize: "0.78rem", color: "#94a3b8" }}>
              {generatedPaper
                ? `${generatedPaper.total_questions} Qs • ${generatedPaper.total_marks} Marks`
                : "Edit & export PDF / MD"}
            </div>
          </div>
        </button>
      </nav>

      {error && <div className="error-banner no-print">{error}</div>}

      {step === 1 && (
        <UploadStep
          parsedDoc={parsedDoc}
          loading={loading}
          ocrMode={ocrMode}
          setOcrMode={setOcrMode}
          llmStatus={llmStatus}
          onUploadFile={handleUploadFile}
          onParseText={handleParseText}
          onLoadSample={handleLoadSample}
          onProceed={() => setStep(2)}
        />
      )}

      {step === 2 && parsedDoc && (
        <ConstraintsStep
          chapters={parsedDoc.chapters}
          constraints={constraints}
          setConstraints={setConstraints}
          llmStatus={llmStatus}
          onRefreshLlmStatus={() => refreshLlmStatus(constraints.local_base_url)}
          loading={loading}
          onBack={() => setStep(1)}
          onGenerate={handleGenerate}
        />
      )}

      {step === 3 && generatedPaper && (
        <PaperWorkspace
          paper={generatedPaper}
          setPaper={setGeneratedPaper}
          onBackToConstraints={() => setStep(2)}
          onExportPdf={handleExportPdf}
          onExportMarkdown={handleExportMarkdown}
        />
      )}
    </div>
  );
}
