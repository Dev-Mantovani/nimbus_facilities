"""
gerar_dados.py — cria a empresa fictícia inteira: contratos, pessoas, compras,
orçamento, indicadores, documentos e o gabarito das histórias plantadas.

Uso:  python gerador/gerar_dados.py
Saída: dados/*.csv, documentos/**, avaliacao/gabarito.json

TODOS OS DADOS SÃO FICTÍCIOS. Nomes de empresas, clientes, fornecedores e pessoas
foram inventados; qualquer semelhança com organizações reais é coincidência.
A semente é fixa: quem rodar o script obtém exatamente os mesmos dados.
"""
import json
import sys
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import area_rh as rh  # noqa: E402
import area_empresa as emp  # noqa: E402
import organizar as org  # noqa: E402
import documentos_areas as docar  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
DADOS = RAIZ / "dados"
DOCS = RAIZ / "documentos"
SEMENTE = 42
EMPRESA = "Nimbus Facilities"          # empresa fictícia
N_CONTRATOS = 100
MESES = pd.period_range("2025-12", "2026-11", freq="M")
CORTE = date(2026, 11, 20)              # novembro é um mês incompleto, de propósito

rng = np.random.default_rng(SEMENTE)

# ---------------------------------------------------------------- cadastros
CARGOS = ["Auxiliar de Limpeza", "Controlador de Acesso", "Recepcionista",
          "Técnico de Manutenção", "Jardineiro", "Copeira", "Encarregado", "Supervisor"]

SEGMENTOS = {
    #                   prefixo do nome          mix de cargos (mesma ordem de CARGOS)       mult. químicos
    "Shopping":        ("Shopping",               [.52, .18, .06, .10, .04, .00, .08, .02], 1.25),
    "Hospital":        ("Hospital",               [.62, .06, .10, .07, .02, .06, .05, .02], 1.70),
    "Escola":          ("Colégio",                [.55, .15, .08, .06, .06, .04, .05, .01], 0.95),
    "Indústria":       ("Indústria",              [.45, .20, .05, .15, .06, .02, .06, .01], 1.10),
    "Corporativo":     ("Edifício Corporativo",   [.45, .15, .18, .08, .02, .06, .05, .01], 0.90),
    "Órgão Público":   ("Centro Administrativo",  [.50, .18, .14, .06, .04, .02, .05, .01], 0.95),
    "Condomínio":      ("Condomínio",             [.40, .35, .05, .06, .08, .00, .05, .01], 0.85),
    "Logística":       ("CD",                     [.48, .22, .04, .12, .03, .02, .08, .01], 1.00),
}
NOMES_CLIENTE = ["Aurora", "Vida", "Horizonte", "Pioneiro", "Atlântico", "Primavera", "Solar",
                 "Bela Vista", "Integração", "Nova Era", "Serra Azul", "Vale Verde", "Mirante",
                 "Ipê Dourado", "Cristal", "Boa Esperança", "Jequitibá", "Alvorada", "Estrela Guia",
                 "Rio Claro", "Monte Alto", "Lago Sereno", "Brisa", "Aroeira", "Oásis", "Cedro",
                 "Pedra Branca", "Âncora", "Farol", "Girassol", "Ventura", "Itaúna Park", "Laranjeiras",
                 "Portal", "Sabiá", "Topázio", "Equilíbrio", "Recanto", "Paineira", "Acácia"]
CIDADES = [("São Paulo", "SP", "Sudeste"), ("Campinas", "SP", "Sudeste"), ("Belo Horizonte", "MG", "Sudeste"),
           ("Contagem", "MG", "Sudeste"), ("Rio de Janeiro", "RJ", "Sudeste"), ("Niterói", "RJ", "Sudeste"),
           ("Curitiba", "PR", "Sul"), ("Porto Alegre", "RS", "Sul"), ("Florianópolis", "SC", "Sul"),
           ("Goiânia", "GO", "Centro-Oeste"), ("Brasília", "DF", "Centro-Oeste"),
           ("Salvador", "BA", "Nordeste"), ("Recife", "PE", "Nordeste"), ("Fortaleza", "CE", "Nordeste")]
GESTORES = ["Ana Ribeiro", "Bruno Tavares", "Carla Menezes", "Diego Prado", "Elisa Fontes",
            "Fábio Lacerda", "Gabriela Nunes", "Heitor Campos"]
PRIMEIROS = ["Ana", "Maria", "José", "João", "Antônio", "Francisca", "Carlos", "Paulo", "Lucas", "Juliana",
             "Marcos", "Patrícia", "Rafael", "Aline", "Fernanda", "Rodrigo", "Camila", "Luiz", "Adriana",
             "Bruna", "Diego", "Eduardo", "Gisele", "Hugo", "Isabela", "Jéssica", "Kléber", "Larissa",
             "Márcia", "Natália", "Otávio", "Priscila", "Renata", "Sérgio", "Tatiane", "Vanessa", "Wagner",
             "Daniela", "Cristiane", "Fábio", "Simone", "Roberto", "Luciana", "Edson", "Rosângela", "Gilberto",
             "Sandra", "Márcio", "Vera", "Leandro"]
SOBRENOMES = ["Silva", "Santos", "Oliveira", "Souza", "Lima", "Pereira", "Costa", "Rodrigues", "Almeida",
              "Nascimento", "Carvalho", "Araújo", "Ribeiro", "Gomes", "Martins", "Rocha", "Barbosa", "Melo",
              "Cardoso", "Teixeira", "Moreira", "Correia", "Freitas", "Mendes", "Batista", "Vieira", "Monteiro",
              "Moura", "Cavalcanti", "Dias", "Castro", "Campos", "Nunes", "Pinto", "Ramos", "Fonseca"]

FORNECEDORES = [
    ("F01", "Alfa Química Distribuidora"), ("F02", "Brilho Sul Descartáveis"), ("F03", "Uniforte Confecções"),
    ("F04", "ProteMax EPIs"), ("F05", "Ferragens Central Norte"), ("F06", "Verde Vale Insumos Agrícolas"),
    ("F07", "CopaBem Distribuidora"), ("F08", "LimpaTudo Atacado"), ("F09", "Química Delta"),
    ("F10", "Higiene Total Comércio"), ("F11", "Equipa Segurança do Trabalho"), ("F12", "Malharia Serrana"),
    ("F13", "Manutec Materiais Elétricos"), ("F14", "Hidro Forte Comercial"), ("F15", "Sanitas Hospitalar"),
]
# (código, descrição, categoria, unidade, preço base R$, fornecedor do contrato, alternativo,
#  consumo por pessoa/mês por cargo {cargo: qtd})
AL, CA, RE, TM, JA, CO, EN, SU = CARGOS
PRODUTOS = [
    ("P001", "Detergente neutro 5L", "Químicos", "GL", 18.90, "F01", "F09", {AL: .9, CO: .4}),
    ("P002", "Desinfetante 5L", "Químicos", "GL", 21.50, "F01", "F09", {AL: 1.1}),
    ("P003", "Álcool 70% 1L", "Químicos", "UN", 8.40, "F01", "F10", {AL: 1.5, RE: .3, CA: .2, CO: .5}),
    ("P004", "Limpa-vidros 5L", "Químicos", "GL", 24.00, "F09", "F01", {AL: .3}),
    ("P005", "Cera acrílica 5L", "Químicos", "GL", 42.00, "F09", "F01", {AL: .15}),
    ("P006", "Removedor de crostas 5L", "Químicos", "GL", 55.00, "F09", "F01", {AL: .08}),
    ("P007", "Sabonete líquido 5L", "Químicos", "GL", 26.50, "F01", "F10", {AL: .5}),
    ("P008", "Papel toalha interfolha (fardo)", "Descartáveis", "FD", 62.00, "F02", "F08", {AL: .8}),
    ("P009", "Papel higiênico rolão (fardo)", "Descartáveis", "FD", 78.00, "F02", "F08", {AL: .7}),
    ("P010", "Saco de lixo 100L (pct 100)", "Descartáveis", "PC", 39.90, "F08", "F02", {AL: .6}),
    ("P011", "Saco de lixo 60L (pct 100)", "Descartáveis", "PC", 27.90, "F08", "F02", {AL: .5}),
    ("P012", "Copo descartável 200ml (cx 2500)", "Descartáveis", "CX", 96.00, "F02", "F07", {CO: .6, RE: .1}),
    ("P013", "Luva de procedimento (cx 100)", "Descartáveis", "CX", 31.00, "F10", "F15", {AL: .35, CO: .2}),
    ("P014", "Pano multiuso (rolo)", "Utensílios", "RL", 34.00, "F08", "F10", {AL: .3, CO: .2}),
    ("P015", "Esponja dupla face (pct 10)", "Utensílios", "PC", 9.90, "F08", "F10", {AL: .4, CO: .6}),
    ("P016", "Fibra limpadora (pct 10)", "Utensílios", "PC", 22.00, "F08", "F10", {AL: .15}),
    ("P017", "Mop úmido refil", "Utensílios", "UN", 19.50, "F10", "F08", {AL: .2}),
    ("P018", "Rodo 60cm", "Utensílios", "UN", 24.90, "F10", "F08", {AL: .06}),
    ("P019", "Vassoura de nylon", "Utensílios", "UN", 16.90, "F10", "F08", {AL: .08, JA: .05}),
    ("P020", "Balde espremedor 30L", "Utensílios", "UN", 189.00, "F10", "F08", {AL: .01}),
    ("P021", "Café em pó 500g", "Copa", "PC", 17.80, "F07", "F02", {CO: 3.0}),
    ("P022", "Açúcar 5kg", "Copa", "PC", 23.50, "F07", "F02", {CO: .8}),
    ("P023", "Filtro de café (cx 30)", "Copa", "CX", 6.90, "F07", "F02", {CO: 1.5}),
    ("P024", "Camisa polo uniforme", "Uniformes", "UN", 38.00, "F03", "F12",
     {AL: .33, CA: .33, RE: .33, TM: .33, JA: .33, CO: .33, EN: .33, SU: .25}),
    ("P025", "Calça de brim", "Uniformes", "UN", 52.00, "F03", "F12", {AL: .17, TM: .25, JA: .25, CA: .17, EN: .17}),
    ("P026", "Blazer recepção", "Uniformes", "UN", 145.00, "F12", "F03", {RE: .08, SU: .08}),
    ("P027", "Avental de copa", "Uniformes", "UN", 24.00, "F12", "F03", {CO: .25}),
    ("P028", "Bota de segurança", "EPIs", "PR", 89.00, "F04", "F11", {AL: .08, TM: .12, JA: .12, EN: .08}),
    ("P029", "Luva nitrílica (par)", "EPIs", "PR", 7.80, "F04", "F11", {AL: 1.0, JA: .5}),
    ("P030", "Óculos de proteção", "EPIs", "UN", 12.50, "F04", "F11", {AL: .1, TM: .2, JA: .2}),
    ("P031", "Protetor auricular", "EPIs", "UN", 3.20, "F11", "F04", {TM: .5, JA: .5}),
    ("P032", "Máscara PFF2", "EPIs", "UN", 4.60, "F11", "F04", {AL: .8, TM: .4}),
    ("P033", "Lâmpada LED tubular", "Manutenção", "UN", 22.00, "F13", "F05", {TM: 2.5}),
    ("P034", "Fita isolante", "Manutenção", "UN", 6.50, "F13", "F05", {TM: 1.0}),
    ("P035", "Disjuntor 20A", "Manutenção", "UN", 28.00, "F13", "F05", {TM: .3}),
    ("P036", "Reparo de válvula de descarga", "Manutenção", "UN", 45.00, "F14", "F05", {TM: .4}),
    ("P037", "Torneira de pressão", "Manutenção", "UN", 58.00, "F14", "F05", {TM: .2}),
    ("P038", "Adubo NPK 25kg", "Jardinagem", "SC", 135.00, "F06", "F05", {JA: .25}),
    ("P039", "Fio de nylon roçadeira", "Jardinagem", "UN", 39.00, "F06", "F05", {JA: .4}),
    # fora do anexo de qualquer contrato: só aparece na história do Hospital Vida
    ("P040", "Desinfetante hospitalar de alto nível 5L", "Químicos", "GL", 189.00, "F15", "F15", {}),
]
CAT_GRUPO = {"Químicos": "Materiais de limpeza", "Descartáveis": "Materiais de limpeza",
             "Utensílios": "Materiais de limpeza", "Copa": "Copa", "Uniformes": "Uniformes",
             "EPIs": "EPIs", "Manutenção": "Manutenção", "Jardinagem": "Jardinagem"}
# grupos de materiais na conta do contrato (a categoria das compras continua a mesma)
GRUPO_CONTA = {"Químicos": "limpeza", "Descartáveis": "limpeza", "Utensílios": "ferramentas", "Uniformes": "uniformes",
               "EPIs": "epis", "Copa": "outros", "Manutenção": "outros", "Jardinagem": "outros"}
KIT_ADMISSAO = {"P024": 3, "P025": 2, "P028": 1}   # kit de uniforme/EPI para quem entra


def nome_pessoa():
    return f"{rng.choice(PRIMEIROS)} {rng.choice(SOBRENOMES)} {rng.choice(SOBRENOMES)}"


def brl_txt(v):
    return f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def dia_aleatorio(p: pd.Period, ate=None):
    fim = min(p.end_time.date(), ate) if ate else p.end_time.date()
    ini = p.start_time.date()
    return ini + timedelta(days=int(rng.integers(0, (fim - ini).days + 1)))


# ---------------------------------------------------------------- contratos
def gerar_contratos():
    nomes_seg = list(SEGMENTOS)
    linhas, usados = [], set()
    # a carteira imita a de uma empresa real: muitos contratos pequenos, poucos grandes e um contrato âncora
    fixos = [("Shopping", "Aurora", 130), ("Hospital", "Vida", 160), ("Indústria", "Pioneiro", 70),
             ("Escola", "Horizonte", 45), ("Corporativo", "Atlântico", 80),
             ("Órgão Público", "Planalto Central", 2850),   # âncora da carteira, perto de R$ 20 mi por mês
             ("Logística", "Porto Seco", 760), ("Hospital", "São Lucas", 690),        # perto de R$ 5 mi
             ("Corporativo", "Torre Norte", 390), ("Shopping", "Praça Maior", 305),
             ("Hospital", "Santa Clara", 310)]                                        # perto de R$ 2 mi
    for i in range(N_CONTRATOS):
        if i < len(fixos):
            seg, nome, hc = fixos[i]
        else:
            seg = rng.choice(nomes_seg, p=[.12, .10, .16, .14, .16, .12, .10, .10])
            nome = rng.choice(NOMES_CLIENTE)
            hc = int(np.clip(rng.lognormal(np.log(22), .80), 5, 115))
        cliente = f"{SEGMENTOS[seg][0]} {nome}"
        while cliente in usados:
            cliente = f"{SEGMENTOS[seg][0]} {nome} {rng.choice(['II', 'Norte', 'Sul', 'Leste', 'Oeste', 'Centro'])}"
        usados.add(cliente)
        cid, uf, reg = CIDADES[int(rng.integers(len(CIDADES)))]
        inicio = date(2023, 1, 1) + timedelta(days=int(rng.integers(0, 900)))
        servicos = ["Limpeza"] + [s for s, p in [("Portaria", .7), ("Manutenção", .6), ("Recepção", .6),
                                                   ("Jardinagem", .4), ("Copa", .4)] if rng.random() < p]
        linhas.append(dict(
            contrato_id=f"C{i + 1:03d}", cliente=cliente, segmento=seg, cidade=cid, uf=uf, regional=reg,
            gestor=rng.choice(GESTORES), inicio_vigencia=inicio.isoformat(),
            indice_reajuste=rng.choice(["IPCA", "IGP-M", "INPC"], p=[.6, .25, .15]),
            mes_reajuste=int(inicio.month), headcount_previsto=hc,
            meta_sla_pct=float(rng.choice([90, 92, 95])),
            servicos=", ".join(servicos),
            faturamento_contratado=round(hc * float(rng.uniform(4200, 5600)), -2)))
    return pd.DataFrame(linhas)


# ---------------------------------------------------------------- pessoas
def gerar_funcionarios(contratos):
    pessoas, n = [], 0
    for c in contratos.itertuples():
        # o quadro inicial é exatamente a cláusula 3 do contrato (mesma função usada na formação de preço)
        for cargo, qtd in postos_do_contrato(c).items():
            for _ in range(qtd):
                n += 1
                adm = date(2022, 6, 1) + timedelta(days=int(rng.integers(0, 1270)))
                pessoas.append([f"E{n:05d}", nome_pessoa(), cargo, c.contrato_id, adm, None])
    df = pd.DataFrame(pessoas, columns=["funcionario_id", "nome", "cargo", "contrato_id", "admissao", "desligamento"])

    # rotatividade: ~2,5% ao mês sai e é reposto no mesmo cargo
    novos = []
    for p in MESES:
        ativos = df[df["desligamento"].isna()]
        saem = ativos.sample(frac=.025, random_state=int(rng.integers(1e9)))
        for r in saem.itertuples():
            d = dia_aleatorio(p, CORTE)
            df.loc[r.Index, "desligamento"] = d
            n += 1
            novos.append([f"E{n:05d}", nome_pessoa(), r.cargo, r.contrato_id,
                          min(d + timedelta(days=int(rng.integers(3, 15))), CORTE), None])
        df = pd.concat([df, pd.DataFrame(novos, columns=df.columns)], ignore_index=True)
        novos = []

    # HISTÓRIA 1: Shopping Aurora abre uma ala nova em set/2026 (+14 auxiliares de limpeza)
    for _ in range(14):
        n += 1
        df.loc[len(df)] = [f"E{n:05d}", nome_pessoa(), AL, "C001",
                           date(2026, 9, 1) + timedelta(days=int(rng.integers(0, 6))), None]
    # HISTÓRIA 5: Edifício Corporativo Atlântico devolve dois andares em ago/2026 (−24 pessoas)
    sai = df[(df["contrato_id"] == "C005") & df["desligamento"].isna()].sample(24, random_state=7)
    df.loc[sai.index, "desligamento"] = date(2026, 8, 1)
    df["situacao"] = np.where(df["desligamento"].isna(), "Ativo", "Desligado")
    return df


def quadro_mensal(func):
    """Ativos no fim de cada mês, admitidos no mês, por contrato e cargo."""
    adm = pd.to_datetime(func["admissao"])
    des = pd.to_datetime(func["desligamento"])
    partes = []
    for p in MESES:
        fim = pd.Timestamp(min(p.end_time.date(), CORTE))
        ativo = (adm <= fim) & (des.isna() | (des > fim))
        entrou = adm.dt.to_period("M") == p
        g = pd.DataFrame({"contrato_id": func["contrato_id"], "cargo": func["cargo"],
                          "ativos": ativo, "admitidos": entrou}).groupby(["contrato_id", "cargo"]).sum()
        g["mes"] = str(p)
        partes.append(g.reset_index())
    return pd.concat(partes)


# ---------------------------------------------------------------- compras
def gerar_compras(contratos, quadro):
    prod = {p[0]: p for p in PRODUTOS}
    preco_atual = {p[0]: p[4] for p in PRODUTOS}
    reajuste_forn = {f: int(rng.integers(1, 13)) for f, _ in FORNECEDORES}   # mês do reajuste anual
    seg_de = contratos.set_index("contrato_id")["segmento"].to_dict()
    tabela = []                       # tabela de preços acordados por fornecedor (vigente)
    linhas, sols = [], []
    nf_n, sol_n = 100000, 50000
    for p in MESES:
        # reajustes anuais dos fornecedores (4% a 6%)
        for cod, d in prod.items():
            if reajuste_forn[d[5]] == p.month:
                preco_atual[cod] = round(preco_atual[cod] * float(rng.uniform(1.04, 1.06)), 2)
        # HISTÓRIA 3: Brilho Sul reajusta o papel toalha em 15% a partir de ago/2026
        if str(p) == "2026-08":
            preco_atual["P008"] = round(preco_atual["P008"] * 1.15, 2)
        tabela += [dict(mes=str(p), fornecedor_id=d[5], produto_id=c, preco_acordado=preco_atual[c])
                   for c, d in prod.items()]
        frac_mes = (CORTE.day / p.days_in_month) if str(p) == "2026-11" else 1.0
        qm = quadro[quadro["mes"] == str(p)]
        for cid, q in qm.groupby("contrato_id"):
            seg = seg_de[cid]
            mult_quim = SEGMENTOS[seg][2]
            ativo = dict(zip(q["cargo"], q["ativos"]))
            admit = int(q["admitidos"].sum())
            fator_contrato = float(rng.lognormal(0, .04))
            itens = {}
            for cod, d in prod.items():
                base = sum(ativo.get(cargo, 0) * k for cargo, k in d[7].items())
                if d[2] in ("Químicos",):
                    base *= mult_quim
                if cid == "C001" and p >= pd.Period("2026-09") and d[2] in ("Químicos", "Descartáveis"):
                    base *= 1.05          # HISTÓRIA 1: a ala nova tem mais área por pessoa
                base += KIT_ADMISSAO.get(cod, 0) * admit
                qtd = base * fator_contrato * float(rng.lognormal(0, .10)) * frac_mes
                if qtd >= .5:
                    itens[cod] = round(qtd)
            # HISTÓRIA 2: Hospital Vida passa a comprar desinfetante de alto nível fora do anexo
            if cid == "C002" and p >= pd.Period("2026-08"):
                itens["P040"] = int(round(rng.uniform(19, 23) * frac_mes))
            for cod, qtd in itens.items():
                d = prod[cod]
                fora_tabela = rng.random() < .06 or cod == "P040"
                forn = d[6] if (fora_tabela and cod != "P040") else d[5]
                preco = preco_atual[cod] * (float(rng.uniform(1.08, 1.25)) if fora_tabela and cod != "P040"
                                            else float(rng.uniform(.98, 1.02)))
                data_nf = dia_aleatorio(p, CORTE)
                # HISTÓRIA 4: Colégio Horizonte compra sem solicitação a partir de set/2026
                sem_sol = (cid == "C004" and p >= pd.Period("2026-09") and rng.random() < .45) or rng.random() < .01
                sol_id = None
                if not sem_sol:
                    sol_n += 1
                    sol_id = f"S{sol_n}"
                    sols.append(dict(solicitacao_id=sol_id, contrato_id=cid, produto_id=cod, quantidade=qtd,
                                     data_solicitacao=(data_nf - timedelta(days=int(rng.integers(2, 12)))).isoformat(),
                                     solicitante=f"Encarregado {cid}", status="Atendida"))
                nf_n += 1
                linhas.append(dict(nf_numero=nf_n, data_emissao=data_nf.isoformat(), contrato_id=cid,
                                   fornecedor_id=forn, produto_id=cod, quantidade=qtd,
                                   valor_unitario=round(preco, 2), valor_total=round(preco * qtd, 2),
                                   solicitacao_id=sol_id))
    # solicitações em aberto (ainda sem nota) no fim do período
    for _ in range(180):
        sol_n += 1
        cid = f"C{int(rng.integers(1, N_CONTRATOS + 1)):03d}"
        sols.append(dict(solicitacao_id=f"S{sol_n}", contrato_id=cid, produto_id=rng.choice(list(prod)[:39]),
                         quantidade=int(rng.integers(1, 40)),
                         data_solicitacao=(CORTE - timedelta(days=int(rng.integers(0, 25)))).isoformat(),
                         solicitante=f"Encarregado {cid}", status=rng.choice(["Em cotação", "Aguardando aprovação"])))
    return pd.DataFrame(linhas), pd.DataFrame(sols), pd.DataFrame(tabela)


def gerar_orcamento(contratos):
    """Previsto mensal por categoria: consumo esperado com o quadro do contrato, a preço base, +5%."""
    prod = {p[0]: p for p in PRODUTOS}
    linhas = []
    for c in contratos.itertuples():
        mix = np.array(SEGMENTOS[c.segmento][1])
        quadro_prev = dict(zip(CARGOS, mix / mix.sum() * c.headcount_previsto))
        por_grupo = {}
        for cod, d in prod.items():
            q = sum(quadro_prev.get(cargo, 0) * k for cargo, k in d[7].items())
            if d[2] == "Químicos":
                q *= SEGMENTOS[c.segmento][2]
            por_grupo[CAT_GRUPO[d[2]]] = por_grupo.get(CAT_GRUPO[d[2]], 0) + q * d[4]
        for p in MESES:
            for grupo, v in por_grupo.items():
                if v > 0:
                    linhas.append(dict(contrato_id=c.contrato_id, mes=str(p), categoria=grupo,
                                       valor_previsto=round(v * 1.05 * (1.03 if p >= pd.Period("2026-06") else 1), 2)))
    return pd.DataFrame(linhas)


def gerar_ocorrencias(func):
    linhas = []
    adm = pd.to_datetime(func["admissao"])
    des = pd.to_datetime(func["desligamento"])
    for p in MESES:
        fim = pd.Timestamp(min(p.end_time.date(), CORTE))
        ativos = func[(adm <= fim) & (des.isna() | (des > p.start_time))]
        taxa = np.where((ativos["contrato_id"] == "C003") & (p >= pd.Period("2026-07")), 1.15, .38)
        n = rng.poisson(taxa)          # HISTÓRIA 6: absenteísmo triplica na Indústria Pioneiro
        for r, k in zip(ativos.itertuples(), n):
            for _ in range(int(k)):
                linhas.append(dict(funcionario_id=r.funcionario_id, contrato_id=r.contrato_id,
                                   data=dia_aleatorio(p, CORTE).isoformat(),
                                   tipo=rng.choice(["Falta", "Atestado médico", "Atraso"], p=[.45, .35, .20])))
    return pd.DataFrame(linhas)


def gerar_indicadores(contratos, ocorr, quadro):
    ocorr = ocorr.assign(mes=ocorr["data"].str[:7])
    faltas = ocorr[ocorr["tipo"] != "Atraso"].groupby(["contrato_id", "mes"]).size()
    ativos = quadro.groupby(["contrato_id", "mes"])["ativos"].sum()
    linhas = []
    for c in contratos.itertuples():
        for p in MESES:
            m = str(p)
            at = max(int(ativos.get((c.contrato_id, m), 0)), 1)
            absent = faltas.get((c.contrato_id, m), 0) / at
            chamados = int(rng.poisson(at * 1.3))
            prazo = float(np.clip(97 - 22 * max(absent - .25, 0) + rng.normal(0, 1.5), 60, 100))
            linhas.append(dict(contrato_id=c.contrato_id, mes=m, chamados_abertos=chamados,
                               pct_no_prazo=round(prazo, 1),
                               satisfacao_cliente=round(float(np.clip(4.6 - (97 - prazo) / 12 + rng.normal(0, .12), 1, 5)), 2)))
    return pd.DataFrame(linhas)


# ---------------------------------------------------------------- estoque no contrato (ativo)
EQUIPAMENTOS = [  # (código, descrição, valor de aquisição R$, segmentos onde costuma haver reserva)
    ("E01", "Lavadora de piso automática", 18900.0, {"Shopping", "Hospital", "Indústria", "Logística", "Corporativo"}),
    ("E02", "Enceradeira industrial 510mm", 3600.0, {"Shopping", "Hospital", "Escola", "Corporativo", "Órgão Público"}),
    ("E03", "Aspirador de pó e água 80L", 2100.0, set(SEGMENTOS)),
    ("E04", "Lavadora de alta pressão", 3900.0, {"Indústria", "Logística", "Shopping", "Condomínio"}),
    ("E05", "Roçadeira a gasolina", 2300.0, {"Indústria", "Condomínio", "Escola", "Órgão Público", "Logística"}),
    ("E06", "Carrinho funcional de limpeza", 950.0, set(SEGMENTOS)),
    ("E07", "Escada de alumínio 7 degraus", 480.0, set(SEGMENTOS)),
    ("E08", "Soprador de folhas", 1700.0, {"Condomínio", "Escola", "Indústria"}),
]
KIT_RESERVA = {  # peças por pessoa num kit de reserva (uniforme e EPI), só para quem usa o item
    "P024": 3, "P025": 2, "P026": 1, "P027": 2, "P028": 1, "P029": 4, "P030": 1, "P031": 4, "P032": 5}


def gerar_estoque(contratos, quadro, nf, tabela):
    """Posição de estoque no fim de cada mês, só nos contratos com almoxarifado no local.
    Materiais: cobertura de 0,5 a 1,4 mês do consumo recente. Uniformes e EPIs: reserva de 4% a 12% do quadro.
    Equipamentos: reserva técnica e, em alguns contratos, equipamento parado sem uso."""
    prod = {p[0]: p for p in PRODUTOS}
    preco = tabela.set_index(["mes", "produto_id"])["preco_acordado"]
    nfm = nf.assign(mes=nf["data_emissao"].str[:7]).groupby(["contrato_id", "mes", "produto_id"])["quantidade"].sum()
    meses = [str(m) for m in MESES]
    linhas, info = [], []
    for c in contratos.itertuples():
        hc = c.headcount_previsto
        fixo = {"C001": True, "C002": True, "C003": True, "C004": False, "C005": True}
        tem = fixo.get(c.contrato_id, r3.random() < (.85 if hc >= 60 else .55 if hc >= 30 else .2))
        info.append(dict(contrato_id=c.contrato_id, almoxarifado_local="Sim" if tem else "Não"))
        if not tem:
            continue
        cobertura = float(r3.uniform(1.6, 2.2)) if r3.random() < .1 else float(r3.uniform(.5, 1.4))
        if c.contrato_id == "C005":
            cobertura = 1.25
        reserva = float(r3.uniform(.04, .12))
        reservas = [(e, int(r3.integers(1, 3)) if e[0] in ("E03", "E06") else 1) for e in EQUIPAMENTOS
                    if c.segmento in e[3] and r3.random() < .45]
        parado = None
        if c.contrato_id != "C005" and r3.random() < .05:      # equipamento esquecido no almoxarifado
            e = EQUIPAMENTOS[int(r3.integers(0, 4))]
            parado = [(e, 1, date(2026, int(r3.integers(1, 10)), int(r3.integers(1, 28))))]
        if c.contrato_id == "C005":                             # HISTÓRIA 7: equipamentos dos andares devolvidos
            ev = {e[0]: e for e in EQUIPAMENTOS}
            parado = [(ev["E01"], 2, date(2026, 8, 1)), (ev["E02"], 3, date(2026, 8, 1)),
                      (ev["E03"], 2, date(2026, 8, 1)), (ev["E06"], 3, date(2026, 8, 1))]
        q = quadro[quadro["contrato_id"] == c.contrato_id]
        ref_jul = None
        for i, m in enumerate(meses):
            ativos = q[q["mes"] == m].set_index("cargo")["ativos"].to_dict()
            if c.contrato_id == "C005" and m >= "2026-08":
                ativos = ref_jul["ativos"]                      # reserva continua dimensionada para o quadro antigo
            # materiais: média das compras dos dois últimos meses fechados × cobertura do contrato
            ant = [x for x in meses[max(0, i - 1):i + 1] if x != "2026-11"] or [meses[i - 1]]
            for cod, d in prod.items():
                if CAT_GRUPO[d[2]] in ("Uniformes", "EPIs") or cod == "P040":
                    continue
                cons = np.mean([float(nfm.get((c.contrato_id, x, cod), 0)) for x in ant])
                if c.contrato_id == "C005" and m >= "2026-08":
                    cons = ref_jul["mat"].get(cod, 0)            # ninguém ajustou o nível de estoque
                qtd = round(cons * cobertura * float(r3.lognormal(0, .12)))
                if qtd >= 1:
                    pu = float(preco[(m, cod)])
                    linhas.append(dict(contrato_id=c.contrato_id, mes=m, categoria="Materiais", item_id=cod, descricao=d[1],
                                       quantidade=qtd, valor_unitario=pu, valor_total=round(qtd * pu, 2), situacao="Em estoque", data_entrada=""))
            for cod, kit in KIT_RESERVA.items():
                d = prod[cod]
                base = sum(n * kit for cg, n in ativos.items() if cg in d[7])
                qtd = round(base * reserva * float(r3.lognormal(0, .15)))
                if qtd >= 1:
                    pu = float(preco[(m, cod)])
                    linhas.append(dict(contrato_id=c.contrato_id, mes=m, categoria=CAT_GRUPO[d[2]], item_id=cod, descricao=d[1],
                                       quantidade=qtd, valor_unitario=pu, valor_total=round(qtd * pu, 2), situacao="Em estoque", data_entrada=""))
            fim = min(pd.Period(m).end_time.date(), CORTE)
            for e, n in reservas:
                linhas.append(dict(contrato_id=c.contrato_id, mes=m, categoria="Equipamentos", item_id=e[0], descricao=e[1],
                                   quantidade=n, valor_unitario=e[2], valor_total=n * e[2], situacao="Reserva técnica", data_entrada=""))
            for e, n, d0 in (parado or []):
                if d0 <= fim:
                    linhas.append(dict(contrato_id=c.contrato_id, mes=m, categoria="Equipamentos", item_id=e[0], descricao=e[1],
                                       quantidade=n, valor_unitario=e[2], valor_total=n * e[2], situacao="Parado", data_entrada=d0.isoformat()))
            if m == "2026-07":
                ref_jul = dict(ativos=ativos, mat={cod: np.mean([float(nfm.get((c.contrato_id, x, cod), 0)) for x in ["2026-06", "2026-07"]])
                                                   for cod in prod})
    return pd.DataFrame(linhas), pd.DataFrame(info)


# ---------------------------------------------------------------- documentos (base do RAG)
# ---------------------------------------------------------------- formação de preço e resultado
SALARIO = {"Auxiliar de Limpeza": 1750, "Controlador de Acesso": 2100, "Recepcionista": 2000,
           "Técnico de Manutenção": 3200, "Jardineiro": 1900, "Copeira": 1750, "Encarregado": 2900, "Supervisor": 4200}
PISO_REGIONAL = {"Sudeste": 1.00, "Sul": 1.04, "Centro-Oeste": 0.98, "Nordeste": 0.90}
INDICE = {"IPCA": 0.046, "IGP-M": 0.032, "INPC": 0.044}   # reajustes fictícios aplicados em 2026
REGRAS_GLOSA = {
    "A": "Abaixo da meta por dois meses seguidos, aplica-se glosa de 2% sobre o valor mensal, enquanto o SLA não voltar à meta.",
    "B": "Glosa escalonada já no primeiro mês abaixo da meta: 1% do valor mensal por ponto percentual abaixo da meta, limitada a 5%.",
    "C": "Abaixo da meta por três meses seguidos, aplica-se glosa de 3% sobre o valor mensal, enquanto o SLA não voltar à meta.",
    "D": "Não há glosa financeira. Três meses seguidos abaixo da meta obrigam um plano de ação e permitem ao CONTRATANTE rescindir o contrato.",
}
PESO_GLOSA = {"Hospital": [.3, .6, .1, 0], "Órgão Público": [.3, .2, .5, 0], "Shopping": [.6, .2, 0, .2],
              "Indústria": [.4, .3, .3, 0], "Condomínio": [.4, 0, 0, .6]}
FIXOS = {"C001": dict(glosa="A", margem=.03, fator=1.76, cob=.5), "C002": dict(glosa="B", margem=.06, fator=1.80, cob=1.0),
         "C003": dict(glosa="B", margem=.07, fator=1.72, cob=1.0), "C004": dict(glosa="A", margem=.08, fator=1.76, cob=.5),
         "C005": dict(glosa="D", margem=.08, fator=1.76, cob=.5)}
# impostos sobre o faturamento: ISS da cidade (fictício, de 2% a 5%) + PIS/COFINS não cumulativo (9,25% com créditos
# de insumos, efetivo de cerca de 5,5%); despesas da sede (administração, comercial, RH e TI) rateadas por faturamento
ISS = {"São Paulo": 5.0, "Campinas": 3.0, "Belo Horizonte": 4.0, "Contagem": 2.0, "Rio de Janeiro": 5.0, "Niterói": 3.0,
       "Curitiba": 4.0, "Porto Alegre": 4.0, "Florianópolis": 3.0, "Goiânia": 4.0, "Brasília": 5.0, "Salvador": 5.0,
       "Recife": 4.0, "Fortaleza": 4.0}
PIS_COFINS = 5.5
SEDE = 4.5

# ---------------------------------------------------------------- benefícios (VA e transporte)
# VA/dia de referência da convenção coletiva de cada regional (fictício); cada contrato negocia o seu.
VR_CCT = {"Sudeste": 32.0, "Sul": 34.0, "Centro-Oeste": 30.0, "Nordeste": 26.0}   # VR por dia da convenção (fictício)
TARIFA = {"São Paulo": 5.30, "Campinas": 5.90, "Belo Horizonte": 5.75, "Contagem": 5.50, "Rio de Janeiro": 4.70,
          "Niterói": 4.80, "Curitiba": 6.00, "Porto Alegre": 5.20, "Florianópolis": 6.40, "Goiânia": 4.80,
          "Brasília": 5.50, "Salvador": 5.60, "Recife": 4.50, "Fortaleza": 4.50}   # tarifa de ônibus fictícia
POLITICAS_VR = {"igual": "mesmo VR para todos os cargos",
                "lideranca": "VR diferenciado para liderança: encarregado e supervisor +35%, técnico de manutenção +15%"}
r3 = np.random.default_rng(SEMENTE + 2)   # semente própria: benefícios e estoque não mexem nos outros dados


def gerar_beneficios(contratos, sal):
    """VR (por dia), VA (mensal) e transporte por cargo, contrato a contrato.
    Devolve a tabela por cargo e os campos do contrato."""
    linhas, extra = [], []
    sb = sal.set_index(["contrato_id", "cargo"])["salario_base"]
    for c in contratos.itertuples():
        vr = round(VR_CCT[c.regional] * float(r3.uniform(1.0, 1.25)) * 2) / 2
        pol = str(r3.choice(list(POLITICAS_VR), p=[.68, .32]))
        va_mensal = float(r3.choice([150.0, 180.0, 210.0, 250.0])) if r3.random() < .45 else 0.0
        copart = float(r3.choice([0, .05, .10, .20], p=[.4, .25, .2, .15]))
        fretado = c.segmento in ("Indústria", "Logística") and r3.random() < .5
        custo_fretado = float(round(r3.uniform(95, 140))) if fretado else 0.0
        conducoes = int(r3.choice([1, 2], p=[.55, .45]))
        portaria_24h = r3.random() < .7
        combustivel = r3.random() < .4
        for cargo in CARGOS:
            fator = 1.0
            if pol == "lideranca" and cargo in ("Encarregado", "Supervisor"):
                fator = 1.35
            elif pol == "lideranca" and cargo == "Técnico de Manutenção":
                fator = 1.15
            dias = 15 if (cargo == "Controlador de Acesso" and portaria_24h) else 22
            base = float(sb[(c.contrato_id, cargo)])
            vr_dia = round(vr * fator, 2)
            vr_mes = round(vr_dia * dias * (1 - copart), 2)
            if fretado:
                vt_dia, desc, vt_mes, transp = 0.0, 0.0, 0.0, custo_fretado
            elif cargo == "Supervisor" and combustivel:
                vt_dia, desc, vt_mes, transp = 0.0, 0.0, 0.0, 600.0
            else:
                vt_dia = round(TARIFA[c.cidade] * conducoes * 2, 2)
                desc = round(min(base * .06, vt_dia * dias), 2)
                vt_mes = round(vt_dia * dias - desc, 2)
                transp = vt_mes
            linhas.append(dict(contrato_id=c.contrato_id, cargo=cargo, vr_dia=vr_dia, dias_mes=dias,
                               coparticipacao_vr_pct=int(copart * 100), vr_empresa_mes=vr_mes, va_empresa_mes=va_mensal,
                               vt_dia=vt_dia, desconto_6pct_mes=desc, vt_empresa_mes=vt_mes,
                               fretado_mes=custo_fretado if fretado else 0.0,
                               ajuda_combustivel_mes=600.0 if (cargo == "Supervisor" and combustivel and not fretado) else 0.0,
                               transporte_empresa_mes=round(transp, 2), beneficios_empresa_mes=round(vr_mes + va_mensal + transp, 2)))
        extra.append(dict(contrato_id=c.contrato_id, politica_vr=pol, vr_dia_base=vr, coparticipacao_vr_pct=int(copart * 100),
                          va_mensal=va_mensal, transporte="Fretado" if fretado else "Vale-transporte",
                          conducoes_por_trajeto=0 if fretado else conducoes, portaria_12x36="Sim" if portaria_24h else "Não"))
    return pd.DataFrame(linhas), pd.DataFrame(extra)


def postos_do_contrato(c):
    """Postos por cargo do contrato. A soma é exatamente o headcount previsto:
    o arredondamento usa maior resto, para a cláusula 3, o Anexo II e o quadro fecharem."""
    mix = np.array(SEGMENTOS[c.segmento][1], dtype=float)
    alvo = mix / mix.sum() * c.headcount_previsto
    base = np.floor(alvo).astype(int)
    sobra = int(c.headcount_previsto - base.sum())
    if sobra > 0:
        for i in np.argsort(-(alvo - base))[:sobra]:
            base[i] += 1
    return {cg: int(v) for cg, v in zip(CARGOS, base) if v > 0}


def precificar(contratos, orc):
    """Planilha de formação de preço de cada contrato (Anexo II): salários do posto, adicionais,
    fator de encargos, cobertura de faltas, regra de glosa e meta de lucro. Define o faturamento contratado.
    Usa uma semente própria para não alterar os outros dados gerados."""
    r2 = np.random.default_rng(SEMENTE + 1)
    mat = orc.groupby("contrato_id")["valor_previsto"].sum() / len(MESES) / 1.05
    sal, extra = [], []
    for c in contratos.itertuples():
        negociado = float(r2.uniform(1.0, 1.15))
        grat = r2.random() < .3
        for cargo, base in SALARIO.items():
            b = round(base * PISO_REGIONAL[c.regional] * negociado, -1)
            adic, motivo = 0.0, ""
            if c.segmento == "Hospital" and cargo == "Auxiliar de Limpeza":
                adic, motivo = 650.0, "insalubridade grau máximo"
            elif c.segmento == "Hospital" and cargo == "Copeira":
                adic, motivo = 325.0, "insalubridade grau médio"
            elif c.segmento in ("Indústria", "Logística") and cargo == "Técnico de Manutenção":
                adic, motivo = round(b * .3, 2), "periculosidade 30%"
            elif grat and cargo == "Encarregado":
                adic, motivo = round(b * .15, 2), "gratificação de função 15%"
            sal.append(dict(contrato_id=c.contrato_id, cargo=cargo, salario_base=b, adicional=adic,
                            motivo_adicional=motivo, salario_posto=round(b + adic, 2)))
        f = FIXOS.get(c.contrato_id) or dict(
            glosa=str(r2.choice(list(REGRAS_GLOSA), p=PESO_GLOSA.get(c.segmento, [.5, 0, .2, .3]))),
            margem=round(float(r2.uniform(.04, .10)), 3), fator=round(float(r2.uniform(1.68, 1.85)), 2),
            cob=float(r2.choice([.5, 1.0], p=[.6, .4])))
        extra.append(dict(contrato_id=c.contrato_id, regra_glosa=f["glosa"], fator_encargos=f["fator"],
                          adicional_cobertura_pct=int(f["cob"] * 100), meta_lucro_pct=round(f["margem"] * 100, 1)))
    sal = pd.DataFrame(sal)
    ex = pd.DataFrame(extra).set_index("contrato_id")
    contratos = contratos.drop(columns=[c for c in ex.columns if c in contratos.columns]).join(ex, on="contrato_id")
    ben, ben_ct = gerar_beneficios(contratos, sal)
    contratos = contratos.merge(ben_ct, on="contrato_id")
    sp = sal.set_index(["contrato_id", "cargo"])["salario_posto"]
    bp = ben.set_index(["contrato_id", "cargo"])["beneficios_empresa_mes"]
    valores = []
    for c in contratos.itertuples():
        mo = sum(n * (sp[(c.contrato_id, cg)] * c.fator_encargos + bp[(c.contrato_id, cg)])
                 for cg, n in postos_do_contrato(c).items())
        divisor = 1 - (c.meta_lucro_pct + ISS[c.cidade] + PIS_COFINS + SEDE) / 100
        valores.append(round((mo + float(mat.get(c.contrato_id, 0))) / divisor, -2))
    contratos["faturamento_contratado"] = valores
    contratos["iss_pct"] = contratos["cidade"].map(ISS)
    return contratos, sal, ben


def glosa_do_mes(regra, abaixo_seguidos, pct, meta):
    if regra == "A":
        return 0.02 if abaixo_seguidos >= 2 else 0.0
    if regra == "B":
        return min(0.05, max(0.0, meta - pct) / 100) if abaixo_seguidos >= 1 else 0.0
    if regra == "C":
        return 0.03 if abaixo_seguidos >= 3 else 0.0
    return 0.0


def gerar_financeiro(contratos, salarios, beneficios, quadro, nf, ocorr, indic, ponto, resc, cob):
    """Conta do contrato por mês, em linguagem de diretoria:
    faturamento contratado + reajuste − glosa = faturamento real;
    faturamento real − custo de mão de obra − custo de materiais = lucro real;
    lucro real comparado com a meta de lucro do contrato."""
    sp = salarios.set_index(["contrato_id", "cargo"])["salario_posto"]
    fator = contratos.set_index("contrato_id")["fator_encargos"]
    q = quadro.assign(sal=[sp[(c, g)] for c, g in zip(quadro["contrato_id"], quadro["cargo"])])
    q["custo"] = q["sal"] * q["ativos"] * q["contrato_id"].map(fator)
    bi = beneficios.set_index(["contrato_id", "cargo"])
    chave = list(zip(quadro["contrato_id"], quadro["cargo"]))
    q["vr"] = bi.loc[chave, "vr_empresa_mes"].to_numpy() * q["ativos"]
    q["va"] = bi.loc[chave, "va_empresa_mes"].to_numpy() * q["ativos"]
    q["transp"] = bi.loc[chave, "transporte_empresa_mes"].to_numpy() * q["ativos"]
    mo = q.groupby(["contrato_id", "mes"])["custo"].sum()
    vr_m = q.groupby(["contrato_id", "mes"])["vr"].sum()
    va_m = q.groupby(["contrato_id", "mes"])["va"].sum()
    tr_m = q.groupby(["contrato_id", "mes"])["transp"].sum()
    postos = q.groupby(["contrato_id", "mes"])["ativos"].sum()
    sal_medio = (q.assign(t=q["sal"] * q["ativos"]).groupby(["contrato_id", "mes"])["t"].sum() / postos)
    mat = nf.assign(mes=nf["data_emissao"].str[:7]).groupby(["contrato_id", "mes"])["valor_total"].sum()
    # materiais abertos na conta do contrato: limpeza, uniformes, EPIs, ferramentas e utensílios, outros
    sub = {p_[0]: GRUPO_CONTA[p_[2]] for p_ in PRODUTOS}
    mat_g = (nf.assign(mes=nf["data_emissao"].str[:7], g=nf["produto_id"].map(sub))
             .groupby(["contrato_id", "mes", "g"])["valor_total"].sum())
    aus = ocorr[ocorr["tipo"] != "Atraso"].assign(mes=ocorr["data"].str[:7]).groupby(["contrato_id", "mes"]).size()
    ind = indic.set_index(["contrato_id", "mes"])["pct_no_prazo"]
    he_m = ponto.groupby(["contrato_id", "mes"])["valor_horas_extras"].sum()
    cob_m = cob.groupby(["contrato_id", "mes"])["custo_cobertura"].sum()
    # provisão de rescisão: percentual fixo da folha, calibrado pela rotatividade do próprio contrato.
    # O custo real de cada rescisão fica em 20_rh/dados/rescisoes.csv, para comparar provisão × realizado.
    rs_real = resc.assign(mes=resc["data"].str[:7]).groupby(["contrato_id", "mes"])["total_rescisao"].sum()
    folha_ct = mo.groupby("contrato_id").sum()
    taxa = (rs_real.groupby("contrato_id").sum() / folha_ct).reindex(contratos["contrato_id"]).fillna(0)
    taxa = (taxa * 100).clip(1.5, 6.0).round(1)
    contratos = contratos.assign(taxa_provisao_rescisao_pct=taxa.to_numpy())
    linhas = []
    for c in contratos.itertuples():
        seguidos = 0
        for p in MESES:
            m = str(p)
            frac = (CORTE.day / p.days_in_month) if m == "2026-11" else 1.0
            reaj = (p.year == 2025 and c.mes_reajuste == 12) or (p.year == 2026 and p.month >= c.mes_reajuste)
            contratado = c.faturamento_contratado * frac
            reajuste = contratado * INDICE[c.indice_reajuste] if reaj else 0.0
            pct = float(ind.get((c.contrato_id, m), 100))
            seguidos = seguidos + 1 if pct < c.meta_sla_pct else 0
            glosa = glosa_do_mes(c.regra_glosa, seguidos, pct, c.meta_sla_pct) * (contratado + reajuste)
            fat_real = contratado + reajuste - glosa
            cobertura = float(cob_m.get((c.contrato_id, m), 0))   # mesma conta da folha do RH
            sal_enc = float(mo.get((c.contrato_id, m), 0)) * frac
            vr = float(vr_m.get((c.contrato_id, m), 0)) * frac
            va = float(va_m.get((c.contrato_id, m), 0)) * frac
            transp = float(tr_m.get((c.contrato_id, m), 0)) * frac
            # horas extras pagas com encargos; rescisões são o custo real dos desligamentos do mês
            extras = float(he_m.get((c.contrato_id, m), 0)) * c.fator_encargos
            provisao = sal_enc * float(taxa[c.contrato_id]) / 100
            realizado = float(rs_real.get((c.contrato_id, m), 0))
            mao = sal_enc + vr + va + transp + cobertura + extras + provisao
            materiais = float(mat.get((c.contrato_id, m), 0))
            mg = {g: round(float(mat_g.get((c.contrato_id, m, g), 0)), 2) for g in ("limpeza", "uniformes", "epis", "ferramentas", "outros")}
            impostos = fat_real * (c.iss_pct + PIS_COFINS) / 100
            lucro_ct = fat_real - impostos - mao - materiais
            sede = fat_real * SEDE / 100
            lucro = lucro_ct - sede
            # a meta vale sobre o faturamento sem glosa: é o lucro que a proposta prometia
            meta = (contratado + reajuste) * c.meta_lucro_pct / 100
            n = int(postos.get((c.contrato_id, m), 0))
            linhas.append(dict(contrato_id=c.contrato_id, mes=m, faturamento_contratado=round(contratado, 2),
                               reajuste=round(reajuste, 2), glosa=round(glosa, 2), faturamento_real=round(fat_real, 2),
                               postos_ativos=n, ticket_medio_real=round(fat_real / n, 2) if n else 0,
                               impostos=round(impostos, 2), custo_mao_de_obra=round(mao, 2), salarios_encargos=round(sal_enc, 2),
                               custo_vr=round(vr, 2), custo_va=round(va, 2),
                               custo_transporte=round(transp, 2), cobertura_faltas=round(cobertura, 2),
                               horas_extras=round(extras, 2), provisao_rescisao=round(provisao, 2),
                               rescisoes_realizadas=round(realizado, 2),
                               custo_materiais=round(materiais, 2), mat_limpeza=mg["limpeza"], mat_uniformes=mg["uniformes"],
                               mat_epis=mg["epis"], mat_ferramentas=mg["ferramentas"], mat_outros=mg["outros"],
                               lucro_contrato=round(lucro_ct, 2),
                               despesas_sede=round(sede, 2), lucro_real=round(lucro, 2),
                               lucro_pct=round(lucro / fat_real * 100, 2) if fat_real else 0,
                               meta_lucro=round(meta, 2), bateu_meta="Sim" if lucro >= meta else "Não",
                               diferenca_meta=round(lucro - meta, 2)))
    return pd.DataFrame(linhas), contratos


def documentos(contratos, salarios, beneficios):
    (DOCS / "contratos").mkdir(parents=True, exist_ok=True)
    (DOCS / "politicas").mkdir(parents=True, exist_ok=True)
    prod = {p[0]: p for p in PRODUTOS}
    sal = salarios.set_index("contrato_id")
    ben = beneficios.set_index("contrato_id")
    anexo_csv = []
    for c in contratos.itertuples():
        postos = postos_do_contrato(c)
        anexo = []
        for cod, d in prod.items():
            q = sum(postos.get(cargo, 0) * k for cargo, k in d[7].items())
            if d[2] == "Químicos":
                q *= SEGMENTOS[c.segmento][2]
            if q >= 1:
                anexo.append(f"| {cod} | {d[1]} | {d[2]} | {round(q)} {d[3]} |")
                anexo_csv.append(dict(contrato_id=c.contrato_id, produto_id=cod, qtd_mensal_prevista=round(q)))
        repasse = rng.choice(["serão repassados ao CONTRATANTE mediante aprovação prévia e por escrito do gestor do contrato",
                              "correm por conta da CONTRATADA e não são repassados"])
        texto = f"""# Contrato de prestação de serviços {c.contrato_id} — {c.cliente}

Documento fictício, criado para fins de estudo.

## Cláusula 1 — Partes e objeto
CONTRATADA: {EMPRESA}. CONTRATANTE: {c.cliente}, unidade de {c.cidade}/{c.uf}.
Objeto: prestação de serviços de {c.servicos.lower()}, com fornecimento de mão de obra, materiais e equipamentos.

## Cláusula 2 — Vigência
Prazo de {c.prazo_anos} {'ano' if c.prazo_anos == 1 else 'anos'}{' (contrato emergencial)' if c.prazo_anos == 1 else ''}, com início em {pd.Timestamp(c.inicio_vigencia).strftime('%d/%m/%Y')}.
Cada aniversário do início é um vencimento anual. A CONTRATADA pede à CONTRATANTE o aceite da prorrogação até 90 dias antes do vencimento; a CONTRATANTE responde em até 30 dias. Sem resposta até o vencimento, o contrato se encerra.

## Cláusula 3 — Postos de trabalho
O quadro previsto é de {c.headcount_previsto} profissionais, distribuídos assim:
""" + "\n".join(f"- {cg}: {n}" for cg, n in postos.items()) + f"""

Qualquer ampliação de postos depende de termo aditivo, com revisão do faturamento mensal e do anexo de materiais.

## Cláusula 4 — Valor e reajuste
Faturamento mensal contratado de R$ {brl_txt(c.faturamento_contratado)}. Reajuste anual pelo {c.indice_reajuste}, no mês {c.mes_reajuste} de cada ano.

## Cláusula 5 — Materiais
A CONTRATADA fornecerá os materiais do Anexo I nas quantidades mensais estimadas. Variações de até 10% sobre o anexo são consideradas normais de operação.
Materiais não listados no Anexo I {repasse}.

## Cláusula 6 — Nível de serviço
Meta de {c.meta_sla_pct:.0f}% dos chamados atendidos no prazo. {REGRAS_GLOSA[c.regra_glosa]}

## Cláusula 7 — Cobertura de faltas
Faltas e afastamentos devem ser cobertos em até 4 horas. Posto descoberto por mais de um turno conta como chamado fora do prazo.

## Cláusula 8 — Almoxarifado
""" + ("A CONTRATANTE cede uma área para almoxarifado no local. A CONTRATADA mantém ali materiais, uniformes, EPIs e equipamentos de reserva técnica, que continuam sendo patrimônio da CONTRATADA."
       if c.almoxarifado_local == "Sim" else
       "Não há almoxarifado no local. Materiais, uniformes e EPIs são entregues semanalmente pela CONTRATADA, e equipamentos ficam na base regional.") + f"""

## Anexo I — Materiais previstos (consumo mensal estimado)
| Código | Material | Categoria | Quantidade/mês |
| --- | --- | --- | --- |
""" + "\n".join(anexo) + f"""

## Anexo II — Planilha de formação de preço
Salários por posto, já com os adicionais deste contrato:

| Cargo | Postos | Salário base | Adicional | Salário do posto |
| --- | --- | --- | --- | --- |
""" + "\n".join(f"| {r.cargo} | {postos[r.cargo]} | R$ {brl_txt(r.salario_base)} | " + (f"R$ {brl_txt(r.adicional)} ({r.motivo_adicional})" if r.adicional else "—")
                 + f" | R$ {brl_txt(r.salario_posto)} |" for r in sal.loc[[c.contrato_id]].itertuples() if r.cargo in postos) + f"""

Fator de encargos sociais e trabalhistas: {str(c.fator_encargos).replace(".", ",")} sobre o salário do posto (INSS patronal, FGTS, 13º, férias e provisões). Benefícios ficam fora do fator, na tabela abaixo.

Benefícios por posto (custo da CONTRATADA por mês):

| Cargo | VR/dia | Dias/mês | VR da empresa/mês | VA/mês | Transporte/mês |
| --- | --- | --- | --- | --- | --- |
""" + "\n".join(f"| {r.cargo} | R$ {brl_txt(r.vr_dia)} | {r.dias_mes} | R$ {brl_txt(r.vr_empresa_mes)} | "
                 + (f"R$ {brl_txt(r.va_empresa_mes)}" if r.va_empresa_mes else "—") + " | "
                 + ("R$ " + brl_txt(r.transporte_empresa_mes) + (" (fretado)" if r.fretado_mes else " (ajuda de combustível)" if r.ajuda_combustivel_mes else " (VT, já descontados 6% do salário base)")) + " |"
                 for r in ben.loc[[c.contrato_id]].itertuples() if r.cargo in postos) + f"""

Vale-refeição (VR): {POLITICAS_VR[c.politica_vr]}; coparticipação do empregado de {c.coparticipacao_vr_pct}%. Vale-alimentação (VA): """ + (
    f"R$ {brl_txt(c.va_mensal)} por mês, igual para todos." if c.va_mensal else "não há.") + f"""
Transporte: """ + (f"ônibus fretado pago por funcionário, sem vale-transporte." if c.transporte == "Fretado" else
                   f"vale-transporte com {c.conducoes_por_trajeto} condução(ões) por trajeto; o empregado paga até 6% do salário base.") + (
    " Controladores de acesso em escala 12x36 (15 dias por mês)." if c.portaria_12x36 == "Sim" else "") + f"""
Cobertura de faltas: volante ou hora extra com adicional de {c.adicional_cobertura_pct}% sobre a diária.
Impostos sobre o faturamento: ISS de {str(c.iss_pct).replace(".", ",")}% ({c.cidade}) + PIS/COFINS efetivo de {str(PIS_COFINS).replace(".", ",")}%.
Despesas da sede (administração, comercial, RH e TI): {str(SEDE).replace(".", ",")}% do faturamento.
Meta de lucro: {str(c.meta_lucro_pct).replace(".", ",")}% do faturamento, depois de impostos e despesas da sede.
Preço = (mão de obra + materiais) ÷ (1 − meta − ISS − PIS/COFINS − sede).
"""
        (DOCS / "contratos" / f"{c.contrato_id}.md").write_text(texto, encoding="utf-8")

    pd.DataFrame(anexo_csv).to_csv(DADOS / "anexo_materiais.csv", index=False, encoding="utf-8")

    (DOCS / "politicas" / "politica_de_compras.md").write_text(f"""# Política de compras — {EMPRESA}

Documento fictício, criado para fins de estudo.

## 1. Solicitação obrigatória
Toda compra começa por uma solicitação de compra registrada pelo encarregado do contrato. Nota fiscal sem solicitação é não conformidade e deve ser justificada ao gerente regional em até 5 dias.

## 2. Fornecedores homologados
Cada material tem um fornecedor homologado com tabela de preços vigente. Comprar de outro fornecedor só é permitido em ruptura de estoque do homologado, com 3 cotações anexadas.

## 3. Alçadas de aprovação
- Até R$ 5.000 por solicitação: encarregado do contrato.
- De R$ 5.000,01 a R$ 20.000: gerente regional.
- Acima de R$ 20.000: diretoria de operações.

## 4. Materiais fora do anexo do contrato
Material não previsto no Anexo I do contrato exige aprovação do gestor do cliente antes da compra, quando o contrato prevê repasse. Sem aprovação, o custo fica com a {EMPRESA}.

## 5. Reajuste de fornecedores
Reajustes de tabela acima de 8% exigem renegociação ou nova cotação antes de serem aceitos.
""", encoding="utf-8")

    (DOCS / "politicas" / "regras_de_resultado.md").write_text(f"""# Regras de resultado do contrato — {EMPRESA}

Documento fictício, criado para fins de estudo.

## A conta do contrato
- Faturamento real = faturamento contratado (cláusula 4) + reajuste (índice do contrato, a partir do mês de aniversário) − glosa (desconto por nível de serviço, cláusula 6).
- Lucro do contrato = faturamento real − impostos sobre o faturamento (ISS + PIS/COFINS) − custo de mão de obra (salários e encargos, VR, VA, transporte e cobertura de faltas) − custo de materiais (notas fiscais do mês: materiais de limpeza, uniformes, EPIs, ferramentas e utensílios, e outros).
- Na conta, materiais de limpeza são químicos e descartáveis; ferramentas e utensílios são rodos, vassouras, mops, baldes, panos, esponjas e fibras; outros são copa, manutenção predial e jardinagem.
- Lucro real = lucro do contrato − despesas da sede (4,5% do faturamento real, rateio de administração, comercial, RH e TI).
- Lucro real % = lucro real ÷ faturamento real. É o que o contrato realmente deixa na empresa.

## Meta de lucro
Cada contrato tem a sua meta de lucro real (depois de impostos e sede), em % do faturamento, definida no Anexo II. Em reais, a meta do mês é esse percentual sobre o faturamento contratado mais o reajuste (sem descontar glosa: glosa é perda, não muda a meta). Bateu a meta quando o lucro real do mês é igual ou maior que a meta do mês.

## Impostos e despesas da sede
Impostos sobre o faturamento: ISS da cidade do contrato (de 2% a 5%, no Anexo II) e PIS/COFINS não cumulativo de 9,25%, que fica em cerca de 5,5% depois dos créditos de insumos. Despesas da sede: 4,5% do faturamento real, rateio de administração, comercial, RH e TI.

## Ticket médio real e custo por posto
Ticket médio real = faturamento real ÷ postos ativos no fim do mês. Custo por posto = custo de mão de obra ÷ postos ativos. Quando o ticket cai e o custo por posto não cai, o contrato perde lucro.

## Reajuste
Em 2026 os índices aplicados foram IPCA 4,6%, IGP-M 3,2% e INPC 4,4%, a partir do mês de reajuste de cada contrato.

## Cada contrato tem as suas regras
Salários, adicionais, fator de encargos, custo de cobertura de faltas e meta de lucro estão no Anexo II de cada contrato (planilha de formação de preço). A regra de glosa está na cláusula 6. Para analisar um contrato, leia sempre o contrato dele: as regras abaixo são só o método.

## Mão de obra
Salário do posto (salário base do contrato mais adicionais) multiplicado pelo fator de encargos do contrato, mais os benefícios por cargo do Anexo II (VR, VA e transporte), vezes os ativos no fim do mês. Os salários base partem do piso da regional (Nordeste 10% abaixo do Sudeste, Sul 4% acima, Centro-Oeste 2% abaixo) e variam pelo que foi negociado em cada contrato. Adicionais comuns: insalubridade em hospitais, periculosidade para técnicos em indústrias e centros logísticos, gratificação de função para encarregados.

## Benefícios
VR, VA e transporte variam por contrato e por cargo. O vale-refeição (VR) é pago por dia trabalhado: parte da convenção coletiva de cada regional e pode ter valor maior negociado, diferença para liderança e coparticipação do empregado de até 20%. O vale-alimentação (VA) é um valor mensal fixo, que só parte dos contratos paga. No vale-transporte, o empregado paga até 6% do salário base e a empresa paga o resto. Contratos com ônibus fretado não pagam vale-transporte. Porteiros em escala 12x36 recebem cerca de 15 dias de benefício por mês.

## Estoque não é custo do mês
O estoque no almoxarifado do contrato é ativo da empresa: o custo entra no resultado pela nota fiscal da compra. Estoque alto não reduz o lucro do mês, mas prende capital e é sinal de compra mal dimensionada.

## Cobertura de faltas
Cada falta ou atestado é coberto por volante ou hora extra. O custo é a diária do salário médio do contrato com o adicional previsto no Anexo II (50% ou 100%). Atrasos não geram custo de cobertura.

## Modelos de glosa de SLA
- Modelo A: 2% do faturamento do mês depois de dois meses seguidos abaixo da meta.
- Modelo B: escalonada, 1% por ponto percentual abaixo da meta, até 5%, já no primeiro mês.
- Modelo C: 3% depois de três meses seguidos abaixo da meta.
- Modelo D: sem glosa financeira; três meses abaixo da meta permitem rescisão.

## Faixas de referência
A primeira pergunta é sempre se o contrato bateu a meta de lucro dele. Em termos gerais, lucro real acima de 8% do faturamento: saudável. Entre 3% e 8%: atenção. Abaixo de 3%: crítico, exige plano de ação do gerente regional. Lucro negativo é prejuízo e vai para a diretoria.

## Mudança de escopo
Ampliação ou redução de postos deve vir com termo aditivo que revise o faturamento. Sem aditivo, o faturamento fica igual e o lucro absorve a diferença, para cima ou para baixo; o ticket médio por posto mostra isso na hora.
""", encoding="utf-8")

    (DOCS / "politicas" / "manual_operacional.md").write_text(f"""# Manual operacional — {EMPRESA}

Documento fictício, criado para fins de estudo.

## Kit de admissão
Todo profissional admitido recebe 3 camisas polo, 2 calças de brim (quando o cargo usa) e 1 par de botas de segurança. Admissões em massa elevam o custo de uniformes e EPIs no mês da entrada.

## Troca de uniformes
Camisa polo a cada 3 meses, calça de brim a cada 6 meses, blazer de recepção a cada 12 meses.

## Consumo de químicos
Hospitais consomem de 60% a 80% mais químicos por profissional que escritórios, por causa dos protocolos de desinfecção. Shoppings consomem cerca de 25% a mais, pelo fluxo de público.

## Absenteísmo
Taxa de referência: até 0,40 ausência por profissional por mês. Acima disso o encarregado deve acionar a cobertura volante e avisar o gerente regional. Absenteísmo alto costuma derrubar o percentual de chamados no prazo.

## Estoque no contrato
Só contratos com almoxarifado no local (cláusula 8) guardam estoque. Limites:
- Materiais: até 1,5 mês de consumo. Cobertura = estoque de materiais ÷ compra média mensal de materiais dos últimos três meses.
- Uniformes e EPIs: reserva de até 10% do quadro ativo, para reposição e admissões.
- Equipamentos: uma unidade de reserva técnica por tipo. Equipamento parado sem uso por mais de 60 dias deve ser remanejado para outro contrato ou devolvido à base regional.
Inventário no último dia útil do mês, conferido pelo encarregado.

## Indicadores acompanhados
Custo de materiais por profissional ativo, percentual de chamados no prazo, satisfação do cliente (1 a 5) e realizado contra previsto por categoria.
""", encoding="utf-8")


# ---------------------------------------------------------------- gabarito
def gabarito(contratos, nf, quadro, ocorr, indic, func, fin, estoque, beneficios):
    prod_cat = {p[0]: CAT_GRUPO[p[2]] for p in PRODUTOS}
    nf = nf.assign(mes=nf["data_emissao"].str[:7], categoria=nf["produto_id"].map(prod_cat))
    mat = nf[nf["categoria"] == "Materiais de limpeza"]
    rec, ant = ["2026-08", "2026-09", "2026-10"], ["2026-05", "2026-06", "2026-07"]
    ma =mat[mat["mes"].isin(ant)].groupby("contrato_id")["valor_total"].sum() / 3
    mr = mat[mat["mes"].isin(rec)].groupby("contrato_id")["valor_total"].sum() / 3
    var = (mr - ma).sort_values(ascending=False)
    pct = ((mr / ma - 1) * 100).round(1)
    nome = contratos.set_index("contrato_id")["cliente"]
    top3 = [dict(contrato_id=c, cliente=nome[c], variacao_mensal=round(float(var[c]), 2),
                 variacao_pct=float(pct[c])) for c in var.index[:3]]
    out = nf[nf["mes"] == "2026-10"]
    forn_c1 = nf[nf["contrato_id"] == "C001"].groupby("fornecedor_id")["valor_total"].sum().sort_values()
    q10 = quadro[quadro["mes"] == "2026-10"].groupby("contrato_id")["ativos"].sum()
    ind = indic.set_index(["contrato_id", "mes"])
    g = {
        "aviso": "Dados fictícios. Os valores abaixo são calculados a partir dos CSVs gerados.",
        "periodo": {"inicio": str(MESES[0]), "fim": str(MESES[-1]), "corte": CORTE.isoformat(),
                    "mes_incompleto": "2026-11"},
        "historias": [
            {"id": "H1", "contrato_id": "C001", "cliente": nome["C001"],
             "fato": "Ala nova em set/2026: +14 auxiliares de limpeza e ~5% a mais de químicos e descartáveis por pessoa.",
             "evidencias": ["pessoas: ativos sobem em set/2026", "explicar_variacao: efeito quantidade",
                            "contrato: ampliação de postos exige termo aditivo (cláusula 3)"]},
            {"id": "H2", "contrato_id": "C002", "cliente": nome["C002"],
             "fato": "Desde ago/2026 compra P040 (desinfetante hospitalar de alto nível), fora do Anexo I, do fornecedor F15.",
             "evidencias": ["explicar_variacao: item novo P040", "contrato C002: P040 não está no Anexo I",
                            "política de compras: item 4"]},
            {"id": "H3", "fornecedor_id": "F02", "produto_id": "P008",
             "fato": "Brilho Sul reajustou o papel toalha em 15% em ago/2026, acima do limite de 8% da política.",
             "evidencias": ["explicar_variacao: efeito preço em P008", "política de compras: item 5"]},
            {"id": "H4", "contrato_id": "C004", "cliente": nome["C004"],
             "fato": "Desde set/2026 cerca de 45% das notas não têm solicitação de compra.",
             "evidencias": ["notas_fiscais.solicitacao_id vazio", "política de compras: item 1"]},
            {"id": "H5", "contrato_id": "C005", "cliente": nome["C005"],
             "fato": "Devolveu dois andares: 24 desligamentos em 01/08/2026 e queda de custo a partir de ago/2026."},
            {"id": "H6", "contrato_id": "C003", "cliente": nome["C003"],
             "fato": "Absenteísmo triplica a partir de jul/2026 e o percentual de chamados no prazo cai abaixo da meta.",
             "evidencias": ["ocorrencias por mês", "indicadores.pct_no_prazo", "manual: absenteísmo"]},
        ],
        "historias_financeiras": [
            {"id": "M1", "contrato_id": "C001", "cliente": nome["C001"],
             "fato": "Contrato com meta de lucro baixa (3%). Os 14 auxiliares da ala nova entraram sem termo aditivo: o faturamento ficou igual e o lucro real caiu de cerca de 5% para cerca de -3,7% (prejuízo) em out/2026. Não bate a meta desde set/2026.",
             "evidencias": ["resultado_contrato: custo de mão de obra sobe em set/2026, faturamento estável", "contrato C001: cláusula 3 e Anexo II", "regras de resultado: mudança de escopo"]},
            {"id": "M2", "contrato_id": "C003", "cliente": nome["C003"],
             "fato": "O absenteísmo triplicou: a cobertura de faltas (adicional de 100% no Anexo II) sobe e a glosa escalonada do modelo B bate no teto de 5% a partir de jul/2026; o lucro real cai de cerca de 11,5% para cerca de 5,3% e o contrato deixa de bater a meta de 7% desde jul/2026.",
             "evidencias": ["resultado_contrato: cobertura de faltas e glosa", "contrato C003: cláusula 6 (modelo B) e Anexo II"]},
            {"id": "M3", "contrato_id": "C005", "cliente": nome["C005"],
             "fato": "Depois da devolução dos andares o faturamento não foi revisto: o lucro real salta de cerca de 11% (meta 8%) para cerca de 34%, com risco de o cliente pedir revisão do valor.",
             "evidencias": ["resultado_contrato: custo de mão de obra cai em ago/2026, faturamento igual", "regras de resultado: mudança de escopo"]},
        ],
        "historias_estoque_rh": [
            {"id": "H7", "contrato_id": "C005", "cliente": nome["C005"],
             "fato": "Os equipamentos dos andares devolvidos voltaram para o almoxarifado em 01/08/2026 e ficaram parados "
                     "(2 lavadoras de piso, 3 enceradeiras, 2 aspiradores e 3 carrinhos): passa de 60 dias, a política manda remanejar. "
                     "O nível de materiais também não foi ajustado ao quadro menor e passa de 1,5 mês de consumo.",
             "valor_parado_out_2026": round(float(estoque[(estoque["mes"] == "2026-10") & (estoque["contrato_id"] == "C005")
                                                          & (estoque["situacao"] == "Parado")]["valor_total"].sum()), 2),
             "evidencias": ["estoque_contrato C005: equipamentos parados desde 01/08/2026", "manual operacional: estoque no contrato"]},
        ],
        "estoque_out_2026": {"valor_total": round(float(estoque[estoque["mes"] == "2026-10"]["valor_total"].sum()), 2),
                             "contratos_com_almoxarifado": int((contratos["almoxarifado_local"] == "Sim").sum())},
        "beneficios": {"contratos_com_fretado": sorted(contratos[contratos["transporte"] == "Fretado"]["contrato_id"].tolist())},
        "lucro_pct_out_2026": {r.contrato_id: round(r.lucro_pct, 1) for r in fin[fin["mes"] == "2026-10"].itertuples()},
        "top3_aumento_materiais_ago_out_vs_mai_jul": top3,
        "numeros": {
            "contratos": int(len(contratos)),
            "funcionarios_cadastrados": int(len(func)),
            "ativos_fim_out_2026": int(q10.sum()),
            "ativos_C001_fim_ago_2026": int(quadro[(quadro["mes"] == "2026-08") & (quadro["contrato_id"] == "C001")]["ativos"].sum()),
            "ativos_C001_fim_out_2026": int(q10.get("C001", 0)),
            "valor_nf_total": round(float(nf["valor_total"].sum()), 2),
            "valor_nf_out_2026": round(float(out["valor_total"].sum()), 2),
            "maior_fornecedor_C001": forn_c1.index[-1],
            "pct_no_prazo_C003_jun_2026": float(ind.loc[("C003", "2026-06"), "pct_no_prazo"]),
            "pct_no_prazo_C003_out_2026": float(ind.loc[("C003", "2026-10"), "pct_no_prazo"]),
            "nf_sem_solicitacao_C004_set_out_2026": int(nf[(nf["contrato_id"] == "C004") & nf["mes"].isin(["2026-09", "2026-10"])
                                                          & nf["solicitacao_id"].isna()].shape[0]),
        },
    }
    return g


def main():
    DADOS.mkdir(exist_ok=True)
    contratos = gerar_contratos()
    contratos, salarios, beneficios = precificar(contratos, gerar_orcamento(contratos))
    func = gerar_funcionarios(contratos)
    quadro = quadro_mensal(func)
    nf, sols, tabela = gerar_compras(contratos, quadro)
    orc = gerar_orcamento(contratos)
    ocorr = gerar_ocorrencias(func)
    indic = gerar_indicadores(contratos, ocorr, quadro)
    chamados = emp.chamados(contratos, indic, MESES, CORTE)
    indic = emp.ajustar_indicadores(indic, chamados)   # SLA = contagem real dos chamados
    postos_prev = {(c.contrato_id, cg): n for c in contratos.itertuples()
                   for cg, n in postos_do_contrato(c).items()}
    colab = rh.colaboradores(func, contratos, salarios, beneficios, MESES, CORTE)
    ponto = rh.ponto(colab, ocorr, MESES, CORTE)
    adms, desl, resc, turn = rh.movimentacao(colab, contratos, postos_prev, MESES, CORTE)
    cob = rh.cobertura(colab, ocorr, contratos, salarios, MESES)
    fin, contratos = gerar_financeiro(contratos, salarios, beneficios, quadro, nf, ocorr, indic, ponto, resc, cob)
    folha = rh.folha(quadro, contratos, salarios, beneficios, ponto, resc, cob, MESES, CORTE)
    headc = rh.headcount(quadro, contratos, postos_prev, colab, MESES, CORTE)
    estoque, almox = gerar_estoque(contratos, quadro, nf, tabela)
    contratos = contratos.merge(almox, on="contrato_id")
    produtos = pd.DataFrame([dict(produto_id=p[0], descricao=p[1], subcategoria=p[2], categoria=CAT_GRUPO[p[2]],
                                  unidade=p[3], fornecedor_homologado=p[5]) for p in PRODUTOS])
    fornecedores = pd.DataFrame(FORNECEDORES, columns=["fornecedor_id", "razao_social"])

    # ---- demais áreas, derivadas do núcleo
    escalas = emp.escalas(contratos, postos_prev)
    inspec = emp.inspecoes(contratos, indic, MESES, CORTE)
    postos_ct = pd.DataFrame([dict(contrato_id=c, cargo=g, postos_previstos=n)
                              for (c, g), n in sorted(postos_prev.items())])
    nfs = emp.notas_servico(contratos, fin, CORTE)
    receber = emp.contas_receber(nfs, contratos, CORTE)
    sede = emp.despesas_sede(fin, MESES)
    dre = emp.dre(fin, MESES)
    imp = emp.impostos(fin, contratos)
    invent = emp.inventario(estoque, contratos, CORTE)
    cot = emp.cotacoes(tabela, produtos, fornecedores, MESES)
    ctf = emp.contratos_fornecedores(fornecedores, produtos, CORTE)
    adit = emp.aditivos(contratos, fin, CORTE)
    reaj = emp.reajustes(contratos, fin)
    contratos = emp.definir_prazos(contratos)
    renov = emp.ciclos_renovacao(contratos, CORTE)
    organo = emp.organograma(contratos)
    regio = emp.regionais(contratos, colab)

    ferias = rh.ferias(colab, CORTE)
    aso = rh.asos(colab, CORTE)
    trein = rh.treinamentos(colab, CORTE)
    epi = rh.ficha_epi(colab, produtos, CORTE)

    for nome, df in [("contratos", contratos), ("notas_fiscais", nf),
                     ("colaboradores", colab), ("ponto_mensal", ponto), ("headcount_mensal", headc),
                     ("admissoes", adms), ("desligamentos", desl), ("rescisoes", resc),
                     ("turnover_mensal", turn), ("folha_mensal", folha), ("ferias", ferias),
                     ("asos", aso), ("treinamentos", trein), ("ficha_epi", epi),
                     ("chamados", chamados), ("escalas", escalas), ("inspecoes_qualidade", inspec),
                     ("postos_contrato", postos_ct), ("notas_servico", nfs), ("contas_receber", receber),
                     ("despesas_sede", sede), ("dre_mensal", dre), ("impostos_mensais", imp),
                     ("inventario_mensal", invent), ("cotacoes", cot), ("contratos_fornecedores", ctf),
                     ("aditivos", adit), ("reajustes", reaj), ("ciclos_renovacao", renov),
                     ("organograma", organo), ("regionais", regio),
                     ("solicitacoes", sols), ("tabela_precos", tabela), ("orcamento", orc),
                     ("ocorrencias", ocorr), ("indicadores", indic), ("financeiro", fin), ("salarios", salarios), ("beneficios", beneficios), ("estoque", estoque), ("produtos", produtos),
                     ("fornecedores", fornecedores)]:
        df.to_csv(DADOS / f"{nome}.csv", index=False, encoding="utf-8")
        print(f"{nome:15s} {len(df):>8,} linhas")
    documentos(contratos, salarios, beneficios)
    g = gabarito(contratos, nf, quadro, ocorr, indic, func, fin, estoque, beneficios)
    (RAIZ / "avaliacao").mkdir(exist_ok=True)
    (RAIZ / "avaliacao" / "gabarito.json").write_text(json.dumps(g, ensure_ascii=False, indent=2), encoding="utf-8")
    org.organizar(RAIZ)
    base = RAIZ / "empresa"
    docar.corporativo(base, organo, regio)
    docar.comercial(base, contratos, adit)
    docar.rh(base, contratos, salarios, beneficios, colab, VR_CCT, PISO_REGIONAL, TARIFA, INDICE)
    docar.suprimentos(base)
    docar.operacoes(base)
    docar.controladoria(base, contratos, fin, (min(ISS.values()), max(ISS.values())), PIS_COFINS, SEDE)
    org.atualizar_readmes(RAIZ)
    print("\nTop 3 aumento de materiais (ago-out × mai-jul):")
    for t in g["top3_aumento_materiais_ago_out_vs_mai_jul"]:
        print(f"  {t['contrato_id']} {t['cliente']}: R$ {t['variacao_mensal']:,.2f}/mês ({t['variacao_pct']:+.1f}%)")


if __name__ == "__main__":
    main()
