"""Etapa de recuperação (o "R" do RAG): índice TF-IDF por palavras e por trechos de palavras."""
import re
import unicodedata

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

PARADAS = set("""a o as os um uma uns umas de do da dos das em no na nos nas por pelo pela pelos pelas para com sem
que e ou se ao aos sua seu suas seus este esta esse essa isso isto como qual quais quando onde quem ser sao foi
e esta ha ter tem pode podem deve devem sobre entre ate mais menos muito nao sim diz fala constituicao federal
artigo brasil brasileira existe direito lei eu meu minha posso alguem algo cada todo toda todos todas""".split())

# Linguagem do dia a dia -> termos usados no texto constitucional
SINONIMOS = {
    r"jornada|horas? (de trabalho|por semana|semana)|escala|carga horaria": "duracao trabalho normal horas diarias semanais",
    r"6x1|5x2|folga|descanso": "repouso semanal remunerado dias",
    r"bebe|gravida|maternidade|gestante": "licenca gestante maternidade cento vinte dias",
    r"\bpai\b|paternidade": "licenca paternidade",
    r"demissao|demitid|mandad[oa] embora": "despedida arbitraria justa causa",
    r"\b13o?\b|decimo terceiro": "decimo terceiro salario remuneracao integral",
    r"hora extra|horas extras": "servico extraordinario superior cinquenta por cento",
    r"\bsus\b|saude|hospital|remedio|medic[oa]": "saude direito todos dever acesso universal igualitario acoes servicos sistema unico",
    r"escola|faculdade|aula|universidade": "educacao ensino",
    r"internet|vazamento|lgpd|dados": "protecao dados pessoais meios digitais",
    r"polici\w* .*casa|entrar .*casa|invadir": "casa asilo inviolavel morador flagrante determinacao judicial",
    r"impost\w* .*(igreja|templo|culto)": "entidades religiosas templos qualquer culto organizacoes assistenciais beneficentes",
    r"religi|igreja|culto|laico": "consciencia crenca cultos religiosos igrejas templos",
    r"liberdade de expressao|censura|opiniao|imprensa": "manifestacao pensamento expressao comunicacao censura licenca",
    r"protest|manifestacao na rua|passeata|reuniao": "reunir-se pacificamente locais abertos publico autorizacao",
    r"concurso|servidor|cargo publico": "investidura cargo emprego publico concurso provas titulos",
    r"imposto|tributo|taxa": "tributo cobrar instituir impostos exigir aumentar",
    r"nepotismo|corrupcao": "moralidade impessoalidade improbidade administrativa",
    r"\bmp\b|medida provisoria": "medidas provisorias relevancia urgencia",
    r"clausula petrea|petreas": "deliberacao proposta emenda tendente abolir garantias individuais",
    r"\bpec\b|mudar a constituicao|emenda": "constituicao emendada proposta tres quintos dois turnos",
    r"racis|preconceito|negr[oa]": "racismo raca cor discriminacao preconceitos",
    r"deficien|\bpcd\b|cadeirante": "portadoras portador deficiencia reservara percentual cargos discriminacao",
    r"maioridade|menor de idade": "menores dezoito anos penalmente inimputaveis",
    r"advogado gratuito|defensor": "assistencia juridica integral gratuita insuficiencia recursos",
    r"tres poderes|separacao dos poderes": "poderes uniao independentes harmonicos legislativo executivo judiciario",
    r"inconstitucional": "acao direta inconstitucionalidade supremo tribunal guarda",
    r"meio ambiente|desmatamento|poluicao": "meio ambiente ecologicamente equilibrado florestas",
    r"divida|devedor": "prisao civil divida obrigacao alimenticia",
}


def normalizar(t):
    t = unicodedata.normalize("NFD", t.lower())
    return "".join(c for c in t if unicodedata.category(c) != "Mn").replace("º", "o").replace("ª", "a")


def radical(p):
    """Redutor simples de sufixos do português (plural, gênero e terminações comuns)."""
    for fim, troca in (("coes", "cao"), ("soes", "sao"), ("oes", "ao"), ("ais", "al"), ("eis", "el"), ("res", "r"),
                       ("ns", "m"), ("s", "")):
        if p.endswith(fim) and len(p) - len(fim) >= 3:
            p = p[:-len(fim)] + troca
            break
    for fim in ("amento", "imento", "mente", "acao", "icao", "idade", "ismo", "ista", "ando", "endo", "ado", "ido",
                "ada", "ida", "ar", "er", "ir", "a", "o", "e"):
        if p.endswith(fim) and len(p) - len(fim) >= 4:
            return p[:-len(fim)]
    return p


def tokens(t):
    return [radical(p) for p in re.findall(r"[a-z0-9]+", normalizar(t)) if p not in PARADAS and len(p) > 1]


class Indice:
    def __init__(self, itens):
        self.itens = itens
        textos = [i["texto"] for i in itens]
        contexto = [f'{i["contexto"]} {i["secao"]} {i["titulo"]}' for i in itens]
        self.v_pal = TfidfVectorizer(analyzer=self._ngramas, sublinear_tf=True)
        self.v_car = TfidfVectorizer(preprocessor=normalizar, analyzer="char_wb", ngram_range=(4, 5),
                                     sublinear_tf=True, min_df=1)
        self.v_pal.fit([a + " " + b for a, b in zip(textos, contexto)])
        self.m_txt = self.v_pal.transform(textos)
        self.m_ctx = self.v_pal.transform(contexto)
        self.m_car = self.v_car.fit_transform(textos)

    @staticmethod
    def _ngramas(t):
        p = tokens(t)
        return p + [f"{a}_{b}" for a, b in zip(p, p[1:])]

    def buscar(self, consulta, k=5, expandir=True):
        direto = self._citacao(consulta)
        if direto:
            return direto
        n = normalizar(consulta)
        extra = " ".join(v for p, v in SINONIMOS.items() if re.search(p, n)) if expandir else ""
        q = self.v_pal.transform([consulta])
        nota = 0.60 * (self.m_txt @ q.T).toarray().ravel() + 0.15 * (self.m_ctx @ q.T).toarray().ravel()
        nota += 0.25 * (self.m_car @ self.v_car.transform([consulta]).T).toarray().ravel()
        if extra:
            nota += 0.60 * (self.m_txt @ self.v_pal.transform([extra]).T).toarray().ravel()
        ordem = np.argsort(-nota)[:k]
        return [dict(self.itens[i], nota=round(float(nota[i]), 3)) for i in ordem if nota[i] >= 0.08]

    def _citacao(self, consulta):
        """Pergunta do tipo "art. 5º, XI" devolve o próprio dispositivo."""
        m = re.search(r"\bart(?:igo|\.)?\s*(\d{1,3})\s*(?:o\b)?(-[a-z])?", normalizar(consulta))
        if not m:
            return None
        art = m.group(1) + (m.group(2) or "").upper()
        parte = "ADCT" if "adct" in consulta.lower() else "CF"
        do_art = [i for i in self.itens if i["artigo"] == art and i["parte"] == parte]
        resto = consulta[consulta.lower().find(m.group(1)) + len(m.group(1)):]
        inc = re.search(r"\b([IVXLC]+(?:-[A-Z])?)\b", resto)
        par = re.search(r"§\s*(\d+)", resto)
        if par:
            do_art = [i for i in do_art if re.search(rf"§ {par.group(1)}(º|,|$)", i["rotulo"])] or do_art
        if inc:
            do_art = [i for i in do_art if re.search(rf", {re.escape(inc.group(1))}(,|$)", i["rotulo"])] or do_art
        return [dict(i, nota=1.0) for i in do_art] or None

    def dispositivo(self, rotulo):
        return next((i for i in self.itens if i["rotulo"] == rotulo), None)
