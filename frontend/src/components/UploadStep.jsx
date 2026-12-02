import React, { useRef, useState } from "react";
import {
  BookOpen,
  ChevronsDownUp,
  FileText,
  FolderUp,
  Image as ImageIcon,
  Loader2,
  Sparkles,
  Tag,
  Upload,
} from "lucide-react";

const DEMO_PRESETS = [
  { id: "nlp-llms", label: "NLP & LLMs (CS-402)" },
  { id: "operating-systems", label: "Operating Systems (CS-301)" },
  { id: "dbms", label: "Database Systems (CS-304)" },
];

export default function UploadStep({
  parsedDoc,
  loading,
  ocrMode,
  setOcrMode,
  onUploadFile,
  onParseText,
  onLoadSample,
  onProceed,
}) {
  const fileInputRef = useRef(null);
  const [dragging, setDragging] = useState(false);
  const [selectedNames, setSelectedNames] = useState([]);
  const [selectedDemo, setSelectedDemo] = useState("nlp-llms");
  const [textTitle, setTextTitle] = useState("Course Notes");
  const [rawText, setRawText] = useState("");
  const [expandedIds, setExpandedIds] = useState({});

  const handleFiles = (fileList) => {
    if (fileList && fileList.length > 0) {
      const files = Array.from(fileList);
      setSelectedNames(files.map((f) => f.name));
      onUploadFile(files);
    }
  };

  const toggleChapter = (id) => {
    setExpandedIds((prev) => ({ ...prev, [id]: !prev[id] }));
  };

  const allExpanded =
    parsedDoc?.chapters?.length > 0 &&
    parsedDoc.chapters.every((ch) => Boolean(expandedIds[ch.id]));

  const toggleExpandAll = () => {
    if (!parsedDoc?.chapters) return;
    if (allExpanded) {
      setExpandedIds({});
    } else {
      const next = {};
      for (const ch of parsedDoc.chapters) next[ch.id] = true;
      setExpandedIds(next);
    }
  };

  const maxChapterWords = parsedDoc?.chapters?.length
    ? Math.max(...parsedDoc.chapters.map((c) => c.word_count || 1))
    : 1;

  return (
    <div className="grid-2">
      {/* Left Upload & Paste Column */}
      <div>
        <div className="card">
          <div className="card-header">
            <h2 className="card-title">
              <FolderUp size={17} style={{ color: "var(--brand)" }} />
              Course Material Upload
            </h2>
            <button
              type="button"
              className="btn btn-sm btn-primary"
              onClick={() => onLoadSample(selectedDemo, true)}
              disabled={loading}
            >
              <Sparkles size={14} />
              Generate Demo Paper
            </button>
          </div>

          <div className="card-body">
            <div className="preset-strip">
              <span style={{ fontSize: "11.5px", fontWeight: 700, color: "var(--muted)" }}>
                TRY A SAMPLE:
              </span>
              {DEMO_PRESETS.map((demo) => (
                <button
                  key={demo.id}
                  type="button"
                  className={`btn btn-sm ${selectedDemo === demo.id ? "btn-primary" : "btn-secondary"}`}
                  disabled={loading}
                  onClick={() => {
                    setSelectedDemo(demo.id);
                    onLoadSample(demo.id, false);
                  }}
                >
                  {demo.label}
                </button>
              ))}
            </div>

            <div
              className={`dropzone ${dragging ? "dragging" : ""}`}
              onClick={() => !loading && fileInputRef.current?.click()}
              onDragOver={(e) => {
                e.preventDefault();
                setDragging(true);
              }}
              onDragLeave={() => setDragging(false)}
              onDrop={(e) => {
                e.preventDefault();
                setDragging(false);
                if (!loading) {
                  handleFiles(e.dataTransfer.files);
                }
              }}
            >
              {loading ? (
                <>
                  <Loader2
                    size={28}
                    style={{
                      color: "var(--brand)",
                      marginBottom: 8,
                      animation: "spin 1s linear infinite",
                    }}
                  />
                  <div style={{ fontWeight: 700, marginBottom: 4 }}>
                    Extracting{" "}
                    {selectedNames.length > 1
                      ? `${selectedNames.length} files`
                      : selectedNames[0] || "file"}
                    ...
                  </div>
                  <div style={{ fontSize: "12.5px", color: "var(--muted)" }}>
                    Analyzing pages and organizing topics...
                  </div>
                </>
              ) : (
                <>
                  <div
                    className="dropzone-float"
                    style={{ display: "flex", justifyContent: "center", gap: 12, marginBottom: 10 }}
                  >
                    <Upload size={26} style={{ color: "var(--brand)" }} />
                    <ImageIcon size={26} style={{ color: "var(--brand-3)" }} />
                  </div>
                  <div style={{ fontWeight: 700, fontSize: "15.5px", marginBottom: 6 }}>
                    Drop PDF, Images, or Notes here
                  </div>
                  <div style={{ marginBottom: 10 }}>
                    <span className="btn btn-sm btn-secondary">Browse Files</span>
                  </div>
                  <div style={{ fontSize: "12.5px", color: "var(--muted)" }}>
                    Text &amp; Scanned <code>.pdf</code> • Page photos{" "}
                    <code>.png, .jpg, .webp</code> • <code>.txt, .md</code>
                  </div>
                </>
              )}
              <input
                ref={fileInputRef}
                type="file"
                multiple
                accept=".pdf,.png,.jpg,.jpeg,.webp,.bmp,.tif,.tiff,.txt,.md"
                style={{ display: "none" }}
                onChange={(e) => {
                  handleFiles(e.target.files);
                  e.target.value = "";
                }}
              />
            </div>

            <div
              style={{
                marginTop: 14,
                padding: "12px 14px",
                borderRadius: 12,
                background: "var(--bg)",
                border: "1px solid var(--border)",
              }}
            >
              <div className="field" style={{ marginBottom: 6 }}>
                <label>Document Reading Mode</label>
                <select
                  className="select"
                  value={ocrMode}
                  onChange={(e) => setOcrMode(e.target.value)}
                  disabled={loading}
                >
                  <option value="auto">
                    Standard — Fast Text &amp; Scan Extraction (Recommended)
                  </option>
                  <option value="ocr">
                    Deep Scan — Enhanced Reading for Scanned Pages &amp; Photos
                  </option>
                </select>
              </div>
              <div style={{ fontSize: "12px", color: "var(--muted)" }}>
                Automatically preserves course text while organizing topics and key concepts cleanly.
              </div>
            </div>
          </div>
        </div>

        <div className="card">
          <div className="card-header">
            <h2 className="card-title">
              <FileText size={16} style={{ color: "var(--brand)" }} />
              Paste Course Notes
            </h2>
            <span className="status-chip">
              {rawText.trim().split(/\s+/).filter(Boolean).length} words
            </span>
          </div>
          <div className="card-body">
            <div className="field">
              <label>Course / Module Title</label>
              <input
                className="input"
                value={textTitle}
                onChange={(e) => setTextTitle(e.target.value)}
                placeholder="Course or module title"
              />
            </div>
            <div className="field">
              <label>Course Content</label>
              <textarea
                className="textarea"
                value={rawText}
                onChange={(e) => setRawText(e.target.value)}
                placeholder="Paste chapters, lecture notes, or syllabus excerpts (at least 15 words)..."
              />
            </div>
            <button
              type="button"
              className="btn"
              disabled={loading || rawText.trim().split(/\s+/).filter(Boolean).length < 15}
              onClick={() => onParseText(textTitle, rawText)}
            >
              <FileText size={15} />
              Parse Pasted Material
            </button>
          </div>
        </div>
      </div>

      {/* Right Topics & Concepts Inspector */}
      <div>
        <div className="card">
          <div className="card-header">
            <h2 className="card-title">
              <Tag size={16} style={{ color: "var(--brand)" }} />
              Sorted Topics &amp; Concepts
            </h2>
            <div className="btn-row">
              {parsedDoc && (
                <>
                  <button
                    type="button"
                    className="btn btn-sm btn-secondary"
                    onClick={toggleExpandAll}
                  >
                    <ChevronsDownUp size={13} />
                    {allExpanded ? "Collapse" : "Expand All"}
                  </button>
                  <span className="status-chip ok">
                    {parsedDoc.chapters.length} Topics • {parsedDoc.total_words}w
                  </span>
                </>
              )}
            </div>
          </div>

          <div className="card-body">
            {!parsedDoc ? (
              <div className="notice notice-info" style={{ marginBottom: 0 }}>
                Upload a <strong>PDF</strong>, <strong>Image(s)</strong>, paste notes, or pick a{" "}
                <strong>Sample Course</strong> to inspect sorted topics and extracted concepts.
              </div>
            ) : (
              <>
                <div
                  style={{
                    display: "flex",
                    flexWrap: "wrap",
                    justifyContent: "space-between",
                    alignItems: "center",
                    gap: 8,
                    fontSize: "12.5px",
                    color: "var(--ink-2)",
                    marginBottom: 12,
                  }}
                >
                  <span>
                    Source: <strong>{parsedDoc.filename}</strong> ({parsedDoc.pages_processed}{" "}
                    {parsedDoc.pages_processed === 1 ? "page" : "pages"})
                  </span>
                  <span className="status-chip ok">Ready</span>
                </div>

                {parsedDoc.warnings && parsedDoc.warnings.length > 0 && (
                  <div className="notice notice-warning">{parsedDoc.warnings.join(" ")}</div>
                )}

                <div className="chapter-list">
                  {parsedDoc.chapters.map((ch, idx) => {
                    const isOpen = Boolean(expandedIds[ch.id]);
                    const ratioPct = Math.max(
                      12,
                      Math.round((ch.word_count / maxChapterWords) * 100)
                    );
                    return (
                      <div
                        key={ch.id}
                        className="chapter-item anim-card"
                        style={{ animationDelay: `${Math.min(idx * 45, 280)}ms` }}
                      >
                        <div
                          style={{
                            display: "flex",
                            justifyContent: "space-between",
                            alignItems: "center",
                            gap: 8,
                          }}
                        >
                          <h4>
                            <BookOpen
                              size={14}
                              style={{
                                verticalAlign: "middle",
                                marginRight: 6,
                                color: "var(--brand)",
                              }}
                            />
                            {ch.title}
                          </h4>
                          <button
                            type="button"
                            className="btn btn-sm btn-secondary"
                            onClick={() => toggleChapter(ch.id)}
                          >
                            {isOpen ? "Hide" : `${ch.word_count}w`}
                          </button>
                        </div>
                        <div className="bar-track" style={{ height: 4, marginTop: 8 }}>
                          <div className="bar-fill" style={{ width: `${ratioPct}%` }} />
                        </div>
                        <div className="concept-tags">
                          {ch.key_concepts.slice(0, 6).map((concept) => (
                            <span key={concept} className="tag">
                              {concept}
                            </span>
                          ))}
                        </div>
                        {isOpen && (
                          <div
                            style={{
                              marginTop: 10,
                              fontSize: "12.5px",
                              color: "var(--ink-2)",
                              lineHeight: 1.55,
                              whiteSpace: "pre-line",
                              borderTop: "1px solid var(--border)",
                              paddingTop: 8,
                            }}
                          >
                            {ch.content.slice(0, 750)}
                            {ch.content.length > 750 ? "..." : ""}
                          </div>
                        )}
                      </div>
                    );
                  })}
                </div>

                <div style={{ marginTop: 16, display: "flex", justifyContent: "flex-end" }}>
                  <button type="button" className="btn btn-primary" onClick={onProceed}>
                    Continue to Exam Blueprint →
                  </button>
                </div>
              </>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
