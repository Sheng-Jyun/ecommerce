// Centralized API configuration for frontend (build-time env)
// Note: In a browser app, env vars are baked into the bundle and are NOT secrets.
// Prefer protecting APIs on the backend (auth, API keys, usage plans, WAF, private APIs).

const API_BASE = process.env.REACT_APP_API_BASE || "";

export const INVENTORY_BASE =
  process.env.REACT_APP_INVENTORY_BASE || (API_BASE ? `${API_BASE}/inventory-management` : null);

export const ORDER_BASE =
  process.env.REACT_APP_ORDER_BASE || API_BASE || ""; // e.g., `${API_BASE}/order-processing`

export const CHAT_BASE =
  process.env.REACT_APP_CHAT_BASE || null; // e.g., `${API_BASE}/chatbot`

export const TEMPLATES_BASE =
  process.env.REACT_APP_TEMPLATES_BASE || null; // optional remote templates service

export function getDefaultJsonHeaders() {
  const headers = { "Content-Type": "application/json" };
  const apiKey = process.env.REACT_APP_API_KEY;
  if (apiKey) headers["x-api-key"] = apiKey;
  return headers;
}
