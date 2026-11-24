"""Grelha, ninho e fontes de comida."""
import config


def distancia(a, b):
    """Distância em passos. Anda-se também na diagonal, logo é o máximo dos eixos."""
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


class Fonte:
    def __init__(self, id, pos, qtd):
        self.id, self.pos, self.qtd = id, pos, qtd


class Mundo:
    """O mundo é partilhado por todas as colónias: grelha, posições dos ninhos e fontes de comida."""

    def __init__(self, rng, ninhos):
        self.rng = rng
        self.ninhos = set(ninhos)  # as fontes nunca nascem em cima de um ninho
        self.fontes = []           # só as fontes com comida (as esgotadas saem da lista)
        self._por_id = {}          # todas as fontes, incluindo esgotadas (uma trabalhadora pode ir a caminho de uma)
        self._criadas = 0
        self.uso = {}              # fonte -> colónias que a encontraram/recolheram neste período (medida de contacto)
        self.turno = 0             # atualizado pelo ciclo principal (usado pela escassez progressiva)
        for _ in range(config.N_FONTES):
            self.nova_fonte()

    def marcar(self, fonte_id, colonia):
        self.uso.setdefault(fonte_id, set()).add(colonia)

    def fechar_periodo(self):
        """Nº de fontes usadas por mais de uma colónia no período que acabou (= competição direta)."""
        n = sum(1 for cols in self.uso.values() if len(cols) > 1)
        self.uso = {}
        return n

    def nova_fonte(self):
        """Cria uma fonte numa célula livre ao acaso (sem ninho nem outra fonte com comida)."""
        ocupadas = {f.pos for f in self.fontes} | self.ninhos
        livres = [(x, y) for x in range(config.LARGURA) for y in range(config.ALTURA)
                  if (x, y) not in ocupadas]
        self._criadas += 1
        f = Fonte(f"fonte_{self._criadas}", self.rng.choice(livres),
                  self.rng.randint(config.QTD_MIN, config.QTD_MAX))
        self.fontes.append(f)
        self._por_id[f.id] = f
        return f

    def fontes_alvo(self):
        """Nº de fontes que o mundo sustenta neste turno. Com escassez progressiva desce em linha reta de
        N_FONTES (início) até FONTES_FINAL no turno ESCASSEZ_ATE; depois fica constante."""
        if not config.ESCASSEZ_ATE:
            return config.N_FONTES
        frac = min(1.0, self.turno / config.ESCASSEZ_ATE)
        return round(config.N_FONTES + (config.FONTES_FINAL - config.N_FONTES) * frac)

    def recolher(self, fonte, n):
        """Tira até n unidades da fonte. Se esgotar e a reposição estiver ligada, nasce outra noutro sítio
        (só se o mundo ainda sustentar mais fontes: com escassez progressiva vão deixando de renascer)."""
        tirado = min(n, fonte.qtd)
        fonte.qtd -= tirado
        if tirado and fonte.qtd == 0:
            self.fontes.remove(fonte)
            if config.REPOR_FONTES and len(self.fontes) < self.fontes_alvo():
                self.nova_fonte()
        return tirado

    def fonte(self, id):
        return self._por_id[id]

    def fontes_a_vista(self, pos, raio):
        """Fontes com comida dentro do raio de visão."""
        return [f for f in self.fontes if distancia(pos, f.pos) <= raio]
