"""Acesso ao SQLite. Toda consulta usa parâmetros; nenhum texto do usuário vira SQL."""

import sqlite3
from datetime import date, datetime, timedelta

from .regras import ABERTA, CONCLUIDA, calcular_prioridade, proxima_situacao

ESQUEMA = """
CREATE TABLE IF NOT EXISTS solicitacoes (
    id INTEGER PRIMARY KEY,
    titulo TEXT NOT NULL,
    area TEXT NOT NULL,
    impacto INTEGER NOT NULL CHECK (impacto BETWEEN 1 AND 3),
    prazo TEXT NOT NULL,
    situacao TEXT NOT NULL,
    concluida_em TEXT,
    versao INTEGER NOT NULL DEFAULT 1
);
CREATE TABLE IF NOT EXISTS historico (
    id INTEGER PRIMARY KEY,
    solicitacao_id INTEGER NOT NULL REFERENCES solicitacoes(id),
    momento TEXT NOT NULL,
    de TEXT NOT NULL,
    para TEXT NOT NULL
);
"""


class Conflito(Exception):
    """Outra pessoa mudou a solicitação depois que esta tela foi aberta."""


def conectar(caminho):
    banco = sqlite3.connect(caminho)
    banco.row_factory = sqlite3.Row
    banco.execute("PRAGMA foreign_keys = ON")
    banco.executescript(ESQUEMA)
    return banco


def fila(banco, hoje: date, area=""):
    """Solicitações pendentes, da mais urgente para a menos urgente."""
    linhas = banco.execute(
        "SELECT * FROM solicitacoes WHERE situacao <> ? AND (? = '' OR area = ?)",
        (CONCLUIDA, area, area),
    )
    itens = []
    for linha in linhas:
        item = dict(linha)
        item["prazo"] = date.fromisoformat(item["prazo"])
        item["prioridade"] = calcular_prioridade(item["prazo"], item["impacto"], hoje)
        itens.append(item)
    return sorted(itens, key=lambda i: (-i["prioridade"].pontos, i["prazo"], i["id"]))


def indicadores(banco, itens, hoje: date, area=""):
    """Resume a fila recebida e o que foi concluído nos últimos 30 dias."""
    inicio = (hoje - timedelta(days=30)).isoformat()
    concluidas, no_prazo = banco.execute(
        "SELECT COUNT(*), COALESCE(SUM(concluida_em <= prazo), 0) FROM solicitacoes "
        "WHERE situacao = ? AND concluida_em BETWEEN ? AND ? AND (? = '' OR area = ?)",
        (CONCLUIDA, inicio, hoje.isoformat(), area, area),
    ).fetchone()
    faixas = [i["prioridade"].faixa for i in itens]
    return {
        "pendentes": len(itens),
        "vencidas": faixas.count("vencida"),
        "vencem_logo": faixas.count("vence logo"),
        "concluidas": concluidas,
        "no_prazo": round(100 * no_prazo / concluidas) if concluidas else None,
    }


def areas(banco):
    """Todas as áreas, com o total de pendentes de cada uma."""
    return banco.execute(
        "SELECT area, SUM(situacao <> ?) AS pendentes FROM solicitacoes GROUP BY area ORDER BY pendentes DESC, area",
        (CONCLUIDA,),
    ).fetchall()


def detalhe(banco, solicitacao_id):
    solicitacao = banco.execute("SELECT * FROM solicitacoes WHERE id = ?", (solicitacao_id,)).fetchone()
    eventos = banco.execute(
        "SELECT * FROM historico WHERE solicitacao_id = ? ORDER BY id DESC", (solicitacao_id,)
    ).fetchall()
    return solicitacao, eventos


def mover(banco, solicitacao_id, acao, versao, agora: datetime):
    """Muda a situação e registra o histórico na mesma transação.

    A versão impede que duas pessoas mexam na mesma solicitação sem perceber.
    """
    with banco:
        atual = banco.execute("SELECT * FROM solicitacoes WHERE id = ?", (solicitacao_id,)).fetchone()
        if atual is None:
            raise LookupError(solicitacao_id)
        if atual["versao"] != versao:
            raise Conflito
        nova = proxima_situacao(atual["situacao"], acao)
        mudou = banco.execute(
            "UPDATE solicitacoes SET situacao = ?, concluida_em = ?, versao = versao + 1 WHERE id = ? AND versao = ?",
            (nova, agora.date().isoformat() if nova == CONCLUIDA else None, solicitacao_id, versao),
        ).rowcount
        if not mudou:
            raise Conflito
        banco.execute(
            "INSERT INTO historico (solicitacao_id, momento, de, para) VALUES (?, ?, ?, ?)",
            (solicitacao_id, agora.isoformat(timespec="minutes"), atual["situacao"], nova),
        )
    return nova


def criar(banco, titulo, area, impacto, prazo: date, situacao=ABERTA, concluida_em=None):
    with banco:
        return banco.execute(
            "INSERT INTO solicitacoes (titulo, area, impacto, prazo, situacao, concluida_em) VALUES (?, ?, ?, ?, ?, ?)",
            (titulo, area, impacto, prazo.isoformat(), situacao, concluida_em and concluida_em.isoformat()),
        ).lastrowid
