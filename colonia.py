"""Uma colónia num turno: as exploradoras andam, a rainha decide (aconselhada, no modo LLM) e as trabalhadoras
cumprem. Todas as mensagens entre agentes passam por enviar() e ficam registadas."""
import config as C
import conselheira
import evolucao
from formigas import Exploradora, Trabalhadora
from rainha import RainhaLLM, RainhaRegras, validar


class Colonia:
    def __init__(self, nome, mundo, rng, mensagens):
        self.nome, self.ninho, self.mundo, self.rng = nome, C.NINHOS[nome], mundo, rng
        self.mensagens = mensagens          # registo partilhado pelas duas colónias
        self.rainha = (RainhaLLM if C.RAINHA == "llm" else RainhaRegras)(self.ninho)
        self.com_conselheira = C.RAINHA == "llm" and C.CONSELHEIRA
        self.stock = C.STOCK_INICIAL
        self.sucessos = self.falhas = 0     # saídas das exploradoras com / sem comida
        self.turno_atual = 0
        self.eventos = []                   # nascimentos, mortes, mutações... do turno (vão para o registo)
        self.extinta = False
        self.criadas = {"expl": 0, "trab": 0}
        self.metricas = {"decisoes": 0, "rejeitadas": 0, "enviadas": 0, "enviadas_a_vazias": 0}
        self._lidas = 0                     # mensagens já mostradas à conselheira
        self.exploradoras = [self.nova_exploradora(dict(C.GENES_EXPLORADORA)) for _ in range(C.EXPLORADORAS_INICIAIS)]
        self.trabalhadoras = [self.nova_trabalhadora(dict(C.GENES_TRABALHADORA)) for _ in range(C.TRABALHADORAS_INICIAIS)]

    def nova_exploradora(self, genes, mae=None):
        self.criadas["expl"] += 1
        return Exploradora(f"{self.nome}_expl_{self.criadas['expl']}", self, genes,
                           geracao=mae.geracao + 1 if mae else 0, mae=mae.id if mae else None)

    def nova_trabalhadora(self, genes, mae=None):
        self.criadas["trab"] += 1
        return Trabalhadora(f"{self.nome}_trab_{self.criadas['trab']}", self, genes,
                            geracao=mae.geracao + 1 if mae else 0)

    @property
    def formigas(self):
        return self.exploradoras + self.trabalhadoras

    def enviar(self, de, para, tipo, conteudo):
        self.mensagens.append({"turno": self.turno_atual, "colonia": self.nome, "de": de, "para": para,
                               "tipo": tipo, "conteudo": conteudo})
        if para == "rainha":
            self.rainha.receber(self.turno_atual, tipo, conteudo)

    def fim_de_saida(self, exploradora, achado):
        """Uma exploradora voltou ao ninho: com comida nova reporta-a (saída de um agente = entrada da rainha)."""
        if achado:
            self.sucessos += 1
            self.enviar(exploradora.id, "rainha", "relatorio", achado)
        else:
            self.falhas += 1

    def turno(self, t):
        self.turno_atual, self.eventos = t, []
        for e in self.exploradoras:
            e.turno()
        self._decidir(t)
        for w in self.trabalhadoras:
            w.turno()
        if t % C.CICLO == 0:
            evolucao.fim_de_ciclo(self)

    def _decidir(self, t):
        resumo = self.rainha.resumo(t, self.trabalhadoras, self.stock)
        if not self.rainha.quer_decidir(resumo):
            return
        if self.com_conselheira:
            resumo = self._pedir_conselho(resumo)
        resposta = self.rainha.decidir(resumo)
        atrib, erro = validar(resposta, resumo)
        self.metricas["decisoes"] += 1
        if erro:
            self.metricas["rejeitadas"] += 1
            self.enviar("rainha", "sistema", "erro_validacao", {"erro": erro, "resposta": resposta})
            return
        if not atrib:
            return
        self.enviar("rainha", "trabalhadoras", "decisao",
                    {"atribuicoes": atrib, "justificacao": resposta.get("justificacao", "")})
        livres = [w for w in self.trabalhadoras if w.estado == "livre"]
        for fonte, n in atrib.items():
            vazia = self.rainha.fontes[fonte]["qtd_estimada"] == 0    # critério da conselheira
            for _ in range(n):
                w = livres.pop(0)
                w.ordem, w.estado = fonte, "a_ir"
                self.metricas["enviadas"] += 1
                self.metricas["enviadas_a_vazias"] += vazia
                self.enviar("rainha", w.id, "ordem", {"fonte": fonte})

    def _pedir_conselho(self, resumo):
        """Hand-off conselheira -> rainha: o conselho é registado e passa a fazer parte do resumo da rainha."""
        acontecimentos = [{"turno": m["turno"], "de": m["de"], "tipo": m["tipo"], "conteudo": m["conteudo"]}
                          for m in self.mensagens[self._lidas:]
                          if m["colonia"] == self.nome and m["tipo"] in ("relatorio", "entrega", "fonte_esgotada")][-10:]
        self._lidas = len(self.mensagens)
        conselho, erro = conselheira.aconselhar(resumo, acontecimentos)
        if erro:
            self.enviar("conselheira", "sistema", "erro_conselho", {"erro": erro})
            return resumo
        self.enviar("conselheira", "rainha", "conselho", conselho)
        return {**resumo, "conselho": conselho}
