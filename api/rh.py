"""
rh.py — sistema de RH e Departamento Pessoal fictício da Nimbus Facilities, exposto como API REST.

É um sistema separado do Operacional: guarda colaboradores, ponto, folha, férias, ASO, treinamentos,
admissões, desligamentos e rescisões.

Rodar:   uvicorn api.rh:app --port 8200
Docs:    http://127.0.0.1:8200/docs
Chave:   envie o cabeçalho  X-API-Key: demo-rh  (ou defina NIMBUS_RH_KEY)
"""
from api.comum import Pagina, PorPagina, Servico, filtrar, paginar, periodo

S = Servico("Nimbus Facilities — Sistema de RH e Departamento Pessoal (fictício)",
            "API de estudo com dados 100% fictícios: colaboradores, ponto, folha, férias, ASO, treinamentos, movimentação e rescisões.",
            "20_rh", "NIMBUS_RH_KEY", "demo-rh", "Sistema de RH e Departamento Pessoal")
app, seguro, tabela = S.app, S.seguro, S.tabela

@app.get("/funcionarios", tags=["RH"], dependencies=seguro)
def funcionarios(contrato_id: str | None = None, situacao: str | None = None,
                 pagina: int = Pagina, por_pagina: int = PorPagina):
    df = filtrar(tabela("colaboradores"), contrato_id=contrato_id, situacao=situacao)
    return paginar(df, pagina, por_pagina)

@app.get("/ocorrencias", tags=["RH"], dependencies=seguro)
def ocorrencias(contrato_id: str | None = None, tipo: str | None = None,
                data_inicio: str | None = None, data_fim: str | None = None,
                pagina: int = Pagina, por_pagina: int = PorPagina):
    df = filtrar(tabela("ocorrencias"), contrato_id=contrato_id, tipo=tipo)
    return paginar(periodo(df, "data", data_inicio, data_fim), pagina, por_pagina)

@app.get("/salarios", tags=["RH"], dependencies=seguro)
def salarios(contrato_id: str | None = None):
    """Salários por posto de cada contrato (Anexo II): base, adicional e salário do posto."""
    return filtrar(tabela("salarios"), contrato_id=contrato_id).to_dict(orient="records")

@app.get("/beneficios", tags=["RH"], dependencies=seguro)
def beneficios(contrato_id: str | None = None, cargo: str | None = None):
    """VA e transporte por cargo de cada contrato (Anexo II): VA/dia, dias, coparticipação, cesta,
    vale-transporte com o desconto de 6%, fretado ou ajuda de combustível e o custo mensal da empresa por posto."""
    return filtrar(tabela("beneficios"), contrato_id=contrato_id, cargo=cargo).to_dict(orient="records")
