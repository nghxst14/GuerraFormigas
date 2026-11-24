"""Conselheira: segundo agente LLM. Não dá ordens; lê o que a rainha sabe e o que aconteceu
recentemente (relatórios, entregas, fontes que estavam vazias) e entrega à rainha uma avaliação.
A saída da conselheira é a entrada da rainha (fica registada como mensagem "conselho")."""
import json
import llm

PROMPT_SISTEMA = """És a conselheira da rainha de uma colónia de formigas. Não dás ordens: avalias a informação e aconselhas.
Recebes em JSON: o resumo que a rainha vai usar (fontes conhecidas com posição, quantidade estimada, turno do relatório, distância ao ninho, trabalhadoras atribuídas; trabalhadoras livres; stock) e os acontecimentos recentes (relatórios das exploradoras, entregas e fontes encontradas vazias pelas trabalhadoras).
O teu objetivo é evitar que a rainha desperdice viagens. O teu sucesso mede-se pelo número de trabalhadoras enviadas para fontes vazias: deve ser zero.
Para cada fonte do resumo, classifica-a:
- "boa": tem quantidade estimada acima de 0 e informação recente;
- "duvidosa": tem quantidade estimada acima de 0 mas o relatório é antigo, ou a quantidade é tão pequena que pode já ter acabado;
- "evitar": quantidade estimada 0, ou uma trabalhadora já a encontrou vazia.
Responde APENAS com JSON neste formato:
{"fontes": {"fonte_1": {"avaliacao": "boa", "motivo": "frase curta"}}, "recomendacao": "uma frase para a rainha"}"""

AVALIACOES = {"boa", "duvidosa", "evitar"}


class Conselheira:
    def aconselhar(self, resumo, acontecimentos):
        """Devolve (conselho, erro). O conselho é filtrado: só fontes que existem e avaliações conhecidas."""
        entrada = json.dumps({"resumo": resumo, "acontecimentos_recentes": acontecimentos}, ensure_ascii=False)
        try:
            resposta = json.loads(llm.perguntar(PROMPT_SISTEMA, entrada))
        except json.JSONDecodeError:
            return None, "a conselheira não devolveu JSON"
        except OSError as e:
            return None, f"modelo indisponível: {e}"
        if not isinstance(resposta, dict) or not isinstance(resposta.get("fontes"), dict):
            return None, "conselho mal formado"
        ids = {f["id"] for f in resumo["fontes"]}
        fontes = {k: v for k, v in resposta["fontes"].items()
                  if k in ids and isinstance(v, dict) and v.get("avaliacao") in AVALIACOES}
        return {"fontes": fontes, "recomendacao": str(resposta.get("recomendacao", ""))}, None
