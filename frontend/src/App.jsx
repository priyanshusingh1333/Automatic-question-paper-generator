import React, { useCallback, useEffect, useState } from "react";
import {
  CheckCircle2,
  FileText,
  FolderOpen,
  History,
  Loader2,
  Plus,
  Printer,
  Sliders,
  Sparkles,
} from "lucide-react";
import {
  downloadExportFile,
  generatePaper,
  loadSampleCourse,
  parseCourseFile,
  parseCourseText,
} from "./api";
import {
  addHistoryEntry,
  clearAllHistory,
  loadHistory,
  removeHistoryEntry,
  updateHistoryPaper,
} from "./history";
import ConstraintsStep from "./components/ConstraintsStep";
import HistoryStep from "./components/HistoryStep";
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
  enforce_min_questions: true,
};

const LOADING_PIPELINES = {
  parse: [
    "Reading PDF / Image OCR",
    "Sorting & Grouping Topics",
    "Extracting Key Concepts",
  ],
  generate: [
    "Allocating Marks & Difficulty",
    "Generating Grounded Questions",
    "Verifying Answers & Rubrics",
  ],
};

export default function App() {
  const [step, setStep] = useState(1);
  const [ocrMode, setOcrMode] = useState("auto");
  const [loadingKind, setLoadingKind] = useState(null); // null | "parse" | "generate"
  const [loadingStage, setLoadingStage] = useState(0);
  const [loadingLabel, setLoadingLabel] = useState("");
  const [error, setError] = useState("");
  const [parsedDoc, setParsedDoc] = useState(null);
  const [constraints, setConstraints] = useState(DEFAULT_CONSTRAINTS);
  const [generatedPaper, setGeneratedPaper] = useState(null);
  const [historyItems, setHistoryItems] = useState(() => loadHistory());
  const [toasts, setToasts] = useState([]);
  const [ripples, setRipples] = useState([]);

  const loading = Boolean(loadingKind);

  useEffect(() => {
    const onPointerDown = (e) => {
      const id = `${Date.now()}-${Math.random().toString(36).slice(2, 6)}`;
      setRipples((prev) => [...prev.slice(-4), { id, x: e.clientX, y: e.clientY }]);
      setTimeout(() => {
        setRipples((prev) => prev.filter((r) => r.id !== id));
      }, 480);
    };
    window.addEventListener("pointerdown", onPointerDown);
    return () => window.removeEventListener("pointerdown", onPointerDown);
  }, []);

  const pushToast = useCallback((message, tone = "ok") => {
    const id = `${Date.now()}-${Math.random().toString(36).slice(2, 6)}`;
    setToasts((prev) => [...prev.slice(-2), { id, message, tone }]);
    setTimeout(() => {
      setToasts((prev) => prev.filter((t) => t.id !== id));
    }, 3200);
  }, []);

  useEffect(() => {
    if (!loadingKind) {
      setLoadingStage(0);
      return;
    }
    setLoadingStage(0);
    const t1 = setTimeout(() => setLoadingStage(1), 900);
    const t2 = setTimeout(() => setLoadingStage(2), 2400);
    return () => {
      clearTimeout(t1);
      clearTimeout(t2);
    };
  }, [loadingKind]);

  const recordParseHistory = (doc) => {
    const entry = {
      id: `parse-${Date.now()}-${Math.random().toString(36).slice(2, 7)}`,
      kind: "parse",
      title: doc.filename,
      subtitle: `${doc.pages_processed} ${doc.pages_processed === 1 ? "page" : "pages"} extracted`,
      summary: `${doc.chapters.length} Topics • ${doc.total_words} words`,
      mode: doc.extraction_method || "text",
      created_at: new Date().toISOString(),
      parsedDoc: doc,
      constraints: null,
      paper: null,
    };
    setHistoryItems((prev) => addHistoryEntry(prev, entry));
  };

  const recordPaperHistory = (paper, doc, usedConstraints) => {
    const entry = {
      id: paper.paper_id || `paper-${Date.now()}`,
      kind: "paper",
      title: paper.title,
      subtitle: `${paper.subject}${doc?.filename ? ` • ${doc.filename}` : ""}`,
      summary: `${paper.total_questions} Questions • ${paper.total_marks} Marks`,
      mode: paper.generation_mode || "grounded-nlp-engine",
      created_at: paper.created_at || new Date().toISOString(),
      parsedDoc: doc,
      constraints: usedConstraints,
      paper,
    };
    setHistoryItems((prev) => addHistoryEntry(prev, entry));
  };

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
    recordParseHistory(doc);
  };

  const handleUploadFile = async (files) => {
    setLoadingKind("parse");
    setLoadingLabel("Reading your document and organizing topics...");
    setError("");
    try {
      const doc = await parseCourseFile(files, { ocrMode });
      applyParsedDocument(doc);
      pushToast(`Organized ${doc.chapters.length} topics from ${doc.filename}`);
    } catch (err) {
      setError(err.message);
      pushToast(err.message, "err");
    } finally {
      setLoadingKind(null);
      setLoadingLabel("");
    }
  };

  const handleParseText = async (title, text) => {
    setLoadingKind("parse");
    setLoadingLabel("Segmenting and sorting pasted course material...");
    setError("");
    try {
      const doc = await parseCourseText(title, text);
      applyParsedDocument(doc);
      pushToast(`Organized ${doc.chapters.length} topics (${doc.total_words} words)`);
    } catch (err) {
      setError(err.message);
      pushToast(err.message, "err");
    } finally {
      setLoadingKind(null);
      setLoadingLabel("");
    }
  };

  const handleLoadSample = async (courseId = "nlp-llms", autoGenerate = false) => {
    setLoadingKind(autoGenerate ? "generate" : "parse");
    setLoadingLabel(
      autoGenerate
        ? "Building a complete 22-question sample paper..."
        : "Loading starter course material..."
    );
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
        recordPaperHistory(paper, doc, nextConstraints);
        setStep(3);
        pushToast(`Generated ${paper.total_questions}-question paper (${paper.total_marks} marks)`);
      } else {
        recordParseHistory(doc);
        setStep(1);
        pushToast(`Loaded ${subjectName} (${doc.chapters.length} topics)`);
      }
    } catch (err) {
      setError(err.message);
      pushToast(err.message, "err");
    } finally {
      setLoadingKind(null);
      setLoadingLabel("");
    }
  };

  const handleGenerate = async () => {
    if (!parsedDoc) return;
    setLoadingKind("generate");
    setLoadingLabel("Crafting exam questions, Bloom tags, and marking rubrics...");
    setError("");
    try {
      const paper = await generatePaper(parsedDoc.chapters, constraints);
      setGeneratedPaper(paper);
      recordPaperHistory(paper, parsedDoc, constraints);
      setStep(3);
      pushToast(`Generated ${paper.total_questions}-question paper`);
    } catch (err) {
      setError(err.message);
      pushToast(err.message, "err");
    } finally {
      setLoadingKind(null);
      setLoadingLabel("");
    }
  };

  const handleUpdatePaper = (updatedPaper) => {
    setGeneratedPaper(updatedPaper);
    setHistoryItems((prev) => updateHistoryPaper(prev, updatedPaper));
  };

  const handleOpenHistoryPaper = (item) => {
    if (item.parsedDoc) setParsedDoc(item.parsedDoc);
    if (item.constraints) setConstraints(item.constraints);
    if (item.paper) {
      setGeneratedPaper(item.paper);
      setError("");
      setStep(3);
      pushToast(`Opened "${item.title}"`);
    }
  };

  const handleReconfigureFromHistory = (item) => {
    if (item.parsedDoc) {
      setParsedDoc(item.parsedDoc);
      if (item.constraints) {
        setConstraints(item.constraints);
      } else {
        setConstraints((prev) => ({
          ...prev,
          subject: item.parsedDoc.filename
            .replace(/\s*\(\+\d+\s+more\)$/i, "")
            .replace(/\.(pdf|png|jpe?g|webp|bmp|tiff?|txt|md)$/i, ""),
          selected_chapters: item.parsedDoc.chapters.map((c) => c.id),
        }));
      }
      setError("");
      setStep(2);
      pushToast(`Loaded "${item.parsedDoc.filename}" into Blueprint`);
    }
  };

  const handleResetWorkspace = () => {
    setParsedDoc(null);
    setGeneratedPaper(null);
    setConstraints(DEFAULT_CONSTRAINTS);
    setError("");
    setStep(1);
    pushToast("Started a fresh workspace");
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
      pushToast(`Downloaded ${suffix}.pdf`);
    } catch (err) {
      setError(err.message);
      pushToast(err.message, "err");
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
      pushToast("Downloaded Markdown export");
    } catch (err) {
      setError(err.message);
      pushToast(err.message, "err");
    }
  };

  const pipelineStages = LOADING_PIPELINES[loadingKind] || [];

  return (
    <div>
      {/* Modern Glassmorphic Navbar */}
      <header className="navbar no-print">
        <div className="navbar-inner">
          <button
            type="button"
            className="brand-btn"
            onClick={() => setStep(1)}
            title="ExamCraft Home"
          >
            <span className="brand-mark">
              <Sparkles size={17} />
            </span>
            <span style={{ textAlign: "left" }}>
              <span className="brand-name">ExamCraft</span>
              <span className="brand-tag">Smart Question Paper Studio</span>
            </span>
          </button>

          <nav className="nav-pills" aria-label="Workspace navigation">
            <button
              type="button"
              className={`nav-pill ${step === 1 ? "active" : ""}`}
              onClick={() => setStep(1)}
            >
              <FolderOpen size={14} />
              <span>Upload</span>
            </button>
            <button
              type="button"
              className={`nav-pill ${step === 2 ? "active" : ""}`}
              disabled={!parsedDoc}
              onClick={() => setStep(2)}
            >
              <Sliders size={14} />
              <span>Blueprint</span>
            </button>
            <button
              type="button"
              className={`nav-pill ${step === 3 ? "active" : ""}`}
              disabled={!generatedPaper}
              onClick={() => setStep(3)}
            >
              <FileText size={14} />
              <span>Paper</span>
            </button>
            <button
              type="button"
              className={`nav-pill ${step === 4 ? "active" : ""}`}
              onClick={() => setStep(4)}
            >
              <History size={14} />
              <span>History</span>
              {historyItems.length > 0 && <span className="nav-count">{historyItems.length}</span>}
            </button>
          </nav>

          <div className="nav-right">
            <button
              type="button"
              className="btn btn-sm btn-secondary"
              onClick={handleResetWorkspace}
            >
              <Plus size={14} /> New Paper
            </button>
            {generatedPaper && (
              <button
                type="button"
                className="btn btn-sm btn-secondary hide-sm"
                onClick={() => window.print()}
              >
                <Printer size={14} /> Print
              </button>
            )}
          </div>
        </div>
      </header>

      <main className="page-shell">
        {step === 1 && !loading && (
          <section className="hero-banner no-print">
            <div>
              <h1 className="hero-title">
                Turn any syllabus into a{" "}
                <span className="hero-gradient">verified exam paper</span>
              </h1>
              <p className="hero-sub">
                Upload PDFs, scanned notes, or images. Topics are sorted automatically and every
                question ships with Bloom&apos;s tags, answer keys, and source excerpts.
              </p>
            </div>
            <button
              type="button"
              className="btn btn-primary"
              onClick={() => handleLoadSample("nlp-llms", true)}
              disabled={loading}
            >
              <Sparkles size={15} />
              Instant 22-Q Demo Paper
            </button>
          </section>
        )}

        {/* Animated Multi-Stage Waiting Experience */}
        {loading && (
          <div className="waiting-card no-print">
            <div className="waiting-top">
              <div style={{ display: "flex", alignItems: "center", gap: 14 }}>
                <div className="waiting-orb">
                  <Loader2 size={20} style={{ animation: "spin 0.95s linear infinite" }} />
                </div>
                <div>
                  <div style={{ fontWeight: 700, fontSize: 15, color: "var(--ink)" }}>
                    {loadingLabel || "Processing your request..."}
                  </div>
                  <div style={{ fontSize: 12.5, color: "var(--muted)" }}>
                    Analyzing your course material and verifying every question
                  </div>
                </div>
              </div>
              <span className="status-chip brand">Working...</span>
            </div>

            <div className="waiting-stages">
              {pipelineStages.map((stageText, idx) => {
                const stateClass =
                  idx < loadingStage ? "done" : idx === loadingStage ? "active" : "";
                return (
                  <div key={stageText} className={`stage-pill ${stateClass}`}>
                    {idx < loadingStage ? (
                      <CheckCircle2 size={15} />
                    ) : (
                      <Loader2
                        size={14}
                        style={
                          idx === loadingStage
                            ? { animation: "spin 1s linear infinite" }
                            : { opacity: 0.4 }
                        }
                      />
                    )}
                    <span>{stageText}</span>
                  </div>
                );
              })}
            </div>

            <div className="skeleton-row">
              <div className="skeleton-bar" />
              <div className="skeleton-bar" />
              <div className="skeleton-bar" />
            </div>
          </div>
        )}

        {error && <div className="notice notice-error no-print">{error}</div>}

        <div key={step} className="anim-page">
          {step === 1 && (
            <UploadStep
              parsedDoc={parsedDoc}
              loading={loading}
              ocrMode={ocrMode}
              setOcrMode={setOcrMode}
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
              loading={loading}
              onBack={() => setStep(1)}
              onGenerate={handleGenerate}
            />
          )}

          {step === 3 && generatedPaper && (
            <PaperWorkspace
              paper={generatedPaper}
              setPaper={handleUpdatePaper}
              onBackToConstraints={() => setStep(2)}
              onExportPdf={handleExportPdf}
              onExportMarkdown={handleExportMarkdown}
              onNotify={pushToast}
            />
          )}

          {step === 4 && (
            <HistoryStep
              historyItems={historyItems}
              onOpenPaper={handleOpenHistoryPaper}
              onReconfigure={handleReconfigureFromHistory}
              onDeleteEntry={(id) => {
                setHistoryItems((prev) => removeHistoryEntry(prev, id));
                pushToast("Removed item from history");
              }}
              onClearHistory={() => {
                setHistoryItems(clearAllHistory());
                pushToast("Cleared all history");
              }}
              onGoToUpload={() => setStep(1)}
            />
          )}
        </div>
      </main>

      <footer className="app-footer no-print">
        <span>
          <strong>ExamCraft</strong> — Smart Question Paper Studio
        </span>
        <span>Create verified exam papers, answer keys, and rubrics in seconds</span>
      </footer>

      {/* Floating Animated Toasts */}
      {toasts.length > 0 && (
        <div className="toast-stack no-print" role="status" aria-live="polite">
          {toasts.map((t) => (
            <div key={t.id} className={`toast-item ${t.tone}`}>
              <CheckCircle2 size={15} />
              <span>{t.message}</span>
              <span className="toast-progress" />
            </div>
          ))}
        </div>
      )}

      {/* Global Glass Click Ripples for Pointer Surfing */}
      {ripples.map((r) => (
        <span
          key={r.id}
          className="click-ripple-ring no-print"
          style={{ left: r.x, top: r.y }}
        />
      ))}
    </div>
  );
}
