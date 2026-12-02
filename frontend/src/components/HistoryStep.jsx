import React, { useMemo, useState } from "react";
import {
  BookOpen,
  Clock,
  Download,
  ExternalLink,
  FileText,
  History,
  Search,
  Sliders,
  Trash2,
} from "lucide-react";

function formatTimestamp(isoString) {
  if (!isoString) return "Just now";
  const date = new Date(isoString);
  if (Number.isNaN(date.getTime())) return isoString;
  return date.toLocaleString(undefined, {
    month: "short",
    day: "numeric",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

export default function HistoryStep({
  historyItems,
  onOpenPaper,
  onReconfigure,
  onDeleteEntry,
  onClearHistory,
  onGoToUpload,
}) {
  const [filterKind, setFilterKind] = useState("all"); // all | paper | parse
  const [searchQuery, setSearchQuery] = useState("");
  const [confirmClear, setConfirmClear] = useState(false);

  const paperCount = useMemo(
    () => historyItems.filter((item) => item.kind === "paper").length,
    [historyItems]
  );
  const parseCount = useMemo(
    () => historyItems.filter((item) => item.kind === "parse").length,
    [historyItems]
  );

  const filteredItems = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    return historyItems.filter((item) => {
      if (filterKind !== "all" && item.kind !== filterKind) return false;
      if (!q) return true;
      const haystack = `${item.title || ""} ${item.subtitle || ""} ${item.summary || ""} ${
        item.mode || ""
      }`.toLowerCase();
      return haystack.includes(q);
    });
  }, [historyItems, filterKind, searchQuery]);

  const downloadPaperJson = (item) => {
    if (!item.paper) return;
    const blob = new Blob([JSON.stringify(item.paper, null, 2)], {
      type: "application/json",
    });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${item.paper.paper_id}.json`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="card">
      <div className="card-header">
        <h2 className="card-title">
          <History size={17} style={{ color: "var(--brand)" }} />
          Task History — Saved Papers &amp; Courses
        </h2>
        <div className="btn-row">
          <span className="status-chip brand">{historyItems.length} Saved</span>
          {historyItems.length > 0 &&
            (confirmClear ? (
              <div className="btn-row" style={{ gap: 6 }}>
                <button
                  type="button"
                  className="btn btn-sm btn-danger"
                  onClick={() => {
                    onClearHistory();
                    setConfirmClear(false);
                  }}
                >
                  Confirm Clear All
                </button>
                <button
                  type="button"
                  className="btn btn-sm btn-secondary"
                  onClick={() => setConfirmClear(false)}
                >
                  Cancel
                </button>
              </div>
            ) : (
              <button
                type="button"
                className="btn btn-sm btn-danger"
                onClick={() => setConfirmClear(true)}
              >
                <Trash2 size={13} /> Clear History
              </button>
            ))}
        </div>
      </div>

      <div className="card-body">
        <div
          style={{
            display: "flex",
            flexWrap: "wrap",
            justifyContent: "space-between",
            alignItems: "center",
            gap: 12,
            marginBottom: 16,
          }}
        >
          <div className="btn-row">
            <button
              type="button"
              className={`btn btn-sm ${filterKind === "all" ? "btn-primary" : "btn-secondary"}`}
              onClick={() => setFilterKind("all")}
            >
              All ({historyItems.length})
            </button>
            <button
              type="button"
              className={`btn btn-sm ${filterKind === "paper" ? "btn-primary" : "btn-secondary"}`}
              onClick={() => setFilterKind("paper")}
            >
              <FileText size={13} /> Papers ({paperCount})
            </button>
            <button
              type="button"
              className={`btn btn-sm ${filterKind === "parse" ? "btn-primary" : "btn-secondary"}`}
              onClick={() => setFilterKind("parse")}
            >
              <BookOpen size={13} /> Courses ({parseCount})
            </button>
          </div>

          <div className="search-wrap">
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
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Search saved papers or courses..."
            />
          </div>
        </div>

        {historyItems.length === 0 ? (
          <div className="notice notice-info" style={{ marginBottom: 0 }}>
            <div style={{ marginBottom: 10 }}>
              No previous tasks yet. Every parsed document and generated question paper is saved here
              automatically for instant reopening and re-export.
            </div>
            <button type="button" className="btn btn-sm btn-primary" onClick={onGoToUpload}>
              Upload Course Material →
            </button>
          </div>
        ) : filteredItems.length === 0 ? (
          <div className="notice notice-warning" style={{ marginBottom: 0 }}>
            No history entries match your current filter or search query.
          </div>
        ) : (
          <table className="data-table responsive-history-table">
            <thead>
              <tr>
                <th>Task / Title</th>
                <th>Summary</th>
                <th>Saved At</th>
                <th style={{ width: 290 }}>Actions</th>
              </tr>
            </thead>
            <tbody>
              {filteredItems.map((item, idx) => (
                <tr
                  key={item.id}
                  className="anim-card"
                  style={{ animationDelay: `${Math.min(idx * 35, 220)}ms` }}
                >
                  <td data-label="Task">
                    <div style={{ display: "flex", alignItems: "center", flexWrap: "wrap", gap: 6, marginBottom: 3 }}>
                      <span
                        className={`status-chip ${item.kind === "paper" ? "ok" : "brand"}`}
                        style={{ fontSize: "11px", padding: "2px 8px" }}
                      >
                        {item.kind === "paper" ? "Paper" : "Course"}
                      </span>
                      <strong>{item.title}</strong>
                    </div>
                    {item.subtitle && (
                      <div style={{ fontSize: "12px", color: "var(--muted)" }}>{item.subtitle}</div>
                    )}
                  </td>
                  <td data-label="Summary">{item.summary}</td>
                  <td data-label="Saved At" style={{ fontSize: "12.5px", color: "var(--muted)" }}>
                    <Clock size={12} style={{ verticalAlign: "middle", marginRight: 4 }} />
                    {formatTimestamp(item.updated_at || item.created_at)}
                  </td>
                  <td data-label="Actions">
                    <div className="btn-row" style={{ gap: 6 }}>
                      {item.paper && (
                        <button
                          type="button"
                          className="btn btn-sm btn-primary"
                          onClick={() => onOpenPaper(item)}
                        >
                          <ExternalLink size={13} /> Open Paper
                        </button>
                      )}
                      {item.parsedDoc && (
                        <button
                          type="button"
                          className="btn btn-sm btn-secondary"
                          onClick={() => onReconfigure(item)}
                          title="Load course material into Blueprint"
                        >
                          <Sliders size={13} /> Blueprint
                        </button>
                      )}
                      {item.paper && (
                        <button
                          type="button"
                          className="btn btn-sm btn-secondary"
                          onClick={() => downloadPaperJson(item)}
                          title="Download JSON"
                        >
                          <Download size={13} />
                        </button>
                      )}
                      <button
                        type="button"
                        className="btn btn-sm btn-danger"
                        onClick={() => onDeleteEntry(item.id)}
                        title="Delete from history"
                      >
                        <Trash2 size={13} />
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}
