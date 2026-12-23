"""Captura o áudio de UM processo (e filhos) via WASAPI Process Loopback.

Requer Windows 10 2004 ou mais novo. Entrega float32 mono em 16 kHz.
"""
import ctypes
import logging
import threading
import time
from ctypes import POINTER, Structure, byref, c_int, c_longlong, c_ubyte, c_uint32, c_uint64, c_ushort, c_void_p
from ctypes.wintypes import DWORD, HANDLE, LPCWSTR

import comtypes
import numpy as np
import psutil
from comtypes import COMMETHOD, GUID, HRESULT, COMObject, IUnknown

TAXA = 16000


class WAVEFORMATEX(Structure):
    _pack_ = 1
    _fields_ = [
        ("wFormatTag", c_ushort), ("nChannels", c_ushort), ("nSamplesPerSec", DWORD),
        ("nAvgBytesPerSec", DWORD), ("nBlockAlign", c_ushort), ("wBitsPerSample", c_ushort),
        ("cbSize", c_ushort),
    ]


class ActivationParams(Structure):
    _fields_ = [("tipo", c_int), ("pid", DWORD), ("modo", c_int)]


class PropVariantBlob(Structure):
    _fields_ = [("vt", c_ushort), ("r1", c_ushort), ("r2", c_ushort), ("r3", c_ushort),
                ("cbSize", c_uint32), ("pBlobData", c_void_p)]


class IAgileObject(IUnknown):
    _iid_ = GUID("{94EA2B94-E9CC-49E0-C0FF-EE64CA8F5B90}")
    _methods_ = []


class IAsyncOperation(IUnknown):
    _iid_ = GUID("{72A22D78-CDE4-431D-B8CC-843A71199B6D}")
    _methods_ = [
        COMMETHOD([], HRESULT, "GetActivateResult",
                  (["in"], POINTER(c_int), "hr"), (["in"], POINTER(POINTER(IUnknown)), "obj")),
    ]


class ICompletionHandler(IUnknown):
    _iid_ = GUID("{41D949AB-9862-444A-80F6-C261334DA5EB}")
    _methods_ = [COMMETHOD([], HRESULT, "ActivateCompleted", (["in"], POINTER(IAsyncOperation), "op"))]


class IAudioClient(IUnknown):
    _iid_ = GUID("{1CB9AD4C-DBFA-4C32-B178-C2F568A703B2}")
    _methods_ = [
        COMMETHOD([], HRESULT, "Initialize", (["in"], c_int, "modo"), (["in"], DWORD, "flags"),
                  (["in"], c_longlong, "duracao"), (["in"], c_longlong, "periodo"),
                  (["in"], POINTER(WAVEFORMATEX), "fmt"), (["in"], c_void_p, "sessao")),
        COMMETHOD([], HRESULT, "GetBufferSize", (["in"], POINTER(c_uint32), "n")),
        COMMETHOD([], HRESULT, "GetStreamLatency", (["in"], POINTER(c_longlong), "n")),
        COMMETHOD([], HRESULT, "GetCurrentPadding", (["in"], POINTER(c_uint32), "n")),
        COMMETHOD([], HRESULT, "IsFormatSupported", (["in"], c_int, "m"), (["in"], c_void_p, "f"),
                  (["in"], c_void_p, "c")),
        COMMETHOD([], HRESULT, "GetMixFormat", (["in"], c_void_p, "f")),
        COMMETHOD([], HRESULT, "GetDevicePeriod", (["in"], c_void_p, "a"), (["in"], c_void_p, "b")),
        COMMETHOD([], HRESULT, "Start"),
        COMMETHOD([], HRESULT, "Stop"),
        COMMETHOD([], HRESULT, "Reset"),
        COMMETHOD([], HRESULT, "SetEventHandle", (["in"], HANDLE, "h")),
        COMMETHOD([], HRESULT, "GetService", (["in"], POINTER(GUID), "iid"), (["in"], c_void_p, "obj")),
    ]


class IAudioCaptureClient(IUnknown):
    _iid_ = GUID("{C8ADBD64-E71E-48A0-A4DE-185C395CD317}")
    _methods_ = [
        COMMETHOD([], HRESULT, "GetBuffer", (["in"], POINTER(POINTER(c_ubyte)), "dados"),
                  (["in"], POINTER(c_uint32), "frames"), (["in"], POINTER(DWORD), "flags"),
                  (["in"], POINTER(c_uint64), "pos"), (["in"], POINTER(c_uint64), "qpc")),
        COMMETHOD([], HRESULT, "ReleaseBuffer", (["in"], c_uint32, "frames")),
        COMMETHOD([], HRESULT, "GetNextPacketSize", (["in"], POINTER(c_uint32), "frames")),
    ]


class _Handler(COMObject):
    # IAgileObject é obrigatório: a chamada volta em outra thread.
    _com_interfaces_ = [ICompletionHandler, IAgileObject]

    def __init__(self):
        super().__init__()
        self.pronto = threading.Event()

    def ActivateCompleted(self, op):
        self.pronto.set()
        return 0


def _abrir_cliente(pid):
    params = ActivationParams(1, pid, 0)  # PROCESS_LOOPBACK, incluir árvore do processo
    prop = PropVariantBlob(vt=65, cbSize=ctypes.sizeof(params), pBlobData=ctypes.addressof(params))
    ativar = ctypes.WinDLL("Mmdevapi.dll").ActivateAudioInterfaceAsync
    ativar.argtypes = [LPCWSTR, POINTER(GUID), c_void_p, POINTER(ICompletionHandler),
                       POINTER(POINTER(IAsyncOperation))]
    ativar.restype = HRESULT

    handler = _Handler()
    op = POINTER(IAsyncOperation)()
    ativar("VAD\\Process_Loopback", byref(IAudioClient._iid_), byref(prop),
           handler.QueryInterface(ICompletionHandler), byref(op))
    if not handler.pronto.wait(5):
        raise TimeoutError("O Windows não respondeu ao pedido de captura")

    hr, obj = c_int(), POINTER(IUnknown)()
    op.GetActivateResult(byref(hr), byref(obj))
    if hr.value < 0:
        raise OSError(f"Falha ao ativar a captura: 0x{hr.value & 0xFFFFFFFF:08X}")
    cliente = obj.QueryInterface(IAudioClient)

    fmt = WAVEFORMATEX(1, 1, TAXA, TAXA * 2, 2, 16, 0)
    # LOOPBACK | AUTOCONVERTPCM | SRC_DEFAULT_QUALITY, buffer de 200 ms
    cliente.Initialize(0, 0x00020000 | 0x80000000 | 0x08000000, 2_000_000, 0, byref(fmt), None)
    captura = POINTER(IAudioCaptureClient)()
    cliente.GetService(byref(IAudioCaptureClient._iid_), byref(captura))
    return cliente, captura


def achar_pid(nome):
    for p in psutil.process_iter(["name"]):
        if (p.info["name"] or "").lower() == nome.lower():
            return p.pid
    return None


class Captura(threading.Thread):
    """Espera o processo abrir, captura e reconecta se ele fechar."""

    def __init__(self, processo, ao_receber, ao_status):
        super().__init__(daemon=True)
        self.processo, self.ao_receber, self.ao_status = processo, ao_receber, ao_status
        self.parar, self.dito = threading.Event(), None

    def _status(self, estado):
        if estado != self.dito:  # só o que mudou: a espera pelo jogo pode durar horas
            self.dito = estado
            logging.info("Captura: %s", estado)
            self.ao_status(estado)

    def run(self):
        comtypes.CoInitializeEx(0)  # MTA
        while not self.parar.is_set():
            pid = achar_pid(self.processo)
            if pid is None:
                self._status("aguardando")
                self.parar.wait(3)
                continue
            try:
                self._capturar(pid)
            except Exception as e:
                logging.warning("Captura: %s", e)
                self._status("erro")
                self.parar.wait(3)

    def _capturar(self, pid):
        cliente, captura = _abrir_cliente(pid)
        cliente.Start()
        self._status("ouvindo")
        dados, n = POINTER(c_ubyte)(), c_uint32()
        frames, flags, pos, qpc = c_uint32(), DWORD(), c_uint64(), c_uint64()
        ultimo = checagem = time.monotonic()
        try:
            while not self.parar.is_set():
                blocos = []
                captura.GetNextPacketSize(byref(n))
                while n.value:
                    captura.GetBuffer(byref(dados), byref(frames), byref(flags), byref(pos), byref(qpc))
                    if flags.value & 2:  # SILENT
                        bloco = np.zeros(frames.value, np.float32)
                    else:
                        bruto = ctypes.string_at(dados, frames.value * 2)
                        bloco = np.frombuffer(bruto, np.int16).astype(np.float32) / 32768
                    captura.ReleaseBuffer(frames.value)
                    blocos.append(bloco)
                    captura.GetNextPacketSize(byref(n))
                agora = time.monotonic()
                if blocos:
                    self.ao_receber(np.concatenate(blocos))
                    ultimo = agora
                elif agora - ultimo > 0.2:
                    # Sem pacotes = silêncio; sem isso a última frase nunca terminaria.
                    self.ao_receber(np.zeros(int((agora - ultimo) * TAXA), np.float32))
                    ultimo = agora
                if agora - checagem > 2:
                    checagem = agora
                    if not psutil.pid_exists(pid):
                        return
                time.sleep(0.02)
        finally:
            cliente.Stop()
