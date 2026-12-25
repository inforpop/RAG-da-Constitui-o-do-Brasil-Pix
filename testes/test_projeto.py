"""Rode na pasta do projeto: python -m unittest discover -s testes"""
import io
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

RAIZ = Path(__file__).parent.parent
sys.path.insert(0, str(RAIZ))
os.environ["BANCO"] = str(Path(tempfile.mkdtemp()) / "teste.db")
os.environ.pop("ANTHROPIC_API_KEY", None)
os.environ.pop("ADMIN_SENHA", None)
import analise, app as web, constituicao, regras  # noqa: E401,E402
from busca import Indice  # noqa: E402

TEXTO = constituicao.ARQ_BASE.read_text(encoding="utf-8")
PERGUNTAS = {
    "Qual é a jornada máxima de trabalho?": "art. 7º, XIII", "A polícia pode entrar na minha casa?": "art. 5º, XI",
    "O que é cláusula pétrea?": "art. 60, § 4º", "quantas folgas por semana?": "art. 7º, XV",
    "posso protestar na rua?": "art. 5º, XVI", "posso ser preso por dívida?": "art. 5º, LXVII",
    "prefeitura pode contratar sem concurso?": "art. 37, II", "saúde é gratuita para todos?": "art. 196",
    "imposto sobre igreja": "art. 150, VI, “b”", "vazamento de dados na internet": "art. 5º, LXXIX",
    "licença maternidade quantos dias": "art. 7º, XVIII", "liberdade de religião": "art. 5º, VI",
    "racismo é crime?": "art. 5º, XLII", "quem pode legislar sobre trânsito?": "art. 22, XI"}
SINALIZA = [
    ("O professor será punido com pena de trabalhos forçados.", "Pena vedada", "Federal", "Lei"),
    ("A fiscalização poderá ingressar na residência do contribuinte sem mandado.", "Inviolabilidade da casa", "Municipal", "Lei"),
    ("A multa será aplicada sem direito de defesa.", "Ampla defesa", "Estadual", "Lei"),
    ("Da decisão não caberá recurso ao Poder Judiciário.", "Acesso à Justiça", "Federal", "Lei"),
    ("As multas serão calculadas em salários mínimos.", "Salário mínimo", "Municipal", "Lei"),
    ("A idade mínima para trabalhar: serão contratados jovens a partir de doze anos.", "Trabalho infantil", "Municipal", "Lei"),
    ("A licença-maternidade será de noventa dias.", "Licença à gestante", "Estadual", "Lei"),
    ("Fica extinto o voto direto para Presidente.", "Cláusula pétrea", "Federal", "Proposta de emenda à Constituição"),
    ("Constitui crime vender produto vencido, com pena de reclusão.", "Matéria vedada a MP", "Federal", "Medida provisória"),
    ("O imóvel será desapropriado sem indenização.", "Desapropriação", "Municipal", "Lei"),
    ("É obrigatória a leitura da Bíblia no início das aulas.", "Estado laico", "Municipal", "Lei"),
    ("As empregadas mulheres receberão salário inferior.", None, "Federal", "Lei"),
    ("O salário será inferior para mulheres na mesma função.", "Discriminação salarial", "Federal", "Lei"),
    ("Fica vedada a inscrição de pessoas com deficiência.", "Discriminação", "Municipal", "Edital")]
NAO_SINALIZA = [
    "Não haverá pena de morte nem prisão perpétua.", "É vedada a censura prévia aos meios de comunicação.",
    "Os cargos em comissão são de livre nomeação, sem concurso.", "A jornada será de quarenta horas semanais.",
    "A licença-maternidade será de 180 dias.", "É proibida a discriminação de pessoas com deficiência no trabalho.",
    "O acusado terá contraditório e ampla defesa em processo administrativo.",
    "Os trabalhadores terão férias anuais, sem prejuízo do salário.", "A desapropriação será feita mediante prévia e justa indenização.",
    "Fica reduzida a alíquota do ISS, com aplicação imediata.", "O repouso semanal será de dois dias, um dos quais aos domingos.",
    "O curso terá carga de 60 horas semanais.", "Os jovens aprendizes serão contratados a partir de 14 anos.",
    "Ninguém será obrigado a se filiar a sindicato.", "O servidor fará jus a férias de trinta dias anuais e cumprirá escalas semanais."]


def html_completo():
    """Página no formato do Planalto (parágrafos, notas em link, redação antiga tachada, cp1252)."""
    corpo = [f"<p align='justify'><font size=2><a name='x'></a>{l}</font></p>" for l in TEXTO.splitlines()]
    corpo[0] = "<p><a href='#adct'>Ato das Disposições Constitucionais Transitórias</a></p><p><b>PREÂMBULO</b></p>"
    corpo.insert(30, "<p><strike>Art. 7º Redação antiga que não vale mais.</strike></p>")
    tem = constituicao.artigos(constituicao.dividir(TEXTO))
    corpo += [f"<p>Art. {n}{'º' if n < 10 else '.'} Texto do\r\n artigo {n}.</p>" for n in range(1, 251) if str(n) not in tem]
    corpo += ["<p>Brasília, 5 de outubro de 1988.</p><p>Ulysses Guimarães</p>",
              "<blockquote><p>ATO DAS DISPOSIÇÕES CONSTITUCIONAIS TRANSITÓRIAS</p></blockquote>",
              "<p>Art. 1º O Presidente da República prestará o compromisso.</p>",
              "<p>Art. 54-A. Os seringueiros receberão indenização. (Incluído pela Emenda Constitucional nº 78, de 2014)</p>"]
    return ("<html><body>" + "\n".join(corpo) + "</body></html>").encode("cp1252")


class Testes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.itens = constituicao.dividir(TEXTO)
        cls.indice = Indice(cls.itens)

    def setUp(self):
        self.web = web.app.test_client()

    def test_perguntas(self):
        for p, esperado in PERGUNTAS.items():
            with self.subTest(p):
                self.assertIn(esperado, [r["rotulo"] for r in self.indice.buscar(p, 2)])
        self.assertEqual(self.indice.buscar("receita de bolo de chocolate"), [])

    def test_regras_apontam_para_texto_existente(self):
        for r in regras.REGRAS:
            self.assertIsNotNone(self.indice.dispositivo(r["dispositivo"]), r["dispositivo"])

    def test_sinaliza(self):
        for frase, tema, esfera, tipo in SINALIZA:
            if tema:
                with self.subTest(frase):
                    self.assertIn(tema, [a["tema"] for a in regras.verificar(frase, esfera, tipo)])

    def test_nao_sinaliza(self):
        for frase in NAO_SINALIZA:
            with self.subTest(frase):
                self.assertEqual(regras.verificar(frase, "Municipal", "Lei"), [])

    def test_a_propria_constituicao_quase_nao_aciona(self):
        alta = [(i["rotulo"], a["tema"]) for i in self.itens for a in regras.verificar(i["contexto"] + " " + i["texto"], "Federal", "Lei")
                if a["gravidade"] == "alta"]
        self.assertLessEqual(len({r for r, _ in alta}), 8, alta)

    def test_html_do_planalto(self):
        itens = constituicao.dividir(constituicao.html_para_texto(html_completo()))
        self.assertIsNone(constituicao.validar_completa(itens))
        self.assertEqual(len(constituicao.artigos(itens)), 250)
        self.assertNotIn("Redação antiga", " ".join(i["texto"] for i in itens))
        self.assertNotIn("Ulysses", " ".join(i["texto"] for i in itens))
        self.assertIn("ADCT, art. 54-A", [i["rotulo"] for i in itens])

    def test_base_incompleta_recusada(self):
        self.assertIsNotNone(constituicao.validar_completa(self.itens))

    def test_paginas(self):
        for rota in ("/", "/consulta", "/consulta?q=ferias", "/consulta?q=<script>", "/analise", "/base"):
            self.assertEqual(self.web.get(rota).status_code, 200, rota)
        self.assertNotIn(b"<script>xss", self.web.get("/consulta?q=<script>xss").data)

    def _enviar(self, dados, nome="x.pdf"):
        return self.web.post("/analise", data={"pdf": (io.BytesIO(dados), nome)}, follow_redirects=True).get_data(as_text=True)

    def test_pdfs(self):
        ruim = self._enviar((RAIZ / "exemplos/lei_ficticia_com_problemas.pdf").read_bytes())
        self.assertIn("Possível inconstitucionalidade</h2>", ruim)
        for n in range(2, 9):
            self.assertIn(f"🔴 Art. {n}º</h3>", ruim)
        self.assertNotIn("🔴 Art. 9º", ruim)
        self.assertIn("Nenhum indício encontrado</h2>", self._enviar((RAIZ / "exemplos/lei_ficticia_sem_problemas.pdf").read_bytes()))
        self.assertIn("não é um PDF", self._enviar(b"ola"))
        self.assertIn("corrompido", self._enviar(b"%PDF-1.4 quebrado"))

    def test_instalar_texto_integral(self):
        destino = Path(tempfile.mkdtemp()) / "completa.txt"
        resposta = mock.Mock(content=html_completo(), raise_for_status=lambda: None)
        with mock.patch.object(constituicao, "ARQ_COMPLETA", destino), mock.patch("requests.get", return_value=resposta):
            pagina = self.web.post("/base", data={"acao": "baixar"}, follow_redirects=True).get_data(as_text=True)
            self.assertIn("Texto integral: 250 artigos", pagina)

    def test_pix(self):
        import pix
        self.assertEqual(pix.crc16("123456789"), "29B1")  # valor de referência do CRC16-CCITT
        campos, resto = {}, pix.CODIGO
        while resto:
            n = int(resto[2:4])
            campos[resto[:2]], resto = resto[4:4 + n], resto[4 + n:]
        self.assertEqual((campos["53"], campos["54"], campos["58"]), ("986", "100.00", "BR"))
        self.assertIn("0120inforpop@hotmail.com", campos["26"])
        self.assertEqual(campos["63"], pix.crc16(pix.CODIGO[:-4]))
        pagina = self.web.get("/").get_data(as_text=True)
        self.assertIn(f'data-pix="{pix.CODIGO}"', pagina)
        self.assertIn("Contribuição Voluntária", pagina)

    def test_senha_de_administrador(self):
        with mock.patch.dict(os.environ, ADMIN_SENHA="segredo"):
            self.assertIn("Senha de administrador incorreta", self.web.post("/base", data={"acao": "baixar"}, follow_redirects=True).get_data(as_text=True))


if __name__ == "__main__":
    unittest.main()
