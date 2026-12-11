// Histórico de conversas no navegador (localStorage). Nenhum dado sai daqui.
const KEY = "nexus.v1";
const uid = () => "c" + Math.random().toString(36).slice(2, 10) + Date.now().toString(36);
const load = () => {
  try { const s = JSON.parse(localStorage.getItem(KEY)); if (s && Array.isArray(s.convs)) return s; } catch {}
  return { convs: [], active: null };
};
let state = load();
const save = () => { try { localStorage.setItem(KEY, JSON.stringify(state)); } catch {} };
const find = (id) => state.convs.find((c) => c.id === id);

export const reload = () => { state = load(); };
export const all = () => state.convs;
export const active = () => find(state.active) || null;
export function create() {
  const c = { id: uid(), sid: uid(), title: "Nova conversa", msgs: [], created: Date.now() };
  state.convs.unshift(c); state.active = c.id; save(); return c;
}
export function select(id) { if (find(id)) { state.active = id; save(); } }
export function rename(id, t) { const c = find(id); if (c && t.trim()) { c.title = t.trim().slice(0, 60); save(); } }
export function remove(id) {
  state.convs = state.convs.filter((c) => c.id !== id);
  if (state.active === id) state.active = state.convs[0]?.id || null;
  save();
}
export function addMsg(id, role, text) {
  const c = find(id); if (!c) return;
  c.msgs.push({ role, text, t: Date.now() });
  if (role === "user" && c.title === "Nova conversa") c.title = text.slice(0, 40);
  save();
}
// Limpar gera novo session_id: o Colab guarda contexto por session_id e não há endpoint para apagá-lo.
export function clear(id) { const c = find(id); if (c) { c.msgs = []; c.sid = uid(); save(); } }
