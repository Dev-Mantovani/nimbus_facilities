"""
area_empresa.py — dados das demais áreas da Nimbus Facilities (fictícios):
Operações, Controladoria, Suprimentos, Comercial/Contratos e Corporativo.

Tudo é derivado do núcleo, para as áreas fecharem entre si: os chamados somam
exatamente os indicadores de SLA, as notas de serviço somam o faturamento real
e as despesas da sede somam o rateio que entra na conta de cada contrato.
"""
from datetime import date, timedelta

import numpy as np
import pandas as pd

TIPO_CHAMADO = ["Limpeza corretiva", "Reposição de material", "Manutenção predial",
                "Controle de acesso", "Reclamação do cliente", "Solicitação extra"]
PESO_CHAMADO = [.34, .18, .17, .12, .09, .10]
PRIORIDADE = {"Alta": 4, "Média": 24, "Baixa": 72}
AREAS_INSPECAO = ["Áreas comuns", "Sanitários", "Copa e refeitório", "Fachada e acessos",
                  "Estacionamento", "Áreas técnicas", "Jardim"]
CENTROS_SEDE = [("Diretoria de Operações", .22), ("Recursos Humanos e DP", .24),
                ("Financeiro e Controladoria", .18), ("Suprimentos corporativo", .14),
                ("Tecnologia da Informação", .12), ("Comercial", .10)]
DIRETORIA = [("Diretoria", "Diretor-presidente", "Helena Prado Vasques", ""),
             ("Diretoria", "Diretor de Operações", "Ricardo Amorim Leal", "Diretor-presidente"),
             ("Diretoria", "Diretora Financeira", "Beatriz Nogueira Sampaio", "Diretor-presidente"),
             ("Recursos Humanos", "Gerente de RH e DP", "Mônica Cerqueira Vidal", "Diretor-presidente"),
             ("Suprimentos", "Gerente de Suprimentos (PCM)", "Alexandre Pinho Barreto", "Diretor de Operações"),
             ("Controladoria", "Gerente de Controladoria", "Tatiana Rezende Lobo", "Diretora Financeira"),
             ("Comercial", "Gerente Comercial", "Fernando Duarte Mesquita", "Diretor-presidente"),
             ("Qualidade", "Coordenador de Qualidade e SESMT", "Paula Andrade Vilela", "Diretor de Operações")]


def _rng():
    return np.random.default_rng(242)


# ============================================================ OPERAÇÕES
def chamados(contratos, indic, meses, corte):
    """Chamados abertos por contrato. A contagem e o percentual no prazo de cada mês
    são exatamente os de indicadores.csv: o detalhe explica o indicador."""
    r = _rng()
    seg = contratos.set_index("contrato_id")["segmento"].to_dict()
    linhas, n = [], 0
    for t in indic.itertuples():
        p = pd.Period(t.mes, freq="M")
        ini, fim = p.start_time.date(), min(p.end_time.date(), corte)
        total = int(t.chamados_abertos)
        if total <= 0:
            continue
        no_prazo = int(round(total * t.pct_no_prazo / 100))
        marca = np.array([True] * no_prazo + [False] * (total - no_prazo))
        r.shuffle(marca)
        tipos = r.choice(TIPO_CHAMADO, size=total, p=PESO_CHAMADO)
        prios = r.choice(list(PRIORIDADE), size=total, p=[.2, .55, .25])
        for i in range(total):
            n += 1
            d = ini + timedelta(days=int(r.integers(0, (fim - ini).days + 1)))
            prazo = PRIORIDADE[prios[i]]
            horas = (round(float(r.uniform(0.3, 0.95)) * prazo, 1) if marca[i]
                     else round(prazo * float(r.uniform(1.1, 3.5)), 1))
            linhas.append(dict(chamado_id=f"CH{n:06d}", contrato_id=t.contrato_id, mes=t.mes,
                               data_abertura=d.isoformat(), tipo=tipos[i], prioridade=prios[i],
                               prazo_horas=prazo, horas_para_atender=horas,
                               data_fechamento=(d + timedelta(days=int(horas // 24))).isoformat(),
                               no_prazo="Sim" if marca[i] else "Não",
                               segmento=seg.get(t.contrato_id, "")))
    return pd.DataFrame(linhas)


def ajustar_indicadores(indic, cham):
    """O percentual no prazo passa a ser exatamente a contagem dos chamados,
    para o indicador e o detalhe nunca divergirem."""
    g = cham.groupby(["contrato_id", "mes"]).agg(n=("chamado_id", "count"),
                                                 ok=("no_prazo", lambda s: (s == "Sim").sum()))
    pct = (g["ok"] / g["n"] * 100).round(1)
    d = indic.copy()
    chave = list(zip(d["contrato_id"], d["mes"]))
    d["pct_no_prazo"] = [round(float(pct.get(k, d["pct_no_prazo"].iloc[i])), 1) for i, k in enumerate(chave)]
    return d


def escalas(contratos, postos_prev):
    """Escala de cada posto: turno, horário e quantidade. Soma o quadro previsto da cláusula 3."""
    r = _rng()
    nomes = {"Auxiliar de Limpeza": ["Limpeza áreas comuns", "Limpeza sanitários", "Limpeza áreas técnicas"],
             "Controlador de Acesso": ["Portaria principal", "Portaria de serviço", "Monitoramento"],
             "Recepcionista": ["Recepção principal", "Recepção executiva"],
             "Técnico de Manutenção": ["Manutenção predial"], "Jardineiro": ["Jardinagem"],
             "Copeira": ["Copa"], "Encarregado": ["Supervisão de turno"], "Supervisor": ["Supervisão do contrato"]}
    linhas = []
    for (cid, cargo), qtd in sorted(postos_prev.items()):
        restante, i = qtd, 0
        postos = nomes.get(cargo, [cargo])
        while restante > 0:
            n = restante if i == len(postos) - 1 else max(1, int(np.ceil(restante / (len(postos) - i))))
            n = min(n, restante)
            noturno = cargo == "Controlador de Acesso" and i % 2 == 1
            linhas.append(dict(contrato_id=cid, cargo=cargo, posto=postos[i % len(postos)],
                               escala="12x36" if cargo == "Controlador de Acesso" else "5x2",
                               turno="Noturno" if noturno else "Diurno",
                               horario="19h00 às 07h00" if noturno else
                                       ("07h00 às 19h00" if cargo == "Controlador de Acesso" else "08h00 às 17h00"),
                               quantidade=n))
            restante -= n
            i += 1
    return pd.DataFrame(linhas)


def inspecoes(contratos, indic, meses, corte):
    """Inspeção mensal de qualidade por área. A nota acompanha o SLA do contrato no mês."""
    r = _rng()
    ind = indic.set_index(["contrato_id", "mes"])["pct_no_prazo"]
    linhas = []
    for c in contratos.itertuples():
        for p in meses:
            m = str(p)
            fim = min(p.end_time.date(), corte)
            d = fim - timedelta(days=int(r.integers(0, 8)))
            base = float(ind.get((c.contrato_id, m), 95))
            for a in r.choice(AREAS_INSPECAO, size=int(r.integers(2, 5)), replace=False):
                nota = float(np.clip(base + r.normal(0, 4), 40, 100))
                linhas.append(dict(contrato_id=c.contrato_id, mes=m, data=d.isoformat(),
                                   area_inspecionada=a, nota=round(nota, 1),
                                   itens_nao_conformes=int(max(0, round((100 - nota) / 8))),
                                   resultado="Conforme" if nota >= 85 else
                                             ("Ponto de atenção" if nota >= 70 else "Não conforme"),
                                   responsavel=c.gestor))
    return pd.DataFrame(linhas)


# ============================================================ CONTROLADORIA
def notas_servico(contratos, fin, corte):
    """Nota fiscal de serviço de cada contrato por mês de competência, com impostos destacados."""
    r = _rng()
    iss = contratos.set_index("contrato_id")["iss_pct"].to_dict()
    linhas, n = [], 0
    for t in fin.itertuples():
        n += 1
        p = pd.Period(t.mes, freq="M")
        emissao = min((p.end_time + pd.Timedelta(days=3)).date(), corte)
        i = round(t.faturamento_real * iss[t.contrato_id] / 100, 2)
        pc = round(t.faturamento_real * 5.5 / 100, 2)
        linhas.append(dict(nf_servico=f"S{n:06d}", contrato_id=t.contrato_id, mes_competencia=t.mes,
                           data_emissao=emissao.isoformat(), valor_bruto=t.faturamento_real,
                           iss=i, pis_cofins=pc, valor_liquido=round(t.faturamento_real - i - pc, 2),
                           situacao="Emitida"))
    return pd.DataFrame(linhas)


def contas_receber(nfs, contratos, corte):
    """Título de cada nota de serviço: vencimento, recebimento e atraso."""
    r = _rng()
    prazo = {c: int(p) for c, p in zip(contratos["contrato_id"],
                                       _rng().choice([15, 20, 30, 45], size=len(contratos), p=[.15, .2, .45, .2]))}
    linhas = []
    for t in nfs.itertuples():
        emis = date.fromisoformat(t.data_emissao)
        venc = emis + timedelta(days=prazo[t.contrato_id])
        atraso = int(max(0, r.normal(2, 9))) if r.random() < .35 else 0
        receb = venc + timedelta(days=atraso)
        if receb > corte:
            sit = "Em aberto" if venc >= corte else "Atrasado"
            linhas.append(dict(nf_servico=t.nf_servico, contrato_id=t.contrato_id, mes_competencia=t.mes_competencia,
                               vencimento=venc.isoformat(), data_recebimento="", valor=t.valor_bruto,
                               dias_atraso=max(0, (corte - venc).days), situacao=sit))
        else:
            linhas.append(dict(nf_servico=t.nf_servico, contrato_id=t.contrato_id, mes_competencia=t.mes_competencia,
                               vencimento=venc.isoformat(), data_recebimento=receb.isoformat(), valor=t.valor_bruto,
                               dias_atraso=atraso, situacao="Recebido"))
    return pd.DataFrame(linhas)


def despesas_sede(fin, meses):
    """Despesas da sede por centro de custo. O total de cada mês é exatamente
    o rateio de 4,5% que entra na conta dos contratos."""
    tot = fin.groupby("mes")["despesas_sede"].sum()
    linhas = []
    for m, v in tot.items():
        for centro, parte in CENTROS_SEDE:
            linhas.append(dict(mes=m, centro_custo=centro, rateio_pct=round(parte * 100, 1),
                               valor=round(float(v) * parte, 2)))
    return pd.DataFrame(linhas)


def dre(fin, meses):
    """DRE mensal da empresa, somando os 100 contratos."""
    g = fin.groupby("mes").agg(faturamento_contratado=("faturamento_contratado", "sum"),
                               reajuste=("reajuste", "sum"), glosa=("glosa", "sum"),
                               faturamento_real=("faturamento_real", "sum"), impostos=("impostos", "sum"),
                               custo_mao_de_obra=("custo_mao_de_obra", "sum"),
                               custo_materiais=("custo_materiais", "sum"),
                               lucro_contratos=("lucro_contrato", "sum"),
                               despesas_sede=("despesas_sede", "sum"),
                               lucro_real=("lucro_real", "sum")).round(2).reset_index()
    g["lucro_pct"] = (g["lucro_real"] / g["faturamento_real"] * 100).round(2)
    g["contratos_abaixo_da_meta"] = [int((fin[fin["mes"] == m]["bateu_meta"] == "Não").sum()) for m in g["mes"]]
    return g


def impostos(fin, contratos):
    iss = contratos.set_index("contrato_id")["iss_pct"].to_dict()
    cid = contratos.set_index("contrato_id")["cidade"].to_dict()
    d = fin[["contrato_id", "mes", "faturamento_real"]].copy()
    d["cidade"] = d["contrato_id"].map(cid)
    d["iss_pct"] = d["contrato_id"].map(iss)
    d["iss"] = (d["faturamento_real"] * d["iss_pct"] / 100).round(2)
    d["pis_cofins_pct"] = 5.5
    d["pis_cofins"] = (d["faturamento_real"] * 5.5 / 100).round(2)
    d["total_impostos"] = (d["iss"] + d["pis_cofins"]).round(2)
    return d


# ============================================================ SUPRIMENTOS
def inventario(estoque, contratos, corte):
    """Contagem mensal do almoxarifado: saldo do sistema × contado, com divergência."""
    r = _rng()
    g = (estoque.groupby(["contrato_id", "mes", "categoria"])
         .agg(itens=("item_id", "count"), saldo_sistema=("valor_total", "sum")).round(2).reset_index())
    dif = np.where(r.random(len(g)) < .22, r.normal(0, .025, len(g)), 0)
    g["saldo_contado"] = (g["saldo_sistema"] * (1 + dif)).round(2)
    g["divergencia"] = (g["saldo_contado"] - g["saldo_sistema"]).round(2)
    g["divergencia_pct"] = (g["divergencia"] / g["saldo_sistema"].replace(0, np.nan) * 100).round(2).fillna(0)
    g["data_contagem"] = [min(pd.Period(m, freq="M").end_time.date(), corte).isoformat() for m in g["mes"]]
    g["situacao"] = np.where(g["divergencia_pct"].abs() <= 2, "Dentro da tolerância", "Acima da tolerância")
    return g[["contrato_id", "mes", "data_contagem", "categoria", "itens", "saldo_sistema",
              "saldo_contado", "divergencia", "divergencia_pct", "situacao"]]


def cotacoes(tabela, produtos, fornecedores, meses):
    """Cotação de três fornecedores por item e mês. O preço escolhido é o da tabela vigente."""
    r = _rng()
    hom = produtos.set_index("produto_id")["fornecedor_homologado"].to_dict()
    todos = list(fornecedores["fornecedor_id"])
    linhas, n = [], 0
    for t in tabela.itertuples():
        if t.fornecedor_id != hom.get(t.produto_id):
            continue
        n += 1
        concorrentes = [f for f in r.choice([x for x in todos if x != t.fornecedor_id], size=2, replace=False)]
        linhas.append(dict(cotacao_id=f"Q{n:05d}", mes=t.mes, produto_id=t.produto_id,
                           fornecedor_id=t.fornecedor_id, preco=t.preco_acordado, escolhido="Sim"))
        for f in concorrentes:
            linhas.append(dict(cotacao_id=f"Q{n:05d}", mes=t.mes, produto_id=t.produto_id, fornecedor_id=f,
                               preco=round(t.preco_acordado * float(r.uniform(1.01, 1.22)), 2), escolhido="Não"))
    return pd.DataFrame(linhas)


def contratos_fornecedores(fornecedores, produtos, corte):
    r = _rng()
    cat = produtos.groupby("fornecedor_homologado")["categoria"].agg(lambda s: ", ".join(sorted(set(s)))).to_dict()
    linhas = []
    for t in fornecedores.itertuples():
        ini = date(2024, 1, 1) + timedelta(days=int(r.integers(0, 600)))
        fim = date(ini.year + 2, ini.month, min(ini.day, 28))
        linhas.append(dict(fornecedor_id=t.fornecedor_id, razao_social=t.razao_social,
                           categorias=cat.get(t.fornecedor_id, "Não homologado"),
                           vigencia_inicio=ini.isoformat(), vigencia_fim=fim.isoformat(),
                           indice_reajuste=str(r.choice(["IPCA", "IGP-M"], p=[.7, .3])),
                           prazo_pagamento_dias=int(r.choice([14, 21, 28, 30])),
                           homologado="Sim" if t.fornecedor_id in cat else "Não",
                           situacao="Vigente" if fim > corte else "Vencido"))
    return pd.DataFrame(linhas)


# ============================================================ COMERCIAL E CONTRATOS
def aditivos(contratos, fin, corte):
    """Termos aditivos assinados. De propósito, C001 e C005 mudaram de quadro SEM aditivo:
    é o que a mesa de agentes precisa descobrir."""
    r = _rng()
    linhas, n = [], 0
    for c in contratos.itertuples():
        if c.contrato_id in ("C001", "C005"):
            continue
        for _ in range(int(r.choice([0, 1, 2], p=[.55, .35, .10]))):
            n += 1
            d = date(2025, 1, 1) + timedelta(days=int(r.integers(0, 680)))
            if d > corte:
                continue
            tipo = str(r.choice(["Ampliação de postos", "Redução de postos", "Prorrogação de vigência",
                                 "Reequilíbrio econômico", "Inclusão de serviço"], p=[.3, .15, .25, .15, .15]))
            impacto = {"Ampliação de postos": r.uniform(.03, .12), "Redução de postos": -r.uniform(.03, .1),
                       "Prorrogação de vigência": 0.0, "Reequilíbrio econômico": r.uniform(.01, .05),
                       "Inclusão de serviço": r.uniform(.02, .08)}[tipo]
            linhas.append(dict(contrato_id=c.contrato_id, numero=f"TA-{n:04d}", data=d.isoformat(), tipo=tipo,
                               descricao=f"{tipo} no contrato {c.contrato_id} ({c.cliente})",
                               impacto_faturamento_pct=round(float(impacto) * 100, 2),
                               impacto_faturamento=round(c.faturamento_contratado * float(impacto), 2)))
    return pd.DataFrame(linhas).sort_values(["contrato_id", "data"]).reset_index(drop=True)


def reajustes(contratos, fin):
    """Reajuste anual aplicado em cada contrato, com índice e mês."""
    r = fin[fin["reajuste"] > 0].groupby("contrato_id").agg(primeiro_mes=("mes", "min")).reset_index()
    c = contratos[["contrato_id", "cliente", "indice_reajuste", "mes_reajuste", "faturamento_contratado"]]
    d = c.merge(r, on="contrato_id", how="left")
    idx = {"IPCA": 4.6, "IGP-M": 3.2, "INPC": 4.4}
    d["percentual"] = d["indice_reajuste"].map(idx)
    d["valor_antes"] = d["faturamento_contratado"]
    d["valor_depois"] = (d["faturamento_contratado"] * (1 + d["percentual"] / 100)).round(2)
    d["situacao"] = np.where(d["primeiro_mes"].isna(), "Ainda não aplicado no período", "Aplicado")
    return d[["contrato_id", "cliente", "indice_reajuste", "mes_reajuste", "primeiro_mes",
              "percentual", "valor_antes", "valor_depois", "situacao"]]


def definir_prazos(contratos):
    """Prazo de cada contrato: 70% 5 anos, 20% 10 anos, 10% 1 ano (emergenciais).
    Semente própria; os cinco contratos-âncora (C001 a C005) são de 5 anos."""
    r = np.random.default_rng(4242)
    n = len(contratos)
    resto = r.permutation(np.arange(5, n))
    n10, n1 = round(n * .20), round(n * .10)
    prazo = np.full(n, 5)
    prazo[resto[:n10]] = 10
    prazo[resto[n10:n10 + n1]] = 1
    out = contratos.copy()
    out["prazo_anos"] = prazo
    out["tipo_contrato"] = np.where(prazo == 1, "Emergencial", "Regular")
    return out


def _mais_anos(d, k):
    return date(d.year + k, d.month, min(d.day, 28))


def ciclos_renovacao(contratos, corte):
    """Um registro por contrato e por ano de vigência. Cada aniversário é um vencimento:
    o Comercial pede o aceite 90 dias antes, o cliente responde em até 30 dias e o silêncio
    até o vencimento encerra o contrato. O ciclo corrente é o que termina no próximo aniversário."""
    r = np.random.default_rng(7070)
    linhas = []
    for c in contratos.itertuples():
        ini = date.fromisoformat(c.inicio_vigencia)
        fim_contrato = _mais_anos(ini, int(c.prazo_anos))
        n = corte.year - ini.year + (0 if _mais_anos(ini, corte.year - ini.year) > corte else 1)
        n = max(n, 1)
        for k in range(1, n + 1):
            ci, venc = _mais_anos(ini, k - 1), _mais_anos(ini, k)
            base = dict(contrato_id=c.contrato_id, cliente=c.cliente, ciclo=k, tipo_contrato=c.tipo_contrato,
                        prazo_total_anos=int(c.prazo_anos), inicio_ciclo=ci.isoformat(),
                        vencimento=venc.isoformat(), fim_contrato=fim_contrato.isoformat(),
                        dias_para_vencer=(venc - corte).days, gestor=c.gestor,
                        faturamento_contratado=c.faturamento_contratado)
            sol = resp = None
            reaj = round(float(r.uniform(3.6, 5.8)), 2)
            motivo = obs = ""
            rc = ""
            if k < n:                                   # ciclos passados: todos prorrogados
                sol = venc - timedelta(days=int(r.integers(60, 91)))
                resp = sol + timedelta(days=int(r.integers(4, 26)))
                st, rc = "Prorrogado", "Aceitou a prorrogação"
            else:
                d = (venc - corte).days
                if d > 120:
                    st, reaj = "Em vigor", None
                elif d > 90:
                    st, reaj = "Aceite a solicitar", None
                    obs = f"A janela de pedido de aceite abre em {d - 90} dias."
                else:
                    sorteio = str(r.choice(["Aceite recebido", "Aguardando resposta", "Aceite atrasado", "Em risco"],
                                           p=[.45, .30, .15, .10]))
                    if c.contrato_id == "C001":
                        sorteio = "Aceite atrasado"
                    elif c.contrato_id == "C003":
                        sorteio = "Em risco"
                    st = sorteio
                    if st == "Aceite atrasado":
                        reaj = None
                        obs = "O Comercial ainda não pediu o aceite ao cliente (a janela de 90 dias já abriu)."
                    else:
                        atras = int(r.integers(0, min(30, 90 - d) + 1))
                        sol = corte - timedelta(days=atras)
                        if c.contrato_id == "C003":
                            sol = date(2026, 10, 20)
                        if st == "Aceite recebido":
                            resp = sol + timedelta(days=int(r.integers(2, max(3, atras + 1))))
                            resp = min(resp, corte)
                            rc = "Aceitou a prorrogação"
                        elif st == "Em risco":
                            resp = sol + timedelta(days=int(r.integers(5, 15)))
                            resp = min(resp, corte)
                            rc = "Condicionou a prorrogação"
                            motivo = str(r.choice(["Preço acima do mercado", "Insatisfação com o SLA",
                                                   "Proposta concorrente", "Glosa recorrente"]))
                            if c.contrato_id == "C003":
                                motivo = "Insatisfação com o SLA e glosa recorrente"
                                rc = "Condicionou a prorrogação à melhora do SLA e à revisão da glosa"
            if c.contrato_id == "C001" and k == n:
                obs = ("O Comercial segura o pedido de aceite: o quadro subiu 14 postos sem termo aditivo. "
                       "Regularize o aditivo antes de pedir a prorrogação.")
            if c.tipo_contrato == "Emergencial" and not obs:
                obs = "Contrato emergencial de 1 ano, prorrogado por aditivo a cada vencimento."
            base.update(status=st,
                        data_solicitacao_aceite=sol.isoformat() if sol else "",
                        prazo_resposta=(sol + timedelta(days=30)).isoformat() if sol else "",
                        resposta_cliente=rc, data_resposta=resp.isoformat() if resp else "",
                        reajuste_proposto_pct=reaj if reaj is not None else "",
                        motivo_risco=motivo, observacao=obs)
            linhas.append(base)
    return pd.DataFrame(linhas)


# ============================================================ CORPORATIVO
def organograma(contratos):
    linhas = [dict(area=a, cargo=cg, nome=n, reporta_a=rep) for a, cg, n, rep in DIRETORIA]
    for g in sorted(contratos["gestor"].unique()):
        linhas.append(dict(area="Operações", cargo="Gestor de contratos", nome=g,
                           reporta_a="Diretor de Operações"))
    return pd.DataFrame(linhas)


def regionais(contratos, colab):
    at = colab[colab["situacao"] == "Ativo"].groupby("contrato_id").size()
    g = contratos.assign(colaboradores=contratos["contrato_id"].map(at).fillna(0).astype(int))
    d = g.groupby("regional").agg(contratos=("contrato_id", "count"),
                                  colaboradores=("colaboradores", "sum"),
                                  faturamento_contratado=("faturamento_contratado", "sum"),
                                  cidades=("cidade", lambda s: ", ".join(sorted(set(s))))).reset_index()
    sede = {"Sudeste": "São Paulo", "Sul": "Curitiba", "Centro-Oeste": "Goiânia", "Nordeste": "Recife"}
    ger = {"Sudeste": "Ricardo Amorim Leal", "Sul": "Cláudia Bitencourt Faro",
           "Centro-Oeste": "Márcio Toledo Pires", "Nordeste": "Juliana Siqueira Maia"}
    d["cidade_sede"] = d["regional"].map(sede)
    d["gerente_regional"] = d["regional"].map(ger)
    return d[["regional", "cidade_sede", "gerente_regional", "contratos", "colaboradores",
              "faturamento_contratado", "cidades"]]
