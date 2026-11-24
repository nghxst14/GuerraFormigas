"""Única porta de saída para o modelo. Trocar de Ollama para uma API é mexer só neste ficheiro.
Sem chaves no código: URL e modelo vêm de variáveis de ambiente (ver config.py).
As respostas ficam em cache no disco, indexadas por modelo + prompt."""
import hashlib
import json
import os
import urllib.request
import config


def _chave(sistema, utilizador):
    return hashlib.sha256(f"{config.LLM_MODELO}\n{sistema}\n{utilizador}".encode("utf-8")).hexdigest()


def _ler_cache():
    try:
        with open(config.LLM_CACHE, encoding="utf-8") as fh:
            return json.load(fh)
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def _chamar_ollama(sistema, utilizador):
    corpo = {"model": config.LLM_MODELO, "stream": False, "format": "json",
             "options": {"temperature": 0},
             "messages": [{"role": "system", "content": sistema},
                          {"role": "user", "content": utilizador}]}
    pedido = urllib.request.Request(config.LLM_URL + "/api/chat", data=json.dumps(corpo).encode("utf-8"),
                                    headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(pedido, timeout=120) as r:
        return json.load(r)["message"]["content"]


def perguntar(sistema, utilizador):
    """Devolve o texto da resposta do modelo (esperado: JSON). Usa a cache quando já existe."""
    cache = _ler_cache()
    k = _chave(sistema, utilizador)
    if k not in cache:
        cache[k] = _chamar_ollama(sistema, utilizador)
        os.makedirs(os.path.dirname(config.LLM_CACHE), exist_ok=True)
        with open(config.LLM_CACHE, "w", encoding="utf-8") as fh:
            json.dump(cache, fh, ensure_ascii=False)
    return cache[k]
