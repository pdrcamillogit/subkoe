"""Confere uma chave e lê o saldo, sem gastar crédito."""
import json
import re
import urllib.error
import urllib.request

SITES = {"elevenlabs": "https://elevenlabs.io/app/developers/api-keys",
         "openrouter": "https://openrouter.ai/settings/keys"}
FORMATO = {"elevenlabs": re.compile(r"sk_[A-Za-z0-9]{20,}"), "openrouter": re.compile(r"sk-or-[A-Za-z0-9-]{20,}")}


def limpar(texto):
    """Quem copia do site às vezes leva aspas, espaços ou o nome junto."""
    for nome, r in FORMATO.items():
        achou = r.search(texto)
        if achou:
            return nome, achou.group()
    return None, texto.strip()


def _pedir(url, cab, corpo=None):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, corpo, cab), timeout=10) as r:
            return r.status, json.load(r)
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read() or b"{}")
        except ValueError:
            return e.code, {}


def _status_eleven(d):
    d = d.get("detail") if isinstance(d, dict) else None
    return d.get("status") if isinstance(d, dict) else None


def conferir(nome, chave):
    """Devolve 'ok', 'errada', 'permissao', 'sem_saldo' ou 'sem_rede'."""
    try:
        if nome == "openrouter":
            cod, d = _pedir("https://openrouter.ai/api/v1/key", {"Authorization": f"Bearer {chave}"})
            if cod == 200:
                resta = (d.get("data") or {}).get("limit_remaining")
                return "sem_saldo" if resta is not None and resta <= 0 else "ok"
            return "errada" if cod in (401, 403) else "sem_rede"
        # Um pedido sem áudio: a ElevenLabs confere a chave e a permissão antes de reclamar do arquivo.
        corpo = b'--x\r\nContent-Disposition: form-data; name="model_id"\r\n\r\nscribe_v3\r\n--x--\r\n'
        cod, d = _pedir("https://api.elevenlabs.io/v1/speech-to-text",
                        {"xi-api-key": chave, "Content-Type": "multipart/form-data; boundary=x"}, corpo)
        st = _status_eleven(d)
        if st == "missing_permissions":
            return "permissao"
        if st == "invalid_parameters":
            return "ok"
        return "errada" if st == "invalid_api_key" or cod in (401, 403) else "sem_rede"
    except (OSError, ValueError):
        return "sem_rede"


def saldo(nome, chave):
    """(valor, unidade) ou None quando a chave não deixa ver."""
    try:
        if nome == "openrouter":
            cod, d = _pedir("https://openrouter.ai/api/v1/key", {"Authorization": f"Bearer {chave}"})
            resta = (d.get("data") or {}).get("limit_remaining") if cod == 200 else None
            if resta is None:
                cod, d = _pedir("https://openrouter.ai/api/v1/credits", {"Authorization": f"Bearer {chave}"})
                d = d.get("data") or {}
                if cod != 200 or "total_credits" not in d:
                    return None
                resta = d["total_credits"] - d.get("total_usage", 0)
            return max(0.0, float(resta)), "US$"
        cod, d = _pedir("https://api.elevenlabs.io/v1/user/subscription", {"xi-api-key": chave})
        if cod != 200:
            return None
        return max(0, d["character_limit"] - d["character_count"]), "cr"
    except (OSError, ValueError, KeyError, TypeError):
        return None
