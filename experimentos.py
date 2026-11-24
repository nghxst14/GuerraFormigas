"""Avaliação de configurações: corre várias sementes por configuração e mede-as contra os objetivos do projeto.
Serve para escolher os parâmetros com dados (e para os justificar na defesa).

Uso:  py experimentos.py            (corre as configurações definidas em CANDIDATAS)
Resultados: impressos e guardados em logs/experimentos.json

Objetivos (critérios) medidos por execução:
  1. fim com vencedora e sem extinção precoce (fim >= TURNO_PRECOCE)
  2. duração adequada a uma demonstração (DURACAO_MIN..DURACAO_MAX turnos)
  3. todo o mapa explorado (cada quadrante dá >= QUADRANTE_MIN da comida recolhida)
  4. início sem contacto e competição a crescer (fontes disputadas: 1os 10 ciclos baixos; 2.a metade > 1.a)
  5. evolução visível sem corrida descontrolada (genes mudam; visão média <= VISAO_MAX)
  6. ~metade das saídas sem sucesso (META_FALHAS_MIN..META_FALHAS_MAX), a meta original do enunciado
  7. justiça: A e B vencem um número de vezes parecido (medido no conjunto)
"""
import contextlib
import io
import json
import multiprocessing as mp
import os
import sys
import tempfile

TURNO_PRECOCE = 1500
DURACAO_MIN, DURACAO_MAX = 3000, 10000
QUADRANTE_MIN = 0.15
VISAO_MAX = 5.0
META_FALHAS_MIN, META_FALHAS_MAX = 0.35, 0.55
SEMENTES = list(range(1, 17))

# Cada candidata: nome -> alterações ao config.py (o resto fica como está)
# Rondas 1 e 2 foram repetidas: o script reaproveitava processos e os parâmetros de uma candidata
# "contaminavam" a seguinte (agora cada execução recarrega o config.py).
# Ronda 3 (limpa): a escassez progressiva acaba com os impasses (fim <= ~10600); escassez 60->35 até 6000:
# 0 precoces, contacto a crescer em 16/16. O critério que mais falha é a visão > 5 (sobe com a duração).
# Ronda 4: travar a visão sobre essa base.
ESC = {"N_FONTES": 60, "FONTES_FINAL": 35, "ESCASSEZ_ATE": 6000, "CUSTO_VISAO": 0.35}
SEM_EF_VISAO = {"GENES_COM_EFICIENCIA": ("velocidade", "energia")}
RONDA_4 = {
    "escassez": dict(ESC),
    "escassez+visao_sem_eficiencia": {**ESC, **SEM_EF_VISAO},
    "escassez+visao_rara_5%": {**ESC, "VISAO_P_BASE": 0.05},          # <- vencedora: 8/16 cumprem tudo
    "escassez+visao_sem_ef+rara_6%": {**ESC, **SEM_EF_VISAO, "VISAO_P_BASE": 0.06},
    "escassez+custo_visao_25": {**ESC, "CUSTO_VISAO": 0.25},
}
# Estado final: a vencedora da ronda 4 passou a ser o config.py. "final" sem alterações = o ficheiro tal como está.
CANDIDATAS = {"final": {}}


def correr(args):
    """Corre uma semente com as alterações dadas e devolve as métricas (log leve, sem escrever o log real)."""
    nome, alteracoes, semente = args
    import importlib
    import config
    import main
    import mundo as M
    importlib.reload(config)   # os processos são reutilizados: repor os valores do ficheiro antes de alterar
    for k, v in alteracoes.items():
        setattr(config, k, v)
    config.SEMENTE = semente
    tmp = tempfile.mkdtemp()
    config.FICHEIRO_TURNOS = os.path.join(tmp, "t.json")
    config.FICHEIRO_MENSAGENS = os.path.join(tmp, "m.json")

    quad = {}
    original = M.Mundo.recolher

    def recolher(self, fonte, n):
        tirado = original(self, fonte, n)
        meio_x, meio_y = config.LARGURA / 2, config.ALTURA / 2
        q = ("N" if fonte.pos[1] < meio_y else "S") + ("O" if fonte.pos[0] < meio_x else "E")
        quad[q] = quad.get(q, 0) + tirado
        return tirado
    M.Mundo.recolher = recolher

    serie = []          # por turno: nº de formigas e genes médios (só o necessário para as métricas)

    def leve(t, mundo, cols, disp=None):
        reg = {"turno": t, "fontes": [], "disp": disp, "formigas": sum(len(c.formigas) for c in cols),
               "c": {c.nome: (len(c.exploradoras),
                              c.contadores["saidas_com_sucesso"], c.contadores["saidas_sem_sucesso"],
                              {g: sum(e.genes[g] for e in c.exploradoras) / len(c.exploradoras)
                               for g in config.GENES_INICIAIS} if c.exploradoras else None,
                              max((w.genes["velocidade"] for w in c.trabalhadoras), default=1))
                     for c in cols}}
        serie.append(reg)
        return reg
    main.instantaneo = leve
    with contextlib.redirect_stdout(io.StringIO()):
        main.main()
    M.Mundo.recolher = original

    fim = serie[-1]
    turno_fim = fim["turno"]
    vencedora = [n for n, c in fim["c"].items() if c[0] > 0]
    disp = [r["disp"] for r in serie if r["disp"] is not None]
    metade = len(disp) // 2
    ok = sum(c[1] for c in fim["c"].values())
    tot = ok + sum(c[2] for c in fim["c"].values())
    tot_quad = sum(quad.values()) or 1
    genes_max_visao = max((c[3]["visao"] for r in serie for c in r["c"].values() if c[3]), default=1)
    genes_fim = next((c[3] for c in fim["c"].values() if c[3]), None)
    return {
        "candidata": nome, "semente": semente, "fim": turno_fim,
        "vencedora": vencedora[0] if len(vencedora) == 1 else None,
        "precoce": turno_fim < TURNO_PRECOCE,
        "falhas": 1 - ok / tot if tot else None,
        "quadrante_min": min(quad.get(q, 0) for q in ("NO", "NE", "SO", "SE")) / tot_quad,
        "contacto_inicio": sum(disp[:10]),
        "contacto_cresce": sum(disp[metade:]) > sum(disp[:metade]),
        "contacto_total": sum(disp),
        "visao_max": genes_max_visao,
        "genes_fim": genes_fim,
        "vel_trab_max": max(c[4] for r in serie for c in r["c"].values()),
        "formigas_turno": sum(r["formigas"] for r in serie),   # aproxima o tamanho do log real
    }


def resumir(nome, res):
    n = len(res)
    fins = sorted(r["fim"] for r in res)
    venc = [r["vencedora"] for r in res]
    ok_criterios = [
        not r["precoce"] and r["vencedora"] is not None and DURACAO_MIN <= r["fim"] <= DURACAO_MAX
        and r["quadrante_min"] >= QUADRANTE_MIN and r["contacto_cresce"]
        and r["visao_max"] <= VISAO_MAX and META_FALHAS_MIN <= (r["falhas"] or 0) <= META_FALHAS_MAX
        for r in res]
    media = lambda k: sum(r[k] for r in res) / n
    return {
        "candidata": nome, "execucoes": n,
        "cumpre_tudo": sum(ok_criterios),
        "precoces": sum(r["precoce"] for r in res),
        "sem_vencedora": sum(v is None for v in venc),
        "vitorias_A_B": [venc.count("A"), venc.count("B")],
        "fim_mediana": fins[n // 2], "fim_min_max": [fins[0], fins[-1]],
        "dentro_duracao": sum(DURACAO_MIN <= f <= DURACAO_MAX for f in fins),
        "falhas_media": round(media("falhas"), 2),
        "quadrante_min_media": round(media("quadrante_min"), 2),
        "contacto_inicio_media": round(media("contacto_inicio"), 1),
        "contacto_cresce": sum(r["contacto_cresce"] for r in res),
        "visao_max_media": round(media("visao_max"), 2),
        "visao_acima_max": sum(r["visao_max"] > VISAO_MAX for r in res),
        "vel_trab_max": max(r["vel_trab_max"] for r in res),
        "log_MB_estimado_mediana": round(sorted(r["formigas_turno"] for r in res)[n // 2] * 190 / 1e6),
    }


def avaliar(candidatas, sementes=SEMENTES):
    tarefas = [(nome, alt, s) for nome, alt in candidatas.items() for s in sementes]
    with mp.Pool(max(1, (os.cpu_count() or 2) - 1)) as pool:
        resultados = pool.map(correr, tarefas)
    resumos = []
    for nome in candidatas:
        res = [r for r in resultados if r["candidata"] == nome]
        resumos.append(resumir(nome, res))
        print(json.dumps(resumos[-1], ensure_ascii=False), flush=True)
    return resumos, resultados


if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    resumos, resultados = avaliar(CANDIDATAS)
    os.makedirs("logs", exist_ok=True)
    with open("logs/experimentos.json", "w", encoding="utf-8") as fh:
        json.dump({"resumos": resumos, "execucoes": resultados}, fh, ensure_ascii=False, indent=1)
