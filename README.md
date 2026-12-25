# ⚖️ RAG da Constituição do Brasil

Consulta à Constituição por pergunta e análise de PDF (lei, projeto, decreto, edital, contrato) em busca de indícios de inconstitucionalidade, com dashboard em Flask.

📞 **Meus Contatos:** [www.inforpop.com](https://www.inforpop.com)
📱 WhatsApp: [55 21 99961-8643](https://wa.me/5521999618643)
✉️ Email: inforpop@hotmail.com
🔗 LinkedIn: [Pedro Paulo Ribeiro](https://www.linkedin.com/in/pedro-paulo-ribeiro-pcd-1451498/)

![Qualidade, Agilidade e Simplicidade](static/cabecalho.png)

## 🚀 Como rodar no Windows

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

Abra http://127.0.0.1:5000. No Linux, ative com `source .venv/bin/activate`.

## 📚 Primeiro passo: instalar o texto integral

O projeto vem com uma seleção de 34 artigos, alguns só em parte, copiados do site do Planalto em 23/12/2026 (já com as Emendas 140 a 143). Abra **Base legal** e clique em **Baixar texto integral**. Se o site do Planalto não responder, envie ali mesmo a Constituição completa em PDF, HTML ou TXT. Arquivo incompleto é recusado e a base anterior continua valendo.

## 🧠 Como funciona

1. **Leitura:** a Constituição é dividida em artigos, parágrafos, incisos e alíneas (`constituicao.py`).
2. **Recuperação:** índice TF-IDF por palavras e trechos de palavras, com sinônimos do dia a dia (`busca.py`).
3. **Análise do PDF:** o texto é separado por artigo e passa por sinais de alerta ligados a dispositivos da Constituição, como censura, concurso, jornada e competência da União (`regras.py` e `analise.py`).
4. **Geração (opcional):** com `ANTHROPIC_API_KEY`, a IA escreve a resposta usando só os dispositivos recuperados (`gerador.py`).

## 🚦 Como ler o resultado

| Resultado | Significado |
|---|---|
| 🔴 Possível inconstitucionalidade | Um trecho parece contrariar um dispositivo |
| 🟡 Exige análise jurídica | Depende do caso concreto |
| 🟢 Nenhum indício encontrado | Nenhum sinal acionado; **não** garante que o texto seja constitucional |

O programa reconhece expressões típicas. Pode errar para os dois lados e não conhece decisões do STF. Quem declara a inconstitucionalidade é o Judiciário (arts. 97 e 102).

## ⚙️ Variáveis de ambiente (todas opcionais)

| Nome | Uso |
|---|---|
| `ANTHROPIC_API_KEY` | Liga a resposta por IA. As perguntas passam a ser enviadas à Anthropic; o PDF, só quando a caixa é marcada |
| `MODELO_IA` | Modelo usado (padrão: `claude-sonnet-5-6`) |
| `ADMIN_SENHA` | Exige senha para trocar a base legal. **Defina se publicar na internet** |
| `SECRET_KEY` | Chave fixa da sessão. Defina se publicar na internet |
| `PORT` | Porta local (padrão: 5000) |

O histórico guarda a pergunta ou o nome do arquivo e o resultado; o conteúdo do PDF não é gravado. O histórico é comum a todos que acessam o endereço.

## 🖨️ PDF escaneado

Para ler imagem, instale o Tesseract (com o idioma português) e o Poppler no sistema, depois `pip install pytesseract pdf2image`.

## 💚 Contribuição Voluntária

O cabeçalho traz um QR Code Pix de R$ 100,00 para inforpop@hotmail.com. Para mudar chave ou valor, edite as constantes de `pix.py`, rode `pip install qrcode` e `python pix.py`, e atualize o texto em `templates/_layout.html`.

## ✅ Testes

```
python -m unittest discover -s testes
```
