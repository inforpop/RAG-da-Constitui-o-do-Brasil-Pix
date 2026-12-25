"""RAG da Constituição do Brasil: consulta por pergunta e análise de PDF, com dashboard em Flask."""
import hmac
import json
import os
import secrets
import sqlite3
from collections import Counter
from contextlib import closing
from pathlib import Path

from flask import Flask, flash, redirect, render_template, request, send_from_directory, url_for

import analise
import constituicao
import gerador
import pix
from busca import Indice

app = Flask(__name__)
app.config.update(MAX_CONTENT_LENGTH=15 * 1024 * 1024, SECRET_KEY=os.environ.get("SECRET_KEY") or secrets.token_hex(32),
                  SESSION_COOKIE_SAMESITE="Lax")
BANCO = Path(os.environ.get("BANCO", constituicao.PASTA / "historico.db"))
EXEMPLOS = ["Qual é a jornada máxima de trabalho?", "A polícia pode entrar na minha casa?",
            "Existe pena de morte no Brasil?", "O que é cláusula pétrea?", "art. 5º, LXXIX"]
_cache = {}


def base():
    """Carrega a base e o índice; recarrega sozinho quando o texto integral é instalado."""
    arq = constituicao.ARQ_COMPLETA if constituicao.ARQ_COMPLETA.exists() else constituicao.ARQ_BASE
    chave = (str(arq), arq.stat().st_mtime_ns)
    if _cache.get("chave") != chave:
        dados = constituicao.carregar()
        _cache.update(dados=dados, indice=Indice(dados["itens"]), chave=chave)
    return _cache["dados"], _cache["indice"]


def bd():
    con = sqlite3.connect(BANCO, timeout=10)
    con.row_factory = sqlite3.Row
    con.execute("""CREATE TABLE IF NOT EXISTS historico (id INTEGER PRIMARY KEY, quando TEXT DEFAULT
                   (datetime('now','localtime')), tipo TEXT, descricao TEXT, resultado TEXT, temas TEXT)""")
    return con


def registrar(tipo, descricao, resultado="", temas=()):
    with closing(bd()) as con, con:
        con.execute("INSERT INTO historico (tipo, descricao, resultado, temas) VALUES (?,?,?,?)",
                    (tipo, descricao[:200], resultado, json.dumps(list(temas), ensure_ascii=False)))


def barras(contagem):
    maior = max((n for _, n in contagem), default=1)
    return [dict(nome=k, n=n, pct=round(100 * n / maior, 1)) for k, n in contagem]


@app.context_processor
def comuns():
    dados, _ = base()
    return dict(base=dados, ia_ativa=gerador.ativo(), resultados=analise.RESULTADOS, pix_codigo=pix.CODIGO)


@app.get("/")
def painel():
    dados, _ = base()
    with closing(bd()) as con:
        linhas = con.execute("SELECT * FROM historico ORDER BY id DESC").fetchall()
    pdfs = [l for l in linhas if l["tipo"] == "pdf"]
    por_resultado = Counter(l["resultado"] for l in pdfs)
    temas = Counter(t for l in pdfs for t in json.loads(l["temas"]))
    return render_template("painel.html", pagina="painel", exemplos=EXEMPLOS,
                           n_consultas=len(linhas) - len(pdfs), n_pdfs=len(pdfs), recentes=linhas[:8],
                           titulos=barras(list(Counter(i["titulo"] for i in dados["itens"]).items())),
                           temas=barras(temas.most_common(8)),
                           por_resultado=[(k, por_resultado.get(k, 0)) for k in analise.RESULTADOS])


@app.get("/consulta")
def consulta():
    pergunta = request.args.get("q", "").strip()[:500]
    achados, texto_ia, aviso = [], None, None
    if pergunta:
        achados = base()[1].buscar(pergunta, k=6)
        registrar("consulta", pergunta, str(len(achados)))
        if achados and gerador.ativo():
            texto_ia, aviso = gerador.responder(pergunta, achados)
    return render_template("consulta.html", pagina="consulta", pergunta=pergunta, achados=achados,
                           texto_ia=texto_ia, aviso=aviso, exemplos=EXEMPLOS)


@app.route("/analise", methods=["GET", "POST"])
def analisar_pdf():
    if request.method == "GET":
        return render_template("analise.html", pagina="analise", r=None)
    arq = request.files.get("pdf")
    if not arq or not arq.filename:
        flash("Escolha um arquivo PDF antes de analisar.")
        return redirect(url_for("analisar_pdf"))
    try:
        texto, avisos = analise.ler_pdf(arq.read())
    except ValueError as e:
        flash(str(e))
        return redirect(url_for("analisar_pdf"))
    esfera = request.form.get("esfera")
    r = analise.analisar(texto, base()[1], esfera=esfera if esfera in ("Federal", "Estadual", "Municipal") else None)
    parecer = None
    if request.form.get("usar_ia") and gerador.ativo():
        parecer, erro = gerador.parecer(r)
        if erro:
            avisos.append(erro)
    # guarda só o nome e o resultado; o conteúdo do PDF não fica gravado
    registrar("pdf", arq.filename, r["geral"], sorted({a["tema"] for t in r["trechos"] for a in t["alertas"]}))
    return render_template("analise.html", pagina="analise", r=r, arquivo=arq.filename, avisos=avisos, parecer=parecer)


@app.route("/base", methods=["GET", "POST"])
def base_legal():
    if request.method == "POST":
        senha = os.environ.get("ADMIN_SENHA")
        if senha and not hmac.compare_digest(senha.encode(), request.form.get("senha", "").encode()):
            flash("Senha de administrador incorreta.")
            return redirect(url_for("base_legal"))
        try:
            if request.form.get("acao") == "baixar":
                itens = constituicao.baixar_planalto()
            else:
                arq = request.files.get("arquivo")
                if not arq or not arq.filename:
                    raise ValueError("Escolha o arquivo da Constituição (PDF, HTML ou TXT).")
                bruto = arq.read()
                if bruto.lstrip()[:4] == b"%PDF":
                    texto = analise.ler_pdf(bruto, max_paginas=600)[0]
                elif b"<" in bruto[:200]:
                    texto = constituicao.html_para_texto(bruto)
                else:
                    texto = bruto.decode("utf-8", errors="replace")
                itens = constituicao.salvar_completa(texto)
            flash(f"Texto integral instalado: {len(itens)} dispositivos.")
        except ValueError as e:
            flash(str(e))
        except Exception:
            app.logger.exception("Falha ao atualizar a base")
            flash("Não foi possível baixar o texto do Planalto. Verifique a internet ou envie o arquivo manualmente.")
        return redirect(url_for("base_legal"))
    dados, _ = base()
    por_titulo = {}
    for i in dados["itens"]:
        por_titulo.setdefault(i["titulo"], []).append(i)
    return render_template("base.html", pagina="base", por_titulo=por_titulo,
                           pede_senha=bool(os.environ.get("ADMIN_SENHA")), url_planalto=constituicao.URL_PLANALTO)


@app.get("/exemplos/<path:nome>")
def exemplos(nome):
    return send_from_directory(Path(app.root_path) / "exemplos", nome)


@app.errorhandler(413)
def grande(_):
    flash("O arquivo passa de 15 MB. Envie um PDF menor.")
    return redirect(url_for("analisar_pdf"))


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", 5000)), debug=False)
