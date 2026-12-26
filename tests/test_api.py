"""API: autenticacao, CSRF, Host, entradas invalidas, carga e paridade simulacao/FPGA. Uso: test_api.py [sim|hw]. Exige o servidor ligado."""
import sys, time, json, base64, os
from playwright.sync_api import sync_playwright
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); mode = sys.argv[1] if len(sys.argv) > 1 else "sim"; B = "http://127.0.0.1:8100/api/"; H = {"X-RetroMCU": "1"}
n = 0
def ok(c, m):
    global n; assert c, m; n += 1
with sync_playwright() as p:
    a = p.request.new_context(); g = lambda u: a.get(B + u); post = lambda u, d, h=H: a.post(B + u, data=d, headers=h)
    for u, d in (("connect", {"mode": "none"}), ("cmd", {"cmd": "run"}), ("load", {"kind": "asm", "data": "", "name": "x"}), ("program_fpga", {}), ("programs", {"name": "x", "source": ""}), ("programs/delete", {"name": "x"})): ok(post(u, d).status == 401, f"{u} sem PIN")
    ok(post("login", {"pin": "0000000"}).status in (401, 403), "PIN errado"); ok(g("info").json()["authed"] is False, "authed")
    ok(post("login", {"pin": open(f"{R}/data/pin").read().strip()}).ok, "login"); ok(g("info").json()["authed"] is True, "authed apos login")
    ok(post("cmd", {"cmd": "run"}, {}).status == 403, "sem cabecalho anti-CSRF"); ok(a.get(B + "info", headers={"Host": "evil.example"}).status in (400, 403), "Host estranho")
    ok(post("cmd", {"cmd": "rm -rf"}).status in (400, 422), "comando desconhecido"); ok(g("programs/..%2F..%2Fpin").status in (400, 404, 422), "caminho fora da pasta"); ok(post("programs", {"name": "../x", "source": ""}).status in (400, 422), "nome com barra"); ok(a.get("http://127.0.0.1:8100/../data/pin").status in (400, 404), "arquivo estatico fora da pasta")
    ok(post("connect", {"mode": mode}).ok, "conectar"); i = g("info").json(); ok(i["mode"] == mode, "modo")
    ok(not post("load", {"kind": "hex", "data": ":00", "name": "x"}).ok, "HEX invalido"); ok(not post("load", {"kind": "asm", "data": " FOO", "name": "x"}).ok, "asm invalido"); ok(post("cmd", {"cmd": "div", "div": -1}).status in (400, 422), "div invalido")
    X = g("experiments").json(); ok(len(X) == 12, "experimentos"); r = post("assemble", {"source": X[2]["source"]}).json(); ok(r["ok"], "monta")
    ok(post("load", {"kind": "asm", "data": X[2]["source"], "name": "t"}).ok, "carga"); m = g("prog").json(); ok(m["bin"] == r["bin"], "leitura de volta = montagem"); ok(post("load", {"kind": "bin", "data": r["bin"], "name": "t"}).ok, "carga BIN"); ok(post("load", {"kind": "hex", "data": m["hex"], "name": "t"}).ok, "carga HEX"); ok(g("prog").json()["bin"] == r["bin"], "BIN = HEX")
    post("cmd", {"cmd": "div", "div": 89}); post("cmd", {"cmd": "reset"}); post("cmd", {"cmd": "step", "n": 300}); time.sleep(.3); t = g("trace").json(); ok(t["lost"] == 0 and len(t["events"]) == 299, "traco: 300 ciclos = 1 so' de busca + 299 instrucoes"); c = [e["cycle"] for e in t["events"]]; ok(c == list(range(c[0], c[0] + len(c))), "ciclos seguidos")
    ok(post("programs", {"name": "teste api", "source": "x"}).ok and g("programs/teste%20api").json()["source"] == "x" and post("programs/delete", {"name": "teste api"}).ok, "programas")
    for _ in range(6): ok(post('connect', {'mode': mode}).ok, 'reconectar')
    for d in ("historia", "hardware", "protocolo"): ok(g("docs/" + d).ok, d)
    ok(g("docs/passwd").status in (400, 404, 422), "doc desconhecido")
print(f"{mode}: {n} verificacoes PASS")
