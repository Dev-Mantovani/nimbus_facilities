"""
app.py — sistema Operacional fictício da Nimbus Facilities, exposto como API REST.

É o sistema Operacional da empresa e entrega só Suprimentos e PCM. RH e Departamento Pessoal têm
sistema próprio (api/rh.py) e as outras áreas (Corporativo, Comercial e Contratos,
Operação e Controladoria) ficam no servidor de arquivos (servidor/arquivos.py).

Rodar:   uvicorn api.app:app --reload
Docs:    http://127.0.0.1:8000/docs   (Swagger gerado automaticamente)
Chave:   envie o cabeçalho  X-API-Key: demo-nimbus  (ou defina NIMBUS_API_KEY)
"""
from api.comum import Pagina, PorPagina, Query, Servico, filtrar, paginar, periodo

S = Servico("Nimbus Facilities — Operacional fictício (Suprimentos e PCM)",
            "API de estudo com dados 100% fictícios: fornecedores, produtos, tabela de preços, notas fiscais, solicitações, anexo de materiais e estoque.",
            "30_suprimentos", "NIMBUS_API_KEY", "demo-nimbus", "Operacional · Suprimentos e PCM")
app, seguro, tabela = S.app, S.seguro, S.tabela


# ------------------------------------------------------------ Operacional: cadastros




@app.get("/fornecedores", tags=["Operacional"], dependencies=seguro)
def fornecedores():
    return tabela("fornecedores").to_dict(orient="records")


@app.get("/produtos", tags=["Operacional"], dependencies=seguro)
def produtos(categoria: str | None = None):
    return filtrar(tabela("produtos"), categoria=categoria).to_dict(orient="records")


@app.get("/tabela-precos", tags=["Operacional"], dependencies=seguro)
def tabela_precos(mes: str | None = None, fornecedor_id: str | None = None):
    return filtrar(tabela("tabela_precos"), mes=mes, fornecedor_id=fornecedor_id).to_dict(orient="records")


# ------------------------------------------------------------ Operacional: compras
@app.get("/notas-fiscais", tags=["Operacional"], dependencies=seguro)
def notas_fiscais(contrato_id: str | None = None, fornecedor_id: str | None = None,
                  data_inicio: str | None = Query(None, description="AAAA-MM-DD"),
                  data_fim: str | None = Query(None, description="AAAA-MM-DD"),
                  pagina: int = Pagina, por_pagina: int = PorPagina):
    df = filtrar(tabela("notas_fiscais"), contrato_id=contrato_id, fornecedor_id=fornecedor_id)
    return paginar(periodo(df, "data_emissao", data_inicio, data_fim), pagina, por_pagina)


@app.get("/solicitacoes", tags=["Operacional"], dependencies=seguro)
def solicitacoes(contrato_id: str | None = None, status: str | None = None,
                 pagina: int = Pagina, por_pagina: int = PorPagina):
    df = filtrar(tabela("solicitacoes"), contrato_id=contrato_id, status=status)
    return paginar(df, pagina, por_pagina)


# ------------------------------------------------------------ RH




# ------------------------------------------------------------ BI




@app.get("/anexo-materiais", tags=["Operacional"], dependencies=seguro)
def anexo_materiais(contrato_id: str | None = None):
    """Anexo I de cada contrato: quantidade mensal prevista por material."""
    return filtrar(tabela("anexo_materiais"), contrato_id=contrato_id).to_dict(orient="records")






@app.get("/estoque", tags=["Suprimentos"], dependencies=seguro)
def estoque(contrato_id: str | None = None, mes: str | None = None, categoria: str | None = None,
            pagina: int = Pagina, por_pagina: int = PorPagina):
    """Posição de estoque no fim de cada mês nos almoxarifados dos contratos: materiais, uniformes,
    EPIs e equipamentos (reserva técnica ou parado), com quantidade e valor."""
    return paginar(filtrar(tabela("estoque"), contrato_id=contrato_id, mes=mes, categoria=categoria), pagina, por_pagina)
