"""
area_rh.py — dados do Departamento Pessoal e RH da Nimbus Facilities (fictícios).

Tudo aqui é derivado do núcleo (contratos, colaboradores, ocorrências, salários e
benefícios), para o RH fechar com a operação e com a conta do contrato:
as faltas da ficha de presença são as mesmas de ocorrencias.csv, o headcount é o
mesmo de postos_ativos e a folha é a mesma linha de mão de obra do financeiro.
"""
from datetime import date, timedelta

import numpy as np
import pandas as pd

MOTIVOS = {
    "Pedido de demissão": ["Proposta em outra empresa", "Mudança de cidade", "Motivo pessoal", "Distância do posto"],
    "Sem justa causa": ["Desempenho abaixo do esperado", "Reestruturação do posto", "Redução de escopo do contrato",
                        "Fim de contrato de experiência"],
    "Justa causa": ["Abandono de emprego", "Faltas reiteradas", "Descumprimento de norma interna"],
}
TREINAMENTOS = [  # (nome, carga horária, validade em meses, cargos; None = todos)
    ("Integração de novos colaboradores", 4, 0, None),
    ("NR-06 — Equipamento de proteção individual", 4, 12, None),
    ("Boas práticas de limpeza e produtos químicos", 8, 24, ["Auxiliar de Limpeza", "Copeira"]),
    ("NR-35 — Trabalho em altura", 8, 24, ["Técnico de Manutenção", "Jardineiro"]),
    ("NR-10 — Segurança em instalações elétricas", 40, 24, ["Técnico de Manutenção"]),
    ("Brigada de incêndio", 16, 12, ["Controlador de Acesso", "Encarregado"]),
    ("Atendimento ao cliente", 8, 0, ["Recepcionista", "Supervisor", "Encarregado"]),
]
EPI_POR_CARGO = {
    "Auxiliar de Limpeza": [("P029", 2), ("P032", 2), ("P028", 1)],
    "Copeira": [("P029", 2), ("P027", 1)],
    "Jardineiro": [("P029", 1), ("P030", 1), ("P028", 1), ("P031", 1)],
    "Técnico de Manutenção": [("P029", 1), ("P030", 1), ("P028", 1), ("P031", 1)],
    "Controlador de Acesso": [("P024", 3), ("P025", 2), ("P028", 1)],
    "Recepcionista": [("P024", 2), ("P026", 1)],
    "Encarregado": [("P024", 3), ("P025", 2), ("P028", 1)],
    "Supervisor": [("P024", 3), ("P025", 2)],
}
UNIFORME = {"P024": 3, "P025": 2, "P026": 1, "P027": 1}  # itens de uniforme: troca anual
FEMININOS = {"Ana", "Maria", "Francisca", "Juliana", "Patrícia", "Aline", "Fernanda", "Camila", "Adriana",
             "Bruna", "Gisele", "Isabela", "Jéssica", "Larissa", "Márcia", "Natália", "Priscila", "Renata",
             "Tatiane", "Vanessa", "Daniela", "Cristiane", "Simone", "Luciana", "Rosângela", "Sandra", "Vera"}


def _rng():
    return np.random.default_rng(142)


# ------------------------------------------------------------ cadastro
def colaboradores(func, contratos, salarios, beneficios, meses, corte):
    """Cadastro completo: matrícula, nascimento, sexo, escala, centro de custo e salário."""
    r = _rng()
    dias = beneficios.set_index(["contrato_id", "cargo"])["dias_mes"].to_dict()
    sal = salarios.set_index(["contrato_id", "cargo"])["salario_posto"].to_dict()
    base = salarios.set_index(["contrato_id", "cargo"])["salario_base"].to_dict()
    df = func.copy()
    for col in ("admissao", "desligamento"):   # datas sempre como texto ISO
        df[col] = df[col].map(lambda v: "" if pd.isna(v) else str(v))
    df["desligamento"] = df["desligamento"].replace("", np.nan)
    df["matricula"] = [f"{i + 1:06d}" for i in range(len(df))]
    adm = pd.to_datetime(df["admissao"])
    idade = r.integers(19, 61, len(df))
    df["data_nascimento"] = [(a - pd.DateOffset(years=int(i)) - pd.Timedelta(days=int(d))).date().isoformat()
                             for a, i, d in zip(adm, idade, r.integers(0, 365, len(df)))]
    df["sexo"] = ["F" if n.split()[0] in FEMININOS else "M" for n in df["nome"]]
    d = [int(dias.get((c, g), 22)) for c, g in zip(df["contrato_id"], df["cargo"])]
    df["escala"] = ["12x36" if x == 15 else "5x2" for x in d]
    df["dias_mes"] = d
    df["centro_custo"] = "CC-" + df["contrato_id"]
    df["salario_base"] = [base.get((c, g), 0) for c, g in zip(df["contrato_id"], df["cargo"])]
    df["salario_posto"] = [sal.get((c, g), 0) for c, g in zip(df["contrato_id"], df["cargo"])]
    cols = ["funcionario_id", "matricula", "nome", "data_nascimento", "sexo", "cargo", "contrato_id",
            "centro_custo", "escala", "dias_mes", "admissao", "desligamento", "situacao",
            "salario_base", "salario_posto"]
    return df[cols]


# ------------------------------------------------------------ ficha de presença
def ponto(colab, ocorr, meses, corte):
    """Ficha de presença de cada colaborador por mês, com faltas, atestados, atrasos e horas extras.
    As faltas são exatamente as de ocorrencias.csv; as horas extras sobem onde há mais ausência."""
    r = _rng()
    oc = ocorr.assign(mes=ocorr["data"].str[:7])
    cont = oc.groupby(["funcionario_id", "mes", "tipo"]).size().unstack(fill_value=0)
    for t in ("Falta", "Atestado médico", "Atraso"):
        if t not in cont:
            cont[t] = 0
    adm = pd.to_datetime(colab["admissao"])
    des = pd.to_datetime(colab["desligamento"])
    # pressão de ausência do contrato no mês: puxa as horas extras de cobertura
    aus_ct = oc[oc["tipo"] != "Atraso"].groupby(["contrato_id", "mes"]).size()
    at_ct = colab.groupby("contrato_id").size()
    linhas = []
    for p in meses:
        m = str(p)
        fim = pd.Timestamp(min(p.end_time.date(), corte))
        ini = pd.Timestamp(p.start_time.date())
        vivo = (adm <= fim) & (des.isna() | (des >= ini))
        sub = colab[vivo]
        if sub.empty:
            continue
        pres = (aus_ct.reindex([(c, m) for c in sub["contrato_id"]]).fillna(0).to_numpy()
                / at_ct.reindex(sub["contrato_id"]).to_numpy())
        idx = pd.MultiIndex.from_arrays([sub["funcionario_id"], [m] * len(sub)])
        f = cont["Falta"].reindex(idx, fill_value=0).to_numpy()
        a = cont["Atestado médico"].reindex(idx, fill_value=0).to_numpy()
        t = cont["Atraso"].reindex(idx, fill_value=0).to_numpy()
        dias_prev = sub["dias_mes"].to_numpy()
        # mês incompleto de entrada ou saída
        d_adm, d_des = adm[vivo].to_numpy(), des[vivo].to_numpy()
        frac = np.ones(len(sub))
        ent = (d_adm > ini.to_datetime64())
        frac[ent] = np.maximum(1 - (pd.to_datetime(d_adm[ent]).day - 1) / p.days_in_month, 0.1)
        sai = ~pd.isna(d_des) & (d_des <= fim.to_datetime64())
        frac[sai] = np.minimum(frac[sai], np.maximum(pd.to_datetime(d_des[sai]).day / p.days_in_month, 0.1))
        if m == "2026-11":
            frac = frac * corte.day / p.days_in_month
        prev = np.maximum(np.round(dias_prev * frac).astype(int), 1)
        f = np.minimum(f, prev)
        a = np.minimum(a, prev - f)
        hmes = np.where(dias_prev == 15, 180, 176) * frac
        lam = np.clip(0.012 + 0.05 * np.clip(pres - 0.2, 0, None), 0, 0.09) * hmes
        he = r.poisson(np.maximum(lam, 0.05))
        vh = sub["salario_posto"].to_numpy() / 220
        linhas.append(pd.DataFrame(dict(
            funcionario_id=sub["funcionario_id"].to_numpy(), contrato_id=sub["contrato_id"].to_numpy(),
            cargo=sub["cargo"].to_numpy(), mes=m, escala=sub["escala"].to_numpy(),
            dias_previstos=prev, faltas=f, atestados=a, atrasos=t,
            dias_trabalhados=prev - f - a, horas_extras=he,
            valor_horas_extras=np.round(he * vh * 1.5, 2))))
    return pd.concat(linhas, ignore_index=True)


# ------------------------------------------------------------ movimentação
def movimentacao(colab, contratos, postos_previstos, meses, corte):
    """Admissões, desligamentos (com tipo e motivo), rescisões com verbas e turnover mensal."""
    r = _rng()
    adm = pd.to_datetime(colab["admissao"])
    des = pd.to_datetime(colab["desligamento"])
    primeiro = adm.groupby(colab["contrato_id"]).transform("min")

    adms = colab.assign(data=colab["admissao"]).loc[adm >= pd.Timestamp("2025-12-01"),
                                                    ["funcionario_id", "nome", "contrato_id", "cargo", "data"]]
    adms["tipo"] = np.where(adms["contrato_id"].eq("C001") & adms["data"].str.startswith("2026-09"),
                            "Ampliação de posto", "Reposição")
    adms["kit_entregue"] = "Sim"

    saiu = colab[des.notna()].copy()
    saiu["data_desligamento"] = saiu["desligamento"]
    meses_casa = ((pd.to_datetime(saiu["desligamento"]) - pd.to_datetime(saiu["admissao"])).dt.days / 30.44)
    saiu["tempo_casa_meses"] = meses_casa.round(1)
    tipo = r.choice(["Pedido de demissão", "Sem justa causa", "Justa causa"], size=len(saiu), p=[.38, .54, .08])
    tipo = np.where(meses_casa.to_numpy() < 3.2, "Sem justa causa", tipo)
    # HISTÓRIA: o Atlântico (C005) devolve dois andares em ago/26 — corte em lote
    lote = (saiu["contrato_id"] == "C005") & (saiu["desligamento"] == "2026-08-01")
    tipo = np.where(lote, "Sem justa causa", tipo)
    saiu["tipo"] = tipo
    saiu["motivo"] = [("Redução de escopo do contrato" if l else
                       ("Fim de contrato de experiência" if mc < 3.2 else str(r.choice(MOTIVOS[t]))))
                      for t, mc, l in zip(tipo, meses_casa.to_numpy(), lote.to_numpy())]
    saiu["aviso_previo"] = np.where(tipo == "Justa causa", "Não se aplica",
                                    np.where(r.random(len(saiu)) < .45, "Trabalhado", "Indenizado"))
    desl = saiu[["funcionario_id", "nome", "contrato_id", "cargo", "admissao", "data_desligamento",
                 "tempo_casa_meses", "tipo", "motivo", "aviso_previo"]]

    # rescisões: verbas sobre o salário do posto
    s = saiu["salario_posto"].to_numpy()
    dia_s = pd.to_datetime(saiu["desligamento"]).dt.day.to_numpy()
    mc = meses_casa.to_numpy()
    sem_jc = tipo != "Justa causa"
    saldo = np.round(s * dia_s / 30, 2)
    aviso = np.round(np.where((tipo == "Sem justa causa") & (saiu["aviso_previo"] == "Indenizado"), s, 0), 2)
    vencidas = np.round(np.where((mc >= 12) & (r.random(len(saiu)) < .35), s, 0), 2)
    props = np.round(np.where(sem_jc, s * np.clip(mc % 12, 0, 12) / 12, 0), 2)
    terco = np.round((vencidas + props) / 3, 2)
    # 13º proporcional: avos do ano civil, limitado pelo tempo de casa
    avos13 = np.minimum(pd.to_datetime(saiu["desligamento"]).dt.month.to_numpy(), np.ceil(mc))
    decimo = np.round(np.where(sem_jc, s * avos13 / 12, 0), 2)
    multa = np.round(np.where(tipo == "Sem justa causa", 0.4 * 0.08 * s * np.minimum(mc, 60), 0), 2)
    desc = np.round(np.where(tipo == "Pedido de demissão", -s * r.uniform(.0, .5, len(saiu)) * 0, 0)
                    + (saldo + decimo) * .11, 2)
    total = np.round(saldo + aviso + vencidas + props + terco + decimo + multa - desc, 2)
    resc = pd.DataFrame(dict(funcionario_id=saiu["funcionario_id"].to_numpy(),
                             contrato_id=saiu["contrato_id"].to_numpy(), cargo=saiu["cargo"].to_numpy(),
                             data=saiu["desligamento"].to_numpy(), tipo=tipo,
                             saldo_salario=saldo, aviso_previo_indenizado=aviso, ferias_vencidas=vencidas,
                             ferias_proporcionais=props, um_terco_ferias=terco, decimo_terceiro=decimo,
                             multa_fgts=multa, descontos=desc, total_rescisao=total))
    resc = resc[resc["data"] >= "2025-12-01"].reset_index(drop=True)

    # turnover mensal por contrato
    linhas = []
    for p in meses:
        m, ini = str(p), pd.Timestamp(p.start_time.date())
        fim = pd.Timestamp(min(p.end_time.date(), corte))
        ini_q = ((adm < ini) & (des.isna() | (des >= ini))).groupby(colab["contrato_id"]).sum()
        fim_q = ((adm <= fim) & (des.isna() | (des > fim))).groupby(colab["contrato_id"]).sum()
        ent = ((adm >= ini) & (adm <= fim)).groupby(colab["contrato_id"]).sum()
        sai_m = ((des >= ini) & (des <= fim)).groupby(colab["contrato_id"]).sum()
        for c in contratos["contrato_id"]:
            qi, qf = int(ini_q.get(c, 0)), int(fim_q.get(c, 0))
            e, x = int(ent.get(c, 0)), int(sai_m.get(c, 0))
            medio = max((qi + qf) / 2, 1)
            linhas.append(dict(contrato_id=c, mes=m, quadro_inicial=qi, admitidos=e, desligados=x,
                               quadro_final=qf, quadro_medio=round(medio, 1),
                               turnover_pct=round((e + x) / 2 / medio * 100, 2)))
    turn = pd.DataFrame(linhas)
    return adms.reset_index(drop=True), desl.reset_index(drop=True), resc, turn


def cobertura(colab, ocorr, contratos, salarios, meses):
    """Custo de cobrir as ausências (folguista/substituto), por contrato, cargo e mês.
    Uma ausência = um dia do salário do posto daquele cargo, mais o adicional de cobertura do contrato."""
    sp = salarios.set_index(["contrato_id", "cargo"])["salario_posto"]
    adic = contratos.set_index("contrato_id")["adicional_cobertura_pct"]
    cargo = colab.set_index("funcionario_id")["cargo"]
    oc = ocorr[ocorr["tipo"] != "Atraso"].assign(
        mes=ocorr.loc[ocorr["tipo"] != "Atraso", "data"].str[:7],
        cargo=ocorr.loc[ocorr["tipo"] != "Atraso", "funcionario_id"].map(cargo))
    g = oc.groupby(["contrato_id", "cargo", "mes"]).size().rename("ausencias").reset_index()
    chave = list(zip(g["contrato_id"], g["cargo"]))
    g["custo_cobertura"] = (sp.reindex(chave).to_numpy() / 22 * g["ausencias"]
                            * (1 + g["contrato_id"].map(adic).to_numpy() / 100)).round(2)
    return g


# ------------------------------------------------------------ headcount e folha
def headcount(quadro, contratos, postos_previstos, colab, meses, corte):
    """Previsto (cláusula 3) × ativo por contrato, cargo e mês, com vagas em aberto."""
    adm, des = pd.to_datetime(colab["admissao"]), pd.to_datetime(colab["desligamento"])
    sai = []
    for p in meses:
        ini = pd.Timestamp(p.start_time.date())
        fim = pd.Timestamp(min(p.end_time.date(), corte))
        g = pd.DataFrame({"contrato_id": colab["contrato_id"], "cargo": colab["cargo"],
                          "desligados": ((des >= ini) & (des <= fim))}).groupby(["contrato_id", "cargo"]).sum()
        g["mes"] = str(p)
        sai.append(g.reset_index())
    sai = pd.concat(sai)
    df = quadro.merge(sai, on=["contrato_id", "cargo", "mes"], how="left").fillna({"desligados": 0})
    df["previsto"] = [int(postos_previstos.get((c, g), 0)) for c, g in zip(df["contrato_id"], df["cargo"])]
    df["vagas_abertas"] = (df["previsto"] - df["ativos"]).clip(lower=0)
    df["desligados"] = df["desligados"].astype(int)
    return df[["contrato_id", "cargo", "mes", "previsto", "ativos", "admitidos", "desligados", "vagas_abertas"]]


def folha(quadro, contratos, salarios, beneficios, ponto_df, resc, cob, meses, corte):
    """Folha por contrato, cargo e mês: salários, encargos, benefícios, horas extras e rescisões.
    É a mesma mão de obra que entra na conta do contrato."""
    sp = salarios.set_index(["contrato_id", "cargo"])["salario_posto"]
    bi = beneficios.set_index(["contrato_id", "cargo"])
    fator = contratos.set_index("contrato_id")["fator_encargos"]
    q = quadro.copy()
    chave = list(zip(q["contrato_id"], q["cargo"]))
    q["salarios"] = [sp[k] for k in chave] * q["ativos"]
    q["encargos"] = (q["salarios"] * q["contrato_id"].map(fator) - q["salarios"]).round(2)
    q["vr"] = (bi.loc[chave, "vr_empresa_mes"].to_numpy() * q["ativos"]).round(2)
    q["va"] = (bi.loc[chave, "va_empresa_mes"].to_numpy() * q["ativos"]).round(2)
    q["transporte"] = (bi.loc[chave, "transporte_empresa_mes"].to_numpy() * q["ativos"]).round(2)
    he = ponto_df.groupby(["contrato_id", "cargo", "mes"])["valor_horas_extras"].sum()
    q["horas_extras"] = [round(float(he.get((c, g, m), 0)) * fator[c], 2)
                         for c, g, m in zip(q["contrato_id"], q["cargo"], q["mes"])]
    cb = cob.set_index(["contrato_id", "cargo", "mes"])["custo_cobertura"]
    q["cobertura_faltas"] = [round(float(cb.get((c, g, m), 0)), 2)
                             for c, g, m in zip(q["contrato_id"], q["cargo"], q["mes"])]
    rs = resc.assign(mes=resc["data"].str[:7]).groupby(["contrato_id", "cargo", "mes"])["total_rescisao"].sum()
    q["rescisoes_realizadas"] = [round(float(rs.get((c, g, m), 0)), 2)
                                 for c, g, m in zip(q["contrato_id"], q["cargo"], q["mes"])]
    tx = contratos.set_index("contrato_id")["taxa_provisao_rescisao_pct"]
    # novembro é mês incompleto: salários e benefícios entram proporcionais, como na conta do contrato
    ult = str(meses[-1])
    frac = q["mes"].map(lambda m: corte.day / meses[-1].days_in_month if m == ult else 1.0)
    for col in ("salarios", "encargos", "vr", "va", "transporte"):
        q[col] = (q[col] * frac).round(2)
    q["salarios"] = q["salarios"].round(2)
    q["provisao_rescisao"] = ((q["salarios"] + q["encargos"]) * q["contrato_id"].map(tx) / 100).round(2)
    q["total"] = (q["salarios"] + q["encargos"] + q["vr"] + q["va"] + q["transporte"]
                  + q["cobertura_faltas"] + q["horas_extras"] + q["provisao_rescisao"]).round(2)
    return q[["contrato_id", "cargo", "mes", "ativos", "salarios", "encargos", "vr", "va", "transporte",
              "cobertura_faltas", "horas_extras", "provisao_rescisao", "rescisoes_realizadas",
              "total"]].sort_values(["contrato_id", "mes", "cargo"])


# ------------------------------------------------------------ férias, saúde e treinamento
def ferias(colab, corte):
    r = _rng()
    linhas = []
    for t in colab.itertuples():
        a = date.fromisoformat(t.admissao)
        fim_v = None if pd.isna(t.desligamento) else date.fromisoformat(t.desligamento)
        p = a
        while True:
            fim_aq = date(p.year + 1, p.month, min(p.day, 28))
            if fim_aq > corte or (fim_v and fim_aq > fim_v):
                break
            limite = date(fim_aq.year + 1, fim_aq.month, min(fim_aq.day, 28))
            # ~9% das pessoas deixam passar do limite de 12 meses para gozar: férias vencidas
            atraso = int(r.integers(380, 460)) if r.random() < .09 else int(r.integers(20, 330))
            gozo = fim_aq + timedelta(days=atraso)
            dias = int(r.choice([30, 20, 15], p=[.7, .2, .1]))
            if gozo > limite:
                status, gi = "Vencida", ""
            elif gozo > corte:
                status, gi = "Programada", gozo.isoformat()
            else:
                status, gi = "Gozada", gozo.isoformat()
            linhas.append(dict(funcionario_id=t.funcionario_id, contrato_id=t.contrato_id, cargo=t.cargo,
                               periodo_aquisitivo_inicio=p.isoformat(), periodo_aquisitivo_fim=fim_aq.isoformat(),
                               limite_para_gozo=limite.isoformat(), gozo_inicio=gi, dias=dias, status=status))
            p = fim_aq
    return pd.DataFrame(linhas)


def asos(colab, corte):
    r = _rng()
    linhas = []
    for t in colab.itertuples():
        a = date.fromisoformat(t.admissao)
        linhas.append(dict(funcionario_id=t.funcionario_id, contrato_id=t.contrato_id, cargo=t.cargo,
                           tipo="Admissional", data=(a - timedelta(days=int(r.integers(1, 6)))).isoformat(),
                           vencimento=date(a.year + 1, a.month, min(a.day, 28)).isoformat(), resultado="Apto"))
        p = date(a.year + 1, a.month, min(a.day, 28))
        atrasa = r.random() < .05      # parte do quadro fica com o periódico atrasado
        while p <= corte:
            if not pd.isna(t.desligamento) and p > date.fromisoformat(t.desligamento):
                break
            if atrasa and (corte - p).days < 400:
                break                   # o exame seguinte não foi feito: ASO vence e fica pendente
            res = str(r.choice(["Apto", "Apto com restrição"], p=[.96, .04]))
            linhas.append(dict(funcionario_id=t.funcionario_id, contrato_id=t.contrato_id, cargo=t.cargo,
                               tipo="Periódico", data=p.isoformat(),
                               vencimento=date(p.year + 1, p.month, p.day).isoformat(), resultado=res))
            p = date(p.year + 1, p.month, p.day)
        if not pd.isna(t.desligamento):
            d = date.fromisoformat(t.desligamento)
            linhas.append(dict(funcionario_id=t.funcionario_id, contrato_id=t.contrato_id, cargo=t.cargo,
                               tipo="Demissional", data=d.isoformat(), vencimento="", resultado="Apto"))
    return pd.DataFrame(linhas)


def treinamentos(colab, corte):
    r = _rng()
    linhas = []
    for t in colab.itertuples():
        a = date.fromisoformat(t.admissao)
        for nome, carga, val, cargos in TREINAMENTOS:
            if cargos and t.cargo not in cargos:
                continue
            d = a + timedelta(days=int(r.integers(0, 25)))
            if d > corte:
                continue
            saida = None if pd.isna(t.desligamento) else date.fromisoformat(t.desligamento)
            datas = [d]
            if val:                      # reciclagem antes de vencer, com atraso em parte dos casos
                while True:
                    prox = datas[-1] + timedelta(days=int(val * 30.44) + int(r.integers(-40, 70)))
                    if prox > corte or (saida and prox > saida):
                        break
                    datas.append(prox)
            for dd in datas:
                venc = "" if not val else date(dd.year + val // 12, dd.month, min(dd.day, 28)).isoformat()
                linhas.append(dict(funcionario_id=t.funcionario_id, contrato_id=t.contrato_id, cargo=t.cargo,
                                   treinamento=nome, data=dd.isoformat(), carga_horaria=carga,
                                   validade_meses=val, vencimento=venc,
                                   situacao=("Sem validade" if not val else
                                             ("Vencido" if date.fromisoformat(venc) < corte else "Válido"))))
    df = pd.DataFrame(linhas).sort_values(["funcionario_id", "treinamento", "data"])
    # "vigente" marca o registro mais recente de cada pessoa em cada treinamento:
    # é nele que se olha para saber quem está com reciclagem vencida hoje
    ult = ~df.duplicated(["funcionario_id", "treinamento"], keep="last")
    df["vigente"] = np.where(ult, "Sim", "Não")
    return df.reset_index(drop=True)


def ficha_epi(colab, produtos, corte, desde="2025-12-01"):
    """Entrega de uniforme e EPI por colaborador: kit na admissão e reposições.
    O extrato guarda as entregas a partir de `desde` (a ficha completa fica no DP)."""
    r = _rng()
    corte_min = date.fromisoformat(desde)
    desc = produtos.set_index("produto_id")["descricao"].to_dict()
    linhas = []
    for t in colab.itertuples():
        a = date.fromisoformat(t.admissao)
        saida = None if pd.isna(t.desligamento) else date.fromisoformat(t.desligamento)
        for pid, qtd in EPI_POR_CARGO.get(t.cargo, []):
            entregas = [a]
            passo = 365 if pid in UNIFORME else int(r.choice([90, 120, 180]))
            d = a + timedelta(days=passo)
            while d <= corte and (saida is None or d <= saida):
                entregas.append(d)
                d = d + timedelta(days=passo)
            for e in entregas:
                if e > corte or e < corte_min:
                    continue
                ca = "" if pid in UNIFORME else f"CA {int(r.integers(10000, 48000))}"
                linhas.append(dict(funcionario_id=t.funcionario_id, contrato_id=t.contrato_id, cargo=t.cargo,
                                   produto_id=pid, descricao=desc.get(pid, ""), quantidade=qtd,
                                   data_entrega=e.isoformat(), ca=ca,
                                   validade=("" if pid in UNIFORME else
                                             (e + timedelta(days=365)).isoformat())))
    return pd.DataFrame(linhas)
