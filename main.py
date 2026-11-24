"""Ciclo de turnos, condição de fim e escrita dos logs (turnos.json alimenta o visualizador e o Blender;
mensagens.json regista tudo o que os agentes trocam entre si)."""
import json
import os
import random
import config
from mundo import Mundo
from colonia import Colonia


def instantaneo(turno, mundo, colonias, disputadas=None):
    return {
        "fontes_disputadas": disputadas,   # só no fim de cada período; senão None
        "turno": turno,
        "mapa": [config.LARGURA, config.ALTURA],
        "periodo": config.PERIODO,
        "ninhos": [{"colonia": c.nome, "pos": list(c.ninho)} for c in colonias],
        "formigas": [f.estado_log() for c in colonias for f in c.formigas],
        "fontes": [{"id": f.id, "pos": list(f.pos), "qtd": f.qtd} for f in mundo.fontes],   # só as com comida
        "colonias": {c.nome: c.estado_log() for c in colonias},
    }


def main():
    rng = random.Random(config.SEMENTE)
    mundo = Mundo(rng, [tuple(c["ninho"]) for c in config.COLONIAS])
    mensagens = []
    colonias = [Colonia(c["nome"], c["ninho"], mundo, rng, mensagens) for c in config.COLONIAS]

    print(f"Mapa {config.LARGURA}x{config.ALTURA} | fontes {config.N_FONTES} | energia {config.EXPL_ENERGIA}"
          f" | turnos {config.N_TURNOS} | ninhos {[c.ninho for c in colonias]}")
    log = [instantaneo(0, mundo, colonias)]
    ultimas_fontes = log[0]["fontes"]
    ordem = list(colonias)
    for t in range(1, config.N_TURNOS + 1):
        mundo.turno = t
        rng.shuffle(ordem)           # ordem sorteada: nenhuma colónia tem vantagem por jogar primeiro
        for c in ordem:
            c.turno(t)
        disputadas = mundo.fechar_periodo() if t % config.PERIODO == 0 else None
        reg = instantaneo(t, mundo, colonias, disputadas)
        # as fontes mudam pouco: só se gravam nos turnos em que mudam (quem lê o log repete as últimas)
        if reg["fontes"] == ultimas_fontes:
            del reg["fontes"]
        else:
            ultimas_fontes = reg["fontes"]
        log.append(reg)
        # fim: quando uma colónia fica sem exploradoras (já não encontra comida) ou ao atingir o limite de turnos
        extintas = [c.nome for c in colonias if c.extinta]
        if len(colonias) > 1 and extintas:
            break
    vivas = [c.nome for c in colonias if not c.extinta]
    if len(colonias) > 1:
        fim = (f"vence a colónia {vivas[0]}" if len(vivas) == 1 else
               "extinguiram-se ambas" if not vivas else f"limite de {config.N_TURNOS} turnos sem vencedor")
        log[-1]["fim"] = {"turno": t, "resultado": fim, "vivas": vivas}
        print(f"Fim no turno {t}: {fim}")

    for caminho, dados in ((config.FICHEIRO_TURNOS, log), (config.FICHEIRO_MENSAGENS, mensagens)):
        os.makedirs(os.path.dirname(caminho), exist_ok=True)
        with open(caminho, "w", encoding="utf-8") as fh:
            json.dump(dados, fh, ensure_ascii=False, separators=(",", ":"))   # compacto: o log de turnos é grande
    for c in colonias:
        k = c.contadores
        print(f"Colónia {c.nome}: saídas com sucesso {k['saidas_com_sucesso']} | sem sucesso {k['saidas_sem_sucesso']}"
              f" | stock {c.stock}")
    print(f"Comida restante: {sum(f.qtd for f in mundo.fontes)} | mensagens: {len(mensagens)}")


if __name__ == "__main__":
    main()
