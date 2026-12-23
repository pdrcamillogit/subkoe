"""Monta o zip de distribuição a partir de dist/Subkoe e confere que nada pessoal foi junto."""
import hashlib
import importlib.metadata as md
import re
import shutil
import sys
import zipfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
VERSAO = re.search(r'VERSAO = "\w+", "(.+)"', (RAIZ / "base.py").read_text("utf-8")).group(1)
P = RAIZ / "dist" / "Subkoe"
if (P / "dados").exists():
    sys.exit("dist/Subkoe/dados existe: gere o programa de novo antes de empacotar")
for guia in ("LEIA-ME.txt", "LICENSE"):
    shutil.copy(RAIZ / guia, P)
lic = P / "licencas"
lic.mkdir(exist_ok=True)
lista = []
for d in md.distributions():
    n = d.metadata["Name"]
    if n.lower() in ("pip", "setuptools", "pyinstaller", "pyinstaller-hooks-contrib", "altgraph", "pefile", "pywin32-ctypes"):
        continue
    lista.append(f"{n} {d.version}: {d.metadata.get('License-Expression') or (d.metadata.get('License') or 'ver site').splitlines()[0]}")
    for f in d.files or []:
        if re.search(r"licen[sc]e|copying|notice", f.name, re.I) and f.locate().is_file():
            shutil.copy(f.locate(), lic / f"{n}-{f.name}")
py = Path(sys.base_prefix) / "LICENSE.txt"
if py.exists():
    shutil.copy(py, lic / "Python-LICENSE.txt")
(lic / "LISTA.txt").write_text("\n".join(sorted(lista)) + "\n\nModelos baixados no primeiro uso: Whisper small e large-v3-turbo (MIT).\n"
                               "Bibliotecas CUDA: baixadas da NVIDIA pelo PyPI, sob a licença da NVIDIA.\n", "utf-8")
ruim = [re.compile(x) for x in (rb"sk-or-v1-[0-9a-f]{40}", rb"sk_[0-9a-f]{40}", re.escape(Path.home().name.encode()) + rb"[\\/@]")]
arqs = [f for f in P.rglob("*") if f.is_file()]
for f in arqs:
    if f.name in ("chaves.json", "config.json", "chave.txt") and f.parent.name in ("Subkoe", "dados") or f.suffix == ".log":
        sys.exit(f"arquivo pessoal no pacote: {f}")
    b = f.read_bytes()
    for r in ruim:
        if r.search(b):
            sys.exit(f"dado pessoal em {f}: {r.pattern}")
saida = RAIZ / "dist" / f"Subkoe-{VERSAO}.zip"
with zipfile.ZipFile(saida, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
    for f in arqs:
        z.write(f, Path("Subkoe") / f.relative_to(P))
print(saida, f"{saida.stat().st_size / 1e6:.0f} MB, {len(arqs)} arquivos, sha256", hashlib.sha256(saida.read_bytes()).hexdigest())
