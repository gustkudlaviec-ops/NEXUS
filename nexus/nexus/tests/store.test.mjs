// Testa a persistência do histórico (store.js) com um localStorage simulado: node --test tests/
import test from "node:test";
import assert from "node:assert";
import { readFileSync } from "node:fs";
const mem = {};
globalThis.localStorage = { getItem: (k) => mem[k] ?? null, setItem: (k, v) => { mem[k] = String(v); } };
const src = readFileSync(new URL("../app/static/js/store.js", import.meta.url), "utf8");
const S = await import("data:text/javascript;base64," + Buffer.from(src).toString("base64"));

test("conversas e mensagens sobrevivem a um 'refresh'", () => {
  const c = S.create(); S.addMsg(c.id, "user", "oi"); S.addMsg(c.id, "ai", "olá"); S.rename(c.id, "Teste");
  S.reload();
  assert.equal(S.all().length, 1); assert.equal(S.active().title, "Teste");
  assert.deepEqual(S.active().msgs.map((m) => m.text), ["oi", "olá"]);
});
test("alternar, limpar (novo session_id) e excluir", () => {
  const a = S.active(), b = S.create(); S.select(a.id); assert.equal(S.active().id, a.id);
  const old = a.sid; S.clear(a.id); S.reload();
  assert.equal(S.active().msgs.length, 0); assert.notEqual(S.active().sid, old);
  S.remove(a.id); S.reload(); assert.equal(S.active().id, b.id); assert.equal(S.all().length, 1);
});
