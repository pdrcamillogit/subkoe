"""Janela do programa: primeiro uso, abas e ligação das chaves."""
import ctypes
import html
import os
import shutil
import threading
import time

from PySide6.QtCore import QEvent, QRectF, QSize, Qt, QTimer, QUrl, Signal
from PySide6.QtGui import QColor, QDesktopServices, QFont, QPainter, QPen, QPixmap
from PySide6.QtWidgets import (QAbstractItemView, QApplication, QGridLayout, QHBoxLayout, QLabel, QLineEdit,
                               QListWidget, QListWidgetItem, QSizePolicy, QSlider, QStackedWidget, QVBoxLayout,
                               QWidget)

import contas
import desenho
import icones
import preparo
from base import DADOS, NOME, VERSAO, chaves
from idiomas import NATIVOS, destinos, falados
from pecas import (ALTO, AMARELO, CORAL, ESTILO, FRACO, FUNDO, NOITE, PALCO, RISCO, TINTA, Aba, Balao, Barra, Botao,
                   BotaoIcone, Chave, Duplo, Elo, Icone, Pausa, Seletor, Tocavel, letra, misturar, rotulo)
from textos import T, numero, tamanho

NOMES = {"elevenlabs": "ElevenLabs", "openrouter": "OpenRouter"}
OPCAO = {"elevenlabs": "nuvem", "openrouter": "ia"}  # chave da configuração que cada conta liga
LARGURA, ALTURA = 640, 604


def coluna(w=None, margens=(0, 0, 0, 0), espaco=0):
    lay = QVBoxLayout(w) if w else QVBoxLayout()
    lay.setContentsMargins(*margens)
    lay.setSpacing(espaco)
    return lay


def linha(*itens, espaco=10):
    lay = QHBoxLayout()
    lay.setContentsMargins(0, 0, 0, 0)
    lay.setSpacing(espaco)
    for i in itens:
        if i is None:
            lay.addStretch()
        else:
            lay.addWidget(i)
    return lay


class Palco(QWidget):
    """A legenda como ela sai no jogo, com o som chegando na borda de baixo."""

    def __init__(self, cfg, alto=246, amostra=False):
        super().__init__()
        self.cfg, self.itens, self.amostra = cfg, [], amostra
        self.estado, self.cor, self.vazio, self.detalhe = "", FRACO, "", ""
        self.barras = [0.0] * 60
        self.setFixedHeight(alto)

    def empurrar(self, nivel):
        self.barras = self.barras[1:] + [min(1.0, nivel ** .5 * 1.3)]
        self.update()

    def definir(self, estado, cor, vazio, detalhe=""):
        self.estado, self.cor, self.vazio, self.detalhe = estado, cor, vazio, detalhe
        self.setAccessibleName(f"{estado}. {vazio}")
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        p.fillRect(self.rect(), QColor(PALCO))
        itens = self.itens
        if self.amostra:
            en = T.atual == 1
            itens = [("en", "Hey, nice avatar!", "Ei, que avatar legal!")] if not en else [
                ("pt", "Ei, que avatar legal!", "Hey, nice avatar!")]
        else:
            passo = w / len(self.barras)
            p.setPen(Qt.NoPen)
            for i, v in enumerate(self.barras):
                p.setBrush(QColor(AMARELO) if v > .06 else QColor(ALTO))
                a = 2 + 20 * v
                p.drawRect(QRectF(i * passo + 1, h - a, passo - 2, a))
            if self.estado != self.vazio:  # sem repetir a mesma frase duas vezes
                p.setBrush(QColor(self.cor))
                p.drawRect(QRectF(20, 20, 9, 9))
                p.setFont(letra(14, QFont.DemiBold))
                p.setPen(QColor(TINTA))
                p.drawText(QRectF(38, 14, w - 60, 21), Qt.AlignVCenter, self.estado)
        if itens:
            fonte = min(self.cfg["fonte"], 34 if self.amostra else 28)
            desenho.legendas(p, QRectF(8, 42 if not self.amostra else 8, w - 16, h - (72 if not self.amostra else 26)),
                             itens, self.cfg["estilo"], fonte, self.cfg["mostrar_original"])
        else:
            p.setFont(letra(19, QFont.DemiBold))
            p.setPen(QColor(CORAL if self.cor == CORAL else TINTA))
            y = h / 2 - (20 if self.detalhe else 10)
            p.drawText(QRectF(20, y, w - 40, 26), Qt.AlignCenter, self.vazio)
            p.setFont(letra(13))
            p.setPen(QColor(FRACO))
            p.drawText(QRectF(20, y + 28, w - 40, 20), Qt.AlignCenter, self.detalhe)


class Estacao(QWidget):
    """Uma parada do caminho da voz: o que acontece ali e se é grátis ou com chave."""
    escolhido = Signal(int)
    trocar_chave = Signal()

    def __init__(self, icone, titulo, opcoes, ultima):
        super().__init__()
        self.icone, self.ultima, self.brilho = icone, ultima, 0.0
        self.setFixedHeight(82)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(58, 6, 0, 12)
        esq = coluna(espaco=1)
        self.titulo = rotulo(titulo, 17, peso=600)
        self.sub = rotulo("", 13, FRACO, quebra=True)
        esq.addStretch()
        esq.addWidget(self.titulo)
        esq.addWidget(self.sub)
        esq.addStretch()
        lay.addLayout(esq, 1)
        dir_ = coluna(espaco=0)
        self.duplo = Duplo(opcoes, largura=246, nome=titulo)
        self.duplo.escolhido.connect(self.escolhido)
        dir_.addWidget(self.duplo)
        self.pe = QHBoxLayout()
        self.saldo = rotulo("", 13, FRACO)
        self.elo = Elo(T("trocar_chave"), self.trocar_chave.emit, "chave")
        self.pe.addWidget(self.saldo)
        self.pe.addStretch()
        self.pe.addWidget(self.elo)
        dir_.addLayout(self.pe)
        lay.addLayout(dir_)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        cor = misturar(RISCO, AMARELO, self.brilho)
        y = 34
        p.setPen(QPen(cor, 3))
        p.drawLine(22, 0, 22, y - 21)
        if not self.ultima:
            p.drawLine(22, y + 21, 22, self.height())
        else:  # chega à legenda
            p.drawLine(22, y + 21, 22, self.height() - 6)
        p.setPen(QPen(cor, 2))
        p.setBrush(QColor(ALTO))
        p.drawRoundedRect(QRectF(2, y - 20, 40, 40), 4, 4)
        icones.desenhar(p, self.icone, 11, y - 11, 22, AMARELO if self.duplo.atual else TINTA)


class Conectar(QWidget):
    """Liga uma conta em dois passos, com a chave conferida na hora."""
    pronto = Signal(str, bool)  # conta, ligou?
    _conferida = Signal(str, str, object)

    def __init__(self, nome):
        super().__init__()
        self.nome, self.pedido, self.boa = nome, 0, False
        eleven = nome == "elevenlabs"
        lay = coluna(self, (34, 26, 34, 24), 0)
        self.volta = Elo(T("voltar"), lambda: self.pronto.emit(self.nome, self.boa), "voltar")
        lay.addLayout(linha(self.volta, None))
        lay.addSpacing(12)
        lay.addWidget(rotulo(T("ligar_" + nome), 25, peso=700, quebra=True))
        lay.addSpacing(14)
        g = QGridLayout()
        g.setHorizontalSpacing(12)
        g.setVerticalSpacing(8)
        for i, (a, b) in enumerate(((T("conta"), NOMES[nome]), (T("custo"), T("e_custo" if eleven else "o_custo")),
                                    (T("voz_vai"), T("e_voz" if eleven else "o_voz")))):
            g.addWidget(rotulo(a, 14, FRACO), i, 0)
            g.addWidget(rotulo(b, 15, peso=600 if i == 0 else 400), i, 1)
        g.setColumnMinimumWidth(0, 58)
        g.setColumnStretch(1, 1)
        lay.addLayout(g)
        lay.addSpacing(26)

        site = Botao(T("abrir_site"), "site", ao_clicar=lambda: QDesktopServices.openUrl(QUrl(contas.SITES[nome])))
        lay.addLayout(self._passo("1", T("passo1"), T("passo1_e" if eleven else "passo1_o"), site))
        lay.addSpacing(20)
        colar = Botao(T("colar"), ao_clicar=self.colar)
        lay.addLayout(self._passo("2", T("passo2"), T("k_guardada"), colar))
        lay.addSpacing(10)
        self.campo = QLineEdit(placeholderText="sk_…" if eleven else "sk-or-…")
        self.campo.setEchoMode(QLineEdit.Password)
        self.campo.setAccessibleName(T("passo2"))
        self.campo.textChanged.connect(self.mudou)
        rec = QHBoxLayout()
        rec.setContentsMargins(48, 0, 0, 0)
        rec.addWidget(self.campo)
        lay.addLayout(rec)
        res = QHBoxLayout()
        res.setContentsMargins(48, 10, 0, 0)
        res.setSpacing(8)
        self.sinal = Icone("certo", 18, AMARELO)
        self.res = rotulo("", 14, quebra=True)
        res.addWidget(self.sinal)
        res.addWidget(self.res, 1)
        lay.addLayout(res)
        lay.addStretch()
        self.fim = Botao(T("agora_nao"), ao_clicar=lambda: self.pronto.emit(self.nome, self.boa))
        self.tira = Elo(T("remover"), self.remover, cor=CORAL)
        lay.addLayout(linha(self.tira, None, self.fim))
        self.espera = QTimer(self, singleShot=True, interval=350, timeout=self.conferir)
        self._conferida.connect(self._chegou)
        self.abrir()

    def _passo(self, n, titulo, sub, botao):
        num = QLabel(n, alignment=Qt.AlignCenter)
        num.setFixedSize(34, 34)
        num.setStyleSheet(f"background:{ALTO};border-radius:4px;font-size:18px;font-weight:700;color:{AMARELO}")
        t = coluna(espaco=2)
        t.addWidget(rotulo(titulo, 16, peso=600))
        t.addWidget(rotulo(sub, 13, FRACO, quebra=True))
        lay = QHBoxLayout()
        lay.setSpacing(14)
        lay.addWidget(num, 0, Qt.AlignTop)
        lay.addLayout(t, 1)
        lay.addWidget(botao, 0, Qt.AlignTop)
        return lay

    def abrir(self):
        self.pedido += 1
        self.campo.blockSignals(True)
        self.campo.clear()
        self.campo.blockSignals(False)
        self.boa = bool(chaves.ler(self.nome))
        self.tira.setVisible(self.boa)
        self._resultado(T("ligada") if self.boa else "", "certo" if self.boa else None)

    def _resultado(self, texto, sinal, cor=AMARELO):
        self.res.setText(texto)
        self.res.setStyleSheet(f"font-size:14px;color:{CORAL if sinal == 'aviso' else TINTA}")
        self.sinal.setVisible(bool(sinal))
        if sinal:
            self.sinal.nome, self.sinal.cor = sinal, cor
            self.sinal.update()
        self.fim.cheio = self.boa
        self.fim.trocar(T("pronto" if self.boa else "agora_nao"))

    def colar(self):
        self.campo.setText(contas.limpar(QApplication.clipboard().text())[1][:300])

    def mudou(self):
        self.pedido += 1
        self.espera.start()

    def conferir(self):
        texto = self.campo.text().strip()
        if not texto:
            return self.abrir()
        qual, valor = contas.limpar(texto)
        if qual != self.nome:
            return self._resultado(T("k_formato", NOMES[self.nome]), "aviso", CORAL)
        self._resultado(T("conferindo"), None)
        pedido = self.pedido

        def tarefa():
            estado = contas.conferir(self.nome, valor)
            s = contas.saldo(self.nome, valor) if estado == "ok" else None
            self._conferida.emit(f"{pedido}:{estado}", valor, s)
        threading.Thread(target=tarefa, daemon=True).start()

    def _chegou(self, marca, valor, s):
        pedido, estado = marca.split(":")
        if int(pedido) != self.pedido:
            return  # a chave mudou enquanto a anterior era conferida
        if estado != "ok":
            return self._resultado(T("k_" + estado, NOMES[self.nome]) if estado in ("errada", "sem_rede")
                                   else T("k_" + estado), "aviso", CORAL)
        try:
            chaves.guardar(self.nome, valor)
        except OSError:
            return self._resultado(T("k_nao_salva"), "aviso", CORAL)
        self.abrir()
        if s:
            self._resultado(f"{T('ligada')}, {texto_saldo(s)}", "certo")

    def remover(self):
        chaves.guardar(self.nome, "")
        self.abrir()


def texto_saldo(s):
    if not s:
        return ""
    v, un = s
    return T("restam_us", numero(v, 2)) if un == "US$" else T("restam_cr", numero(v))


class Historico(QWidget):
    """Falas da sessão. Fica só na memória: são conversas de outras pessoas."""
    MAXIMO = 300

    def __init__(self):
        super().__init__()
        lay = coluna(self, (24, 20, 24, 20), 12)
        self.lista = QListWidget(objectName="historico")
        self.lista.setAccessibleName(T("historico"))
        self.lista.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.lista.setVerticalScrollMode(QAbstractItemView.ScrollPerPixel)
        self.lista.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.vazio = rotulo(T("vazio_hist"), 19, peso=600)
        self.vazio.setParent(self.lista)
        self.vazio.setAlignment(Qt.AlignCenter)
        self.vazio.setAttribute(Qt.WA_TransparentForMouseEvents)
        lay.addWidget(self.lista, 1)
        self.limpar_ = Botao(T("limpar"), ao_clicar=self.limpar)
        self.copiar_ = Botao(T("copiar_tudo"), cheio=True, ao_clicar=self.copiar)
        lay.addLayout(linha(rotulo(T("some"), 13, FRACO), None, self.limpar_, self.copiar_))
        self.lista.itemSelectionChanged.connect(self._botoes)
        self._botoes()

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self.vazio.setGeometry(0, 0, self.lista.width(), self.lista.height())

    def _botoes(self):
        n, sel = self.lista.count(), len(self.lista.selectedItems())
        self.vazio.setVisible(not n)
        self.limpar_.setEnabled(n > 0)
        self.copiar_.setEnabled(n > 0)
        self.copiar_.trocar(T("copiar_n", sel) if sel else T("copiar_tudo"))

    def adicionar(self, quem, original, traducao, eu=False):
        self.receber((time.strftime("%H:%M"), quem, original, traducao, eu))

    def receber(self, fala):
        hora, quem, original, traducao, eu = fala
        barra = self.lista.verticalScrollBar()
        no_fim = barra.value() >= barra.maximum() - 4  # não puxa a tela de quem está relendo
        rot = QLabel(wordWrap=True, textFormat=Qt.RichText)
        rot.setAttribute(Qt.WA_TransparentForMouseEvents)
        rot.setContentsMargins(6, 9, 14, 9)
        texto = f'<span style="font-size:13px;color:{AMARELO if eu else FRACO}">{hora}&nbsp; {html.escape(quem)}</span>'
        if original != traducao:
            texto += f'<br><span style="font-size:14px;color:{FRACO}">{html.escape(original)}</span>'
        rot.setText(texto + f'<br><span style="font-size:17px;font-weight:600">{html.escape(traducao)}</span>')
        it = QListWidgetItem(self.lista)
        it.setData(Qt.UserRole, f"[{hora}] {quem}: {original}" + (f"\n  -> {traducao}" if original != traducao else ""))
        it.setData(Qt.UserRole + 1, fala)
        self.lista.setItemWidget(it, rot)
        rot.ensurePolished()  # a altura depende da fonte do estilo, só aplicada agora
        largura = LARGURA - 92 - 48 - 10
        it.setSizeHint(QSize(largura, rot.heightForWidth(largura) + 6))
        while self.lista.count() > self.MAXIMO:
            self.lista.takeItem(0)
        if no_fim:
            self.lista.scrollToBottom()
        self._botoes()

    def copiar(self):
        itens = [self.lista.item(i) for i in range(self.lista.count())]
        itens = [i for i in itens if i.isSelected()] or itens
        QApplication.clipboard().setText("\n".join(i.data(Qt.UserRole) for i in itens))
        self.copiar_.trocar(T("copiado"))
        QTimer.singleShot(1200, self, self._botoes)

    def limpar(self):
        self.lista.clear()
        self._botoes()


class Amostra(Tocavel):
    """Um estilo de legenda, mostrado como ele é."""

    def __init__(self, estilo):
        super().__init__(T(estilo))
        self.estilo = estilo
        self.setCheckable(True)
        self.setAutoExclusive(True)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

    def sizeHint(self):
        return QSize(150, 92)

    def paintEvent(self, _):
        p = self.pincel()
        r = QRectF(self.rect()).adjusted(1, 1, -1, -27)
        p.setPen(QPen(QColor(AMARELO) if self.isChecked() else misturar(RISCO, FRACO, self.luz), 2))
        p.setBrush(QColor("#5d8088"))  # um fundo claro, como um mundo de dia
        p.drawRoundedRect(r, 4, 4)
        desenho.legendas(p, r.adjusted(4, 4, -4, -8), [("", "", "Olá!" if T.atual == 0 else "Hello!")], self.estilo, 23, False)
        p.setFont(letra(14, QFont.DemiBold if self.isChecked() else QFont.Normal))
        p.setPen(QColor(TINTA if self.isChecked() else FRACO))
        p.drawText(QRectF(0, self.height() - 24, self.width(), 22), Qt.AlignCenter, self.text())
        self.foco(p)


class Modo(Tocavel):
    """Escolha do primeiro uso, com o caminho da voz desenhado."""

    def __init__(self, titulo, icones_, linhas):
        super().__init__(titulo)
        self.icones_, self.linhas = icones_, linhas
        self.setAccessibleDescription(". ".join(linhas))
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

    def sizeHint(self):
        return QSize(270, 236)

    def paintEvent(self, _):
        p = self.pincel()
        r = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        p.setPen(QPen(misturar(RISCO, AMARELO, self.luz), 2))
        p.setBrush(misturar(FUNDO, ALTO, .4 + .6 * self.luz))
        p.drawRoundedRect(r, 6, 6)
        y, passo = 26, (r.width() - 48 - 40) / (len(self.icones_) - 1)
        p.setPen(QPen(QColor(AMARELO), 3))
        p.drawLine(QRectF(44, y + 20, 0, 0).topLeft(), QRectF(r.width() - 44, y + 20, 0, 0).topLeft())
        for i, ic in enumerate(self.icones_):
            q = QRectF(24 + i * passo, y, 40, 40)
            p.setPen(QPen(QColor(AMARELO), 2))
            p.setBrush(QColor(PALCO))
            p.drawRoundedRect(q, 4, 4)
            icones.desenhar(p, ic, q.x() + 9, q.y() + 9, 22, TINTA)
        p.setFont(letra(22, QFont.Bold))
        p.setPen(QColor(TINTA))
        p.drawText(QRectF(24, 88, r.width() - 40, 32), Qt.AlignVCenter, self.text())
        p.setFont(letra(15))
        yy = 130
        for t in self.linhas:
            c = p.boundingRect(QRectF(24, yy, r.width() - 44, 60), Qt.TextWordWrap, t)
            p.setPen(QColor(FRACO if yy > 130 else TINTA))
            p.drawText(QRectF(24, yy, r.width() - 44, 60), Qt.TextWordWrap, t)
            yy += c.height() + 9
        self.foco(p, 6)


class Assistente(QWidget):
    """Primeiro uso: idioma, modo, chaves (se quiser) e o download."""
    fim = Signal()

    def __init__(self, painel):
        super().__init__(objectName="fundo")
        self.painel, self.jan = painel, painel.jan
        lay = coluna(self)
        self.pilha = QStackedWidget()
        lay.addWidget(self.pilha)
        self.fila = []
        self._idioma()
        self._modo()
        self.contas = {n: Conectar(n) for n in NOMES}
        for c in self.contas.values():
            c.pronto.connect(self._conta_pronta)
            self.pilha.addWidget(c)
        self._baixar()

    def _tela(self, titulo, sub=""):
        w = QWidget()
        lay = coluna(w, (40, 34, 40, 28), 0)
        if not self.pilha.count():
            m = QLabel()
            m.setPixmap(QPixmap.fromImage(icones.marca(52)))
            lay.addLayout(linha(m, rotulo(NOME, 30, AMARELO, 700), None, espaco=14))
            lay.addSpacing(18)
        lay.addWidget(rotulo(titulo, 28, peso=700, quebra=True))
        if sub:
            lay.addSpacing(6)
            lay.addWidget(rotulo(sub, 15, FRACO))
        lay.addSpacing(26)
        self.pilha.addWidget(w)
        return w, lay

    def _idioma(self):
        self.t_idioma, lay = self._tela(T("a_idioma"))
        g = QGridLayout()
        g.setSpacing(10)
        for i, (cod, nome) in enumerate(NATIVOS.items()):
            b = Botao(nome, alto=62, ao_clicar=lambda c=cod: self._escolheu_idioma(c))
            b.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
            if cod == self.jan.cfg["destino"]:
                b.cheio = True
                self.sugerido = b
            g.addWidget(b, i // 3, i % 3)
        lay.addLayout(g)
        lay.addSpacing(26)
        self.outro = Seletor(T("outro_idioma"), destinos(T.atual), self.jan.cfg["destino"])
        self.outro.escolhido.connect(self._escolheu_idioma)
        lay.addWidget(self.outro)
        lay.addStretch()

    def _escolheu_idioma(self, cod):
        self.jan.mudar("destino", cod)
        base = cod.split("-")[0]
        self.jan.mudar("mic_origem", base)
        self.jan.mudar("mic_destino", "en" if base != "en" else "ja")
        self.pilha.setCurrentWidget(self.t_modo)

    def _modo(self):
        self.t_modo, lay = self._tela(T("a_modo"), T("a_mudar"))
        gratis = Modo(T("m_gratis"), ("ouvir", "pc", "traduzir", "legenda"),
                      (T("m_gratis_1"), T("m_gratis_2"), T("m_gratis_3")))
        chave = Modo(T("m_chave"), ("ouvir", "nuvem", "historico", "legenda"),
                     (T("m_chave_1"), T("m_chave_2"), T("m_chave_3")))
        gratis.clicked.connect(lambda: self._seguir([]))
        chave.clicked.connect(lambda: self._seguir(list(NOMES)))
        self.gratis, self.chave = gratis, chave
        lay.addLayout(linha(gratis, chave, espaco=16))
        lay.addStretch()
        lay.addLayout(linha(Elo(T("voltar"), lambda: self.pilha.setCurrentWidget(self.t_idioma), "voltar"), None))

    def _seguir(self, fila):
        self.fila = fila
        if fila:
            c = self.contas[fila[0]]
            c.abrir()
            self.pilha.setCurrentWidget(c)
        elif preparo.falta(self.jan.cfg["modelo"]):
            self.pilha.setCurrentWidget(self.t_baixar)
        else:
            self.concluir()

    def _conta_pronta(self, nome, ligou):
        self.jan.mudar(OPCAO[nome], ligou)
        self.painel.religar(nome)
        self._seguir(self.fila[1:])

    def _baixar(self):
        self.t_baixar, lay = self._tela(T("a_baixar"), T("a_baixar_d"))
        tem = preparo.tem_nvidia()
        self.opcoes = [("small", T("leve"), T("d_leve"), True), ("large-v3-turbo", T("preciso"),
                       T("d_preciso") if tem else T("sem_placa"), tem)]
        self.duplo = Duplo([(None, o[1]) for o in self.opcoes], self._indice(), 300, T("qualidade_pc"))
        self.duplo.setEnabled(tem)
        self.duplo.escolhido.connect(self._trocar_modelo)
        self.det = rotulo("", 15, FRACO)
        lay.addWidget(self.duplo)
        lay.addSpacing(12)
        lay.addWidget(self.det)
        lay.addSpacing(30)
        self.botao = Botao("", "baixar", cheio=True, alto=52, ao_clicar=self._comecar)
        lay.addLayout(linha(self.botao, None))
        lay.addStretch()
        lay.addLayout(linha(Elo(T("voltar"), lambda: self.pilha.setCurrentWidget(self.t_modo), "voltar"), None))
        self._detalhe()

    def _indice(self):
        return 1 if self.jan.cfg["modelo"] == "large-v3-turbo" else 0

    def _trocar_modelo(self, i):
        self.jan.mudar("modelo", self.opcoes[i][0])
        self.duplo.definir(i)
        self._detalhe()

    def _detalhe(self):
        nome, _, detalhe, _ = self.opcoes[self._indice()]
        self.det.setText(detalhe)
        falta = preparo.tamanho(nome)
        self.botao.trocar(T("baixar", tamanho(falta)) if falta else T("comecar"))

    def _comecar(self):
        self.painel.baixar()
        self.concluir()

    def concluir(self):
        self.jan.mudar("configurado", True)
        self.fim.emit()


class Painel(QWidget):
    _andou = Signal(float, float)
    _baixou = Signal(object)
    _saldo = Signal(str, object)
    refazer = Signal()

    def __init__(self, jan, icone, ao_sair):
        super().__init__(objectName="fundo")
        self.jan, self.icone, self.ao_sair = jan, icone, ao_sair
        self.motor = self.motor_voz = self.mic = self.preparo = None
        self.st_cap, self.st_mot, self.st_mic, self.erro_baixar = "aguardando", "carregando", "mic_desligado", None
        self.feito = self.total = 0.0
        self.saldos, self.lido_em, self.avisou = {}, {}, False
        self.setWindowTitle(NOME)
        self.setWindowIcon(icone)
        self.setStyleSheet(ESTILO)
        self.setFixedSize(LARGURA, ALTURA)
        self.setAttribute(Qt.WA_StyledBackground)
        raiz = coluna(self)
        self.geral = QStackedWidget()
        raiz.addWidget(self.geral)
        self.corpo = QWidget(objectName="fundo")
        self.geral.addWidget(self.corpo)
        self._montar_corpo()
        self.contas = {n: Conectar(n) for n in NOMES}
        for c in self.contas.values():
            c.pronto.connect(self._conta_pronta)
            self.geral.addWidget(c)
        self.assistente = None
        if not jan.cfg["configurado"]:
            self.assistente = Assistente(self)
            self.assistente.fim.connect(lambda: self.geral.setCurrentWidget(self.corpo))
            self.geral.addWidget(self.assistente)
            self.geral.setCurrentWidget(self.assistente)
        jan.mudou.connect(self.sincronizar)
        self._andou.connect(self._progresso)
        self._baixou.connect(self._fim_baixar)
        self._saldo.connect(self._chegou_saldo)
        self.relogio = QTimer(self, interval=60, timeout=self._pulso)
        self.mostrar_estado()
        self.mostrar_caminho()

    # ---- montagem

    def _montar_corpo(self):
        cfg, jan = self.jan.cfg, self.jan
        lay = QHBoxLayout(self.corpo)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        trilho = QWidget(objectName="trilho")
        trilho.setAttribute(Qt.WA_StyledBackground)
        trilho.setFixedWidth(92)
        lt = coluna(trilho, (0, 0, 0, 14))
        self.paginas, self.abas = QStackedWidget(), []
        for k, nome in enumerate(("ouvir", "falar", "historico", "visual", "ajustes")):
            b = Aba(nome, T(nome))
            b.clicked.connect(lambda _=False, k=k: self.trocar_aba(k))
            lt.addWidget(b)
            self.abas.append(b)
        self.abas[0].setChecked(True)
        lt.addStretch()
        self.pausa = Pausa()
        self.pausa.clicked.connect(lambda: jan.pausar(not jan.pausado))
        lt.addWidget(self.pausa, 0, Qt.AlignHCenter)
        lt.addSpacing(8)
        lt.addWidget(BotaoIcone("sair", T("encerrar"), self.ao_sair), 0, Qt.AlignHCenter)
        lay.addWidget(trilho)
        lay.addWidget(self.paginas, 1)
        self._ouvir(cfg)
        self._falar(cfg)
        self.historico = Historico()
        self.paginas.addWidget(self.historico)
        self._visual(cfg)
        self._ajustes(cfg)

    def _pagina(self, topo=None):
        w = QWidget()
        fora = coluna(w)
        if topo:
            fora.addWidget(topo)
        lay = coluna(margens=(24, 18, 24, 18), espaco=0)
        fora.addLayout(lay, 1)
        self.paginas.addWidget(w)
        return lay

    def _par(self, de, chave_de, para, chave_para):
        de.escolhido.connect(lambda c: self.jan.mudar(chave_de, c))
        para.escolhido.connect(lambda c: self.jan.mudar(chave_para, c))
        lay = QHBoxLayout()
        lay.setSpacing(16)
        lay.addWidget(de, 1)
        lay.addWidget(Icone("seta", 24, AMARELO), 0, Qt.AlignVCenter)
        lay.addWidget(para, 1)
        return lay

    def _chave(self, lay, chave, texto, detalhe=""):
        b = Chave(texto, self.jan.cfg[chave], detalhe)
        b.toggled.connect(lambda v: self.jan.mudar(chave, v))
        lay.addWidget(b)
        self.interruptores[chave] = b
        return b

    def _ouvir(self, cfg):
        self.interruptores = {}
        self.palco = Palco(cfg)
        lay = self._pagina(self.palco)
        self.barra = Barra()
        self.acao = Botao("", "baixar", cheio=True, ao_clicar=self._acao)
        self.aviso = QWidget()
        la = QHBoxLayout(self.aviso)
        la.setContentsMargins(0, 0, 0, 14)
        la.setSpacing(12)
        self.txt_aviso = rotulo("", 14, quebra=True)
        la.addWidget(self.txt_aviso, 1)
        la.addWidget(self.acao)
        lay.addWidget(self.aviso)
        lay.addWidget(self.barra)
        self.falado = Seletor(T("eles_falam"), falados(T.atual, T("automatico")), cfg["origem"])
        self.destino = Seletor(T("voce_le"), destinos(T.atual), cfg["destino"])
        lay.addLayout(self._par(self.falado, "origem", self.destino, "destino"))
        lay.addStretch()
        self.est = {
            "elevenlabs": Estacao("ouvir", T("entender"), [("pc", T("no_pc")), ("nuvem", "ElevenLabs")], False),
            "openrouter": Estacao("traduzir", T("traduzir"), [(None, "Google"), (None, "IA" if T.atual == 0 else "AI")],
                                  True)}
        for nome, e in self.est.items():
            e.escolhido.connect(lambda i, n=nome: self.trocar_modo(n, i))
            e.trocar_chave.connect(lambda n=nome: self.abrir_conta(n))
            lay.addWidget(e)

    def _falar(self, cfg):
        self.balao = Balao()
        self.balao.setFixedHeight(190)
        lay = self._pagina(self.balao)
        self._chave(lay, "mic", T("minha_voz"), T("d_minha_voz"))
        lay.addSpacing(14)
        self.minha = Seletor(T("voce_fala"), falados(T.atual, T("automatico")), cfg["mic_origem"])
        self.deles = Seletor(T("eles_leem"), destinos(T.atual), cfg["mic_destino"])
        lay.addLayout(self._par(self.minha, "mic_origem", self.deles, "mic_destino"))
        lay.addSpacing(14)
        self.mics = Seletor(T("microfone"), {"": T("mic_padrao")}, cfg["mic_disp"], 52)
        self.mics.escolhido.connect(lambda c: self.jan.mudar("mic_disp", c))
        lay.addWidget(self.mics)
        lay.addSpacing(16)
        self._chave(lay, "mic_mudo", T("respeitar_mudo"))
        self._chave(lay, "mic_original", T("mandar_original"))
        lay.addStretch()

    def _visual(self, cfg):
        self.previa = Palco(cfg, 170, amostra=True)
        lay = self._pagina(self.previa)
        self.amostras = {}
        fila = QHBoxLayout()
        fila.setSpacing(12)
        for e in desenho.ESTILOS:
            a = Amostra(e)
            a.setChecked(cfg["estilo"] == e)
            a.clicked.connect(lambda _=False, e=e: self.jan.mudar("estilo", e))
            fila.addWidget(a)
            self.amostras[e] = a
        lay.addLayout(fila)
        lay.addSpacing(16)
        g = QGridLayout()
        g.setHorizontalSpacing(16)
        g.setVerticalSpacing(6)
        self._deslizante(g, 0, "tamanho", "fonte", 14, 48, "")
        self._deslizante(g, 1, "tempo", "segundos", 4, 30, " s")
        lay.addLayout(g)
        lay.addSpacing(12)
        self._chave(lay, "mostrar_original", T("original"))
        self._chave(lay, "travada", T("travar"), T("d_travar"))
        lay.addStretch()

    def _deslizante(self, g, i, texto, chave, minimo, maximo, unidade):
        valor = rotulo(f"{self.jan.cfg[chave]}{unidade}", 16, peso=600)
        valor.setFixedWidth(44)
        valor.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        s = QSlider(Qt.Horizontal, minimum=minimo, maximum=maximo, value=self.jan.cfg[chave])
        s.setAccessibleName(T(texto))

        def mudou(v):
            valor.setText(f"{v}{unidade}")
            self.jan.mudar(chave, v)
        s.valueChanged.connect(mudou)
        g.addWidget(rotulo(T(texto)), i, 0)
        g.addWidget(s, i, 1)
        g.addWidget(valor, i, 2)

    def _ajustes(self, cfg):
        lay = self._pagina()
        tem = preparo.tem_nvidia()
        lay.addWidget(rotulo(T("qualidade_pc"), 17, peso=600))
        lay.addSpacing(8)
        self.modelos = ("small", "large-v3-turbo")
        self.qual = Duplo([(None, T("leve")), (None, T("preciso"))], self._i_modelo(), 260, T("qualidade_pc"))
        self.qual.setEnabled(tem or cfg["modelo"] == "large-v3-turbo")
        self.qual.escolhido.connect(self.trocar_modelo)
        self.det_qual = rotulo("", 13, FRACO)
        self.tem_placa = tem
        lay.addLayout(linha(self.qual, self.det_qual, None, espaco=14))
        lay.addSpacing(26)
        lingua = Duplo([(None, "Português"), (None, "English")], T.atual, 260, T("interface"))
        lingua.escolhido.connect(self._trocar_lingua)
        lay.addWidget(rotulo(T("interface"), 17, peso=600))
        lay.addSpacing(8)
        lay.addWidget(lingua)
        self.lingua = lingua
        lay.addSpacing(20)
        self._chave(lay, "abrir_painel", T("abrir_painel"))
        lay.addStretch()
        lay.addLayout(linha(Elo(T("pasta"), lambda: os.startfile(DADOS), "site"), None))
        lay.addSpacing(8)
        marca = QLabel()
        marca.setPixmap(QPixmap.fromImage(icones.marca(36)))
        t = coluna(espaco=1)
        t.addWidget(rotulo(f"{NOME} {VERSAO}", 15, peso=600))
        t.addWidget(rotulo(T("nao_oficial"), 13, FRACO))
        pe = QHBoxLayout()
        pe.setSpacing(12)
        pe.addWidget(marca)
        pe.addLayout(t, 1)
        lay.addLayout(pe)
        self._detalhe_modelo()

    # ---- ações

    def _i_modelo(self):
        return 1 if self.jan.cfg["modelo"] == "large-v3-turbo" else 0

    def _detalhe_modelo(self):
        falta = preparo.tamanho(self.jan.cfg["modelo"])
        d = T("d_preciso") if self._i_modelo() else T("d_leve") if self.tem_placa else T("sem_placa")
        self.det_qual.setText(d + (f" ({tamanho(falta)})" if falta else ""))

    def trocar_modelo(self, i):
        if self.preparo:
            return  # termina o download atual primeiro
        self.jan.mudar("modelo", self.modelos[i])
        self.qual.definir(i)
        self.erro_baixar = None
        self._detalhe_modelo()
        if self.motor:
            self.motor.carregar()
        if preparo.falta(self.modelos[i]):
            self.trocar_aba(0)
            self.mostrar_estado()

    def _trocar_lingua(self, i):
        self.lingua.definir(i)
        self.jan.mudar("interface", ("pt", "en")[i])
        QTimer.singleShot(180, self.refazer.emit)

    def trocar_aba(self, k):
        self.paginas.setCurrentIndex(k)
        self.abas[k].setChecked(True)
        self._posicionar()

    def _posicionar(self):
        self.jan.situar(posicionando=self.isVisible() and not self.isMinimized() and
                        self.geral.currentWidget() is self.corpo and self.paginas.currentIndex() == 3)

    def trocar_modo(self, nome, i):
        if i and not chaves.ler(nome):
            return self.abrir_conta(nome)
        self.jan.mudar(OPCAO[nome], bool(i))
        self.religar(nome)

    def abrir_conta(self, nome):
        self.contas[nome].abrir()
        self.geral.setCurrentWidget(self.contas[nome])

    def _conta_pronta(self, nome, ligou):
        self.geral.setCurrentWidget(self.corpo)
        self.saldos.pop(nome, None)
        self.lido_em.pop(nome, None)
        self.jan.mudar(OPCAO[nome], ligou)
        self.religar(nome)

    def religar(self, nome):
        """Uma escolha nova apaga o aviso antigo e tenta de novo na hora."""
        for m in self._usos(nome):
            m.religar()
        self.mostrar_caminho()

    def _usos(self, nome):
        if nome == "elevenlabs":
            return [self.motor.nuvem] if self.motor else []
        return [m for m in (self.motor and self.motor.tradutor.ia, self.motor_voz and self.motor_voz.falador.ia) if m]

    def baixar(self):
        if self.preparo:
            return
        self.erro_baixar = None
        self.feito, self.total = 0.0, float(preparo.tamanho(self.jan.cfg["modelo"]) or 1)
        self.preparo = preparo.Preparo(self.jan.cfg["modelo"], self._andou.emit, self._baixou.emit)
        self.preparo.start()
        self.mostrar_estado()

    def _acao(self):
        if self.preparo:
            self.preparo.parar.set()
        else:
            self.baixar()

    def _progresso(self, feito, total):
        self.feito, self.total = feito, total
        self.barra.definir(feito / total if total else 0)
        self.txt_aviso.setText(f"{tamanho(feito)} / {tamanho(total)}")

    def _fim_baixar(self, erro):
        self.preparo = None
        self.erro_baixar = None if erro == "cancelado" else erro
        self._detalhe_modelo()
        if not erro and self.motor:
            self.motor.carregar()
        self.mostrar_estado()

    # ---- estado

    def status_captura(self, s):
        self.st_cap = s
        self.mostrar_estado()

    def status_motor(self, s):
        self.st_mot = s
        self.mostrar_estado()

    def novo_status_mic(self, s):
        self.st_mic = s
        self.mostrar_balao()

    def mostrar_estado(self):
        pausado, nuvem = self.jan.pausado, bool(self.motor and self.motor.nuvem.ligada())
        baixando = self.preparo is not None
        sem = self.st_mot == "sem_modelo" and not baixando
        # Com a ElevenLabs ligada as legendas já funcionam enquanto o modelo do PC não chega.
        det = ""
        if pausado:
            e, cor, vazio = T("st_pausado"), FRACO, T("st_pausado")
        elif baixando and not nuvem:
            e, cor, vazio = T("st_baixando"), AMARELO, T("st_baixando")
            det = T("a_baixar_d")
        elif sem and not nuvem:
            e, cor, vazio = T("st_modelo"), CORAL, T("st_modelo")
        elif self.st_mot == "erro_modelo" and not nuvem:
            e, cor, vazio = T("st_erro_modelo"), CORAL, T("st_erro_modelo")
            det = T("tente_leve") if self._i_modelo() else ""
        elif self.st_mot == "carregando" and not nuvem:
            e, cor, vazio = T("st_carregando"), AMARELO, T("st_carregando")
        elif self.st_cap == "ouvindo":
            e, cor, vazio = T("st_ouvindo"), AMARELO, T("vazio_ouvir")
        elif self.st_cap == "erro":
            e, cor, vazio = T("st_erro"), CORAL, T("st_erro")
        else:
            e, cor, vazio = T("st_abra"), FRACO, T("st_abra")
        self.palco.definir(e, cor, vazio, det)
        self.jan.definir_estado(vazio)
        self.pausa.definir(pausado)

        falta = preparo.tamanho(self.jan.cfg["modelo"]) if (sem or self.erro_baixar) and not baixando else 0
        self.aviso.setVisible(baixando or bool(falta))
        self.barra.setVisible(baixando)
        self.acao.cheio = not baixando
        if baixando:
            self.acao.icone = None
            self.acao.trocar(T("cancelar"))
            self._progresso(self.feito, self.total)
        elif falta:
            self.acao.icone = "baixar"
            erro = self.erro_baixar
            if erro:
                livre = shutil.disk_usage(DADOS).free
                precisa = max(falta * 1.5 + 2e8 - livre, 1e8)
                self.txt_aviso.setText(T("x_" + erro, tamanho(precisa)) if erro == "disco" else T("x_" + erro))
                self.acao.trocar(T("tentar"))
            else:
                self.txt_aviso.setText(T("a_baixar_d"))
                self.acao.trocar(T("baixar", tamanho(falta)))
        self.barra.definir(self.feito / self.total if self.total else 0)
        self.mostrar_balao()

    def mostrar_balao(self):
        s = "st_pausado" if self.jan.pausado else self.st_mic
        if self.jan.cfg["mic"] and self.st_mot in ("sem_modelo", "erro_modelo") and s in ("mic_pode", "st_carregando"):
            s = "st_modelo" if self.st_mot == "sem_modelo" else "st_erro_modelo"  # sua voz só é ouvida no PC
        self.balao.dica = T("vazio_falar") if s == "mic_desligado" else T(s)
        self.balao.como = T("mic_osc_como") if s == "mic_osc" else ""
        self.balao.update()

    def mostrar_caminho(self):
        for nome, e in self.est.items():
            ligada = bool(self.jan.cfg[OPCAO[nome]] and chaves.ler(nome))
            e.duplo.definir(int(ligada))
            problema = next((m.problema for m in self._usos(nome) if m.problema), None) if ligada else None
            base = {"elevenlabs": ("d_pc", "d_eleven"), "openrouter": ("d_google", "d_ia")}[nome][ligada]
            texto = T("p_" + problema) if problema else T(base)
            if e.sub.text() != texto:
                e.sub.setText(texto)
                e.sub.setStyleSheet(f"font-size:13px;color:{CORAL if problema else FRACO}")
            e.elo.setVisible(ligada)
            e.saldo.setText(texto_saldo(self.saldos.get(nome)) if ligada else "")
            e.update()
            # Saldo: ao abrir e depois a cada 2 minutos, só com a janela visível.
            if ligada and self.isVisible() and time.monotonic() - self.lido_em.get(nome, -999) > 120:
                self.lido_em[nome] = time.monotonic()
                threading.Thread(target=lambda n=nome, k=chaves.ler(nome): self._saldo.emit(n, contas.saldo(n, k)),
                                 daemon=True).start()

    def _chegou_saldo(self, nome, s):
        self.saldos[nome] = s
        self.mostrar_caminho()

    def nova_legenda(self, _frase, idioma, original, traducao):
        self.palco.itens = (self.palco.itens + [(idioma, original, traducao)])[-2:]
        nome = falados(T.atual, "").get(idioma, idioma)
        self.historico.adicionar(nome, original, traducao)
        for e in self.est.values():
            e.brilho = 1.0

    def fala_enviada(self, original, traducao):
        self.balao.original, self.balao.traducao = original, traducao
        self.balao.update()
        self.historico.adicionar(T("voce"), original, traducao, True)

    def definir_mics(self, nomes):
        # O escolhido continua na lista mesmo desconectado, para voltar sozinho.
        atual = self.jan.cfg["mic_disp"]
        self.mics.definir_itens({"": T("mic_padrao"), **{n: n for n in nomes}, **({atual: atual} if atual else {})})

    def sincronizar(self, chave):
        cfg = self.jan.cfg
        if chave in self.interruptores:
            self.interruptores[chave].setChecked(cfg[chave])
        for c, s in (("origem", self.falado), ("destino", self.destino), ("mic_origem", self.minha),
                     ("mic_destino", self.deles)):
            if c == chave:
                s.definir(cfg[c])
        if chave in ("origem", "destino", "pausado"):
            self.palco.itens = []
        if chave in ("mic_origem", "mic_destino", "mic"):
            self.balao.original = self.balao.traducao = ""
        if chave == "modelo":
            self.qual.definir(self._i_modelo())
            self._detalhe_modelo()
        if chave == "travada" or chave == "estilo":
            self.amostras[cfg["estilo"]].setChecked(True)
        self.previa.update()
        self.palco.update()
        self.mostrar_estado()
        if chave in OPCAO.values():
            self.mostrar_caminho()

    def _pulso(self):
        n = 0.0
        if self.motor and not self.jan.pausado:
            n, self.motor.nivel = self.motor.nivel, 0.0
        self.palco.empurrar(n)
        for e in self.est.values():
            if e.brilho > 0:
                e.brilho = max(0.0, e.brilho - .03)
                e.update()
        self.batidas = getattr(self, "batidas", 0) + 1
        if self.batidas % 16 == 0:
            self.mostrar_caminho()  # percebe uma chave que parou de funcionar

    # ---- janela

    def showEvent(self, e):
        self.relogio.start()
        if self.mic:
            self.mic.listar.set()
        self.mostrar_caminho()
        dwm = ctypes.windll.dwmapi.DwmSetWindowAttribute
        hwnd = ctypes.c_void_p(int(self.winId()))
        r, g, b = (int(NOITE[i:i + 2], 16) for i in (1, 3, 5))
        for atributo, valor in ((20, 1), (35, r | g << 8 | b << 16)):  # título escuro; no Windows 11, da nossa cor
            dwm(hwnd, atributo, ctypes.byref(ctypes.c_int(valor)), 4)
        super().showEvent(e)
        self._posicionar()

    def hideEvent(self, e):
        self.relogio.stop()
        super().hideEvent(e)
        self._posicionar()

    def closeEvent(self, e):
        if not self.jan.cfg["configurado"]:
            self.ao_sair()  # desistiu no primeiro uso: não fica nada escondido rodando
        elif not self.avisou:
            self.avisou = True
            self.jan.avisar(T("continua"))
        super().closeEvent(e)

    def changeEvent(self, e):
        if e.type() == QEvent.ActivationChange and self.isActiveWindow() and self.mic:
            self.mic.listar.set()
        super().changeEvent(e)
        if e.type() == QEvent.WindowStateChange:
            self._posicionar()

    def abrir(self):
        self.showNormal()
        self.raise_()
        self.activateWindow()
        self.setFocus()  # sem contorno de foco até a pessoa usar o teclado
