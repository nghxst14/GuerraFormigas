"""Avalia uma configuração em várias sementes contra os objetivos do projeto (foi assim que os parâmetros foram
escolhidos). Uso: py experimentos.py   — resultados em logs/experimentos.json

Critérios por execução:
  1. há vencedora e não houve extinção precoce (fim >= 1500 turnos)
  2. duração própria para demonstração (3000 a 10000 turnos)
  3. todo o mapa explorado (cada quadrante dá >= 15% da comida recolhida)
  4. a competição cresce (mais fontes disputadas na 2.ª metade do que na 1.ª)
  5. evolução sem corrida descontrolada (visão média nunca acima de 5)
  6. cerca de metade das saídas sem comida (35% a 55%)
"""
import importlib
import json
import os
from multiprocessing import Pool

SEMENTES = range(1, 17)
CANDIDATAS = {"final": {}}      # nome -> alterações ao config.py (vazio = o config.py tal como está)


def correr(tarefa):
    nome, alteracoes, semente = tarefa
    import config
    importlib.reload(config)                 # os processos são reutilizados: começar sempre do ficheiro
    for chave, valor in alteracoes.items():
        setattr(config, chave, valor)
    import simulacao
    r = simulacao.simular(semente)
    disp = r["disputadas"]
    metade = len(disp) // 2
    sucessos = sum(c["sucessos"] for c in r["colonias"].values())
    saidas = sucessos + sum(c["falhas"] for c in r["colonias"].values())
    visao = [g["visao"] for ciclo in r["genes"] for g in ciclo.values() if "visao" in g]
    medidas = {
        "semente": semente, "fim": r["turno"], "vencedora": r["vencedora"],
        "falhas": 1 - sucessos / saidas if saidas else 1,
        "quadrante_min": min(r["recolhido"].values()) / (sum(r["recolhido"].values()) or 1),
        "contacto_cresce": sum(disp[metade:]) > sum(disp[:metade]),
        "visao_max": max(visao, default=1),
        "log_formigas_turno": r["formigas_turno"],
    }
    medidas["cumpre"] = all([
        r["vencedora"] is not None and r["turno"] >= 1500,
        3000 <= r["turno"] <= 10000,
        medidas["quadrante_min"] >= 0.15,
        medidas["contacto_cresce"],
        medidas["visao_max"] <= 5,
        0.35 <= medidas["falhas"] <= 0.55,
    ])
    return nome, medidas


def resumir(execucoes):
    n = len(execucoes)
    fins = sorted(e["fim"] for e in execucoes)
    vencedoras = [e["vencedora"] for e in execucoes]
    return {
        "cumprem_tudo": sum(e["cumpre"] for e in execucoes), "execucoes": n,
        "precoces": sum(e["fim"] < 1500 for e in execucoes),
        "com_vencedora": sum(v is not None for v in vencedoras),
        "vitorias_A_B": [vencedoras.count("A"), vencedoras.count("B")],
        "fim_mediana": fins[n // 2], "fim_min_max": [fins[0], fins[-1]],
        "dentro_da_duracao": sum(3000 <= f <= 10000 for f in fins),
        "falhas_media": round(sum(e["falhas"] for e in execucoes) / n, 2),
        "quadrante_min_media": round(sum(e["quadrante_min"] for e in execucoes) / n, 2),
        "contacto_cresce": sum(e["contacto_cresce"] for e in execucoes),
        "visao_max_media": round(sum(e["visao_max"] for e in execucoes) / n, 2),
        "visao_acima_de_5": sum(e["visao_max"] > 5 for e in execucoes),
    }


if __name__ == "__main__":
    tarefas = [(nome, alt, s) for nome, alt in CANDIDATAS.items() for s in SEMENTES]
    with Pool(max(1, (os.cpu_count() or 2) - 1)) as pool:
        resultados = pool.map(correr, tarefas)
    saida = {}
    for nome in CANDIDATAS:
        execucoes = [m for n, m in resultados if n == nome]
        saida[nome] = {"resumo": resumir(execucoes), "execucoes": execucoes}
        print(nome, json.dumps(saida[nome]["resumo"], ensure_ascii=False))
    os.makedirs("logs", exist_ok=True)
    with open("logs/experimentos.json", "w", encoding="utf-8") as fh:
        json.dump(saida, fh, ensure_ascii=False, indent=1)
