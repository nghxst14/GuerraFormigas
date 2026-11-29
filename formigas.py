"""Movimento das formigas. A exploradora procura comida nova e reporta-a; a trabalhadora cumpre ordens."""
import config as C
from genetica import custo_passo
from mundo import distancia, passo_para


class Exploradora:
    papel = "exploradora"

    def __init__(self, id, colonia, genes, geracao=0, mae=None):
        self.id, self.colonia, self.geracao, self.mae = id, colonia, geracao, mae
        self.pos = colonia.ninho
        self.estado = "no_ninho"          # no_ninho | a_explorar | a_regressar
        self.destino = self.achado = None
        self.historico = []               # sucesso (True/False) das últimas JANELA saídas
        self.reportadas = set()           # fontes que esta formiga já reportou: não volta a contá-las
        self.mudar_genes(genes)
        self.energia = self.genes["energia"]

    def mudar_genes(self, genes):
        self.genes, self.custo = genes, custo_passo(genes)

    def taxa(self):
        """(taxa de sucesso nas últimas saídas, nº de saídas)."""
        n = len(self.historico)
        return (sum(self.historico) / n if n else None), n

    def _novo_destino(self):
        rng = self.colonia.rng
        while True:
            d = (rng.randrange(C.LARGURA), rng.randrange(C.ALTURA))
            if d != self.pos:
                return d

    def turno(self):
        if self.estado == "no_ninho":                       # recarrega e parte
            self.energia, self.achado = self.genes["energia"], None
            self.destino, self.estado = self._novo_destino(), "a_explorar"
        for _ in range(self.genes["velocidade"]):
            if self.estado == "a_explorar":
                prox = passo_para(self.pos, self.destino)
                if self.energia - self.custo >= distancia(prox, self.colonia.ninho) * self.custo:
                    self.pos, self.energia = prox, self.energia - self.custo
                    if self.pos == self.destino:
                        self.destino = self._novo_destino()
                    self._procurar()
                    continue
                self.estado = "a_regressar"                 # a energia só chega para voltar
            self.pos = passo_para(self.pos, self.colonia.ninho)
            self.energia -= self.custo
            if self.pos == self.colonia.ninho:
                self._chegar()
                break

    def _procurar(self):
        mundo = self.colonia.mundo
        f = mundo.fonte_a_vista(self.pos, self.genes["visao"], self.reportadas)
        if f and not self.achado:
            self.reportadas.add(f.id)
            self.achado = {"fonte": f.id, "pos": list(f.pos), "qtd": f.qtd}
            mundo.marcar(f.id, self.colonia.nome)
            self.estado = "a_regressar"

    def _chegar(self):
        self.estado = "no_ninho"
        self.historico = (self.historico + [bool(self.achado)])[-C.JANELA:]
        self.colonia.fim_de_saida(self, self.achado)


class Trabalhadora:
    papel = "trabalhadora"

    def __init__(self, id, colonia, genes, geracao=0):
        self.id, self.colonia, self.genes, self.geracao = id, colonia, genes, geracao
        self.pos = colonia.ninho
        self.estado = "livre"             # livre | a_ir | a_levar
        self.ordem, self.carga = None, 0
        self.turnos_ocupada = self.entregas = 0   # medidos no ciclo atual

    def turno(self):
        if self.estado == "livre":
            return
        self.turnos_ocupada += 1
        col, mundo = self.colonia, self.colonia.mundo
        for _ in range(self.genes["velocidade"]):
            if self.estado == "a_ir":
                fonte = mundo.todas[self.ordem]
                self.pos = passo_para(self.pos, fonte.pos)
                if self.pos == fonte.pos:
                    self.carga = mundo.recolher(fonte, C.CARGA)
                    if self.carga:
                        mundo.marcar(fonte.id, col.nome)
                    else:
                        col.enviar(self.id, "rainha", "fonte_esgotada", {"fonte": fonte.id})
                    self.estado = "a_levar"
                    return
            else:   # a_levar
                self.pos = passo_para(self.pos, col.ninho)
                if self.pos == col.ninho:
                    col.stock += self.carga
                    self.entregas += self.carga
                    if self.carga:
                        col.enviar(self.id, "rainha", "entrega", {"fonte": self.ordem, "carga": self.carga})
                    self.estado, self.ordem, self.carga = "livre", None, 0
                    return
