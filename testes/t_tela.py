"""Interface: primeiro uso, troca de modo, avisos, idioma do programa e pausa. Nada aparece na tela."""
import os, shutil, sys, tempfile
from pathlib import Path
raiz = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(raiz))
d = Path(tempfile.mkdtemp(dir=raiz / "tmp")); os.environ["LEGENDA_DADOS"] = str(d)
import base, contas, legenda as L, painel as P, preparo
from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest
class Fora:  # sem janelas na tela durante o teste
    pass
for c in (P.Painel, L.Janela):
    ini = c.__init__
    c.__init__ = lambda self, *a, _i=ini, **k: (_i(self, *a, **k), self.setAttribute(Qt.WA_DontShowOnScreen))[0]
app = L.QApplication([]); clique = lambda w, pos=QPoint(): QTest.mouseClick(w, Qt.LeftButton, pos=pos)
resposta = ["errada"]; contas.conferir = lambda n, k: resposta[0]; contas.saldo = lambda n, k: (5.0, "US$") if n == "openrouter" else (1000, "cr")
base.PADRAO["interface"] = "pt"; baixou = []
class PreparoFalso:
    def __init__(s, n, andar, fim): s.ao_andar, s.ao_fim, s.nome = andar, fim, n; s.parar = type("E", (), {"set": lambda _: s.ao_fim("cancelado")})()
    def start(s): baixou.append(s)
preparo.Preparo = PreparoFalso
g = L.Programa(app, L.completar(base.carregar_cfg())); p = g.painel; p.show()
a = p.assistente; assert p.geral.currentWidget() is a and not g.jan.isVisible()
# idioma -> modo com chaves -> chave errada -> chave certa -> pula a segunda -> baixar
clique(next(b for b in a.t_idioma.findChildren(P.Botao) if b.text() == "Español")); assert g.cfg["destino"] == "es" and g.cfg["mic_origem"] == "es"
clique(a.chave); c = a.contas["elevenlabs"]; assert a.pilha.currentWidget() is c
app.clipboard().blockSignals(True)
c.campo.setText("sk_" + "z" * 48); QTest.qWait(600); assert "recusou" in c.res.text() and not base.chaves.ler("elevenlabs")
c.campo.setText("sk-or-v1-" + "z" * 48); QTest.qWait(450); assert "não parece" in c.res.text()
resposta[0] = "ok"; c.campo.setText("sk_" + "y" * 48); QTest.qWait(600); assert base.chaves.ler("elevenlabs") and "1.000" in c.res.text(), c.res.text()
clique(c.fim); assert g.cfg["nuvem"] and a.pilha.currentWidget() is a.contas["openrouter"]
clique(a.contas["openrouter"].fim); assert not g.cfg["ia"] and a.pilha.currentWidget() is a.t_baixar
assert "GB" in a.botao.text() or "MB" in a.botao.text(); clique(a.botao)
assert p.geral.currentWidget() is p.corpo and baixou and g.cfg["configurado"] and not g.jan.isVisible()
# a legenda só aparece com o jogo aberto, ou na aba Visual para posicionar
clique(p.abas[3]); assert g.jan.isVisible(); clique(p.abas[0]); assert not g.jan.isVisible()
clique(p.abas[3]); p.hide(); assert not g.jan.isVisible(); p.show(); assert g.jan.isVisible(); clique(p.abas[0])
g.sinais.captura.emit("ouvindo"); assert g.jan.isVisible(); g.sinais.captura.emit("aguardando"); assert not g.jan.isVisible()
# com a nuvem ligada já ouve enquanto baixa
g.sinais.motor.emit("sem_modelo"); g.sinais.captura.emit("ouvindo"); assert p.palco.estado == "Ouvindo" and p.barra.isVisible()
baixou[-1].ao_andar(1e9, 2.873e9); app.processEvents(); assert p.txt_aviso.text() == "1,0 GB / 2,9 GB", p.txt_aviso.text()
# troca de idioma do programa no meio do download, com histórico
g.sinais.legenda.emit(1, "en", "hi", "hola"); clique(p.lingua, QPoint(200, 20)); QTest.qWait(500); q = g.painel
assert q is not p and q.preparo is baixou[-1] and q.abas[0].text() == "Listen" and q.historico.lista.count() == 1 and g.cfg["interface"] == "en"
baixou[-1].ao_andar(2e9, 2.873e9); QTest.qWait(50); assert q.txt_aviso.text().startswith("2.0 GB"), q.txt_aviso.text()
g.sinais.legenda.emit(2, "ja", "x", "y"); assert q.historico.lista.count() == 2
baixou[-1].ao_fim("rede"); QTest.qWait(50); assert q.preparo is None and q.acao.text() == "Try again" and q.aviso.isVisible()
clique(q.acao); assert len(baixou) == 2; clique(q.acao); QTest.qWait(50); assert q.preparo is None
# chave que parou de funcionar aparece no caminho e some ao trocar
g.motor.nuvem.problema = "saldo"; q.mostrar_caminho(); e = q.est["elevenlabs"]; assert "credit" in e.sub.text()
clique(e.duplo, QPoint(30, 20)); assert not g.cfg["nuvem"] and e.duplo.atual == 0 and g.motor.nuvem.problema is None
clique(q.est["openrouter"].duplo, QPoint(200, 20)); assert q.geral.currentWidget() is q.contas["openrouter"] and not g.cfg["ia"]
clique(q.contas["openrouter"].volta); assert q.geral.currentWidget() is q.corpo and not g.cfg["ia"]
clique(e.duplo, QPoint(200, 20)); assert g.cfg["nuvem"]
# teclado
q.abas[3].setFocus(); QTest.keyClick(q.abas[3], Qt.Key_Return); assert q.paginas.currentIndex() == 3
clique(q.amostras["tarja"]); assert g.cfg["estilo"] == "tarja"; clique(q.interruptores["travada"]); assert g.cfg["travada"] and g.a_trava.isChecked()
# pausa esconde as legendas; voltar mostra
clique(q.pausa); assert not g.jan.isVisible() and g.motor.pausado and q.palco.estado == "Paused"; clique(q.pausa); assert g.jan.isVisible() and not g.motor.pausado
# remover a chave desliga o modo
q.abrir_conta("elevenlabs"); clique(q.contas["elevenlabs"].tira); clique(q.contas["elevenlabs"].fim); assert not g.cfg["nuvem"] and not base.chaves.ler("elevenlabs")
# japonês, e cada língua cabe na menor janela sem cortar texto
clique(q.lingua, QPoint(300, 20)); QTest.qWait(500); r = g.painel; assert r is not q and r.abas[0].text() == "聞く" and g.cfg["interface"] == "ja"
from PySide6.QtWidgets import QLabel
from PySide6.QtGui import QFontMetrics
for n, x in enumerate((60, 180, 300)):
    r = g.painel; clique(r.lingua, QPoint(x, 20)); QTest.qWait(400); r = g.painel
    for tam in ((660, 640), (725, 664), (1300, 950)):
        r.resize(*tam); assert (r.width(), r.height()) == tam, (n, tam, r.size())
        for k in range(5):
            r.trocar_aba(k); QTest.qWait(15); pag = r.paginas.currentWidget()
            assert pag.minimumSizeHint().height() <= r.paginas.height(), (n, k, tam, pag.minimumSizeHint(), r.paginas.size())
            for w in pag.findChildren(QLabel):
                if w.isVisible() and w.text() and not w.wordWrap(): assert w.width() + 1 >= w.sizeHint().width(), (n, k, tam, w.text(), w.width(), w.sizeHint().width())
clique(g.painel.lingua, QPoint(180, 20)); QTest.qWait(400); assert g.cfg["interface"] == "en"
import json; s = json.loads((d / "config.json").read_text("utf-8")); assert s["interface"] == "en" and s["estilo"] == "tarja"
import textos, re
usadas = set(re.findall(r'T\("(\w+)"', "".join((raiz / f).read_text("utf-8") for f in ("painel.py", "pecas.py", "legenda.py", "motor.py"))))
usadas = {u for u in usadas if not u.endswith("_")}; assert usadas <= set(textos.TEXTOS), usadas - set(textos.TEXTOS)
g.band.hide(); shutil.rmtree(d, True); print("tela OK", flush=True); os._exit(0)
