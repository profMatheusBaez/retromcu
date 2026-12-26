import { S, on, emit, $, $$, h, api, act, cmd, socket, toast, ips, fmtHz } from "./core.js";
import { bench } from "./die.js";
import * as V from "./views.js";
import { licoes } from "./licoes.js";
const AREAS = { bancada: ["Bancada", bench], licoes: ["Lições", licoes], programa: ["Programa", V.programa], inspecionar: ["Inspecionar", V.inspecionar], sinais: ["Sinais", V.sinais], experimentos: ["Experimentos", V.experimentos], placa: ["Placa", V.placa], manual: ["Manual", V.manual] };
let area; const go = () => { const [a, t] = location.hash.slice(1).split("/"); area = AREAS[a] ? a : "bancada"; $$("#nav button").forEach(b => { const o = b.dataset.a === area; b.classList.toggle("on", o); o ? b.setAttribute("aria-current", "page") : b.removeAttribute("aria-current"); }); $("#nav .on")?.scrollIntoView({ inline: "center", block: "nearest" }); const m = $("#main"); m.scrollTop = 0; emit("leave"); AREAS[area][1](m, t); };
$("#nav").innerHTML = Object.entries(AREAS).map(([k, [n]]) => `<button data-a="${k}">${n}</button>`).join(""); $("#nav").onclick = e => { const a = e.target.dataset.a; if (a) location.hash = a; }; addEventListener("hashchange", go);
export const SPEEDS = [[.5, "1 instrução a cada 2 s"], [1, "1 instrução/s"], [2, "2 instruções/s"], [5, "5 instruções/s"], [20, "20 instruções/s"], [1000, "1.000 instruções/s"], [1e5 / 6, "100 kHz (mín. histórico)"], [3e5 / 6, "300 kHz (típico)"], [4e5 / 6, "400 kHz (máx. histórico)"], [1e6 / 6, "1 MHz (não histórico)"], [27e6 / 6, "27 MHz (não histórico)"]];
const divOf = r => Math.max(0, Math.round(27e6 / 6 / r) - 1); const sp = $("#speed"); sp.innerHTML = SPEEDS.map(([r, n]) => `<option value="${divOf(r)}">${n}</option>`).join("") + `<option value="x" hidden></option>`; sp.onchange = () => cmd("div", { div: +sp.value });
$("#ctl").onclick = e => { const c = e.target.dataset?.c; if (c) cmd(c); }; $("#mode").onclick = () => location.hash = "placa";
function chrome() {
  const m = $("#mode"), i = S.info, s = S.snap; m.className = "mode " + (S.online && i.mode || "none"); m.textContent = !S.online ? "Sem servidor" : i.mode === "hw" ? "FPGA real" : i.mode === "sim" ? "Simulação" : "Desconectado";
  const dis = !S.online || !i.mode || !s; $$("#ctl button,#ctl select").forEach(b => b.disabled = dis); if (dis) return; $("[data-c=run]").disabled = s.running; $("[data-c=pause]").disabled = !s.running; $("[data-c=step]").disabled = $("[data-c=microstep]").disabled = s.running;
  if (document.activeElement !== sp) { const v = String(s.div); if (![...sp.options].some(o => o.value === v)) { sp.lastElementChild.value = v; sp.lastElementChild.textContent = fmtHz(27e6 / (s.div + 1)); } sp.value = v; }
}
let lastReason; on("state", d => { chrome(); if (lastReason && !d.snap.running && d.snap.reason === "breakpoint" && (lastReason.running || lastReason.reason !== "breakpoint" || lastReason.cycle !== d.snap.cycle)) toast("Parou no breakpoint."); lastReason = d.snap; }); on("info", chrome); on("net", chrome);
addEventListener("keydown", e => { if (e.target.closest("input,select,textarea,.CodeMirror,dialog") || e.ctrlKey || e.metaKey) return; if (e.key === "n") cmd("step"); if (e.key === "p") cmd("microstep"); });
(async () => { try { S.isa = await api("isa"); Object.assign(S.info, await api("info")); S.authed = S.info.authed; } catch (e) { $("#main").innerHTML = `<div class="view"><p class="note bad">${h(e.message)}</p></div>`; return; } socket(); chrome(); if (!location.hash && !S.info.mode) location.hash = "placa"; else go(); })();
