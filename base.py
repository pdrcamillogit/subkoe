"""Pastas, configuração e chaves. Tudo o que é da pessoa fica em DADOS."""
import base64
import ctypes
import json
import logging
import os
import sys
import threading
from ctypes import POINTER, byref, wintypes
from pathlib import Path

NOME, VERSAO = "Subkoe", "1.1.0"
CONGELADO = getattr(sys, "frozen", False)
RECURSOS = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))


def _pasta_dados():
    if os.environ.get("LEGENDA_DADOS"):
        return Path(os.environ["LEGENDA_DADOS"])
    if not CONGELADO:
        return Path(__file__).resolve().parent
    # Ao lado do programa: quem baixa escolhe o disco. Os modelos ocupam até 4 GB.
    perto = Path(sys.executable).resolve().parent / "dados"
    try:
        perto.mkdir(exist_ok=True)
        teste = perto / ".teste"
        teste.write_text("")
        teste.unlink()
        return perto
    except OSError:
        return Path(os.environ.get("LOCALAPPDATA", Path.home())) / NOME


DADOS = _pasta_dados()
DADOS.mkdir(parents=True, exist_ok=True)

ARQ_CFG = DADOS / "config.json"
PADRAO = {"processo": "VRChat.exe", "modelo": "", "destino": "", "interface": "", "fonte": 24, "estilo": "cinema",
          "mostrar_original": True, "travada": False, "linhas": 3, "segundos": 12, "janela": None,
          "origem": "auto", "mic": False, "mic_origem": "", "mic_destino": "en",
          "mic_disp": "", "mic_original": False, "mic_mudo": True, "abrir_painel": True, "ia": False, "nuvem": False,
          "modelo_ia": "google/gemini-3.1-flash-lite", "configurado": False}


def _gravar(arq, texto):
    """Grava de uma vez: uma queda de energia não deixa o arquivo pela metade."""
    tmp = arq.with_suffix(".tmp")
    tmp.write_text(texto, "utf-8")
    os.replace(tmp, arq)


def carregar_cfg():
    lido = {}
    try:
        lido = json.loads(ARQ_CFG.read_text("utf-8"))
        if not isinstance(lido, dict):
            raise ValueError("formato")
    except FileNotFoundError:
        pass
    except (OSError, ValueError):
        logging.warning("config.json inválido; usando o padrão")
        lido = {}
    # Só aceita o que tem o tipo esperado; um valor estranho não pode impedir o programa de abrir.
    bons = {k: v for k, v in lido.items()
            if k in PADRAO and (PADRAO[k] is None or type(v) is type(PADRAO[k]))}
    j = bons.get("janela")
    if j is not None and not (isinstance(j, list) and len(j) == 4 and all(type(n) is int for n in j)):
        bons["janela"] = None
    return {**PADRAO, **bons}


def salvar_cfg(cfg):
    try:
        _gravar(ARQ_CFG, json.dumps(cfg, indent=2, ensure_ascii=False))
    except OSError as e:
        logging.warning("Não salvei a configuração: %s", e)


# ---- Chaves: cifradas pelo Windows (DPAPI). Copiar a pasta para outra pessoa não entrega a chave.

ARQ_CHAVES = DADOS / "chaves.json"
ANTIGAS = {"openrouter": DADOS / "chave.txt", "elevenlabs": DADOS / "chave_elevenlabs.txt"}


class _Blob(ctypes.Structure):
    _fields_ = [("n", wintypes.DWORD), ("p", POINTER(ctypes.c_char))]


def _dpapi(nome, dados):
    entra, sai = _Blob(len(dados), ctypes.create_string_buffer(dados, len(dados))), _Blob()
    f = getattr(ctypes.windll.crypt32, nome)
    if not f(byref(entra), None, None, None, None, 1, byref(sai)):  # 1: nunca abre janela
        raise OSError("o Windows não liberou a chave")
    try:
        return ctypes.string_at(sai.p, sai.n)
    finally:
        ctypes.windll.kernel32.LocalFree(ctypes.cast(sai.p, ctypes.c_void_p))


class Chaves:
    def __init__(self):
        self.trava, self.mapa = threading.Lock(), {}
        try:
            for nome, v in json.loads(ARQ_CHAVES.read_text("utf-8")).items():
                self.mapa[nome] = _dpapi("CryptUnprotectData", base64.b64decode(v)).decode()
        except FileNotFoundError:
            pass
        except (OSError, ValueError, AttributeError) as e:
            logging.warning("Chaves ilegíveis neste computador: %s", e)
        self._migrar()

    def _migrar(self):
        """Versões antigas guardavam a chave em texto puro."""
        for nome, arq in ANTIGAS.items():
            try:
                valor = arq.read_text("utf-8-sig").strip()
            except OSError:
                continue
            if valor and not self.ler(nome):
                self.guardar(nome, valor)
            if valor and self._no_disco(nome) == valor:
                arq.unlink()  # só depois de confirmar que a cópia cifrada abre

    def _no_disco(self, nome):
        try:
            v = json.loads(ARQ_CHAVES.read_text("utf-8"))[nome]
            return _dpapi("CryptUnprotectData", base64.b64decode(v)).decode()
        except (OSError, ValueError, KeyError):
            return None

    def ler(self, nome):
        with self.trava:
            return self.mapa.get(nome, "")

    def guardar(self, nome, valor):
        with self.trava:
            novo = {k: v for k, v in self.mapa.items() if k != nome}
            if valor:
                novo[nome] = valor
            _gravar(ARQ_CHAVES, json.dumps(
                {k: base64.b64encode(_dpapi("CryptProtectData", v.encode())).decode() for k, v in novo.items()}))
            self.mapa = novo


chaves = Chaves()
