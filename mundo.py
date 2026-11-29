"""O mundo partilhado pelas colónias: fontes de comida (reposição e escassez progressiva) e medida de contacto."""
import config as C


def distancia(a, b):
    """Passos entre duas células (anda-se também na diagonal)."""
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


def passo_para(origem, destino):
    """A célula seguinte no caminho de origem para destino."""
    return (origem[0] + (destino[0] > origem[0]) - (destino[0] < origem[0]),
            origem[1] + (destino[1] > origem[1]) - (destino[1] < origem[1]))


class Fonte:
    __slots__ = ("id", "pos", "qtd")

    def __init__(self, id, pos, qtd):
        self.id, self.pos, self.qtd = id, pos, qtd


class Mundo:
    def __init__(self, rng):
        self.rng = rng
        self.turno = 0
        self.fontes = {}            # fontes com comida, por ordem de criação
        self.todas = {}             # inclui as esgotadas (uma trabalhadora pode ir a caminho de uma)
        self.mudou = True           # as fontes mudaram neste turno? (o registo só as grava quando mudam)
        self.uso = {}               # fonte -> colónias que a usaram neste ciclo (medida de contacto)
        self.recolhido = {"NO": 0, "NE": 0, "SO": 0, "SE": 0}   # comida recolhida por quadrante
        for _ in range(C.FONTES_INICIAIS):
            self._nova_fonte()

    def _nova_fonte(self):
        """Uma fonte numa célula livre ao acaso (sem ninho nem outra fonte)."""
        ocupadas = {f.pos for f in self.fontes.values()} | set(C.NINHOS.values())
        livres = [(x, y) for x in range(C.LARGURA) for y in range(C.ALTURA) if (x, y) not in ocupadas]
        f = Fonte(f"fonte_{len(self.todas) + 1}", self.rng.choice(livres), self.rng.randint(*C.COMIDA_POR_FONTE))
        self.fontes[f.id] = self.todas[f.id] = f
        self.mudou = True

    def fontes_sustentadas(self):
        """Escassez progressiva: de FONTES_INICIAIS até FONTES_FINAIS no turno TURNO_ESCASSEZ."""
        frac = min(1.0, self.turno / C.TURNO_ESCASSEZ)
        return round(C.FONTES_INICIAIS + (C.FONTES_FINAIS - C.FONTES_INICIAIS) * frac)

    def recolher(self, fonte, n):
        """Tira até n unidades. Se a fonte esgotar, nasce outra enquanto o mundo sustentar mais fontes."""
        tirado = min(n, fonte.qtd)
        if not tirado:
            return 0
        fonte.qtd -= tirado
        self.mudou = True
        q = ("N" if fonte.pos[1] < C.ALTURA / 2 else "S") + ("O" if fonte.pos[0] < C.LARGURA / 2 else "E")
        self.recolhido[q] += tirado
        if fonte.qtd == 0:
            del self.fontes[fonte.id]
            if len(self.fontes) < self.fontes_sustentadas():
                self._nova_fonte()
        return tirado

    def fonte_a_vista(self, pos, raio, ignorar):
        """A primeira fonte com comida dentro do raio que não esteja em 'ignorar'."""
        for f in self.fontes.values():
            if f.id not in ignorar and distancia(pos, f.pos) <= raio:
                return f
        return None

    def marcar(self, fonte_id, colonia):
        self.uso.setdefault(fonte_id, set()).add(colonia)

    def fechar_ciclo(self):
        """Nº de fontes usadas pelas duas colónias no ciclo que acabou (= competição direta)."""
        n = sum(1 for cols in self.uso.values() if len(cols) > 1)
        self.uso = {}
        return n
