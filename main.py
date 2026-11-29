"""Corre uma simulação, grava os registos em logs/ e mostra o resultado e as métricas dos agentes.

    py main.py                          rainha por regras, semente de demonstração
    SEMENTE=7 py main.py                outra semente
    RAINHA=llm N_TURNOS=300 py main.py  rainha LLM + conselheira (Ollama)
"""
import config as C
from simulacao import Registo, simular


def main():
    modo = "rainha LLM" + (" + conselheira" if C.CONSELHEIRA else "") if C.RAINHA == "llm" else "rainha por regras"
    print(f"Semente {C.SEMENTE} | {modo} | mapa {C.LARGURA}x{C.ALTURA} | até {C.MAX_TURNOS} turnos")
    r = simular(C.SEMENTE, Registo())
    print(f"Fim no turno {r['turno']}: {r['resultado']}")
    for nome, c in r["colonias"].items():
        saidas = c["sucessos"] + c["falhas"]
        print(f"  Colónia {nome}: {c['exploradoras']} exploradoras, {c['trabalhadoras']} trabalhadoras, stock {c['stock']}"
              f" | saídas com comida {c['sucessos']}/{saidas}")
        # critérios de sucesso dos agentes: rainha (decisões válidas) e conselheira (nada enviado para fontes vazias)
        if c["decisoes"]:
            validas = c["decisoes"] - c["rejeitadas"]
            print(f"    rainha: {validas}/{c['decisoes']} decisões válidas ({100 * validas / c['decisoes']:.0f}%)"
                  f" | trabalhadoras enviadas para fontes que a rainha sabia vazias: {c['enviadas_a_vazias']}/{c['enviadas']}")
    print(f"Registos: logs/simulacao.jsonl, logs/mensagens.jsonl ({r['mensagens']} mensagens)")


if __name__ == "__main__":
    main()
