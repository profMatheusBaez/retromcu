"""Carrega programas e manda comandos enquanto outra tela reconecta: nunca pode dar erro interno (500). Usa um servidor proprio, em simulacao."""
import asyncio, os, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [R, R + "/backend"]
import server as V
async def main():
    n = dict(ok=0, sem=0)
    async def tenta(f):
        try: await f; n["ok"] += 1
        except V.HTTPException as e: assert e.status_code == 409, e; n["sem"] += 1
    for k in range(150):
        await V.connect(V.Connect(mode="sim" if k % 5 else "none"))
        await asyncio.gather(V.connect(V.Connect(mode="sim")), *(tenta(V.load(V.Load(kind="asm", data="      PAGE 15\nFIM   BR FIM\n"))) for _ in range(2)), *(tenta(V.cmd(V.Cmd(cmd=c))) for c in ("reset", "step")))
    assert n["ok"] == 600, n; print("reconexao durante carga e comandos: 600 pedidos, nenhum erro interno: PASS")
asyncio.run(main())
