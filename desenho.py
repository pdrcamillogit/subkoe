"""Desenha as legendas. A janela sobre o jogo e as prévias usam o mesmo código: o que se vê é o que sai."""
import html

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPen, QTextCharFormat, QTextCursor, QTextDocument, QTextOption

ESTILOS = ("cinema", "tarja", "vidro")
CORES = {"cinema": ("#ffe04a", "#f4f1e6"), "tarja": ("#ffffff", "#d5dad8"), "vidro": ("#ffffff", "#c3cad6")}


def _doc(itens, estilo, fonte, original, largura):
    cor, cor_o = CORES[estilo]
    fundo = "background-color:#000000;" if estilo == "tarja" else ""
    blocos = []
    for _, orig, trad in itens:
        b = ""
        if original and orig != trad:
            b = (f'<span style="font-size:{max(11, round(fonte * .62))}px;color:{cor_o};{fundo}">'
                 f'&nbsp;{html.escape(orig)}&nbsp;</span><br>')
        b += f'<span style="font-size:{fonte}px;font-weight:600;color:{cor};{fundo}">&nbsp;{html.escape(trad)}&nbsp;</span>'
        blocos.append(f'<p style="margin:0 0 {round(fonte * .3)}px 0">{b}</p>')
    d = QTextDocument()
    d.setDocumentMargin(4)
    d.setDefaultStyleSheet("")
    f = d.defaultFont()
    f.setFamilies(["Segoe UI", "Yu Gothic UI", "Malgun Gothic", "Microsoft YaHei UI"])
    d.setDefaultFont(f)
    d.setDefaultTextOption(QTextOption(Qt.AlignHCenter))
    d.setHtml("".join(blocos))
    d.setTextWidth(largura)
    return d


def _contorno(d, fonte):
    c = QTextCursor(d)
    c.select(QTextCursor.Document)
    f = QTextCharFormat()
    f.setTextOutline(QPen(QColor(0, 0, 0, 235), max(2.5, fonte * .17), Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    c.mergeCharFormat(f)
    return d


def altura(itens, estilo, fonte, original, largura, limite):
    """Altura que as legendas vão ocupar, até o limite."""
    itens = list(itens)
    while itens:
        alt = _doc(itens, estilo, fonte, original, largura - 24).size().height()
        if alt <= limite or len(itens) == 1:
            return min(alt, limite)
        itens.pop(0)
    return 0


def legendas(p, area, itens, estilo, fonte, original):
    """itens: [(idioma, original, tradução)]. Apoia no fundo da área; o que não couber em cima some inteiro."""
    itens = list(itens)
    while itens:
        d = _doc(itens, estilo, fonte, original, area.width() - 24)
        alt = d.size().height()
        if alt <= area.height() or len(itens) == 1:
            break
        itens.pop(0)
    else:
        return
    topo = area.bottom() - alt - 6
    p.save()
    p.setClipRect(area)
    if estilo == "vidro":
        util = min(area.width(), d.idealWidth() + 36)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(14, 17, 22, 190))
        p.drawRoundedRect(QRectF(area.center().x() - util / 2, topo, util, alt + 2), 6, 6)
    p.translate(QPointF(area.x() + 12, topo))
    if estilo == "cinema":
        _contorno(_doc(itens, estilo, fonte, original, area.width() - 24), fonte).drawContents(p)
    d.drawContents(p)
    p.restore()
