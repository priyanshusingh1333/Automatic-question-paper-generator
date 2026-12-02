import React, { useRef, useState } from "react";
import { BookOpen, FileText, Image as ImageIcon, Loader2, Sparkles, Upload } from "lucide-react";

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
  llmStatus,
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
  const [expandedChapter, setExpandedChapter] = useState(null);

  const handleFiles = (fileList) => {
    if (fileList && fileList.length > 0) {
      const files = Array.from(fileList);
      setSelectedNames(files.map((f) => f.name));
      onUploadFile(files);
    }
  };

  const hasVisionModel = Boolean(llmStatus?.ollama_running && llmStatus?.recommended_vision_model);

  return (
    <div className="grid-2">
      <div>
        <div className="card">
          <div className="card-title">
            <span>Upload Course Material (PDF or Image)</span>
            <button
              type="button"
              className="btn btn-sm btn-primary"
              onClick={() => onLoadSample(selectedDemo, true)}
              disabled={loading}
              title="Load selected demo course and immediately generate a 22-question sample paper"
            >
              <Sparkles size={15} />
              Generate Demo Paper
            </button>
          </div>

          <div
            style={{
              display: "flex",
              flexWrap: "wrap",
              alignItems: "center",
              gap: 8,
              marginBottom: 14,
              padding: "10px 12px",
              borderRadius: 8,
              background: "var(--surface-2)",
              border: "1px solid var(--border)",
            }}
          >
            <span style={{ fontSize: "0.82rem", color: "#94a3b8", fontWeight: 600 }}>
              Quick Demo Courses:
            </span>
            {DEMO_PRESETS.map((demo) => (
              <button
                key={demo.id}
                type="button"
                className={`btn btn-sm ${selectedDemo === demo.id ? "btn-primary" : ""}`}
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
                  style={{ color: "#a78bfa", marginBottom: 8, animation: "spin 1s linear infinite" }}
                />
                <div style={{ fontWeight: 600, marginBottom: 4 }}>
                  Extracting text from {selectedNames.length > 1 ? `${selectedNames.length} files` : selectedNames[0] || "file"}...
                </div>
                <div style={{ fontSize: "0.84rem", color: "#94a3b8" }}>
                  Running PDF text extraction &amp; local OCR / Vision fallback for scanned pages or images
                </div>
              </>
            ) : (
              <>
                <div style={{ display: "flex", justifyContent: "center", gap: 10, marginBottom: 8 }}>
                  <Upload size={26} style={{ color: "#a78bfa" }} />
                  <ImageIcon size={26} style={{ color: "#38bdf8" }} />
                </div>
                <div style={{ fontWeight: 600, marginBottom: 4 }}>
                  Drop a PDF, Image(s), TXT, or Markdown file here — or click to browse
                </div>
                <div style={{ fontSize: "0.84rem", color: "#94a3b8" }}>
                  Supports <strong>Text &amp; Scanned PDFs</strong> (<code>.pdf</code>),{" "}
                  <strong>Images / Page Photos</strong> (<code>.png, .jpg, .webp, .bmp, .tiff</code> — multi-select supported),
                  and <strong>Notes</strong> (<code>.txt, .md</code>)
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
              marginTop: 12,
              padding: "10px 12px",
              borderRadius: 8,
              background: "var(--surface-2)",
              border: "1px solid var(--border)",
            }}
          >
            <div className="field" style={{ marginBottom: 4 }}>
              <label>Scanned PDF &amp; Image Extraction Mode</label>
              <select
                className="select"
                value={ocrMode}
                onChange={(e) => setOcrMode(e.target.value)}
                disabled={loading}
              >
                <option value="auto">
                  Auto — Fast Local OCR + Vision LLM fallback (Recommended)
                </option>
                <option value="ocr">
                  Offline OCR Only (RapidOCR — fast CPU extraction)
                </option>
                <option value="vision" disabled={!hasVisionModel}>
                  Local Vision LLM ({hasVisionModel ? llmStatus.recommended_vision_model : "install a vision model in Ollama"})
                </option>
              </select>
            </div>
            <div style={{ fontSize: "0.78rem", color: "#94a3b8" }}>
              Text-based PDFs extract instantly; scanned PDFs and photos are automatically read with local offline OCR
              {hasVisionModel ? ` (and ${llmStatus.recommended_vision_model} when needed).` : "."}
            </div>
          </div>

          <div style={{ marginTop: 18 }}>
            <div className="field">
              <label>Or Paste Course Material Directly</label>
              <input
                className="input"
                value={textTitle}
                onChange={(e) => setTextTitle(e.target.value)}
                placeholder="Course or module title"
              />
            </div>
            <div className="field">
              <textarea
                className="textarea"
                value={rawText}
                onChange={(e) => setRawText(e.target.value)}
                placeholder="Paste chapters, lecture notes, or textbook excerpts (at least 15 words)..."
              />
            </div>
            <button
              type="button"
              className="btn"
              disabled={loading || rawText.trim().split(/\s+/).filter(Boolean).length < 15}
              onClick={() => onParseText(textTitle, rawText)}
            >
              <FileText size={16} />
              Parse Pasted Material
            </button>
          </div>
        </div>
      </div>

      <div>
        <div className="card">
          <div className="card-title">
            <span>Parsed Chapters &amp; Key Concepts</span>
            {parsedDoc && (
              <span className="pill ok">
                {parsedDoc.chapters.length} Chapters • {parsedDoc.total_words} words
              </span>
            )}
          </div>

          {!parsedDoc ? (
            <div style={{ color: "#94a3b8", fontSize: "0.9rem", padding: "24px 0" }}>
              Upload a <strong>PDF</strong> (text or scanned), <strong>Image(s)</strong> (screenshots or
              photographed textbook pages), or click <strong>Load Sample Course</strong> to inspect
              segmented chapters and extracted concepts.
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
                  fontSize: "0.84rem",
                  color: "#cbd5e1",
                  marginBottom: 12,
                }}
              >
                <span>
                  Source: <strong>{parsedDoc.filename}</strong> ({parsedDoc.pages_processed}{" "}
                  {parsedDoc.pages_processed === 1 ? "page" : "pages"})
                </span>
                <span className="pill accent">Method: {parsedDoc.extraction_method || "text"}</span>
              </div>

              {parsedDoc.warnings && parsedDoc.warnings.length > 0 && (
                <div className="error-banner" style={{ marginBottom: 12 }}>
                  {parsedDoc.warnings.join(" ")}
                </div>
              )}

              <div className="chapter-list">
                {parsedDoc.chapters.map((ch) => {
                  const isOpen = expandedChapter === ch.id;
                  return (
                    <div key={ch.id} className="chapter-item">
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
                            style={{ verticalAlign: "middle", marginRight: 6, color: "#a78bfa" }}
                          />
                          {ch.title}
                        </h4>
                        <button
                          type="button"
                          className="btn btn-sm"
                          onClick={() => setExpandedChapter(isOpen ? null : ch.id)}
                        >
                          {isOpen ? "Hide" : `${ch.word_count}w`}
                        </button>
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
                            fontSize: "0.82rem",
                            color: "#94a3b8",
                            lineHeight: 1.5,
                            whiteSpace: "pre-line",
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
                  Continue to Exam Constraints →
                </button>
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
