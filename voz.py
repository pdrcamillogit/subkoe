"""Sua voz -> texto -> tradução -> balão de chat do VRChat (OSC)."""
import json
import logging
import queue
import socket
import textwrap
import threading
import time
import urllib.request

import comtypes
import numpy as np
import psutil
import sounddevice as sd

from captura import TAXA, achar_pid
from ia import IA
from motor import Motor, traduzir

LIMITE = 144        # caracteres por balão no VRChat
INTERVALO = 1.6     # s entre mensagens; o VRChat bloqueia quem manda rápido demais


def osc(endereco, *args):
    """Monta uma mensagem OSC com textos e booleanos."""
    def campo(b):
        return b + b"\0" * (4 - len(b) % 4)
    tipos, dados = ",", b""
    for a in args:
        if isinstance(a, bool):
            tipos += "T" if a else "F"
        else:
            tipos += "s"
            dados += campo(a.encode("utf-8"))
    return campo(endereco.encode()) + campo(tipos.encode()) + dados


class VRChat:
    """Conversa com o OSC do jogo e lê o estado do mudo pelo OSCQuery (só leitura, local)."""

    def __init__(self, processo):
        self.processo = processo
        self.http = None
        self.porta = 9000
        self.udp = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

    def _ler(self, porta, caminho):
        with urllib.request.urlopen(f"http://127.0.0.1:{porta}{caminho}", timeout=1) as r:
            return json.load(r)

    def estado(self):
        """'fechado', 'sem_osc', 'mudo' ou 'ok'."""
        for _ in range(2):
            if self.http:
                try:
                    v = self._ler(self.http, "/avatar/parameters/MuteSelf").get("VALUE") or [False]
                    return "mudo" if v[0] else "ok"
                except urllib.error.HTTPError:
                    return "ok"  # OSC ativo, mas o avatar ainda não informou o mudo
                except (OSError, ValueError):
                    self.http = None
            pid = achar_pid(self.processo)
            if pid is None:
                return "fechado"
            for c in psutil.net_connections("tcp"):
                if c.pid == pid and c.status == "LISTEN":
                    try:
                        info = self._ler(c.laddr.port, "/?HOST_INFO")
                        if str(info.get("NAME", "")).startswith("VRChat"):
                            self.http, self.porta = c.laddr.port, int(info.get("OSC_PORT", 9000))
                            break
                    except (OSError, ValueError):
                        continue
            if not self.http:
                return "sem_osc"
        return "sem_osc"

    def enviar(self, endereco, *args):
        self.udp.sendto(osc(endereco, *args), ("127.0.0.1", self.porta))


class Falador(threading.Thread):
    """Traduz cada frase com a IA (Google como reserva) e publica no balão."""

    def __init__(self, cfg, vrc, ao_enviar):
        super().__init__(daemon=True)
        self.cfg, self.vrc, self.ao_enviar = cfg, vrc, ao_enviar
        self.fila = queue.Queue()
        self.ia = IA(cfg, 4)
        self.ultimo = 0.0

    def traduzir(self, idioma, texto):
        destino = self.cfg["mic_destino"]
        if idioma == destino.split("-")[0]:
            return texto
        return self.ia.traduzir(texto, destino, 4) or traduzir(texto, None, destino)

    def run(self):
        while True:
            idioma, texto = self.fila.get()
            try:
                traducao = self.traduzir(idioma, texto)
                self.ia.contexto.append(texto)
                junto = f"{traducao}\n{texto}"
                if self.cfg["mic_original"] and traducao != texto and len(junto) <= LIMITE:
                    partes = [junto]
                else:
                    partes = textwrap.wrap(traducao, LIMITE)
                for parte in partes:
                    time.sleep(max(0.0, self.ultimo + INTERVALO - time.monotonic()))
                    if not self.cfg["mic"]:
                        break
                    self.vrc.enviar("/chatbox/input", parte, True, False)
                    self.ultimo = time.monotonic()
                self.ao_enviar(texto, traducao)
            except Exception as e:
                # Sem tradução não publica nada: o texto cru não serviria para quem lê.
                logging.warning("Sua fala não foi enviada: %s", e)


class MotorVoz(Motor):
    """O mesmo reconhecimento, com o modelo já carregado."""
    chave_origem = "mic_origem"
    silencio = 0.7  # quem fala faz mais pausas do que quem só quer ler rápido

    def __init__(self, cfg, principal, ao_enviar):
        super().__init__(cfg, None, lambda _: None)
        self.principal, self.vrc = principal, VRChat(cfg["processo"])
        self.falador = Falador(cfg, self.vrc, ao_enviar)
        self.digitando = False
        self.modelo = True  # quem decide é o motor principal
        self.nuvem = None  # a sua voz é sempre reconhecida no PC

    def preparar(self):
        self.falador.start()
        while not self.parar.is_set():
            if self.principal.modelo:
                self.pronto.set()
                return True
            self.parar.wait(0.5)
        return False

    def _whisper(self, audio, origem):
        self.modelo = self.principal.modelo  # acompanha a troca de modelo
        return super()._whisper(audio, origem)

    def falando(self, sim):
        if sim != self.digitando:
            self.digitando = sim
            self.vrc.enviar("/chatbox/typing", sim)

    def entregar(self, frase, idioma, texto):
        self.falador.fila.put((idioma, texto))


class Microfone(threading.Thread):
    """Abre e fecha o microfone conforme a configuração e o estado do VRChat."""

    def __init__(self, cfg, motor, ao_status, ao_lista):
        super().__init__(daemon=True)
        self.cfg, self.motor, self.ao_status, self.ao_lista = cfg, motor, ao_status, ao_lista
        self.parar, self.listar = threading.Event(), threading.Event()
        self.fluxo, self.nome, self.calado, self.dito = None, None, True, None

    def _dispositivos(self):
        sd._terminate()  # o PortAudio só enxerga aparelhos novos ao reiniciar
        sd._initialize()
        api = next(i for i, h in enumerate(sd.query_hostapis()) if "WASAPI" in h["name"])
        padrao = sd.query_hostapis(api)["default_input_device"]
        mics = {d["name"]: i for i, d in enumerate(sd.query_devices())
                if d["hostapi"] == api and d["max_input_channels"] > 0}
        self.ao_lista(list(mics))
        return mics, padrao

    def _chegou(self, dados, _n, _t, _s):
        audio = dados[:, 0].copy()
        self.motor.receber(np.zeros_like(audio) if self.calado else audio)

    def _abrir(self):
        mics, padrao = self._dispositivos()
        i = mics.get(self.cfg["mic_disp"], padrao)
        if i < 0:
            raise RuntimeError("nenhum microfone")
        self.fluxo = sd.InputStream(samplerate=TAXA, channels=1, dtype="float32", device=i, blocksize=TAXA // 20,
                                    callback=self._chegou, extra_settings=sd.WasapiSettings(auto_convert=True))
        self.fluxo.start()

    def _fechar(self):
        self.calado = True
        if self.fluxo:
            self.fluxo.close()
            self.fluxo = None
            self.motor.receber(np.zeros(TAXA * 2, np.float32))  # encerra a frase em andamento

    def _status(self, texto):
        if texto != self.dito:
            self.dito = texto
            self.ao_status(texto)

    def run(self):
        comtypes.CoInitialize()
        while not self.parar.is_set():
            try:
                self._passo()
            except Exception as e:
                logging.warning("Microfone: %s", e)
                self._fechar()
                self._status("mic_erro")
                self.parar.wait(3)
            self.parar.wait(0.3)
        self._fechar()

    def _passo(self):
        if not self.cfg["mic"] or self.motor.pausado:
            self._fechar()
            if self.listar.is_set():
                self.listar.clear()
                self._dispositivos()
            self._status("st_pausado" if self.cfg["mic"] else "mic_desligado")
            return
        estado = self.motor.vrc.estado()
        if estado in ("fechado", "sem_osc"):
            self._fechar()
            self._status("st_abra" if estado == "fechado" else "mic_osc")
            return
        if self.fluxo and (not self.fluxo.active or self.nome != self.cfg["mic_disp"]):
            self._fechar()
        if not self.fluxo:
            self.nome = self.cfg["mic_disp"]
            self._abrir()
        self.calado = estado == "mudo" and self.cfg["mic_mudo"]
        self._status("mic_mudo" if self.calado else "mic_pode" if self.motor.pronto.is_set() else "st_carregando")
