"""Uma colónia = um ninho com a sua rainha, exploradoras, trabalhadoras, stock e contadores.
Juntar outro ninho é acrescentar uma linha a config.COLONIAS; o resto do código não muda."""
import config
from formigas import Exploradora, Trabalhadora, custo_filha
from rainha import RainhaRegras, RainhaLLM, validar
from conselheira import Conselheira


def prob_aumento_visao(v):
    """Probabilidade de a visão subir de v para v+1 (rendimentos decrescentes):
    P = VISAO_P_BASE / (1 + VISAO_K * (v - 1))  ->  com 5%: 5%, 4.2%, 3.6%, 3.1%, 2.8%, 2.5%, ..."""
    return config.VISAO_P_BASE / (1 + config.VISAO_K * (v - 1))


class Colonia:
    def __init__(self, nome, ninho, mundo, rng, mensagens):
        self.nome, self.ninho, self.mundo = nome, tuple(ninho), mundo
        self.mensagens = mensagens            # registo partilhado por todas as colónias
        self.contadores = {"saidas_com_sucesso": 0, "saidas_sem_sucesso": 0}
        self.stock = config.STOCK_INICIAL
        self.turno_atual = 0
        Rainha = RainhaLLM if config.RAINHA == "llm" else RainhaRegras   # a única peça que muda
        self.rainha = Rainha(self.ninho)
        # a conselheira só faz sentido com a rainha LLM (a rainha por regras não lê conselhos)
        self.conselheira = Conselheira() if config.RAINHA == "llm" and config.CONSELHEIRA else None
        self._ultima_consulta = 0    # índice em self.mensagens a partir do qual há acontecimentos novos
        self.rng = rng
        self.exploradoras = [Exploradora(f"{nome}_expl_{i}", self, mundo, rng)
                             for i in range(1, config.N_EXPLORADORAS + 1)]
        self._n_expl = config.N_EXPLORADORAS   # para dar ids novos às filhas
        self._n_trab = config.N_TRABALHADORAS
        self.eventos = []                       # nascimentos/mortes deste turno (vão para o log de turnos)
        self.extinta = False                    # sem exploradoras: a colónia deixa de encontrar comida
        self.trabalhadoras = [Trabalhadora(f"{nome}_trab_{i}", self, mundo)
                              for i in range(1, config.N_TRABALHADORAS + 1)]

    @property
    def formigas(self):
        return self.exploradoras + self.trabalhadoras

    def enviar(self, de, para, tipo, conteudo):
        """Regista a mensagem; se for para a rainha desta colónia, entrega-a."""
        msg = {"turno": self.turno_atual, "colonia": self.nome, "de": de, "para": para,
               "tipo": tipo, "conteudo": conteudo}
        self.mensagens.append(msg)
        if para == "rainha":
            self.rainha.receber(self.turno_atual, msg)

    def turno(self, t):
        self.turno_atual = t
        self.eventos = []
        for e in self.exploradoras:
            e.turno(self)
        # a rainha decide com o que sabe (relatórios); depois as trabalhadoras agem
        resumo = self.rainha.resumo(t, self.trabalhadoras, self.stock)
        if self.rainha.deve_decidir(resumo):
            if self.conselheira:
                resumo = self._pedir_conselho(resumo)
            resposta = self.rainha.decidir(resumo)
            atrib, erro = validar(resposta, resumo)
            if erro:
                self.enviar("rainha", "sistema", "erro_validacao", {"erro": erro, "resposta": resposta})
            elif atrib:
                self.enviar("rainha", "trabalhadoras", "decisao",
                            {"atribuicoes": atrib, "justificacao": resposta.get("justificacao", "")})
                livres = [w for w in self.trabalhadoras if w.estado == "livre"]
                for fonte_id, n in atrib.items():
                    for _ in range(n):
                        w = livres.pop(0)
                        w.atribuir(fonte_id)
                        self.enviar("rainha", w.id, "ordem", {"fonte": fonte_id})
        for w in self.trabalhadoras:
            w.turno(self)
        if config.EVOLUCAO and t % config.PERIODO == 0:
            self.avaliar()

    def avaliar(self):
        """Fim de um ciclo (uma geração). Taxa = sucesso nas últimas JANELA_SAIDAS saídas.
        1) seleção: taxa < TAXA_MORTE -> morre
        2) manutenção: todas comem; sem comida há mortes por fome
        3) as sobreviventes passam à geração seguinte: os genes podem variar (mutação)
        4) reprodução: taxa > TAXA_REPRODUCAO -> PROB_REPRODUCAO de gerar +1 filha (paga com stock)
        5) a rainha repõe exploradoras se houver menos de MIN_EXPLORADORAS
        6) ajuste das trabalhadoras."""
        # 1) seleção (só avalia quem já tem SAIDAS_MIN_AVALIAR saídas: as novas ainda não tiveram hipótese)
        sobreviventes = []
        for e in self.exploradoras:
            taxa, n = e.taxa_janela()
            e.base_evento = {"id": e.id, "genes": dict(e.genes), "saidas": n,
                             "sucessos": sum(e.historico), "taxa": taxa if taxa is None else round(taxa, 2)}
            if n >= config.SAIDAS_MIN_AVALIAR and taxa < config.TAXA_MORTE:
                self.eventos.append({**e.base_evento, "resultado": "morte"})
            else:
                sobreviventes.append(e)
        self.exploradoras = sobreviventes

        # 2) manutenção
        self._manutencao()

        # 3) geração seguinte: os genes das sobreviventes podem mudar
        for e in self.exploradoras:
            novos = self._mutar(e.genes)
            if novos != e.genes:
                self.eventos.append({"id": e.id, "resultado": "mutacao", "de": dict(e.genes), "para": novos})
                e.mudar_genes(novos)
            e.geracao += 1

        # 4) reprodução: as mais aptas primeiro (se o stock não chegar para todas)
        filhas = []
        for e in sorted(self.exploradoras, key=lambda e: -(e.taxa_janela()[0] or 0)):
            taxa, n = e.taxa_janela()
            if n < config.SAIDAS_MIN_AVALIAR or taxa <= config.TAXA_REPRODUCAO:
                continue
            if self.rng.random() >= config.PROB_REPRODUCAO:
                continue
            genes = self._mutar(e.genes)          # primeiro os genes: o custo depende deles
            custo = custo_filha(genes)
            if self.stock < custo:
                self.eventos.append({**e.base_evento, "resultado": "sem_stock", "stock": round(self.stock, 1), "custo": custo})
                continue
            self.stock -= custo                   # criar uma filha gasta comida da colónia
            filha = self._nascer(e, genes)
            filhas.append(filha)
            self.eventos.append({**e.base_evento, "resultado": "reproduz", "filha": filha.id,
                                 "genes_filha": dict(filha.genes), "custo": custo})
        self.exploradoras += filhas

        # 5) a rainha repõe exploradoras: com menos de MIN_EXPLORADORAS e stock para as pagar, "põe ovos"
        #    (filhas da melhor sobrevivente, ou com os genes iniciais se não sobrar nenhuma). Assim a colónia
        #    só se extingue quando já não tem comida — não por azar com a despensa cheia.
        while len(self.exploradoras) < config.MIN_EXPLORADORAS:
            mae = max(self.exploradoras, key=lambda e: e.taxa_janela()[0] or 0) if self.exploradoras else None
            genes = self._mutar(mae.genes) if mae else dict(config.GENES_INICIAIS)
            custo = custo_filha(genes)
            if self.stock < custo:
                break
            self.stock -= custo
            nova = self._nascer(mae, genes)
            self.exploradoras.append(nova)
            self.eventos.append({"resultado": "postura", "id": nova.id, "mae": nova.mae,
                                 "genes": dict(genes), "custo": custo})

        # 6) trabalhadoras
        self._ajustar_trabalhadoras()
        if not self.exploradoras and not self.extinta:
            self.extinta = True
            self.eventos.append({"resultado": "extincao", "detalhe": "a colónia ficou sem exploradoras"})

    def _manutencao(self):
        """Cada formiga come por ciclo: exploradoras MANUTENCAO; trabalhadoras MANUTENCAO x (custo da velocidade).
        Se faltar comida, morrem à fome (alternando: a exploradora menos apta, depois a trabalhadora livre que
        menos entregou) até o que falta estar coberto. Fica sempre pelo menos 1 trabalhadora."""
        consumo = (config.MANUTENCAO * len(self.exploradoras)
                   + sum(w.custo_manutencao() for w in self.trabalhadoras))
        if self.stock >= consumo:
            self.stock -= consumo
            self.eventos.append({"resultado": "manutencao", "consumo": round(consumo, 1), "stock": round(self.stock, 1)})
            return
        falta = consumo - self.stock
        self.stock = 0
        expl = sorted(self.exploradoras, key=lambda e: e.taxa_janela()[0] or 0)          # menos aptas primeiro
        trab = sorted(self.trabalhadoras, key=lambda w: (w.estado != "livre", w.entregas))   # livres e fracas primeiro
        mortas, vez_expl = [], True
        while falta > 1e-9 and (expl or len(trab) > 1):
            if (vez_expl and expl) or len(trab) <= 1:
                f = expl.pop(0); self.exploradoras.remove(f); falta -= config.MANUTENCAO
            else:
                f = trab.pop(0); self.trabalhadoras.remove(f); falta -= f.custo_manutencao()
            mortas.append(f.id); vez_expl = not vez_expl
        self.eventos.append({"resultado": "fome", "consumo": round(consumo, 1), "mortas": mortas})

    def _ajustar_trabalhadoras(self):
        """Depois das exploradoras. Nº de trabalhadoras pela ocupação; QUEM nasce/sai pela aptidão (entregas):
        - ocupação alta: nasce 1, filha (com mutação) da que mais entregou no ciclo (se houver stock);
        - ocupação baixa: sai a trabalhadora livre que menos entregou (fica sempre pelo menos 1);
        - todas as que ficam passam à geração seguinte (genes podem mudar)."""
        ocupacao = sum(w.turnos_ocupada for w in self.trabalhadoras) / (len(self.trabalhadoras) * config.PERIODO)
        base = {"tipo": "trabalhadora", "ocupacao": round(ocupacao, 2), "n": len(self.trabalhadoras)}
        if ocupacao > config.OCUPACAO_CRESCER:
            if self.stock >= config.CUSTO_TRABALHADORA:
                mae = max(self.trabalhadoras, key=lambda w: w.entregas)
                self.stock -= config.CUSTO_TRABALHADORA
                self._n_trab += 1
                nova = Trabalhadora(f"{self.nome}_trab_{self._n_trab}", self, self.mundo,
                                    genes=self._mutar(mae.genes, "trabalhadora"), geracao=mae.geracao + 1)
                self.trabalhadoras.append(nova)
                self.eventos.append({**base, "resultado": "nova_trabalhadora", "id": nova.id, "mae": mae.id,
                                     "entregas_mae": mae.entregas, "genes": dict(nova.genes)})
            else:
                self.eventos.append({**base, "resultado": "sem_stock_trabalhadora", "stock": round(self.stock, 1)})
        elif ocupacao < config.OCUPACAO_REDUZIR and len(self.trabalhadoras) > 1:
            livres = [w for w in self.trabalhadoras if w.estado == "livre"]
            if livres:
                sai = min(livres, key=lambda w: w.entregas)
                self.trabalhadoras.remove(sai)
                self.eventos.append({**base, "resultado": "morte_trabalhadora", "id": sai.id, "entregas": sai.entregas})
        for w in self.trabalhadoras:
            novos = self._mutar(w.genes, "trabalhadora")
            if novos != w.genes:
                self.eventos.append({"id": w.id, "resultado": "mutacao", "de": dict(w.genes), "para": novos})
                w.mudar_genes(novos)
            w.geracao += 1
            w.turnos_ocupada = 0
            w.entregas = 0

    def _mutar(self, genes_mae, tipo="exploradora"):
        """Genes da geração seguinte: cópia; cada gene pode variar.
        - visão: sobe com prob. P(v) (rendimentos decrescentes) e desce com a MESMA prob. -> a mutação não empurra
          a visão para lado nenhum; só a seleção a faz subir.
        - restantes genes: ±PASSO com prob. PROB (trabalhadoras limitadas a MAXIMO_GENE_TRAB).
        Eficiência (só exploradoras): uma melhoria tem PROB_EFICIENCIA de custar só metade (fica registada em
        gratis_<gene> e é herdada). Se o gene descer, perde primeiro os níveis eficientes."""
        if tipo == "exploradora":
            ini, passo, minimo, prob = (config.GENES_INICIAIS, config.PASSO_MUTACAO,
                                        config.MINIMO_GENE, config.PROB_MUTACAO)
        else:
            ini, passo, minimo, prob = (config.GENES_TRAB_INICIAIS, config.PASSO_MUTACAO_TRAB,
                                        config.MINIMO_GENE_TRAB, config.PROB_MUTACAO_TRAB)
        genes = dict(genes_mae)
        for g in ini:
            v = novo = genes_mae[g]
            if g == "visao":
                p, r = prob_aumento_visao(v), self.rng.random()
                if r < p:
                    novo = v + 1
                elif r < 2 * p:
                    novo = max(minimo[g], v - 1)
            elif self.rng.random() < prob[g]:
                novo = max(minimo[g], v + self.rng.choice((-1, 1)) * passo[g])
                if tipo != "exploradora":
                    novo = min(config.MAXIMO_GENE_TRAB[g], novo)
            if novo != v and tipo == "exploradora" and g in config.GENES_COM_EFICIENCIA:
                chave = "gratis_" + g
                gratis = genes.get(chave, 0)
                if novo > v and self.rng.random() < config.PROB_EFICIENCIA:
                    gratis += novo - v                           # melhoria eficiente: custa metade
                genes[chave] = min(gratis, max(0, novo - ini[g]))   # nunca mais grátis do que o ganho
            genes[g] = novo
        return genes

    def _nascer(self, mae, genes):
        """Nova exploradora (filha de 'mae', ou sem mãe quando a rainha recomeça com os genes iniciais)."""
        self._n_expl += 1
        return Exploradora(f"{self.nome}_expl_{self._n_expl}", self, self.mundo, self.rng, genes=genes,
                           geracao=mae.geracao + 1 if mae else 0, mae=mae.id if mae else None)

    def _pedir_conselho(self, resumo):
        """Hand-off conselheira -> rainha: o conselho é registado e acrescentado ao resumo da rainha."""
        tipos = ("relatorio", "entrega", "fonte_esgotada")
        acontecimentos = [{"turno": m["turno"], "de": m["de"], "tipo": m["tipo"], "conteudo": m["conteudo"]}
                          for m in self.mensagens[self._ultima_consulta:]
                          if m["colonia"] == self.nome and m["tipo"] in tipos][-10:]
        self._ultima_consulta = len(self.mensagens)
        conselho, erro = self.conselheira.aconselhar(resumo, acontecimentos)
        if erro:   # sem conselho válido, a rainha decide sozinha
            self.enviar("conselheira", "sistema", "erro_conselho", {"erro": erro})
            return resumo
        self.enviar("conselheira", "rainha", "conselho", conselho)
        return {**resumo, "conselho": conselho}

    def estado_log(self):
        n = len(self.exploradoras)
        medias = {g: round(sum(e.genes[g] for e in self.exploradoras) / n, 2) for g in config.GENES_INICIAIS} if n else None
        return {"stock": round(self.stock, 1), "contadores": dict(self.contadores),
                "n_exploradoras": n, "n_trabalhadoras": len(self.trabalhadoras),
                "genes_medios": medias,
                "trab_velocidade_media": round(sum(w.genes["velocidade"] for w in self.trabalhadoras) / len(self.trabalhadoras), 2) if self.trabalhadoras else None,
                "eventos": self.eventos}
