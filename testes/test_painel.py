import re
import sqlite3
import tempfile
import unittest
from datetime import date, datetime
from pathlib import Path

from painel import create_app
from painel.regras import calcular_prioridade, proxima_situacao

AGORA = datetime(2026, 3, 10, 9, 0)
HOJE = AGORA.date()


class TesteRegras(unittest.TestCase):
    def test_vencida_vem_antes_de_impacto_alto_no_prazo(self):
        vencida = calcular_prioridade(date(2026, 3, 9), 1, HOJE)
        futura = calcular_prioridade(date(2026, 3, 20), 3, HOJE)
        self.assertGreater(vencida.pontos, futura.pontos)

    def test_explica_o_motivo(self):
        p = calcular_prioridade(date(2026, 3, 9), 3, HOJE)
        self.assertEqual((p.faixa, p.motivo), ("vencida", "venceu há 1 dia, impacto alto"))

    def test_limites_das_faixas(self):
        faixas = [calcular_prioridade(date(2026, 3, d), 1, HOJE).faixa for d in (9, 10, 12, 13)]
        self.assertEqual(faixas, ["vencida", "vence logo", "vence logo", "no prazo"])

    def test_nao_pula_etapa(self):
        with self.assertRaises(ValueError):
            proxima_situacao("aberta", "concluir")


class TestePainel(unittest.TestCase):
    def setUp(self):
        pasta = tempfile.TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        self.caminho = str(Path(pasta.name) / "teste.db")
        self.app = create_app(self.caminho, agora=lambda: AGORA)
        self.web = self.app.test_client()

    def consultar(self, sql, *parametros):
        banco = sqlite3.connect(self.caminho)
        try:
            return banco.execute(sql, parametros).fetchall()
        finally:
            banco.close()

    def token(self):
        return re.search(r'name="token" value="([^"]+)"', self.web.get("/").text)[1]

    def mover(self, acao, versao, token=None, solicitacao=1):
        dados = {"acao": acao, "versao": versao, "token": token or self.token()}
        return self.web.post(f"/solicitacoes/{solicitacao}/mover", data=dados, follow_redirects=True)

    def test_fila_comeca_pela_mais_urgente(self):
        pagina = self.web.get("/").text
        self.assertLess(pagina.index("Trocar lâmpadas"), pagina.index("Pintar corredor"))

    def test_filtro_mostra_so_a_area(self):
        pagina = self.web.get("/?area=Viagens").text
        self.assertIn("Reservar hotel", pagina)
        self.assertNotIn("Trocar lâmpadas", pagina)

    def test_filtro_nao_aceita_sql(self):
        pagina = self.web.get("/", query_string={"area": "' OR 1=1 --"})
        self.assertEqual(pagina.status_code, 200)
        self.assertIn("Nenhuma solicitação pendente", pagina.text)

    def test_mover_registra_historico(self):
        self.assertIn("agora está em andamento", self.mover("iniciar", 1).text)
        self.assertEqual(self.consultar("SELECT de, para FROM historico"), [("aberta", "em andamento")])

    def test_tela_antiga_nao_sobrescreve_a_mudanca_de_outra_pessoa(self):
        self.mover("iniciar", 1)
        self.assertIn("Outra pessoa atualizou", self.mover("iniciar", 1).text)
        self.assertEqual(len(self.consultar("SELECT * FROM historico")), 1)

    def test_recusa_formulario_sem_token(self):
        self.assertEqual(self.mover("iniciar", 1, token="falso").status_code, 400)
        self.assertEqual(self.consultar("SELECT * FROM historico"), [])

    def test_solicitacao_inexistente(self):
        self.assertEqual(self.web.get("/solicitacoes/999").status_code, 404)
        self.assertEqual(self.mover("iniciar", 1, solicitacao=999).status_code, 404)

    def test_texto_do_usuario_nao_vira_html(self):
        banco = sqlite3.connect(self.caminho)
        with banco:
            banco.execute("UPDATE solicitacoes SET titulo = '<script>x</script>' WHERE id = 1")
        banco.close()
        self.assertNotIn("<script>x", self.web.get("/").text)

    def test_cabecalhos_de_seguranca(self):
        cabecalhos = self.web.get("/").headers
        self.assertIn("default-src 'self'", cabecalhos["Content-Security-Policy"])
        self.assertEqual(cabecalhos["X-Content-Type-Options"], "nosniff")


if __name__ == "__main__":
    unittest.main()
