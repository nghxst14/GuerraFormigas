"""Rainha. A memória e a troca de mensagens ficam na classe base; a decisão é a peça trocável
(RainhaRegras agora, RainhaLLM na fase 5). Ambas recebem um resumo e devolvem
{"atribuicoes": {fonte_id: n}, "justificacao": str}."""
import json
import math
import config
import llm
from mundo import distancia


class Rainha:
    def __init__(self, ninho):
        self.ninho = ninho
        self.fontes = {}   # só o que a rainha sabe, via relatórios: id -> pos, qtd estimada, turno

    def receber(self, turno, msg):
        c = msg["conteudo"]
        if msg["tipo"] == "relatorio":
            self.fontes[c["fonte"]] = {"pos": tuple(c["pos"]), "qtd_estimada": c["qtd"], "turno": turno}
        elif msg["tipo"] == "entrega" and c["fonte"] in self.fontes:
            f = self.fontes[c["fonte"]]
            f["qtd_estimada"] = max(0, f["qtd_estimada"] - c["carga"])
        elif msg["tipo"] == "fonte_esgotada" and c["fonte"] in self.fontes:
            self.fontes[c["fonte"]]["qtd_estimada"] = 0

    def resumo(self, turno, trabalhadoras, stock):
        return {
            "turno": turno,
            "fontes": [{"id": i, "pos": list(f["pos"]), "qtd_estimada": f["qtd_estimada"],
                        "turno_relatorio": f["turno"], "distancia": distancia(self.ninho, f["pos"]),
                        "trabalhadoras_atribuidas": sum(1 for t in trabalhadoras if t.ordem == i)}
                       for i, f in self.fontes.items()],
            "trabalhadoras_livres": sum(1 for t in trabalhadoras if t.estado == "livre"),
            "trabalhadoras_ocupadas": sum(1 for t in trabalhadoras if t.estado != "livre"),
            "stock": stock,
        }

    def deve_decidir(self, resumo):
        return True

    def decidir(self, resumo):
        raise NotImplementedError


class RainhaRegras(Rainha):
    """Envia as trabalhadoras livres para a fonte mais próxima que ainda precise de gente."""

    def decidir(self, resumo):
        livres, atrib = resumo["trabalhadoras_livres"], {}
        for f in sorted(resumo["fontes"], key=lambda f: f["distancia"]):
            precisa = math.ceil(f["qtd_estimada"] / config.TRAB_CAPACIDADE) - f["trabalhadoras_atribuidas"]
            n = min(max(precisa, 0), livres)
            if n:
                atrib[f["id"]] = n
                livres -= n
        return {"atribuicoes": atrib,
                "justificacao": "fonte mais próxima primeiro, sem exceder o que a fonte ainda tem"}


PROMPT_SISTEMA = """És a rainha de uma colónia de formigas. Não vês o mapa: só sabes o que as exploradoras te reportaram.
O teu objetivo é recolher o máximo de comida para o ninho, o mais depressa possível.
Em cada decisão recebes um resumo em JSON com as fontes conhecidas (posição, quantidade estimada, turno do relatório, distância ao ninho, trabalhadoras já atribuídas), as trabalhadoras livres e ocupadas e o stock.
Decide quantas trabalhadoras livres enviar a cada fonte. Regras: só podes usar fontes que constam do resumo; a SOMA das trabalhadoras enviadas nunca pode passar de "maximo_a_enviar" (é o nº de trabalhadoras livres; se houver mais fontes boas do que trabalhadoras, escolhe as melhores e deixa as outras); cada trabalhadora leva 2 unidades por viagem, por isso não envies mais do que a fonte precisa; fontes mais próximas rendem mais por viagem.
Se o resumo trouxer um campo "conselho", é a avaliação da tua conselheira sobre cada fonte ("boa", "duvidosa" ou "evitar"); tem-na em conta, sobretudo não envies ninguém para fontes a "evitar".
Responde APENAS com JSON neste formato: {"atribuicoes": {"fonte_2": 3}, "justificacao": "uma frase"}. Se não deves enviar ninguém, usa {"atribuicoes": {}, "justificacao": "..."}."""


class RainhaLLM(Rainha):
    """Mesmo contrato que a RainhaRegras: recebe o resumo, devolve atribuições. A resposta passa por validar()."""

    def __init__(self, ninho):
        super().__init__(ninho)
        self._ultimo = None
        self._ultimo_turno = -10 ** 9
        self._indisponivel = False    # modelo inacessível: regista o erro uma vez e deixa de insistir

    def resumo(self, turno, trabalhadoras, stock):
        """Resumo para o modelo: só as LLM_MAX_FONTES fontes com comida mais próximas (com dezenas de fontes o
        modelo espalhava trabalhadoras por todas e excedia as livres) e o limite explícito 'maximo_a_enviar'."""
        r = super().resumo(turno, trabalhadoras, stock)
        com_comida = sorted((f for f in r["fontes"] if f["qtd_estimada"] > 0), key=lambda f: f["distancia"])
        r["fontes"] = com_comida[:config.LLM_MAX_FONTES]
        r["maximo_a_enviar"] = r["trabalhadoras_livres"]
        return r

    @staticmethod
    def _chave(resumo):
        # o conselho não conta: só se volta a decidir quando a situação da colónia muda
        return json.dumps({k: v for k, v in resumo.items() if k not in ("turno", "conselho")}, sort_keys=True)

    def deve_decidir(self, resumo):
        """Só chama o modelo se há alguém livre, fontes conhecidas, o resumo mudou desde a última vez e já
        passaram LLM_INTERVALO turnos (com duas colónias o resumo muda quase todos os turnos: era lento demais)."""
        if self._indisponivel or resumo["trabalhadoras_livres"] == 0 or not resumo["fontes"]:
            return False
        if resumo["turno"] - self._ultimo_turno < config.LLM_INTERVALO:
            return False
        return self._chave(resumo) != self._ultimo

    def decidir(self, resumo):
        self._ultimo = self._chave(resumo)
        self._ultimo_turno = resumo["turno"]
        try:
            texto = llm.perguntar(PROMPT_SISTEMA, json.dumps(resumo, ensure_ascii=False))
            return json.loads(texto)
        except json.JSONDecodeError:
            return {"erro": "o modelo não devolveu JSON", "texto": texto}
        except OSError as e:          # Ollama desligado ou sem rede
            self._indisponivel = True
            return {"erro": f"modelo indisponível: {e}"}


def validar(resposta, resumo):
    """Camada de segurança: devolve (atribuicoes, erro). Se for inválida, não se dá ordem nova."""
    try:
        atrib = resposta["atribuicoes"]
        ids = {f["id"] for f in resumo["fontes"]}
        if any(k not in ids or not isinstance(n, int) or n < 0 for k, n in atrib.items()):
            return {}, "fonte inexistente ou número inválido"
        if sum(atrib.values()) > resumo["trabalhadoras_livres"]:
            return {}, "mais trabalhadoras do que as livres"
        return atrib, None
    except (KeyError, TypeError, AttributeError):
        return {}, "resposta mal formada"
