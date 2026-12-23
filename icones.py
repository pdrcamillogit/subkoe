"""Ícones próprios, desenhados em grade de 24 com traço reto, no mesmo peso da letra da interface."""
import struct

from PySide6.QtCore import QBuffer, QByteArray, QIODevice, QRectF, Qt
from PySide6.QtGui import QIcon, QImage, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer

# "p" = traço, "c" = área cheia
D = {
    "ouvir": 'p M4 9.5h4l5.5-4.5v14L8 14.5H4z|p M17 8.5c1.9 2 1.9 5 0 7|p M19.8 5.8c3.4 3.6 3.4 8.8 0 12.4',
    "falar": 'c M9 3h6v11H9z|p M5.5 11v.8c0 3.6 2.9 6.2 6.5 6.2s6.5-2.6 6.5-6.2V11|p M12 18v4',
    "historico": 'p M3.5 4.5h17v12h-9L7 20.5v-4H3.5z|p M7.5 9h9|p M7.5 12.3h5',
    "visual": 'p M2.5 19.5L8 5l5.5 14.5|p M4.4 14.8h7.2|p M14.5 19.5L18 10.5l3.5 9|p M15.6 16.8h4.8',
    "ajustes": 'p M3 7.5h9|p M17 7.5h4|p M3 16.5h4|p M12 16.5h9|c M12.5 4h4v7h-4z|c M7.5 13h4v7h-4z',
    "pausar": 'c M6.5 5h4v14h-4z|c M13.5 5h4v14h-4z',
    "tocar": 'c M7.5 4.5L19 12 7.5 19.5z',
    "sair": 'p M12 3v8.5|p M7.2 6.2a8 8 0 1 0 9.6 0',
    "pc": 'p M3 4.5h18v11.5H3z|p M12 16v4|p M7.5 20.5h9',
    "nuvem": 'p M7 18.5h10.2a4 4 0 0 0 .6-7.95A6 6 0 0 0 6.2 10.6 4 4 0 0 0 7 18.5z',
    "traduzir": 'p M2.5 6h10|p M7.5 3v3|p M10.3 6c-1 4.2-3.8 7-7.3 8.3|p M4.8 9.2c1 2.2 2.9 4 5.2 5|p M12.3 21.5l4.6-11.5 4.6 11.5|p M13.8 17.8h6.2',
    "legenda": 'p M3 5h18v14H3z|c M6.5 13.8h11v2.4h-11z',
    "seta": 'p M3.5 12h16|p M13.5 5.5L20 12l-6.5 6.5',
    "voltar": 'p M20.5 12h-16|p M10.5 5.5L4 12l6.5 6.5',
    "baixo": 'p M5.5 9l6.5 6.5L18.5 9',
    "certo": 'p M4.5 12.5l5 5L20 6.5',
    "aviso": 'p M12 4v10|c M10.6 17.4h2.8v2.8h-2.8z',
    "site": 'p M13.5 4H20v6.5|p M20 4l-9.5 9.5|p M10 5H4v15h15v-6',
    "chave": 'p M12 12.2a4.3 4.3 0 1 1-8.6 0 4.3 4.3 0 0 1 8.6 0z|p M12 12.2h9.5v4.3|p M17.3 12.2v3.4',
    "baixar": 'p M12 3v12|p M6.5 9.8L12 15.3l5.5-5.5|p M4 20.5h16',
}
_cache = {}


def _svg(nome, cor, peso):
    corpo = "".join(
        f'<path d="{x[2:]}" ' + (f'fill="{cor}"/>' if x[0] == "c" else
                                 f'fill="none" stroke="{cor}" stroke-width="{peso}" stroke-linejoin="miter"/>')
        for x in D[nome].split("|"))
    return QSvgRenderer(QByteArray(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">{corpo}</svg>'.encode()))


def desenhar(p, nome, x, y, lado, cor, peso=2.1):
    k = (nome, cor, peso)
    if k not in _cache:
        _cache[k] = _svg(*k)
    _cache[k].render(p, QRectF(x, y, lado, lado))


MARCA = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">'
         '<path d="M8 6h48a4 4 0 0 1 4 4v36a4 4 0 0 1-4 4H28L14 61V50H8a4 4 0 0 1-4-4V10a4 4 0 0 1 4-4z" fill="#ffd23f"/>'
         '<path d="M13 23h38v7H13zM13 35h24v7H13z" fill="#0c2328"/></svg>')


def marca(lado):
    im = QImage(lado, lado, QImage.Format_ARGB32)
    im.fill(Qt.transparent)
    p = QPainter(im)
    p.setRenderHint(QPainter.Antialiasing)
    QSvgRenderer(QByteArray(MARCA.encode())).render(p, QRectF(0, 0, lado, lado))
    p.end()
    return im


def icone_app():
    ic = QIcon()
    for n in (16, 20, 24, 32, 48, 64, 128):
        ic.addPixmap(QPixmap.fromImage(marca(n)))
    return ic


def gravar_ico(caminho):
    lados, dados = (16, 20, 24, 32, 48, 64, 128, 256), []
    for n in lados:
        ba = QByteArray()
        b = QBuffer(ba)
        b.open(QIODevice.WriteOnly)
        marca(n).save(b, "PNG")
        dados.append(bytes(ba))
    pos, cab = 6 + 16 * len(lados), struct.pack("<HHH", 0, 1, len(lados))
    for n, d in zip(lados, dados):
        cab += struct.pack("<BBBBHHII", n % 256, n % 256, 0, 0, 1, 32, len(d), pos)
        pos += len(d)
    with open(caminho, "wb") as f:
        f.write(cab + b"".join(dados))
