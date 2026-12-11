export class ApiError extends Error {
  constructor(message, status) { super(message); this.status = status; }
}
async function call(method, path, body) {
  let r;
  try {
    r = await fetch(path, {
      method, credentials: "same-origin",
      headers: body ? { "Content-Type": "application/json" } : {},
      body: body ? JSON.stringify(body) : undefined,
    });
  } catch {
    throw new ApiError("Gateway inacessível (o Render gratuito pode estar acordando; tente em ~1 min).", 0);
  }
  let d = null;
  try { d = await r.json(); } catch {}
  if (!r.ok) throw new ApiError(typeof d?.detail === "string" ? d.detail : "Requisição inválida.", r.status);
  return d;
}
export const me = () => call("GET", "/api/auth/me");
export const login = (password) => call("POST", "/api/auth/login", { password });
export const logout = () => call("POST", "/api/auth/logout");
export const health = () => call("GET", "/api/health");
export const chat = (message, session_id) => call("POST", "/api/chat", { message, session_id });
export const modelStatus = () => call("GET", "/api/model/status");
export const modelStart = () => call("POST", "/api/model/start");
export const modelStop = () => call("POST", "/api/model/stop");
