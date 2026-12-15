import json
import os
import sys
import threading
import unittest
import urllib.request

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from monitor_mudancas.cli import main
from monitor_mudancas.core import (analisar_pagina, comparar, demo_dados,
                                   formatar_preco, grafico_svg, mascarar_segredo,
                                   mascarar_url, parse_preco_br)
from monitor_mudancas.server import criar_servidor

ANTES = """<article class="produto"><h3>Teclado</h3>
<p class="preco">R$ 200,00</p><p class="estoque">em estoque</p></article>"""
DEPOIS = """<article class="produto"><h3>Teclado</h3>
<p class="preco">R$ 180,00</p><p class="estoque">em estoque</p></article>"""


class TestPrecos(unittest.TestCase):
    def test_parse_milhar(self):
        self.assertEqual(parse_preco_br("R$ 1.899,90"), 1899.90)

    def test_parse_sem_centavos(self):
        self.assertEqual(parse_preco_br("por R$ 749 hoje"), 749.0)

    def test_parse_ausente(self):
        self.assertIsNone(parse_preco_br("sem preço aqui"))

    def test_formatar(self):
        self.assertEqual(formatar_preco(1899.9), "R$ 1.899,90")
        self.assertEqual(formatar_preco(749.0), "R$ 749,00")


class TestComparacao(unittest.TestCase):
    def test_queda_dispara_sino(self):
        r = comparar(ANTES, DEPOIS, 5.0)
        self.assertTrue(r["sino"])
        self.assertEqual(r["itens"][0]["variacao_pct"], -10.0)

    def test_limiar_alto_silencia(self):
        self.assertFalse(comparar(ANTES, DEPOIS, 20.0)["sino"])

    def test_igual_nao_muda(self):
        r = comparar(ANTES, ANTES)
        self.assertFalse(r["mudou"])
        self.assertEqual(r["alertas"], 0)

    def test_produto_que_sai_alerta(self):
        r = comparar(ANTES, "<p>vitrine vazia</p>")
        self.assertEqual(r["itens"][0]["estado"], "saiu")
        self.assertTrue(r["sino"])

    def test_estoque_mudou_alerta(self):
        depois = ANTES.replace("em estoque", "esgotado")
        self.assertTrue(comparar(ANTES, depois, 99.0)["sino"])

    def test_extracao(self):
        d = analisar_pagina(ANTES)
        self.assertEqual(d["produtos"][0]["nome"], "Teclado")
        self.assertEqual(d["precos_soltos"], [200.0])
        self.assertEqual(len(d["sha256"]), 64)


class TestDemoEGrafico(unittest.TestCase):
    def test_demo_valores(self):
        r = demo_dados()
        self.assertEqual(len(r["itens"]), 4)
        self.assertEqual(r["alertas"], 3)
        self.assertTrue(r["sino"])
        por_nome = {i["nome"]: i for i in r["itens"]}
        self.assertEqual(por_nome["Bicicleta Urbana Aro 29"]["variacao_pct"], -10.53)
        self.assertEqual(por_nome["Cafeteira Espresso 15 bar"]["variacao_pct"], 0.0)
        self.assertEqual(por_nome["Monitor 27 polegadas QHD"]["variacao_pct"], 5.52)
        self.assertEqual(por_nome["Cadeira Ergonômica"]["variacao_pct"], -10.0)

    def test_grafico_deterministico(self):
        self.assertEqual(grafico_svg(), grafico_svg())
        self.assertIn("Bicicleta Urbana Aro 29", grafico_svg())

    def test_cli_demo(self):
        self.assertEqual(main(["demo"]), 0)


class TestSegredos(unittest.TestCase):
    def test_mascara_segredo(self):
        self.assertEqual(mascarar_segredo("abc12345"), "••••2345")
        self.assertEqual(mascarar_segredo("curto"), "••••")

    def test_mascara_url(self):
        url = mascarar_url("https://user:senha123@loja.exemplo/p?token=abcdef1234&x=1")
        self.assertNotIn("senha123", url)
        self.assertNotIn("abcdef", url)
        self.assertIn("x=1", url)


class TestServidor(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.servidor = criar_servidor(0)
        cls.porta = cls.servidor.server_address[1]
        cls.thread = threading.Thread(target=cls.servidor.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.servidor.shutdown()

    def _get(self, rota):
        with urllib.request.urlopen(f"http://127.0.0.1:{self.porta}{rota}", timeout=5) as r:
            return r.status, r.read().decode("utf-8")

    def test_health(self):
        status, corpo = self._get("/api/health")
        self.assertEqual(status, 200)
        self.assertTrue(json.loads(corpo)["ok"])

    def test_pagina_vitrine(self):
        status, corpo = self._get("/")
        self.assertEqual(status, 200)
        self.assertIn("vitrine vigiada", corpo)

    def test_api_demo(self):
        _, corpo = self._get("/api/demo")
        self.assertEqual(json.loads(corpo)["alertas"], 3)

    def test_api_comparar(self):
        pedido = urllib.request.Request(
            f"http://127.0.0.1:{self.porta}/api/comparar",
            data=json.dumps({"antes": ANTES, "depois": DEPOIS}).encode(),
            headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(pedido, timeout=5) as r:
            dados = json.loads(r.read())
        self.assertTrue(dados["sino"])


if __name__ == "__main__":
    unittest.main()
