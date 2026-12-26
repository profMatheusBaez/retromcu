"""Joga todas as licoes no navegador, respondendo com o que o chip mostra. Uso: test_licoes.py [sim|hw|URL do FPGA EDU] [pc|cel] [pasta de prints] [licoes, ex.: 1,2]."""
import os, sys
from playwright.sync_api import sync_playwright
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); mode = (sys.argv + ["sim"])[1]; ap = (sys.argv + ["", "pc"])[2] if len(sys.argv) > 2 else "pc"; out = sys.argv[3] if len(sys.argv) > 3 else None; edu = mode.startswith("http"); B = mode if edu else "http://127.0.0.1:8100/"; quais = [int(x) for x in sys.argv[4].split(",")] if len(sys.argv) > 4 else list(range(1, 9)); H = {"X-RetroMCU": "1"}
kw = dict(viewport=dict(width=1920, height=1080)) if ap == "pc" else dict(viewport=dict(width=390, height=844), device_scale_factor=2, has_touch=True, is_mobile=True)
with sync_playwright() as p:
    c = p.chromium.launch(executable_path="/usr/bin/chromium").new_context(bypass_csp=True, **kw); g = c.new_page(); er = []; g.on("pageerror", lambda e: er.append(str(e)))
    g.on("response", lambda x: er.append(f"{x.status} {x.url}") if x.status >= 400 else None)
    if not edu: assert c.request.post(B + "api/login", data={"pin": open(f"{R}/data/pin").read().strip()}, headers=H).ok and c.request.post(B + "api/connect", data={"mode": mode}, headers=H).ok
    g.add_init_script("localStorage['retromcu-ritmo'] = 'rápido'")
    g.goto(B + "#licoes"); g.wait_for_selector(".trilha"); n = 0; D = g.evaluate("async () => (await import(new URL('licoes-dados.js', document.baseURI))).LICOES.map(l => l.telas.map(t => ({ t: t.t, op: t.op, certa: t.certa, tecla: t.tecla ?? 0, itens: t.itens })))")
    shot = lambda s: out and g.screenshot(path=f"{out}/{ap}-{s}.png")
    shot("mapa")
    for li, telas in enumerate(D, 1):
        if li not in quais: continue
        g.goto(B + f"#licoes/{li}")
        for i, T in enumerate(telas):
            g.wait_for_function("k => { const d = document.querySelector('#main').dataset; if (document.querySelector('#lb .note.bad')) throw Error(document.querySelector('#lb').textContent); return d.tela === k && d.pronta === '1'; }", arg=f"{li}.{i}", timeout=25000)
            g.wait_for_timeout(120); shot(f"{li}{i}a")
            if T["t"] == "calc":
                for k in "5+3=": g.locator(f".tk[data-k='{k}']").click()
            elif T["t"] == "bits":
                for b in (8, 4, 2, 1): g.click(f"[data-b='{b}']")
            elif T["t"] in ("passo", "pulso"): g.click("#lb .go")
            elif T["t"] == "tecla": g.click(f"#lb [data-j='{T['tecla']}']")
            elif T["t"] == "rodar": g.click("#lb [data-j='0']"); g.click("#lb [data-j='2']")
            elif T["t"] == "ordem":
                g.click("[data-o='3']"); assert g.locator(".cam .ok").count() == 0                   # fora de ordem nao vale
                for k in range(len(T["itens"])): g.click(f"[data-o='{k}']")
            elif T["t"] in ("escolha", "prever"): g.click(f"#lb [data-o='{(T['certa'] if T['certa'] is not None else 0)}']")
            g.wait_for_selector("#lb .fb", timeout=30000)
            if T["t"] == "prever":                                                                  # o acerto e' dito pelo estado do chip
                v = g.evaluate("document.querySelector('#main').dataset.certa"); certo = g.locator("#lb .fb.certo").count() == 1; assert v in T["op"] and certo == (T["op"][0] == v), (li, i, v)
            if T["t"] == "escolha": assert g.locator("#lb .fb.certo").count() == 1
            # nada pode vazar da tela
            v = g.evaluate("[...document.querySelectorAll('#lf,#lb button,#lb p')].filter(e => { const r = e.getBoundingClientRect(); return r.right > innerWidth + 1 || r.left < -1 || r.bottom > innerHeight + 1; }).length"); assert not v, (li, i, "vaza")
            shot(f"{li}{i}b"); g.click("#lb .fb .go"); n += 1
        g.wait_for_function("k => document.querySelector('#main').dataset.tela === k", arg=f"{li}.fim"); shot(f"{li}fim")
    assert g.evaluate("JSON.parse(localStorage['retromcu-licoes']).length") == len(quais) and not er, er
print(f"{"FPGA EDU" if edu else mode} {ap}: {len(quais)} licoes, {n} telas jogadas: PASS")
