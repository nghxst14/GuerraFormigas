# Guerra de Formigas — relatório técnico

**Projeto de Agentes Inteligentes e Sistemas Multiagentes.**

Este relatório explica:
- **o que** o sistema faz;
- **como** cada parte o faz, ficheiro a ficheiro;
- **porque** foi feito assim;
- **como se prova** que funciona.

Foi escrito para que qualquer elemento do grupo consiga defender o projeto sem ter de ler o código todo antes.

O projeto foi construído em duas fases:
- **Versão 1:** desenvolvida por experimentação. A especificação ficou fechada quando os resultados estabilizaram.
- **Versão 2, a atual:** reconstruída do zero a partir dessa especificação, com uma arquitetura limpa. As regras e os números são os mesmos e o comportamento é idêntico; isso é provado na secção 11.

---

## Índice
1. Resumo
2. O problema e a ideia
3. Como o enunciado é cumprido
4. Arquitetura: um ficheiro, uma responsabilidade
5. Um turno, passo a passo
6. Os agentes
7. A passagem de informação entre agentes (hand-off), com um exemplo real
8. O mundo
9. A evolução por seleção natural
10. Parâmetros e porquê
11. Como sabemos que funciona (verificação)
12. Resultados
13. Casos de falha
14. Registos e visualizador
15. Decisões de arquitetura da versão 2
16. Limitações e lacunas
17. Como correr
18. Nota sobre o processo
19. Perguntas prováveis na defesa

---

## 1. Resumo

| | Valor |
|---|---|
| Agentes LLM | 2: **rainha** (decide) e **conselheira** (avalia) |
| Agentes por regras | exploradoras, trabalhadoras e uma rainha alternativa por regras |
| Modelo | `qwen2.5:7b` local (Ollama), temperatura 0, com cache |
| Linguagem | Python 3, só biblioteca padrão (sem dependências) |
| Corrida LLM de 300 turnos (semente 3) | decisões válidas: A 68%, B 78%; **0** trabalhadoras enviadas para fontes vazias |
| Corrida completa por regras (semente 3) | vence a colónia A no turno 6000 |
| Avaliação em 16 sementes | 16/16 com vencedora; 0 extinções precoces; mediana de 6000 turnos |
| Verificação v2 = v1 | 16/16 sementes idênticas (≈ 770 000 mensagens comparadas por hash) |
| Desempenho v2 vs v1 | tempo −52% (16 s → 7,6 s); registo −83% (140 MB → 23 MB) |

---

## 2. O problema e a ideia

**O cenário:** duas colónias de formigas, A e B, partilham um mapa 50×50 com fontes de comida. A colónia A tem o ninho no canto (0,0) e a B no canto oposto (49,49). Ganha a colónia que sobreviver: uma colónia extingue-se quando fica sem exploradoras.

Cada colónia é um **sistema multiagente** com papéis distintos:

- **Exploradoras:** percorrem o mapa à procura de comida que ainda não reportaram. Quando encontram, voltam ao ninho e **reportam** à rainha.
- **Rainha:** não vê o mapa. Só sabe o que lhe reportam e, com isso, **decide** quantas trabalhadoras manda a cada fonte.
- **Conselheira** (só no modo LLM): antes de cada decisão, **avalia** as fontes conhecidas e aconselha a rainha.
- **Trabalhadoras:** cumprem as ordens. Vão à fonte, trazem comida e avisam se a encontraram vazia.

**A evolução:** de 50 em 50 turnos (um **ciclo**, isto é, uma geração), as exploradoras evoluem por **seleção natural**:
- as que falham morrem;
- as que têm sucesso reproduzem-se;
- os genes (visão, velocidade e energia) mutam.

Ver mais longe e andar mais depressa custa energia, por isso há um compromisso real e nenhuma estratégia é sempre a melhor.

**O fim:** o mundo **empobrece** com o tempo (de 60 para 35 fontes até ao turno 6000). As colónias acabam por competir pelas mesmas fontes, e uma delas extingue-se.

**Porquê esta ideia:** junta as duas coisas que a cadeira pede:
- **agentes com papéis e comunicação**, com exploradora → conselheira → rainha → trabalhadora;
- **comportamento emergente**: a evolução e a competição não estão programadas, resultam das regras.

---

## 3. Como o enunciado é cumprido

| Requisito | Como é cumprido | Onde se vê |
|---|---|---|
| ≥ 2 agentes com objetivo, prompt e critério de sucesso próprios | **Rainha LLM:** o objetivo é recolher o máximo de comida; o critério é a percentagem de decisões que passam na validação. **Conselheira LLM:** o objetivo é evitar viagens desperdiçadas; o critério é zero trabalhadoras enviadas para fontes vazias. | Prompts em `rainha.py` (`PROMPT_RAINHA`) e `conselheira.py` (`PROMPT_CONSELHEIRA`) |
| Saída de um agente = entrada de outro | relatório da exploradora → resumo da rainha → conselho da conselheira → decisão da rainha → ordens às trabalhadoras → entregas e avisos voltam à rainha | `logs/mensagens.jsonl`; painel de mensagens do visualizador; exemplo real na secção 7 |
| Critério de sucesso **medido** | `main.py` imprime as duas métricas no fim de cada execução, e o registo também as guarda | Saída de `py main.py` |
| Resultado visível | mapa animado e gráficos | `visualizador/index.html`, `visualizador/graficos.html` |
| Caso de falha explicável | 4 casos documentados e reproduzíveis | Secção 13 |
| Chaves em variáveis de ambiente | Ollama local, sem chave; URL e modelo vêm de `OLLAMA_URL` e `OLLAMA_MODELO` | `config.py` |
| Cache | respostas do modelo guardadas por hash de modelo + prompts | `llm.py`, `logs/cache_llm.json` |
| Mensagens registadas | todas as mensagens entre agentes passam por um único método e são gravadas | `Colonia.enviar` (`colonia.py`) |

---

## 4. Arquitetura: um ficheiro, uma responsabilidade

```
config.py        parâmetros (valores diretos, uma frase cada)
genetica.py      o que é um gene: custos, mutação, eficiência
mundo.py         fontes de comida, reposição, escassez progressiva, medida de contacto
formigas.py      movimento: Exploradora e Trabalhadora
colonia.py       um turno de uma colónia: formigas, decisão da rainha, mensagens
evolucao.py      fim de ciclo: seleção, fome, mutação, reprodução, ovos, trabalhadoras
rainha.py        memória da rainha, RainhaRegras, RainhaLLM (prompt), validar()
conselheira.py   conselheira LLM (prompt e filtragem do conselho)
llm.py           única porta para o modelo (HTTP ao Ollama) + cache
simulacao.py     ciclo principal, condição de fim, medidas, registo em JSON Lines
main.py          linha de comandos + métricas dos agentes
experimentos.py  avaliação da configuração em 16 sementes
verificar.py     teste de regressão (comportamento idêntico à referência)
visualizador/    log.js (leitura do registo) · index.html (mapa) · graficos.html (gráficos)
```

**Dependências, sem ciclos:**

```
main ─► simulacao ─► colonia ─► formigas ─► genetica ─► config
                        │  └──► evolucao ─► genetica
                        ├────► rainha ──────► llm
                        └────► conselheira ─► llm
             mundo ◄── (simulacao, formigas)
```

**Porquê assim:**
- **Cada pergunta da defesa tem um ficheiro.** "Como funciona a evolução?" → `evolucao.py`. "Como fala com o modelo?" → `llm.py`. "Quanto custa a visão?" → `genetica.py`.
- **Só o `llm.py` sabe que o Ollama existe.** Trocar de fornecedor de modelo é mudar um ficheiro.
- **As duas rainhas são trocáveis.** `RainhaRegras` e `RainhaLLM` têm o mesmo contrato (secção 6.3), por isso a colónia não sabe com qual está a falar.
- **Ficheiros pequenos:** o maior tem 113 linhas.

---

## 5. Um turno, passo a passo

A função `simulacao.simular()` repete o seguinte até uma colónia se extinguir (ou até ao limite `N_TURNOS`):

1. **Sortear a ordem das colónias** (`rng.shuffle`). *Porquê:* se A jogasse sempre primeiro, chegaria sempre antes às fontes disputadas, e isso é uma vantagem injusta.
2. Para cada colónia, `Colonia.turno(t)`:
   1. **As exploradoras andam** (`Exploradora.turno`). A que chega ao ninho com uma fonte nova envia um `relatorio` à rainha.
   2. **A rainha decide** (`Colonia._decidir`):
      - constrói o **resumo** do que sabe e pergunta se quer decidir agora;
      - no modo LLM, pede primeiro o **conselho** à conselheira;
      - recebe a resposta e passa-a pela `validar()`;
      - se for válida, envia uma `decisao` e uma `ordem` a cada trabalhadora livre escolhida.
   3. **As trabalhadoras andam** (`Trabalhadora.turno`). Recolhem comida e entregam-na (`entrega`), ou avisam que a fonte estava vazia (`fonte_esgotada`).
   4. **Se o turno for múltiplo de 50, fecha-se o ciclo** (`evolucao.fim_de_ciclo`). É aqui que acontece a seleção natural.
3. **Medir e registar:** fontes disputadas, genes médios e uma linha no registo.

**Porquê esta ordem dentro da colónia:**
- as exploradoras andam antes da rainha, para que a rainha decida já com os relatórios deste turno;
- as trabalhadoras andam depois da rainha, para que cumpram logo as ordens.

**Aleatoriedade:** um único gerador (`random.Random(semente)`) é partilhado por todo o sistema. A mesma semente dá sempre exatamente a mesma execução, e é isso que torna possíveis o teste de regressão e a cache do modelo.

---

## 6. Os agentes

### 6.1 Exploradora (`formigas.py`, regras)

**Objetivo:** encontrar comida **nova** e reportá-la.

**Como funciona:**
1. **No ninho:** recarrega a energia até ao gene `energia` e escolhe um destino ao acaso no mapa.
2. **A explorar:** dá até `velocidade` passos por turno em direção ao destino. Pode andar na diagonal, e a distância é o maior dos dois desvios, em x ou em y (distância de Chebyshev).
   - **Antes de cada passo,** verifica se, depois do passo, a energia ainda chega para voltar ao ninho: `energia − custo ≥ distância_ao_ninho × custo`. Se não chegar, passa a `a_regressar`. Por isso, as exploradoras nunca morrem perdidas no mapa: o alcance é limitado pela energia.
   - **Depois de cada passo,** procura (`_procurar`) a primeira fonte com comida dentro do raio `visao` que ainda não tenha reportado. Se encontrar, guarda o achado e volta para casa.
3. **Chegada ao ninho** (`_chegar`): regista se a saída teve sucesso nas **últimas 5 saídas** (`historico`) e avisa a colónia. Com achado, a colónia envia o `relatorio` à rainha.

**Decisões:**
- **Não reporta a mesma fonte duas vezes** (`reportadas`). Sem isto, uma exploradora podia "ter sucesso" indefinidamente a reportar a fonte ao lado do ninho, e a seleção natural deixava de premiar quem procura de facto.
- **A janela de 5 saídas:** um único ciclo de azar não mata uma boa exploradora, e uma única sorte não salva uma má.

**Critério de sucesso:** a taxa de sucesso nas últimas 5 saídas. É isto que decide se morre ou se se reproduz.

### 6.2 Trabalhadora (`formigas.py`, regras)

**Objetivo:** cumprir a ordem da rainha.

**Como funciona:** os estados são `livre` → `a_ir` → `a_levar` → `livre`.
- **Na fonte:** tenta levar 2 unidades (`CARGA`).
  - Se a fonte estiver vazia, envia `fonte_esgotada` à rainha e volta sem nada.
  - Se tiver comida, volta e, no ninho, soma-a ao stock e envia `entrega`.
- **Velocidade:** é um gene entre 1 e 3 passos por turno; quem é mais rápida come mais.
- **Medidas do ciclo:** a trabalhadora conta os turnos em que esteve ocupada e o que entregou. A evolução usa estes números para decidir quantas trabalhadoras a colónia precisa (secção 9).

**Decisão:** usa-se `mundo.todas`, e não `mundo.fontes`, para encontrar a fonte, porque uma trabalhadora pode ir a caminho de uma fonte que entretanto esgotou. Quando chega, encontra-a vazia e avisa, o que alimenta a conselheira.

### 6.3 Rainha (`rainha.py`)

**A memória é igual nas duas rainhas** (`receber`):
- `relatorio` → regista a fonte: posição, quantidade estimada e turno;
- `entrega` → baixa a quantidade estimada pela carga trazida;
- `fonte_esgotada` → põe a quantidade estimada a 0.

A rainha **nunca lê o mundo diretamente**: só sabe o que as mensagens lhe dizem. Por isso a quantidade é **estimada** e pode estar errada (outra colónia pode ter esvaziado a fonte), o que dá à conselheira um papel real.

**O contrato também é igual:** `resumo → {"atribuicoes": {fonte: nº de trabalhadoras}, "justificacao": "…"}`.

**O resumo** é o que a rainha "vê". Para cada fonte: id, posição, quantidade estimada, turno do relatório, distância ao ninho e trabalhadoras já atribuídas (contadas com `Counter`). Inclui também as trabalhadoras livres e ocupadas e o stock.

**`RainhaRegras`** decide em todos os turnos. Ordena as fontes por distância e, a cada uma, envia `ceil(quantidade/2) − já_atribuídas` trabalhadoras, até acabarem as livres. Em resumo: "a mais próxima primeiro, sem mandar mais do que a fonte ainda tem". É a referência determinista e é a usada nas execuções completas.

**`RainhaLLM`** (agente LLM 1):

- **O prompt diz-lhe:**
  - o papel: "não vês o mapa";
  - o objetivo: o máximo de comida, o mais depressa possível;
  - o formato da entrada;
  - as regras: só fontes do resumo, nunca mais do que `maximo_a_enviar`, cada trabalhadora leva 2 e as mais próximas rendem mais;
  - que siga o conselho, sobretudo os "evitar";
  - que responda **apenas em JSON**.
- **O resumo é filtrado:** leva só as **8 fontes com comida mais próximas** e o campo explícito `maximo_a_enviar`. *Porquê:* na v1, com o resumo completo (dezenas de fontes, muitas vazias), 82% das decisões eram inválidas, porque o modelo mandava trabalhadoras para todas as fontes, e a execução ficava 4× mais lenta.
- **Não decide em todos os turnos** (`quer_decidir`). Só pede ao modelo quando se cumprem as quatro condições:
  - passaram ≥ 10 turnos desde a última decisão;
  - há trabalhadoras livres;
  - há fontes conhecidas;
  - a situação mudou desde a última vez.

  *Porquê:* cada decisão custa 2 chamadas ao modelo (cerca de 1 s cada) e, sem estas condições, 300 turnos demorariam muito mais.
- **Erros:**
  - se o modelo não devolver JSON, a resposta vira um erro e é rejeitada pela validação;
  - se o Ollama estiver desligado, regista o erro **uma vez** e deixa de tentar (`indisponivel`).

**`validar()`** é a camada de segurança entre o modelo e o mundo. Rejeita a resposta **inteira** nestes casos:
- uma fonte que não está no resumo;
- um número que não é inteiro ou que é negativo;
- uma soma maior do que as trabalhadoras livres;
- um formato errado.

*Porquê rejeitar tudo e não corrigir:* corrigir esconderia o erro do modelo. Assim, a taxa de decisões válidas é uma medida honesta da qualidade do agente.

### 6.4 Conselheira (`conselheira.py`, agente LLM 2)

**Objetivo:** evitar que a rainha desperdice viagens.

**Critério de sucesso,** escrito no próprio prompt: zero trabalhadoras enviadas para fontes vazias.

**Como funciona:**
- **Entrada:** o resumo que a rainha vai usar e os **até 10 acontecimentos recentes** (relatórios, entregas e fontes encontradas vazias) desde o último conselho.
- **Saída:** cada fonte é classificada como `boa`, `duvidosa` ou `evitar`, com um motivo, mais uma recomendação.
- **Filtro:** a conselheira **não dá ordens**. O conselho é filtrado: só passam fontes que existem no resumo e avaliações conhecidas. Depois é **acrescentado ao resumo da rainha** no campo `conselho`; é o hand-off.

**Porquê um segundo agente e não um prompt maior:**
- **Separação de papéis.** A conselheira só avalia e a rainha só decide; cada uma tem um critério próprio e mensurável.
- **Medição do efeito.** Pode-se desligar a conselheira (`CONSELHEIRA=0`) e comparar. Sem ela, a rainha mandava trabalhadoras para fontes que ela própria sabia vazias (5 na medição da v1); com ela, passaram a 0.

### 6.5 A ligação ao modelo (`llm.py`)

- **Pedido:** `POST /api/chat` ao Ollama com `format: "json"` e `temperature: 0`, isto é, respostas JSON e o mais deterministas possível.
- **Cache:** é indexada pelo hash SHA-256 de `modelo + prompt do sistema + mensagem` e é gravada em `logs/cache_llm.json` a cada resposta nova.
  - Uma execução repetida com a mesma semente **não chama o modelo** e dá exatamente o mesmo resultado, o que serve para demonstrar ao vivo sem esperar.
  - Mudar uma vírgula no prompt invalida a cache dessa pergunta, o que é correto.
- **Sem chaves:** o modelo corre localmente. O URL e o nome do modelo vêm de variáveis de ambiente.

---

## 7. A passagem de informação entre agentes (hand-off), com um exemplo real

Estas linhas foram tiradas de `logs/mensagens.jsonl`, da execução `RAINHA=llm N_TURNOS=300` com a semente 3, e encurtadas.

**Turno 2, colónia A:**

```
A_expl_2    → rainha         relatorio  {"fonte":"fonte_55","pos":[3,1],"qtd":5}
conselheira → rainha         conselho   {"fontes":{"fonte_55":{"avaliacao":"boa","motivo":"quantidade recente e estimada"}},
                                         "recomendacao":"Envie trabalhadoras para a fonte_55, pois a informação é recente…"}
rainha      → trabalhadoras  decisao    {"atribuicoes":{"fonte_55":3},
                                         "justificacao":"Seguindo o conselho da conselheira, envio todas as trabalhadoras livres…"}
rainha      → A_trab_1       ordem      {"fonte":"fonte_55"}
rainha      → A_trab_2       ordem      {"fonte":"fonte_55"}
rainha      → A_trab_3       ordem      {"fonte":"fonte_55"}
```

Lê-se a cadeia completa:
1. a **exploradora** encontra comida e reporta;
2. a **conselheira** avalia o relatório;
3. a **rainha** decide e cita explicitamente o conselho na justificação;
4. as **trabalhadoras** recebem as ordens;
5. no fim, as trabalhadoras respondem com `entrega` (ou `fonte_esgotada`), e essas mensagens atualizam a memória da rainha e são os "acontecimentos" do próximo conselho.

O sistema é, portanto, um **ciclo fechado de informação**, não uma cadeia num só sentido.

**Turno 87, colónia B, caso de falha:**

```
rainha → sistema  erro_validacao  {"erro":"mais trabalhadoras do que as livres",
                                   "resposta":{"atribuicoes":{"fonte_12":2,"fonte_49":2}, …}}
```

**Porque falhou:** o modelo seguiu o conselho ("estas duas fontes são boas") e mandou duas trabalhadoras para cada uma, mas só havia menos de 4 livres. A validação rejeitou a resposta e a colónia ficou sem ordens nessa decisão. Volta a tentar quando a situação mudar.

---

## 8. O mundo (`mundo.py`)

- **Fontes:** cada uma nasce numa célula livre ao acaso (fora dos ninhos e das outras fontes), com 3 a 8 unidades.
  - `fontes` guarda só as que têm comida, num dicionário, por isso o acesso por id é direto;
  - `todas` inclui também as esgotadas.
- **Reposição com escassez progressiva:** quando uma fonte esgota, só nasce outra se o mundo ainda "sustentar" mais. O número sustentado desce em linha reta de **60 (turno 0) para 35 (turno 6000)** e depois fica fixo.
  - *Porquê:* começar com comida abundante evita extinções nos primeiros ciclos, enquanto as colónias ainda não evoluíram.
  - *Porquê empobrecer:* sem isso, as duas colónias estabilizavam e ficavam empatadas mais de 20 000 turnos. Com menos comida, acabam por disputar as mesmas fontes, e a mais bem adaptada ganha.
- **Medidas:**
  - **contacto:** número de fontes usadas pelas **duas** colónias no mesmo ciclo, que mostra se a competição cresce;
  - **comida recolhida por quadrante:** mostra se o mapa todo é explorado.
- **`fonte_a_vista`:** percorre as fontes ativas, que são no máximo cerca de 60, e devolve a primeira dentro do raio. Mantém-se linear de propósito, porque é barato e um índice espacial acrescentaria complexidade sem ganho visível.

---

## 9. A evolução por seleção natural (`evolucao.py` e `genetica.py`)

### 9.1 Os genes e o que custam (`genetica.py`)

**Exploradora:** três genes.

| Gene | Início | O que dá | O que custa |
|---|---|---|---|
| `visao` | 1 | raio em que vê fontes | +0,35 de energia por passo, por nível acima de 1 |
| `velocidade` | 2 | passos por turno | +0,25 de energia por passo, por nível acima de 2 |
| `energia` | 50 | alcance (50 ≈ ida e volta a meio mapa) | +1 de stock no custo de uma filha, por cada 10 acima de 50 |

**Trabalhadora:** um gene, `velocidade`, de 1 a 3. Cada nível acima de 1 faz a trabalhadora comer +50%.

**Energia gasta por passo:** `1 + 0,35·(visão paga) + 0,25·(velocidade paga)`, com o mínimo de 0,25. Uma exploradora que vê mais longe esgota a energia mais depressa e, por isso, vai menos longe.

**Esse é o compromisso que a evolução tem de resolver:**
- **ver mais:** encontra comida perto, mas não chega longe;
- **ver pouco:** chega longe, mas passa ao lado das fontes.

**Eficiência:** quando um gene **melhora** numa mutação, há 25% de probabilidade de essa melhoria ser "eficiente" e custar só **metade**. A contagem fica nas chaves `ef_<gene>` e é herdada.
- *Porquê:* imita adaptações que tornam uma capacidade mais barata, e dá à evolução uma forma de escapar ao compromisso devagar.
- *Porquê metade e não grátis:* na v1, com custo 0, a eficiência acumulava-se até anular todos os custos, e a visão disparava.

**Mutação da visão:** sobe ou desce 1 com a **mesma** probabilidade, `5% ÷ (1 + 0,2·(visão−1))`. Como é simétrica, a mutação sozinha não empurra a visão para cima: se a visão sobe numa colónia, é porque a seleção a premiou. A probabilidade diminui quando a visão já é alta (rendimentos decrescentes), o que trava corridas descontroladas.

**Velocidade e energia:** em cada ciclo, com 30% de probabilidade, variam ±1 e ±10. Os mínimos são 1 e 20.

### 9.2 O fim do ciclo, de 50 em 50 turnos (`evolucao.py`)

Seis passos, sempre por esta ordem e cada um numa função própria:

1. **`_selecao`:** morre a exploradora com **menos de 20%** de sucesso nas últimas 5 saídas, desde que tenha feito pelo menos 3. *Porquê o mínimo de 3:* uma recém-nascida não é julgada pela primeira saída.
2. **`_manutencao`:** cada formiga come ⅓ de unidade (as trabalhadoras rápidas comem mais).
   - Se o stock não chegar, morrem à fome **alternadamente** a exploradora menos apta e a trabalhadora livre que menos entregou, até a falta estar coberta. Fica sempre pelo menos 1 trabalhadora.
   - *Porquê alternar:* se morressem só exploradoras, a colónia perdia a capacidade de encontrar comida; se morressem só trabalhadoras, perdia a capacidade de a trazer.
3. **`_mutacao`:** todas as exploradoras sobreviventes passam à geração seguinte com genes mutados (9.1).
4. **`_reproducao`:** cada exploradora com **mais de 50%** de sucesso tem **30%** de probabilidade de ter uma filha.
   - A filha herda os genes da mãe, com mutação, e custa stock: 5 + 1 por cada 10 de energia acima de 50.
   - As mais aptas reproduzem-se primeiro e, por isso, têm prioridade no stock.
   - Se o stock não chegar, regista-se `sem_stock`.
5. **`_ovos`:** se ficarem **menos de 2** exploradoras e houver stock, a rainha "põe ovos": cria filhas da melhor sobrevivente ou, se não houver nenhuma, com os genes iniciais. *Porquê:* na v1 havia colónias que se extinguiam com stock por gastar.
6. **`_trabalhadoras`:** o número de trabalhadoras acompanha a **ocupação** no ciclo, ou seja, a fração de turnos em que estiveram a trabalhar.
   - **Ocupação acima de 70%:** nasce uma trabalhadora, por 5 de stock, filha da que mais entregou.
   - **Ocupação abaixo de 30%:** sai a livre que menos entregou.
   - No fim, todas mutam a velocidade e os contadores voltam a zero.

**Extinção:** se no fim do ciclo a colónia não tiver exploradoras, regista-se `extincao` e a simulação termina.

**Registo:** cada acontecimento fica em `colonia.eventos`, com um esquema único `{"e": "nasce"|"morre"|"muta"|"sem_stock"|"extincao", …}`, e vai para o registo.

---

## 10. Parâmetros e porquê

Os valores foram escolhidos na v1 com `experimentos.py`: cada candidata foi avaliada em 16 sementes contra 6 critérios (secção 12). A história completa das tentativas está no `HISTORICO.md`.

| Parâmetro | Valor | Porquê |
|---|---|---|
| Mapa | 50×50 | Em 70×70 os cantos não eram explorados; em 20–30 não cabiam duas colónias a evoluir. |
| Fontes | 60 → 35 até ao turno 6000 | Começar rico evita extinções precoces; empobrecer acaba com impasses de mais de 20 000 turnos. |
| Comida por fonte | 3–8 | Fontes pequenas obrigam a explorar sempre e não só a explorar uma fonte. |
| Energia inicial | 50 | Alcance de meio mapa: cada colónia começa no seu território e o contacto é conquistado pela evolução. |
| Exploradoras / trabalhadoras / stock iniciais | 4 / 3 / 10 | Com menos, um ciclo de azar ou o 1.º ciclo sem comida extinguiam a colónia. |
| Ciclo | 50 turnos | Gerações suficientes para a evolução acompanhar a escassez. |
| Seleção | < 20% nas últimas 5 saídas (mínimo 3) | A janela evita que a sorte de um único ciclo decida. |
| Reprodução | > 50%, prob. 30% | Sem a probabilidade, as colónias explodiam em número e esgotavam o stock. |
| Custo da visão / P(visão) | 0,35 / 5% simétrica | Com custo menor, a visão subia sem parar e a evolução deixava de ter compromisso. |
| Custo da velocidade | 0,25 | A velocidade vale menos do que a visão (não encontra comida, só chega mais depressa). |
| Eficiência | 25%, metade do custo | Com custo 0 acumulava-se e anulava todos os custos. |
| Velocidade das trabalhadoras | 1–3, +50% de comida por nível | Sem máximo subia até 13–30, porque o custo é pago pela colónia e não pela formiga. |
| Ovos da rainha | mínimo 2 exploradoras | Havia colónias extintas com stock por gastar. |
| Ocupação das trabalhadoras | > 70% nasce, < 30% sai | O número de trabalhadoras ajusta-se ao trabalho que a rainha lhes dá. |
| LLM: intervalo / fontes no resumo | 10 turnos / 8 fontes | Com o resumo completo, 82% das decisões eram inválidas e a execução era 4× mais lenta. |

---

## 11. Como sabemos que funciona (verificação)

Na v2 a arquitetura mudou, mas o comportamento não. Isso foi provado de quatro formas, a primeira das quais se pode repetir a qualquer momento.

1. **Teste de regressão (`py verificar.py`):**
   - **O que faz:** para 16 sementes, corre a simulação e compara com `referencia_v1.json`, que foi gerada com a v1. Compara o turno final, a vencedora, o número de mensagens e o **hash SHA-256 de todas as mensagens entre agentes**.
   - **Resultado:** **16/16 idênticas**, cerca de 770 000 mensagens no total.
   - **O que isto significa:** basta um relatório diferente, uma decisão diferente da rainha ou uma formiga a nascer noutro turno para o hash mudar. Logo, a v2 faz exatamente o mesmo que a v1, turno a turno.
2. **Modo LLM com um modelo falso:** um modelo falso, determinista, cuja resposta depende do hash do prompt exato, produziu as mesmas execuções na v1 e na v2 (4/4 sementes).
   - Qualquer diferença de um carácter no resumo, nos acontecimentos ou no conselho mudaria o resultado.
   - O modelo falso também gerava, de propósito, respostas acima das livres, para testar a validação.
3. **Modo LLM real:** com o Ollama e o `qwen2.5:7b`, a execução de 300 turnos correu de ponta a ponta (resultados na secção 12).
4. **Avaliação (`py experimentos.py`):** os mesmos números da v1.

**Para a defesa:** antes de mudar qualquer coisa à simulação, corre-se `py verificar.py`. Se der 16/16, a mudança não alterou o comportamento.

---

## 12. Resultados

### 12.1 Avaliação em 16 sementes (`py experimentos.py`)

**Os 6 critérios de uma "boa" execução:**
1. há vencedora e não houve extinção precoce (fim ≥ 1500 turnos);
2. a duração é própria para demonstração (3000 a 10 000 turnos);
3. o mapa todo é explorado (cada quadrante dá ≥ 15% da comida);
4. a competição cresce (mais fontes disputadas na 2.ª metade do que na 1.ª);
5. a evolução não descontrola (visão média nunca acima de 5);
6. cerca de metade das saídas não encontra comida (35% a 55%).

| Medida | Resultado |
|---|---|
| Cumprem os 6 critérios | 7/16 |
| Extinções precoces | 0 |
| Com uma vencedora | 16/16 |
| Duração | mediana 6000 turnos (3700–20 450); 12/16 entre 3000 e 10 000 |
| Saídas sem comida | 36% |
| Quadrante menos explorado | 23% da comida (em média) |
| Competição cresce | 15/16 |
| Visão máxima (média) | 4,5 |
| Vitórias A / B | 9 / 7 (sem vantagem de um dos lados) |

**Leitura:** todas as execuções têm uma vencedora e nenhuma acaba cedo demais. As que falham algum critério falham sobretudo na duração (3 passam dos 10 000 turnos) ou na visão (sobe acima de 5 nas mais longas).

### 12.2 Execução de demonstração por regras (semente 3, `py main.py`)

**Resultado:** vence a colónia A no turno 6000. No fim, A tem 10 exploradoras, 18 trabalhadoras e acertou em 5335 das 8387 saídas; B fica com 0 exploradoras.

**A história:**
1. A B começa à frente: 62 exploradoras contra 26 no turno 2000.
2. A A evolui mais visão e recupera: 72 contra 56 no turno 4000.
3. Quando o mundo chega ao mínimo de fontes, as duas colapsam.
4. A A, com reservas melhores, aguenta e vence.

A rainha por regras tem 100% de decisões válidas e nunca envia trabalhadoras para fontes vazias, como seria de esperar de um algoritmo.

### 12.3 Execução LLM (semente 3, `RAINHA=llm N_TURNOS=300 py main.py`)

| | Colónia A | Colónia B |
|---|---|---|
| Decisões válidas da rainha | 19/28 (**68%**) | 18/23 (**78%**) |
| Trabalhadoras enviadas para fontes vazias (critério da conselheira) | **0**/44 | **0**/42 |

**Mensagens da execução** (367 no total):

| Tipo | Quantidade | Quem envia |
|---|---|---|
| `relatorio` | 100 | exploradoras |
| `conselho` | 51 | conselheira |
| `decisao` | 35 | rainha |
| `ordem` | 86 | rainha |
| `entrega` | 68 | trabalhadoras |
| `fonte_esgotada` | 13 | trabalhadoras |
| `erro_validacao` | 14 | sistema (decisões rejeitadas) |

**Leitura:**
- **Conselheira:** cumpriu o critério a 100%.
- **Rainha:** cerca de 1 em cada 4 decisões é rejeitada. Quase sempre o modelo quer servir todas as fontes "boas" com mais trabalhadoras do que as que tem.
- **Sem vencedora:** a execução para nos 300 turnos, porque o modo LLM serve para demonstrar os agentes e não para correr uma simulação completa.

---

## 13. Casos de falha (explicáveis e reproduzíveis)

1. **O modelo excede as trabalhadoras livres.** É o mais frequente: 14 em 51 decisões na execução da secção 12.3.
   - **Causa:** a conselheira classifica várias fontes como "boas" e o modelo tenta servi-las todas, apesar de o prompt dizer o máximo. É um limite conhecido dos modelos pequenos: seguir a intenção do texto mais do que uma restrição numérica.
   - **Consequência:** a `validar()` rejeita a resposta e a colónia fica sem ordens até à próxima decisão (≥ 10 turnos). Isto custa tempo, mas nunca põe o mundo num estado inválido.
   - **Como reproduzir:** `RAINHA=llm N_TURNOS=300 py main.py`; procurar `erro_validacao` em `logs/mensagens.jsonl`.
2. **Ollama desligado.**
   - **O que acontece:** a primeira chamada falha, o erro é registado e a rainha deixa de insistir. Sem ordens, as trabalhadoras ficam paradas, a comida não entra e as colónias morrem à fome (turno 150 na semente 3).
   - **O que mostra:** o sistema depende do agente que decide, e a falha é visível e explicada no registo, em vez de rebentar.
3. **Rainha LLM sem conselheira** (`CONSELHEIRA=0`).
   - **O que acontece:** as respostas são válidas no formato, mas há trabalhadoras enviadas para fontes que a rainha **já sabia** estarem vazias.
   - **O que mostra:** a diferença entre **validação de formato**, que a `validar()` garante, e **qualidade da decisão**, que é o contributo da conselheira.
4. **Sobrecrescimento e colapso** (ecológico, no modo por regras).
   - **O que acontece:** a colónia maior cresce sem reserva. Quando a comida ao alcance acaba, tem mais bocas do que comida e colapsa; a mais pequena, com reservas, vence. É o que acontece na semente 3, com a B.
   - **O que mostra:** não é um erro do código, é um comportamento emergente que as regras produzem.

---

## 14. Registos e visualizador

### 14.1 `logs/simulacao.jsonl`, um turno por linha

**Linhas:**
- **1.ª linha:** `{"inicio": {"mapa", "ciclo", "semente", "ninhos"}}`.
- **Cada turno:** `{"t": turno, "f": formigas, "c": colónias, …}`:
  - `f`: `[id, x, y, estado, energia, achado]` para as exploradoras e `[id, x, y, estado, carga]` para as trabalhadoras;
  - `c`: `{colónia: [stock, saídas com comida, saídas sem comida]}`;
  - `fontes`: `[[n, x, y, qtd], …]`, **só quando mudam**;
  - `ev`: os eventos, no turno 0 e no fim de cada ciclo;
  - `disp` e `g`: as fontes disputadas e os genes médios, no fim de cada ciclo.
- **Última linha:** `{"fim": {turno, resultado, vencedora, colónias com as métricas dos agentes}}`.

**Porquê assim:**
- **Gravado à medida que a simulação corre:** não se guarda tudo em memória até ao fim.
- **Formigas como listas curtas, sem nomes de campos:** ocupam menos espaço.
- **Genes só nos eventos de nascimento e mutação:** o visualizador reconstrói os genes de cada formiga a partir deles.
- **Resultado:** o registo passou de 140 MB para 23 MB e o tempo de execução de 16 s para 7,6 s (70% do tempo da v1 era escrever o JSON).

### 14.2 `logs/mensagens.jsonl`

Todas as mensagens entre agentes, `{turno, colonia, de, para, tipo, conteudo}`, por ordem. **Porque é completo:** todas as mensagens passam por `Colonia.enviar`, portanto não há comunicação "escondida".

### 14.3 Visualizador (`py -m http.server 8765` → `http://localhost:8765/visualizador/`)

- **`log.js`:** lê os dois registos e reconstrói os genes; é partilhado pelas duas páginas.
- **`index.html`, o mapa animado:**
  - fontes, ninhos e formigas, coloridas por colónia e estado;
  - controlos de reprodução e velocidade;
  - estado de cada colónia e evolução dos genes;
  - **painel de mensagens e eventos** do turno, onde se vê o hand-off ao vivo;
  - tabela de formigas com os genes.
- **`graficos.html`, os gráficos da execução** (Chart.js):
  - populações, stock e contacto entre colónias;
  - taxa de sucesso, nascimentos e mortes;
  - genes médios ao longo do tempo.

---

## 15. Decisões de arquitetura da versão 2

| Antes (v1) | Agora (v2) | Porquê |
|---|---|---|
| `colonia.py` com 8 responsabilidades (239 linhas) | `colonia.py` só o turno (93 linhas) + `evolucao.py` com 6 funções numeradas (113 linhas) | Cada passo da evolução lê-se isolado e pela ordem em que acontece. |
| Genética espalhada por 3 ficheiros | `genetica.py` | "Como funciona um gene" explica-se com um ficheiro. |
| `config.py` com contas e interruptores históricos | Valores diretos, uma frase cada | Os números reais ficam à vista. |
| Registo JSON único de ≈ 140 MB, todo em memória | JSON Lines, gravado à medida que corre | −83% de tamanho, −52% de tempo. |
| Eventos com formatos diferentes | Esquema único `{e, id, causa, …}` | Mais fácil de ler, mostrar e processar. |
| `experimentos.py` substituía funções internas | `simular()` devolve as medidas | Deixa de partir quando o resto muda. |
| Sem testes | `verificar.py` | Qualquer mudança é verificável em cerca de 2 minutos. |
| Métricas dos agentes só em scripts temporários | `main.py` imprime-as | O critério de sucesso fica demonstrável ao vivo. |
| Contagem de trabalhadoras por fonte com um ciclo dentro de outro | `Counter` | O trabalho cresce com fontes + trabalhadoras, não com o produto. |
| Leitura do registo duplicada nos dois HTML; pasta `painel/` | `log.js` comum; `painel/` retirado | Uma só cópia; o projeto só tem o que é do projeto. |

**Tamanho do código** (linhas sem comentários nem linhas vazias): **v1: 1288 → v2: 1124 (−13%)**, já contando o novo teste e as métricas. A redução é modesta; o ganho principal está na **organização** e no **desempenho**.

---

## 16. Limitações e lacunas

| Tema | Estado |
|---|---|
| Duração variável | 3 das 16 sementes passam dos 10 000 turnos (até 20 450); nelas a visão chega a passar de 5. |
| Modo LLM lento | Cerca de 5 minutos por 300 turnos na primeira vez; com cache, é instantâneo. Não serve para execuções completas. |
| Decisões rejeitadas | Cerca de 25–30% no modo LLM (secção 13, caso 1). Melhorar exigiria um modelo maior ou um prompt com exemplos, o que muda o comportamento e a cache. |
| Memória da rainha | Guarda também as fontes vazias e cresce durante a execução. Esquecê-las mudaria o resumo e, portanto, o comportamento; com cerca de 60 fontes ativas, não é um problema prático. |
| Gráficos | Carregam o Chart.js da internet; o mapa funciona sem internet. |
| Registo | ≈ 23 MB por execução; execuções muito longas (semente 9) chegam a ≈ 80 MB. |
| Renderização 3D (Blender) | Retirada do âmbito por decisão do grupo. |

---

## 17. Como correr

Requer Python 3.10 ou mais recente, sem bibliotecas externas. Para o modo LLM, também o [Ollama](https://ollama.com) com `ollama pull qwen2.5:7b`.

**PowerShell:**

```powershell
py main.py                                                   # simulação completa, rainha por regras, semente 3
$env:SEMENTE="7"; py main.py                                 # outra semente
$env:RAINHA="llm"; $env:N_TURNOS="300"; py main.py           # rainha LLM + conselheira
$env:CONSELHEIRA="0"; $env:RAINHA="llm"; $env:N_TURNOS="300"; py main.py   # sem conselheira, para comparar
py verificar.py                                              # teste de regressão (16 sementes)
py experimentos.py                                           # avaliação contra os 6 critérios
py -m http.server 8765                                       # depois abrir http://localhost:8765/visualizador/
```

**Atenção:** as variáveis definidas com `$env:` ficam ativas na janela do PowerShell até a fechares. Para voltar ao modo por regras, abre uma janela nova ou faz `Remove-Item Env:RAINHA, Env:N_TURNOS`.

**Para a apresentação:**
- a cache já tem as respostas da semente 3, por isso a demonstração LLM corre sem esperar;
- corre depois `py main.py` (rainha por regras) para mostrar no visualizador uma execução completa até à vitória.

---

## 18. Nota sobre o processo

Durante a substituição da v1 pela v2, um comando apagou por engano a pasta onde a v2 estava a ser construída, antes de ter sido copiada.
- **Recuperação:** os ficheiros foram recriados e **toda** a verificação foi repetida: 16/16 sementes idênticas, modo LLM 4/4 e os mesmos critérios.
- **A v1 nunca esteve em risco:** está guardada na tag `v1-final` do repositório original.

---

## 19. Perguntas prováveis na defesa

- **Onde estão os dois agentes LLM?** Em `rainha.py` (`RainhaLLM`, `PROMPT_RAINHA`) e em `conselheira.py` (`PROMPT_CONSELHEIRA`). Cada um tem um objetivo e um critério de sucesso próprios, e o `main.py` mede-os.
- **Como se vê o hand-off?** Em `logs/mensagens.jsonl` e no painel de mensagens do visualizador: relatório → conselho → decisão → ordens. O conselho entra no resumo da rainha (`Colonia._pedir_conselho`).
- **O que acontece se o modelo responder mal?** A `validar()` rejeita a resposta inteira e regista `erro_validacao`. A colónia não recebe ordens erradas.
- **Porque é que a rainha não decide em todos os turnos?** Custo e tempo: cada decisão são 2 chamadas ao modelo. Só se decide quando há algo novo e passaram 10 turnos.
- **Como é que a evolução não é só aleatória?** A mutação da visão é simétrica (sobe e desce com a mesma probabilidade). Se a visão média sobe, foi a seleção que premiou as exploradoras que veem mais.
- **Porque é que a simulação acaba?** O mundo empobrece até 35 fontes. As colónias passam a disputar as mesmas fontes e uma extingue-se.
- **Como sabem que a reconstrução não mudou nada?** `py verificar.py`: 16 sementes, hash de todas as mensagens, 16/16 idênticas à v1.
- **Porque é que a cache não "faz batota"?** A cache guarda a resposta do modelo à mesma pergunta exata. A temperatura é 0 e a resposta seria a mesma; a cache só evita esperar.
