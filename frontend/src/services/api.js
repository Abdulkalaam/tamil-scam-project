const API_BASE = import.meta.env.VITE_API_BASE_URL || "/api/v1";

async function handleResponse(res) {
  if (res.status === 204) {
    return null;
  }
  const contentType = res.headers.get("content-type") || "";
  const isJson = contentType.includes("application/json");
  const data = isJson ? await res.json() : await res.text();

  if (!res.ok) {
    const detail =
      (isJson && (data?.detail || data?.message)) ||
      (typeof data === "string" && data) ||
      `Request failed with status ${res.status}`;
    throw new Error(detail);
  }
  return data;
}

export async function getHealth() {
  const res = await fetch(`${API_BASE}/health`);
  return handleResponse(res);
}

export async function getSamples() {
  const res = await fetch(`${API_BASE}/samples`);
  return handleResponse(res);
}

export async function analyzeText(text, topK = 5) {
  const res = await fetch(`${API_BASE}/analyze/text`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ text, top_k: topK }),
  });
  return handleResponse(res);
}

export async function analyzeImage(file, topK = 5) {
  const formData = new FormData();
  formData.append("file", file);
  formData.append("top_k", String(topK));

  const res = await fetch(`${API_BASE}/analyze/image`, {
    method: "POST",
    body: formData,
  });
  return handleResponse(res);
}

export async function getDashboardStats() {
  const res = await fetch(`${API_BASE}/dashboard/stats`);
  return handleResponse(res);
}

export async function getHistory({
  search = "",
  verdict = "",
  inputSource = "",
  language = "",
  page = 1,
  pageSize = 12,
} = {}) {
  const params = new URLSearchParams();
  if (search.trim()) params.set("search", search.trim());
  if (verdict) params.set("verdict", verdict);
  if (inputSource) params.set("input_source", inputSource);
  if (language) params.set("language", language);
  params.set("page", String(page));
  params.set("page_size", String(pageSize));

  const res = await fetch(`${API_BASE}/history?${params.toString()}`);
  return handleResponse(res);
}

export async function getHistoryDetail(id) {
  const res = await fetch(`${API_BASE}/history/${id}`);
  return handleResponse(res);
}

export async function deleteHistoryRecord(id) {
  const res = await fetch(`${API_BASE}/history/${id}`, {
    method: "DELETE",
  });
  return handleResponse(res);
}
