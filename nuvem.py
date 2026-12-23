"""Reconhecimento na nuvem com o ElevenLabs Scribe. Só é usado com a opção "nuvem" ligada."""
import io
import json
import logging
import time
import urllib.error
import urllib.request
import uuid
import wave

import numpy as np

from base import chaves
from idiomas import ISO3


def transcrever(chave, audio, idioma, timeout=5):
    """audio: float32 mono 16 kHz. Devolve (idioma, texto)."""
    arq = io.BytesIO()
    with wave.open(arq, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(16000)
        w.writeframes((np.clip(audio, -1, 1) * 32767).astype(np.int16).tobytes())
    campos = {"model_id": "scribe_v3", "tag_audio_events": "false", "timestamps_granularity": "none"}
    if idioma != "auto":
        campos["language_code"] = idioma
    sep = uuid.uuid4().hex
    corpo = b"".join(f'--{sep}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
                     for k, v in campos.items())
    corpo += (f'--{sep}\r\nContent-Disposition: form-data; name="file"; filename="fala.wav"\r\n'
              "Content-Type: audio/wav\r\n\r\n").encode() + arq.getvalue() + f"\r\n--{sep}--\r\n".encode()
    req = urllib.request.Request("https://api.elevenlabs.io/v1/speech-to-text", corpo,
                                 {"xi-api-key": chave, "Content-Type": f"multipart/form-data; boundary={sep}"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        d = json.load(r)
    cod = d.get("language_code") or idioma
    return ISO3.get(cod, cod), " ".join((d.get("text") or "").split())


class Nuvem:
    """Devolve None quando é para usar o Whisper local."""

    def __init__(self, cfg):
        self.cfg, self.falhas, self.pausa_ate = cfg, 0, 0.0
        self.problema = None

    def ligada(self):
        return bool(self.cfg["nuvem"] and chaves.ler("elevenlabs"))

    def religar(self):
        self.falhas, self.pausa_ate, self.problema = 0, 0.0, None

    def ouvir(self, audio, idioma):
        chave = chaves.ler("elevenlabs")
        if not self.ligada() or time.monotonic() < self.pausa_ate:
            return None
        try:
            saida = transcrever(chave, audio, idioma)
            self.falhas, self.problema = 0, None
            return saida
        except Exception as e:
            self.falhas += 1
            logging.warning("ElevenLabs falhou: %s", e)
            grave = self._grave(e)
            if grave or self.falhas >= 3:
                self.problema = grave or "falha"
                self.pausa_ate, self.falhas = time.monotonic() + 60, 0
            return None

    @staticmethod
    def _grave(e):
        if not isinstance(e, urllib.error.HTTPError):
            return None
        try:
            corpo = e.read(2000).decode("utf-8", "replace")
        except OSError:
            corpo = ""
        if e.code == 402 or "quota" in corpo or "credit" in corpo:
            return "saldo"
        return "errada" if e.code in (401, 403) or "invalid_api_key" in corpo else None
