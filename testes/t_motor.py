"""Motor com áudio de verdade: sem modelo, só nuvem, modelo leve no processador, troca e reserva."""
import os, sys, tempfile, time, wave
from pathlib import Path
raiz = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(raiz))
d = Path(tempfile.mkdtemp(dir=raiz / "tmp")); os.environ["LEGENDA_DADOS"] = str(d)
import numpy as np, base, motor, nuvem, preparo, voz
w = wave.open(sys.argv[1]); q = w.getframerate(); b = np.frombuffer(w.readframes(w.getnframes()), np.int16) / 32768
x = np.interp(np.arange(0, len(b) / q, 1 / 16000), np.arange(len(b)) / q, b); x = (x / abs(x).max() * .4).astype(np.float32)
leg, st = [], []; cfg = {**base.PADRAO, "modelo": "small", "destino": "pt", "origem": "en"}
m = motor.Motor(cfg, lambda *a: leg.append(a), st.append)
def falar():
    n = len(leg); t = time.monotonic()
    for p in np.array_split(np.concatenate([x, np.zeros(16000, np.float32)]), 40): m.receber(p)
    while len(leg) == n and time.monotonic() - t < 25: time.sleep(.05)
    assert len(leg) > n, st; print("  %.1fs %s -> %s" % (time.monotonic() - t, leg[-1][2], leg[-1][3]))
m.start(); time.sleep(1); assert st == ["sem_modelo"] and not m.pronto.is_set()
nuvem.transcrever = lambda *a, **k: ("en", "Where do you live?"); base.chaves.mapa["elevenlabs"] = "k"; cfg["nuvem"] = True
time.sleep(.6); assert m.pronto.is_set(); falar(); assert leg[-1][2] == "Where do you live?"
v = voz.MotorVoz(cfg, m, None); v.start(); time.sleep(.8); assert not v.pronto.is_set()  # sua voz nunca usa a nuvem
preparo.MODELOS = Path(sys.argv[2]); m.carregar()
t = time.monotonic()
while "pronto" not in st and time.monotonic() - t < 30: time.sleep(.1)
assert st[-1] == "pronto", st; time.sleep(.6); assert v.pronto.is_set()
def cai(*a, **k): raise OSError("sem rede")
nuvem.transcrever = cai; falar(); assert "live" in leg[-1][2].lower()
if len(sys.argv) > 3 and preparo.tem_nvidia():
    preparo.MODELOS = Path(sys.argv[3]) / "modelos"; preparo.NVIDIA = Path(sys.argv[3]) / "nvidia"; cfg["modelo"] = "large-v3-turbo"; cfg["nuvem"] = False; n = len(st); m.carregar()
    while "pronto" not in st[n:] and time.monotonic() - t < 60 and "erro_modelo" not in st: time.sleep(.1)
    print("  troca:", st[n:]); assert m.carregado == "large-v3-turbo"; falar(); falar()
print("motor OK", flush=True); os._exit(0)
