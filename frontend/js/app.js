const CONFIG = {
  API_BASE_URL: "http://localhost:8000",
};
// Port 5500 = local dev (frontend only); otherwise use same origin (e.g. when shared via one URL)
const API_BASE_URL =
  typeof window !== "undefined" && window.location.port === "5500"
    ? "http://localhost:8000"
    : (typeof window !== "undefined" ? "" : CONFIG.API_BASE_URL);

const MARK_SIX_RED = new Set([1, 2, 7, 8, 12, 13, 18, 19, 23, 24, 29, 30, 34, 35, 40, 45, 46]);
const MARK_SIX_BLUE = new Set([3, 4, 9, 10, 14, 15, 20, 25, 26, 31, 36, 37, 41, 42, 47, 48]);

function parseList(value) {
  return value
    .split(",")
    .map((v) => v.trim())
    .filter(Boolean)
    .map((v) => Number(v));
}

function markSixColorClass(num) {
  const n = Number(num);
  if (MARK_SIX_RED.has(n)) return "ms-ball-red";
  if (MARK_SIX_BLUE.has(n)) return "ms-ball-blue";
  return "ms-ball-green";
}

function makeMarkSixBall(num) {
  const n = Number(num);
  const el = document.createElement("span");
  el.className = `ms-ball ${markSixColorClass(n)}`;
  el.textContent = String(n).padStart(2, "0");
  return el;
}

function renderMarkSixRow(container, label, numbers) {
  const row = document.createElement("div");
  row.className = "number-row";

  const labelEl = document.createElement("span");
  labelEl.className = "number-label";
  labelEl.textContent = label;
  row.appendChild(labelEl);

  numbers.forEach((n) => {
    row.appendChild(makeMarkSixBall(n));
  });
  container.appendChild(row);
}

function renderHistoryPreview(records) {
  const previewEl = document.getElementById("historyPreview");
  if (!previewEl) return;
  if (!Array.isArray(records) || records.length === 0) {
    previewEl.textContent = typeof t !== "undefined" ? t("strategy_preview_empty", "No draw records available.") : "No draw records available.";
    return;
  }
  const lines = records.slice(0, 12).map((r) => {
    const nums = (r.winning_numbers || []).map((n) => String(n).padStart(2, "0")).join(",");
    return `${r.draw || ""} | ${r.date || ""} | ${nums}`;
  });
  previewEl.textContent = lines.join("\n");
}

function parseDrawText(value) {
  return value
    .split("\n")
    .map((line) => line.trim())
    .filter(Boolean)
    .map((line) => parseList(line));
}

async function apiPost(path, payload) {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  const data = await response.json();
  if (!response.ok) {
    const detail = data?.detail || "Request failed";
    throw new Error(detail);
  }
  return data;
}

async function apiGet(path) {
  const response = await fetch(`${API_BASE_URL}${path}`);
  const data = await response.json();
  if (!response.ok) {
    const detail = data?.detail || "Request failed";
    throw new Error(detail);
  }
  return data;
}

const HEALTH_CHECK_TIMEOUT_MS = 8000;

async function checkHealth() {
  try {
    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), HEALTH_CHECK_TIMEOUT_MS);
    const response = await fetch(`${API_BASE_URL}/health`, { signal: controller.signal });
    clearTimeout(timeoutId);
    const data = response.ok ? await response.json() : null;
    return data && data.ok ? { ok: true, ai_configured: !!data.ai_configured } : { ok: false, ai_configured: false };
  } catch {
    return { ok: false, ai_configured: false };
  }
}

async function renderHealth() {
  const el = document.getElementById("healthStatus");
  if (!el) return;
  el.textContent = typeof t !== "undefined" ? t("health_checking", "API: checking...") : "API: checking...";
  const status = await checkHealth();
  if (!status.ok) {
    el.textContent = t("health_offline", "API: offline");
    return;
  }
  if (status.ai_configured) {
    el.textContent = t("health_online_ai_ready", "API: ready · AI: connected");
  } else {
    el.textContent = t("health_online_ai_not_set", "API: ready · set OPENROUTER_API_KEY for AI");
  }
}

renderHealth();
document.addEventListener("languageChanged", () => {
  renderHealth();
});
