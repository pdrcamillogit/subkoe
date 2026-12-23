"""Chaves: migração, cifra, leitura em outro início e conferência com os serviços (sem gastar crédito)."""
import json, os, shutil, sys, tempfile
from pathlib import Path
raiz = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(raiz))
d = Path(tempfile.mkdtemp(dir=raiz / "tmp")); os.environ["LEGENDA_DADOS"] = str(d)
falsa = "sk-or-v1-" + "a1" * 32
(d / "chave.txt").write_text(falsa); (d / "config.json").write_text('{"fonte": "grande", "janela": [1, "x"], "destino": "ja", "lixo": 3}')
import base, contas
assert base.chaves.ler("openrouter") == falsa and not (d / "chave.txt").exists()
assert falsa not in (d / "chaves.json").read_text()
assert base.Chaves().ler("openrouter") == falsa
base.chaves.guardar("openrouter", ""); assert base.Chaves().ler("openrouter") == ""
c = base.carregar_cfg(); assert c["fonte"] == 24 and c["janela"] is None and c["destino"] == "ja" and "lixo" not in c
(d / "chaves.json").write_text('{"openrouter": "AAAA"}'); assert base.Chaves().ler("openrouter") == ""  # veio de outro PC
(d / "config.json").write_text("{quebrado"); assert base.carregar_cfg() == base.PADRAO
assert contas.limpar("key: sk_" + "b" * 48 + "\n") == ("elevenlabs", "sk_" + "b" * 48)
assert contas.limpar(falsa)[0] == "openrouter" and contas.limpar("oi")[0] is None
assert contas.conferir("openrouter", falsa) == "errada" and contas.conferir("elevenlabs", "sk_" + "0" * 48) == "errada"
if len(sys.argv) > 1:  # com as chaves de verdade de quem desenvolve
    for n, a in (("openrouter", "chave.txt"), ("elevenlabs", "chave_elevenlabs.txt")):
        k = (Path(sys.argv[1]) / a).read_text().strip(); print(n, contas.conferir(n, k), contas.saldo(n, k))
shutil.rmtree(d); print("chaves OK")
