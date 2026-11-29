"""Rainha: lembra-se do que as exploradoras reportam e decide para onde vão as trabalhadoras.
RainhaRegras e RainhaLLM têm o mesmo contrato: resumo -> {"atribuicoes": {fonte: n}, "justificacao": "..."}."""
import json
import math
from collections import Counter
import config as C
import llm
from mundo import distancia


class RainhaRegras:
    def __init__(self, ninho):
        self.ninho = ninho
        self.fontes = {}       # o que a rainha sabe: fonte -> posição, quantidade estimada, turno do relatório

    def receber(self, turno, tipo, conteudo):
        f = self.fontes.get(conteudo.get("fonte"))
        if tipo == "relatorio":
            self.fontes[conteudo["fonte"]] = {"pos": tuple(conteudo["pos"]), "qtd_estimada": conteudo["qtd"],
                                              "turno": turno}
        elif tipo == "entrega" and f:
            f["qtd_estimada"] = max(0, f["qtd_estimada"] - conteudo["carga"])
        elif tipo == "fonte_esgotada" and f:
            f["qtd_estimada"] = 0

    def resumo(self, turno, trabalhadoras, stock):
        atribuidas = Counter(t.ordem for t in trabalhadoras)
        livres = sum(t.estado == "livre" for t in trabalhadoras)
        return {
            "turno": turno,
            "fontes": [{"id": i, "pos": list(f["pos"]), "qtd_estimada": f["qtd_estimada"], "turno_relatorio": f["turno"],
                        "distancia": distancia(self.ninho, f["pos"]), "trabalhadoras_atribuidas": atribuidas[i]}
                       for i, f in self.fontes.items()],
            "trabalhadoras_livres": livres,
            "trabalhadoras_ocupadas": len(trabalhadoras) - livres,
            "stock": stock,
        }

    def quer_decidir(self, resumo):
        return True

    def decidir(self, resumo):
        """A fonte conhecida mais próxima primeiro, sem enviar mais trabalhadoras do que a comida que lá resta."""
        livres, atrib = resumo["trabalhadoras_livres"], {}
        for f in sorted(resumo["fontes"], key=lambda f: f["distancia"]):
            n = min(max(math.ceil(f["qtd_estimada"] / C.CARGA) - f["trabalhadoras_atribuidas"], 0), livres)
            if n:
                atrib[f["id"]] = n
                livres -= n
        return {"atribuicoes": atrib, "justificacao": "fonte mais próxima primeiro, sem exceder o que a fonte ainda tem"}


PROMPT_RAINHA = """És a rainha de uma colónia de formigas. Não vês o mapa: só sabes o que as exploradoras te reportaram.
O teu objetivo é recolher o máximo de comida para o ninho, o mais depressa possível.
Em cada decisão recebes um resumo em JSON com as fontes conhecidas (posição, quantidade estimada, turno do relatório, distância ao ninho, trabalhadoras já atribuídas), as trabalhadoras livres e ocupadas e o stock.
Decide quantas trabalhadoras livres enviar a cada fonte. Regras: só podes usar fontes que constam do resumo; a SOMA das trabalhadoras enviadas nunca pode passar de "maximo_a_enviar" (é o nº de trabalhadoras livres; se houver mais fontes boas do que trabalhadoras, escolhe as melhores e deixa as outras); cada trabalhadora leva 2 unidades por viagem, por isso não envies mais do que a fonte precisa; fontes mais próximas rendem mais por viagem.
Se o resumo trouxer um campo "conselho", é a avaliação da tua conselheira sobre cada fonte ("boa", "duvidosa" ou "evitar"); tem-na em conta, sobretudo não envies ninguém para fontes a "evitar".
Responde APENAS com JSON neste formato: {"atribuicoes": {"fonte_2": 3}, "justificacao": "uma frase"}. Se não deves enviar ninguém, usa {"atribuicoes": {}, "justificacao": "..."}."""


class RainhaLLM(RainhaRegras):
    """Decide com o modelo. Só é chamada a cada LLM_INTERVALO turnos, com alguém livre e se a situação mudou."""

    def __init__(self, ninho):
        super().__init__(ninho)
        self.ultima_situacao, self.ultimo_turno, self.indisponivel = None, -10 ** 9, False

    def resumo(self, turno, trabalhadoras, stock):
        r = super().resumo(turno, trabalhadoras, stock)
        com_comida = sorted((f for f in r["fontes"] if f["qtd_estimada"] > 0), key=lambda f: f["distancia"])
        r["fontes"] = com_comida[:C.LLM_MAX_FONTES]      # com dezenas de fontes o modelo excedia as livres
        r["maximo_a_enviar"] = r["trabalhadoras_livres"]
        return r

    @staticmethod
    def _situacao(resumo):
        return json.dumps({k: v for k, v in resumo.items() if k not in ("turno", "conselho")}, sort_keys=True)

    def quer_decidir(self, resumo):
        return (not self.indisponivel and resumo["trabalhadoras_livres"] > 0 and bool(resumo["fontes"])
                and resumo["turno"] - self.ultimo_turno >= C.LLM_INTERVALO
                and self._situacao(resumo) != self.ultima_situacao)

    def decidir(self, resumo):
        self.ultima_situacao, self.ultimo_turno = self._situacao(resumo), resumo["turno"]
        texto = ""
        try:
            texto = llm.perguntar(PROMPT_RAINHA, json.dumps(resumo, ensure_ascii=False))
            return json.loads(texto)
        except json.JSONDecodeError:
            return {"erro": "o modelo não devolveu JSON", "texto": texto}
        except OSError as e:                          # Ollama desligado: regista uma vez e deixa de insistir
            self.indisponivel = True
            return {"erro": f"modelo indisponível: {e}"}


def validar(resposta, resumo):
    """Camada de segurança: (atribuições, erro). Uma resposta inválida não dá ordens."""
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
