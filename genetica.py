"""Genes, custos e mutação.

Os genes são um dicionário, p. ex. {"visao": 2, "velocidade": 3, "energia": 70, "ef_velocidade": 1}.
As chaves "ef_<gene>" contam os níveis ganhos com eficiência: esses níveis custam só metade e são herdados.
"""
import config as C


def _pago(genes, nome, inicial):
    """Níveis acima do inicial que pagam custo (os eficientes pagam só (1 - desconto))."""
    return genes[nome] - inicial[nome] - C.DESCONTO_EFICIENCIA * genes.get("ef_" + nome, 0)


def custo_passo(genes):
    """Energia que uma exploradora gasta por passo: ver mais longe e andar mais depressa custam mais."""
    ini = C.GENES_EXPLORADORA
    return max(0.25, 1 + C.CUSTO_VISAO * _pago(genes, "visao", ini)
               + C.CUSTO_VELOCIDADE * _pago(genes, "velocidade", ini))


def custo_filha(genes):
    """Stock gasto para criar uma exploradora: base + corpo (energia paga acima da inicial)."""
    return C.CUSTO_FILHA + int(max(0, _pago(genes, "energia", C.GENES_EXPLORADORA)) // C.ENERGIA_POR_STOCK)


def manutencao_trabalhadora(genes):
    """Comida por ciclo de uma trabalhadora: mais rápida come mais."""
    return C.COMIDA_POR_CICLO * (1 + C.CUSTO_VEL_TRABALHADORA * (genes["velocidade"] - 1))


def prob_visao(v):
    """Probabilidade de a visão subir (e, igualmente, de descer): rendimentos decrescentes."""
    return C.VISAO_P_BASE / (1 + C.VISAO_K * (v - 1))


def mutar_exploradora(genes, rng):
    """Genes da geração seguinte. A visão sobe ou desce 1 com prob. igual (a mutação não a empurra);
    velocidade e energia variam ±PASSO com PROB_MUTACAO. Uma melhoria pode sair eficiente."""
    novos = dict(genes)
    for nome, inicial in C.GENES_EXPLORADORA.items():
        v = genes[nome]
        if nome == "visao":
            p, r = prob_visao(v), rng.random()
            novo = v + 1 if r < p else max(C.MINIMO[nome], v - 1) if r < 2 * p else v
        elif rng.random() < C.PROB_MUTACAO:
            novo = max(C.MINIMO[nome], v + rng.choice((-1, 1)) * C.PASSO[nome])
        else:
            novo = v
        if novo != v:
            ef = genes.get("ef_" + nome, 0)
            if novo > v and rng.random() < C.PROB_EFICIENCIA:
                ef += novo - v
            novos["ef_" + nome] = min(ef, max(0, novo - inicial))   # ao descer perde primeiro os níveis eficientes
        novos[nome] = novo
    return novos


def mutar_trabalhadora(genes, rng):
    """Velocidade ±1 com PROB_MUTACAO, entre 1 e MAX_VEL_TRABALHADORA."""
    v = genes["velocidade"]
    if rng.random() < C.PROB_MUTACAO:
        v = min(C.MAX_VEL_TRABALHADORA, max(C.MINIMO["velocidade"], v + rng.choice((-1, 1))))
    return {"velocidade": v}
