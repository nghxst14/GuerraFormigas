"""Teste de regressão: com as mesmas sementes, a simulação tem de produzir exatamente o mesmo resultado que a
referência (turno final, vencedora e TODAS as mensagens entre agentes, comparadas por hash).

A referência (referencia_v1.json) foi gerada com a versão 1 do projeto (tag v1-final), por isso este teste prova
que a reescrita mantém o comportamento. Uso: py verificar.py
"""
import contextlib
import hashlib
import io
import json
import os
import tempfile
from multiprocessing import Pool


def impressao_digital(semente):
    from simulacao import Registo, simular
    pasta = tempfile.mkdtemp()
    with contextlib.redirect_stdout(io.StringIO()):
        r = simular(semente, Registo(pasta))
    with open(os.path.join(pasta, "mensagens.jsonl"), encoding="utf-8") as fh:
        mensagens = [json.loads(linha) for linha in fh]
    h = hashlib.sha256(json.dumps(mensagens, ensure_ascii=False, sort_keys=True).encode()).hexdigest()
    return str(semente), {"turno": r["turno"], "vencedora": [r["vencedora"]] if r["vencedora"] else [],
                          "mensagens": len(mensagens), "hash_mensagens": h}


if __name__ == "__main__":
    with open("referencia_v1.json", encoding="utf-8") as fh:
        referencia = json.load(fh)
    with Pool(max(1, (os.cpu_count() or 2) - 1)) as pool:
        atual = dict(pool.map(impressao_digital, [int(s) for s in referencia]))
    falhas = [s for s in referencia if atual[s] != referencia[s]]
    for s in referencia:
        a = atual[s]
        print(f"semente {s:>2}: turno {a['turno']:>5}, vence {a['vencedora']}, {a['mensagens']} mensagens"
              f" -> {'IGUAL' if s not in falhas else 'DIFERENTE'}")
    print(f"\n{len(referencia) - len(falhas)}/{len(referencia)} sementes idênticas à referência")
    raise SystemExit(1 if falhas else 0)
