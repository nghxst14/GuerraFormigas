"""Ciclo principal: corre os turnos até uma colónia se extinguir, mede o resultado e (opcionalmente) grava o registo.

Registo (JSON Lines, uma linha por turno; os genes só aparecem quando uma formiga nasce ou muda):
  1.ª linha  {"inicio": {"mapa", "ciclo", "semente", "ninhos"}}
  turno      {"t", "f": [[id, x, y, estado, energia|carga, achado?]...], "c": {col: [stock, sucessos, falhas]},
              "fontes": [[id, x, y, qtd]...] (só quando mudam), "ev": {col: [eventos]} (fim de ciclo e turno 0),
              "disp": fontes disputadas no ciclo, "g": {col: genes médios} (fim de ciclo)}
  última     {"fim": {...}}
"""
import json
import os
import random
import config as C
from colonia import Colonia
from mundo import Mundo


class Registo:
    """Grava a simulação em logs/ à medida que corre (não guarda tudo em memória)."""

    def __init__(self, pasta="logs"):
        os.makedirs(pasta, exist_ok=True)
        self.turnos = open(os.path.join(pasta, "simulacao.jsonl"), "w", encoding="utf-8")
        self.pasta = pasta

    def linha(self, dados):
        self.turnos.write(json.dumps(dados, ensure_ascii=False, separators=(",", ":")) + "\n")

    def fechar(self, mensagens):
        self.turnos.close()
        with open(os.path.join(self.pasta, "mensagens.jsonl"), "w", encoding="utf-8") as fh:
            fh.writelines(json.dumps(m, ensure_ascii=False, separators=(",", ":")) + "\n" for m in mensagens)


def _formiga(f):
    x, y = f.pos
    if f.papel == "exploradora":
        return [f.id, x, y, f.estado, round(f.energia, 1), 1 if f.achado else 0]
    return [f.id, x, y, f.estado, f.carga]


def _genes_medios(col):
    expl, trab = col.exploradoras, col.trabalhadoras
    g = {k: round(sum(e.genes[k] for e in expl) / len(expl), 2) for k in C.GENES_EXPLORADORA} if expl else None
    return {**(g or {}), "vel_trabalhadoras": round(sum(w.genes["velocidade"] for w in trab) / len(trab), 2)}


def simular(semente=C.SEMENTE, registo=None):
    """Corre uma simulação completa e devolve um resumo com as medidas usadas na avaliação."""
    rng = random.Random(semente)
    mundo = Mundo(rng)
    mensagens = []
    colonias = [Colonia(nome, mundo, rng, mensagens) for nome in C.NINHOS]
    medidas = {"disputadas": [], "genes": [], "formigas_turno": 0}

    if registo:
        registo.linha({"inicio": {"mapa": [C.LARGURA, C.ALTURA], "ciclo": C.CICLO, "semente": semente,
                                  "ninhos": {n: list(p) for n, p in C.NINHOS.items()}}})
        nascimentos = {c.nome: [{"e": "nasce", "id": f.id, "causa": "inicio", "mae": None, "genes": f.genes, "custo": 0}
                                for f in c.formigas] for c in colonias}
        _gravar_turno(registo, 0, mundo, colonias, ev=nascimentos)

    ordem = list(colonias)
    t = 0
    while t < C.MAX_TURNOS and not any(c.extinta for c in colonias):
        t += 1
        mundo.turno = t
        rng.shuffle(ordem)                       # ninguém tem vantagem por jogar primeiro
        for c in ordem:
            c.turno(t)
        fim_ciclo = t % C.CICLO == 0
        if fim_ciclo:
            medidas["disputadas"].append(mundo.fechar_ciclo())
            medidas["genes"].append({c.nome: _genes_medios(c) for c in colonias})
        medidas["formigas_turno"] += sum(len(c.formigas) for c in colonias)
        if registo:
            _gravar_turno(registo, t, mundo, colonias,
                          ev={c.nome: c.eventos for c in colonias if c.eventos} if fim_ciclo else None,
                          disp=medidas["disputadas"][-1] if fim_ciclo else None,
                          genes=medidas["genes"][-1] if fim_ciclo else None)

    vivas = [c.nome for c in colonias if not c.extinta]
    resultado = (f"vence a colónia {vivas[0]}" if len(vivas) == 1 else
                 "extinguiram-se ambas" if not vivas else f"limite de {C.MAX_TURNOS} turnos sem vencedor")
    fim = {"turno": t, "resultado": resultado, "vencedora": vivas[0] if len(vivas) == 1 else None,
           "colonias": {c.nome: {"sucessos": c.sucessos, "falhas": c.falhas, "stock": round(c.stock, 1),
                                 "exploradoras": len(c.exploradoras), "trabalhadoras": len(c.trabalhadoras),
                                 **c.metricas} for c in colonias}}
    if registo:
        registo.linha({"fim": fim})
        registo.fechar(mensagens)
    return {**fim, **medidas, "recolhido": dict(mundo.recolhido), "mensagens": len(mensagens)}


def _gravar_turno(registo, t, mundo, colonias, ev=None, disp=None, genes=None):
    linha = {"t": t, "f": [_formiga(f) for c in colonias for f in c.formigas],
             "c": {c.nome: [round(c.stock, 1), c.sucessos, c.falhas] for c in colonias}}
    if mundo.mudou:
        linha["fontes"] = [[int(f.id[6:]), *f.pos, f.qtd] for f in mundo.fontes.values()]
        mundo.mudou = False
    if ev:
        linha["ev"] = ev
    if disp is not None:
        linha["disp"], linha["g"] = disp, genes
    registo.linha(linha)
