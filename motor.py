"""Transforma áudio em legendas: detecção de voz -> Whisper (local) -> tradução."""
import json
import logging
import queue
import re
import threading
import time
import urllib.parse
import urllib.request

import numpy as np

from faster_whisper import WhisperModel
from faster_whisper.vad import VadOptions, get_speech_timestamps

import preparo
from ia import IA
from nuvem import Nuvem
from textos import T

TAXA = 16000
SILENCIO_FINAL = 0.6   # s de silêncio que encerram a frase
MAX_FRASE = 12.0       # s; corta falas contínuas
MIN_FALA = 0.35        # s; ignora ruídos curtos
FRASE_LONGA = 6.0      # s; daqui em diante, qualquer pausa curta já serve para cortar

# Termos que o Whisper erra sem ajuda. Mantenha a lista curta: longa demais, ele passa a inventá-los.
TERMOS = ("VRChat, avatar, Quest, full body tracking, Vive trackers, SlimeVR, crasher, instance, VRCFury, "
          "Modular Avatar, PhysBones, Booth, trusted user, Black Cat, Great Pug")

# Frases que o Whisper costuma inventar em ruído ou música.
ALUCINACOES = re.compile(
    r"^\W*(thanks? (you )?(so much )?for watching.*|(please )?(like and )?subscribe.*|"
    r"ご視聴ありがとうございました|字幕.*|시청해\s?주셔서 감사합니다|"
    r"legendas? (pela|por).*|subtitles by.*|amara\.org.*|you)\W*$", re.I)


def carregar_modelo(nome):
    """"large-v3-turbo" usa a placa NVIDIA; "small" usa o processador."""
    pasta = preparo.achar_modelo(nome)
    if not pasta:
        raise RuntimeError("modelo não baixado")
    preparo.usar_dll()
    tentativas = (("cuda", "int8_float16"), ("cuda", "float16")) if nome != "small" else (("cpu", "int8"),)
    for disp, tipo in tentativas:
        try:
            m = WhisperModel(str(pasta), device=disp, compute_type=tipo, cpu_threads=4)
            list(m.transcribe(np.zeros(TAXA, np.float32), language="en")[0])  # aquece e valida
            logging.info("Whisper %s em %s/%s", nome, disp, tipo)
            return m
        except Exception as e:
            logging.warning("Whisper %s em %s/%s falhou: %s", nome, disp, tipo, e)
    raise RuntimeError("nenhum modo funcionou")


def traduzir(texto, origem, destino):
    """Endpoint web gratuito do Google (não oficial). Só o texto é enviado, nunca o áudio."""
    q = urllib.parse.urlencode({"client": "gtx", "sl": origem or "auto", "tl": destino, "dt": "t", "q": texto})
    req = urllib.request.Request(f"https://translate.googleapis.com/translate_a/single?{q}",
                                 headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=4) as r:
        return "".join(p[0] for p in json.load(r)[0] if p[0])


class Tradutor(threading.Thread):
    """Entrega cada frase uma única vez, já na versão definitiva: legenda que muda não dá para ler."""

    def __init__(self, cfg, ao_legenda):
        super().__init__(daemon=True)
        self.cfg, self.ao_legenda = cfg, ao_legenda
        self.fila = queue.Queue()
        self.ia = IA(cfg)

    def run(self):
        while True:
            frase, idioma, texto = self.fila.get()
            try:
                self.ao_legenda(frase, idioma, texto, self._traduzir(idioma, texto))
            except Exception:
                logging.exception("Erro ao entregar a legenda")
            self.ia.contexto.append(texto)

    def _traduzir(self, idioma, texto):
        destino = self.cfg["destino"]
        if idioma == destino.split("-")[0]:
            return texto
        # Com muita gente falando a fila cresce; aí o Google, mais rápido, evita atraso.
        saida = self.ia.traduzir(texto, destino, 2.5) if self.fila.qsize() < 3 else None
        if saida:
            return saida
        try:
            return traduzir(texto, None, destino)
        except Exception as e:
            logging.warning("Tradução falhou: %s", e)
            return f"[{T('sem_traducao')}] {texto}"


class Motor(threading.Thread):
    """ao_legenda(id, idioma, original, tradução) é chamado fora da thread da interface."""
    chave_origem = "origem"
    silencio = SILENCIO_FINAL

    def __init__(self, cfg, ao_legenda, ao_status, ao_falando=None):
        super().__init__(daemon=True)
        self.cfg, self.ao_legenda, self.ao_status = cfg, ao_legenda, ao_status
        self.trava = threading.Lock()
        self.entrada = []
        self.nivel = 0.0  # pico recente, para o medidor do painel
        self.pausado = False
        self.parar = threading.Event()
        self.pronto = threading.Event()
        self.modelo = self.carregado = None
        self.carga = threading.Lock()
        self.ao_falando, self.falava = ao_falando, False
        self.tradutor = Tradutor(cfg, ao_legenda)
        self.nuvem = Nuvem(cfg)

    def receber(self, audio):
        if self.pausado:
            audio = np.zeros_like(audio)  # silêncio encerra a frase em andamento
        elif len(audio):
            self.nivel = max(self.nivel, float(np.abs(audio).max()))
        if self.pronto.is_set():
            with self.trava:
                self.entrada.append(audio)

    def falando(self, sim):
        if sim != self.falava:
            self.falava = sim
            if self.ao_falando:
                self.ao_falando(sim)

    def entregar(self, frase, idioma, texto):
        self.tradutor.fila.put((frase, idioma, texto))

    def carregar(self):
        """Carrega o modelo escolhido sem parar o que já funciona. Pode ser chamado de novo para trocar."""
        threading.Thread(target=self._carregar, daemon=True).start()

    def _carregar(self):
        with self.carga:
            nome = self.cfg["modelo"]
            if nome == self.carregado:
                return self.ao_status("pronto")
            if not nome or preparo.falta(nome):
                return self.ao_status("sem_modelo")
            self.ao_status("carregando")
            try:
                self.modelo, self.carregado = carregar_modelo(nome), nome
            except Exception:
                logging.exception("modelo")
                return self.ao_status("erro_modelo")
            self.pronto.set()
            self.ao_status("pronto")

    def preparar(self):
        self.tradutor.start()
        self.carregar()
        while not self.parar.is_set():
            if self.nuvem.ligada():  # a nuvem dispensa o modelo do PC
                self.pronto.set()
            if self.pronto.wait(0.3):
                return True
        return False

    def run(self):
        if not self.preparar():
            return
        buf = np.zeros(0, np.float32)
        frase = 1
        vad = VadOptions(threshold=0.5, min_silence_duration_ms=300, speech_pad_ms=150,
                         min_speech_duration_ms=200)
        while not self.parar.is_set():
            time.sleep(0.15)
            with self.trava:
                novos, self.entrada = self.entrada, []
            if not novos:
                continue
            buf = np.concatenate([buf, *novos])
            try:
                falas = get_speech_timestamps(buf, vad)
                self.falando(bool(falas))
                if not falas:
                    buf = buf[-TAXA // 2:]
                    continue
                ini, fim = falas[0]["start"], falas[-1]["end"]
                dura = len(buf) - ini
                if len(buf) - fim >= self.silencio * TAXA:
                    corte = fim
                elif dura >= FRASE_LONGA * TAXA and len(falas) > 1:
                    corte = falas[-2]["end"]  # na última pausa, para não partir palavras
                elif dura >= MAX_FRASE * TAXA:
                    corte = len(buf)
                else:
                    continue
                if corte - ini >= MIN_FALA * TAXA:
                    self._processar(frase, buf[ini:corte])
                buf, frase = buf[corte:], frase + 1
            except Exception:
                logging.exception("Erro ao processar áudio")
                buf = np.zeros(0, np.float32)

    def _processar(self, frase, audio):
        origem = self.cfg[self.chave_origem]
        ouvido = self.nuvem.ouvir(audio, origem) if self.nuvem else None
        if not ouvido and not self.modelo:
            return  # nuvem fora do ar e nada baixado
        idioma, texto = ouvido or self._whisper(audio, origem)
        if texto and not ALUCINACOES.match(texto):
            self.entregar(frase, idioma, texto)

    def _whisper(self, audio, origem):
        segs, info = self.modelo.transcribe(
            audio, language=None if origem == "auto" else origem, beam_size=5, condition_on_previous_text=False,
            without_timestamps=True, temperature=0.0, hotwords=TERMOS)
        return info.language, " ".join(
            s.text.strip() for s in segs
            if s.no_speech_prob < 0.6 and s.avg_logprob > -1.0 and s.compression_ratio < 2.4).strip()
