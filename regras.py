"""Sinais de alerta: expressões que costumam colidir com um dispositivo da Constituição.

Os padrões rodam sobre texto sem acento e em minúsculas. Para criar uma regra nova, acrescente
uma linha em REGRAS. gravidade: "alta" (conflito aparente) ou "media" (depende de análise).
"""
import re

from busca import normalizar

R = lambda tema, icone, grav, padrao, disp, motivo, exceto=None, esferas=None, tipos=None, nega=True: dict(
    tema=tema, icone=icone, gravidade=grav, padrao=re.compile(padrao), dispositivo=disp, motivo=motivo,
    exceto=re.compile(exceto) if exceto else None, esferas=esferas, tipos=tipos, nega=nega)

REGRAS = [
    R("Censura", "🗞️", "alta",
      r"(censura previa|submet\w+ (a|as|ao) (censura|aprovacao previa)|"
      r"(public|veicul|divulg|exib|jorna|imprensa|site|artistic)\w*[^.;]{0,120}(autorizacao|aprovacao|licenca) previa|"
      r"(autorizacao|aprovacao|licenca) previa[^.;]{0,80}(public|veicul|divulg|exib)\w*)",
      "art. 5º, IX", "Condiciona a expressão ou a imprensa a controle prévio do poder público.",
      exceto=r"(vedad\w|proibid\w|inadmissivel) (a |toda |qualquer |e )*censura|(independ\w+|dispens\w+|\bsem\b) (de )?(censura|autorizacao|licenca|aprovacao)|publicidade (exterior|em logradouro)|outdoor", nega=False),
    R("Censura", "🗞️", "alta", r"(proibid\w|vedad\w)[^.;]{0,60}(critic\w+|manifestac\w+ politic\w+|opini\w+)[^.;]{0,60}(governo|prefeit\w+|autoridade|administracao)",
      "art. 5º, IV", "Proíbe crítica ou manifestação de opinião sobre autoridade.", nega=False),
    R("Direito de reunião", "📣", "alta", r"(reuni\w+|manifestac\w+|passeata|protesto)[^.;]{0,100}(depend\w+ de|mediante|somente com|condicionad\w+ a) (previa )?(autorizacao|licenca|alvara)",
      "art. 5º, XVI", "Exige autorização para reunião; a Constituição pede apenas aviso prévio.", exceto=r"independ"),
    R("Pena vedada", "⛓️", "alta", r"\b(pena de morte|pena capital|prisao perpetua|carater perpetuo|trabalhos? forcados?|pena de banimento|castigos? (fisicos?|corpora\w+)|acoites?)\b",
      "art. 5º, XLVII", "Prevê pena que a Constituição não admite.", exceto=r"guerra declarada"),
    R("Tortura", "🚫", "alta", r"\b(tortura|tratamento (desumano|degradante|cruel))\b[^.;]{0,60}(permitid\w|autorizad\w|admitid\w)|(permitid\w|autorizad\w|admitid\w)[^.;]{0,60}\btortura\b",
      "art. 5º, III", "Admite tortura ou tratamento degradante."),
    R("Discriminação", "⚖️", "alta",
      r"(somente|apenas|exclusivamente|vedad\w|proibid\w|restrit\w)[^.;]{0,80}(sexo (masculino|feminino)|homens|mulheres|brancos?|negros?|catolic\w+|evangelic\w+|cristaos?|estado civil|casad[oa]s|solteir[oa]s)[^.;]{0,80}(cargo|emprego|funcao|vaga|contrat\w+|admissao|inscri\w+|benefici\w+|servico)",
      "art. 5º, I", "Cria distinção por sexo, cor, religião ou estado civil.", exceto=r"discrimina|violencia (domestica|contra)|igualdade|cotas?|saude da mulher|gestante", nega=False),
    R("Discriminação", "⚖️", "alta",
      r"(cargo|emprego|funcao|vagas?|contrat\w+|admissao|inscri\w+)[^.;]{0,80}(somente|apenas|exclusiv\w+|restrit\w|vedad\w|proibid\w|reservad\w)[^.;]{0,60}(sexo (masculino|feminino)|homens|mulheres|brancos?|catolic\w+|evangelic\w+|cristaos?|casad[oa]s|solteir[oa]s)",
      "art. 7º, XXX", "Restringe acesso ao trabalho por sexo, cor, religião ou estado civil.", exceto=r"discrimina|violencia|igualdade|cotas?|gestante", nega=False),
    R("Discriminação", "♿", "alta", r"(vedad\w|proibid\w|impedid\w|nao ser\w+ (admitid\w|contratad\w|aceit\w))[^.;]{0,100}(com|portador\w* de) deficiencia",
      "art. 7º, XXXI", "Exclui a pessoa com deficiência.", exceto=r"discrimina|barreira", nega=False),
    R("Discriminação salarial", "💰", "alta", r"(salario|remuneracao|vencimento)s?[^.;]{0,60}(inferior|menor|reduzid\w|diferenciad\w)[^.;]{0,60}(mulher\w*|sexo|cor\b|idade|raca|deficiencia)",
      "art. 7º, XXX", "Prevê salário diferente por sexo, idade, cor ou outra condição pessoal."),
    R("Estado laico", "⛪", "alta", r"(religiao oficial|(obrigator\w+|dever\w*|obrigad\w+)[^.;]{0,60}(oracao|culto|leitura da biblia|missa|ensino religioso catolico)|(oracao|culto|leitura da biblia|missa)[^.;]{0,60}obrigator\w+|(subvenc\w+|repasse|recursos? public\w+)[^.;]{0,60}(igrejas?|templos?|cultos?))",
      "art. 19, I", "Impõe prática religiosa ou cria vínculo entre o poder público e uma religião.", exceto=r"facultativ|interesse public|patrimonio (historic|cultural)"),
    R("Acesso à Justiça", "🏛️", "alta", r"(nao cabera|vedad\w|exclu\w+|insuscetive\w+|irrecorrive\w+)[^.;]{0,60}(apreciacao judicial|recurso (ao )?(poder )?judiciari\w+|acao judicial|poder judiciario)",
      "art. 5º, XXXV", "Afasta do Judiciário a apreciação de lesão a direito.", nega=False),
    R("Ampla defesa", "🛡️", "alta", r"(independentemente|\bsem\b|dispensad\w)[^.;]{0,50}(ampla defesa|contraditorio|direito (de|a) defesa|processo administrativo|defesa previa)",
      "art. 5º, LV", "Aplica sanção sem contraditório e ampla defesa.", exceto=r"sem prejuizo", nega=False),
    R("Prisão", "🔒", "alta", r"(prisao|detencao|pres[oa]s?)[^.;]{0,80}(sem (ordem|mandado|autorizacao)( judicial)?|por ordem d[oa] (prefeit\w+|secretari\w+|fiscal|autoridade administrativa))",
      "art. 5º, LXI", "Autoriza prisão sem flagrante nem ordem judicial.", exceto=r"flagrante", nega=True),
    R("Prisão por dívida", "🔒", "alta", r"prisao[^.;]{0,60}(divida|inadimplen\w+|devedor|debito)",
      "art. 5º, LXVII", "Prevê prisão civil por dívida.", exceto=r"aliment"),
    R("Inviolabilidade da casa", "🏠", "alta", r"((ingress|entr|adentr|penetr|inva)\w+)[^.;]{0,80}(residencia|domicilio|imove\w+ residencia\w+|casa)[^.;]{0,100}(independentemente|\bsem\b|dispensad\w)[^.;]{0,30}(ordem|mandado|autorizacao|consentimento)",
      "art. 5º, XI", "Autoriza entrada em residência sem consentimento nem ordem judicial.", exceto=r"flagrante|desastre|socorro"),
    R("Sigilo e dados pessoais", "🔐", "alta", r"((quebra|acesso|intercept)\w*[^.;]{0,80}(sigilo|comunicac\w+|mensagens|telefonic\w+|dados pessoais)[^.;]{0,80}(independentemente|\bsem\b|dispensad\w)[^.;]{0,30}(ordem|autorizacao|decisao|consentimento))",
      "art. 5º, XII", "Permite acesso a comunicações ou dados sem ordem judicial."),
    R("Prova ilícita", "🧾", "alta", r"provas?[^.;]{0,30}(ilicit\w+|ilegalmente)[^.;]{0,60}(admitid\w|aceit\w|validas?|utilizad\w)|(admitid\w|aceit\w)[^.;]{0,40}provas?[^.;]{0,30}ilicit\w+",
      "art. 5º, LVI", "Admite prova obtida por meio ilícito."),
    R("Retroatividade", "⏪", "media", r"(efeitos? retroativ\w+|retroag\w+|retroativamente|fatos? (geradores? )?(ocorrid\w|anterior\w+)[^.;]{0,30}(antes|a esta lei|anterior))",
      "art. 5º, XXXVI", "Alcança fatos passados; pode ferir direito adquirido, ato jurídico perfeito ou a irretroatividade.",
      exceto=r"benefic|direito adquirido"),
    R("Tributo no mesmo ano", "🧮", "alta", r"(imposto|tributo|taxa|aliquota|iptu|iss|issqn|icms|itbi)[^.;]{0,140}(cobr\w+|exigid\w|exigive\w|vigor|vigencia|aplic\w+)[^.;]{0,60}(imediat\w+|na data d[ea] (sua )?publicacao|mesmo (ano|exercicio)|ainda (neste|no corrente) (ano|exercicio))",
      "art. 150, III, “b”", "Cobra tributo novo ou maior sem esperar o ano seguinte e os noventa dias.", exceto=r"redu[cz]|isen[ct]|descont|remiss|anist"),
    R("Tributo sem lei", "🧮", "alta", r"(institu|major|aument|fix|alter)\w+[^.;]{0,60}(imposto|tributo|taxa|aliquota)s?[^.;]{0,60}(por|mediante) (decreto|portaria|resolucao|ato d[oa])",
      "art. 150, I", "Cria ou aumenta tributo sem lei."),
    R("Confisco", "🧮", "alta", r"(imposto|tributo|taxa|aliquota|multa)[^.;]{0,60}\b(100|[89]\d|[1-9]\d{2,})\s*%|confisc\w+ (de|dos|da)s? (bens|propriedade)",
      "art. 150, IV", "Percentual ou medida com possível efeito de confisco.", exceto=r"reduc|descont|isenc|trafico|entorpecente|(100|cem)\s*%[^.;]{0,20}(isen|descon)"),
    R("Imunidade tributária", "🧮", "alta", r"(imposto|iptu|iss|icms)[^.;]{0,80}(sobre|incid\w+)[^.;]{0,60}(templos?|igrejas?|livros|jornais|partidos politicos)",
      "art. 150, VI", "Tributa bem ou entidade com imunidade.", exceto=r"imun|isen"),
    R("Desapropriação", "🏘️", "alta", r"(desapropri|expropri)\w+[^.;]{0,100}(\bsem\b|independentemente|dispensad\w)[^.;]{0,30}indenizacao",
      "art. 5º, XXIV", "Desapropria sem indenização justa e prévia.", exceto=r"entorpecente|plantas psicotropicas|trabalho escravo|atividades criminosas"),
    R("Associação", "🤝", "alta", r"(obrigad\w+|obrigator\w+|compulsor\w+)[^.;]{0,50}(filia\w+|associa\w+|sindicaliza\w+)|(filiacao|associacao|sindicalizacao)[^.;]{0,30}(obrigatori\w|compulsori\w)",
      "art. 5º, XX", "Obriga alguém a se associar ou a permanecer associado."),
    R("Concurso público", "📝", "alta", r"(cargos? (efetivos?|publicos?)|empregos? publicos?|servidor\w*|nomea\w+|contrat\w+|provi\w+)[^.;]{0,120}(\bsem\b|independentemente|dispensad\w+|dispensa)[^.;]{0,40}concurso",
      "art. 37, II", "Dispensa concurso para cargo ou emprego público.", exceto=r"em comissao|livre nomeacao|temporari|tempo determinado|excepcional interesse"),
    R("Licitação", "📑", "media", r"(contrat\w+|compras?|obras?|aquisic\w+)[^.;]{0,100}(\bsem\b|independentemente|dispensad\w+|dispensa)[^.;]{0,30}licitacao",
      "art. 37, XXI", "Contratação sem licitação só é possível nos casos previstos na legislação nacional."),
    R("Promoção pessoal", "📸", "alta", r"(nome|foto\w*|imagem|slogan|simbolo)s?[^.;]{0,50}(d[oa] )?(prefeit\w+|governador\w*|vereador\w*|deputad\w+|secretari\w+|autoridade)[^.;]{0,100}(placa|obra|publicidade|propaganda|uniforme|veiculo|campanha|material)",
      "art. 37, § 1º", "Uso de nome ou imagem de autoridade em publicidade oficial."),
    R("Salário mínimo", "💵", "alta", r"(vinculad\w|indexad\w|reajust\w+|correspond\w+|equivalent\w+|calculad\w)[^.;]{0,60}salarios? minimos?",
      "art. 7º, IV", "Usa o salário mínimo como indexador, vinculação que a Constituição veda.", exceto=r"nunca inferior|nao inferior|renda (familiar|mensal)|per capita"),
    R("Direitos trabalhistas", "👷", "alta", r"(\bsem\b|exclu\w+|nao (tera\w*|fara\w*)( jus)?( direito)?|renunci\w+)[^.;]{0,50}\b(ferias|decimo terceiro|13o salario|fgts|fundo de garantia|repouso semanal|seguro-desemprego|licenca)\b",
      "art. 7º, XVII", "Retira direito garantido aos trabalhadores pelo art. 7º.", exceto=r"sem prejuizo", nega=False),
    R("Separação dos Poderes", "🏛️", "alta", r"(prefeit\w+|governador\w*|presidente da republica|executivo)[^.;]{0,60}(suspender|anular|cassar|revogar)[^.;]{0,50}(decis\w+ judicia\w+|sentenca|mandatos?)",
      "art. 2º", "Um Poder interfere na função de outro."),
    # Medida provisória em matéria vedada
    R("Matéria vedada a MP", "📜", "alta", r"\b(crime|pena de (reclusao|detencao)|codigo penal|processo penal|processo civil|direitos politicos|partidos politicos|eleitora\w+|nacionalidade)\b",
      "art. 62, § 1º", "Medida provisória não pode tratar deste assunto.", tipos={"Medida provisória"}),
    # Cláusulas pétreas
    R("Cláusula pétrea", "🪨", "alta", r"(extin|aboli|suprim|revog|elimin|substitu)\w+[^.;]{0,80}(voto (direto|secreto|universal)|eleic\w+ (diretas?|periodic\w+)|separacao dos poderes|forma federativa|autonomia dos estados|garantias? individua\w+|art(igo|\.) 5o)",
      "art. 60, § 4º", "Proposta que tende a abolir cláusula pétrea."),
    # Competência privativa da União
    R("Competência da União: penal", "🗺️", "alta", r"\b(constitui crime|pena de (reclusao|detencao)|pena\s*[-:]\s*(reclusao|detencao)|codigo penal|tipific\w+ (como|o) crime)\b",
      "art. 22, I", "Só a União legisla sobre direito penal.", esferas={"Municipal", "Estadual"}),
    R("Competência da União: trabalho", "🗺️", "alta", r"\b(empregador\w*|empresas? privadas?|iniciativa privada|estabelecimentos? (comercia\w+|privad\w+))\b[^.;]{0,120}(jornada|salario|ferias|contrato de trabalho|demissao|rescisao|empregad\w+)",
      "art. 22, I", "Só a União legisla sobre direito do trabalho.", esferas={"Municipal", "Estadual"}),
    R("Competência da União: trânsito", "🗺️", "media", r"\b(carteira nacional de habilitacao|cnh|infrac\w+ de transito|codigo de transito|habilitacao para dirigir|uso d[oe] (capacete|cinto))\b",
      "art. 22, XI", "Trânsito e transporte são matéria privativa da União.", esferas={"Municipal", "Estadual"}, exceto=r"educacao (para|de)|nos termos do codigo de transito"),
    R("Competência da União: telecomunicações", "🗺️", "media", r"\b(telecomunicac\w+|telefonia|radiodifusao|sinal de (celular|internet)|operadoras? de (telefonia|celular|internet))\b",
      "art. 22, IV", "Telecomunicações, energia e radiodifusão são matéria privativa da União.", esferas={"Municipal", "Estadual"}),
    R("Competência da União: profissões", "🗺️", "media", r"(exercicio da (profissao|atividade profissional)|regulament\w+ (a |da )?profissao)[^.;]{0,80}",
      "art. 22, XVI", "Condições para o exercício de profissões são matéria privativa da União.", esferas={"Municipal", "Estadual"}),
    R("Competência da União: dados pessoais", "🗺️", "media", r"(tratamento|protecao|comercializ\w+|vend\w+)[^.;]{0,20} dados pessoais",
      "art. 22, XXX", "Proteção de dados pessoais é matéria privativa da União.", esferas={"Municipal", "Estadual"}, exceto=r"nos termos da lei|lei (federal )?n?o? ?13\.?709"),
]

NEGACAO = re.compile(r"\b(vedad[oa]s?|proibid[oa]s?|nao|nunca|ninguem|nenhum\w?|jamais|coibir|combater?|prevenir|punir|repudi\w+|inadmissive\w+)\b")

UNIDADES = {p: n for n, p in enumerate("""zero um dois tres quatro cinco seis sete oito nove dez onze doze treze quatorze
quinze dezesseis dezessete dezoito dezenove""".split())}
UNIDADES.update(uma=1, duas=2, catorze=14)
DEZENAS = dict(vinte=20, trinta=30, quarenta=40, cinquenta=50, sessenta=60, setenta=70, oitenta=80, noventa=90)
_NUM = re.compile(r"\b(?:(%s)(?: e (%s))?|(%s))\b(?=[\s,.;]+(?:\([^)]*\)\s*)?(?:horas|dias|anos|meses))" % (
    "|".join(DEZENAS), "|".join(UNIDADES), "|".join(UNIDADES)))


def numeros(t):
    """'quarenta e quatro horas' -> '44 horas'; remove o número repetido entre parênteses."""
    def troca(m):
        return str(DEZENAS[m.group(1)] + UNIDADES.get(m.group(2) or "zero", 0) if m.group(1) else UNIDADES[m.group(3)])
    t = re.sub(r"\((\s*(?:\d+|[a-z ]{3,30})\s*)\)(?=\s*(?:horas|dias|anos|meses))", " ", t)
    return re.sub(r"\s+", " ", _NUM.sub(troca, t))


def _limites(t, esfera):
    """Regras que comparam números com os limites da Constituição."""
    achados = []

    def novo(tema, icone, grav, disp, motivo, m):
        achados.append(dict(tema=tema, icone=icone, gravidade=grav, dispositivo=disp, motivo=motivo, trecho=m.group(0)))

    if not re.search(r"extraordinari|horas? extras?|curso|capacitacao|funcionamento", t):
        for m in re.finditer(r"(\d{1,2}) horas (?:de trabalho )?(?:semanais|por semana)", t):
            h = int(m.group(1))
            if h > 42:
                novo("Jornada de trabalho", "⏰", "alta", "art. 7º, XIII", f"Jornada de {h} horas semanais, acima do limite constitucional.", m)
            elif h > 40:
                novo("Jornada de trabalho", "⏰", "media", "art. 7º, XIII",
                     f"Jornada de {h} horas semanais: acima de 40; confira a regra de transição da EC 141/2026.", m)
        for m in re.finditer(r"(\d{1,2}) horas (?:de trabalho )?(?:diarias|por dia)", t):
            if 8 < int(m.group(1)) <= 24 and re.search(r"trabalh|jornada|empregad|servidor", t):
                novo("Jornada de trabalho", "⏰", "media", "art. 7º, XIII",
                     f"Jornada de {m.group(1)} horas diárias: só com compensação por acordo ou convenção coletiva.", m)
    m = re.search(r"((?<!\d)(?:1|um)) (?:\(um\) )?(?:dia|folga)[^.;]{0,25}(?:repouso|descanso|folga|por semana)|(?:repouso|descanso) semanal[^.;]{0,30}\b(?:1|um) (?:\([^)]*\) )?dia\b|escala 6x1", t)
    if m and not re.search(r"no minimo um dos|um dos quais|vedad|proibid", t):
        novo("Repouso semanal", "🛌", "alta", "art. 7º, XV", "Prevê um só dia de repouso; o texto atual garante dois.", m)
    for m in re.finditer(r"licenca[- ](?:a )?(?:gestante|maternidade)[^.;]{0,40}?(\d{2,3}) dias", t):
        if int(m.group(1)) < 120:
            novo("Licença à gestante", "🤰", "alta", "art. 7º, XVIII", f"Licença de {m.group(1)} dias; o mínimo é 120.", m)
    for m in re.finditer(r"(?:trabalh\w+|contrat\w+|admi\w+|empreg\w+)[^.;]{0,60}(?:a partir d[eo]s?|com|maiores de|idade minima de) (\d{1,2}) anos", t):
        if int(m.group(1)) < 16 and not re.search(r"aprendiz", t):
            novo("Trabalho infantil", "🧒", "alta", "art. 7º, XXXIII", f"Admite trabalho aos {m.group(1)} anos fora da aprendizagem.", m)
    for m in re.finditer(r"validade (?:do|deste) concurso[^.;]{0,40}?(\d{1,2}) anos", t):
        if int(m.group(1)) > 2:
            novo("Concurso público", "📝", "alta", "art. 37, III", f"Validade de {m.group(1)} anos; o limite é dois, com uma prorrogação.", m)
    m = re.search(r"(?:responsabilidade penal|imputabilidade|penalmente (?:responsave\w+|imputave\w+)|maioridade penal)[^.;]{0,60}(\d{2}) anos", t)
    if m and int(m.group(1)) < 18:
        novo("Maioridade penal", "🧑‍⚖️", "alta", "art. 228", f"Responsabiliza penalmente aos {m.group(1)} anos.", m)
    return achados


def verificar(trecho, esfera, tipo):
    t = numeros(" ".join(normalizar(trecho).split()))
    achados = _limites(t, esfera)
    for r in REGRAS:
        if r["esferas"] and esfera not in r["esferas"]:
            continue
        if r["tipos"] and tipo not in r["tipos"]:
            continue
        for m in r["padrao"].finditer(t):
            # frase em volta do que foi encontrado
            ini = max(t.rfind(". ", 0, m.start()), t.rfind("; ", 0, m.start())) + 1
            fins = [p for p in (t.find(". ", m.end()), t.find("; ", m.end())) if p > 0]
            frase = t[ini:min(fins) if fins else len(t)]
            if r["exceto"] and r["exceto"].search(frase):
                continue
            if r["nega"] and NEGACAO.search(t[ini:m.start()]):
                continue
            achados.append(dict(tema=r["tema"], icone=r["icone"], gravidade=r["gravidade"],
                                dispositivo=r["dispositivo"], motivo=r["motivo"], trecho=m.group(0)))
            break
    vistos, unicos = set(), []
    for a in achados:
        chave = (a["tema"], a["dispositivo"].split(",")[0])
        if chave not in vistos:
            vistos.add(chave)
            unicos.append(a)
    return unicos
