import * as api from "./api.js";
import * as store from "./store.js";

const $ = (s) => document.querySelector(s);
const el = (t, c, x) => { const e = document.createElement(t); if (c) e.className = c; if (x != null) e.textContent = x; return e; };
const time = (t) => new Date(t).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
let busy = false, timer = null;

const showLogin = (on) => { $("#login").hidden = !on; $("#app").hidden = on; if (on) $("#pw").focus(); };
const unauth = (e) => { if (e.status === 401) { showLogin(true); return true; } return false; };
const closeDrawers = () => document.body.classList.remove("side-open", "panel-open");

function renderAll() {
  if (!store.active()) store.create();
  const cur = store.active();
  $("#title").textContent = cur.title;
  const ul = $("#convs"); ul.replaceChildren();
  for (const c of store.all()) {
    const li = el("li", c.id === cur.id ? "on" : "");
    const b = el("button", "t", c.title); b.onclick = () => { store.select(c.id); renderAll(); closeDrawers(); };
    const r = el("button", "i", "✎"); r.title = "Renomear";
    r.onclick = () => { const n = prompt("Novo nome:", c.title); if (n) { store.rename(c.id, n); renderAll(); } };
    const d = el("button", "i", "✕"); d.title = "Excluir";
    d.onclick = () => { if (confirm("Excluir esta conversa?")) { store.remove(c.id); renderAll(); } };
    li.append(b, r, d); ul.append(li);
  }
  const box = $("#msgs"); box.replaceChildren();
  if (!cur.msgs.length) box.append(el("div", "empty", "NEXUS online para conversar. Inicie o modelo no painel, se necessário."));
  for (const m of cur.msgs) bubble(m.role, m.text, m.t);
  box.scrollTop = box.scrollHeight;
}
function bubble(role, text, t = Date.now()) {
  const m = el("div", "m " + role, text); m.append(el("time", "", time(t)));
  $("#msgs").append(m); $("#msgs").scrollTop = 1e9;
}
const setBusy = (on) => { busy = on; $("#typing").hidden = !on; $("#send").disabled = on; };

$("#form").onsubmit = async (e) => {
  e.preventDefault();
  const text = $("#input").value.trim();
  if (!text || busy) return;
  $("#input").value = "";
  const { id, sid } = store.active();
  store.addMsg(id, "user", text); renderAll(); setBusy(true);
  let errMsg = null;
  try {
    const d = await api.chat(text, sid);
    store.addMsg(id, "ai", d.response);
  } catch (err) {
    if (!unauth(err)) errMsg = err.message;   // erro real, nunca resposta simulada; não vai para o histórico
  } finally {
    setBusy(false); renderAll();
    if (errMsg) bubble("err", errMsg);
    refresh();
  }
};
$("#input").onkeydown = (e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); $("#form").requestSubmit(); } };
$("#new").onclick = () => { store.create(); renderAll(); closeDrawers(); };
$("#clear").onclick = () => { if (confirm("Limpar as mensagens desta conversa?")) { store.clear(store.active().id); renderAll(); } };
$("#menu").onclick = () => { document.body.classList.toggle("side-open"); document.body.classList.remove("panel-open"); };
$("#pbtn").onclick = () => { document.body.classList.toggle("panel-open"); document.body.classList.remove("side-open"); };
$("#logout").onclick = async () => { try { await api.logout(); } catch {} clearInterval(timer); showLogin(true); };

// ---- status / controle ----
function dot(id, cls, txt) { const r = $("#" + id); r.querySelector(".dot").className = "dot " + cls; r.querySelector(".v").textContent = txt; }
function paint(h) {
  if (!h) { dot("s-gw", "bad", "desconectado"); dot("s-colab", "idle", "—"); dot("s-model", "idle", "—"); return; }
  const c = h.colab;
  dot("s-gw", "ok", "conectado");
  if (!c.reachable) dot("s-colab", "bad", "offline");
  else if (!c.authorized) dot("s-colab", "warn", "chave recusada");
  else dot("s-colab", "ok", "conectado");
  const m = c.model_loaded;
  dot("s-model", m === true ? "ok" : m === false ? "idle" : "warn", m === true ? "carregado" : m === false ? "descarregado" : "desconhecido");
  $("#err").textContent = c.detail || "";
}
async function refresh() {
  try { paint(await api.health()); } catch (e) { if (!unauth(e)) { paint(null); $("#err").textContent = e.message; } }
}
async function action(label, fn) {
  const btns = document.querySelectorAll("#panel button"); btns.forEach((b) => (b.disabled = true));
  dot("s-op", "warn", label); $("#out").textContent = "";
  try { return await fn(); }
  catch (e) { if (!unauth(e)) $("#out").textContent = "Erro: " + e.message; }
  finally { dot("s-op", "idle", "ocioso"); btns.forEach((b) => (b.disabled = false)); await refresh(); }
}
$("#b-start").onclick = () => action("inicializando…", async () => { await api.modelStart(); $("#out").textContent = "Solicitação de início enviada ao Colab."; });
$("#b-stop").onclick = () => action("descarregando…", async () => { await api.modelStop(); $("#out").textContent = "Solicitação de descarregamento enviada ao Colab."; });
$("#b-status").onclick = () => action("consultando…", async () => { $("#out").textContent = JSON.stringify(await api.modelStatus(), null, 2); });
$("#b-check").onclick = () => action("testando…", async () => {});

// ---- login / init ----
$("#login-form").onsubmit = async (e) => {
  e.preventDefault(); $("#login-err").textContent = "";
  try { await api.login($("#pw").value); $("#pw").value = ""; init(); }
  catch (err) { $("#login-err").textContent = err.message; }
};
async function init() {
  try { await api.me(); } catch (e) { showLogin(true); if (e.status === 0) $("#login-err").textContent = e.message; return; }
  showLogin(false); renderAll(); refresh();
  clearInterval(timer); timer = setInterval(() => !document.hidden && refresh(), 20000);
}
init();
