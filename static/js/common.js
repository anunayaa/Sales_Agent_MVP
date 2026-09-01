/**
 * Shared helpers used by every page's JS file. Kept dependency-free (no
 * bundler, no framework) so any page can be dropped in isolation.
 */

async function apiGet(path) {
  const res = await fetch(path);
  if (!res.ok) throw await toApiError(res);
  return res.json();
}

async function apiSend(path, method, body) {
  const res = await fetch(path, {
    method,
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body || {}),
  });
  if (!res.ok) throw await toApiError(res);
  return res.json();
}

async function toApiError(res) {
  let message = `Request failed (${res.status})`;
  try {
    const data = await res.json();
    if (data && data.error) message = data.error;
  } catch (_) { /* response wasn't JSON */ }
  return new Error(message);
}

function showToast(message, isError = false) {
  const el = document.createElement("div");
  el.className = "toast" + (isError ? " error" : "");
  el.textContent = message;
  document.body.appendChild(el);
  setTimeout(() => el.remove(), 4000);
}

function escapeHtml(str) {
  if (str === null || str === undefined) return "";
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function formatCurrency(value) {
  if (value === null || value === undefined) return "—";
  return "₹" + Number(value).toLocaleString("en-IN", { maximumFractionDigits: 0 });
}

const LEAD_BADGE = {
  Hot: { cls: "badge-hot", emoji: "🔥" },
  Warm: { cls: "badge-warm", emoji: "🟠" },
  Cold: { cls: "badge-cold", emoji: "⚪" },
  Converted: { cls: "badge-converted", emoji: "✅" },
};

function leadBadgeHtml(status) {
  const b = LEAD_BADGE[status] || LEAD_BADGE.Cold;
  return `<span class="badge ${b.cls}">${b.emoji} ${escapeHtml(status).toUpperCase()}</span>`;
}

const BOOKING_BADGE = {
  Scheduled: { cls: "badge-scheduled", emoji: "🗓️" },
  Completed: { cls: "badge-completed", emoji: "✅" },
  Cancelled: { cls: "badge-cancelled", emoji: "✕" },
};

function bookingBadgeHtml(status) {
  const b = BOOKING_BADGE[status] || BOOKING_BADGE.Scheduled;
  return `<span class="badge ${b.cls}">${b.emoji} ${escapeHtml(status)}</span>`;
}
