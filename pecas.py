"""Peças da interface: cores, letra e controles desenhados."""
import unicodedata

from PySide6.QtCore import QEasingCurve, QEvent, QPoint, QPointF, QRectF, QSize, Qt, QVariantAnimation, Signal
from PySide6.QtGui import QColor, QFont, QFontMetrics, QPainter, QPen, QPolygonF
from PySide6.QtWidgets import (QAbstractButton, QFrame, QLabel, QLineEdit, QListWidget, QListWidgetItem, QSizePolicy,
                               QVBoxLayout, QWidget)

import icones
from textos import T

# Claro e plano. O azul só marca o que está ativo ou é a ação da tela.
FUNDO, BASE, PALCO, ALTO, RISCO = "#ffffff", "#f4f5f7", "#e2e9f6", "#dae5fa", "#c8cdd6"
TINTA, FRACO, AZUL, BRANCO, ERRO = "#0e1116", "#4b525e", "#0050e6", "#ffffff", "#c3301c"
LETRA = "'Segoe UI','Yu Gothic UI','Malgun Gothic','Microsoft YaHei UI'"

ESTILO = f"""
* {{ font-family:{LETRA}; font-size:15px; color:{TINTA}; }}
QWidget#fundo {{ background:{FUNDO}; }}
QWidget#abas {{ background:{FUNDO}; border-bottom:1px solid {RISCO}; }}
QWidget#rodape {{ background:{BASE}; border-top:1px solid {RISCO}; }}
QLabel {{ background:transparent; }}
QToolTip {{ background:{TINTA}; color:white; border:0; padding:6px 9px; font-size:13px; }}
QFrame#lista {{ background:{FUNDO}; border:1px solid {RISCO}; }}
QLineEdit {{ background:{FUNDO}; border:1px solid #8b93a0; border-radius:6px; padding:9px 11px; selection-background-color:{AZUL}; selection-color:white; }}
QLineEdit:focus {{ border:2px solid {AZUL}; padding:8px 10px; }}
QListWidget {{ background:transparent; border:0; outline:0; }}
QListWidget::item {{ padding:6px 9px; border-radius:4px; }}
QListWidget::item:hover {{ background:{BASE}; }}
QListWidget::item:selected {{ background:{AZUL}; color:white; }}
QListWidget#historico::item {{ padding:0; border-radius:0; border-bottom:1px solid #e3e6eb; }}
QListWidget#historico::item:selected {{ background:{PALCO}; }}
QSlider {{ background:transparent; min-height:26px; }}
QSlider::groove:horizontal {{ height:4px; border-radius:2px; background:{RISCO}; }}
QSlider::sub-page:horizontal {{ height:4px; border-radius:2px; background:{AZUL}; }}
QSlider::handle:horizontal {{ width:18px; height:18px; margin:-7px 0; border-radius:9px; background:{AZUL}; }}
QSlider::handle:horizontal:hover, QSlider::handle:horizontal:focus {{ background:#003cb0; }}
QScrollBar:vertical {{ background:transparent; width:8px; }}
QScrollBar::handle:vertical {{ background:#a9b0bc; border-radius:4px; min-height:30px; }}
QScrollBar::add-line, QScrollBar::sub-line {{ height:0; }}
QScrollBar::add-page, QScrollBar::sub-page {{ background:transparent; }}
"""


def letra(px, peso=QFont.Normal):
    f = QFont()
    f.setFamilies(["Segoe UI", "Yu Gothic UI", "Malgun Gothic", "Microsoft YaHei UI"])
    f.setPixelSize(px)
    f.setWeight(peso)
    return f


def rotulo(texto="", px=15, cor=TINTA, peso=400, quebra=False):
    r = QLabel(texto, wordWrap=quebra, indent=0)
    r.setStyleSheet(f"font-size:{px}px;color:{cor};font-weight:{peso};padding-top:2px")  # 2px: acento em maiúscula
    return r


def simples(t):
    """Minúsculas e sem acento, para "japones" achar "Japonês"."""
    return "".join(c for c in unicodedata.normalize("NFD", t.lower()) if not unicodedata.combining(c))


def misturar(a, b, v):
    a, b = QColor(a), QColor(b)
    return QColor(*(round(x + (y - x) * v) for x, y in zip(a.getRgb()[:3], b.getRgb()[:3])))


class Tocavel(QAbstractButton):
    """Base: realce ao passar o mouse, foco visível e teclado."""

    def __init__(self, texto="", dica=""):
        super().__init__()
        self.setText(texto)
        self.setAccessibleName(texto or dica)
        self.setToolTip(dica)
        self.setCursor(Qt.PointingHandCursor)
        self.setFocusPolicy(Qt.StrongFocus)
        self.luz = 0.0
        self.anim = QVariantAnimation(self, duration=110, startValue=0.0, endValue=1.0)
        self.anim.valueChanged.connect(self._luz)

    def _luz(self, v):
        self.luz = v
        self.update()

    def event(self, e):
        if e.type() in (QEvent.Enter, QEvent.Leave):
            self.anim.setDirection(QVariantAnimation.Forward if e.type() == QEvent.Enter else QVariantAnimation.Backward)
            self.anim.start()
        elif e.type() == QEvent.KeyPress and e.key() in (Qt.Key_Return, Qt.Key_Enter):
            self.click()
            return True
        return super().event(e)

    def pincel(self):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        if not self.isEnabled():
            p.setOpacity(.4)
        return p

    def foco(self, p, raio=4):
        if self.hasFocus() and self.isEnabled():
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(QColor(TINTA), 2))
            p.drawRoundedRect(QRectF(self.rect()).adjusted(1, 1, -1, -1), raio, raio)


class Botao(Tocavel):
    """cheio: a ação principal da tela. Senão, só o contorno."""

    def __init__(self, texto, icone=None, cheio=False, dica="", ao_clicar=None, alto=42):
        super().__init__(texto, dica)
        self.icone, self.cheio, self.alto = icone, cheio, alto
        self.grande = cheio and alto >= 50  # a ação que manda na tela
        self.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        if ao_clicar:
            self.clicked.connect(lambda: ao_clicar())

    def trocar(self, texto):
        self.setText(texto)
        self.setAccessibleName(texto)
        self.updateGeometry()
        self.update()

    def sizeHint(self):
        w = QFontMetrics(letra(18 if self.grande else 15, QFont.DemiBold)).horizontalAdvance(self.text())
        if self.grande:
            return QSize(w + 48 + (32 if self.icone else 0), self.alto)
        return QSize(w + 34 + (26 if self.icone else 0), self.alto)

    def paintEvent(self, _):
        p = self.pincel()
        r = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        if self.cheio:
            p.setPen(Qt.NoPen)
            p.setBrush(misturar(AZUL, "#000000", .18 * self.luz))
        else:
            p.setPen(QPen(misturar(RISCO, FRACO, self.luz), 1))
            p.setBrush(misturar(FUNDO, BASE, self.luz))
        p.drawRoundedRect(r, 6, 6)
        cor = BRANCO if self.cheio else TINTA
        x, lado = (24, 26) if self.grande else (17, 18)
        if self.icone:
            icones.desenhar(p, self.icone, x - 2, (self.height() - lado) / 2, lado, cor)
            x += lado + 6
        p.setFont(letra(18 if self.grande else 15, QFont.DemiBold))
        p.setPen(QColor(cor))
        p.drawText(QRectF(x, 0, self.width() - x, self.height()), Qt.AlignVCenter, self.text())
        self.foco(p)


class Elo(Tocavel):
    """Ação discreta, só texto."""

    def __init__(self, texto, ao_clicar, icone=None, cor=FRACO):
        super().__init__(texto)
        self.icone, self.cor = icone, cor
        self.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        self.clicked.connect(lambda: ao_clicar())

    def sizeHint(self):
        return QSize(QFontMetrics(letra(14)).horizontalAdvance(self.text()) + 14 + (22 if self.icone else 0), 30)

    def paintEvent(self, _):
        p = self.pincel()
        cor = misturar(self.cor, TINTA, self.luz)
        x = 2
        if self.icone:
            icones.desenhar(p, self.icone, x, self.height() / 2 - 8, 16, cor.name())
            x += 22
        p.setFont(letra(14))
        p.setPen(cor)
        p.drawText(QRectF(x, 0, self.width() - x, self.height()), Qt.AlignVCenter, self.text())
        self.foco(p)


class Aba(Tocavel):
    def __init__(self, icone, texto):
        super().__init__(texto)
        self.icone = icone
        self.setCheckable(True)
        self.setAutoExclusive(True)
        self.setFixedHeight(77)
        self.setMinimumWidth(90)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

    def paintEvent(self, _):
        p = self.pincel()
        w = self.width()
        cor = AZUL if self.isChecked() else misturar("#2b3038", AZUL, self.luz).name()
        icones.desenhar(p, self.icone, w / 2 - 14, 11, 28, cor)
        p.setFont(letra(15, QFont.DemiBold if self.isChecked() else QFont.Normal))
        p.setPen(QColor(cor))
        p.drawText(QRectF(0, 43, w, 22), Qt.AlignCenter, self.text())
        if self.isChecked():
            p.fillRect(QRectF(0, self.height() - 3, w, 3), QColor(AZUL))
        self.foco(p)


class Duplo(QWidget):
    """Escolha entre lados (dois ou três). O marcador desliza até o escolhido."""
    escolhido = Signal(int)

    def __init__(self, opcoes, atual=0, largura=236, nome=""):
        super().__init__()
        self.opcoes, self.atual = opcoes, atual  # [(ícone ou None, texto)]
        self.setFixedSize(largura, 46)
        self.setCursor(Qt.PointingHandCursor)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setAccessibleName(nome)
        self.pos_ = float(atual)
        self.anim = QVariantAnimation(self, duration=160, easingCurve=QEasingCurve.OutCubic)
        self.anim.valueChanged.connect(self._mover)

    def _mover(self, v):
        self.pos_ = v
        self.update()

    def definir(self, i):
        if i != self.atual:
            self.atual = i
            self.anim.stop()
            self.anim.setStartValue(self.pos_)
            self.anim.setEndValue(float(i))
            self.anim.start()

    def pedir(self, i):
        if 0 <= i < len(self.opcoes) and i != self.atual:
            self.escolhido.emit(i)

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.LeftButton and self.rect().contains(e.position().toPoint()):
            self.pedir(int(e.position().x() // (self.width() / len(self.opcoes))))

    def keyPressEvent(self, e):
        if e.key() in (Qt.Key_Left, Qt.Key_Right):
            self.pedir(self.atual + (1 if e.key() == Qt.Key_Right else -1))
        elif e.key() in (Qt.Key_Space, Qt.Key_Return, Qt.Key_Enter):
            self.pedir((self.atual + 1) % len(self.opcoes))
        else:
            super().keyPressEvent(e)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        if not self.isEnabled():
            p.setOpacity(.4)
        w, h = self.width() / len(self.opcoes), self.height()
        p.setPen(QPen(QColor(RISCO), 1))
        p.setBrush(QColor(BASE))
        p.drawRoundedRect(QRectF(self.rect()).adjusted(.5, .5, -.5, -.5), 6, 6)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(AZUL))
        p.drawRoundedRect(QRectF(self.pos_ * w, 0, w, h), 6, 6)
        for i, (ic, texto) in enumerate(self.opcoes):
            cor = misturar(TINTA, BRANCO, max(0.0, 1 - abs(self.pos_ - i)))
            p.setFont(letra(15, QFont.DemiBold))
            tw = p.fontMetrics().horizontalAdvance(texto)
            x = i * w + (w - tw - (28 if ic else 0)) / 2
            if ic:
                icones.desenhar(p, ic, x, h / 2 - 10, 20, cor.name())
                x += 28
            p.setPen(cor)
            p.drawText(QRectF(x, 0, tw + 4, h), Qt.AlignVCenter, texto)
        if self.hasFocus():
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(QColor(TINTA), 2))
            p.drawRoundedRect(QRectF(self.rect()).adjusted(1, 1, -1, -1), 4, 4)


class Chave(Tocavel):
    """Linha que liga e desliga."""

    def __init__(self, texto, ligado, detalhe=""):
        super().__init__(texto)
        self.detalhe = detalhe
        self.setAccessibleDescription(detalhe)
        self.setCheckable(True)
        self.setChecked(ligado)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.pos_ = float(ligado)
        self.desliza = QVariantAnimation(self, duration=150, easingCurve=QEasingCurve.OutCubic)
        self.desliza.valueChanged.connect(self._mover)
        self.toggled.connect(self._animar)

    def sizeHint(self):
        return QSize(200, 56 if self.detalhe else 44)

    def _mover(self, v):
        self.pos_ = v
        self.update()

    def _animar(self, v):
        self.desliza.stop()
        self.desliza.setStartValue(self.pos_)
        self.desliza.setEndValue(float(v))
        self.desliza.start()

    def paintEvent(self, _):
        p = self.pincel()
        h, w = self.height(), self.width()
        p.setFont(letra(15))
        p.setPen(QColor(TINTA))
        if self.detalhe:
            p.drawText(QRectF(4, 8, w - 70, 20), Qt.AlignVCenter, self.text())
            p.setFont(letra(13))
            p.setPen(QColor(FRACO))
            p.drawText(QRectF(4, 29, w - 70, 18), Qt.AlignVCenter, self.detalhe)
        else:
            p.drawText(QRectF(4, 0, w - 70, h), Qt.AlignVCenter, self.text())
        t = QRectF(w - 54, h / 2 - 13, 50, 26)
        p.setPen(Qt.NoPen)
        p.setBrush(misturar(misturar("#9aa2af", FRACO, .4 * self.luz), AZUL, self.pos_))
        p.drawRoundedRect(t, 13, 13)
        p.setBrush(QColor(BRANCO))
        p.drawEllipse(QRectF(t.x() + 4 + 24 * self.pos_, t.y() + 4, 18, 18))
        self.foco(p)


class Seletor(Tocavel):
    """Escolha com lista e busca."""
    escolhido = Signal(str)

    def __init__(self, titulo, itens, atual, alto=62):
        super().__init__()
        self.titulo, self.atual, self.alto = titulo, atual, alto
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.clicked.connect(self.abrir)
        self.pop = QFrame(self, Qt.Popup, objectName="lista")
        self.busca = QLineEdit(placeholderText=T("buscar"))
        self.busca.setAccessibleName(T("buscar"))
        self.lista = QListWidget()
        self.lista.setFocusPolicy(Qt.NoFocus)
        lay = QVBoxLayout(self.pop)
        lay.setContentsMargins(8, 8, 8, 8)
        lay.addWidget(self.busca)
        lay.addWidget(self.lista)
        self.definir_itens(itens)
        self.busca.textChanged.connect(self.filtrar)
        self.busca.installEventFilter(self)
        self.lista.itemClicked.connect(self.escolher)

    def definir_itens(self, itens):
        self.itens = itens
        self.lista.clear()
        for cod, nome in itens.items():
            QListWidgetItem(nome, self.lista).setData(Qt.UserRole, cod)
        self.busca.setVisible(len(itens) > 8)
        self._nome()

    def definir(self, cod):
        self.atual = cod
        self._nome()

    def _nome(self):
        self.setAccessibleName(f"{self.titulo}: {self.itens.get(self.atual, self.atual)}")
        self.update()

    def sizeHint(self):
        return QSize(180, self.alto)

    def abrir(self):
        self.busca.clear()
        for i in range(self.lista.count()):
            if self.lista.item(i).data(Qt.UserRole) == self.atual:
                self.lista.setCurrentRow(i)
        alto = min(330, 24 + 34 * len(self.itens) + (50 if len(self.itens) > 8 else 0))
        self.pop.resize(max(self.width(), 230), alto)
        tela = self.screen().availableGeometry()
        y = self.mapToGlobal(QPoint(0, self.height() + 2)).y()
        if y + alto > tela.bottom():
            y = self.mapToGlobal(QPoint(0, 0)).y() - alto - 2
        self.pop.move(self.mapToGlobal(QPoint(0, 0)).x(), y)
        self.pop.show()
        self.lista.scrollToItem(self.lista.currentItem(), QListWidget.PositionAtCenter)
        (self.busca if len(self.itens) > 8 else self.lista).setFocus()

    def visiveis(self):
        return [i for i in range(self.lista.count()) if not self.lista.item(i).isHidden()]

    def filtrar(self, texto):
        for i in range(self.lista.count()):
            it = self.lista.item(i)
            it.setHidden(simples(texto) not in simples(it.text()))
        v = self.visiveis()
        if v and self.lista.currentRow() not in v:
            self.lista.setCurrentRow(v[0])

    def eventFilter(self, _, e):
        if e.type() == QEvent.KeyPress and e.key() in (Qt.Key_Down, Qt.Key_Up, Qt.Key_Return, Qt.Key_Enter):
            v = self.visiveis()
            if v and e.key() in (Qt.Key_Return, Qt.Key_Enter):
                self.escolher(self.lista.currentItem())
            elif v:
                atual = self.lista.currentRow()
                k = (v.index(atual) if atual in v else 0) + (1 if e.key() == Qt.Key_Down else -1)
                self.lista.setCurrentRow(v[max(0, min(k, len(v) - 1))])
            return True
        return False

    def escolher(self, item):
        self.definir(item.data(Qt.UserRole))
        self.pop.hide()
        self.escolhido.emit(self.atual)

    def paintEvent(self, _):
        p = self.pincel()
        w, h = self.width(), self.height()
        p.setPen(QPen(QColor(AZUL) if self.pop.isVisible() else misturar("#aab0bb", TINTA, self.luz), 1.5))
        p.drawLine(0, h - 2, w, h - 2)
        p.setFont(letra(13))
        p.setPen(QColor(FRACO))
        p.drawText(QRectF(2, 4, w - 30, 18), Qt.AlignVCenter, self.titulo)
        grande = 20 if h > 56 else 16
        p.setFont(letra(grande, QFont.DemiBold))
        p.setPen(QColor(TINTA))
        nome = p.fontMetrics().elidedText(self.itens.get(self.atual, self.atual), Qt.ElideRight, w - 30)
        p.drawText(QRectF(2, 23, w - 28, h - 29), Qt.AlignVCenter, nome)
        icones.desenhar(p, "baixo", w - 26, 23 + (h - 29) / 2 - 10, 20, TINTA, 2.1)
        self.foco(p)


class Barra(QWidget):
    """Progresso de download."""

    def __init__(self):
        super().__init__()
        self.setFixedHeight(10)
        self.v = 0.0

    def definir(self, v):
        self.v = max(0.0, min(1.0, v))
        self.setAccessibleName(f"{self.v:.0%}")
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.fillRect(self.rect(), QColor(PALCO))
        p.fillRect(QRectF(0, 0, self.width() * self.v, self.height()), QColor(AZUL))


class Icone(QWidget):
    def __init__(self, nome, lado=20, cor=FRACO):
        super().__init__()
        self.nome, self.cor = nome, cor
        self.setFixedSize(lado, lado)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        icones.desenhar(p, self.nome, 0, 0, self.width(), self.cor)


class Balao(QWidget):
    """O balão do VRChat, com a sua última fala."""

    def __init__(self):
        super().__init__()
        self.original = self.traducao = ""
        self.dica = self.como = ""

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(PALCO))
        p.drawRoundedRect(QRectF(self.rect()), 8, 8)
        w, h = self.width(), self.height()
        if not self.traducao:
            p.setFont(letra(20, QFont.DemiBold))
            p.setPen(QColor(TINTA))
            p.drawText(QRectF(20, h / 2 - 24, w - 40, 26), Qt.AlignCenter, self.dica)
            p.setFont(letra(13))
            p.setPen(QColor(FRACO))
            p.drawText(QRectF(20, h / 2 + 5, w - 40, 20), Qt.AlignCenter, self.como)
            return
        r = QRectF(48, 14, w - 96, h - 42)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(BRANCO))
        p.drawRoundedRect(r, 6, 6)
        c = r.center().x()
        p.drawPolygon(QPolygonF([QPointF(c - 12, r.bottom() - 1), QPointF(c + 12, r.bottom() - 1), QPointF(c, r.bottom() + 13)]))
        p.setFont(letra(13))
        p.setPen(QColor(FRACO))
        o = p.fontMetrics().elidedText(self.original, Qt.ElideRight, int(r.width() - 32))
        p.drawText(QRectF(r.x() + 16, r.y() + 10, r.width() - 32, 18), Qt.AlignHCenter | Qt.AlignVCenter, o)
        p.setFont(letra(19, QFont.DemiBold))
        p.setPen(QColor(TINTA))
        p.drawText(QRectF(r.x() + 16, r.y() + 28, r.width() - 32, r.height() - 34), Qt.AlignCenter | Qt.TextWordWrap,
                   self.traducao)
