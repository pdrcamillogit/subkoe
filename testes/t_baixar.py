"""Download: retomada, arquivo trocado, cancelamento, queda de rede e extração do pacote."""
import hashlib, http.server, io, os, shutil, sys, tempfile, threading, zipfile
from pathlib import Path
raiz = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(raiz))
d = Path(tempfile.mkdtemp(dir=raiz / "tmp")); os.environ["LEGENDA_DADOS"] = str(d)
import preparo
dado = os.urandom(3_000_000); z = io.BytesIO()
with zipfile.ZipFile(z, "w") as f:
    f.writestr("nvidia/cublas/bin/a.dll", b"dll"); f.writestr("nvidia/bin/../../../fora.dll", b"x"); f.writestr("nvidia/leia.txt", b"n")
arqs = {"/m": dado, "/w": z.getvalue()}; pedidos = []; corta = [True]
class S(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        c = arqs[self.path]; r = self.headers.get("Range"); i = int(r[6:-1]) if r else 0; pedidos.append(i)
        self.send_response(206 if r else 200); self.send_header("Content-Length", len(c) - i); self.end_headers()
        if corta[0] and self.path == "/m":
            corta[0] = False; self.wfile.write(c[i:i + 1_000_000]); self.connection.close(); return
        self.wfile.write(c[i:])
    def log_message(self, *a): pass
s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), S); threading.Thread(target=s.serve_forever, daemon=True).start()
u = f"http://127.0.0.1:{s.server_port}"; sha = lambda b: hashlib.sha256(b).hexdigest()
fim, passos = [], []
def rodar(lista, parar=False):
    preparo.falta = lambda n: lista
    p = preparo.Preparo("x", lambda a, b: (passos.append(a), parar and p.parar.set()), fim.append); p.start(); p.join(40); return fim[-1]
w = z.getvalue()
assert rodar([(d / "m.bin", u + "/m", len(dado), sha(dado), False), (preparo.NVIDIA / "cublas.whl", u + "/w", len(w), sha(w), True)]) is None
assert (d / "m.bin").read_bytes() == dado and len(pedidos) == 3 and pedidos[1] > 0, pedidos
assert passos[-1] == len(dado) + len(w) and passos == sorted(passos)
n = preparo.NVIDIA / "cublas"; assert (n / "a.dll").exists() and (n / ".completo").exists() and (n / "fora.dll").exists() and not list(raiz.glob("fora.dll"))
assert rodar([(d / "n.bin", u + "/m", len(dado), "0" * 64, False)]) == "arquivo" and not (d / "n.bin").exists() and not (d / "n.bin.parte").exists()
assert rodar([(d / "c.bin", u + "/m", len(dado), sha(dado), False)], True) == "cancelado" and (d / "c.bin.parte").exists()
assert rodar([(d / "g.bin", u + "/m", 10 ** 15, None, False)]) == "disco"
preparo.Preparo._baixar = lambda *a: (_ for _ in ()).throw(ConnectionError("x")); preparo.threading.Event.wait = lambda s, t=None: False
p = preparo.Preparo("x", lambda *a: None, fim.append); preparo.falta = lambda n: [(d / "r.bin", u, 5, None, False)]; p.run(); assert fim[-1] == "rede"
s.shutdown(); shutil.rmtree(d); print("baixar OK")
