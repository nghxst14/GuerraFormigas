# Colónias de formigas — agentes e seleção natural

Projeto de Agentes Inteligentes e Sistemas Multiagentes.
- **O que é:** duas colónias de formigas competem pela comida num mapa 50×50. As exploradoras procuram comida e reportam-na à rainha, a rainha manda as trabalhadoras recolhê-la e as formigas evoluem por seleção natural.
- **Os dois agentes LLM:** a rainha pode ser um modelo de linguagem (Ollama), aconselhado por um segundo agente LLM, a conselheira.

## Como correr

Precisa de Python 3.10 ou mais recente, sem bibliotecas externas.

```
py main.py                                   # simulação completa (rainha por regras), semente 3
SEMENTE=7 py main.py                         # outra semente
RAINHA=llm N_TURNOS=300 py main.py           # rainha LLM + conselheira (precisa do Ollama com qwen2.5:7b)
CONSELHEIRA=0 RAINHA=llm N_TURNOS=300 py main.py   # rainha LLM sem conselheira (para comparar)
py verificar.py                              # teste: 16 sementes idênticas à referência
py experimentos.py                           # avalia a configuração em 16 sementes contra os objetivos
py -m http.server 8765                       # depois abrir http://localhost:8765/visualizador/
```

Em PowerShell, as variáveis definem-se assim: `$env:SEMENTE=7; py main.py`.

## Ficheiros

| Ficheiro | O que faz |
|---|---|
| `config.py` | todos os parâmetros |
| `genetica.py` | genes, custos, mutação, eficiência |
| `mundo.py` | fontes de comida, escassez progressiva, contacto |
| `formigas.py` | movimento das exploradoras e das trabalhadoras |
| `colonia.py` | um turno de uma colónia e as mensagens entre agentes |
| `evolucao.py` | fim de cada ciclo: seleção, fome, mutação, reprodução |
| `rainha.py` | rainha por regras, rainha LLM, validação |
| `conselheira.py` | conselheira LLM |
| `llm.py` | ligação ao modelo, com cache |
| `simulacao.py` | ciclo principal, fim da simulação, registo |
| `main.py` | linha de comandos e métricas dos agentes |
| `experimentos.py` | avaliação da configuração em várias sementes |
| `verificar.py` | teste de regressão |
| `visualizador/` | mapa animado e gráficos |

O relatório técnico completo está em [`RELATORIO.md`](RELATORIO.md). A história das decisões está em [`HISTORICO.md`](HISTORICO.md).
