"""
exportar.py — gera os dados do laboratório no navegador (lab/base.json e lab/docs.json)
a partir da base gerencial e do índice do RAG.

Uso (depois de montar_base.py e rag.py indexar):  python lab/exportar.py
"""
import json
import sqlite3
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
LAB = RAIZ / "lab"


def main():
    con = sqlite3.connect(RAIZ / "base.db")
    q = lambda sql: pd.read_sql(sql, con)
    meta = q("SELECT * FROM meta").iloc[0]
    meses = sorted(q("SELECT DISTINCT mes FROM fato_custos")["mes"])
    ct = q("SELECT contrato_id, cliente, segmento, cidade, uf, gestor, headcount_previsto, meta_sla_pct, "
           "indice_reajuste, faturamento_contratado, regra_glosa, fator_encargos, adicional_cobertura_pct, meta_lucro_pct, mes_reajuste, "
           "politica_vr, vr_dia_base, coparticipacao_vr_pct, transporte, conducoes_por_trajeto, portaria_12x36, almoxarifado_local, va_mensal, iss_pct "
           "FROM dim_contrato ORDER BY contrato_id")
    fo = q("SELECT fornecedor_id, razao_social FROM dim_fornecedor ORDER BY fornecedor_id")
    pr = q("SELECT produto_id, descricao, categoria FROM dim_produto ORDER BY produto_id")
    cats = sorted(pr["categoria"].unique())
    ic = {c: i for i, c in enumerate(ct["contrato_id"])}
    im = {m: i for i, m in enumerate(meses)}
    ip = {p: i for i, p in enumerate(pr["produto_id"])}
    iff = {f: i for i, f in enumerate(fo["fornecedor_id"])}
    icat = {c: i for i, c in enumerate(cats)}

    cu = q("""SELECT contrato_id, mes, produto_id, fornecedor_id, SUM(quantidade) q, SUM(valor_total) v,
                     SUM(sem_solicitacao) s, SUM(fora_homologado) h, SUM(MAX(acima_tabela, 0)) a
              FROM fato_custos GROUP BY 1, 2, 3, 4""")
    custos = [[ic[r.contrato_id], im[r.mes], ip[r.produto_id], iff[r.fornecedor_id], int(r.q), round(r.v, 2),
               int(r.s), int(r.h), round(r.a, 2)] for r in cu.itertuples()]
    qd = q("SELECT contrato_id, mes, SUM(ativos) a, SUM(admitidos) ad, SUM(desligados) d FROM fato_quadro GROUP BY 1, 2")
    quadro = [[ic[r.contrato_id], im[r.mes], int(r.a), int(r.ad), int(r.d)] for r in qd.itertuples() if r.mes in im]
    orc = q("SELECT contrato_id, mes, categoria, valor_previsto FROM fato_orcamento")
    orcamento = [[ic[r.contrato_id], im[r.mes], icat[r.categoria], round(r.valor_previsto, 2)] for r in orc.itertuples()]
    ind = q("SELECT * FROM fato_indicadores")
    indicadores = [[ic[r.contrato_id], im[r.mes], int(r.chamados_abertos), r.pct_no_prazo, r.satisfacao_cliente]
                   for r in ind.itertuples()]
    oc = q("SELECT * FROM fato_ocorrencias")
    ocorr = [[ic[r.contrato_id], im[r.mes], int(r.faltas), int(r.atestados), int(r.atrasos)] for r in oc.itertuples()]

    fi = q("SELECT * FROM fato_financeiro")
    # [contrato, mês, faturamento contratado, reajuste, glosa, faturamento real, postos, custo mão de obra,
    #  cobertura de faltas (dentro da mão de obra), custo materiais, lucro real, meta de lucro,
    #  salários e encargos, VR, transporte, impostos, lucro do contrato, despesas da sede, VA,
    #  materiais: limpeza, uniformes, EPIs, ferramentas e utensílios, outros,
    #  horas extras, rescisões (ambas dentro da mão de obra)]
    financeiro = [[ic[r.contrato_id], im[r.mes], round(r.faturamento_contratado, 2), round(r.reajuste, 2), round(r.glosa, 2),
                   round(r.faturamento_real, 2), int(r.postos_ativos), round(r.custo_mao_de_obra, 2), round(r.cobertura_faltas, 2),
                   round(r.custo_materiais, 2), round(r.lucro_real, 2), round(r.meta_lucro, 2),
                   round(r.salarios_encargos, 2), round(r.custo_vr, 2), round(r.custo_transporte, 2), round(r.impostos, 2),
                   round(r.lucro_contrato, 2), round(r.despesas_sede, 2), round(r.custo_va, 2),
                   r.mat_limpeza, r.mat_uniformes, r.mat_epis, r.mat_ferramentas, r.mat_outros,
                   round(r.horas_extras, 2), round(r.provisao_rescisao, 2)] for r in fi.itertuples() if r.mes in im]
    # ---- áreas novas
    pt = q("SELECT * FROM fato_ponto")
    ponto = [[ic[r.contrato_id], im[r.mes], int(r.colaboradores), int(r.faltas), int(r.atestados), int(r.atrasos),
              int(r.horas_extras), round(r.valor_horas_extras, 2), round(r.ausencias_por_posto, 3)]
             for r in pt.itertuples() if r.mes in im]
    mv = q("SELECT * FROM fato_movimentacao")
    movim = [[ic[r.contrato_id], im[r.mes], int(r.quadro_inicial), int(r.admitidos), int(r.desligados),
              int(r.quadro_final), round(r.turnover_pct, 2), int(r.rescisoes), round(r.custo_rescisao, 2)]
             for r in mv.itertuples() if r.mes in im]
    hcq = q("SELECT * FROM fato_headcount")
    ult4 = meses[-4:]
    headc = [[ic[r.contrato_id], r.cargo, im[r.mes], int(r.previsto), int(r.ativos), int(r.vagas_abertas)]
             for r in hcq.itertuples() if r.mes in ult4]
    pd_rh = q("SELECT * FROM dim_pendencias_rh")
    pend = [[ic[r.contrato_id], int(r.ferias_vencidas), int(r.aso_vencido), int(r.treinamento_vencido),
             int(r.vagas_abertas)] for r in pd_rh.itertuples() if r.contrato_id in ic]
    chq = q("SELECT * FROM fato_chamados")
    tipos_ch = sorted(chq["tipo"].unique())
    it = {t: i for i, t in enumerate(tipos_ch)}
    chamados = [[ic[r.contrato_id], im[r.mes], it[r.tipo], int(r.chamados), int(r.no_prazo)]
                for r in chq.itertuples() if r.mes in im]
    iv = q("SELECT * FROM fato_inventario")
    invent = [[ic[r.contrato_id], im[r.mes], r.categoria, round(r.saldo_sistema, 2), round(r.saldo_contado, 2),
               round(r.divergencia_pct, 2)] for r in iv.itertuples() if r.mes in im]
    rc = q("SELECT * FROM fato_receber")
    sits = sorted(rc["situacao"].unique())
    isit = {t: i for i, t in enumerate(sits)}
    receber = [[ic[r.contrato_id], im[r.mes_competencia], round(r.valor, 2), int(r.dias_atraso), isit[r.situacao]]
               for r in rc.itertuples() if r.mes_competencia in im]
    ad = q("SELECT * FROM dim_aditivo")
    aditivos = [[ic[r.contrato_id], r.numero, r.data, r.tipo, round(r.impacto_faturamento_pct, 2),
                 round(r.impacto_faturamento, 2)] for r in ad.itertuples() if r.contrato_id in ic]

    cr = q("SELECT * FROM fato_ciclo_renovacao").fillna("")
    ciclos = [[ic[r.contrato_id], int(r.ciclo), r.inicio_ciclo, r.vencimento, int(r.prazo_total_anos), r.fim_contrato,
               r.status, r.data_solicitacao_aceite, r.prazo_resposta, r.resposta_cliente, r.data_resposta,
               r.reajuste_proposto_pct, r.motivo_risco, r.observacao] for r in cr.itertuples() if r.contrato_id in ic]

    bn = q("SELECT * FROM dim_beneficio")
    beneficios = [[ic[r.contrato_id], r.cargo, r.vr_dia, int(r.dias_mes), r.vr_empresa_mes, r.vt_dia, r.desconto_6pct_mes,
                   r.transporte_empresa_mes, r.beneficios_empresa_mes, r.va_empresa_mes] for r in bn.itertuples()]
    sl = q("SELECT contrato_id, cargo, salario_posto FROM dim_salario")
    salarios = [[ic[r.contrato_id], r.cargo, r.salario_posto] for r in sl.itertuples()]
    qc = q("SELECT contrato_id, mes, cargo, ativos FROM fato_quadro")
    quadro_cargo = [[ic[r.contrato_id], im[r.mes], r.cargo, int(r.ativos)] for r in qc.itertuples() if r.mes in im and r.mes >= meses[-4]]
    es = q("SELECT * FROM fato_estoque")
    # totais por contrato, mês e categoria (todos os meses) e itens só dos últimos 4 meses, para o arquivo não crescer demais
    est_tot = [[ic[r.contrato_id], im[r.mes], r.categoria, round(r.v, 2)] for r in
               es.groupby(["contrato_id", "mes", "categoria"], as_index=False).agg(v=("valor_total", "sum")).itertuples()]
    sit = {"Em estoque": 0, "Reserva técnica": 1, "Parado": 2}
    est_itens = [[ic[r.contrato_id], im[r.mes], r.item_id, int(r.quantidade), r.valor_unitario, sit[r.situacao], r.data_entrada or ""]
                 for r in es[es["mes"] >= meses[-4]].itertuples()]
    # nome e categoria de cada item de estoque (produtos e equipamentos)
    est_cad = {r.item_id: [r.descricao, r.categoria] for r in es.drop_duplicates("item_id").itertuples()}
    base = {
        "aviso": "Dados 100% fictícios, gerados por gerador/gerar_dados.py (semente 42).",
        "meta": {"corte": meta["data_corte"], "incompleto": meta["mes_incompleto"], "meses": meses},
        "categorias": cats,
        "contratos": ct.values.tolist(),
        "fornecedores": fo.values.tolist(),
        "produtos": pr.assign(categoria=pr["categoria"].map(icat)).values.tolist(),
        "custos": custos, "quadro": quadro, "orcamento": orcamento,
        "indicadores": indicadores, "ocorrencias": ocorr, "financeiro": financeiro,
        "beneficios": beneficios, "salarios": salarios, "quadro_cargo": quadro_cargo, "estoque_total": est_tot, "estoque_itens": est_itens, "estoque_cadastro": est_cad,
        "anexo": [[ic[r.contrato_id], ip[r.produto_id], int(r.qtd_mensal_prevista)] for r in q("SELECT * FROM dim_anexo").itertuples()],
        # áreas (v2): RH, operação, inventário, recebimento e aditivos
        "tipos_chamado": tipos_ch, "situacoes_receber": sits,
        "ponto": ponto, "movimentacao": movim, "headcount": headc, "pendencias_rh": pend,
        "chamados": chamados, "inventario": invent, "receber": receber, "aditivos": aditivos, "ciclos": ciclos,
    }
    (LAB / "base.json").write_text(json.dumps(base, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    pedacos = json.loads((RAIZ / "indice" / "pedacos.json").read_text(encoding="utf-8"))
    docs = [{"f": p["fonte"], "s": p["secao"], "c": p["contrato_id"], "t": p["texto"]} for p in pedacos]
    (LAB / "docs.json").write_text(json.dumps(docs, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    for arq in ["base.json", "docs.json"]:
        print(f"{arq}: {(LAB / arq).stat().st_size / 1024:,.0f} KB")


if __name__ == "__main__":
    main()
