"""
servidor_mcp.py — Analista Operacional IA da Nimbus Facilities (dados fictícios).

Servidor MCP com ferramentas sobre a base gerencial (números) e sobre os
documentos (RAG). Feito com o SDK oficial do MCP para Python, versão 2.x.

Testar sem o Claude:  python agente/servidor_mcp.py --teste
Ligar no Claude Desktop: veja o README.
"""
import sqlite3
import sys
from pathlib import Path

import pandas as pd
from mcp.server.mcpserver import MCPServer

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "rag"))
import rag  # noqa: E402

BANCO = RAIZ / "base.db"
ORIGEM = {"sup": "Operacional (API) · Suprimentos e PCM", "rh": "Sistema de RH (API) · RH e Departamento Pessoal",
          "ctr": "Servidor de arquivos · Comercial e Contratos", "ope": "Servidor de arquivos · Operação",
          "cont": "Servidor de arquivos · Controladoria"}


def fonte(*k):
    return "; ".join(ORIGEM[x] for x in k)


FONTE = fonte("sup", "ctr")
servidor = MCPServer("analista-operacional")


# ------------------------------------------------------------ apoio
def conectar():
    """Somente leitura: o agente nunca altera a base."""
    return sqlite3.connect(f"file:{BANCO}?mode=ro", uri=True)


def brl(v):
    return "R$ " + f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def periodos(con, meses, ate_mes):
    """(meses anteriores, meses recentes, aviso). Corta sozinho o mês incompleto."""
    todos = [r[0] for r in con.execute("SELECT DISTINCT mes FROM fato_custos ORDER BY mes")]
    incompleto = con.execute("SELECT mes_incompleto FROM meta").fetchone()[0]
    aviso = ""
    if not ate_mes and incompleto:
        ate_mes = max(m for m in todos if m < incompleto)
        aviso = f" {incompleto} foi excluído por estar incompleto (dados até o corte)."
    todos = [m for m in todos if m <= ate_mes] if ate_mes else todos
    return todos[-2 * meses:-meses], todos[-meses:], aviso


def marcar(df, anterior, recente):
    df = df[df["mes"].isin(anterior + recente)].copy()
    df["periodo"] = df["mes"].isin(recente).map({True: "recente", False: "anterior"})
    return df


def por_periodo(df, indice, valor, meses):
    t = df.pivot_table(index=indice, columns="periodo", values=valor, aggfunc="sum", fill_value=0)
    return t.reindex(columns=["anterior", "recente"], fill_value=0) / meses


def cabecalho(anterior, recente, aviso):
    return (f"Período anterior: {anterior[0]} a {anterior[-1]}. Recente: {recente[0]} a {recente[-1]}. "
            f"Valores em média mensal.{aviso} Fonte: {FONTE}.")


# ------------------------------------------------------------ ferramentas
@servidor.tool()
def buscar_documentos(pergunta: str, contrato_id: str = "") -> str:
    """Busca trechos em contratos, política de compras e manual operacional.
    Use para saber o que o contrato prevê (postos, anexo de materiais, reajuste,
    SLA, repasse de materiais extras) ou o que as regras internas dizem.
    Passe contrato_id (ex.: 'C002') para buscar só naquele contrato e nas políticas.
    Não traz valores realizados: para números use as outras ferramentas."""
    trechos = rag.buscar(pergunta, k=4, contrato_id=contrato_id or None)
    return "\n\n".join(f"[{t['fonte']} > {t['secao']}] (similaridade {t['nota']})\n{t['texto']}"
                       for t in trechos)


@servidor.tool()
def visao_geral(mes: str = "") -> str:
    """Panorama da carteira inteira num mês (padrão: último mês completo): custo
    total por categoria contra o orçamento, quadro de ativos, custo por ativo,
    contratos abaixo da meta de SLA e não conformidades de compra. Use para
    perguntas abertas sobre 'como está a operação'."""
    with conectar() as con:
        if not mes:
            _, rec, _ = periodos(con, 1, "")
            mes = rec[-1]
        cat = pd.read_sql("SELECT categoria, SUM(valor_total) AS realizado, SUM(sem_solicitacao) AS sem_sol, "
                          "SUM(fora_homologado) AS fora_hom, SUM(MAX(acima_tabela, 0)) AS acima "
                          "FROM fato_custos WHERE mes = ? GROUP BY 1", con, params=[mes])
        orc = pd.read_sql("SELECT categoria, SUM(valor_previsto) AS previsto FROM fato_orcamento "
                          "WHERE mes = ? GROUP BY 1", con, params=[mes])
        ativos = con.execute("SELECT SUM(ativos) FROM fato_quadro WHERE mes = ?", [mes]).fetchone()[0]
        est, n_est = con.execute("SELECT COALESCE(SUM(valor_total), 0), COUNT(DISTINCT contrato_id) FROM fato_estoque WHERE mes = ?", [mes]).fetchone()
        sla = pd.read_sql("SELECT i.contrato_id, c.cliente, i.pct_no_prazo, c.meta_sla_pct FROM fato_indicadores i "
                          "JOIN dim_contrato c USING (contrato_id) WHERE i.mes = ? AND i.pct_no_prazo < c.meta_sla_pct "
                          "ORDER BY i.pct_no_prazo", con, params=[mes])
    t = cat.merge(orc, on="categoria", how="outer").fillna(0)
    t["desvio_%"] = ((t["realizado"] / t["previsto"].where(t["previsto"] > 0) - 1) * 100).round(1)
    total = t["realizado"].sum()
    linhas = [f"Mês {mes}. Fonte: {fonte("sup", "ctr")}.",
              f"Custo de materiais: {brl(total)} | orçamento {brl(t['previsto'].sum())} | ativos {ativos} | "
              f"custo por ativo {brl(total / ativos)}.",
              f"Compras sem solicitação: {int(t['sem_sol'].sum())} itens. Fora do fornecedor homologado: "
              f"{int(t['fora_hom'].sum())} itens. Pago acima da tabela: {brl(t['acima'].sum())}.",
              "\nPor categoria:\n" + t[["categoria", "realizado", "previsto", "desvio_%"]]
              .assign(realizado=t["realizado"].map(brl), previsto=t["previsto"].map(brl)).to_string(index=False),
              f"Estoque nos almoxarifados (ativo, fora do lucro): {brl(est)} em {n_est} contratos.",
              f"\nContratos abaixo da meta de SLA ({len(sla)}):\n" + (sla.head(10).to_string(index=False) if len(sla) else "nenhum")]
    return "\n".join(linhas)


@servidor.tool()
def ranking_variacao(categoria: str = "Materiais de limpeza", meses: int = 3, ate_mes: str = "") -> str:
    """Ranking dos contratos pela variação do custo médio mensal de uma categoria:
    últimos N meses contra os N anteriores, com o quadro médio de ativos e o custo
    por ativo. Categorias: Todas, Materiais de limpeza, Uniformes, EPIs, Manutenção,
    Jardinagem, Copa. O mês incompleto é excluído sozinho. Use para 'quais
    contratos mais aumentaram (ou caíram)'."""
    with conectar() as con:
        anterior, recente, aviso = periodos(con, meses, ate_mes)
        if len(anterior) < meses:
            return "Não há meses suficientes na base para essa comparação."
        todas = categoria.strip().lower() == "todas"
        c = pd.read_sql("SELECT contrato_id, mes, valor_total FROM fato_custos" + ("" if todas else " WHERE categoria = ?"),
                        con, params=[] if todas else [categoria])
        q = pd.read_sql("SELECT contrato_id, mes, SUM(ativos) AS ativos FROM fato_quadro GROUP BY 1, 2", con)
        nomes = pd.read_sql("SELECT contrato_id, cliente FROM dim_contrato", con).set_index("contrato_id")
    if c.empty:
        return f"Categoria '{categoria}' não encontrada."
    t = por_periodo(marcar(c, anterior, recente), "contrato_id", "valor_total", meses)
    a = por_periodo(marcar(q, anterior, recente), "contrato_id", "ativos", meses)
    t["variacao"] = t["recente"] - t["anterior"]
    t["var_%"] = (t["variacao"] / t["anterior"].where(t["anterior"] > 0) * 100).round(1)
    t["ativos_ant"], t["ativos_rec"] = a["anterior"].round(0), a["recente"].round(0)
    t["custo_ativo_%"] = ((t["recente"] / a["recente"]) / (t["anterior"] / a["anterior"]) * 100 - 100).round(1)
    t = t.join(nomes)
    altas = t.sort_values("variacao", ascending=False).head(8)
    baixas = t.sort_values("variacao").head(3)
    fmt = lambda d: d[["cliente", "anterior", "recente", "variacao", "var_%", "ativos_ant", "ativos_rec",
                       "custo_ativo_%"]].assign(**{k: d[k].map(brl) for k in ["anterior", "recente", "variacao"]}).to_string()
    return (f"{categoria}. {cabecalho(anterior, recente, aviso)}\n"
            f"custo_ativo_% = variação do custo por ativo (separa crescimento de quadro de consumo maior).\n\n"
            f"Maiores aumentos:\n{fmt(altas)}\n\nMaiores quedas:\n{fmt(baixas)}")


@servidor.tool()
def explicar_variacao(contrato_id: str, categoria: str = "Materiais de limpeza",
                      meses: int = 3, ate_mes: str = "") -> str:
    """Abre a variação de custo de um contrato numa categoria: efeito preço e
    efeito quantidade por item, itens novos, fornecedores, compras fora do
    homologado, sem solicitação ou acima da tabela, quadro de ativos e orçamento.
    Use depois de ranking_variacao para explicar o porquê de um aumento."""
    with conectar() as con:
        anterior, recente, aviso = periodos(con, meses, ate_mes)
        todas = categoria.strip().lower() == "todas"
        c = pd.read_sql("SELECT * FROM fato_custos WHERE contrato_id = ?" + ("" if todas else " AND categoria = ?"),
                        con, params=[contrato_id] if todas else [contrato_id, categoria])
        q = pd.read_sql("SELECT mes, SUM(ativos) AS ativos, SUM(admitidos) AS admitidos FROM fato_quadro "
                        "WHERE contrato_id = ? GROUP BY mes", con, params=[contrato_id])
        orc = pd.read_sql("SELECT mes, SUM(valor_previsto) AS previsto FROM fato_orcamento WHERE contrato_id = ?"
                          + ("" if todas else " AND categoria = ?") + " GROUP BY mes", con,
                          params=[contrato_id] if todas else [contrato_id, categoria])
        forn = pd.read_sql("SELECT fornecedor_id, razao_social FROM dim_fornecedor", con).set_index("fornecedor_id")
        cli = con.execute("SELECT cliente FROM dim_contrato WHERE contrato_id = ?", [contrato_id]).fetchone()
    c = marcar(c, anterior, recente)
    if c.empty or not cli:
        return f"Sem lançamentos de {categoria} no contrato {contrato_id} nesse período."
    tot = c.groupby("periodo")["valor_total"].sum().reindex(["anterior", "recente"], fill_value=0) / meses
    qa = q.set_index("mes")["ativos"]
    at_a, at_r = qa.reindex(anterior).mean(), qa.reindex(recente).mean()
    linhas = [f"{contrato_id} {cli[0]} · {categoria}. {cabecalho(anterior, recente, aviso)}",
              f"Custo: {brl(tot['anterior'])} -> {brl(tot['recente'])} ({(tot['recente'] / tot['anterior'] - 1) * 100:+.1f}%).",
              f"Ativos médios: {at_a:.0f} -> {at_r:.0f}. Custo por ativo: {brl(tot['anterior'] / at_a)} -> "
              f"{brl(tot['recente'] / at_r)}.",
              "Ativos e admitidos por mês: " + ", ".join(f"{r.mes}: {r.ativos} (+{r.admitidos})"
                                                         for r in q[q['mes'].isin(anterior + recente)].itertuples())]
    prev = orc[orc["mes"].isin(recente)]["previsto"].sum()
    if prev:
        real = tot["recente"] * meses
        linhas.append(f"Orçamento do período recente: {brl(prev)}; realizado {brl(real)} ({(real / prev - 1) * 100:+.1f}%).")

    # efeito preço x efeito quantidade, item a item
    qt = por_periodo(c, ["produto_id", "descricao"], "quantidade", meses)
    vl = por_periodo(c, ["produto_id", "descricao"], "valor_total", meses)
    p_ant = vl["anterior"] / qt["anterior"].where(qt["anterior"] > 0)
    p_rec = vl["recente"] / qt["recente"].where(qt["recente"] > 0)
    it = pd.DataFrame({"qtd_ant": qt["anterior"].round(1), "qtd_rec": qt["recente"].round(1),
                       "preco_ant": p_ant.round(2), "preco_rec": p_rec.round(2),
                       "variacao": vl["recente"] - vl["anterior"]})
    it["efeito_preco"] = ((p_rec - p_ant) * qt["recente"]).fillna(0)
    it["efeito_qtd"] = it["variacao"] - it["efeito_preco"]
    it["obs"] = ""
    it.loc[qt["anterior"] == 0, "obs"] = "ITEM NOVO"
    it.loc[qt["recente"] == 0, "obs"] = "parou de comprar"
    linhas.append(f"Soma dos itens: efeito preço {brl(it['efeito_preco'].sum())}, "
                  f"efeito quantidade {brl(it['efeito_qtd'].sum())}.")
    top = it.loc[it["variacao"].abs().sort_values(ascending=False).index].head(8).copy()
    for col in ["variacao", "efeito_preco", "efeito_qtd"]:
        top[col] = top[col].map(brl)
    linhas.append("\nItens que mais mudaram:\n" + top.to_string())

    # fornecedores e não conformidades no período recente
    r = c[c["periodo"] == "recente"]
    f = por_periodo(c, "fornecedor_id", "valor_total", meses)
    f["variacao"] = f["recente"] - f["anterior"]
    f = f.join(forn).sort_values("variacao", ascending=False).head(5)
    linhas.append("\nFornecedores (média mensal):\n" + f.assign(
        **{k: f[k].map(brl) for k in ["anterior", "recente", "variacao"]}).to_string())
    linhas.append(f"\nNo período recente: {int(r['sem_solicitacao'].sum())} itens sem solicitação, "
                  f"{int(r['fora_homologado'].sum())} fora do fornecedor homologado, "
                  f"{brl(r['acima_tabela'].clip(lower=0).sum())} pagos acima da tabela.")
    return "\n".join(linhas)


@servidor.tool()
def resumo_contrato(contrato_id: str, meses: int = 3) -> str:
    """Ficha de um contrato nos últimos N meses completos: cadastro, custo por
    categoria contra o orçamento, quadro, absenteísmo, SLA e satisfação do
    cliente. Use para 'como está o contrato X'."""
    with conectar() as con:
        _, rec, aviso = periodos(con, meses, "")
        cad = pd.read_sql("SELECT * FROM dim_contrato WHERE contrato_id = ?", con, params=[contrato_id])
        if cad.empty:
            return f"Contrato {contrato_id} não encontrado."
        ph = ",".join("?" * len(rec))
        cat = pd.read_sql(f"SELECT categoria, SUM(valor_total) AS realizado FROM fato_custos "
                          f"WHERE contrato_id = ? AND mes IN ({ph}) GROUP BY 1", con, params=[contrato_id, *rec])
        orc = pd.read_sql(f"SELECT categoria, SUM(valor_previsto) AS previsto FROM fato_orcamento "
                          f"WHERE contrato_id = ? AND mes IN ({ph}) GROUP BY 1", con, params=[contrato_id, *rec])
        mens = pd.read_sql(f"""
            SELECT q.mes, q.ativos, q.admitidos, q.desligados, COALESCE(o.faltas, 0) + COALESCE(o.atestados, 0) AS ausencias,
                   p.ausencias_por_posto, i.pct_no_prazo, i.satisfacao_cliente
            FROM (SELECT mes, SUM(ativos) AS ativos, SUM(admitidos) AS admitidos, SUM(desligados) AS desligados
                  FROM fato_quadro WHERE contrato_id = ? GROUP BY mes) q
            LEFT JOIN fato_ocorrencias o ON o.contrato_id = ? AND o.mes = q.mes
            LEFT JOIN fato_ponto p ON p.contrato_id = ? AND p.mes = q.mes
            LEFT JOIN fato_indicadores i ON i.contrato_id = ? AND i.mes = q.mes
            ORDER BY q.mes""", con, params=[contrato_id] * 4)
    c = cad.iloc[0]
    t = cat.merge(orc, on="categoria", how="outer").fillna(0)
    t["desvio_%"] = ((t["realizado"] / t["previsto"].where(t["previsto"] > 0) - 1) * 100).round(1)
    mens["ausencias_por_posto"] = mens["ausencias_por_posto"].round(2)  # mesma conta de ponto_contrato (ficha de presença)
    return "\n".join([
        f"{contrato_id} {c.cliente} · {c.segmento} · {c.cidade}/{c.uf} · gestor {c.gestor}. Fonte: {fonte("ctr", "sup", "rh", "ope")}.{aviso}",
        f"Postos previstos: {c.headcount_previsto}. Meta de SLA: {c.meta_sla_pct:.0f}%. Reajuste: {c.indice_reajuste}.",
        f"\nCusto x orçamento, soma de {rec[0]} a {rec[-1]}:\n" + t.assign(
            realizado=t["realizado"].map(brl), previsto=t["previsto"].map(brl)).to_string(index=False),
        "\nMês a mês (referência de absenteísmo: até 0,40 ausência por posto, mesma conta da ficha de presença):\n" + mens.to_string(index=False)])


@servidor.tool()
def consumo_vs_anexo(contrato_id: str, meses: int = 3) -> str:
    """Cláusula 5: compara o consumo médio mensal de cada material de um contrato com o
    previsto no Anexo I, marcando itens acima da tolerância de 10% e fora do anexo."""
    with conectar() as con:
        _, rec, aviso = periodos(con, meses, "")
        ph = ",".join("?" * len(rec))
        r = pd.read_sql(f"SELECT produto_id, descricao, SUM(quantidade) / {len(rec)} AS realizado FROM fato_custos "
                        f"WHERE contrato_id = ? AND mes IN ({ph}) GROUP BY 1, 2", con, params=[contrato_id, *rec])
        a = pd.read_sql("SELECT produto_id, qtd_mensal_prevista AS previsto FROM dim_anexo WHERE contrato_id = ?", con, params=[contrato_id])
    t = r.merge(a, on="produto_id", how="outer").fillna({"realizado": 0})
    t["desvio_%"] = ((t["realizado"] / t["previsto"] - 1) * 100).round(1)
    t["situacao"] = "ok"
    t.loc[t["desvio_%"] > 10, "situacao"] = "ACIMA DA TOLERÂNCIA"
    t.loc[t["previsto"].isna(), "situacao"] = "FORA DO ANEXO"
    t = t.sort_values(["situacao", "desvio_%"], ascending=[True, False])
    return (f"{contrato_id} · consumo médio de {rec[0]} a {rec[-1]} contra o Anexo I (tolerância 10%).{aviso} Fonte: {fonte("sup", "ctr")}.\n\n"
            + t.round(1).head(25).to_string(index=False))


@servidor.tool()
def decomposicao_carteira(mes: str = "") -> str:
    """Controladoria: por que a carteira não bate a meta. Estrutura de custo em % do faturamento (impostos,
    sede, mão de obra por componente, materiais, glosa) comparando contratos que bateram e que não bateram
    a meta, mediana do lucro, contratos por faixa de lucro e quantos têm SLA abaixo da meta."""
    with conectar() as con:
        _, recente, aviso = periodos(con, 3, "")
        mes = mes or recente[-1]
        f = pd.read_sql("SELECT f.*, c.meta_sla_pct FROM fato_financeiro f JOIN dim_contrato c USING (contrato_id) WHERE f.mes = ?", con, params=[mes])
        i = pd.read_sql("SELECT contrato_id, pct_no_prazo FROM fato_indicadores WHERE mes = ?", con, params=[mes])
    if f.empty:
        return f"Mês {mes} fora da base."
    f = f.merge(i, on="contrato_id", how="left")
    f["pct"] = f["lucro_real"] / f["faturamento_real"] * 100
    f["bateu"] = f["lucro_real"] >= f["meta_lucro"]
    f["vr_va_vt"] = f["custo_vr"] + f["custo_va"] + f["custo_transporte"]
    f["extras"] = f["cobertura_faltas"] + f["horas_extras"] + f["provisao_rescisao"]
    g = {"Todos": f, "Bateram a meta": f[f["bateu"]], "Não bateram a meta": f[~f["bateu"]]}
    cols = [("Impostos", "impostos"), ("Despesas da sede", "despesas_sede"), ("Mão de obra total", "custo_mao_de_obra"),
            ("  Salários e encargos", "salarios_encargos"), ("  VR + VA + transporte", "vr_va_vt"),
            ("  Cobertura de faltas", "cobertura_faltas"), ("  Horas extras", "horas_extras"),
            ("  Provisão de rescisão", "provisao_rescisao"), ("Materiais", "custo_materiais"), ("Glosa", "glosa"),
            ("Lucro real", "lucro_real"), ("Meta de lucro", "meta_lucro")]
    t = pd.DataFrame({f"{n} ({len(d)})": [f"{d[c].sum() / d['faturamento_real'].sum() * 100:.1f}%" for _, c in cols] for n, d in g.items()},
                     index=[n for n, _ in cols])
    nb = g["Não bateram a meta"]
    faixas = pd.cut(f["pct"], [-1e9, 0, 3, 6, 8, 1e9], right=False, labels=["prejuízo", "0 a 3%", "3 a 6%", "6 a 8%", "8% ou mais"]).value_counts().sort_index()
    sla = lambda d: int((d["pct_no_prazo"] < d["meta_sla_pct"]).sum())
    return "\n".join([f"Decomposição da carteira em {mes}.{aviso} Fonte: {fonte("cont", "rh", "sup", "ope")}.",
        f"Mediana do lucro real: {f['pct'].median():.1f}% (todos); {g['Bateram a meta']['pct'].median():.1f}% (bateram); {nb['pct'].median():.1f}% (não bateram).",
        "\nContratos por faixa de lucro real:\n" + faixas.to_string(),
        "\nEstrutura de custo, em % do faturamento real:\n" + t.to_string(),
        f"\nSoma dos déficits individuais dos que não bateram: {brl((nb['meta_lucro'] - nb['lucro_real']).sum())}. Cobertura + horas extras + provisão de rescisão "
        f"(a planilha de preço não prevê) consomem {nb['extras'].sum() / nb['faturamento_real'].sum() * 100:.1f}% do faturamento deles.",
        f"Com SLA abaixo da meta: {sla(g['Bateram a meta'])} dos que bateram e {sla(nb)} dos que não bateram. Com glosa: {int((nb['glosa'] > 0).sum())} dos que não bateram."])


@servidor.tool()
def ranking_lucro(mes: str = "", meses: int = 3) -> str:
    """Ranking de lucro real dos contratos no mês (padrão: último mês completo): quantos bateram
    a meta de lucro, os de pior e melhor lucro real, as maiores glosas do mês e os que mais perderam
    lucro nos últimos N meses contra os N anteriores.
    Faturamento real = faturamento contratado + reajuste - glosa.
    Lucro do contrato = faturamento real - impostos (ISS + PIS/COFINS) - custo de mão de obra - custo de materiais.
    Lucro real = lucro do contrato - despesas da sede (4,5% do faturamento).
    Use para 'quais contratos dão lucro ou prejuízo' e 'quem não bateu a meta'."""
    with conectar() as con:
        anterior, recente, aviso = periodos(con, meses, "")
        mes = mes or recente[-1]
        f = pd.read_sql("SELECT f.*, c.cliente, c.meta_lucro_pct FROM fato_financeiro f JOIN dim_contrato c USING (contrato_id)", con)
    m = f[f["mes"] == mes].set_index("contrato_id")
    if m.empty:
        return f"Mês {mes} fora da base."
    ant = f[f["mes"].isin(anterior)].groupby("contrato_id")[["lucro_real", "faturamento_real"]].sum()
    rec = f[f["mes"].isin(recente)].groupby("contrato_id")[["lucro_real", "faturamento_real"]].sum()
    queda = (rec["lucro_real"] / rec["faturamento_real"] - ant["lucro_real"] / ant["faturamento_real"]) * 100
    fmt = lambda d: d[["cliente", "faturamento_real", "lucro_real", "lucro_pct", "meta_lucro_pct", "bateu_meta", "diferenca_meta"]].assign(
        faturamento_real=d["faturamento_real"].map(brl), lucro_real=d["lucro_real"].map(brl),
        diferenca_meta=d["diferenca_meta"].map(brl)).to_string()
    tot = m[["faturamento_real", "lucro_real", "meta_lucro", "glosa", "reajuste"]].sum()
    with conectar() as con:
        inc = con.execute("SELECT mes_incompleto FROM meta").fetchone()[0]
    comp = f[(f["mes"] <= mes) & (f["mes"] != inc)]
    nb = comp[comp["bateu_meta"] == "Sim"].groupby("contrato_id").size()
    nm = comp["mes"].nunique()
    ab = m[m["bateu_meta"] == "Não"].sort_values("diferenca_meta")
    ab = ab.assign(faltou=(-ab["diferenca_meta"]).map(brl), meses_que_bateu=[f"{int(nb.get(c, 0))} de {nm}" for c in ab.index])[
        ["cliente", "lucro_pct", "meta_lucro_pct", "faltou", "meses_que_bateu"]]
    return "\n".join([f"Resultado de {mes}.{aviso} Fonte: {fonte("cont", "rh", "sup", "ctr")} (fato_financeiro).",
        f"Carteira: faturamento real {brl(tot['faturamento_real'])} (reajustes {brl(tot['reajuste'])}, glosas {brl(tot['glosa'])}), "
        f"lucro real {brl(tot['lucro_real'])} ({tot['lucro_real'] / tot['faturamento_real'] * 100:.1f}%), meta {brl(tot['meta_lucro'])}.",
        f"Bateram a meta de lucro: {(m['bateu_meta'] == 'Sim').sum()} de {len(m)}. Com prejuízo: {(m['lucro_real'] < 0).sum()}. "
        f"Lucro real abaixo de 3% (crítico): {(m['lucro_pct'] < 3).sum()}.",
        "\nPiores lucros (% do faturamento real):\n" + fmt(m.sort_values("lucro_pct").head(8)),
        "\nMaiores distâncias abaixo da meta (R$):\n" + fmt(m[m["bateu_meta"] == "Não"].sort_values("diferenca_meta").head(5)),
        f"\nTodos os que não bateram a meta em {mes} ({len(ab)}), do maior para o menor déficit. "
        f"'meses que bateu' conta os meses completos até {mes}:\n" + ab.to_string(),
        "\nMelhores lucros:\n" + fmt(m.sort_values("lucro_pct", ascending=False).head(5)),
        f"\nGlosas no mês: {(m['glosa'] > 0).sum()} contratos, total {brl(m['glosa'].sum())}.\n"
        + (m[m["glosa"] > 0].sort_values("glosa", ascending=False).head(8)
           .assign(pct_faturamento=lambda d: (d["glosa"] / (d["faturamento_contratado"] + d["reajuste"]) * 100).round(1),
                   valor=lambda d: d["glosa"].map(brl))
           [["cliente", "valor", "pct_faturamento"]].to_string() if (m["glosa"] > 0).any() else "nenhuma"),
        f"\nMaiores quedas de lucro (pontos percentuais, {recente[0]} a {recente[-1]} contra {anterior[0]} a {anterior[-1]}):\n"
        + queda.sort_values().head(5).round(1).rename("variação p.p.").to_frame().join(m["cliente"]).to_string()])


@servidor.tool()
def resultado_contrato(contrato_id: str) -> str:
    """Conta do contrato mês a mês: faturamento contratado, reajuste, glosa, faturamento real,
    postos e ticket médio real, custo de mão de obra (salários e encargos, VA, transporte e cobertura de faltas), custo de materiais,
    lucro real em R$ e %, meta de lucro e se bateu. Use para explicar por que o lucro de um contrato
    subiu ou caiu."""
    with conectar() as con:
        f = pd.read_sql("SELECT * FROM fato_financeiro WHERE contrato_id = ? ORDER BY mes", con, params=[contrato_id])
        cli = con.execute("SELECT cliente, regra_glosa, fator_encargos, adicional_cobertura_pct, meta_lucro_pct, meta_sla_pct, "
                          "faturamento_contratado, indice_reajuste, mes_reajuste, iss_pct FROM dim_contrato WHERE contrato_id = ?",
                          [contrato_id]).fetchone()
        inc = con.execute("SELECT mes_incompleto FROM meta").fetchone()[0]
    if f.empty or not cli:
        return f"Contrato {contrato_id} não encontrado."
    t = f.set_index("mes")
    completos = t[t.index != inc]
    cols = ["faturamento_contratado", "reajuste", "glosa", "faturamento_real", "postos_ativos", "ticket_medio_real", "impostos",
            "salarios_encargos", "custo_vr", "custo_va", "custo_transporte", "cobertura_faltas", "custo_mao_de_obra",
            "mat_limpeza", "mat_uniformes", "mat_epis", "mat_ferramentas", "mat_outros", "custo_materiais", "lucro_contrato", "despesas_sede", "lucro_real", "lucro_pct", "meta_lucro", "bateu_meta"]
    t = t[cols].copy()
    for c in [x for x in cols if x not in ("postos_ativos", "lucro_pct", "bateu_meta")]:
        t[c] = t[c].map(brl)
    return (f"{contrato_id} {cli[0]} · conta mensal do contrato. Fonte: {fonte("cont", "rh", "sup")} (fato_financeiro). "
            f"{inc} está incompleto (valores proporcionais ao corte).\n"
            f"Regras deste contrato: faturamento contratado {brl(cli[6])}/mês, reajuste pelo {cli[7]} no mês {cli[8]} (cláusula 4); "
            f"glosa modelo {cli[1]}, meta de SLA {cli[5]:.0f}% (cláusula 6); fator de encargos {cli[2]}, "
            f"cobertura de faltas com adicional de {cli[3]}%, ISS {cli[9]}% + PIS/COFINS 5,5%, despesas da sede 4,5%, "
            f"meta de lucro real {cli[4]}% do faturamento (Anexo II). "
            f"Leia o contrato com buscar_documentos para o texto exato.\n"
            f"Bateu a meta de lucro em {(completos['bateu_meta'] == 'Sim').sum()} de {len(completos)} meses completos. "
            f"custo_mao_de_obra = salarios_encargos + custo_vr + custo_va + custo_transporte + cobertura_faltas. "
            f"custo_materiais = mat_limpeza (químicos e descartáveis) + mat_uniformes + mat_epis + mat_ferramentas (rodos, vassouras, mops, baldes, panos, esponjas) + mat_outros (copa, manutenção, jardinagem). "
            f"lucro_contrato = faturamento_real - impostos - custo_mao_de_obra - custo_materiais. "
            f"lucro_real = lucro_contrato - despesas_sede.\n\n{t.to_string()}")


@servidor.tool()
def beneficios_contrato(contrato_id: str) -> str:
    """Benefícios de um contrato por cargo (Anexo II): vale-refeição (VR) por dia, dias no mês (12x36 tem 15),
    coparticipação, vale-alimentação (VA) mensal, vale-transporte com o desconto de 6% do salário, fretado ou ajuda de
    combustível, o custo completo por cargo no último mês (salário e encargos + benefícios, com ativos e % de benefícios)
    e o custo mensal da empresa com VR, VA e transporte, mês a mês. Cada contrato tem a sua regra."""
    with conectar() as con:
        b = pd.read_sql("SELECT * FROM dim_beneficio WHERE contrato_id = ?", con, params=[contrato_id])
        c = con.execute("SELECT cliente, cidade, politica_vr, vr_dia_base, coparticipacao_vr_pct, transporte, "
                        "conducoes_por_trajeto, portaria_12x36, va_mensal FROM dim_contrato WHERE contrato_id = ?", [contrato_id]).fetchone()
        f = pd.read_sql("SELECT mes, postos_ativos, custo_vr, custo_va, custo_transporte, custo_mao_de_obra FROM fato_financeiro "
                        "WHERE contrato_id = ? ORDER BY mes", con, params=[contrato_id])
        inc = con.execute("SELECT mes_incompleto FROM meta").fetchone()[0]
        _, rec, _ = periodos(con, 3, "")
        sal = pd.read_sql("SELECT cargo, salario_posto FROM dim_salario WHERE contrato_id = ?", con, params=[contrato_id])
        fator = con.execute("SELECT fator_encargos FROM dim_contrato WHERE contrato_id = ?", [contrato_id]).fetchone()
        qc = pd.read_sql("SELECT cargo, ativos FROM fato_quadro WHERE contrato_id = ? AND mes = ?", con, params=[contrato_id, rec[-1]])
    if b.empty or not c:
        return f"Contrato {contrato_id} não encontrado."
    pol = {"igual": "mesmo VR para todos", "lideranca": "VR maior para liderança (+35% encarregado e supervisor, +15% técnico)"}[c[2]]
    t = b[["cargo", "vr_dia", "dias_mes", "vr_empresa_mes", "va_empresa_mes", "vt_dia", "desconto_6pct_mes", "transporte_empresa_mes",
           "beneficios_empresa_mes"]].copy()
    for k in ["vr_dia", "vr_empresa_mes", "va_empresa_mes", "vt_dia", "desconto_6pct_mes", "transporte_empresa_mes", "beneficios_empresa_mes"]:
        t[k] = t[k].map(brl)
    f["beneficios_pct_mao_de_obra"] = ((f["custo_vr"] + f["custo_va"] + f["custo_transporte"]) / f["custo_mao_de_obra"] * 100).round(1)
    for k in ["custo_vr", "custo_va", "custo_transporte", "custo_mao_de_obra"]:
        f[k] = f[k].map(brl)
    transp = ("ônibus fretado (sem vale-transporte)" if c[5] == "Fretado"
              else f"vale-transporte, {c[6]} condução(ões) por trajeto, tarifa de {c[1]}; o empregado paga até 6% do salário base")
    va = f"{brl(c[8])} por mês, igual para todos" if c[8] else "não há"
    # custo completo por cargo no último mês completo: salário do posto × fator de encargos + VR + VA + transporte
    pc = b.merge(sal, on="cargo").merge(qc, on="cargo", how="left").fillna({"ativos": 0})
    pc = pc[pc["ativos"] > 0].copy()
    pc["ativos"] = pc["ativos"].astype(int)
    pc["salario_encargos"] = pc["salario_posto"] * fator[0]
    pc["custo_posto"] = pc["salario_encargos"] + pc["beneficios_empresa_mes"]
    pc["custo_cargo_mes"] = pc["custo_posto"] * pc["ativos"]
    pc["beneficios_pct_custo"] = (pc["beneficios_empresa_mes"] / pc["custo_posto"] * 100).round(1)
    cc = pc[["cargo", "ativos", "salario_posto", "salario_encargos", "vr_empresa_mes", "va_empresa_mes", "transporte_empresa_mes",
             "custo_posto", "custo_cargo_mes", "beneficios_pct_custo"]].copy()
    for k in ["salario_posto", "salario_encargos", "vr_empresa_mes", "va_empresa_mes", "transporte_empresa_mes", "custo_posto", "custo_cargo_mes"]:
        cc[k] = cc[k].map(brl)
    tot = pc["custo_cargo_mes"].sum()
    por_cargo = (f"\n\nCusto completo por cargo em {rec[-1]} (por posto: salário do posto × fator de encargos {fator[0]} + VR + VA + transporte; "
                 f"sem cobertura de faltas, que não é por cargo). Total {brl(tot)}; benefícios = {pc['beneficios_empresa_mes'].mul(pc['ativos']).sum() / tot * 100:.1f}% "
                 f"desse custo.\n{cc.to_string(index=False)}")
    return (f"{contrato_id} {c[0]} · benefícios por cargo. Fonte: {fonte("rh", "cont")} (dim_beneficio, fato_financeiro). {inc} está incompleto.\n"
            f"Vale-refeição (VR): {pol}; base {brl(c[3])}/dia; coparticipação do empregado {c[4]}%. Vale-alimentação (VA): {va}. "
            f"Transporte: {transp}. Controlador de acesso em 12x36: {c[7]}. Valores por posto e por mês, custo da empresa.\n\n{t.to_string(index=False)}"
            f"{por_cargo}\n\nCusto mensal do contrato com benefícios:\n{f.to_string(index=False)}")


@servidor.tool()
def estoque_contrato(contrato_id: str = "", mes: str = "") -> str:
    """Estoque (ativo) nos almoxarifados dos contratos no fim do mês (padrão: último mês completo):
    materiais, uniformes, EPIs e equipamentos (reserva técnica ou parado). Sem contrato_id: visão da carteira,
    maiores estoques, cobertura de materiais em meses e equipamentos parados. Com contrato_id: posição por item,
    cobertura de materiais, reserva de uniformes e EPIs sobre o quadro, dias de equipamento parado e evolução mensal.
    Estoque é ativo: não entra no lucro do mês (o custo entra pela nota fiscal)."""
    with conectar() as con:
        _, rec, _ = periodos(con, 3, "")
        mes = mes or rec[-1]
        e = pd.read_sql("SELECT * FROM fato_estoque", con)
        compras = pd.read_sql("SELECT contrato_id, mes, SUM(valor_total) v FROM fato_custos "
                              "WHERE categoria NOT IN ('Uniformes', 'EPIs') GROUP BY 1, 2", con)
        ct = pd.read_sql("SELECT contrato_id, cliente, almoxarifado_local FROM dim_contrato", con).set_index("contrato_id")
        ativos = pd.read_sql("SELECT contrato_id, SUM(ativos) a FROM fato_quadro WHERE mes = ? GROUP BY 1", con,
                             params=[mes]).set_index("contrato_id")["a"]
    em = e[e["mes"] == mes]
    if em.empty:
        return f"Mês {mes} fora da base."
    meses = sorted(compras["mes"].unique())
    ult3 = [m for m in meses if m <= mes][-3:]
    consumo = compras[compras["mes"].isin(ult3)].groupby("contrato_id")["v"].sum() / len(ult3)
    fim = pd.Timestamp(mes) + pd.offsets.MonthEnd(0)
    parados = em[em["situacao"] == "Parado"].assign(
        dias_parado=lambda d: (fim - pd.to_datetime(d["data_entrada"])).dt.days)
    por = em.pivot_table(index="contrato_id", columns="categoria", values="valor_total", aggfunc="sum", fill_value=0)
    por["total"] = por.sum(axis=1)
    por["cobertura_materiais_meses"] = (por.get("Materiais", 0) / consumo.reindex(por.index)).round(1)
    por["excedente_materiais"] = (por.get("Materiais", 0) - 1.5 * consumo.reindex(por.index)).clip(lower=0).fillna(0)
    kits = em[em["item_id"] == "P024"].groupby("contrato_id")["quantidade"].sum() / 3
    por["reserva_uniformes_pct_quadro"] = (kits.reindex(por.index).fillna(0) / ativos.reindex(por.index) * 100).round(0)
    if not contrato_id:
        top = por.sort_values("total", ascending=False).head(8).join(ct["cliente"])
        cob = por[por["cobertura_materiais_meses"] > 1.5].sort_values("cobertura_materiais_meses", ascending=False).join(ct["cliente"])
        fmt = lambda d: d.assign(**{k: d[k].map(brl) for k in d.columns if k not in ("cliente", "cobertura_materiais_meses", "reserva_uniformes_pct_quadro")}).to_string()
        res = por[por["reserva_uniformes_pct_quadro"] > 10].sort_values("reserva_uniformes_pct_quadro", ascending=False).join(ct["cliente"])
        exc = por["excedente_materiais"].sum()
        val_par = parados[parados["dias_parado"] > 60]["valor_total"].sum() if len(parados) else 0
        return "\n".join([f"Estoque em {mes} (fim do mês). Fonte: {fonte("sup")} (fato_estoque). Estoque é ativo: não entra no lucro do mês.",
            f"Carteira: {brl(em['valor_total'].sum())} em {em['contrato_id'].nunique()} contratos com almoxarifado "
            f"({(ct['almoxarifado_local'] == 'Sim').sum()} de {len(ct)} têm almoxarifado no local).",
            "Por categoria: " + ", ".join(f"{k} {brl(v)}" for k, v in em.groupby("categoria")["valor_total"].sum().items()) + ".",
            "\nMaiores estoques:\n" + fmt(top),
            f"Capital preso: {brl(val_par + exc)} = equipamentos parados há mais de 60 dias {brl(val_par)} + materiais acima de 1,5 mês {brl(exc)} "
            f"(excedente = estoque de materiais - 1,5 × compra média mensal dos últimos 3 meses).",
            f"\nMateriais acima de 1,5 mês de consumo (limite do manual) ({len(cob)}):\n" + (fmt(cob) if len(cob) else "nenhum"),
            f"\nReserva de uniformes acima de 10% do quadro (kits de camisa polo ÷ ativos) ({len(res)}):\n" + (fmt(res) if len(res) else "nenhum"),
            f"\nEquipamentos parados (o manual manda remanejar depois de 60 dias):\n" +
            (parados.join(ct["cliente"], on="contrato_id")[["contrato_id", "cliente", "descricao", "quantidade", "valor_total", "data_entrada", "dias_parado"]]
             .assign(valor_total=lambda d: d["valor_total"].map(brl)).to_string(index=False) if len(parados) else "nenhum")])
    if contrato_id not in ct.index:
        return f"Contrato {contrato_id} não encontrado."
    if ct.loc[contrato_id, "almoxarifado_local"] != "Sim":
        return f"{contrato_id} {ct.loc[contrato_id, 'cliente']} não tem almoxarifado no local (cláusula 8): entrega semanal, estoque zero."
    x = em[em["contrato_id"] == contrato_id]
    uni = x[x["categoria"].isin(["Uniformes", "EPIs"])]
    kits = uni[uni["item_id"] == "P024"]["quantidade"].sum() / 3
    evol = e[e["contrato_id"] == contrato_id].pivot_table(index="mes", columns="categoria", values="valor_total", aggfunc="sum", fill_value=0)
    evol["total"] = evol.sum(axis=1)
    cobm = por.loc[contrato_id, "cobertura_materiais_meses"]
    p = parados[parados["contrato_id"] == contrato_id]
    itens = x.sort_values("valor_total", ascending=False)[["categoria", "item_id", "descricao", "quantidade", "valor_unitario", "valor_total", "situacao", "data_entrada"]]
    return "\n".join([f"{contrato_id} {ct.loc[contrato_id, 'cliente']} · estoque em {mes}. Fonte: {fonte("sup")} (fato_estoque).",
        f"Total {brl(x['valor_total'].sum())}: " + ", ".join(f"{k} {brl(v)}" for k, v in x.groupby("categoria")["valor_total"].sum().items()) + ".",
        f"Cobertura de materiais: {str(cobm).replace('.', ',')} mês(es) da compra média dos últimos 3 meses (limite 1,5); "
        f"excedente acima do limite {brl(por.loc[contrato_id, 'excedente_materiais'])}. "
        f"Reserva de camisas polo ≈ {kits:.0f} kits para {int(ativos.get(contrato_id, 0))} ativos ({kits / max(1, ativos.get(contrato_id, 1)) * 100:.0f}% do quadro; limite 10%).",
        ("Equipamentos parados: " + "; ".join(f"{r.quantidade} {r.descricao} desde {r.data_entrada} ({r.dias_parado} dias, {brl(r.valor_total)})"
                                              for r in p.itertuples()) + ".") if len(p) else "Nenhum equipamento parado.",
        "\nItens:\n" + itens.assign(valor_unitario=itens["valor_unitario"].map(brl), valor_total=itens["valor_total"].map(brl)).head(30).to_string(index=False),
        "\nEvolução mensal (R$):\n" + evol.round(0).astype(int).to_string()])


@servidor.tool()
def consultar_base(sql: str) -> str:
    """Consulta SQL de leitura (SELECT) na base gerencial, para o que as outras
    ferramentas não cobrem. Tabelas:
    dim_contrato(contrato_id, cliente, segmento, cidade, uf, regional, gestor, headcount_previsto, meta_sla_pct, ...);
    dim_fornecedor(fornecedor_id, razao_social); dim_produto(produto_id, descricao, categoria, subcategoria);
    fato_custos(nf_numero, data_emissao, mes, contrato_id, fornecedor_id, produto_id, descricao, categoria,
      quantidade, valor_unitario, valor_total, solicitacao_id, sem_solicitacao, fora_homologado, preco_tabela, acima_tabela);
    fato_quadro(contrato_id, mes, cargo, ativos, admitidos, desligados);
    fato_ocorrencias(contrato_id, mes, faltas, atestados, atrasos);
    fato_orcamento(contrato_id, mes, categoria, valor_previsto);
    fato_indicadores(contrato_id, mes, chamados_abertos, pct_no_prazo, satisfacao_cliente);
    fato_financeiro(contrato_id, mes, faturamento_contratado, reajuste, glosa, faturamento_real, postos_ativos,
      ticket_medio_real, impostos, custo_mao_de_obra, salarios_encargos, custo_vr, custo_va, custo_transporte, cobertura_faltas,
      custo_materiais, mat_limpeza, mat_uniformes, mat_epis, mat_ferramentas, mat_outros, lucro_contrato, despesas_sede, lucro_real, lucro_pct, meta_lucro,
      bateu_meta ('Sim'/'Não'), diferenca_meta);
    dim_salario(contrato_id, cargo, salario_base, adicional, motivo_adicional, salario_posto);
    dim_beneficio(contrato_id, cargo, vr_dia, dias_mes, coparticipacao_vr_pct, vr_empresa_mes, va_empresa_mes, vt_dia,
      desconto_6pct_mes, vt_empresa_mes, fretado_mes, ajuda_combustivel_mes, transporte_empresa_mes, beneficios_empresa_mes);
    fato_estoque(contrato_id, mes, categoria, item_id, descricao, quantidade, valor_unitario, valor_total, situacao, data_entrada);
    dim_contrato também tem faturamento_contratado, indice_reajuste, mes_reajuste, regra_glosa (A a D), fator_encargos,
    adicional_cobertura_pct, meta_lucro_pct, iss_pct, politica_vr, vr_dia_base, coparticipacao_vr_pct, va_mensal, transporte,
    conducoes_por_trajeto, portaria_12x36, almoxarifado_local.
    meta(data_corte, mes_incompleto). mes no formato '2026-10'. Devolve até 60 linhas."""
    if not sql.strip().lower().startswith(("select", "with")):
        return "Só consultas de leitura (SELECT) são permitidas."
    with conectar() as con:
        df = pd.read_sql(sql, con)
    return f"{len(df)} linhas (até 60 abaixo). Fonte: {fonte("sup", "rh", "ctr", "ope", "cont")}.\n\n{df.head(60).to_string(index=False)}"


# ------------------------------------------------------------ prompt
@servidor.prompt()
def relatorio_gerencial(pergunta: str) -> str:
    """Responde a uma pergunta gerencial no formato de relatório do Analista Operacional."""
    return f"""Você é o Analista Operacional IA da Nimbus Facilities. Responda usando as ferramentas do servidor.

Pergunta: {pergunta}

Como trabalhar:
1. Números vêm só das ferramentas (visao_geral, ranking_variacao, explicar_variacao,
   resumo_contrato, ranking_lucro, resultado_contrato, beneficios_contrato, estoque_contrato, consultar_base). Nunca estime um número que a base pode calcular.
2. Para cada contrato que aparecer na resposta, use buscar_documentos com o contrato_id
   para ler o que o contrato prevê (postos, anexo de materiais, repasse, SLA).
3. Cruze número com regra: um aumento só é "fora do previsto" se o contrato ou a política disser isso.
4. Resultado se fala na língua da diretoria: faturamento real, custo de mão de obra, custo de materiais,
   impostos, lucro do contrato, despesas da sede, lucro real (R$ e %) e se o contrato bateu a meta de lucro dele. Não use as palavras receita e margem.

Formato:
## Resumo
Duas ou três frases com a resposta direta.
## Fatos
Cada fato começa com a área entre colchetes ([RH], [Suprimentos], [Operação], [Financeiro]
ou [Contratos]) e traz número, período e fonte (ferramenta ou documento).
## Hipóteses
Cada causa provável com a evidência (efeito preço, efeito quantidade, quadro, item novo,
fornecedor, cláusula) e o grau: forte, média ou fraca.
## Próximos passos
Ações concretas para o gestor.
## O que falta para confirmar
Dados que não estão na base nem nos documentos."""


def teste():
    """Chama as ferramentas direto, sem MCP, para conferir que funcionam."""
    print(visao_geral()[:900], "\n" + "=" * 80)
    print(ranking_variacao()[:1500], "\n" + "=" * 80)
    print(explicar_variacao("C002")[:2500], "\n" + "=" * 80)
    print(buscar_documentos("materiais fora do anexo", "C002")[:800])


if __name__ == "__main__":
    if "--teste" in sys.argv:
        teste()
    else:
        servidor.run()   # stdio: conversa com o Claude Desktop por stdin/stdout


# ---------------------------------------------------------------- RH, operação e áreas (v2)
def _cad(con, contrato_id):
    c = pd.read_sql("SELECT * FROM dim_contrato WHERE contrato_id = ?", con, params=[contrato_id])
    return None if c.empty else c.iloc[0]


@servidor.tool()
def ponto_contrato(contrato_id: str) -> str:
    """RH: ficha de presença de um contrato mês a mês: colaboradores, faltas, atestados, atrasos,
    horas extras e ausências por posto, contra a referência de 0,40 do manual operacional.
    Use para explicar absenteísmo, custo de cobertura de faltas e hora extra."""
    with conectar() as con:
        c = _cad(con, contrato_id)
        if c is None:
            return f"Contrato {contrato_id} não encontrado."
        d = pd.read_sql("SELECT p.*, f.horas_extras AS custo_he_conta FROM fato_ponto p LEFT JOIN fato_financeiro f "
                        "ON f.contrato_id = p.contrato_id AND f.mes = p.mes WHERE p.contrato_id = ? ORDER BY p.mes",
                        con, params=[contrato_id])
        inc = pd.read_sql("SELECT mes_incompleto FROM meta", con).iloc[0, 0]
        comp = d[d["mes"] != inc]
        linhas = [f"{r.mes}: {r.colaboradores} colaboradores, {r.faltas} faltas, {r.atestados} atestados, "
                  f"{r.atrasos} atrasos, {int(r.horas_extras)} h extras ({brl(r.valor_horas_extras)} sem encargos; "
                  f"{brl(r.custo_he_conta)} na conta do contrato, com encargos), "
                  f"{r.ausencias_por_posto:.2f} ausência por posto"
                  f"{'  << acima da referência' if r.ausencias_por_posto > .4 else ''}" for r in d.itertuples()]
        return (f"{contrato_id} {c.cliente} · ficha de presença. Fonte: {fonte("rh")}.\n"
                f"Referência do manual: 0,40 ausência (falta + atestado) por posto por mês.\n"
                f"O valor das horas extras do ponto é antes dos encargos; na conta do contrato (resultado_contrato) entra multiplicado pelo fator de encargos.\n"
                f"Média dos meses completos: {comp['ausencias_por_posto'].mean():.2f}.\n\n" + "\n".join(linhas))


@servidor.tool()
def movimentacao_contrato(contrato_id: str) -> str:
    """RH: admissões, desligamentos, turnover, rescisões e custo de rescisão de um contrato mês a mês,
    comparando a provisão lançada na conta do contrato com o realizado. Saída em lote costuma ser
    redução de escopo e exige termo aditivo."""
    with conectar() as con:
        c = _cad(con, contrato_id)
        if c is None:
            return f"Contrato {contrato_id} não encontrado."
        d = pd.read_sql("SELECT * FROM fato_movimentacao WHERE contrato_id = ? ORDER BY mes", con, params=[contrato_id])
        f = pd.read_sql("SELECT mes, provisao_rescisao FROM fato_financeiro WHERE contrato_id = ?", con, params=[contrato_id])
        inc = pd.read_sql("SELECT mes_incompleto FROM meta", con).iloc[0, 0]
        comp = d[d["mes"] != inc]
        prov = float(f[f["mes"] != inc]["provisao_rescisao"].sum())
        real = float(comp["custo_rescisao"].sum())
        linhas = [f"{r.mes}: quadro {r.quadro_inicial} → {r.quadro_final}, {r.admitidos} admissões, "
                  f"{r.desligados} desligamentos, turnover {r.turnover_pct:.2f}%, "
                  f"{int(r.rescisoes)} rescisões ({brl(r.custo_rescisao)})" for r in d.itertuples()]
        lote = [r for r in comp.itertuples() if r.desligados >= max(5, r.quadro_inicial * .1)]
        return (f"{contrato_id} {c.cliente} · movimentação de pessoal. Fonte: {fonte("rh")}.\n"
                f"Turnover médio: {comp['turnover_pct'].mean():.2f}% ao mês. "
                f"{int(comp['admitidos'].sum())} admissões e {int(comp['desligados'].sum())} desligamentos no período.\n"
                f"Rescisão realizada {brl(real)} × provisão na conta do contrato {brl(prov)} "
                f"({'cobre' if prov >= real else 'NÃO cobre'}, diferença {brl(abs(prov - real))}).\n"
                + (f"Saída em lote: {'; '.join(f'{r.mes} com {r.desligados}' for r in lote)}. Confira o aditivo.\n"
                   if lote else "") + "\n" + "\n".join(linhas))


@servidor.tool()
def pendencias_rh(contrato_id: str = "") -> str:
    """RH: pendências de hoje, por contrato ou na carteira: férias vencidas (pagas em dobro),
    ASO periódico vencido, reciclagem de treinamento vencida e vagas em aberto."""
    with conectar() as con:
        d = pd.read_sql("SELECT p.*, c.cliente FROM dim_pendencias_rh p "
                        "JOIN dim_contrato c USING (contrato_id)", con)
        if contrato_id:
            r = d[d["contrato_id"] == contrato_id]
            if r.empty:
                return f"Contrato {contrato_id} sem pendências registradas."
            r = r.iloc[0]
            return (f"{contrato_id} {r.cliente} · pendências de RH hoje. Fonte: {fonte("rh")}.\n"
                    f"Férias vencidas: {r.ferias_vencidas}\nASO periódico vencido: {r.aso_vencido}\n"
                    f"Reciclagem vencida: {r.treinamento_vencido}\nVagas em aberto: {r.vagas_abertas}")
        fora = []
        for col, nome in [("ferias_vencidas", "Férias vencidas"), ("aso_vencido", "ASO vencido"),
                          ("treinamento_vencido", "Reciclagem vencida"), ("vagas_abertas", "Vagas em aberto")]:
            top = d.nlargest(5, col)
            top = top[top[col] > 0]
            fora.append(f"{nome}: {int(d[col].sum())} na carteira. Piores: "
                        + ("; ".join(f"{t.contrato_id} {t.cliente} ({int(getattr(t, col))})" for t in top.itertuples())
                           or "nenhum"))
        d["total"] = d["ferias_vencidas"] + d["aso_vencido"] + d["treinamento_vencido"]
        t = d[(d["total"] + d["vagas_abertas"]) > 0].sort_values("total", ascending=False)[
            ["contrato_id", "cliente", "ferias_vencidas", "aso_vencido", "treinamento_vencido", "vagas_abertas", "total"]]
        return (f"Pendências de RH na carteira (posição na data de corte dos dados). Fonte: {fonte('rh')}.\n" + "\n".join(fora)
                + "\n\nTodos os contratos com alguma pendência (os demais não têm):\n" + t.to_string(index=False))


@servidor.tool()
def aditivos_contrato(contrato_id: str) -> str:
    """Contratos: quadro previsto na cláusula 3 contra o quadro ativo, mês a mês e por cargo, e os
    termos aditivos assinados. Avisa quando o quadro mudou SEM aditivo, que é não conformidade
    comercial. Use sempre que o quadro de um contrato subir ou cair."""
    with conectar() as con:
        c = _cad(con, contrato_id)
        if c is None:
            return f"Contrato {contrato_id} não encontrado."
        h = pd.read_sql("SELECT mes, SUM(previsto) p, SUM(ativos) a FROM fato_headcount "
                        "WHERE contrato_id = ? GROUP BY mes ORDER BY mes", con, params=[contrato_id])
        ad = pd.read_sql("SELECT * FROM dim_aditivo WHERE contrato_id = ? ORDER BY data", con, params=[contrato_id])
        ult = h.iloc[-1]
        cargo = pd.read_sql("SELECT cargo, previsto, ativos FROM fato_headcount WHERE contrato_id = ? AND mes = ? "
                            "AND previsto <> ativos", con, params=[contrato_id, ult.mes])
        dif = int(ult.a - ult.p)
        txt = (f"{contrato_id} {c.cliente} · quadro previsto (cláusula 3) × ativo. Fonte: {fonte("ctr","rh")}.\n"
               f"Previsto no contrato: {int(c.headcount_previsto)} postos.\n"
               + "\n".join(f"{r.mes}: previsto {int(r.p)}, ativo {int(r.a)} ({int(r.a - r.p):+d})" for r in h.itertuples()))
        if not cargo.empty:
            txt += "\nDiferença por cargo no último mês: " + "; ".join(
                f"{r.cargo}: previsto {int(r.previsto)}, ativo {int(r.ativos)}" for r in cargo.itertuples())
        txt += f"\n\nTermos aditivos: {len(ad)}\n" + ("\n".join(
            f"{r.numero} em {r.data}: {r.tipo}, impacto {brl(r.impacto_faturamento)} ({r.impacto_faturamento_pct:+.2f}%)"
            for r in ad.itertuples()) if len(ad) else "nenhum registrado.")
        if abs(dif) >= 3 and ad.empty:
            txt += (f"\n\nALERTA: o quadro está {'acima' if dif > 0 else 'abaixo'} do previsto em {abs(dif)} postos "
                    f"e NÃO há termo aditivo. "
                    + ("A Nimbus paga a folha sem faturar." if dif > 0
                       else "A Nimbus fatura um serviço que não presta, e o cliente pode pedir devolução."))
        return txt


def _saude(con, contrato_id):
    """SLA, glosa e lucro do contrato no último mês completo."""
    _, rec, _ = periodos(con, 1, "")
    mes = rec[-1]
    f = pd.read_sql("SELECT glosa, faturamento_real, lucro_real FROM fato_financeiro WHERE contrato_id = ? AND mes = ?",
                    con, params=[contrato_id, mes])
    i = pd.read_sql("SELECT pct_no_prazo FROM fato_indicadores WHERE contrato_id = ? AND mes = ?", con, params=[contrato_id, mes])
    c = _cad(con, contrato_id)
    return dict(mes=mes, sla=float(i.pct_no_prazo.iloc[0]) if len(i) else None, meta=float(c.meta_sla_pct),
                glosa=float(f.glosa.iloc[0]) if len(f) else 0.0,
                lucro=float(f.lucro_real.iloc[0] / f.faturamento_real.iloc[0] * 100) if len(f) else None,
                meta_lucro=float(c.meta_lucro_pct), fat=float(f.faturamento_real.iloc[0]) if len(f) else 0.0)


def _pp(v):
    return "—" if v is None else f"{v:.1f}".replace(".", ",") + "%"


def _dbr(s):
    return "—" if not s or pd.isna(s) else "/".join(str(s).split("-")[::-1])


def _ciclo_atual(con):
    ci = pd.read_sql("SELECT * FROM fato_ciclo_renovacao", con)
    return ci, ci.sort_values("ciclo").groupby("contrato_id").tail(1)


@servidor.tool()
def vencimentos_carteira(dias_limite: int = 120) -> str:
    """Contratos: contratos que vencem nos próximos N dias (padrão 120) com a situação do aceite da
    prorrogação, SLA e lucro do contrato e a receita mensal em risco. Todo contrato vence a cada
    aniversário: o Comercial pede o aceite 90 dias antes, o cliente responde em 30 dias e o silêncio
    até o vencimento encerra o contrato. Aponta aceite atrasado e cliente em risco."""
    lim = max(1, min(400, int(dias_limite)))
    with conectar() as con:
        corte = pd.Timestamp(con.execute("SELECT data_corte FROM meta").fetchone()[0])
        ci, atual = _ciclo_atual(con)
        atual = atual.assign(d=(pd.to_datetime(atual["vencimento"]) - corte).dt.days)
        a = atual[(atual.d >= 0) & (atual.d <= lim)].sort_values("d")
        linhas, fat = [], {}
        for r in a.itertuples():
            h = _saude(con, r.contrato_id)
            fat[r.contrato_id] = h["fat"] or float(r.faturamento_contratado)
            linhas.append([r.contrato_id, r.cliente, _dbr(r.vencimento), int(r.d), r.status,
                           _dbr(r.data_solicitacao_aceite), _pp(h["sla"]), _pp(h["lucro"]), brl(fat[r.contrato_id])])
        prazos = ci.drop_duplicates("contrato_id").prazo_total_anos.value_counts().sort_index()
    t = pd.DataFrame(linhas, columns=["contrato", "cliente", "vencimento", "dias", "situação do aceite",
                                      "aceite pedido em", "SLA", "lucro", "faturamento mês"])
    def lista(st):
        s = a[a.status.isin(st)]
        return "; ".join(f"{r.contrato_id} {r.cliente} ({int(r.d)} dias)" for r in s.itertuples()) or "nenhum"
    aberto = a[a.status.isin(["Aceite atrasado", "Aguardando resposta", "Em risco", "Aceite a solicitar"])]
    return (f"Vencimentos nos próximos {lim} dias (posição em {_dbr(str(corte.date()))}). Fonte: {fonte('ctr', 'cont')}.\n"
            f"Prazos da carteira: " + " | ".join(f"{k} {'ano (emergencial)' if k == 1 else 'anos'}: {v}" for k, v in prazos.items())
            + ". Todo contrato vence a cada aniversário; o Comercial pede o aceite 90 dias antes, o cliente responde em 30 dias "
            "e o silêncio até o vencimento encerra o contrato.\n"
            f"Contratos que vencem: {len(a)}. Faturamento mensal sob renovação (último mês completo): {brl(sum(fat.values()))}.\n\n"
            + (t.to_string(index=False) if len(t) else "nenhum vencimento na janela.")
            + f"\n\nALERTAS\nAceite atrasado (janela de 90 dias já aberta e o Comercial não pediu): {lista(['Aceite atrasado'])}\n"
            f"Cliente em risco: {lista(['Em risco'])}\n"
            f"Receita em risco (aceite em aberto, atrasado ou cliente em risco): {brl(sum(fat[c] for c in aberto.contrato_id))} por mês.")


@servidor.tool()
def renovacao_contrato(contrato_id: str) -> str:
    """Contratos: ciclo de vencimento de um contrato (prazo de 1, 5 ou 10 anos), situação do aceite do cliente,
    histórico de prorrogações e o que o Comercial precisa resolver antes de pedir a prorrogação (SLA,
    glosa, lucro abaixo da meta, aditivo pendente)."""
    with conectar() as con:
        c = _cad(con, contrato_id)
        if c is None:
            return f"Contrato {contrato_id} não encontrado."
        corte = pd.Timestamp(con.execute("SELECT data_corte FROM meta").fetchone()[0])
        cl = pd.read_sql("SELECT * FROM fato_ciclo_renovacao WHERE contrato_id = ? ORDER BY ciclo", con, params=[contrato_id])
        h = _saude(con, contrato_id)
        ad = pd.read_sql("SELECT 1 FROM dim_aditivo WHERE contrato_id = ?", con, params=[contrato_id])
        hc = pd.read_sql("SELECT SUM(ativos) a, SUM(previsto) p FROM fato_headcount WHERE contrato_id = ? GROUP BY mes ORDER BY mes",
                         con, params=[contrato_id])
    a = cl.iloc[-1]
    d = (pd.Timestamp(a.vencimento) - corte).days
    dif = int(hc.iloc[-1].a - hc.iloc[-1].p)
    pend = []
    if h["sla"] is not None and h["sla"] < h["meta"]:
        pend.append(f"SLA {_pp(h['sla'])} abaixo da meta de {h['meta']:.0f}% (glosa de {brl(h['glosa'])} no mês)")
    if h["lucro"] is not None and h["lucro"] < h["meta_lucro"]:
        pend.append(f"lucro real de {_pp(h['lucro'])} abaixo da meta de {_pp(h['meta_lucro'])}: revisar preço antes da proposta")
    if abs(dif) >= 3 and ad.empty:
        pend.append(f"quadro {'acima' if dif > 0 else 'abaixo'} do previsto em {abs(dif)} postos sem termo aditivo: regularizar antes de pedir o aceite")
    tipo = "ano (contrato emergencial)" if a.prazo_total_anos == 1 else "anos"
    txt = (f"{contrato_id} {c.cliente} · vencimentos e prorrogações. Fonte: {fonte('ctr', 'cont')}.\n"
           f"Prazo total: {int(a.prazo_total_anos)} {tipo}, de {_dbr(cl.iloc[0].inicio_ciclo)} a {_dbr(a.fim_contrato)}. "
           f"Ciclo atual: {int(a.ciclo)}º ano, vence em {_dbr(a.vencimento)} ({d} dias).\n"
           f"Situação do aceite: {a.status}."
           + (f" Pedido em {_dbr(a.data_solicitacao_aceite)}, resposta até {_dbr(a.prazo_resposta)}." if a.data_solicitacao_aceite else "")
           + (f" Resposta do cliente: {a.resposta_cliente}" + (f" em {_dbr(a.data_resposta)}" if a.data_resposta else "") + "." if a.resposta_cliente else "")
           + (f" Reajuste proposto: {_pp(a.reajuste_proposto_pct)}." if pd.notna(a.reajuste_proposto_pct) else "")
           + (f" Motivo de risco: {a.motivo_risco}." if a.motivo_risco else "")
           + (f"\nObservação: {a.observacao}" if a.observacao else "") + "\n"
           f"\nSaúde do contrato em {h['mes']}: SLA {_pp(h['sla'])} (meta {h['meta']:.0f}%), glosa {brl(h['glosa'])}, "
           f"lucro real {_pp(h['lucro'])} (meta {_pp(h['meta_lucro'])}).\n")
    if d <= 120:
        txt += ("O que o Comercial precisa resolver antes de pedir a prorrogação:\n- " + "\n- ".join(pend) + "\n") if pend \
            else "Sem pendência que bloqueie o pedido de aceite.\n"
    else:
        txt += "Fora da janela de 120 dias: nada a decidir agora.\n"
    t = pd.DataFrame({"ciclo": cl.ciclo, "início": cl.inicio_ciclo.map(_dbr), "vencimento": cl.vencimento.map(_dbr),
                      "situação": cl.status, "pedido em": cl.data_solicitacao_aceite.map(_dbr),
                      "resposta": cl.data_resposta.map(_dbr), "reajuste": cl.reajuste_proposto_pct.map(lambda v: _pp(v) if pd.notna(v) else "—")})
    return txt + "\nHistórico de ciclos:\n" + t.to_string(index=False)


@servidor.tool()
def chamados_contrato(contrato_id: str, mes: str = "") -> str:
    """Operação: chamados de um contrato no mês por tipo, quantos ficaram fora do prazo e a série do
    percentual no prazo. É o detalhe que explica o SLA e a glosa da cláusula 6."""
    with conectar() as con:
        c = _cad(con, contrato_id)
        if c is None:
            return f"Contrato {contrato_id} não encontrado."
        _, rec, _ = periodos(con, 3, "")
        mes = mes or rec[-1]
        d = pd.read_sql("SELECT * FROM fato_chamados WHERE contrato_id = ? AND mes = ? ORDER BY chamados DESC",
                        con, params=[contrato_id, mes])
        if d.empty:
            return f"{contrato_id}: sem chamados em {mes}."
        serie = pd.read_sql("SELECT mes, SUM(chamados) t, SUM(no_prazo) o FROM fato_chamados "
                            "WHERE contrato_id = ? GROUP BY mes ORDER BY mes", con, params=[contrato_id])
        tot, ok = int(d["chamados"].sum()), int(d["no_prazo"].sum())
        return (f"{contrato_id} {c.cliente} · chamados em {mes}. Fonte: {fonte("ope")}.\n"
                f"Total {tot}, no prazo {ok} ({ok / tot * 100:.1f}%). Meta do contrato: {c.meta_sla_pct}%.\n"
                f"Prazos: alta 4h, média 24h, baixa 72h.\n"
                + "\n".join(f"{r.tipo}: {r.chamados} chamados, {r.chamados - r.no_prazo} fora do prazo "
                            f"({r.no_prazo / r.chamados * 100:.1f}% no prazo)" for r in d.itertuples())
                + "\n\nPercentual no prazo mês a mês: "
                + " · ".join(f"{r.mes}: {r.o / r.t * 100:.1f}%" for r in serie.itertuples()))


@servidor.tool()
def inventario_contrato(contrato_id: str = "") -> str:
    """Suprimentos: contagem mensal do almoxarifado, saldo do sistema contra o contado e a
    divergência, com a tolerância de 2% do procedimento de inventário."""
    with conectar() as con:
        _, rec, _ = periodos(con, 3, "")
        if contrato_id:
            c = _cad(con, contrato_id)
            if c is None:
                return f"Contrato {contrato_id} não encontrado."
            d = pd.read_sql("SELECT * FROM fato_inventario WHERE contrato_id = ? ORDER BY mes, categoria",
                            con, params=[contrato_id])
            if d.empty:
                return f"{contrato_id} {c.cliente}: não tem almoxarifado no local, então não há inventário."
            return (f"{contrato_id} {c.cliente} · inventário mensal. Tolerância: 2%. Fonte: {fonte("sup")}.\n"
                    + "\n".join(f"{r.mes} {r.categoria}: sistema {brl(r.saldo_sistema)}, contado {brl(r.saldo_contado)}, "
                                f"{r.divergencia_pct:+.2f}% ({r.situacao})" for r in d.itertuples()))
        d = pd.read_sql("SELECT i.contrato_id, c.cliente, SUM(i.saldo_sistema) s, SUM(i.saldo_contado) t "
                        "FROM fato_inventario i JOIN dim_contrato c USING (contrato_id) "
                        "WHERE i.mes = ? GROUP BY 1, 2", con, params=[rec[-1]])
        d["dif"] = d["t"] - d["s"]
        d["pct"] = d["dif"] / d["s"] * 100
        fora = d[d["pct"].abs() > 2].reindex(d["dif"].abs().sort_values(ascending=False).index).dropna().head(10)
        return (f"Inventário em {rec[-1]}. Tolerância do procedimento: 2% do valor contado.\n"
                f"Contratos fora da tolerância: {len(fora)}.\n"
                + "\n".join(f"{r.contrato_id} {r.cliente}: {brl(r.dif)} ({r.pct:+.2f}%)" for r in fora.itertuples()))


@servidor.tool()
def contas_a_receber(contrato_id: str = "") -> str:
    """Controladoria: títulos emitidos por contrato, com vencimento, situação e dias de atraso.
    Sem contrato_id, lista os títulos em aberto e atrasados da carteira."""
    with conectar() as con:
        if contrato_id:
            c = _cad(con, contrato_id)
            if c is None:
                return f"Contrato {contrato_id} não encontrado."
            d = pd.read_sql("SELECT * FROM fato_receber WHERE contrato_id = ? ORDER BY mes_competencia",
                            con, params=[contrato_id])
            atr = d[d["dias_atraso"] > 0]
            return (f"{contrato_id} {c.cliente} · títulos.\n"
                    f"Com atraso: {len(atr)} de {len(d)}. Atraso médio: {atr['dias_atraso'].mean():.0f} dias.\n"
                    + "\n".join(f"{r.mes_competencia} {r.nf_servico}: {brl(r.valor)}, vence {r.vencimento}, "
                                f"{r.situacao}{f', {r.dias_atraso} dias de atraso' if r.dias_atraso else ''}"
                                for r in d.itertuples()))
        d = pd.read_sql("SELECT r.*, c.cliente FROM fato_receber r JOIN dim_contrato c USING (contrato_id) "
                        "WHERE r.situacao <> 'Recebido' ORDER BY r.dias_atraso DESC", con)
        return (f"Contas a receber da carteira. Fonte: {fonte("cont")}.\n"
                f"Títulos em aberto ou atrasados: {len(d)}, somando {brl(d['valor'].sum())}.\n"
                f"Acima de 30 dias de atraso vai para o Comercial e para o gestor.\n"
                + "\n".join(f"{r.contrato_id} {r.cliente} {r.mes_competencia}: {brl(r.valor)}, "
                            f"{r.situacao}, {r.dias_atraso} dias" for r in d.head(12).itertuples()))
