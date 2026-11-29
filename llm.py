"""Única porta para o modelo (Ollama local por HTTP). As respostas ficam em cache no disco, por modelo + prompts,
para que uma execução repetida não volte a chamar o modelo (e dê exatamente o mesmo resultado)."""
import hashlib
import json
import os
import urllib.request
import config as C

_cache = None


def _carregar_cache():
    global _cache
    if _cache is None:
        try:
            with open(C.LLM_CACHE, encoding="utf-8") as fh:
                _cache = json.load(fh)
        except (FileNotFoundError, json.JSONDecodeError):
            _cache = {}
    return _cache


def perguntar(sistema, utilizador):
    """Texto da resposta do modelo (pedido em JSON, temperatura 0)."""
    cache = _carregar_cache()
    chave = hashlib.sha256(f"{C.LLM_MODELO}\n{sistema}\n{utilizador}".encode("utf-8")).hexdigest()
    if chave not in cache:
        corpo = {"model": C.LLM_MODELO, "stream": False, "format": "json", "options": {"temperature": 0},
                 "messages": [{"role": "system", "content": sistema}, {"role": "user", "content": utilizador}]}
        pedido = urllib.request.Request(C.LLM_URL + "/api/chat", data=json.dumps(corpo).encode("utf-8"),
                                        headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(pedido, timeout=120) as r:
            cache[chave] = json.load(r)["message"]["content"]
        os.makedirs(os.path.dirname(C.LLM_CACHE), exist_ok=True)
        with open(C.LLM_CACHE, "w", encoding="utf-8") as fh:
            json.dump(cache, fh, ensure_ascii=False)
    return cache[chave]
