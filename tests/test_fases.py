"""Joga as fases das unidades, errando de proposito antes de acertar. Uso: test_fases.py [sim|hw|URL do FPGA EDU] [pc|cel|xr] [pasta de prints] [fases, ex.: u1f1,u1f2]."""
import os, sys
from playwright.sync_api import sync_playwright
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); a = sys.argv[1:] + [""] * 4; mode = a[0] or "sim"; ap = a[1] or "pc"; out = a[2]; edu = mode.startswith("http"); B = mode if edu else "http://127.0.0.1:8100/"; H = {"X-RetroMCU": "1"}
kw = dict(viewport=dict(width=1920, height=1080)) if ap == "pc" else dict(viewport=dict(width=390, height=844) if ap == "cel" else dict(width=414, height=896), device_scale_factor=2, has_touch=True, is_mobile=True)
with sync_playwright() as p:
    c = p.chromium.launch(executable_path="/usr/bin/chromium").new_context(bypass_csp=True, **kw); g = c.new_page(); er = []; g.on("pageerror", lambda e: er.append(str(e)))
    g.on("response", lambda x: er.append(f"{x.status} {x.url}") if x.status >= 400 else None)
    if not edu: assert c.request.post(B + "api/login", data={"pin": open(f"{R}/data/pin").read().strip()}, headers=H).ok and c.request.post(B + "api/connect", data={"mode": mode}, headers=H).ok
    g.add_init_script(f"localStorage['retromcu-ritmo'] = '{os.environ.get('RITMO', 'rápido')}'")
    un = a[3][:2] or "u1"; g.goto(B + f"#licoes/{un}"); g.wait_for_selector(".fases"); D = g.evaluate("async () => (await import(new URL('unidades-dados.js', document.baseURI))).UNIDADES.flatMap(u => u.fases.map(f => [f.id, JSON.parse(JSON.stringify(f.telas))]))")
    assert g.locator(".fases button:disabled").count() == 4; quais = a[3].split(",") if a[3] else [f for f, _ in D]; n = 0
    shot = lambda s: out and g.screenshot(path=f"{out}/{ap}-{s}.png")
    shot(un); fb = lambda ok=None: g.wait_for_selector("#lb .fb" + (".certo" if ok else ""), timeout=60000)
    for fase, telas in D:
        if fase not in quais: continue
        g.goto(B + f"#licoes/{fase}")
        for i, T in enumerate(telas):
            g.wait_for_function("k => { const d = document.querySelector('#main').dataset; if (document.querySelector('#lb .note.bad')) throw Error(document.querySelector('#lb').textContent); return d.tela === k && d.pronta === '1'; }", arg=f"{fase}.{i}", timeout=30000)
            g.wait_for_timeout(500); shot(f"{fase}{i}a"); t = T["t"]
            if t == "iso":
                for _ in range({"calc": 4, "receita": 4, "guardar": 2, "lampadas": 4, "banda": 6}.get(T["modo"], 1)):
                    g.wait_for_selector(".ib.alvo", timeout=20000)
                    if T["modo"] == "receita": g.wait_for_timeout(60); g.locator(".ib.alvo .tp").click(); g.wait_for_timeout(900); shot(f"{fase}{i}m{_}")
                    else: g.locator(".ib.alvo .tp").click()
            elif t == "tecla": g.click(f"#lb [data-j='{T['tecla']}']")
            elif t == "rodar":
                for j in T["teclas"]: g.click(f"#lb [data-j='{j}']")
            elif t in ("passo", "pulso"): g.click("#lb .go")
            elif t == "linha":
                g.locator("#lr li").nth(0).click(); g.wait_for_function("d => document.querySelector('.dica')?.textContent === d", arg=T["dica"]); assert not g.locator("#lb .fb").count(); g.locator("#lr li").nth(T["alvo"]).click(); fb(True)
            elif t == "conduza":
                para = lambda: g.click("[data-a='0']")
                def anda(k):
                    for _ in range(k): v = g.evaluate("document.querySelector('#lr .at')?.textContent"); g.click("[data-a='1']"); g.wait_for_function("v => document.querySelector('#lr .at')?.textContent !== v", arg=v, timeout=9000); g.wait_for_timeout(120)
                anda(1); para(); g.wait_for_function("d => document.querySelector('.dica')?.textContent === d", arg=T["cedo"]); anda(4); para(); g.wait_for_function("d => document.querySelector('.dica')?.textContent === d", arg=T["tarde"]); shot(f"{fase}{i}e"); anda(4); para(); fb(True)
            elif t == "troca":
                for k, v in {"u1f5": ((0, "3"), (1, "5"), (2, None)), "u2f5": ((0, "4"), (2, "5"), (1, None)), "u3f5": ((1, "0"), (2, "0"), (0, None)), "u4f5": ((0, "2"), (2, "2"), (1, None))}[fase]:
                    g.click(f"#lb [data-o='{k}']")
                    if v: g.wait_for_function("v => document.querySelector('.dica')?.textContent.includes(' ' + v + '. Tente')", arg=v, timeout=40000); shot(f"{fase}{i}e{k}")
                fb(True)
            elif t == "numeros":
                g.click("[data-x='4']"); g.click("[data-y='3']"); g.click("#rodar"); g.wait_for_function("document.querySelector('.dica')?.textContent.startsWith('O visor mostrou 7')", timeout=40000); shot(f"{fase}{i}e")
                x, y = {"6": (2, 4), "9": (5, 4)}[T["alvo"]]; g.click(f"[data-x='{x}']"); g.click(f"[data-y='{y}']"); g.click("#rodar"); fb(True)
            elif t == "ordem":
                for k in range(len(T["itens"])): g.click(f"[data-o='{k}']")
            elif t in ("escolha", "prever"): g.click(f"#lb [data-o='{T.get('certa', 0)}']")
            fb()
            if t == "prever": v = g.evaluate("document.querySelector('#main').dataset.certa"); assert v in T["op"] and (g.locator("#lb .fb.certo").count() == 1) == (T["op"][0] == v), (fase, i, v)
            if t == "escolha": assert g.locator("#lb .fb.certo").count() == 1
            v = g.evaluate("[...document.querySelectorAll('#lf,#lb button,#lb p')].filter(e => { const r = e.getBoundingClientRect(); return r.right > innerWidth + 1 || r.left < -1 || r.bottom > innerHeight + 1; }).length"); assert not v, (fase, i, "vaza")
            v = g.evaluate("document.querySelector('#lic').innerText.match(/\\b(TCMIY|TCY|LDX|TMA|AMAAC|A8AAC|YNEA|TDO|TKA|BR|SIM|FIM|LACO|LIGA)\\b/)?.[0]"); assert not v, (fase, i, 'codigo na tela', v)
            g.wait_for_timeout(200); shot(f"{fase}{i}b"); g.click("#lb .fb .go"); n += 1
        g.wait_for_function("k => document.querySelector('#main').dataset.tela === k", arg=f"{fase}.fim"); shot(f"{fase}fim")
    assert g.evaluate("JSON.parse(localStorage['retromcu-fases']).length") == len(quais) and not er, er
print(f"{'FPGA EDU' if edu else mode} {ap} {','.join(quais)}: {n} telas jogadas, com erros de proposito: PASS")
