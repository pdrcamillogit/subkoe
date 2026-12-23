"""Abre dist/Subkoe como num PC limpo: primeiro uso, uso normal e segunda cópia. Mostra janelas por alguns segundos."""
import ctypes, json, os, shutil, subprocess, sys, time
from ctypes import wintypes
from pathlib import Path
from PySide6.QtGui import QGuiApplication
R = Path(__file__).resolve().parent.parent; EXE = R / "dist/Subkoe/Subkoe.exe"; u = ctypes.windll.user32; app = QGuiApplication([])
def janelas(pid):
    o = []
    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def f(h, _):
        p = wintypes.DWORD(); u.GetWindowThreadProcessId(h, ctypes.byref(p)); t = ctypes.create_unicode_buffer(99); u.GetWindowTextW(h, t, 99)
        if p.value == pid and u.IsWindowVisible(h): o.append((h, t.value))
        return True
    u.EnumWindows(f, 0); return o
def abrir(dados, nome, espera, seg):
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(("PYTHON", "VIRTUAL"))}
    env.update(PATH=r"C:\Windows\System32;C:\Windows", LEGENDA_DADOS=str(dados)); log = dados / "legenda.log"; log.unlink(True)
    t = time.monotonic(); p = subprocess.Popen([EXE], env=env, cwd="C:\\")
    try:
        while time.monotonic() - t < seg and not (log.exists() and any(e in log.read_text("utf-8") for e in espera)): time.sleep(.3)
        pronto = time.monotonic() - t; time.sleep(3); js = janelas(p.pid); print(nome, "%.1fs" % pronto, js, "vivo", p.poll() is None)
        for i, (h, _) in enumerate(js): app.primaryScreen().grabWindow(h).save(str(R / f"tmp/f/x_{nome}{i}.png"))
        q = subprocess.Popen([EXE], env=env, cwd="C:\\")
        try: print("  segunda cópia saiu:", q.wait(10))
        except subprocess.TimeoutExpired: q.kill(); print("  SEGUNDA CÓPIA FICOU")
        print("   " + "\n   ".join(log.read_text("utf-8").splitlines()[-8:]))
    finally: p.kill(); p.wait()
n = R / "tmp/novo"; shutil.rmtree(n, True); n.mkdir(parents=True); abrir(n, "novo", ["Captura"], 15)
d = Path(sys.argv[1]); (d / "config.json").write_text(json.dumps({"configurado": True, "processo": "explorer.exe", "interface": "pt", "destino": "pt", "modelo": "large-v3-turbo", "janela": [60, 60, 700, 200]}))
abrir(d, "uso", ["em cuda" if (d / "modelos").exists() else "ouvindo", "falhou", "Traceback"], 40)
