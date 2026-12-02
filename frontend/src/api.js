const DEFAULT_PROD_API_URL =
  "https://automatic-question-paper-generator-5et6.onrender.com/api";

function resolveApiBase() {
  const raw = (import.meta.env.VITE_API_BASE_URL || "").trim().replace(/\/+$/, "");
  if (raw) {
    return raw.endsWith("/api") ? raw : `${raw}/api`;
  }
  return import.meta.env.DEV ? "/api" : DEFAULT_PROD_API_URL;
}

const API_BASE = resolveApiBase();

async function handleResponse(res) {
  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const data = await res.json();
      if (data?.detail) {
        detail = Array.isArray(data.detail)
          ? data.detail.map((d) => d.msg || JSON.stringify(d)).join("; ")
          : data.detail;
      }
    } catch {
      // ignore non-json error body
    }
    throw new Error(detail);
  }
  return res;
}

export async function checkHealth() {
  const res = await fetch(`${API_BASE}/health`);
  await handleResponse(res);
  return res.json();
}

export async function getLlmStatus(baseUrl) {
  const query = baseUrl ? `?base_url=${encodeURIComponent(baseUrl)}` : "";
  const res = await fetch(`${API_BASE}/llm-status${query}`);
  await handleResponse(res);
  return res.json();
}

export async function listDemoCourses() {
  const res = await fetch(`${API_BASE}/sample-courses`);
  await handleResponse(res);
  return res.json();
}

export async function loadSampleCourse(courseId = "nlp-llms") {
  const query = courseId ? `?course_id=${encodeURIComponent(courseId)}` : "";
  const res = await fetch(`${API_BASE}/sample-course${query}`);
  await handleResponse(res);
  return res.json();
}

export async function parseCourseFile(fileOrFiles, options = {}) {
  const form = new FormData();
  const list = Array.isArray(fileOrFiles)
    ? fileOrFiles
    : fileOrFiles instanceof FileList
    ? Array.from(fileOrFiles)
    : [fileOrFiles];

  if (list.length === 1) {
    form.append("file", list[0]);
  } else {
    for (const item of list) {
      form.append("files", item);
    }
  }

  if (options.ocrMode) form.append("ocr_mode", options.ocrMode);
  if (options.localBaseUrl) form.append("local_base_url", options.localBaseUrl);
  if (options.localModel) form.append("local_model", options.localModel);

  const res = await fetch(`${API_BASE}/parse-document`, {
    method: "POST",
    body: form,
  });
  await handleResponse(res);
  return res.json();
}

export async function parseCourseText(title, rawText) {
  const form = new FormData();
  form.append("title", title || "Course Material");
  form.append("raw_text", rawText);
  const res = await fetch(`${API_BASE}/parse-document`, {
    method: "POST",
    body: form,
  });
  await handleResponse(res);
  return res.json();
}

export async function generatePaper(chapters, constraints) {
  const res = await fetch(`${API_BASE}/generate-paper`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ chapters, constraints }),
  });
  await handleResponse(res);
  return res.json();
}

export async function downloadExportFile(endpoint, paper, options, filename) {
  const res = await fetch(`${API_BASE}${endpoint}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ paper, ...options }),
  });
  await handleResponse(res);
  const blob = await res.blob();
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = filename;
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  URL.revokeObjectURL(url);
}
