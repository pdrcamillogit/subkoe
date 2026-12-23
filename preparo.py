"""Baixa o que falta para reconhecer voz neste PC, com progresso, retomada e conferência."""
import ctypes
import hashlib
import logging
import os
import shutil
import sys
import threading
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

from base import DADOS

MODELOS, NVIDIA = DADOS / "modelos", DADOS / "nvidia"

# Versões fixas, com o SHA-256 do arquivo grande: ninguém troca o arquivo sem o programa perceber.
CATALOGO = {
    "large-v3-turbo": ("mobiuslabsgmbh/faster-whisper-large-v3-turbo", "0a363e9161cbc7ed1431c9597a8ceaf0c4f78fcf", (
        ("config.json", 2263, None), ("preprocessor_config.json", 340, None), ("tokenizer.json", 2710337, None),
        ("vocabulary.json", 1068114, None),
        ("model.bin", 1617884929, "e76620f83d5f5b69efd3d87e3dc180c1bd21df9fbebacfd4335e5e1efcc018da"))),
    "small": ("Systran/faster-whisper-small", "536b0662742c02347bc0e980a01041f333bce120", (
        ("config.json", 2370, None), ("tokenizer.json", 2203239, None), ("vocabulary.txt", 459861, None),
        ("model.bin", 483546902, "3e305921506d8872816023e4c273e75d2419fb89b24da97b4fe7bce14170d671"))),
}
_PYPI = "https://files.pythonhosted.org/packages/"
PACOTES = (  # bibliotecas da NVIDIA, baixadas de quem as publica
    ("cublas", _PYPI + "20/e2/fc9a0e985249d873150276d5afb02e39a66817fedbf1a385724393e505ed/"
     "nvidia_cublas_cu12-12.9.2.10-py3-none-win_amd64.whl", 553162896,
     "623f43027d40d44ceadf0043f002bd25cf353e8f13ce90b9a87057019f560661"),
    ("cudnn", _PYPI + "3e/fe/ed733d2337cdde5af83f6520778c90d5fe6bd5e5cbca16e368e8392ae5f8/"
     "nvidia_cudnn_cu12-9.29.0.40-py3-none-win_amd64.whl", 698319054,
     "69e3b98a4307d9981cdb9503e252a9c7d1d760ded838b5728db98b714ba97088"),
)


class Cancelado(Exception):
    pass


def tem_nvidia():
    """Placa NVIDIA com pelo menos 4 GB; com menos, o jogo e o modelo não cabem juntos."""
    try:
        cuda = ctypes.WinDLL("nvcuda.dll")
        n, total, disp = ctypes.c_int(), ctypes.c_size_t(), ctypes.c_int()
        if cuda.cuInit(0) or cuda.cuDeviceGetCount(ctypes.byref(n)) or n.value < 1:
            return False
        if cuda.cuDeviceGet(ctypes.byref(disp), 0) or cuda.cuDeviceTotalMem_v2(ctypes.byref(total), disp):
            return False
        return total.value >= 3.8 * 2 ** 30
    except (OSError, AttributeError):
        return False


def pastas_dll():
    do_pip = list((Path(sys.prefix) / "Lib/site-packages/nvidia").glob("*/bin"))
    return do_pip or [p for nome, *_ in PACOTES if (p := NVIDIA / nome).joinpath(".completo").exists()]


def usar_dll():
    """O CTranslate2 procura as DLLs da NVIDIA no PATH."""
    for d in pastas_dll():
        if str(d) not in os.environ["PATH"]:
            os.environ["PATH"] = f"{d}{os.pathsep}{os.environ['PATH']}"


def achar_modelo(nome):
    """Pasta do modelo já baixado, ou None."""
    repo, versao, arquivos = CATALOGO[nome]
    antiga = MODELOS / f"models--{repo.replace('/', '--')}" / "snapshots" / versao
    for pasta in (MODELOS / nome, antiga):
        try:
            if all((pasta / a).stat().st_size == tam for a, tam, _ in arquivos):
                return pasta
        except OSError:
            continue
    return None


def falta(nome):
    """Lista de downloads pendentes: (destino, url, tamanho, sha256, extrair?)."""
    lista = []
    if not achar_modelo(nome):
        repo, versao, arquivos = CATALOGO[nome]
        for a, tam, sha in arquivos:
            arq = MODELOS / nome / a
            if not (arq.exists() and arq.stat().st_size == tam):
                lista.append((arq, f"https://huggingface.co/{repo}/resolve/{versao}/{a}", tam, sha, False))
    if nome == "large-v3-turbo" and not (Path(sys.prefix) / "Lib/site-packages/nvidia").exists():
        for pac, url, tam, sha in PACOTES:
            if not (NVIDIA / pac / ".completo").exists():
                lista.append((NVIDIA / f"{pac}.whl", url, tam, sha, True))
    return lista


def tamanho(nome):
    return sum(x[2] for x in falta(nome))


class Preparo(threading.Thread):
    """ao_andar(feito, total); ao_fim(erro) com erro None, 'cancelado', 'rede', 'disco' ou 'arquivo'."""

    def __init__(self, nome, ao_andar, ao_fim):
        super().__init__(daemon=True)
        self.nome, self.ao_andar, self.ao_fim = nome, ao_andar, ao_fim
        self.parar = threading.Event()

    def run(self):
        try:
            lista = falta(self.nome)
            self.total, self.feito = sum(x[2] for x in lista), 0
            # O pacote da NVIDIA ocupa o download e a cópia aberta ao mesmo tempo.
            folga = max([int(x[2] * 1.8) for x in lista if x[4]], default=0) + 200 * 2 ** 20
            if lista and shutil.disk_usage(DADOS).free < self.total + folga:
                return self.ao_fim("disco")
            for item in lista:
                self._um(*item)
            self.ao_fim(None)
        except Cancelado:
            self.ao_fim("cancelado")
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            logging.warning("Download: %s", e)
            self.ao_fim("rede")
        except ValueError as e:
            logging.warning("Download: %s", e)
            self.ao_fim("arquivo")
        except OSError as e:
            logging.warning("Download: %s", e)
            self.ao_fim("disco")
        except Exception:
            logging.exception("Download")
            self.ao_fim("rede")

    def _um(self, arq, url, tam, sha, extrair):
        arq.parent.mkdir(parents=True, exist_ok=True)
        parte = arq.with_name(arq.name + ".parte")
        antes = self.feito
        for tentativa in range(4):
            tem = parte.stat().st_size if parte.exists() else 0
            if tem > tam:
                parte.unlink()
                tem = 0
            self.feito = antes + tem
            if tem == tam:
                break
            try:
                self._baixar(parte, url, tem)
            except (urllib.error.URLError, TimeoutError, ConnectionError):
                if tentativa == 3:
                    raise
                if self.parar.wait(2 * (tentativa + 1)):
                    raise Cancelado
        if parte.stat().st_size != tam or (sha and self._sha(parte) != sha):
            parte.unlink()
            raise ValueError(f"{arq.name} chegou diferente do esperado")
        os.replace(parte, arq)
        if extrair:
            self._extrair(arq)
        self.feito = antes + tam
        self.ao_andar(self.feito, self.total)

    def _baixar(self, parte, url, tem):
        cab = {"User-Agent": "legenda", **({"Range": f"bytes={tem}-"} if tem else {})}
        with urllib.request.urlopen(urllib.request.Request(url, headers=cab), timeout=20) as r:
            if tem and r.status != 206:  # o servidor não aceitou retomar
                self.feito, tem = self.feito - tem, 0
            with open(parte, "ab" if tem else "wb") as f:
                while bloco := r.read(1 << 18):
                    if self.parar.is_set():
                        raise Cancelado
                    f.write(bloco)
                    self.feito += len(bloco)
                    self.ao_andar(self.feito, self.total)

    def _sha(self, arq):
        h = hashlib.sha256()
        with open(arq, "rb") as f:
            while bloco := f.read(1 << 22):
                if self.parar.is_set():
                    raise Cancelado
                h.update(bloco)
        return h.hexdigest()

    @staticmethod
    def _extrair(whl):
        pasta = whl.with_suffix("")
        pasta.mkdir(exist_ok=True)
        with zipfile.ZipFile(whl) as z:
            for m in z.infolist():
                nome = Path(m.filename).name  # só o nome: nada sai desta pasta
                if "/bin/" in m.filename and nome.lower().endswith(".dll"):
                    with z.open(m) as de, open(pasta / nome, "wb") as para:
                        shutil.copyfileobj(de, para, 1 << 20)
        (pasta / ".completo").write_text("")
        whl.unlink()
