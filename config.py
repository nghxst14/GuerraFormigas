"""Todos os parâmetros da simulação num só sítio. Os valores finais foram escolhidos com experimentos.py
(16 sementes por configuração, medidas contra os objetivos do projeto). A energia inicial e o nº de fontes
são calculados a partir do tamanho do mapa."""
import os

# Rainha: "regras" (Python) ou "llm" (modelo). Troca-se por variável de ambiente: RAINHA=llm
RAINHA = os.environ.get("RAINHA", "regras")
# Conselheira (2.º agente LLM): aconselha a rainha LLM antes de cada decisão. Desligar com CONSELHEIRA=0
CONSELHEIRA = os.environ.get("CONSELHEIRA", "1") == "1"
LLM_URL = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434")
LLM_MODELO = os.environ.get("OLLAMA_MODELO", "qwen2.5:7b")
LLM_CACHE = "logs/cache_llm.json"   # respostas do modelo guardadas (poupa tempo no desenvolvimento)
LLM_INTERVALO = 10       # a rainha LLM decide no máximo a cada N turnos (cada decisão = 2 chamadas ao modelo)
LLM_MAX_FONTES = 8       # o resumo para o modelo só leva as N fontes com comida mais próximas

SEMENTE = int(os.environ.get("SEMENTE", 3))   # semente de demonstração (cumpre todos os critérios); SEMENTE=7 py main.py

# Mundo
LARGURA = 50             # 50x50 (era 70x70): em 70x70 os cantos livres mal eram explorados
ALTURA = 50
LADO = max(LARGURA, ALTURA)

# Colónias: uma linha por ninho, em cantos opostos. Começam iguais; só competem pela comida.
COLONIAS = [
    {"nome": "A", "ninho": (0, 0)},
    {"nome": "B", "ninho": (LARGURA - 1, ALTURA - 1)},
]

# Comida
CELULAS_POR_FONTE = 44   # densidade: 1 fonte por cada 44 células — comida suficiente para ambas crescerem no início
FONTES_EXTRA = 3         # fontes acrescentadas à densidade (50x50 -> 57 + 3 = 60)
N_FONTES = max(1, round(LARGURA * ALTURA / CELULAS_POR_FONTE)) + FONTES_EXTRA
REPOR_FONTES = True      # quando uma fonte esgota, nasce outra noutro sítio
# Escassez progressiva: o mundo começa rico (N_FONTES) e vai empobrecendo até FONTES_FINAL no turno ESCASSEZ_ATE.
# No início as colónias crescem sem conflito; depois a competição intensifica-se até a menos eficiente cair.
ESCASSEZ_ATE = 6000       # 0 = desligada. 60 -> 35 fontes ao longo de 6000 turnos (escolhido em experimentos.py)
FONTES_FINAL = 35
QTD_MIN, QTD_MAX = 3, 8  # unidades de comida por fonte

# Exploradoras
N_EXPLORADORAS = 4       # iniciais; com 2 um primeiro período sem comida extinguia a colónia antes de evoluir
# Energia inicial = lado do mapa -> alcance de meio mapa (alcance = metade da energia). Com ninhos em cantos
# opostos, no início cada colónia tem o seu território e quase não se tocam; o contacto só surge quando a
# evolução aumenta a energia e as populações crescem. 50x50 -> 50 (alcança 25 células); os cantos livres
# ficam a 49 células de cada ninho e exigem energia ~100, conquistada pela evolução.
EXPL_ENERGIA = LADO

# Genes das exploradoras (herdados pelas filhas; mudam a cada ciclo por mutação).
GENES_INICIAIS = {
    "visao": 1,              # raio de visão em células
    "velocidade": 2,         # passos por turno
    "energia": EXPL_ENERGIA, # energia com que sai do ninho
}
PASSO_MUTACAO = {"visao": 1, "velocidade": 1, "energia": 10}   # quanto um gene varia numa mutação (±)
# energia ±10: com ciclos de 50 turnos há 3x mais gerações, por isso ±10 já evolui mais depressa que o ±20 anterior
MINIMO_GENE = {"visao": 1, "velocidade": 1, "energia": 20}
# Custos:
CUSTO_VISAO = 0.35       # por ponto de visão acima do inicial: +35% de energia por passo (a visão sobe com a duração)
CUSTO_VELOCIDADE = 0.25  # por ponto de velocidade acima do inicial: +25% por passo (abaixo, poupa); mínimo 0.25
CUSTO_ENERGIA = 10       # cada 10 de energia acima do inicial encarece a filha em +1 de stock (corpo maior)

# Evolução por CICLOS (gerações). No fim de cada ciclo de PERIODO turnos:
#  1) morre quem tiver taxa de sucesso < TAXA_MORTE nas últimas JANELA_SAIDAS saídas
#  2) todas comem (manutenção); sem comida há mortes por fome
#  3) as sobreviventes passam à geração seguinte: cada gene pode variar (±PASSO_MUTACAO, prob. PROB_MUTACAO)
#  4) quem tiver taxa > TAXA_REPRODUCAO tem PROB_REPRODUCAO de gerar +1 filha (paga com stock)
# A taxa mede-se nas últimas 5 saídas porque num ciclo de 50 turnos cada exploradora só faz 1-2 saídas.
EVOLUCAO = True
PERIODO = 50             # turnos por ciclo (uma geração)
JANELA_SAIDAS = 5        # a taxa de sucesso conta as últimas N saídas de cada exploradora
SAIDAS_MIN_AVALIAR = 3   # com menos saídas do que isto ainda não é avaliada (formigas novas)
TAXA_MORTE = 0.20        # abaixo disto morre
TAXA_REPRODUCAO = 0.50   # acima disto pode reproduzir-se...
PROB_REPRODUCAO = 0.30   # ...com esta probabilidade por ciclo
PROB_MUTACAO = {"visao": 0.1, "velocidade": 0.3, "energia": 0.3}   # prob. de cada gene variar em cada ciclo
# Visão: probabilidade de AUMENTAR com rendimentos decrescentes (fórmula de jogo):
#     P(subir) = VISAO_P_BASE / (1 + VISAO_K * (visão - 1))
#     visão 1: 5% | 2: 4.2% | 3: 3.6% | 4: 3.1% | 5: 2.8% | 6: 2.5% | 8: 2.1% | 10: 1.8%
# Descer tem a MESMA probabilidade que subir: a mutação não empurra a visão; só a seleção a faz subir.
VISAO_P_BASE = 0.05        # 5% (era 10%): com 10% a visão passava de 5 em metade das execuções
VISAO_K = 0.2

# Eficiência: quando uma mutação MELHORA um gene com custo, há esta probabilidade de a melhoria custar só metade
# (visão/velocidade gastam menos energia por passo; energia encarece menos a filha). Herdado pelas filhas.
PROB_EFICIENCIA = 0.25
DESCONTO_EFICIENCIA = 0.5   # uma melhoria eficiente custa metade (com 100% grátis a eficiência acumulava-se
                            # ao longo das gerações até anular todos os custos e os genes disparavam)
GENES_COM_EFICIENCIA = ("visao", "velocidade", "energia")   # só exploradoras
# Manutenção: o mesmo consumo por turno de antes (1 por formiga a cada 150 turnos), cobrado em cada ciclo
MANUTENCAO = PERIODO / 150   # stock que cada formiga come por ciclo (50 turnos -> 1/3)
STOCK_INICIAL = 10       # comida com que cada colónia começa (sem isto morriam à fome no 1.º ciclo, antes de recolher)
MIN_EXPLORADORAS = 2     # abaixo disto a rainha "põe ovos" com o stock (a colónia só morre quando a comida acaba)
CUSTO_FILHA = 5         # custo base em stock de cada filha (+ custo da energia); sem stock não há reprodução

# Número de trabalhadoras: no fim de cada ciclo ajusta-se pela ocupação (fração de turnos a trabalhar);
# quem nasce/sai escolhe-se pela comida entregue (ver genes das trabalhadoras mais abaixo):
OCUPACAO_CRESCER = 0.7   # acima disto falta mão de obra: nasce 1 trabalhadora (se houver stock)
OCUPACAO_REDUZIR = 0.3   # abaixo disto sobra mão de obra: morre 1 trabalhadora livre (mínimo 1)
CUSTO_TRABALHADORA = 5   # unidades do stock por cada nova trabalhadora

# Trabalhadoras
N_TRABALHADORAS = 3
TRAB_CAPACIDADE = 2      # unidades por viagem
# Genes das trabalhadoras: também mutam a cada ciclo. Aptidão = comida entregue no ciclo: as novas herdam
# (com mutação) da que mais entregou; quando sai uma, é a que menos entregou.
GENES_TRAB_INICIAIS = {"velocidade": 1}      # células por turno
PASSO_MUTACAO_TRAB = {"velocidade": 1}
MINIMO_GENE_TRAB = {"velocidade": 1}
MAXIMO_GENE_TRAB = {"velocidade": 3}   # limite físico: carregada, uma formiga não corre indefinidamente
                                       # (sem limite a velocidade subia até 13-30, porque o custo é pago pela colónia)
PROB_MUTACAO_TRAB = {"velocidade": 0.3}
CUSTO_VEL_TRAB = 0.5     # por ponto de velocidade acima de 1: come +50% na manutenção (o limite de 3 é que trava a velocidade)

# Simulação
# Com 2 colónias a simulação acaba quando uma se extingue; N_TURNOS é só o limite máximo.
N_TURNOS = int(os.environ.get("N_TURNOS", 30000))   # limite de segurança; para o modo LLM usar N_TURNOS=300
FICHEIRO_TURNOS = "logs/turnos.json"
FICHEIRO_MENSAGENS = "logs/mensagens.json"
