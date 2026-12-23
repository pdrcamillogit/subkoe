"""Gera as fotos do README, com falas inventadas. Nada aparece na tela."""
import os, sys, tempfile
from pathlib import Path
raiz = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(raiz))
(raiz / "tmp").mkdir(exist_ok=True); os.environ["LEGENDA_DADOS"] = tempfile.mkdtemp(dir=raiz / "tmp")
import base, contas, legenda as L, painel as P
from PySide6.QtCore import Qt
from PySide6.QtGui import QImage, QPainter
from PySide6.QtTest import QTest
app = L.QApplication([]); contas.saldo = lambda n, k: None
def abrir(**k):
    j = L.Janela(L.completar({**base.PADRAO, "configurado": True, "destino": k["interface"], **k})); j.hide()
    p = P.Painel(j, L.icone_app(), app.quit); p.setAttribute(Qt.WA_DontShowOnScreen); p.show(); p.st_mot = "pronto"; p.status_captura("ouvindo"); return p
def foto(p): QTest.qWait(350); return p.grab().toImage()
def juntar(nome, *ims):
    im = QImage(sum(i.width() for i in ims) + 20 * (len(ims) - 1), ims[0].height(), QImage.Format_ARGB32); im.fill(0); q = QPainter(im); x = 0
    for i in ims: q.drawImage(x, 0, i); x += i.width() + 20
    q.end(); im.save(str(raiz / "docs" / nome))
for l in ("pt", "en", "ja"):
    p = abrir(interface=l)
    falas = (("en", "I'm from Korea, and you, where do you live?", "Sou da Coreia. E você, mora onde?"), ("ja", "最近仕事がマジでしんどくてさ", "O trabalho tá puxado demais ultimamente")) if l == "pt" else (
        ("pt", "Sou do Brasil, e você, mora onde?", "I'm from Brazil. How about you?"), ("ja", "最近仕事がマジでしんどくてさ", "Work has been so rough lately")) if l == "en" else (
        ("en", "I'm from Canada, how about you?", "カナダから来たよ。きみは？"), ("ko", "요즘 일이 너무 힘들어", "最近、仕事がほんとにきつくてさ"))
    for n, f in enumerate(falas): p.nova_legenda(n, *f)
    for v in range(60): p.palco.empurrar(abs((v * 37) % 23 - 11) / 14 * (v > 25))
    a = foto(p); p.trocar_aba(3); b = foto(p); juntar(f"tela-{l}.png", a, b)
    p = abrir(interface=l, configurado=False); s = p.assistente; s.pilha.setCurrentWidget(s.t_modo); a = foto(p); p.assistente.pilha.setCurrentWidget(s.contas["elevenlabs"]); juntar(f"comecar-{l}.png", a, foto(p))
print("fotos OK", flush=True); os._exit(0)
