"""Parâmetros da simulação. Os valores foram escolhidos com experimentos.py; o porquê de cada um está no RELATORIO.md."""
import os

# Execução (ex.: SEMENTE=7 py main.py   |   RAINHA=llm N_TURNOS=300 py main.py)
SEMENTE = int(os.environ.get("SEMENTE", 3))
MAX_TURNOS = int(os.environ.get("N_TURNOS", 30000))       # limite de segurança; normalmente acaba antes (extinção)
RAINHA = os.environ.get("RAINHA", "regras")               # "regras" ou "llm"
CONSELHEIRA = os.environ.get("CONSELHEIRA", "1") == "1"   # só conta no modo llm

# Modelo de linguagem (Ollama local, sem chaves)
LLM_URL = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434")
LLM_MODELO = os.environ.get("OLLAMA_MODELO", "qwen2.5:7b")
LLM_CACHE = "logs/cache_llm.json"
LLM_INTERVALO = 10          # a rainha LLM decide no máximo a cada 10 turnos
LLM_MAX_FONTES = 8          # fontes no resumo enviado ao modelo (as mais próximas com comida)

# Mundo
LARGURA, ALTURA = 50, 50
NINHOS = {"A": (0, 0), "B": (49, 49)}
FONTES_INICIAIS, FONTES_FINAIS = 60, 35   # o mundo empobrece em linha reta...
TURNO_ESCASSEZ = 6000                     # ...até este turno
COMIDA_POR_FONTE = (3, 8)

# Colónia
EXPLORADORAS_INICIAIS, TRABALHADORAS_INICIAIS = 4, 3
STOCK_INICIAL = 10
CARGA = 2                   # unidades por viagem de uma trabalhadora
MIN_EXPLORADORAS = 2        # abaixo disto a rainha "põe ovos" com o stock

# Genes
GENES_EXPLORADORA = {"visao": 1, "velocidade": 2, "energia": 50}   # energia 50 = alcance de meio mapa
GENES_TRABALHADORA = {"velocidade": 1}
PASSO = {"velocidade": 1, "energia": 10}
MINIMO = {"visao": 1, "velocidade": 1, "energia": 20}
MAX_VEL_TRABALHADORA = 3
PROB_MUTACAO = 0.3                       # velocidade e energia, por ciclo
VISAO_P_BASE, VISAO_K = 0.05, 0.2        # P(visão +1) = P(visão −1) = 0.05 / (1 + 0.2·(visão − 1))
PROB_EFICIENCIA = 0.25                   # uma melhoria pode sair "eficiente"...
DESCONTO_EFICIENCIA = 0.5                # ...e então custa metade

# Custos
CUSTO_VISAO, CUSTO_VELOCIDADE = 0.35, 0.25   # energia extra por passo, por nível acima do inicial
CUSTO_FILHA = 5                              # + 1 por cada ENERGIA_POR_STOCK de energia acima da inicial
ENERGIA_POR_STOCK = 10
CUSTO_TRABALHADORA = 5
COMIDA_POR_CICLO = 1 / 3                     # manutenção de cada formiga
CUSTO_VEL_TRABALHADORA = 0.5                 # trabalhadora come +50% por nível de velocidade acima de 1

# Evolução (no fim de cada ciclo)
CICLO = 50
JANELA, SAIDAS_MINIMAS = 5, 3            # taxa de sucesso = últimas 5 saídas; só se avalia com 3 ou mais
TAXA_MORTE = 0.2
TAXA_REPRODUCAO, PROB_REPRODUCAO = 0.5, 0.3
OCUPACAO_ALTA, OCUPACAO_BAIXA = 0.7, 0.3   # trabalhadoras: nasce uma / sai uma
