"""Fim de um ciclo (uma geração), por esta ordem:
  1. seleção     — morre a exploradora com taxa de sucesso < TAXA_MORTE nas últimas saídas
  2. manutenção  — todas comem; sem comida morrem à fome (as menos aptas primeiro)
  3. mutação     — as exploradoras sobreviventes passam à geração seguinte
  4. reprodução  — taxa > TAXA_REPRODUCAO: PROB_REPRODUCAO de nascer uma filha (paga com stock)
  5. ovos        — com menos de MIN_EXPLORADORAS, a rainha cria exploradoras se houver stock
  6. trabalhadoras — o número segue a ocupação; quem nasce/sai segue a comida entregue; mutam
Cada acontecimento fica em colonia.eventos (com os genes, quando nasce ou muda uma formiga)."""
import config as C
from genetica import custo_filha, manutencao_trabalhadora, mutar_exploradora, mutar_trabalhadora


def fim_de_ciclo(col):
    _selecao(col)
    _manutencao(col)
    _mutacao(col)
    _reproducao(col)
    _ovos(col)
    _trabalhadoras(col)
    if not col.exploradoras and not col.extinta:
        col.extinta = True
        col.eventos.append({"e": "extincao"})


def _aptidao(e):
    return e.taxa()[0] or 0


def _nasce(col, formiga, causa, custo):
    col.eventos.append({"e": "nasce", "id": formiga.id, "causa": causa, "mae": getattr(formiga, "mae", None),
                        "genes": formiga.genes, "custo": custo})


def _selecao(col):
    vivas = []
    for e in col.exploradoras:
        taxa, n = e.taxa()
        if n >= C.SAIDAS_MINIMAS and taxa < C.TAXA_MORTE:
            col.eventos.append({"e": "morre", "id": e.id, "causa": "selecao", "sucessos": sum(e.historico), "saidas": n})
        else:
            vivas.append(e)
    col.exploradoras = vivas


def _manutencao(col):
    consumo = C.COMIDA_POR_CICLO * len(col.exploradoras) + sum(manutencao_trabalhadora(w.genes) for w in col.trabalhadoras)
    if col.stock >= consumo:
        col.stock -= consumo
        return
    falta, col.stock = consumo - col.stock, 0
    expl = sorted(col.exploradoras, key=_aptidao)                                         # menos aptas primeiro
    trab = sorted(col.trabalhadoras, key=lambda w: (w.estado != "livre", w.entregas))    # livres e fracas primeiro
    vez_expl = True
    while falta > 1e-9 and (expl or len(trab) > 1):                                       # fica sempre 1 trabalhadora
        if (vez_expl and expl) or len(trab) <= 1:
            f = expl.pop(0)
            col.exploradoras.remove(f)
            falta -= C.COMIDA_POR_CICLO
        else:
            f = trab.pop(0)
            col.trabalhadoras.remove(f)
            falta -= manutencao_trabalhadora(f.genes)
        col.eventos.append({"e": "morre", "id": f.id, "causa": "fome"})
        vez_expl = not vez_expl


def _mutacao(col):
    for e in col.exploradoras:
        novos = mutar_exploradora(e.genes, col.rng)
        if novos != e.genes:
            e.mudar_genes(novos)
            col.eventos.append({"e": "muta", "id": e.id, "genes": novos})
        e.geracao += 1


def _reproducao(col):
    filhas = []
    for mae in sorted(col.exploradoras, key=lambda e: -_aptidao(e)):     # as mais aptas primeiro
        taxa, n = mae.taxa()
        if n < C.SAIDAS_MINIMAS or taxa <= C.TAXA_REPRODUCAO or col.rng.random() >= C.PROB_REPRODUCAO:
            continue
        genes = mutar_exploradora(mae.genes, col.rng)
        custo = custo_filha(genes)
        if col.stock < custo:
            col.eventos.append({"e": "sem_stock", "id": mae.id, "custo": custo})
            continue
        col.stock -= custo
        filha = col.nova_exploradora(genes, mae)
        filhas.append(filha)
        _nasce(col, filha, "reproducao", custo)
    col.exploradoras += filhas


def _ovos(col):
    while len(col.exploradoras) < C.MIN_EXPLORADORAS:
        mae = max(col.exploradoras, key=_aptidao) if col.exploradoras else None
        genes = mutar_exploradora(mae.genes, col.rng) if mae else dict(C.GENES_EXPLORADORA)
        custo = custo_filha(genes)
        if col.stock < custo:
            return
        col.stock -= custo
        nova = col.nova_exploradora(genes, mae)
        col.exploradoras.append(nova)
        _nasce(col, nova, "rainha", custo)


def _trabalhadoras(col):
    trab = col.trabalhadoras
    ocupacao = sum(w.turnos_ocupada for w in trab) / (len(trab) * C.CICLO)
    if ocupacao > C.OCUPACAO_ALTA:
        if col.stock >= C.CUSTO_TRABALHADORA:
            mae = max(trab, key=lambda w: w.entregas)
            col.stock -= C.CUSTO_TRABALHADORA
            nova = col.nova_trabalhadora(mutar_trabalhadora(mae.genes, col.rng), mae)
            trab.append(nova)
            _nasce(col, nova, "ocupacao", C.CUSTO_TRABALHADORA)
        else:
            col.eventos.append({"e": "sem_stock", "id": None, "custo": C.CUSTO_TRABALHADORA})
    elif ocupacao < C.OCUPACAO_BAIXA and len(trab) > 1:
        livres = [w for w in trab if w.estado == "livre"]
        if livres:
            sai = min(livres, key=lambda w: w.entregas)
            trab.remove(sai)
            col.eventos.append({"e": "morre", "id": sai.id, "causa": "dispensada", "entregas": sai.entregas})
    for w in trab:
        novos = mutar_trabalhadora(w.genes, col.rng)
        if novos != w.genes:
            w.genes = novos
            col.eventos.append({"e": "muta", "id": w.id, "genes": novos})
        w.geracao += 1
        w.turnos_ocupada = w.entregas = 0
