const API_BASE = import.meta.env.VITE_API_BASE ?? "/api";

function errorMessage(data, statusText) {
  const detail = data?.detail;
  if (typeof detail === "string") {
    return detail;
  }
  if (Array.isArray(detail)) {
    return detail.map((item) => item.msg || JSON.stringify(item)).join(" ");
  }
  return statusText || "Request failed";
}

export async function apiRequest(path, options = {}) {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: {
      "Content-Type": "application/json",
      ...(options.headers || {}),
    },
    ...options,
  });

  const text = await response.text();
  const data = text ? JSON.parse(text) : null;

  if (!response.ok) {
    throw new Error(errorMessage(data, response.statusText));
  }

  return data;
}

export function getApiHome() {
  return apiRequest("/");
}

export function askRag(question, topK, useCache) {
  return apiRequest("/rag/ask", {
    method: "POST",
    body: JSON.stringify({
      question,
      top_k: topK,
      use_cache: useCache,
    }),
  });
}

export function askAgent(question) {
  return apiRequest("/agent/ask", {
    method: "POST",
    body: JSON.stringify({ question }),
  });
}

export function getDocuments() {
  return apiRequest("/documents");
}

export async function uploadDocument(file) {
  const body = new FormData();
  body.append("file", file);
  const response = await fetch(`${API_BASE}/documents`, {
    method: "POST",
    body,
  });
  const text = await response.text();
  const data = text ? JSON.parse(text) : null;
  if (!response.ok) {
    throw new Error(errorMessage(data, response.statusText));
  }
  return data;
}

export function deleteDocument(filename) {
  return apiRequest(`/documents/${encodeURIComponent(filename)}`, {
    method: "DELETE",
  });
}

export function getAuditTrail() {
  return apiRequest("/audit-trail");
}
