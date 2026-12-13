"""
montar_base.py — puxa os dados da API e monta a base gerencial (base.db).

É a etapa do "enxugar": dez endpoints com chaves e formatos diferentes viram
poucas tabelas com as MESMAS chaves (contrato_id e mes) e com as regras de
negócio aplicadas uma vez só. O agente nunca consulta a API crua.

Três origens, como numa empresa de verdade:
  - Operacional (API na porta 8000, X-API-Key): Suprimentos e PCM
  - Sistema de RH (API na porta 8200, X-API-Key): RH e Departamento Pessoal
  - servidor de arquivos (porta 8100, login e senha): Corporativo, Comercial e Contratos, Operação e Controladoria
Uso (com os três no ar):  python etl/montar_base.py
"""
import io
import os
import sqlite3
from pathlib import Path

import httpx
import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
BANCO = RAIZ / "base.db"
API = os.environ.get("NIMBUS_API_URL", "http://127.0.0.1:8000")
CHAVE = {"X-API-Key": os.environ.get("NIMBUS_API_KEY", "demo-nimbus")}
RH = os.environ.get("NIMBUS_RH_URL", "http://127.0.0.1:8200")
CHAVE_RH = {"X-API-Key": os.environ.get("NIMBUS_RH_KEY", "demo-rh")}
ARQUIVOS = os.environ.get("NIMBUS_ARQ_URL", "http://127.0.0.1:8100")
LOGIN_ARQ = (os.environ.get("NIMBUS_ARQ_USUARIO", "diretoria"), os.environ.get("NIMBUS_ARQ_SENHA", "nimbus-arquivos"))


# ------------------------------------------------------------ 1. extrair
def buscar(rota, rh=False, **params):
    """GET simples ou paginado: devolve sempre um DataFrame com tudo. rh=True consulta o sistema de RH."""
    with httpx.Client(base_url=RH if rh else API, headers=CHAVE_RH if rh else CHAVE, timeout=60) as cli:
        r = cli.get(rota, params=params)
        r.raise_for_status()
        corpo = r.json()
        if isinstance(corpo, list):
            return pd.DataFrame(corpo)
        itens, pagina = list(corpo["itens"]), 1
        while pagina < corpo["paginas"]:
            pagina += 1
            r = cli.get(rota, params={**params, "pagina": pagina, "por_pagina": corpo["por_pagina"]})
            r.raise_for_status()
            itens += r.json()["itens"]
        return pd.DataFrame(itens)


def arquivo(area, nome):
    """Baixa uma planilha (CSV) do servidor de arquivos e devolve um DataFrame."""
    with httpx.Client(base_url=ARQUIVOS, auth=LOGIN_ARQ, timeout=60) as cli:
        r = cli.get(f"/arquivo/{area}/dados/{nome}.csv")
        r.raise_for_status()
        return pd.read_csv(io.StringIO(r.text))


# ------------------------------------------------------------ 2. transformar
def custos(nf, produtos, precos):
    """Uma linha por item de nota, com categoria, mês e as marcas de não conformidade."""
    df = nf.merge(produtos[["produto_id", "descricao", "categoria", "subcategoria", "fornecedor_homologado"]],
                  on="produto_id", how="left")
    df["mes"] = df["data_emissao"].str[:7]
    df["fora_homologado"] = (df["fornecedor_id"] != df["fornecedor_homologado"]).astype(int)
    df["sem_solicitacao"] = df["solicitacao_id"].isna().astype(int)
    tab = precos.rename(columns={"preco_acordado": "preco_tabela"})[["mes", "produto_id", "preco_tabela"]]
    df = df.merge(tab, on=["mes", "produto_id"], how="left")
    df["acima_tabela"] = df["valor_total"] - df["preco_tabela"] * df["quantidade"]
    return df.drop(columns=["fornecedor_homologado"])


def quadro(func, meses, corte):
    """Ativos no último dia de cada mês (ou na data de corte), admitidos e desligados no mês."""
    adm = pd.to_datetime(func["admissao"])
    des = pd.to_datetime(func["desligamento"])
    partes = []
    for mes in meses:
        p = pd.Period(mes)
        fim = min(p.end_time.normalize(), corte)
        g = pd.DataFrame({
            "contrato_id": func["contrato_id"], "cargo": func["cargo"],
            "ativos": (adm <= fim) & (des.isna() | (des > fim)),
            "admitidos": adm.dt.to_period("M") == p,
            "desligados": des.dt.to_period("M") == p,
        }).groupby(["contrato_id", "cargo"], as_index=False).sum()
        g["mes"] = mes
        partes.append(g)
    q = pd.concat(partes)
    return q[(q["ativos"] + q["admitidos"] + q["desligados"]) > 0]


def ocorrencias_mes(oc):
    oc = oc.assign(mes=oc["data"].str[:7])
    return (oc.pivot_table(index=["contrato_id", "mes"], columns="tipo", values="funcionario_id",
                           aggfunc="count", fill_value=0)
              .rename(columns={"Falta": "faltas", "Atestado médico": "atestados", "Atraso": "atrasos"})
              .reset_index())


# ------------------------------------------------------------ 3. carregar
def corte_txt(nf):
    return pd.Timestamp(nf["data_emissao"].max()).date().isoformat()


def main():
    print(f"Lendo o Operacional em {API}, o sistema de RH em {RH} e o servidor de arquivos em {ARQUIVOS} ...")
    contratos = arquivo("10_comercial_contratos", "contratos")
    fornecedores = buscar("/fornecedores")
    produtos = buscar("/produtos")
    precos = buscar("/tabela-precos")
    nf = buscar("/notas-fiscais", por_pagina=5000)
    func = buscar("/funcionarios", rh=True, por_pagina=5000)
    oc = buscar("/ocorrencias", rh=True, por_pagina=5000)
    orc = arquivo("50_controladoria", "orcamento")
    ind = arquivo("40_operacoes", "indicadores")
    fin = arquivo("50_controladoria", "financeiro")
    sal = buscar("/salarios", rh=True)
    anx = buscar("/anexo-materiais")
    ben = buscar("/beneficios", rh=True)
    est = buscar("/estoque", por_pagina=5000).fillna({"data_entrada": ""})
    sol = buscar("/solicitacoes", por_pagina=5000)
    # áreas novas (v2): RH detalhado, operação, inventário e financeiro de recebimento
    pt = buscar("/tabelas/ponto_mensal", rh=True, por_pagina=5000)
    hc = buscar("/tabelas/headcount_mensal", rh=True, por_pagina=5000)
    tu = buscar("/tabelas/turnover_mensal", rh=True, por_pagina=5000)
    rs = buscar("/tabelas/rescisoes", rh=True, por_pagina=5000)
    fe = buscar("/tabelas/ferias", rh=True, por_pagina=5000)
    aso = buscar("/tabelas/asos", rh=True, por_pagina=5000)
    tr = buscar("/tabelas/treinamentos", rh=True, por_pagina=5000)
    cham = arquivo("40_operacoes", "chamados")
    inv = buscar("/tabelas/inventario_mensal", por_pagina=5000)
    rec = arquivo("50_controladoria", "contas_receber")
    adt = arquivo("10_comercial_contratos", "aditivos")
    ciclos = arquivo("10_comercial_contratos", "ciclos_renovacao")
    cola = buscar("/tabelas/colaboradores", rh=True, por_pagina=5000)

    corte = pd.Timestamp(nf["data_emissao"].max())
    meses = sorted(nf["data_emissao"].str[:7].unique())
    fato_custos = custos(nf, produtos, precos)
    fato_quadro = quadro(func, meses, corte)
    fato_ocorr = ocorrencias_mes(oc)

    # ---- RH: ficha de presença e movimentação, resumidas por contrato e mês
    fato_ponto = (pt.groupby(["contrato_id", "mes"])
                  .agg(colaboradores=("funcionario_id", "count"), dias_previstos=("dias_previstos", "sum"),
                       dias_trabalhados=("dias_trabalhados", "sum"), faltas=("faltas", "sum"),
                       atestados=("atestados", "sum"), atrasos=("atrasos", "sum"),
                       horas_extras=("horas_extras", "sum"), valor_horas_extras=("valor_horas_extras", "sum"))
                  .round(2).reset_index())
    fato_ponto["ausencias_por_posto"] = ((fato_ponto["faltas"] + fato_ponto["atestados"])
                                         / fato_ponto["colaboradores"].clip(lower=1)).round(3)
    rs_m = rs.assign(mes=rs["data"].str[:7]).groupby(["contrato_id", "mes"]).agg(
        rescisoes=("funcionario_id", "count"), custo_rescisao=("total_rescisao", "sum")).round(2).reset_index()
    fato_mov = tu.merge(rs_m, on=["contrato_id", "mes"], how="left").fillna({"rescisoes": 0, "custo_rescisao": 0})
    fato_headcount = hc.copy()

    # pendências de RH por contrato: o que está vencido hoje
    at = set(cola.loc[cola["situacao"] == "Ativo", "funcionario_id"])
    fv = fe[(fe["status"] == "Vencida") & fe["funcionario_id"].isin(at)].groupby("contrato_id").size()
    av = aso[aso["funcionario_id"].isin(at)].sort_values("data").drop_duplicates(["funcionario_id", "tipo"], keep="last")
    av = av[(av["tipo"] == "Periódico") & (av["vencimento"].fillna("") < corte_txt(nf))].groupby("contrato_id").size()
    tv = tr[(tr["vigente"] == "Sim") & (tr["situacao"] == "Vencido") & tr["funcionario_id"].isin(at)].groupby("contrato_id").size()
    vagas = hc[hc["mes"] == hc["mes"].max()].groupby("contrato_id")["vagas_abertas"].sum()
    dim_pend = pd.DataFrame({"ferias_vencidas": fv, "aso_vencido": av, "treinamento_vencido": tv,
                             "vagas_abertas": vagas}).fillna(0).astype(int).reset_index()
    dim_pend = dim_pend.rename(columns={"index": "contrato_id"})

    # ---- Operações: chamados por tipo
    fato_chamados = (cham.groupby(["contrato_id", "mes", "tipo"])
                     .agg(chamados=("chamado_id", "count"),
                          no_prazo=("no_prazo", lambda s: int((s == "Sim").sum()))).reset_index())
    # ---- Suprimentos: inventário
    fato_inventario = inv.copy()
    # ---- Controladoria: contas a receber
    fato_receber = rec.copy()

    BANCO.unlink(missing_ok=True)
    with sqlite3.connect(BANCO) as con:
        contratos.to_sql("dim_contrato", con, index=False)
        fornecedores.to_sql("dim_fornecedor", con, index=False)
        produtos.to_sql("dim_produto", con, index=False)
        fato_custos.to_sql("fato_custos", con, index=False)
        fato_quadro.to_sql("fato_quadro", con, index=False)
        fato_ocorr.to_sql("fato_ocorrencias", con, index=False)
        orc.to_sql("fato_orcamento", con, index=False)
        ind.to_sql("fato_indicadores", con, index=False)
        fin.to_sql("fato_financeiro", con, index=False)
        sal.to_sql("dim_salario", con, index=False)
        anx.to_sql("dim_anexo", con, index=False)
        ben.to_sql("dim_beneficio", con, index=False)
        est.to_sql("fato_estoque", con, index=False)
        sol[sol["status"] != "Atendida"].to_sql("solicitacoes_abertas", con, index=False)
        fato_ponto.to_sql("fato_ponto", con, index=False)
        fato_mov.to_sql("fato_movimentacao", con, index=False)
        fato_headcount.to_sql("fato_headcount", con, index=False)
        dim_pend.to_sql("dim_pendencias_rh", con, index=False)
        fato_chamados.to_sql("fato_chamados", con, index=False)
        fato_inventario.to_sql("fato_inventario", con, index=False)
        fato_receber.to_sql("fato_receber", con, index=False)
        adt.to_sql("dim_aditivo", con, index=False)
        ciclos.to_sql("fato_ciclo_renovacao", con, index=False)
        pd.DataFrame([{"data_corte": corte.date().isoformat(),
                       "mes_incompleto": corte.strftime("%Y-%m") if corte != corte + pd.offsets.MonthEnd(0) else ""}]
                     ).to_sql("meta", con, index=False)
        con.execute("CREATE INDEX ix_custos ON fato_custos (contrato_id, mes, categoria)")
        con.execute("CREATE INDEX ix_quadro ON fato_quadro (contrato_id, mes)")

    print(f"base.db criada. Corte dos dados: {corte.date()}")
    for nome, df in [("fato_custos", fato_custos), ("fato_quadro", fato_quadro),
                     ("fato_ocorrencias", fato_ocorr), ("fato_orcamento", orc), ("fato_indicadores", ind),
                     ("fato_financeiro", fin), ("fato_estoque", est), ("fato_ponto", fato_ponto),
                     ("fato_movimentacao", fato_mov), ("fato_headcount", fato_headcount),
                     ("dim_pendencias_rh", dim_pend), ("fato_chamados", fato_chamados),
                     ("fato_inventario", fato_inventario), ("fato_receber", fato_receber), ("dim_aditivo", adt)]:
        print(f"  {nome:18s} {len(df):>7,} linhas")


if __name__ == "__main__":
    main()
