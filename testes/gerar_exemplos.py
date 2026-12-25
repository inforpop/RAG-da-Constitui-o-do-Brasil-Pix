"""Gera os dois PDFs fictícios da pasta exemplos (precisa de: pip install reportlab)."""
from pathlib import Path
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

DESTINO = Path(__file__).parent.parent / "exemplos"
RUIM = """LEI MUNICIPAL Nº 999 (EXEMPLO FICTÍCIO PARA TESTE)
O Prefeito do Município de Vila Exemplo faz saber que a Câmara Municipal aprovou e ele sanciona a seguinte lei:
Art. 1º Esta lei dispõe sobre normas gerais do Município.
Art. 2º Os jornais e sites locais só poderão publicar notícias sobre a administração mediante autorização prévia da Prefeitura.
Art. 3º As reuniões e passeatas em praça pública dependem de autorização da Secretaria de Governo.
Art. 4º Os cargos efetivos de motorista serão providos sem concurso público, por indicação do Prefeito.
Art. 5º Somente homens poderão se inscrever para a vaga de guarda municipal.
Art. 6º Os servidores cumprirão jornada de quarenta e quatro (44) horas semanais, com um dia de repouso semanal.
Art. 7º Fica aumentada a alíquota do ISS para 5%, com cobrança imediata a partir da data da publicação.
Art. 8º Constitui crime pichar muro público, com pena de detenção de seis meses.
Art. 9º O Município manterá programa de vacinação e de atendimento básico nos postos de saúde.
Art. 10. Esta lei entra em vigor na data de sua publicação."""
BOA = """LEI MUNICIPAL Nº 998 (EXEMPLO FICTÍCIO PARA TESTE)
O Prefeito do Município de Vila Exemplo faz saber que a Câmara Municipal aprovou e ele sanciona a seguinte lei:
Art. 1º Fica instituído o Programa Municipal de Leitura nas escolas públicas do Município.
Art. 2º O programa atenderá todos os alunos, vedada qualquer discriminação de origem, raça, sexo, cor ou idade.
Art. 3º As bibliotecas escolares serão abertas à comunidade, independentemente de censura ou licença sobre o acervo.
Art. 4º Os bibliotecários serão admitidos por concurso público de provas e títulos, com jornada de quarenta horas semanais.
Art. 5º As despesas correrão por conta de dotação orçamentária própria.
Art. 6º Esta lei entra em vigor na data de sua publicação."""

DESTINO.mkdir(exist_ok=True)
for nome, texto in (("lei_ficticia_com_problemas.pdf", RUIM), ("lei_ficticia_sem_problemas.pdf", BOA)):
    e = getSampleStyleSheet()
    partes = []
    for i, linha in enumerate(texto.splitlines()):
        partes += [Paragraph(linha, e["Heading2"] if i == 0 else e["BodyText"]), Spacer(1, 8)]
    SimpleDocTemplate(str(DESTINO / nome), pagesize=A4, title=nome).build(partes)
