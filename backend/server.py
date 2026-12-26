"""RetroMCU Studio: servidor local. Leitura livre na rede local; controle do hardware exige PIN."""
import asyncio, base64, binascii, hashlib, hmac, ipaddress, json, logging, os, re, secrets, socket, sys, time
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal
from fastapi import FastAPI, HTTPException, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT))
from assembler.tms1000 import asm, isa
from backend.link import Link, LinkError
from backend.transport import SerialTransport, find_port, port_users
from simulator.device import SimDevice

DATA = Path(os.environ.get("RETROMCU_DATA", ROOT/"data")); PROGRAMS, TRASH = DATA/"programs", DATA/"trash"
BITSTREAM = ROOT/"build/retromcu.fs"; PORT = int(os.environ.get("RETROMCU_PORT", 8100)); log = logging.getLogger("retromcu")
DOCS = {"historia": ROOT/"HISTORICAL_SPEC.md", "hardware": ROOT/"HARDWARE_SPEC.md", "protocolo": ROOT/"docs/protocol/PROTOCOL.md", "arquitetura": ROOT/"docs/architecture/ARCHITECTURE.md",
        "validacao": ROOT/"docs/validation/VALIDATION.md", "progresso": ROOT/"PROGRESS.md", "leiame": ROOT/"README.md"}
SEG7 = [0x3F, 0x06, 0x5B, 0x4F, 0x66, 0x6D, 0x7D, 0x07, 0x7F, 0x6F, 0x77, 0x7C, 0x39, 0x5E, 0x79, 0x71]
OPLA = {"direta": list(range(32)), "seg7": list(range(16)) + SEG7}
for d in (PROGRAMS, TRASH): d.mkdir(parents=True, exist_ok=True)

def secret_file(name, make):
    p = DATA/name
    if not p.exists():
        fd = os.open(p, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600); os.write(fd, make().encode()); os.close(fd)
    return p.read_text().strip()
PIN = secret_file("pin", lambda: f"{secrets.randbelow(10**6):06d}"); SECRET = secret_file("secret", lambda: secrets.token_hex(32))
TOKEN = hmac.new(SECRET.encode(), b"retromcu1:" + PIN.encode(), hashlib.sha256).hexdigest()

class State:
    dev = None; mode = None; ident = None; error = ""; program = None; clients = set(); lock = asyncio.Lock(); last_total = 0; fails = []; board_cfg = {"opla": "direta", "matrix": 0, "bps": [[0, 0]]*4, "oneshot": False}
S = State()

async def call(fn, *a, **k):
    if not S.dev: raise HTTPException(409, "Nenhum dispositivo conectado.")
    try: return await asyncio.to_thread(fn, *a, **k)
    except LinkError as e: raise HTTPException(409, f"{str(e)[0].upper()}{str(e)[1:]}.")

async def broadcast(msg):
    t = json.dumps(msg, separators=(",", ":"))
    for ws in list(S.clients):
        try: await asyncio.wait_for(ws.send_text(t), 1)
        except Exception: S.clients.discard(ws)

def info():
    p = find_port()
    return dict(type="info", mode=S.mode, ident=S.ident, error=S.error, port=p, users=port_users(p) if p and S.mode != "hw" else [], bitstream=BITSTREAM.exists(), program=S.program, cfg=S.board_cfg, host=socket.gethostname(), port_http=PORT)

async def poller():
    last, quiet, errs = None, 0, 0
    while True:
        await asyncio.sleep(0.05 if S.clients else 0.5)
        if not S.dev or not S.clients or S.lock.locked(): continue
        dev = S.dev
        try:
            sn = await asyncio.to_thread(dev.snapshot); tot = sn["trace_total"]; new = tot - S.last_total if tot >= S.last_total else tot
            ev = (await asyncio.to_thread(dev.read_trace, min(new, 12) if new <= 12 else 1))[0] if new else []
            # `skipped`: instrucoes executadas entre duas amostras e nao mostradas na telemetria
            S.last_total = tot; errs = 0; key = json.dumps(sn); quiet += 1
            if key != last or ev or quiet > 20: last = key; quiet = 0; await broadcast(dict(type="state", snap=sn, events=ev, skipped=max(0, new-len(ev)), t=time.time()))
        except LinkError as e:
            if S.dev is not dev: errs = 0; continue               # desconexao pedida durante a leitura
            errs += 1
            if errs >= 5 and S.dev is dev: await drop(f"A FPGA parou de responder ({e}). A rede e o Raspberry continuam funcionando. Se você apertou o S4 ou o reset da Dock, ou desligou a placa, o circuito se apagou: toque em Gravar RetroMCU na SRAM."); errs = 0
        except Exception: log.exception("poller"); await asyncio.sleep(1)

async def drop(err=""):
    d, S.dev, S.mode, S.ident, S.error = S.dev, None, None, None, err
    if d: await asyncio.to_thread(d.close)
    await broadcast(info())

@asynccontextmanager
async def life(app):
    t = asyncio.create_task(poller()); yield; t.cancel(); await drop()
app = FastAPI(lifespan=life, docs_url=None, redoc_url=None, openapi_url=None)

TAILNET = ipaddress.ip_network("100.64.0.0/10")          # Tailscale: aparelhos da conta do dono, com trafego cifrado
def privado(ip): a = ipaddress.ip_address(ip); return a.is_private or a.version == 4 and a in TAILNET
def local_request(client, host):
    """So' enderecos privados ou do Tailscale, e Host conhecido (barra DNS rebinding)."""
    try:
        if not privado(client): return False
    except ValueError: return False
    h = (host or "").rsplit(":", 1)[0].lower().strip("[]"); me = socket.gethostname().lower()
    try: return privado(h)
    except ValueError: return h in ("localhost", me, me + ".local")
def authed(c): return hmac.compare_digest(c.cookies.get("retromcu", ""), TOKEN)

@app.middleware("http")
async def guard(req: Request, nxt):
    if not local_request(req.client.host if req.client else "", req.headers.get("host")): return JSONResponse({"detail": "Acesso só pela rede local."}, 403)
    if req.method == "POST":
        if req.headers.get("x-retromcu") != "1": return JSONResponse({"detail": "Requisição recusada."}, 403)      # barra CSRF
        if int(req.headers.get("content-length") or 0) > 500_000: return JSONResponse({"detail": "Arquivo grande demais."}, 413)
        if req.url.path not in ("/api/login", "/api/assemble", "/api/disassemble") and not authed(req): return JSONResponse({"detail": "Informe o PIN para controlar o hardware."}, 401)
    r = await nxt(req)
    r.headers["Content-Security-Policy"] = "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self' ws: wss:; frame-ancestors 'none'"
    r.headers["X-Content-Type-Options"] = "nosniff"; r.headers["Cache-Control"] = "no-cache"; return r

# ---------------- sessao ----------------
class Login(BaseModel): pin: str = Field(max_length=20)
@app.post("/api/login")
async def login(b: Login, req: Request):
    now = time.time(); S.fails = [t for t in S.fails if now-t < 60]
    if len(S.fails) >= 5: raise HTTPException(429, "Muitas tentativas. Espere um minuto.")
    if not hmac.compare_digest(b.pin.strip().encode(), PIN.encode()): S.fails.append(now); raise HTTPException(401, "PIN incorreto.")
    r = JSONResponse({"ok": True}); r.set_cookie("retromcu", TOKEN, max_age=30*86400, httponly=True, samesite="strict"); return r
@app.get("/api/info")
async def get_info(req: Request): return {**info(), "authed": authed(req), "boards": json.loads((ROOT/"fpga/boards/tang-primer-20k-dock/board.json").read_text())}

# ---------------- conexao ----------------
class Connect(BaseModel): mode: Literal["hw", "sim", "none"]
@app.post("/api/connect")
async def connect(b: Connect):
    async with S.lock:
        await drop(); S.program = None; S.board_cfg = {"opla": "direta", "matrix": 0, "bps": [[0, 0]]*4, "oneshot": False}
        if b.mode == "sim": S.dev = SimDevice(); S.ident = S.dev.ident()
        elif b.mode == "hw":
            t = None
            try:
                t = await asyncio.to_thread(SerialTransport); l = Link(t); S.ident = await asyncio.to_thread(l.ident)
                await asyncio.to_thread(l.pause); await asyncio.to_thread(l.write_opla, OPLA["direta"])
                for i in range(4): await asyncio.to_thread(l.breakpoint, i, 0, 0)
                await asyncio.to_thread(l.config, 0x30, 0); await asyncio.to_thread(l.trace_ctrl, 0); S.dev = l
            except LinkError as e:
                if t: t.close()
                m = str(e); hint = " Carregue o bitstream do RetroMCU na placa." if "não respondeu" in m or "bitstream" in m or "sincronismo" in m else ""
                S.error = f"{m[0].upper()}{m[1:]}.{hint}"; S.ident = None; await broadcast(info()); raise HTTPException(409, S.error)
        S.mode = b.mode if b.mode != "none" else None; S.last_total = 0
    await broadcast(info()); return info()
@app.post("/api/program_fpga")
async def program_fpga():
    """Grava SOMENTE a SRAM, e somente o bitstream fixo do projeto."""
    if not BITSTREAM.exists(): raise HTTPException(409, "Bitstream ausente. Rode scripts/build.sh.")
    if S.lock.locked(): raise HTTPException(409, "Há outra operação em andamento.")
    async with S.lock:
        p = find_port(); u = port_users(p) if p else []
        if u: raise HTTPException(409, f"A placa está em uso por outro programa: {u[0]['cmd']} (PID {u[0]['pid']}).")
        await drop()
        pr = await asyncio.create_subprocess_exec(str(ROOT/"scripts/program.sh"), str(BITSTREAM), stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT)
        try: out, _ = await asyncio.wait_for(pr.communicate(), 60)
        except asyncio.TimeoutError: pr.kill(); raise HTTPException(504, "A gravação demorou demais.")
        if pr.returncode: raise HTTPException(500, "Falha ao programar: " + re.sub(r"[^\n]*%\r?", "", out.decode(errors="replace"))[-300:])
        await asyncio.sleep(.5)
    return {"ok": True}

# ---------------- execucao ----------------
class Cmd(BaseModel):
    cmd: Literal["run", "pause", "reset", "step", "microstep", "div", "config", "opla", "opla_table", "breakpoint", "trace"]
    n: int = Field(1, ge=1, le=5000); div: int = Field(89, ge=0, le=0xFFFFFF); flags: int = Field(0x30, ge=0, le=0x3F); virt: int = Field(0, ge=0, le=31); matrix: int = Field(0, ge=0, le=0xFFFF)
    name: Literal["direta", "seg7"] = "direta"; table: list[int] = Field(default_factory=list, max_length=32)
    slot: int = Field(0, ge=0, le=3); kind: int = Field(0, ge=0, le=5); value: int = Field(0, ge=0, le=1023); oneshot: bool = False
@app.post("/api/cmd")
async def cmd(b: Cmd):
    async with S.lock:
        d = S.dev; c = S.board_cfg                              # so' depois da trava: uma reconexao em andamento troca o dispositivo
        if b.cmd in ("run", "pause", "reset"): await call(lambda: getattr(d, b.cmd)())
        elif b.cmd == "step": await call(lambda: d.step(b.n))
        elif b.cmd == "microstep": await call(lambda: d.microstep(min(b.n, 255)))
        elif b.cmd == "div": await call(lambda: d.set_div(b.div))
        elif b.cmd == "config": await call(lambda: d.config(b.flags, b.virt, b.matrix)); c["matrix"] = b.matrix
        elif b.cmd in ("opla", "opla_table"):
            t = OPLA[b.name] if b.cmd == "opla" else b.table
            if len(t) != 32 or any(not 0 <= v <= 255 for v in t): raise HTTPException(422, "A tabela precisa de 32 valores de 0 a 255.")
            await call(lambda: with_pause(d, lambda: d.write_opla(t))); c["opla"] = b.name if b.cmd == "opla" else "personalizada"
        elif b.cmd == "breakpoint": await call(lambda: d.breakpoint(b.slot, b.kind, b.value)); c["bps"] = [*c["bps"][:b.slot], [b.kind, b.value], *c["bps"][b.slot+1:]]
        elif b.cmd == "trace": await call(lambda: d.trace_ctrl(b.oneshot)); c["oneshot"] = b.oneshot; S.last_total = 0
    if b.cmd in ("opla", "opla_table", "breakpoint", "config", "trace"): await broadcast(info())
    return {"ok": True}
def with_pause(d, fn):
    r = d.snapshot()["running"]
    if r: d.pause(); time.sleep(.005)
    v = fn()
    if r: d.run()
    return v

# ---------------- programas ----------------
class Source(BaseModel): source: str = Field(max_length=asm.MAX_SOURCE)
def result(src, r): return dict(ok=r["ok"], errors=r["errors"], warnings=r["warnings"], used=r["used"], symbols=r["symbols"], listing=[{**i, "text": i["op"] + ("" if i["value"] is None else f" {i['value']}")} for i in r["listing"]],
        text=asm.listing_text(src, r), hex=asm.to_ihex(r["rom"]) if r["ok"] else "", bin=base64.b64encode(r["rom"]).decode() if r["ok"] else "")
@app.post("/api/assemble")
def assemble(b: Source): return result(b.source, asm.assemble(b.source))
class Load(BaseModel):
    kind: Literal["asm", "hex", "bin"]; data: str = Field(max_length=asm.MAX_SOURCE); name: str = Field("sem nome", max_length=60); run: bool = False
def to_rom(b):
    if b.kind == "asm":
        r = asm.assemble(b.data)
        if not r["ok"]: raise HTTPException(422, "O programa tem erros de montagem.")
        return r["rom"], {str(i["addr"]): i["line"] for i in r["listing"]}
    try: rom = asm.from_ihex(b.data) if b.kind == "hex" else base64.b64decode(b.data, validate=True)
    except (ValueError, binascii.Error) as e: raise HTTPException(422, f"Arquivo inválido: {e}.")
    if not 0 < len(rom) <= 1024: raise HTTPException(422, "O binário precisa ter de 1 a 1024 bytes.")
    return bytes(rom).ljust(1024, b"\0"), {}
@app.post("/api/disassemble")
def disassemble(b: Load): rom, _ = to_rom(b); return {"lines": asm.disassemble(rom)}
@app.post("/api/load")
async def load(b: Load):
    rom, lines = to_rom(b)
    def go():
        d = S.dev; d.pause(); time.sleep(.005); d.write_prog(rom); back = d.read_prog()
        if back != rom: raise LinkError("a verificação da memória de programa falhou")
        d.reset(); d.trace_ctrl(0)
        if b.run: d.run()
    async with S.lock: await call(go); S.last_total = 0; S.board_cfg["oneshot"] = False
    S.program = dict(name=b.name, source=b.data if b.kind == "asm" else None, lines=lines, sha=hashlib.sha256(rom).hexdigest()[:12]); await broadcast(info()); return {"ok": True, "sha": S.program["sha"]}
@app.get("/api/prog")
async def prog():
    d = S.dev; rom = await call(lambda: with_pause(d, d.read_prog)); return {"lines": asm.disassemble(rom), "hex": asm.to_ihex(rom), "bin": base64.b64encode(rom).decode()}
@app.get("/api/trace")
async def trace(): d = S.dev; ev, lost = await call(d.read_trace); return {"events": ev, "lost": lost}
@app.get("/api/isa")
def get_isa(): return {"ops": {m: dict(code=b, kind=k, text=t, status=m in isa.AFFECTS_STATUS, micro=isa.MICRO[m]) for m, (b, k, t) in isa.OPS.items()}, "seq": isa.SEQ, "decode": [(lambda d: d[0] if d[1] is None else f"{d[0]} {d[1]}")(isa.decode(i)) for i in range(256)]}

def ppath(name):
    if not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9 _-]{0,39}", name): raise HTTPException(422, "Use de 1 a 40 letras sem acento, números, espaço, - ou _.")
    return PROGRAMS/f"{name}.asm"
@app.get("/api/programs")
def programs(): return [dict(name=p.stem, size=p.stat().st_size, mtime=p.stat().st_mtime) for p in sorted(PROGRAMS.glob("*.asm"), key=lambda p: -p.stat().st_mtime)]
@app.get("/api/programs/{name}")
def program(name: str):
    p = ppath(name)
    if not p.exists(): raise HTTPException(404, "Programa não encontrado.")
    return {"name": name, "source": p.read_text()}
class Save(Source): name: str
@app.post("/api/programs")
def save(b: Save): p = ppath(b.name); t = p.with_suffix(".tmp"); t.write_text(b.source); t.replace(p); return {"ok": True}
class Name(BaseModel): name: str
@app.post("/api/programs/delete")
def delete(b: Name):
    p = ppath(b.name)
    if not p.exists(): raise HTTPException(404, "Programa não encontrado.")
    p.rename(TRASH/f"{int(time.time())}-{b.name}.asm"); return {"ok": True}
@app.get("/api/experiments")
def experiments():
    out = json.loads((ROOT/"experiments/experiments.json").read_text())
    for e in out: e["source"] = (ROOT/f"experiments/{e['file']}").read_text()
    return out
@app.get("/api/docs/{name}")
def docs(name: str):
    if name not in DOCS or not DOCS[name].exists(): raise HTTPException(404, "Documento não encontrado.")
    return Response(DOCS[name].read_text(), media_type="text/plain; charset=utf-8")

@app.websocket("/ws")
async def ws(w: WebSocket):
    o = w.headers.get("origin", "").split("://")[-1]
    if not local_request(w.client.host if w.client else "", w.headers.get("host")) or o != w.headers.get("host") or len(S.clients) >= 20: await w.close(1008); return
    await w.accept(); S.clients.add(w)
    try:
        await w.send_text(json.dumps(info()))
        if S.dev: await w.send_text(json.dumps(dict(type="state", snap=await asyncio.to_thread(S.dev.snapshot), events=[], skipped=0, t=time.time())))
        while True: await w.receive_text()                       # o navegador so' escuta por aqui; comandos vao por POST autenticado
    except (WebSocketDisconnect, RuntimeError, LinkError): pass
    finally: S.clients.discard(w)

@app.get("/")
def index(): return FileResponse(ROOT/"frontend/index.html")
app.mount("/", StaticFiles(directory=ROOT/"frontend"))
if __name__ == "__main__":
    import uvicorn; print(f"RetroMCU Studio: http://{socket.gethostname()}.local:{PORT}  PIN em {DATA/'pin'}", flush=True); uvicorn.run(app, host="0.0.0.0", port=PORT, log_level="warning")
