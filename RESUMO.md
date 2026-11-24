# Guia do projeto: Simulação de Colónia de Formigas

Projeto final de grupo de Agentes Inteligentes e Sistemas Multiagentes. Este guia explica, por ordem, o que foi feito e porquê, para qualquer membro do grupo conseguir defender o código.

## Requisitos da professora
1. Pelo menos dois agentes com papéis e prompts diferentes.
2. A saída de um agente é a entrada de outro, e isso tem de ser demonstrável.
3. Resultado visível.
4. Um caso de falha que saibamos explicar.

Notas práticas: chaves em variáveis de ambiente, cache das respostas do modelo e registo em ficheiro de todas as mensagens entre agentes.

## Como correr
```
py main.py                                   # simulação completa (rainha por regras), semente de demonstração 3
SEMENTE=7 py main.py                         # outra semente
RAINHA=llm N_TURNOS=300 py main.py           # rainha LLM + conselheira (Ollama local, qwen2.5:7b); curta, porque cada decisão chama o modelo
CONSELHEIRA=0 RAINHA=llm N_TURNOS=300 py main.py   # rainha LLM sozinha (para comparar)
py experimentos.py                           # avalia a configuração em 16 sementes contra os objetivos do projeto
py -m http.server 8765                       # depois abrir http://localhost:8765/visualizador/ (mapa) e o botão "Gráficos"
```

## Estado final (o "sweet spot")
Escolhido com `experimentos.py`. Cada configuração candidata correu com 16 sementes e foi medida contra os objetivos do projeto (ver a etapa 30).
- **Mundo:** mapa 50×50, colónia A em (0,0) e B em (49,49). Começam iguais (4 exploradoras, 3 trabalhadoras, 10 de stock) e só competem pela comida.
- **Comida:** começa com 60 fontes (3 a 8 unidades cada), que renascem noutro sítio quando se esgotam.
  - **Escassez progressiva:** o mundo sustenta cada vez menos fontes, de 60 até 35 no turno 6000.
  - **Efeito:** no início há comida para as duas crescerem sem conflito; depois a competição intensifica-se até a menos eficiente cair.
- **Exploradoras:** genes visão (início 1), velocidade (2) e energia (50). Saem, procuram comida nova (não voltam a reportar uma fonte que já reportaram) e regressam quando a energia só chega para voltar.
  - **Custos:** visão +35% e velocidade +25% de energia por passo, por nível; cada 10 de energia encarece a filha em 1 de stock.
  - **Eficiência:** 25% das melhorias custam metade.
- **Trabalhadoras:** gene velocidade (1 a 3; mais rápida come +50%); levam 2 unidades por viagem. A aptidão é a comida entregue.
- **Gerações (cada 50 turnos):**
  1. morre a exploradora com menos de 20% de sucesso nas últimas 5 saídas;
  2. todas comem (⅓ por ciclo; sem comida há fome);
  3. as sobreviventes mutam;
  4. acima de 50% de sucesso, há 30% de probabilidade de nascer uma filha (paga com stock);
  5. com menos de 2 exploradoras, a rainha "põe ovos" se houver stock;
  6. as trabalhadoras ajustam-se pela ocupação.
- **Visão:** sobe com a probabilidade 5% ÷ (1 + 0,2 × (visão − 1)) e desce com a mesma probabilidade.
- **Fim:** quando uma colónia fica sem exploradoras (limite de segurança de 30 000 turnos).
- **Agentes LLM:**
  - rainha LLM + conselheira, no máximo a cada 10 turnos por colónia;
  - o resumo para o modelo leva só as 8 fontes com comida mais próximas e o limite explícito `maximo_a_enviar`;
  - a validação continua estrita.

**Resultado em 16 sementes** (depois da limpeza do código da etapa 31):

| Critério | Resultado |
|---|---|
| Cumprem **todos** os critérios | 7/16 (a configuração inicial desta fase: 6/16) |
| Extinções precoces (antes do turno 1500) | **0** |
| Com uma vencedora | **16/16** |
| Duração (mediana) | 6000 turnos (3700–20 450; 12/16 entre 3000 e 10 000) |
| Saídas sem sucesso | 36% em média |
| Quadrante menos explorado | 23% da comida recolhida em média (o ideal seria 25%) |
| Contacto a crescer ao longo da execução | 15/16 |
| Visão máxima (média) | 4,5 (6/16 passam de 5) |
| Velocidade máxima das trabalhadoras | 3 (o limite) |
| Vitórias A / B | 9 / 7 |
| Log de uma execução (mediana) | ~140 MB |

**Demonstração (semente 3), vence a A no turno 6000:**
1. A B começa mais depressa (62 exploradoras contra 26 no turno 2000).
2. A A evolui mais visão (3,3 contra 2,1) e recupera: no turno 4000 tem 72 exploradoras contra 56.
3. O contacto entre as colónias cresce até ao pico, a meio da execução.
4. Quando o mundo empobrece (turno 5000), as duas colónias caem para 2–4 exploradoras.
5. A A, que ainda tinha alguma comida, recupera para 10 exploradoras; a B extingue-se.

## Ficheiros
- `config.py`: todos os parâmetros, com o porquê de cada valor.
- `mundo.py`: grelha, fontes (guarda só as que têm comida), reposição e escassez progressiva. É partilhado pelas duas colónias.
- `colonia.py`: uma colónia, com ninho, rainha, formigas, stock, ciclo de turno e evolução (seleção, manutenção, mutação, reprodução, rainha a pôr ovos).
- `formigas.py`: exploradora e trabalhadora (genes, custos, movimento).
- `rainha.py`: rainha por regras, rainha LLM, prompt de sistema e validação.
- `conselheira.py`: segundo agente LLM, que avalia as fontes e aconselha a rainha.
- `llm.py`: a única porta para o modelo, com cache.
- `main.py`: ciclo de turnos, condição de fim e escrita dos logs.
- `experimentos.py`: avaliação de configurações em várias sementes contra os objetivos.
- `logs/turnos.json`: estado de cada turno. Alimenta o visualizador e o Blender (as fontes só são gravadas quando mudam).
- `logs/mensagens.json`: todas as mensagens entre agentes, que é o hand-off demonstrável.
- `logs/experimentos.json`: resultados da última avaliação.
- `visualizador/`: mapa animado (`index.html`) e gráficos da execução (`graficos.html`).
- `painel/`: progresso do trabalho.

## Diário de etapas

**1. Mundo e exploradoras.** Grelha, ninho e fontes. A exploradora só avança se, depois do passo, a energia ainda chegar para voltar. A distância conta diagonais (é o máximo dos dois eixos).

**2. Visualizador.** Página no browser que lê `logs/turnos.json` e recarrega sozinha. Mostra as formigas, a comida e os contadores, com play/pausa e um slider.

**3. Rainha por regras e trabalhadoras.** As exploradoras entregam relatórios à rainha. A rainha envia as trabalhadoras livres para a fonte mais próxima, sem enviar mais do que a fonte precisa. Entregas e fontes esgotadas voltam à rainha por mensagem. A decisão é a única peça trocável.

**4. Primeiro equilíbrio, com mapa maior.** Abandonámos os valores pequenos (mapa 10×10, energia 8). Com eles, a maior parte das fontes ficava fora de alcance e dois ninhos não caberiam. Passámos a 20×20 com energia 16 e 18 fontes, o que dava cerca de 50% de saídas sem sucesso.

**5. Rainha LLM (código feito, falta testar com o modelo real).**
- `RainhaLLM` tem o mesmo contrato que a rainha por regras e troca-se com `RAINHA=llm`.
- Só chama o modelo quando há trabalhadoras livres, fontes conhecidas e o resumo mudou.
- O modelo está a ser descarregado.

**6. Reequilíbrio: menos comida, mais procura.**
- **Problema:** as exploradoras só esgotavam as fontes à volta do ninho. A taxa de sucesso descia até a colónia ficar sem comida, e isso não era procura.
- **Correção:** energia 40, só 2 fontes de cada vez, e reposição de cada fonte esgotada noutro sítio.

Medição com 10 sementes e 300 turnos (saídas sem sucesso):

| Fontes | 1.ª metade | 2.ª metade | Stock médio |
|---|---|---|---|
| 2 | 50% | 57% | 36 |
| 3 | 28% | 36% | 48 |
| 4 | 12% | 26% | 60 |
| 8 | 4% | 9% | 70 |

Ficámos com 2 fontes. A taxa de sucesso já não cai a pique, porque a comida não desaparece do mapa.

**7. Preparado para crescer (mais mapa e mais ninhos).**
- **Escala automática:** energia, número de fontes e turnos passaram a ser calculados a partir do tamanho do mapa.
- **Classe `Colonia`:** o ninho, a rainha, o stock e os contadores deixaram de ser do mundo e passaram a ser de cada colónia. As formigas voltam ao ninho da sua colónia.
- **Novos ninhos:** basta uma linha em `COLONIAS`.
- **Log:** passa a ter `ninhos`, o campo `colonia` em cada formiga e os dados por colónia, que é o que o Blender vai precisar.
- **Visualizador:** desenha vários ninhos e o raio de visão real.
- **Prova de que nada se estragou:** em 20×20, com a semente 7, o resultado ficou idêntico ao de antes (os mesmos 300 turnos e as mesmas 88 mensagens).
- **Teste com dois ninhos:** também corri, só como teste, com um segundo ninho em (29,29) e funciona. Não ficou ativado.

Depois passámos a 30×30. Medição com 10 sementes (saídas sem sucesso, 1.ª metade e depois 2.ª):

| Fontes | 1.ª metade | 2.ª metade | Stock médio |
|---|---|---|---|
| 3 | 31% | 63% | 35 |
| 4 | 27% | 44% | 55 |
| 5 | 33% | 28% | 58 |
| 6 | 15% | 26% | 62 |

- **Porque a 2.ª metade conta mais:** as fontes perto do ninho são encontradas e esgotadas primeiro, e as que sobram tendem a estar longe. A 2.ª metade representa melhor o regime estável.
- **Escolha:** 4 fontes, que é o valor dado pela densidade de 1 por cada 200 células.

**8. Rainha LLM testada com o modelo real (qwen2.5:7b no Ollama, placa RTX 4060).**
- **Execução:** semente 1, 30×30, 450 turnos. Demorou 63 segundos e fez 21 chamadas ao modelo, todas guardadas em cache.
- **Formato:** todas as respostas foram JSON válido. A validação não rejeitou nenhuma.
- **Resultado:** stock 37, contra 40 da rainha por regras na mesma semente.
- **Justificações:** são coerentes. Por exemplo: "A fonte_5 é a mais próxima e tem uma quantidade estimada de 2, o que corresponde exatamente ao que 2 trabalhadoras podem recolher."
- **Falha observada:** no turno 112, a rainha enviou 3 trabalhadoras para uma fonte que ela própria sabia estar vazia. Justificou com "Embora a fonte não tenha comida, decido enviar todas as trabalhadoras livres para explorar possíveis recursos".
  - Ao todo houve 8 viagens em vão (`fonte_esgotada`), contra 0 com a rainha por regras.
  - A resposta tem o formato certo, por isso a validação deixa passar. O erro é de raciocínio, não de formato.
  - É um bom caso de falha para a defesa: mostra a diferença entre uma resposta válida e uma resposta boa.

**9. Conselheira (segundo agente LLM).**
- **Ficheiro:** `conselheira.py`.
- **Papel:** não dá ordens. Antes de cada decisão da rainha LLM, recebe o resumo da rainha e os acontecimentos recentes (relatórios, entregas, fontes encontradas vazias). Classifica cada fonte como "boa", "duvidosa" ou "evitar" e escreve uma recomendação.
- **Critério de sucesso:** zero trabalhadoras enviadas para fontes vazias.
- **Hand-off:** o conselho é registado como mensagem `conselho` (de `conselheira` para `rainha`) e entra no resumo que a rainha recebe. A saída de um agente é literalmente a entrada do outro.
- **Validação:** se o conselho for inválido, é registado um `erro_conselho` e a rainha decide sozinha.
- **Ligar e desligar:** `CONSELHEIRA=0` desliga-a, para comparar.

Comparação com o modelo real (semente 1, 30×30). Para contar quantas trabalhadoras foram enviadas para fontes que a rainha já sabia vazias, reconstruímos o conhecimento da rainha a partir de `logs/mensagens.json`.

| | Sem conselheira | Com conselheira |
|---|---|---|
| Trabalhadoras enviadas | 30 | 27 |
| Enviadas para fontes que a rainha **sabia** vazias | **5** | **0** |
| Chamadas ao modelo | 19 | 22 (13 conselhos + 9 decisões) |
| Stock final | 34 | 31 |

- **Exemplo do turno 112:** a conselheira classificou a fonte_4 como "evitar": "quantidade estimada 0 e trabalhadora já encontrou vazia". A rainha seguiu o conselho. Foi neste turno que, na etapa 8, a rainha sozinha tinha enviado 3 trabalhadoras para lá.
- **Viagens em vão que restam (7):** vêm de informação desatualizada. Quando a ordem foi dada, a rainha ainda achava que havia comida. Isso não é erro de decisão, é um limite da informação.
- **Stock:** a diferença (34 contra 31) é de uma única execução. Ainda não dá para concluir nada sobre o stock.
- **Falha real apanhada pela validação:** nas duas execuções, o modelo pediu uma vez mais trabalhadoras do que as livres (por exemplo, 6 quando havia 3). A validação rejeitou e a colónia manteve as ordens.

**10. Hand-off visível no visualizador.**
- **Painel:** o visualizador ganhou um painel "Mensagens entre agentes", que lê `logs/mensagens.json` e acompanha o turno.
- **O que mostra:** as últimas 15 mensagens até ao turno atual. As do turno atual ficam destacadas.
- **Cores e texto:** cada tipo tem cor própria e texto legível:
  - relatório da exploradora;
  - conselho da conselheira, com as avaliações e a recomendação entre aspas;
  - decisão da rainha, com a justificação;
  - ordens, entregas e fontes vazias;
  - erros a vermelho.
- **Para a demonstração:** ao avançar os turnos vê-se a cadeia relatório → conselho → decisão → ordem → entrega. Por exemplo, no turno 112 aparece o conselho "fonte_4: evitar".

**11. Início da evolução (seleção natural nas exploradoras).**
- **Mapa:** 50×50, com energia 100, 750 turnos e 14 fontes (12 pela densidade mais 2 extra).
- **Genes:** cada exploradora tem um gene, a visão, que começa em 1. Os genes não mudam durante a vida, só nas filhas.
- **Custo da visão:** ver mais longe gasta energia. Cada ponto de visão acima de 1 aumenta o gasto por passo em 25%, por isso há um compromisso entre ver longe e ir longe.
- **Seleção (a cada 150 turnos, em `colonia.py`):** cada exploradora é avaliada pela taxa de sucesso no período.
  - Quem fez menos de 2 saídas não é avaliada, para a sorte não pesar mais do que os genes.
  - Abaixo de 30%, morre.
  - Entre 30% e 60%, sobrevive igual.
  - A partir de 60%, sobrevive e gera uma filha.
- **Mutação:** cada gene da filha varia ±1 com probabilidade 30%, e a visão nunca desce abaixo de 1.
- **Extinção:** se não sobrar nenhuma exploradora, a colónia deixa de encontrar comida e fica registada a extinção.
- **Só as exploradoras evoluem:** o sucesso das trabalhadoras depende das ordens da rainha, não dos genes.
- **Log** (`logs/turnos.json`): cada exploradora tem `genes`, `geracao`, `mae` e as saídas do período. Cada colónia tem `n_exploradoras`, `visao_media` e `eventos` (nascimentos, mortes, extinção).
- **Visualizador:** quadro "Evolução" com população, visão média, geração máxima, nascimentos e mortes. Os nascimentos e mortes também aparecem no painel de mensagens. O raio de visão desenhado é o de cada formiga.

Resultado em 10 sementes (750 turnos):

| | Mínimo | Típico | Máximo |
|---|---|---|---|
| Exploradoras no fim (começam 2) | 2 | ~10 | 48 |
| Visão média no fim (começa 1) | 1.0 | ~1.25 | 1.5 |
| Saídas sem sucesso | 17% | ~45% | 65% |

- **Problema 1, população sem travão:** reproduzir não custa nada e não há limite, por isso numa semente as exploradoras chegaram a 48. Com muitas exploradoras a comida é encontrada mais depressa, a taxa de sucesso sobe, e mais formigas reproduzem-se. Ainda não existe o declínio que o PDF pede para colónias com pouca comida.
- **Problema 2, evolução da visão lenta:** há só 5 avaliações em 750 turnos, e a vantagem de ver mais é anulada em parte pelo custo em energia.

**12. Reproduzir custa comida.**
- **Regra:** cada filha gasta 5 unidades do stock da colónia (`CUSTO_FILHA`). Se o stock não chegar, a formiga com bom desempenho sobrevive mas não se reproduz, e fica registado o evento `sem_stock`.
- **Prioridade:** quando há pouco stock, reproduzem-se primeiro as exploradoras com maior taxa de sucesso.
- **Efeito:** o crescimento da população fica preso à comida que as trabalhadoras trazem. Uma colónia que encontra pouca comida deixa de crescer e vai perdendo exploradoras pelas mortes. É o declínio que o PDF pede.

Resultado em 10 sementes (750 turnos), comparado com a etapa 11:

| | Sem custo (etapa 11) | Com custo de 5 |
|---|---|---|
| População final máxima | 48 | 16 |
| População final típica | ~10 | ~10 |
| Colónias que se extinguiram | 0 | 1 (semente 2) |

- **Semente 2, extinção:** a população passou de 2 → 3 → 4 → 3 → 2 → 0. As exploradoras falhavam 65% das saídas, quase não se reproduziam e morreram todas.
- **Stock a zero:** em 4 sementes o stock terminou em 0. A reprodução está a gastar tudo o que entra, por isso agora o limite real são as trabalhadoras, que continuam fixas em 3.

**13. As trabalhadoras também crescem (e diminuem) com o stock.**
- **Sem genes:** o sucesso das trabalhadoras depende das ordens da rainha, por isso não são avaliadas pela taxa. A colónia ajusta o número delas pela **ocupação**, isto é, a fração dos turnos do período em que estiveram a trabalhar.
- **Regras (no fim de cada período, depois das exploradoras):**
  - ocupação acima de 70%: nasce 1 trabalhadora, que custa 5 de stock; se não houver stock, fica registado `sem_stock_trabalhadora`;
  - ocupação abaixo de 30%: morre 1 trabalhadora livre, ficando sempre pelo menos 1;
  - entre os dois limites, nada muda.
- **Prioridade:** as exploradoras pagam as filhas primeiro, e as trabalhadoras usam o stock que sobra.
- **Visualizador:** o quadro "Evolução" mostra também as trabalhadoras, e os nascimentos e mortes delas aparecem no painel.

Resultado em 10 sementes (750 turnos): as trabalhadoras passaram de 3 para 3–7 (em 6 sementes chegaram a 7) e as exploradoras ficaram entre 3 e 18. Nenhuma colónia se extinguiu desta vez. A semente 2, que antes se extinguia, agora chega a 14 exploradoras: com mais trabalhadoras entra mais comida.
- **Limitação:** as trabalhadoras estão quase sempre 100% ocupadas e só podem crescer 1 por período, por isso continuam a ser o gargalo.

**14. Três genes e gráficos da execução.**
- **Genes das exploradoras:** visão (começa em 1), velocidade (2 passos por turno) e energia (100). Fixos durante a vida.
- **Mutação na filha:** visão ±1, velocidade ±1, energia ±10, com mínimos de 1, 1 e 20.
- **Custos:**
  - cada ponto de visão ou de velocidade acima do inicial gasta +25% de energia por passo (abaixo do inicial, poupa);
  - cada 10 de energia acima de 100 encarece a filha em +1 de stock, porque o corpo é maior.
- **Gráficos** (`visualizador/graficos.html`, botão "📈 Gráficos da execução" no visualizador, usa Chart.js):
  - população;
  - taxa de sucesso por período;
  - stock e comida no mapa;
  - nascimentos e mortes;
  - média de cada gene ao longo do tempo;
  - distribuição final dos genes;
  - tabela por período.

**Experiência: a seleção decide sozinha?** Corremos 3000 turnos (20 períodos) em dois cenários, 5 sementes cada:

| Cenário | Exploradoras no fim | Visão | Velocidade | Energia |
|---|---|---|---|---|
| Abundante (42 fontes) | 42–66 | 1.1–1.3 | **1.2–1.4** (começou em 2) | 102–104 |
| Escasso (6 fontes) | **0 (extinta nas 5)** | – | – | – |

- **A seleção funciona:** no cenário abundante, as 5 sementes convergiram para formigas mais lentas. Ser lenta poupa energia e deixa ir mais longe, e ninguém fixou isso à mão.
- **Falha do critério:** a aptidão é a taxa de sucesso por saída. Uma formiga rápida faz mais saídas, mas isso não conta para a taxa, por isso a velocidade nunca é vantajosa e desce em qualquer cenário.
- **Escassez demasiado dura:** com 6 fontes, a colónia extingue-se antes de ter tempo de se adaptar.

**15. Aptidão = comida encontrada no período.**
- **Nova regra:** a aptidão de uma exploradora passou a ser o número de saídas com sucesso no período, e não a taxa por saída. Agora cada gene tem uma vantagem real e um custo:
  - velocidade: mais saídas;
  - visão: mais acertos;
  - energia: mais alcance.
- **Fim de cada período:**
  - 0 sucessos: morre;
  - 1 sucesso: sobrevive;
  - 2 ou mais sucessos: gera uma filha, se houver stock (as mais aptas primeiro).
- **Configuração:** `SUCESSOS_SOBREVIVER` e `SUCESSOS_REPRODUZIR` em `config.py`.

Experiência com 3000 turnos e 5 sementes por cenário. Os genes são as médias no fim; no início eram visão 1, velocidade 2 e energia 100.

| Cenário | Extintas | Visão | Velocidade | Energia |
|---|---|---|---|---|
| Abundante (42 fontes) | 0 de 5 | 1.2–1.9 | 2.0–2.5 | 104–114 |
| Normal (14 fontes) | 1 de 5 | 1.2–**4.0** | 2.0–3.0 | 115–125 |
| Escasso (9 fontes) | 3 de 5 | 1.5–2.1 | 2.2–3.5 | 117–**128** |

- **A velocidade já não desce sempre:** com a nova aptidão, sobe nos cenários normal e escasso.
- **A energia acompanha a escassez:** quanto mais rara a comida, maior a energia, ou seja, mais alcance. A seleção chegou a isto sozinha.
- **Estratégias diferentes no mesmo cenário:** no cenário normal, a semente 1 acabou com formigas de visão 4 e velocidade 2 ("as que veem"), e a semente 3 com visão 1.2 e velocidade 2.9 ("as que correm"). São "espécies" diferentes conforme a sorte das primeiras mutações.
- **Extinções precoces:** as colónias começam com só 2 exploradoras, por isso um período inicial sem comida pode extingui-las antes de evoluírem. No cenário escasso aconteceu em 3 de 5 sementes.
- **Cautela:** são só 5 sementes por cenário, e os números ainda têm muito ruído.

**16. Porque é que as colónias se extinguiam, e como resolver.** (Experiências de 3000 turnos, 5 sementes cada.)
- **4 exploradoras iniciais não resolveu:** no cenário normal extinguiram-se 2 de 5 colónias, e no escasso 4 de 5.
- **A causa:** as colónias extinguiam-se **com stock por gastar** (68 e 81 unidades). Uma exploradora com azar (3 saídas sem comida num período) morria logo. Com populações pequenas, alguns períodos maus seguidos chegavam para acabar com todas.
- **Teste 1, tolerância:** morrer só ao fim de **2 períodos seguidos** sem comida, como o PDF sugeria ("não usar a morte à primeira falha").
  - Resultado: **0 extinções em 15 colónias** nos três cenários (antes eram 6).
  - Os genes continuaram a divergir entre sementes (visão até 3, velocidade até 2.7).
- **Teste 2, ideia do André:** mais fontes e menos energia inicial, para a energia crescer por mutação.

| Tolerância | Fontes | Energia inicial | Extintas | Energia média no fim |
|---|---|---|---|---|
| 1 | 20 ou 28 | 50 | 5/5 | – |
| 2 | 28 | 50 | 4/5 | 68 (subiu) |
| 2 | 20 | 70 | 3/5 | 91 (subiu) |
| 2 | **28** | **70** | **1/5** | **80 (subiu)** |

- **A energia sobe mesmo:** quando a colónia sobrevive, a energia sobe por mutação, como o André previa.
- **Porque é que se extinguem:** é um ciclo de explosão e colapso (sobre-exploração). Com pouca energia, as exploradoras só chegam perto do ninho. Encontram muita comida e a população dispara (de 4 para 21 em 450 turnos). Depois esgotam a zona perto do ninho, e as fontes novas nascem em sítios aleatórios, quase sempre fora do alcance. A comida acaba antes de a mutação dar mais alcance (a energia só sobe 10 de cada vez, com 30% de probabilidade).
- **A melhor combinação** foi tolerância 2, 28 fontes e energia inicial 70: só 1 extinção em 5, e a energia subiu sozinha de 70 para 80.

**17. Configuração aplicada.**
- **Tolerância:** uma exploradora morre ao fim de 2 períodos seguidos sem comida (`PERIODOS_FALHADOS_MORTE = 2`). Depois do primeiro período sem comida fica "em risco", e isso aparece no painel.
- **Fontes:** 28 (1 por cada 100 células, mais 3).
- **Energia inicial:** 70 (1.4 × lado do mapa), por isso o alcance tem de ser conquistado pela evolução.
- **Exploradoras iniciais:** 4.
- **Em 750 turnos (10 sementes):**
  - nenhuma extinção;
  - as exploradoras crescem de 4 para 16–29;
  - entre 45% e 69% das saídas falham;
  - os genes mal se mexem (energia 68–72, visão 1.0–1.3).
- **Limitação:** 750 turnos são só 5 períodos, que é pouco para a evolução se notar. As diferenças entre cenários só aparecem a partir de cerca de 3000 turnos (20 períodos).

**18. Execuções de 3000 turnos por omissão.**
- **Duração:** `N_TURNOS = 20 × PERIODO`, ou seja, 20 avaliações. A execução demora cerca de 2 segundos.
- **Execução de demonstração (semente 1):** a evolução vê-se nos gráficos.

| Turno | Exploradoras | Trabalhadoras | Visão | Velocidade | Energia |
|---|---|---|---|---|---|
| 0 | 4 | 3 | 1.0 | 2.0 | 70 |
| 1500 | 21 | 6 | 1.19 | 1.48 | 79 |
| 3000 | 28 | 8 | **1.68** | **1.64** | **86** |

- **O que a colónia "aprendeu" por seleção:**
  - mais alcance (energia de 70 para 86);
  - ver mais (visão de 1 para 1.68);
  - andar mais devagar, que gasta menos energia por passo (velocidade de 2 para 1.64).
- **Log mais pesado:** o `turnos.json` tem cerca de 29 MB, já em formato compacto.
- **Visualizador:** passou a verificar só a data e o tamanho do ficheiro (pedido HEAD) e só descarrega o log quando ele muda. Antes descarregava-o inteiro a cada 2 segundos.

**19. Segunda colónia (competição só pela comida).**
- **Colónias:** A em (0,0) e B em (69,69), num mapa de 70×70. Começam iguais (4 exploradoras e 3 trabalhadoras, os mesmos genes).
- **Território inicial:** a energia inicial é igual ao lado do mapa (70), por isso cada colónia alcança 35 células, cerca de metade do mapa. No início cada uma tem o seu território e os dois quase não se tocam. O contacto só pode surgir quando a energia evolui e as populações crescem.
- **Fontes:** 52, a mesma densidade de antes, cerca de 14 no território de cada colónia.
- **Ordem sorteada:** em cada turno, a ordem em que as colónias jogam é sorteada, para nenhuma ter vantagem por jogar primeiro.
- **Medida do contacto, "fontes disputadas":** fontes encontradas ou recolhidas pelas duas colónias no mesmo período. Fica no log em `fontes_disputadas`, no fim de cada período.
- **Visualizador:**
  - cor por colónia (A azul, B laranja);
  - forma por papel (círculo = exploradora, quadrado = trabalhadora);
  - tabela por colónia.
- **Gráficos:** secção "Comparação entre colónias", com exploradoras, stock, os três genes e as fontes disputadas, cada um com as duas colónias lado a lado.

Resultado em 8 sementes (3000 turnos):
- **Início sem contacto:** no 1.º período há sempre 0 fontes disputadas. O contacto começa entre o 2.º e o 5.º período, como pretendido.
- **Contacto fraco:** depois disso há entre 0 e 4 fontes disputadas por período. A competição direta é pouca.
- **Explosão e colapso:** as populações crescem até cerca de 30 exploradoras e depois colapsam por volta do turno 1200. Cada colónia esgota o seu próprio território.
- **Extinções:** uma colónia extinguiu-se em 3 de 8 sementes, mas **com stock por gastar** (120, 122 e 39 unidades). A colónia não morre por ter perdido a competição, morre porque as exploradoras não encontram comida nova enquanto a comida guardada fica parada.

**20. Manutenção: as formigas comem.**
- **Regra:** no fim de cada período, cada formiga (exploradora ou trabalhadora) come 1 unidade de stock (`MANUTENCAO`).
- **Fome:** se a comida não chegar, as formigas que ficam sem comer morrem, alternando entre a exploradora menos apta e uma trabalhadora livre. Fica sempre pelo menos 1 trabalhadora.
- **Ordem no fim do período:** seleção → manutenção → reprodução com o que sobra → ajuste das trabalhadoras.
- **Visualizador e gráficos:** os eventos de fome aparecem no painel e as mortes por fome contam nos gráficos.

Medição com 6 sementes, 3000 turnos e 2 colónias:

| Manutenção | Fontes | Ambas vivas | Uma extinta | Ambas extintas | Fontes disputadas (total por execução) |
|---|---|---|---|---|---|
| 1 | 52 | 0 | 5 | 1 | 0–6 |
| 1 | **78** | **5** | **1** | **0** | 1–11 |
| 1 | 104 | 5 | 1 | 0 | 1–17 |
| 0.5 | 52 | 3 | 0 | 3 | 1–7 |
| 0.5 | 78 | 6 | 0 | 0 | 0–29 |
| 0.5 | 104 | 6 | 0 | 0 | 2–28 |

- **Configuração aplicada:** manutenção 1 e 78 fontes (1 por cada 65 células, mais 3).
- **Comida guardada:** já não fica parada, é consumida.
- **O problema que continua:** o contacto é fraco, cerca de 0 a 1 fonte disputada por período. As extinções vêm sobretudo da falta de comida no próprio território, não da competição com a outra colónia. As colónias ficam cada uma no seu canto, porque não há nada no centro que compense ir lá.

**21. Centro mais rico: a competição surge com a evolução.**
- **Regra:** cada fonte nova tem 40% de probabilidade de nascer numa zona central de 16×16 células (células 27 a 42), em vez de em qualquer sítio (`CENTRO_PROB`, `CENTRO_RAIO`).
- **Porque funciona:** a zona fica na fronteira do alcance inicial das duas colónias (35 células). Só uma parte da zona é alcançável no início.
- **Visualizador:** desenha a zona com um contorno verde tracejado. Vê-se a comida a acumular no centro enquanto as colónias ainda não lá chegam.

Comparação com 6 sementes e 3000 turnos (fontes disputadas somadas na 1.ª e na 2.ª metade):

| Centro | Ambas vivas | Uma extinta | Ambas extintas | Disputadas na 1.ª metade | Disputadas na 2.ª metade |
|---|---|---|---|---|---|
| sem centro | 3 | 2 | 1 | 0–3 | 0–5 |
| **40%, raio 8** | **6** | 0 | 0 | **0 em todas** | 0–6 |
| 60%, raio 8 | 6 | 0 | 0 | 0 em todas | 0–7 |
| 40%, raio 12 | 5 | 1 | 0 | 0–2 | 0–10 |

- **Configuração escolhida:** 40% e raio 8. Na 1.ª metade nunca há contacto, e o contacto só começa na 2.ª metade, como pretendido.

Execuções longas de 6000 turnos (40%, raio 8) mostram a narrativa completa:
- **O contacto cresce com o tempo.** Fontes disputadas por bloco de 1500 turnos:
  - semente 1: 0 → 6 → 8 → 8;
  - semente 5: 0 → 1 → 7 → 12.
- **Quem evolui mais alcance domina:**
  - semente 1: a colónia A chegou a energia 88 contra 70 da B, e tem 11 exploradoras contra 4;
  - semente 5: A com energia 94 contra 73, e 14 exploradoras contra 3;
  - semente 2: o inverso, B com energia 96 e 9 exploradoras contra 4.
- **Ainda sem exclusão completa:** em 6000 turnos nenhuma colónia foi eliminada pela outra. A dominância está a emergir, mas não chegou ao fim. Na semente 6 extinguiram-se as duas.

**22. A simulação acaba quando uma colónia se extingue.**
- **Fim:** com duas colónias, a simulação pára no turno em que uma fica sem exploradoras. O último registo do log tem `"fim": {"turno", "resultado", "vivas"}`. `N_TURNOS` passou a ser só um limite de segurança, 30 000 turnos.
- **Resultado em 10 sementes:** todas acabaram com uma vencedora, entre o turno 2700 e o 15 450 (a A venceu 4 vezes e a B 6). A ordem sorteada é justa.
- **A vencedora nem sempre é a que tem mais alcance:** na semente 1, a colónia A tinha mais energia (≈ 95 contra 80) e mais exploradoras quase até ao fim, mas colapsou de repente e a B venceu no turno 10 050.
- **Log mais leve:**
  - as fontes só são gravadas nos turnos em que mudam;
  - as fontes esgotadas saem do log;
  - cada formiga guarda só o id do achado e já não guarda a mãe, que fica no evento de nascimento.
  - Com isto, 10 050 turnos passaram de 82 MB para 50 MB.
  - O visualizador e os gráficos repetem as últimas fontes conhecidas nos turnos sem fontes.
- **Visualizador:**
  - o controlo passou para debaixo do mapa;
  - há novas velocidades "muito rápida" e "máxima";
  - o título mostra o resultado final, por exemplo "fim no turno 10050: vence a colónia B".

**23. Porque é que a colónia maior colapsou, e se a evolução é lenta.**
- **O colapso da A na semente 1:**
  - a A tinha cerca de 30 formigas (17 exploradoras e 13 trabalhadoras), contra 12 da B;
  - quando a comida do centro acabou (de 54 para 3 unidades), os sucessos da A caíram para 3 em 68 saídas;
  - a A não tinha reserva, porque o stock ia sempre todo para filhas e trabalhadoras;
  - em 2 períodos passou de 30 para 1 formiga. A B, mais pequena, aguentou-se.
  - É sobrecrescimento e colapso. Nunca faltou comida no mapa (havia sempre cerca de 430 unidades). Faltou comida **ao alcance**.
- **A energia evoluiu, o alcance não:**
  - a energia da A subiu de 70 para 95;
  - mas a A também evoluiu visão, que encarece cada passo (o custo por passo foi de 1.04 para 1.24);
  - o alcance efetivo (energia ÷ custo por passo ÷ 2) ficou entre 35 e 40 células;
  - no turno 9600, 385 das 430 unidades de comida estavam fora do alcance das duas colónias.
- **Experiência: a mutação mais rápida ajuda?** 8 sementes por variante.

| Variante | Fim (turno) | Alcance máximo atingido | Alcance da vencedora no fim |
|---|---|---|---|
| Atual (energia ±10, 30%, período 150) | 4200–15 450 | 37–52 | 37–47 |
| **Energia ±20** | 4650–27 000 | **47–60** | 36–57 |
| Probabilidade de mutação 50% | 4950–10 200 | 41–60 | 36–51 |
| Período de 100 turnos | 1100–6200 | 35–47 | 33–39 |

- **Com energia ±20:** o alcance chega mais longe (até 60 células) e as colónias resistem mais tempo, porque a simulação dura mais. Confirma a intuição do André.
- **Com períodos de 100 turnos:** é pior. As formigas fazem menos saídas em cada período, morrem mais por azar e a simulação acaba depressa.
- **O alcance volta a descer no fim:** uma filha com mais energia custa mais stock. Em tempo de fome reproduzem-se as linhagens baratas, por isso o alcance desce outra vez.

**24. Energia ±20 aplicada, e o teste "visão sem custo".**
- **Configuração aplicada:** a energia passa a mutar ±20 (`PASSO_MUTACAO`). A probabilidade de mutação passou a poder ser diferente para cada gene (`PROB_MUTACAO` é agora um dicionário), mas por omissão continua 30% para todos.
- **Semente 1 com ±20:** a simulação dura 21 600 turnos (vence a A) e a energia das duas colónias chega a cerca de 140. O log tem 167 MB, mas o visualizador e os gráficos carregam-no em 1 a 2 segundos.
- **Ideia do André:** tirar o custo da visão e tornar a mutação dela rara (10%). Comparação com 6 sementes:

| | Com custo (atual) | Sem custo, mutação 10% |
|---|---|---|
| Duração (turnos) | 4650–21 600 (média ≈ 12 000) | 4650–13 650 (média ≈ 8600) |
| Alcance da vencedora no fim | 36–48 (média ≈ 43) | 33–59 (média ≈ 47) |
| Visão da vencedora no fim | 1.0–2.9 | 1.0–2.8 |
| Energia da vencedora no fim | 80–142 | 65–115 |

- **Com custo:** a visão e a energia evoluem juntas. A visão sobe e a energia sobe para pagar o custo (até 142). A competição dura mais tempo.
- **Sem custo:** o alcance final é ligeiramente maior, mas a energia evolui menos, porque já não precisa de compensar. A visão quase não se mexe, porque a mutação é rara, e a competição acaba mais cedo.
- **Conclusão:** a diferença no alcance é pequena e dentro do ruído de 6 sementes. Com custo há um compromisso real entre os genes, que é o que permite cenários diferentes darem "espécies" diferentes.

**25. Sem zona central, visão sem custo, mapa 50×50.**
- **O que mudou (decisão do André):**
  - zona central desligada (`CENTRO_PROB = 0`): as fontes voltam a nascer uniformemente em todo o mapa;
  - visão sem custo (`CUSTO_VISAO = 0`), com a mutação da visão rara (10%);
  - mapa 50×50, com 41 fontes, energia inicial 50 (alcance de 25) e os ninhos em (0,0) e (49,49).
- **Exploração de todo o mapa:** nas execuções longas, cada quadrante dá entre 21% e 30% da comida recolhida, incluindo os cantos que antes ficavam esquecidos.
- **Problema, colapsos precoces:** em 3 de 8 sementes uma colónia cresce até cerca de 12 exploradoras e extingue-se antes do turno 1500. No arranque só alcança 25 células (cerca de 11 fontes), esgota-as e morre antes de a evolução lhe dar mais alcance.
- **Testada uma reserva de stock** (`RESERVA_PERIODOS`): a colónia só gasta em crescimento o que excede N períodos de manutenção. 8 sementes cada:

| Reserva | Com vencedora | Colapsos antes do turno 2000 | Sem vencedora em 30 000 turnos |
|---|---|---|---|
| 0 | 8/8 | 3 | 0 |
| 1 período | 7/8 | 2 | 1 |
| 2 períodos | 3/8 | 2 | 4 |

- **Resultado:** a reserva não evita os colapsos precoces, porque estes vêm de vários períodos seguidos sem encontrar comida. Com 2 períodos de reserva as colónias tornam-se quase imortais e perde-se o fim da competição. Fica desligada (`RESERVA_PERIODOS = 0`).

**26. Reprodução reformulada: gerações por ciclos de 50 turnos.**
- **No fim de cada ciclo (`PERIODO = 50`), por esta ordem:**
  1. **Seleção:** morre a exploradora com menos de 20% de sucesso nas suas **últimas 5 saídas**. Quem ainda não fez 3 saídas não é avaliada.
  2. **Manutenção:** todas comem. O consumo por turno é o mesmo de antes, ⅓ de unidade por formiga em cada ciclo. Sem comida há mortes por fome.
  3. **Geração seguinte:** as sobreviventes passam à geração seguinte e cada gene pode variar (energia ±10 e velocidade ±1, com 30% de probabilidade; visão ±1, com 10%).
  4. **Reprodução:** acima de 50% de sucesso, há 30% de probabilidade de nascer +1 filha, paga com stock.
  5. **Trabalhadoras:** ajustam-se pela ocupação.
- **Porquê as últimas 5 saídas:** num ciclo de 50 turnos cada exploradora só faz 1 ou 2 saídas, por isso a taxa de um só ciclo seria quase sempre 0% ou 100%.
- **Bug encontrado e corrigido:** com ciclos curtos, no turno 50 o stock ainda estava a 0 e as colónias morriam à fome antes de recolherem a primeira comida. Agora cada colónia começa com 10 de stock (`STOCK_INICIAL`).
- **Comida:** subiu para 60 fontes, para as duas colónias crescerem no início. Com 41 fontes não cresciam. Com energia inicial 70 a competição acabava depressa de mais.
- **Resultado em 10 sementes:**
  - em 8 delas as duas colónias crescem até 30–58 exploradoras e a energia evolui de 50 até 80–159;
  - uma vence entre o turno 2900 e o 9750;
  - nas outras 2 o fim chega cedo (turnos 400 e 900).
- **Demonstração (semente 1), a B vence no turno 9750:**
  - as duas colónias crescem até cerca de 25–30 exploradoras;
  - a B evolui energia (de 69 para 144) e a A fica parada (cerca de 70);
  - a B passa a dominar e a A declina até se extinguir;
  - as fontes disputadas somam 20–74 por cada 1000 turnos, por isso a competição é real.
- **Log:** 126 MB, porque há mais formigas.
- **Visualizador:** as mutações deixaram de aparecer no painel de mensagens (eram demasiadas) e passaram a contar no quadro "Evolução".

**27. A visão sobe cada vez mais devagar.**
- **Regra:** a probabilidade de a visão aumentar +1 num ciclo depende do nível atual: 10% (de 1 para 2), 8%, 7%, 6%, 5,5%, 5%, e depois desce 0,5% por nível até um mínimo de 1% (`PROB_AUMENTO_VISAO`). A probabilidade de perder 1 de visão é fixa em 5% (`PROB_DIMINUIR_VISAO`).
- **Resultado em 10 sementes:** 9 seguem o padrão de crescer, competir e haver uma vencedora, entre os turnos 2150 e 6050. 1 acaba cedo, no turno 650.
- **Demonstração (semente 1):** a A vence no turno 2150. A visão média subiu de 1 para cerca de 4 nas duas colónias em 2000 turnos.
- **Efeito não intencional:** até à visão 6, subir (10–5,5%) é mais provável do que descer (5%). A visão sobe mesmo sem vantagem, só por mutação, e o equilíbrio fica por volta da visão 6, onde as duas probabilidades se igualam. Nos eventos da demonstração, de 2 para 3 aconteceu 35 vezes e de 3 para 2 só 22.

**28. Fim dos relatórios repetidos, e uma fórmula para a visão.**
- **Problema observado pelo André:** uma exploradora ficava presa entre o ninho e uma fonte próxima. O radar via sempre a mesma comida, por isso ela voltava ao ninho, reportava, saía e via-a outra vez, até a fonte se esgotar.
  - Medição: **48% dos relatórios eram repetidos** (a mesma formiga a reportar a mesma fonte). No pior caso, 35 vezes a mesma fonte.
- **Correção:** cada exploradora guarda as fontes que já reportou (`reportadas`) e ignora-as. Continua a explorar até encontrar comida nova.
  - Relatórios repetidos: **0**.
  - Efeito secundário importante: os colapsos precoces desapareceram. **10 de 10 sementes** seguem o padrão de crescer, competir e haver uma vencedora, entre os turnos 2000 e 4500. Antes eram 9 de 10, com fins no turno 650. As formigas presas contavam como "bem-sucedidas" mas não traziam informação nova, e a colónia não explorava.
- **Fórmula da visão (rendimentos decrescentes, como nos jogos):**
  - **P(subir) = 10% ÷ (1 + 0,2 × (visão − 1))**, configurável em `VISAO_P_BASE` e `VISAO_K`;
  - valores: visão 1 → 10%, 2 → 8,3%, 3 → 7,1%, 4 → 6,3%, 5 → 5,6%, 6 → 5%, 8 → 4,2%, 10 → 3,6%, 20 → 2,1%;
  - a probabilidade de descer continua fixa em 5%. Até à visão 6 a mutação empurra para cima, e acima disso só a seleção mantém a visão.
- **Demonstração (semente 1):** a B vence no turno 3800. No turno 2000 as duas colónias tinham cerca de 25 exploradoras, visão de cerca de 3,2 a 3,6 e energia de cerca de 85 a 93.

**29. Eficiência, trabalhadoras com genes, e a rainha repõe exploradoras.**
- **Eficiência:** quando uma mutação melhora a visão, a velocidade ou a energia de uma exploradora, há 25% de probabilidade (`PROB_EFICIENCIA`) de a melhoria ser "eficiente" e custar **metade** (`DESCONTO_EFICIENCIA`). Passa às filhas.
  - Na primeira versão a melhoria eficiente custava 0. Ao longo de centenas de gerações as formigas acumulavam níveis grátis, os custos desapareciam e os genes disparavam (visão até 10, energia até 180). Com metade do custo há sempre um compromisso.
- **Visão:** voltou a ter custo, +25% de energia por passo e por nível. Sem custo era sempre vantajosa e subia sem parar.
- **Descida simétrica:** a visão desce com a mesma probabilidade com que sobe, pela fórmula. A mutação não a empurra; só a seleção a faz subir.
- **Trabalhadoras com genes:** têm o gene velocidade (1 a 3 células por turno) e mutam a cada ciclo.
  - A aptidão é a comida entregue no ciclo. As novas trabalhadoras herdam da que mais entregou, e quando sai uma é a que menos entregou.
  - Ser mais rápida faz comer mais (+50% por nível).
  - Sem limite, a velocidade subia até 13–30 células por turno. A razão: o custo é pago pela colónia, e a seleção individual só via a vantagem. O máximo de 3 é um limite físico (uma formiga carregada não corre indefinidamente).
- **A rainha repõe exploradoras:** se a colónia ficar com menos de 2 exploradoras e tiver stock para as pagar, a rainha "põe ovos" (filhas da melhor sobrevivente, ou com os genes iniciais).
  - **Porquê:** a regra "não reportar a mesma fonte" fazia as exploradoras falharem 5 saídas seguidas quando já tinham reportado tudo à volta do ninho. Morriam por seleção e a colónia extinguia-se **com 34 de stock por gastar**.
  - Agora uma colónia só se extingue quando a comida acaba.
- **Resultado em 10 sementes:**
  - **0 extinções precoces**, e todas acabam com vencedora entre os turnos 3450 e 16 450;
  - velocidade das trabalhadoras entre 1,6 e 3;
  - visão das exploradoras entre 2,7 e 5,7 (até 8,8 numa execução de 16 450 turnos);
  - energia entre 105 e 190.
- **Demonstração (semente 1):** no turno 3000 a B tinha 83 exploradoras contra 13 da A, e mesmo assim **a A venceu no turno 5900**. A B cresceu tanto que esgotou a comida e colapsou, enquanto a A, mais pequena e com mais visão e energia, resistiu.
- **Log:** 169 MB.

**30. Procura do "sweet spot" e estado final.**
- **Método:** criámos `experimentos.py`, que corre cada configuração candidata em 16 sementes (em paralelo) e mede cada execução contra os objetivos do projeto:
  - sem extinção precoce e com uma vencedora;
  - duração entre 3000 e 10 000 turnos;
  - todos os quadrantes explorados (cada um com pelo menos 15% da comida recolhida);
  - contacto a crescer ao longo da execução;
  - visão ≤ 5;
  - 35–55% de saídas sem sucesso;
  - justiça entre A e B.
- **Bug no próprio script, encontrado e corrigido:** os processos eram reutilizados e os parâmetros de uma candidata "contaminavam" a seguinte. Agora cada execução recarrega o `config.py`. Os resultados das duas primeiras rondas foram deitados fora e repetidos.
- **Ronda 3 (configurações limpas):**
  - a configuração de partida cumpria tudo em 6/16;
  - o problema de fundo eram os **impasses**: duas colónias equilibradas chegavam a 16 000–26 000 turnos, com logs enormes e a visão a subir com o tempo;
  - a **escassez progressiva** (o mundo empobrece de 60 para 35 fontes até ao turno 6000) acabou com os impasses: fim até cerca de 10 600, 0 precoces, contacto a crescer em 16/16.
- **Ronda 4 (travar a visão sobre essa base):**
  - tirar a eficiência da visão piorou (3/16);
  - um custo de 25% deixou a visão subir (11/16 acima de 5);
  - **visão rara (5%) com custo de 35%** foi a melhor: 8/16 cumprem tudo, 0 precoces, visão média máxima 4,3.
  - É o estado final, e foi confirmado a correr o `config.py` final (resultados idênticos).
- **Modo LLM revisto para duas colónias:**
  - **Primeiro teste:** 82% das decisões da rainha LLM eram rejeitadas. Com dezenas de fontes conhecidas, o modelo seguia o conselho de enviar trabalhadoras para todas as fontes "boas" e excedia as livres (por exemplo, 10 quando havia 3). Além disso, 300 turnos demoravam 19 minutos.
  - **Correções:**
    - o resumo para o modelo leva só as 8 fontes com comida mais próximas (`LLM_MAX_FONTES`);
    - tem o limite explícito `maximo_a_enviar`;
    - a rainha LLM decide no máximo a cada 10 turnos (`LLM_INTERVALO`).
  - **Resultado:** **70% de decisões válidas** (33/47) e 300 turnos em cerca de 5,5 minutos. O erro que resta é sempre o mesmo ("mais trabalhadoras do que as livres") e é apanhado pela validação. É o caso de falha principal para a defesa.
  - **Duração por variável:** `N_TURNOS` passou a poder ser dado na linha de comandos (`RAINHA=llm N_TURNOS=300 py main.py`).
- **Limitações conhecidas:**
  - numa das 16 sementes extinguiram-se as duas colónias (turno 2850);
  - 3/16 execuções passam dos 10 000 turnos;
  - o log de uma execução completa tem cerca de 130–155 MB;
  - em execuções longas a eficiência ainda se acumula devagar.

**31. Revisão do código: redundâncias e código desnecessário.**
- **Retirado:**
  - **funcionalidades testadas e rejeitadas que tinham ficado no código:** a zona central (`CENTRO_*`, desligada desde a etapa 25) e a reserva de stock (`RESERVA_PERIODOS`, sempre 0);
  - **campos que já ninguém usava:** `falhadas_seguidas` (substituído pela janela das últimas 5 saídas), `taxa_periodo`, `periodo_ok/ko`;
  - **outros restos:** `Mundo.dentro()`, `import random` em `mundo.py`, `import math` em `colonia.py`;
  - **no visualizador:** os casos de eventos que já não existem (`sobrevive`, `nao_avaliada`, `em_risco`), o desenho da zona central e o estado `a_recolher`.
- **Duplicação:** a criação de uma exploradora pela rainha ("postura") repetia o `_nascer`; agora usa-o.
- **Comentários corrigidos:**
  - os genes já não são "fixos durante a vida" (mudam a cada ciclo);
  - as trabalhadoras têm genes;
  - a eficiência custa metade, não zero;
  - os valores da fórmula da visão estavam desatualizados;
  - a numeração dos passos da avaliação.
- **Ineficiências:**
  - `mundo.fontes` guardava todas as fontes que alguma vez existiram (milhares no fim), e cada exploradora percorria-as a cada passo. Agora guarda só as ativas, com um índice por id para as trabalhadoras que vão a caminho de uma fonte esgotada.
  - No visualizador, a cor de cada uma das 2500 células era lida ao CSS em cada fotograma; agora é lida uma vez. Cada fotograma demora cerca de 3 ms.
- **Visualizador:** a coluna "período" da tabela de formigas passou a "últimas 5" (✓/✗), que é exatamente o que a seleção usa.
- **Verificação:**
  - as limpezas que não mexem no acaso foram confirmadas com resultado **idêntico** (semente 3: mesmo turno final, mesmos contadores);
  - tirar a zona central removeu um sorteio que acontecia em cada nascimento de fonte, por isso as sementes passaram a dar simulações diferentes;
  - por isso voltámos a correr o `experimentos.py`: 7/16 cumprem tudo, 0 precoces, 16/16 com vencedora (antes 8/16, 0, 15/16), o que é equivalente dentro do ruído de 16 sementes;
  - a semente 3 continua a cumprir tudo e continua a ser a demonstração;
  - o modo LLM foi testado depois da limpeza: 4/4 decisões válidas em 30 turnos.
- **Fora do âmbito:** a pasta `casa_tiny_glade/` (scripts de Blender) não pertence a este projeto e não foi alterada.

## Casos de falha (já testados com um modelo simulado)
- **Resposta inválida do modelo:** fonte inexistente, mais trabalhadoras do que as livres, ou texto que não é JSON. A validação rejeita, a colónia mantém as ordens e o erro fica em `logs/mensagens.json`.
- **Ollama desligado:** o erro é registado uma vez e a rainha deixa de insistir. A colónia fica parada: as exploradoras encontram comida, mas ninguém a recolhe.

- **Erro de raciocínio do modelo real:** o modelo envia trabalhadoras para fontes com quantidade estimada 0. Está descrito na etapa 8.

- **O modelo real pediu mais trabalhadoras do que as livres:** a validação rejeitou a resposta. Está descrito na etapa 9.

## O que falta
- Objetivo final: duas colónias, reprodução com mutação, seleção e extinção da mais fraca, e renderização em Blender.
