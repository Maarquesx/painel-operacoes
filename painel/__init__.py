"""Painel de solicitações internas em Flask e SQLite."""

import os
import secrets
from datetime import datetime

from flask import Flask, abort, flash, g, redirect, render_template, request, session, url_for

from . import banco as bd
from .exemplo import popular
from .regras import IMPACTOS, TRANSICOES


def create_app(caminho_banco="painel.db", agora=datetime.now, com_exemplo=True):
    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=os.environ.get("PAINEL_SECRET_KEY") or secrets.token_hex(32),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        MAX_CONTENT_LENGTH=16 * 1024,
    )
    app.jinja_env.filters["data"] = lambda d: d.strftime("%d/%m/%Y")
    app.jinja_env.filters["momento"] = lambda t: datetime.fromisoformat(t).strftime("%d/%m/%Y %H:%M")

    def banco():
        if "banco" not in g:
            g.banco = bd.conectar(caminho_banco)
        return g.banco

    @app.teardown_appcontext
    def fechar_banco(_erro):
        aberto = g.pop("banco", None)
        if aberto is not None:
            aberto.close()

    if com_exemplo:
        with app.app_context():
            popular(banco(), agora().date())

    @app.before_request
    def conferir_formulario():
        session.setdefault("token", secrets.token_urlsafe(32))
        if request.method == "POST" and not secrets.compare_digest(
            session["token"].encode(), request.form.get("token", "").encode()
        ):
            abort(400, "Formulário expirado. Recarregue a página e tente de novo.")

    @app.after_request
    def proteger(resposta):
        resposta.headers["Content-Security-Policy"] = (
            "default-src 'self'; frame-ancestors 'none'; form-action 'self'; base-uri 'none'"
        )
        resposta.headers["X-Content-Type-Options"] = "nosniff"
        resposta.headers["Referrer-Policy"] = "same-origin"
        return resposta

    @app.get("/")
    def inicio():
        hoje, area = agora().date(), request.args.get("area", "")
        itens = bd.fila(banco(), hoje, area)
        areas = bd.areas(banco())
        return render_template(
            "fila.html",
            itens=itens,
            resumo=bd.indicadores(banco(), itens, hoje, area),
            areas=areas,
            maior=max((a["pendentes"] for a in areas), default=0) or 1,
            area=area,
            acoes=TRANSICOES,
            hoje=hoje,
        )

    @app.get("/solicitacoes/<int:solicitacao_id>")
    def ver(solicitacao_id):
        solicitacao, eventos = bd.detalhe(banco(), solicitacao_id)
        if solicitacao is None:
            abort(404)
        return render_template(
            "detalhe.html",
            s=solicitacao,
            prazo=datetime.fromisoformat(solicitacao["prazo"]),
            impacto=IMPACTOS[solicitacao["impacto"]],
            eventos=eventos,
            acoes=TRANSICOES[solicitacao["situacao"]],
        )

    @app.post("/solicitacoes/<int:solicitacao_id>/mover")
    def mover(solicitacao_id):
        try:
            nova = bd.mover(
                banco(),
                solicitacao_id,
                request.form.get("acao", ""),
                request.form.get("versao", type=int),
                agora(),
            )
        except LookupError:
            abort(404)
        except bd.Conflito:
            flash("Outra pessoa atualizou esta solicitação. Confira a situação atual antes de continuar.")
        except ValueError as erro:
            flash(f"{str(erro).capitalize()}.")
        else:
            flash(f"Solicitação {solicitacao_id} agora está {nova}.")
        return redirect(url_for("ver", solicitacao_id=solicitacao_id))

    return app
