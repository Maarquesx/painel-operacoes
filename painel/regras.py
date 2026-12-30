"""Regras de negócio puras: sem banco, sem web, fáceis de testar."""

from dataclasses import dataclass
from datetime import date

ABERTA = "aberta"
EM_ANDAMENTO = "em andamento"
CONCLUIDA = "concluída"

TRANSICOES = {
    ABERTA: {"iniciar": EM_ANDAMENTO},
    EM_ANDAMENTO: {"concluir": CONCLUIDA, "devolver": ABERTA},
    CONCLUIDA: {"reabrir": ABERTA},
}

IMPACTOS = {1: "baixo", 2: "médio", 3: "alto"}


@dataclass(frozen=True)
class Prioridade:
    pontos: int
    faixa: str
    motivo: str


def _dias(quantidade):
    return f"{quantidade} dia" + ("s" if quantidade != 1 else "")


def calcular_prioridade(prazo: date, impacto: int, hoje: date) -> Prioridade:
    """Junta prazo e impacto em uma nota e diz, em português, de onde ela veio."""
    faltam = (prazo - hoje).days
    if faltam < 0:
        pontos, faixa, motivo = 50 + min(-faltam, 30), "vencida", f"venceu há {_dias(-faltam)}"
    elif faltam == 0:
        pontos, faixa, motivo = 40, "vence logo", "vence hoje"
    elif faltam <= 2:
        pontos, faixa, motivo = 25, "vence logo", f"vence em {_dias(faltam)}"
    else:
        pontos, faixa, motivo = max(0, 15 - faltam), "no prazo", f"vence em {_dias(faltam)}"
    return Prioridade(pontos + impacto * 10, faixa, f"{motivo}, impacto {IMPACTOS[impacto]}")


def proxima_situacao(atual: str, acao: str) -> str:
    try:
        return TRANSICOES[atual][acao]
    except KeyError:
        raise ValueError(f"não é possível {acao} uma solicitação {atual}") from None
