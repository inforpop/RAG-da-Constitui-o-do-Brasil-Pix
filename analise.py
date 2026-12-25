"""Leitura do PDF enviado e comparação de cada trecho com a Constituição."""
import io
import re

from pypdf import PdfReader

from busca import normalizar
from regras import verificar

RESULTADOS = {
    "conflito": dict(icone="🔴", titulo="Possível inconstitucionalidade",
                     frase="Há trechos que parecem contrariar a Constituição."),
    "analise": dict(icone="🟡", titulo="Exige análise jurídica",
                    frase="Há trechos que podem ou não ser válidos, conforme o caso concreto."),
    "sem_indicio": dict(icone="🟢", titulo="Nenhum indício encontrado",
                        frase="Nenhum trecho acionou os sinais de alerta. Isso não garante que o texto seja constitucional."),
}


def ler_pdf(dados: bytes, max_paginas=200):
    """Devolve (texto, avisos). Usa OCR nas páginas escaneadas quando o Tesseract está instalado."""
    if not dados[:1024].lstrip().startswith(b"%PDF"):
        raise ValueError("O arquivo enviado não é um PDF.")
    try:
        leitor = PdfReader(io.BytesIO(dados))
        if leitor.is_encrypted and not leitor.decrypt(""):
            raise ValueError("O PDF está protegido por senha. Envie uma cópia sem senha.")
        total = len(leitor.pages)
        paginas = [(p.extract_text() or "") for p in leitor.pages[:max_paginas]]
    except ValueError:
        raise
    except Exception as e:
        raise ValueError("Não foi possível abrir o PDF. O arquivo pode estar corrompido.") from e
    avisos = []
    if total > max_paginas:
        avisos.append(f"O PDF tem {total} páginas; foram lidas as {max_paginas} primeiras.")
    vazias = [i for i, t in enumerate(paginas) if len(t.strip()) < 20]
    if vazias:
        lidas = _ocr(dados, vazias[:30], paginas)
        if lidas:
            avisos.append(f"{lidas} página(s) escaneada(s) lida(s) por OCR. Confira os trechos com o original.")
        sobrou = len(vazias) - lidas
        if sobrou:
            avisos.append(f"{sobrou} página(s) sem texto legível não entraram na análise.")
    texto = "\n".join(paginas)
    if len(re.findall(r"\w{3,}", texto)) < 15:
        raise ValueError("Não há texto suficiente no PDF. Se ele for escaneado, instale o Tesseract OCR "
                         "(veja o README) ou envie um PDF com texto selecionável.")
    return texto, avisos


def _ocr(dados, indices, paginas):
    try:
        import pytesseract
        from pdf2image import convert_from_bytes
        feitas = 0
        for i in indices:
            img = convert_from_bytes(dados, dpi=200, first_page=i + 1, last_page=i + 1)[0]
            t = pytesseract.image_to_string(img, lang="por")
            if len(t.strip()) >= 20:
                paginas[i] = t
                feitas += 1
        return feitas
    except Exception:  # OCR é opcional: sem Tesseract/Poppler o app segue funcionando
        return 0


def identificar(texto):
    """Descobre o tipo de norma e a esfera pelo cabeçalho do documento."""
    n = normalizar(" ".join(texto[:2500].split()))
    tipos = [("Proposta de emenda à Constituição", r"proposta de emenda (a|constitucional)|\bpec n|emenda constitucional n"),
             ("Medida provisória", r"medida provisoria n|adota a seguinte medida provisoria"),
             ("Projeto de lei", r"projeto de lei"), ("Lei complementar", r"lei complementar (municipal |estadual )?n"),
             ("Decreto", r"\bdecreto (municipal |estadual )?n"), ("Portaria", r"\bportaria n"), ("Resolução", r"\bresolucao n"),
             ("Edital", r"\bedital\b"), ("Contrato", r"\bcontrato de\b|contratante"), ("Lei", r"\blei (municipal |estadual |ordinaria )?n")]
    # vale o tipo que aparece primeiro no texto
    posicoes = [(m.start(), nome) for nome, p in tipos if (m := re.search(p, n))]
    tipo = min(posicoes)[1] if posicoes else "Documento"
    if tipo in ("Medida provisória", "Proposta de emenda à Constituição"):
        esfera = "Federal"
    else:
        esferas = [("Municipal", r"prefeit\w+|camara municipal|\bmunicipio de|lei municipal|decreto municipal"),
                   ("Estadual", r"governador\w*|assembleia legislativa|estado d[eoa] [a-z ]{3,30}, faz|lei estadual|decreto estadual"),
                   ("Federal", r"presidente da republica|congresso nacional|camara dos deputados|senado federal")]
        pos = [(m.start(), nome) for nome, p in esferas if (m := re.search(p, n))]
        esfera = min(pos)[1] if pos else "Não identificada"
    return tipo, esfera


def separar(texto):
    """Divide por artigos; se não houver, por parágrafos."""
    linhas = []
    for l in texto.splitlines():
        l = " ".join(l.split())
        if l and not re.fullmatch(r"(p[áa]g(ina)?\.?\s*)?\d+(\s*(/|de)\s*\d+)?", l, re.I):
            linhas.append(l)
    marca = re.compile(r"^(Art(igo|\.)?\s*\d+|CL[ÁA]USULA\b|Cl[áa]usula\b)", re.I)
    if sum(bool(marca.match(l)) for l in linhas) >= 2:
        blocos, atual = [], []
        for l in linhas:
            # "art. 5º da Constituição" no começo de uma linha quebrada não abre artigo novo
            if marca.match(l) and not (l[0].islower()):
                if atual:
                    blocos.append(" ".join(atual))
                atual = [l]
            else:
                atual.append(l)
        blocos.append(" ".join(atual))
    else:
        corrido = re.sub(r"-\s+(?=[a-zà-ú])", "", " ".join(linhas))
        frases = re.split(r"(?<=[.;!?])\s+(?=[A-ZÀ-Ú“\"])", corrido)
        blocos, atual = [], ""
        for f in frases:
            if len(atual) + len(f) > 500 and atual:
                blocos.append(atual)
                atual = ""
            atual = (atual + " " + f).strip()
        blocos.append(atual)
    return [b for b in blocos if len(b) > 25]


def _nome_trecho(bloco, n):
    m = re.match(r"^(Art(?:igo|\.)?\s*\d+(?:\.\d+)?\s*[ºo°]?(?:-[A-Z])?|Cl[áa]usula\s+\S+)", bloco, re.I)
    if m:
        return re.sub(r"(?<=\d)o$", "º", " ".join(m.group(1).split()).rstrip(".:-"))
    return "Abertura" if n == 0 else f"Trecho {n + 1}"


def analisar(texto, indice, tipo=None, esfera=None):
    tipo_auto, esfera_auto = identificar(texto)
    tipo, esfera = tipo or tipo_auto, esfera or esfera_auto
    trechos = []
    for n, bloco in enumerate(separar(texto)):
        alertas = verificar(bloco, esfera, tipo)
        for a in alertas:
            a["fonte"] = indice.dispositivo(a["dispositivo"])
        usados = {a["dispositivo"] for a in alertas}
        relacionados = [r for r in indice.buscar(_sem_citacoes(bloco), k=4, expandir=False)
                        if r["rotulo"] not in usados and r["nota"] >= 0.17][:2]
        nivel = "conflito" if any(a["gravidade"] == "alta" for a in alertas) else "analise" if alertas else "sem_indicio"
        trechos.append(dict(nome=_nome_trecho(bloco, n), texto=bloco, alertas=alertas,
                            relacionados=relacionados, nivel=nivel))
    niveis = [t["nivel"] for t in trechos]
    geral = "conflito" if "conflito" in niveis else "analise" if "analise" in niveis else "sem_indicio"
    return dict(tipo=tipo, esfera=esfera, trechos=trechos, geral=geral, **RESULTADOS[geral],
                n_conflito=niveis.count("conflito"), n_analise=niveis.count("analise"), n_ok=niveis.count("sem_indicio"))


def _sem_citacoes(t):
    return re.sub(r"\bart(igo|\.)?\s*\d+\S*", " ", t, flags=re.I)
