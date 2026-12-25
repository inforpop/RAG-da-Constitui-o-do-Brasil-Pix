"""Leitura do texto da Constituição (TXT, HTML do Planalto ou PDF) e divisão em dispositivos."""
import re
from collections import OrderedDict
from html.parser import HTMLParser
from pathlib import Path

PASTA = Path(__file__).parent / "dados"
ARQ_BASE = PASTA / "constituicao_base.txt"          # seleção que acompanha o projeto
ARQ_COMPLETA = PASTA / "constituicao_completa.txt"  # criado ao carregar o texto integral
URL_PLANALTO = "https://www.planalto.gov.br/ccivil_03/constituicao/ConstituicaoCompilado.htm"

RE_ART = re.compile(r"^Art\.?\s*(\d{1,3})\s*(?:[º°ª]|o(?=[\s.\-–]))?\s*(-\s?[A-Z](?![a-zà-ú]))?\s*[.\-–—]?\s*(.*)$", re.S)
RE_PAR = re.compile(r"^(?:§\s*(\d+)\s*(?:[º°ª]|o(?=[\s.\-–]))?\s*(-[A-Z])?|(Parágrafo único))\s*[.\-–—]*\s*(.*)$", re.S)
RE_INC = re.compile(r"^([IVXLC]+(?:-[A-Z])?)\s*[-–—]\s*(.*)$", re.S)
RE_ALI = re.compile(r"^([a-z])\)\s*(.*)$", re.S)
RE_TIT = re.compile(r"^(TÍTULO|CAPÍTULO|SEÇÃO|SUBSEÇÃO)\s+([IVXLC]+(?:-[A-Z])?)\s*(.*)$", re.I)
RE_NOTA = re.compile(
    r"\(\s*(?:Redação dad|Incluíd|Revogad|Vide|Regulamento|Vigência|Produção de efeito|Renumerad|Acrescid|Transformad)[^()]*\)", re.I)
RE_EC = re.compile(r"Emenda Constitucional\s*n[º°o.]*\s*(\d+)", re.I)
MARCADORES = (RE_ART, RE_PAR, RE_INC, RE_ALI, RE_TIT)


class _TextoHTML(HTMLParser):
    """Extrai o texto por blocos e ignora trechos tachados (redações revogadas)."""
    BLOCOS = {"p", "div", "br", "tr", "td", "li", "h1", "h2", "h3", "h4", "blockquote", "table"}
    IGNORAR = {"strike", "s", "del", "script", "style", "title"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.partes, self.pular = [], 0

    def handle_starttag(self, tag, attrs):
        if tag in self.IGNORAR:
            self.pular += 1
        elif tag in self.BLOCOS:
            self.partes.append("\x00")

    def handle_endtag(self, tag):
        if tag in self.IGNORAR:
            self.pular = max(0, self.pular - 1)
        elif tag in self.BLOCOS:
            self.partes.append("\x00")

    def handle_data(self, dado):
        if not self.pular:
            self.partes.append(dado)


def html_para_texto(bruto: bytes) -> str:
    try:
        html = bruto.decode("utf-8")
    except UnicodeDecodeError:
        html = bruto.decode("cp1252", errors="replace")
    leitor = _TextoHTML()
    leitor.feed(html)
    leitor.close()
    linhas = (" ".join(b.split()) for b in "".join(leitor.partes).split("\x00"))
    return "\n".join(l for l in linhas if l)


def _limpar(texto):
    """Separa as notas de redação do texto e devolve (texto, nº da última emenda citada)."""
    emendas = [int(n) for nota in RE_NOTA.findall(texto) for n in RE_EC.findall(nota)
               if not nota.lstrip("( ").lower().startswith("vide")]
    texto = RE_NOTA.sub(" ", texto)
    texto = " ".join(texto.replace("\ufeff", " ").split())
    return re.sub(r"\s+([;:,.])", r"\1", texto), (max(emendas) if emendas else None)


def _juntar_linhas(texto):
    """Junta linhas quebradas (comum em PDF): só abre bloco novo quando há marcador legal."""
    blocos, apos_titulo = [], False
    for linha in texto.splitlines():
        linha = re.sub(r"^[^\wÀ-ÿ§(]+(?=Art)", "", " ".join(linha.split()))
        if not linha or re.fullmatch(r"\d{1,4}", linha) or re.match(r"^https?://", linha):
            continue
        maiuscula = linha.isupper() and len(linha) > 5
        novo = any(r.match(linha) for r in MARCADORES) or maiuscula or apos_titulo \
            or linha.startswith(("Brasília, 5 de outubro", "Nós, representantes"))
        if novo or not blocos:
            blocos.append(linha)
        else:
            blocos[-1] += " " + linha
        m = RE_TIT.match(linha)
        apos_titulo = bool(m) and not m.group(3)
    return blocos


def dividir(texto):
    """Transforma o texto corrido em uma lista de dispositivos com a citação de cada um."""
    itens, parte = [], "CF"
    tit = OrderedDict()
    art = par = inc = None
    textos = {}
    iniciou, ignorar, espera_nome = False, False, None

    def adicionar(rotulo, conteudo, pai, nivel):
        conteudo, ec = _limpar(conteudo)
        if not conteudo or re.fullmatch(r"\(?revogad[oa]s?\)?[.;]?", conteudo, re.I):
            return
        prefixo = "ADCT, " if parte == "ADCT" else ""
        itens.append({
            "id": len(itens), "parte": parte, "artigo": art or "Preâmbulo",
            "rotulo": prefixo + rotulo, "texto": conteudo, "contexto": pai or "",
            "titulo": "ADCT" if parte == "ADCT" else tit.get("TÍTULO", "Preâmbulo"),
            "secao": " › ".join(v for k, v in tit.items() if k != "TÍTULO"),
            "emenda": ec, "nivel": nivel})

    for bloco in _juntar_linhas(texto):
        if bloco.upper().startswith("PREÂMBULO"):
            iniciou = True
            continue
        if not iniciou:
            continue
        if bloco.isupper() and bloco.startswith("ATO DAS DISPOSIÇÕES CONSTITUCIONAIS TRANSITÓRIAS") and art:
            parte, ignorar, art, par, inc = "ADCT", False, None, None, None
            tit.clear()
            continue
        if bloco.startswith("Brasília, 5 de outubro"):
            ignorar = True
        if ignorar:
            continue
        m = RE_TIT.match(bloco)
        if m:
            nivel = m.group(1).upper()
            ordem = ["TÍTULO", "CAPÍTULO", "SEÇÃO", "SUBSEÇÃO"]
            for n in ordem[ordem.index(nivel):]:
                tit.pop(n, None)
            nome = _limpar(m.group(3))[0]
            tit[nivel] = f"{nivel.capitalize()} {m.group(2).upper()}" + (f" – {_nome(nome)}" if nome else "")
            espera_nome = None if nome else nivel
            continue
        if espera_nome:
            tit[espera_nome] += f" – {_nome(_limpar(bloco)[0])}"
            espera_nome = None
            continue
        if bloco.startswith("Nós, representantes"):
            adicionar("Preâmbulo", bloco, "", 0)
            continue
        m = RE_ART.match(bloco)
        if m:
            n = m.group(1) + (m.group(2) or "").replace(" ", "")
            art, par, inc = n, None, None
            sufixo = "º" if n.isdigit() and int(n) < 10 else ""
            textos = {"art": _limpar(m.group(3))[0], "rot": f"art. {n}{sufixo}"}
            adicionar(textos["rot"], m.group(3), "", 0)
            continue
        if not art:
            continue
        m = RE_PAR.match(bloco)
        if m:
            inc = None
            if m.group(3):
                par = "parágrafo único"
            else:
                par = f"§ {m.group(1)}{'º' if int(m.group(1)) < 10 else ''}{m.group(2) or ''}"
            textos["par"] = _limpar(m.group(4))[0]
            adicionar(f"{textos['rot']}, {par}", m.group(4), textos["art"], 1)
            continue
        base = textos["rot"] + (f", {par}" if par else "")
        pai = textos.get("par") if par else textos["art"]
        m = RE_INC.match(bloco)
        if m:
            inc = m.group(1)
            textos["inc"] = _limpar(m.group(2))[0]
            adicionar(f"{base}, {inc}", m.group(2), pai, 2)
            continue
        m = RE_ALI.match(bloco)
        if m:
            onde = f"{base}, {inc}" if inc else base
            acima = f"{pai} {textos['inc']}" if inc else pai
            adicionar(f"{onde}, “{m.group(1)}”", m.group(2), acima, 3)
    return itens


def _nome(texto):
    if not texto.isupper():
        return texto
    pequenas = {"da", "de", "do", "das", "dos", "e", "a", "o", "em"}
    palavras = texto.lower().split()
    return " ".join(p if p in pequenas and i else p.capitalize() for i, p in enumerate(palavras))


def artigos(itens, parte="CF"):
    return {i["artigo"] for i in itens if i["parte"] == parte and i["artigo"] != "Preâmbulo"}


def validar_completa(itens):
    """Recusa arquivo que não pareça ser a Constituição inteira. Devolve mensagem de erro ou None."""
    achados = artigos(itens)
    faltam = [str(n) for n in range(1, 251) if str(n) not in achados]
    if len(faltam) > 8:
        return (f"O arquivo tem só {len(achados)} artigos reconhecidos da Constituição "
                "(o texto integral tem 250). A base atual foi mantida.")
    if not any("legalidade, impessoalidade" in i["texto"] for i in itens):
        return "O texto não parece ser o da Constituição de 1988. A base atual foi mantida."
    return None


def carregar():
    completa = ARQ_COMPLETA.exists()
    arq = ARQ_COMPLETA if completa else ARQ_BASE
    itens = dividir(arq.read_text(encoding="utf-8"))
    ecs = [i["emenda"] for i in itens if i["emenda"]]
    return {"itens": itens, "completa": completa, "ultima_ec": max(ecs) if ecs else None,
            "n_artigos": len(artigos(itens)), "n_adct": len(artigos(itens, "ADCT"))}


def salvar_completa(texto):
    itens = dividir(texto)
    erro = validar_completa(itens)
    if erro:
        raise ValueError(erro)
    tmp = ARQ_COMPLETA.with_suffix(".tmp")
    tmp.write_text(texto, encoding="utf-8")
    tmp.replace(ARQ_COMPLETA)
    return itens


def baixar_planalto():
    import requests
    r = requests.get(URL_PLANALTO, timeout=90, headers={"User-Agent": "Mozilla/5.0 (RAG-Constituicao)"})
    r.raise_for_status()
    return salvar_completa(html_para_texto(r.content))
