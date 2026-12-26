"""Recursos de aula: narracao com os numeros do chip, chegada antes da mudanca, explicar ao tocar, ver de novo, adiantar, ritmo e codigos opcionais. Uso: test_aula.py [URL do FPGA EDU] [pc|cel]."""
import sys, time
from playwright.sync_api import sync_playwright
U, ap = (sys.argv[1:] + ["http://127.0.0.1:8765/chip/", "pc"][len(sys.argv) - 1:])[:2]
kw = dict(viewport=dict(width=1920, height=1080)) if ap == "pc" else dict(viewport=dict(width=390, height=844), has_touch=True, is_mobile=True)
with sync_playwright() as p:
    g = p.chromium.launch(executable_path="/usr/bin/chromium").new_context(**kw).new_page(); er = []; g.on("pageerror", lambda e: er.append(str(e)))
    tela = lambda k: g.wait_for_function("k => { const d = document.querySelector('#main').dataset; return d.tela === k && d.pronta === '1'; }", arg=k, timeout=15000)
    # amostra a cada quadro: frase, conta da ULA e acumulador
    olha = lambda: g.evaluate("""() => { window.V = []; const f = () => { const q = s => document.querySelector(s)?.textContent, v = [q('#lq'), q('#b-alu [data-f=e]'), q('#b-a [data-f=v]')], u = V.at(-1); if (!u || u.slice(0, 3).join() !== v.join()) V.push([...v, performance.now()]); if (!document.querySelector('#lb .fb .go')) requestAnimationFrame(f); }; f(); }""")
    g.goto(U + "#licoes/u2f2"); tela("u2f2.0")
    assert "calmo" in g.inner_text("#lv"), "comeca calmo"; assert "TCMIY" not in g.inner_text("#lic")
    g.locator("#lr li").nth(2).click(); assert "Põe o número na gaveta marcada" in g.inner_text("#lq")
    g.click("#b-ram"); assert "gavetas onde os números ficam" in g.inner_text("#lq")
    g.click("#lv"); g.click("#lv"); assert "rápido" in g.inner_text("#lv")
    for k in range(4):
        tela(f"u2f2.{k}")
        if k: g.click("#lb .go"); g.wait_for_selector("#lb .fb", timeout=20000)
        g.click("#lb .fb .go")
    tela("u2f2.4"); g.click("#lv"); assert "calmo" in g.inner_text("#lv"); g.click("#lb .go"); olha(); g.wait_for_selector("#lb .fb", timeout=30000); V = g.evaluate("V"); F = []
    for v in V: F += [v[0]] if v[0] not in F else []
    for f in ("O Y aponta para a gaveta 1.", "Saem o 3 da gaveta e o 5 da mão.", "A ULA soma: 5 + 3 = 8.", "O 8 vai para a mão (acumulador)."): assert f in F, (f, F)
    t = lambda f: next(v[3] for v in V if v[0] == f); chega = next(v[3] for v in V if v[2] == "8")
    assert chega - t("O 8 vai para a mão (acumulador).") > 800, "a mao so' muda quando o 8 chega"; assert t("A ULA soma: 5 + 3 = 8.") - t("Saem o 3 da gaveta e o 5 da mão.") > 1500, "tempo de ler"
    g.click("#lb .de"); g.wait_for_selector("#lb .and"); assert g.text_content("#b-a [data-f=v]") == "5"; t0 = time.time(); g.click("#lb .and button"); g.wait_for_selector("#lb .fb"); assert time.time() - t0 < 3, "adiantar"; assert g.text_content("#b-a [data-f=v]") == "8"
    g.goto(U + "#licoes/u1"); g.check("#codigos"); g.goto(U + "#licoes/u1f4"); tela("u1f4.0"); assert "TCMIY 5" in g.inner_text("#lr")
    assert not er, er
print(f"aula {ap}: narracao, chegada, toque, ver de novo, adiantar, ritmo, codigos: PASS")
