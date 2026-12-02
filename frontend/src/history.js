const HISTORY_STORAGE_KEY = "qpp_task_history_v1";
const MAX_HISTORY_ITEMS = 25;

export function loadHistory() {
  try {
    const raw = localStorage.getItem(HISTORY_STORAGE_KEY);
    if (!raw) return [];
    const parsed = JSON.parse(raw);
    return Array.isArray(parsed) ? parsed : [];
  } catch {
    return [];
  }
}

export function saveHistory(items) {
  const trimmed = items.slice(0, MAX_HISTORY_ITEMS);
  for (let limit = trimmed.length; limit >= 1; limit -= 1) {
    try {
      const candidate = trimmed.slice(0, limit);
      localStorage.setItem(HISTORY_STORAGE_KEY, JSON.stringify(candidate));
      return candidate;
    } catch {
      // Prune oldest items if browser storage quota is exceeded
    }
  }
  return [];
}

export function addHistoryEntry(existing, entry) {
  const next = [entry, ...existing.filter((item) => item.id !== entry.id)];
  return saveHistory(next);
}

export function updateHistoryPaper(existing, updatedPaper) {
  if (!updatedPaper?.paper_id) return existing;
  const next = existing.map((item) => {
    if (item.kind === "paper" && item.paper?.paper_id === updatedPaper.paper_id) {
      return {
        ...item,
        title: updatedPaper.title,
        subtitle: updatedPaper.subject,
        summary: `${updatedPaper.total_questions} Questions • ${updatedPaper.total_marks} Marks`,
        paper: updatedPaper,
        updated_at: new Date().toISOString(),
      };
    }
    return item;
  });
  return saveHistory(next);
}

export function removeHistoryEntry(existing, id) {
  const next = existing.filter((item) => item.id !== id);
  return saveHistory(next);
}

export function clearAllHistory() {
  try {
    localStorage.removeItem(HISTORY_STORAGE_KEY);
  } catch {
    // ignore storage errors
  }
  return [];
}
