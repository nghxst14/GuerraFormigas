"""Formigas: exploradora e trabalhadora. Cada formiga pertence a uma colónia e volta ao ninho dela."""
import config
from mundo import distancia


def _passo_para(origem, destino):
    """Um passo (incl. diagonal) de origem na direção de destino."""
    dx = (destino[0] > origem[0]) - (destino[0] < origem[0])
    dy = (destino[1] > origem[1]) - (destino[1] < origem[1])
    return (origem[0] + dx, origem[1] + dy)


def custo_passo(genes):
    """Energia gasta por passo. Base 1; ver mais longe e andar mais depressa custam mais.
    Os níveis ganhos com eficiência (gratis_visao, gratis_velocidade) pagam só metade do custo."""
    ini = config.GENES_INICIAIS
    d = config.DESCONTO_EFICIENCIA   # níveis eficientes pagam só (1 - d) do custo
    vel_paga = genes["velocidade"] - ini["velocidade"] - d * genes.get("gratis_velocidade", 0)
    vis_paga = genes["visao"] - ini["visao"] - d * genes.get("gratis_visao", 0)
    c = 1 + config.CUSTO_VISAO * vis_paga + config.CUSTO_VELOCIDADE * vel_paga
    return max(0.25, c)


def custo_filha(genes):
    """Stock gasto para criar uma exploradora com estes genes: base + corpo (energia acima do inicial,
    sem contar a energia ganha com eficiência)."""
    en_paga = (genes["energia"] - config.GENES_INICIAIS["energia"]
               - config.DESCONTO_EFICIENCIA * genes.get("gratis_energia", 0))
    return config.CUSTO_FILHA + int(max(0, en_paga) // config.CUSTO_ENERGIA)


class Exploradora:
    tipo = "exploradora"

    def __init__(self, id, colonia, mundo, rng, genes=None, geracao=0, mae=None):
        self.id, self.colonia, self.mundo, self.rng = id, colonia, mundo, rng
        self.genes = dict(genes or config.GENES_INICIAIS)   # mudam a cada ciclo (passagem à geração seguinte)
        self.geracao, self.mae = geracao, mae
        self.custo_passo = custo_passo(self.genes)
        self.ninho = colonia.ninho
        self.pos = self.ninho
        self.energia = self.genes["energia"]
        self.estado = "no_ninho"      # no_ninho | a_explorar | a_regressar
        self.destino = None
        self.achado = None            # relatório pendente: {"fonte", "pos", "qtd"}
        self.historico = []                     # resultado (True/False) das últimas JANELA_SAIDAS saídas
        self.reportadas = set()                 # fontes que esta formiga já reportou (não volta a reportá-las)

    def mudar_genes(self, genes):
        """Passagem à geração seguinte: novos genes (e novo custo por passo)."""
        self.genes = dict(genes)
        self.custo_passo = custo_passo(self.genes)

    def taxa_janela(self):
        """(taxa de sucesso nas últimas N saídas, nº de saídas consideradas)."""
        n = len(self.historico)
        return (sum(self.historico) / n if n else None), n

    def _escolher_destino(self):
        while True:
            d = (self.rng.randrange(config.LARGURA), self.rng.randrange(config.ALTURA))
            if d != self.pos:
                return d

    def _ver(self):
        """Se vir comida NOVA, regista-a e volta ao ninho. As fontes que esta formiga já reportou são
        ignoradas: sem isto ficava presa a ir e vir da mesma fonte junto ao ninho até ela se esgotar."""
        vistas = [f for f in self.mundo.fontes_a_vista(self.pos, self.genes["visao"])
                  if f.id not in self.reportadas]
        if vistas and not self.achado:
            f = vistas[0]
            self.reportadas.add(f.id)
            self.achado = {"fonte": f.id, "pos": f.pos, "qtd": f.qtd}
            self.mundo.marcar(f.id, self.colonia.nome)
            self.estado = "a_regressar"

    def turno(self, ctx):
        if self.estado == "no_ninho":          # recarrega e parte
            self.energia = self.genes["energia"]
            self.achado = None
            self.destino = self._escolher_destino()
            self.estado = "a_explorar"

        for _ in range(self.genes["velocidade"]):
            if self.estado == "a_explorar":
                prox = _passo_para(self.pos, self.destino)
                # só avança se, depois do passo, a energia ainda chegar para voltar
                c = self.custo_passo
                if self.energia - c < distancia(prox, self.ninho) * c:
                    self.estado = "a_regressar"
                else:
                    self.pos, self.energia = prox, self.energia - c
                    if self.pos == self.destino:
                        self.destino = self._escolher_destino()
                    self._ver()
                    continue
            if self.estado == "a_regressar":
                self.pos = _passo_para(self.pos, self.ninho)
                self.energia -= self.custo_passo
                if self.pos == self.ninho:
                    self._chegou_ao_ninho(ctx)
                    break

    def _chegou_ao_ninho(self, ctx):
        self.estado = "no_ninho"
        self.historico = (self.historico + [bool(self.achado)])[-config.JANELA_SAIDAS:]
        if self.achado:
            ctx.contadores["saidas_com_sucesso"] += 1
            # o relatório é a saída desta formiga e a entrada da rainha
            ctx.enviar(self.id, "rainha", "relatorio",
                       {"fonte": self.achado["fonte"], "pos": list(self.achado["pos"]),
                        "qtd": self.achado["qtd"]})
        else:
            ctx.contadores["saidas_sem_sucesso"] += 1

    def estado_log(self):
        return {"id": self.id, "colonia": self.colonia.nome, "tipo": self.tipo, "pos": list(self.pos), "estado": self.estado,
                "energia": round(self.energia, 2),
                "genes": dict(self.genes), "geracao": self.geracao,   # a mãe fica no evento de nascimento
                "ultimas": [int(x) for x in self.historico],          # base da seleção (últimas 5 saídas)
                "achado": self.achado and self.achado["fonte"]}       # só o id: os detalhes estão no relatório


class Trabalhadora:
    """Vai à fonte atribuída, recolhe, volta e entrega. Fica livre no ninho a aguardar ordens."""
    tipo = "trabalhadora"

    def __init__(self, id, colonia, mundo, genes=None, geracao=0):
        self.id, self.colonia, self.mundo = id, colonia, mundo
        self.genes = dict(genes or config.GENES_TRAB_INICIAIS)
        self.geracao = geracao
        self.ninho = colonia.ninho
        self.pos = self.ninho
        self.estado = "livre"         # livre | a_ir | a_levar
        self.ordem = None             # id da fonte atribuída
        self.carga = 0
        self.turnos_ocupada = 0       # turnos a trabalhar no ciclo atual (mede falta/sobra de mão de obra)
        self.entregas = 0             # comida entregue no ciclo atual (aptidão da trabalhadora)

    def custo_manutencao(self):
        """Mais rápida = come mais: +CUSTO_VEL_TRAB por cada nível de velocidade acima de 1."""
        acima = self.genes["velocidade"] - config.GENES_TRAB_INICIAIS["velocidade"]
        return config.MANUTENCAO * (1 + config.CUSTO_VEL_TRAB * max(0, acima))

    def mudar_genes(self, genes):
        self.genes = dict(genes)

    def atribuir(self, fonte_id):
        self.ordem, self.estado = fonte_id, "a_ir"

    def turno(self, ctx):
        if self.estado != "livre":
            self.turnos_ocupada += 1
        for _ in range(self.genes["velocidade"]):   # passos por turno = gene velocidade
            if self.estado == "a_ir":
                fonte = self.mundo.fonte(self.ordem)
                self.pos = _passo_para(self.pos, fonte.pos)
                if self.pos == fonte.pos:
                    self.carga = self.mundo.recolher(fonte, config.TRAB_CAPACIDADE)
                    if self.carga:
                        self.mundo.marcar(fonte.id, self.colonia.nome)
                    if self.carga == 0:   # chegou e já não havia nada
                        ctx.enviar(self.id, "rainha", "fonte_esgotada", {"fonte": fonte.id})
                    self.estado = "a_levar"
                    break
            elif self.estado == "a_levar":
                self.pos = _passo_para(self.pos, self.ninho)
                if self.pos == self.ninho:
                    ctx.stock += self.carga
                    self.entregas += self.carga
                    if self.carga:
                        ctx.enviar(self.id, "rainha", "entrega", {"fonte": self.ordem, "carga": self.carga})
                    self.carga, self.ordem, self.estado = 0, None, "livre"
                    break
            else:
                break

    def estado_log(self):
        return {"id": self.id, "colonia": self.colonia.nome, "tipo": self.tipo, "pos": list(self.pos), "estado": self.estado,
                "carrega": self.carga, "ordem": self.ordem, "genes": dict(self.genes), "geracao": self.geracao,
                "entregas": self.entregas}
