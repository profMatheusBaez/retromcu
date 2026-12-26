"""Interface no navegador: o que a tela mostra = modelo de referencia, no simulador ou na FPGA. Uso: test_ui.py [sim|hw]. Exige o servidor ligado."""
import os, sys, random
from playwright.sync_api import sync_playwright
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, R)
from simulator.tms1000 import TMS1000
from assembler.tms1000.asm import assemble
mode = sys.argv[1] if len(sys.argv) > 1 else "sim"; B = "http://127.0.0.1:8100/"
SRC = """      PAGE 15
      LDX 2
      TCY 5
      TCMIY 9
      TCY 5
      TMA
      A8AAC
      TAMZA
      IA
      TKA
      YNEA
      TDO
      SETR
      DYN
      SBIT 2
      CPAIZ
      LDP 3
      BR LA
      PAGE 3
LA    IMAC
      TAY
      DAN
      BR LA
"""
rom = assemble(SRC)["rom"]
with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/bin/chromium"); c = b.new_context(viewport=dict(width=1360, height=820), bypass_csp=True); pg = c.new_page(); er = []
    # o Playwright avalia strings na pagina, o que a CSP proibe; a CSP e' conferida pelo cabecalho e por uma visita sem bypass
    q = b.new_page(); cs = []; q.on("console", lambda x: cs.append(x.text) if x.type == "error" else None); r = q.goto(B); q.wait_for_timeout(700); assert "default-src 'self'" in r.headers["content-security-policy"] and not cs, cs; q.close()
    pg.on("pageerror", lambda e: er.append(str(e))); pg.on("dialog", lambda d: d.accept())
    pg.goto(B + "#placa/conexao"); pg.click(f"[data-m={mode}]")                                   # sem PIN: tem de pedir
    pg.fill("dialog input", "errado"); pg.click("dialog .go"); pg.wait_for_function("document.querySelector('dialog .bad').textContent.includes('PIN')")
    pg.fill("dialog input", open(f"{R}/data/pin").read().strip()); pg.click("dialog .go")
    pg.wait_for_function(f"document.querySelector('#mode').classList.contains('{mode}')", timeout=8000)
    pg.goto(B + "#programa/editor"); pg.wait_for_selector(".CodeMirror"); pg.evaluate("s => document.querySelector('.CodeMirror').CodeMirror.setValue(s)", SRC); pg.wait_for_timeout(600)
    # entradas virtuais: K = 1011
    pg.goto(B + "#sinais/gpio"); pg.click("[data-src='1']"); pg.wait_for_selector("#lk:not([disabled])"); pg.wait_for_function("!document.querySelector('[data-k]').disabled"); pg.check("#lk")
    for i in (0, 1, 3): pg.click(f"[data-k='{i}']")
    pg.wait_for_function("document.querySelectorAll('#k .lamp.on').length === 3")
    pg.goto(B + "#programa/editor"); pg.wait_for_selector(".CodeMirror"); pg.click("#ld"); pg.wait_for_function("document.querySelector('#toast').textContent.includes('verificado')", timeout=8000)
    pg.goto(B + "#bancada"); pg.wait_for_selector("#b-a"); pg.select_option("#anim", "2.5"); m = TMS1000(rom); get = "(id) => document.querySelector(`#b-${id} [data-f=v]`).textContent"; n = 0
    # RAM, A, X, Y, SL e SR sobrevivem ao reset, como no chip: o modelo parte do que o dispositivo tem
    pg.wait_for_timeout(300); g = lambda k: int(pg.evaluate(get, k), 16); m.a, m.x, m.y, m.sl, m.sr = map(g, ("a", "x", "y", "sl", "sr")); m.ram[:] = pg.evaluate("[...document.querySelectorAll('#b-ram text.ct')].map(t => parseInt(t.textContent, 16))")
    pg.click("[data-c=step]"); m.step(11); pg.wait_for_timeout(300)                                # 1o ciclo: so' busca
    for i in range(26):
        pg.click("[data-c=step]"); m.step(11)
        exp = dict(a=f"{m.a:X}", y=f"{m.y:X}", x=f"{m.x:X}", s=str(m.s), sl=str(m.sl), o=f"{m.o:02X}", pc=f"{m.pc:02X}", pa=f"{m.pa:X}", pb=f"{m.pb:X}", sr=f"{m.sr:02X}")
        try: pg.wait_for_function("e => !document.querySelector('.pht.on') && Object.entries(e).every(([k, v]) => document.querySelector(`#b-${k} [data-f=v]`).textContent === v)", arg=exp, timeout=6000)
        except Exception: sys.exit(f"passo {i + 1}: tela {({k: pg.evaluate(get, k) for k in exp})} != modelo {exp}")
        ram = pg.evaluate("[...document.querySelectorAll('#b-ram text.ct')].map(t => parseInt(t.textContent, 16))"); assert ram == list(m.ram), (i, ram); n += len(exp) + 64
        rr = pg.evaluate("[...document.querySelectorAll('#b-r .pad')].reduce((v, e) => v | (e.classList.contains('on') << e.dataset.b), 0)"); assert rr == m.r, (i, rr, m.r); n += 1
    # breakpoint pela margem do editor
    pg.goto(B + "#programa/editor"); pg.wait_for_selector(".CodeMirror"); pg.wait_for_timeout(300); pg.locator(".CodeMirror-linenumber", has_text="20").first.click(); pg.wait_for_selector(".bp")
    pg.click("[data-c=run]"); pg.wait_for_function("document.querySelector('#toast').textContent.includes('breakpoint')", timeout=8000); assert "PAGE" not in pg.inner_text(".exec >> nth=0") if pg.locator(".exec").count() else True
    pg.locator(".CodeMirror-linenumber", has_text="20").first.click(); pg.wait_for_selector(".bp", state="detached")
    # alta velocidade: a tela tem de dizer que e' amostra
    pg.goto(B + "#bancada"); pg.select_option("#speed", "89"); pg.click("[data-c=run]"); pg.wait_for_function("document.querySelector('#sampled').textContent.includes('Amostrado')", timeout=6000); pg.wait_for_timeout(700)
    # evento amostrado: o opcode do texto, o do diagrama e a soma da ALU tem de ser da mesma instrucao
    for _ in range(12):
        op, ir, al, a_, y_ = pg.evaluate("[document.querySelector('#now .op').textContent, document.querySelector('#b-ir [data-f=v]').textContent, document.querySelector('#b-alu [data-f=e]').textContent, document.querySelector('#b-a [data-f=v]').textContent, document.querySelector('#b-y [data-f=v]').textContent]")
        assert op == ir, (op, ir); assert {"IMAC": a_, "DAN": a_, "TAY": y_}.get(op, al[-1]) == al[-1], (op, al, a_, y_); pg.wait_for_timeout(110)
    pg.screenshot(path=f"{R}/build/ui-{mode}-rapido.png"); pg.click("[data-c=pause]")
    pg.click("[data-c=reset]"); pg.wait_for_timeout(300); pg.click("[data-c=microstep]"); pg.wait_for_selector(".pht.on"); pg.locator("#b-alu").click(); assert "ALU" in pg.inner_text("#detail")
    assert not er, er; b.close()
print(f"{mode}: tela = modelo em 26 instrucoes ({n} valores); PIN, K virtual, breakpoint, amostragem e pulso: PASS")
