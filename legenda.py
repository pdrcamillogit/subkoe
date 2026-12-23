"""Legendas traduzidas das vozes do VRChat, em uma janela sobre o jogo."""
import ctypes
import logging
import logging.handlers
import os
import sys
import time

from base import DADOS, NOME, carregar_cfg, salvar_cfg  # antes de tudo: define onde ficam os dados

logging.getLogger("faster_whisper").setLevel(logging.WARNING)
logging.getLogger("comtypes").setLevel(logging.WARNING)

from PySide6.QtCore import QLockFile, QObject, QRect, QRectF, Qt, QTimer, Signal  # noqa: E402
from PySide6.QtGui import QAction, QColor, QPainter  # noqa: E402
from PySide6.QtNetwork import QLocalServer, QLocalSocket  # noqa: E402
from PySide6.QtWidgets import QApplication, QMenu, QSizeGrip, QSystemTrayIcon, QWidget  # noqa: E402

import desenho  # noqa: E402
import preparo  # noqa: E402
from captura import Captura  # noqa: E402
from icones import icone_app  # noqa: E402
from idiomas import DESTINOS  # noqa: E402
from motor import Motor  # noqa: E402
from painel import Painel  # noqa: E402
from textos import T  # noqa: E402
from voz import Microfone, MotorVoz  # noqa: E402

# Um segundo clique no atalho avisa o programa já aberto, mesmo que seja outra cópia em outra pasta.
CANAL = "legenda-vrchat" + ("-teste" if os.environ.get("LEGENDA_DADOS") else "")


def completar(cfg):
    """Preenche o que depende do computador na primeira vez."""
    lingua = T.definir(cfg["interface"])
    if cfg["destino"] not in DESTINOS:
        cfg["destino"] = lingua
    cfg["mic_origem"] = cfg["mic_origem"] or lingua
    if cfg["mic_destino"] not in DESTINOS:
        cfg["mic_destino"] = "en"
    if cfg["modelo"] not in preparo.CATALOGO:
        cfg["modelo"] = "large-v3-turbo" if preparo.tem_nvidia() else "small"
    if cfg["estilo"] not in desenho.ESTILOS:
        cfg["estilo"] = "cinema"
    cfg["fonte"] = max(14, min(48, cfg["fonte"]))
    return cfg


class Sinais(QObject):
    legenda = Signal(int, str, str, str)
    falando = Signal(bool)
    captura = Signal(str)
    motor = Signal(str)
    enviado = Signal(str, str)
    mic_status = Signal(str)
    mics = Signal(list)


class Janela(QWidget):
    """As legendas sobre o jogo."""
    mudou = Signal(str)
    pausado = ouvindo_fala = jogo = posicionando = False

    def __init__(self, cfg):
        super().__init__()
        self.cfg, self.itens, self.estado, self.arrasto, self.avisar = cfg, {}, "", None, lambda _: None
        self.setWindowTitle(f"{NOME}: legendas")
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.alca = QSizeGrip(self)
        self.setMinimumSize(320, 90)
        self.voltar_ao_lugar()
        self.aplicar_trava()
        self.relogio = QTimer(self, interval=500, timeout=self.atualizar)
        self.relogio.start()

    def voltar_ao_lugar(self):
        tela = QApplication.primaryScreen().availableGeometry()
        geo = QRect(*self.cfg["janela"]) if self.cfg["janela"] else None
        if not geo or not any(s.geometry().intersects(geo) for s in QApplication.screens()):
            w, h = min(1000, tela.width() - 40), 240
            geo = QRect(tela.center().x() - w // 2, tela.bottom() - h - 60, w, h)
        self.setGeometry(geo)

    def mudar(self, chave, valor):
        if self.cfg[chave] == valor:
            return
        self.cfg[chave] = valor
        if chave == "travada":
            self.aplicar_trava()
        if chave == "configurado":
            self.setVisible(self.deve_aparecer())
        self.atualizar()
        self.salvar()
        self.mudou.emit(chave)

    def deve_aparecer(self):
        # Só com o VRChat aberto, ou na aba Visual, para dar para escolher o lugar sem o jogo.
        return self.cfg["configurado"] and not self.pausado and (self.jogo or self.posicionando)

    def situar(self, jogo=None, posicionando=None):
        if jogo is not None:
            self.jogo = jogo
            if not jogo:
                self.itens.clear()
        if posicionando is not None:
            self.posicionando = posicionando
        if self.isVisible() != self.deve_aparecer():
            self.setVisible(self.deve_aparecer())

    def pausar(self, valor):
        self.pausado = valor
        self.itens.clear()  # ao voltar, não mostra falas de antes da pausa
        self.setVisible(self.deve_aparecer())
        self.mudou.emit("pausado")
        self.atualizar()

    def aplicar_trava(self):
        flags = Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool | Qt.WindowDoesNotAcceptFocus
        if self.cfg["travada"]:
            flags |= Qt.WindowTransparentForInput  # os cliques passam para o jogo
        geo = self.geometry()
        self.setWindowFlags(flags)
        self.setGeometry(geo)
        self.alca.setVisible(not self.cfg["travada"])
        self.setCursor(Qt.ArrowCursor if self.cfg["travada"] else Qt.SizeAllCursor)
        self.setVisible(self.deve_aparecer())
        self.atualizar()

    def nova_legenda(self, frase, idioma, original, traducao):
        self.itens[frase] = (time.monotonic(), idioma, original, traducao)
        self.atualizar()

    def falando(self, sim):
        self.ouvindo_fala = sim
        self.update()

    def definir_estado(self, texto):
        if texto != self.estado:
            self.estado = texto
            self.update()

    def atualizar(self):
        agora = time.monotonic()
        vivos = [(k, v) for k, v in self.itens.items() if agora - v[0] < self.cfg["segundos"]]
        self.itens = dict(vivos[-self.cfg["linhas"]:])
        self.update()

    def resizeEvent(self, e):
        self.alca.move(self.width() - self.alca.width(), self.height() - self.alca.height())
        super().resizeEvent(e)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        solta = not self.cfg["travada"]
        if solta:  # moldura visível só enquanto dá para mover; o alfa mínimo recebe o clique
            p.setPen(QColor(90, 150, 255, 200))
            p.setBrush(QColor(14, 17, 22, 90))
            p.drawRoundedRect(QRectF(.5, .5, w - 1, h - 1), 6, 6)
        itens = [v[1:] for v in self.itens.values()]
        if itens:
            desenho.legendas(p, QRectF(4, 4, w - 8, h - 14), itens, self.cfg["estilo"], self.cfg["fonte"],
                             self.cfg["mostrar_original"])
        elif solta:
            desenho.legendas(p, QRectF(4, 4, w - 8, h / 2 + 34), [("", T("arraste"), self.estado)], self.cfg["estilo"],
                             min(self.cfg["fonte"], 26), True)
        if self.ouvindo_fala:  # alguém falando: a legenda está a caminho
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(0, 0, 0, 160))
            p.drawRect(QRectF(9, h - 21, 12, 12))
            p.setBrush(QColor("#5a96ff"))
            p.drawRect(QRectF(11, h - 19, 8, 8))

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self.arrasto = e.globalPosition().toPoint() - self.pos()

    def mouseMoveEvent(self, e):
        if self.arrasto is not None:
            self.move(e.globalPosition().toPoint() - self.arrasto)

    def mouseReleaseEvent(self, _):
        if self.arrasto is not None:
            self.arrasto = None
            self.salvar()

    def salvar(self):
        g = self.geometry()
        self.cfg["janela"] = [g.x(), g.y(), g.width(), g.height()]
        salvar_cfg(self.cfg)


class Programa:
    """Junta tudo. O painel pode ser refeito (troca de idioma) sem parar as legendas."""

    def __init__(self, app, cfg):
        self.app, self.cfg, self.painel = app, cfg, None
        self.icone, self.sinais, self.jan = icone_app(), Sinais(), Janela(cfg)
        self.ultimo = {"captura": "aguardando", "motor": "carregando", "mic": "mic_desligado", "mics": []}
        s = self.sinais
        self.motor = Motor(cfg, s.legenda.emit, s.motor.emit, s.falando.emit)
        self.voz = MotorVoz(cfg, self.motor, s.enviado.emit)
        self.mic = Microfone(cfg, self.voz, s.mic_status.emit, s.mics.emit)
        self.captura = Captura(cfg["processo"], self.motor.receber, s.captura.emit)
        s.legenda.connect(self.jan.nova_legenda)
        s.falando.connect(self.jan.falando)
        s.legenda.connect(lambda *a: self.painel.nova_legenda(*a))
        s.enviado.connect(lambda *a: self.painel.fala_enviada(*a))
        for nome, sinal in (("captura", s.captura), ("motor", s.motor), ("mic", s.mic_status), ("mics", s.mics)):
            sinal.connect(lambda v, n=nome: self._estado(n, v))
        self.jan.mudou.connect(self._mudou)
        self.band = QSystemTrayIcon(self.icone, app)
        self.band.activated.connect(lambda r: r == QSystemTrayIcon.Trigger and self.painel.abrir())
        self.jan.avisar = lambda t: self.band.showMessage(NOME, t, self.icone, 4000)
        self.fazer_painel()
        self.band.show()

    def fazer_painel(self):
        velho, aba, itens = self.painel, None, []
        if velho:
            aba, pos, preparo_, baixado = velho.paginas.currentIndex(), velho.pos(), velho.preparo, (velho.feito, velho.total)
            self.jan.mudou.disconnect(velho.sincronizar)
            velho.hide()
        T.definir(self.cfg["interface"])
        p = self.painel = Painel(self.jan, self.icone, self.app.quit)
        p.motor, p.motor_voz, p.mic = self.motor, self.voz, self.mic
        p.refazer.connect(self.fazer_painel)
        for nome, v in self.ultimo.items():
            self._estado(nome, v)
        if velho:
            if preparo_:  # o download em andamento passa a avisar a janela nova
                p.preparo, (p.feito, p.total) = preparo_, baixado
                preparo_.ao_andar, preparo_.ao_fim = p._andou.emit, p._baixou.emit
            p.erro_baixar = velho.erro_baixar
            for i in range(velho.historico.lista.count()):
                p.historico.receber(velho.historico.lista.item(i).data(Qt.UserRole + 1))
            p.move(pos)
            p.trocar_aba(aba)
            p.mostrar_estado()
            p.abrir()
            velho.deleteLater()
        self._menu()

    def _estado(self, nome, v):
        self.ultimo[nome] = v
        if nome == "captura":
            self.jan.situar(jogo=v != "aguardando")
        p = self.painel
        if p:
            {"captura": p.status_captura, "motor": p.status_motor, "mic": p.novo_status_mic, "mics": p.definir_mics}[nome](v)

    def _menu(self):
        menu = QMenu()
        menu.addAction(T("abrir"), lambda: self.painel.abrir())
        self.a_pausa = menu.addAction(T("pausar"), lambda: self.jan.pausar(not self.jan.pausado))
        self.a_trava = QAction(T("travar"), menu, checkable=True, checked=self.cfg["travada"])
        self.a_trava.toggled.connect(lambda v: self.jan.mudar("travada", v))
        menu.addAction(self.a_trava)
        menu.addSeparator()
        menu.addAction(T("encerrar"), self.app.quit)
        self.band.setContextMenu(menu)
        self.menu = menu  # mantém a referência viva
        self._mudou("pausado")

    def _mudou(self, chave):
        if chave == "travada":
            self.a_trava.setChecked(self.cfg["travada"])
        elif chave == "pausado":
            self.motor.pausado = self.voz.pausado = self.jan.pausado
            self.a_pausa.setText(T("continuar" if self.jan.pausado else "pausar"))
            self.band.setToolTip(NOME + (f" · {T('st_pausado')}" if self.jan.pausado else ""))

    def iniciar(self):
        self.motor.start()
        self.voz.start()
        self.mic.listar.set()
        self.mic.start()
        self.captura.start()
        if self.cfg["abrir_painel"] or not self.cfg["configurado"]:
            self.painel.abrir()

    def encerrar(self):
        self.band.hide()
        self.jan.salvar()
        if self.painel.preparo:
            self.painel.preparo.parar.set()
        for t in (self.captura, self.mic, self.voz, self.motor):
            t.parar.set()
        for t in (self.captura, self.mic, self.voz, self.motor):
            if t.is_alive():
                t.join(3)


def main():
    # Sem isto, ao rodar pelo código, a barra de tarefas mostra o ícone do Python.
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(NOME)
    app = QApplication(sys.argv)
    app.setApplicationName(NOME)
    app.setQuitOnLastWindowClosed(False)
    trava = QLockFile(str(DADOS / "legenda.lock"))
    outra = QLocalSocket()
    outra.connectToServer(CANAL)
    if outra.waitForConnected(300) or not trava.tryLock(100):
        return  # já está aberta: ela mostra o painel
    # Só depois da trava: um segundo clique no atalho não pode mexer no log de quem já está aberto.
    # O log guarda erros e estados, nunca o que foi falado.
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s", handlers=[
        logging.handlers.RotatingFileHandler(DADOS / "legenda.log", maxBytes=300_000, backupCount=1, encoding="utf-8")])
    prog = Programa(app, completar(carregar_cfg()))
    QLocalServer.removeServer(CANAL)
    canal = QLocalServer(app)
    canal.newConnection.connect(lambda: (canal.nextPendingConnection().deleteLater(), prog.painel.abrir()))
    canal.listen(CANAL)
    prog.iniciar()
    app.exec()
    prog.encerrar()


if __name__ == "__main__":
    main()
