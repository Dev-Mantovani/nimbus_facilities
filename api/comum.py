"""
comum.py — peças que os dois sistemas fictícios (Operacional e RH) compartilham: carga dos CSVs, chave de API,
paginação, filtros e as rotas genéricas (áreas, tabelas e documentos).
"""
import os
from contextlib import asynccontextmanager
from pathlib import Path

import pandas as pd
from fastapi import Depends, FastAPI, Header, HTTPException, Query
from fastapi.responses import PlainTextResponse

DADOS = Path(__file__).resolve().parent.parent / "empresa"   # uma pasta por área
Pagina = Query(1, ge=1)
PorPagina = Query(1000, ge=1, le=5000)


def paginar(df, pagina, por_pagina):
    total = len(df)
    ini = (pagina - 1) * por_pagina
    return {"pagina": pagina, "por_pagina": por_pagina, "total": total,
            "paginas": (total + por_pagina - 1) // por_pagina,
            "itens": df.iloc[ini:ini + por_pagina].to_dict(orient="records")}


def filtrar(df, **filtros):
    for col, valor in filtros.items():
        if valor is not None:
            df = df[df[col] == valor]
    return df


def periodo(df, coluna, inicio, fim):
    if inicio:
        df = df[df[coluna] >= inicio]
    if fim:
        df = df[df[coluna] <= fim]
    return df


class Servico:
    """Um sistema fictício: serve as tabelas e os documentos de UMA área, com a própria chave de API."""

    def __init__(self, titulo, descricao, area, var_chave, chave_padrao, nome_modulo):
        self.area = area
        self.chave = os.environ.get(var_chave, chave_padrao)
        self.tabelas = {}
        servico = self

        @asynccontextmanager
        async def ciclo_de_vida(app):
            """Carrega os CSVs da área em memória quando a API sobe."""
            for arq in sorted((DADOS / area).glob("dados/*.csv")):
                df = pd.read_csv(arq, dtype={"solicitacao_id": "string"})
                servico.tabelas[arq.stem] = df.astype(object).where(df.notna(), None)   # NaN vira null no JSON
            yield

        self.app = FastAPI(lifespan=ciclo_de_vida, title=titulo, description=descricao, version="1.0.0")

        def autenticar(x_api_key: str = Header(..., description=f"Chave de acesso. Padrão: {chave_padrao}")):
            if x_api_key != servico.chave:
                raise HTTPException(status_code=401, detail="Chave de API inválida")

        self.seguro = [Depends(autenticar)]
        app, seguro = self.app, self.seguro

        @app.get("/", tags=["info"])
        def info():
            return {"sistema": nome_modulo, "empresa": "Nimbus Facilities (fictícia)",
                    "tabelas": {k: len(v) for k, v in servico.tabelas.items()}, "docs": "/docs"}

        @app.get("/tabelas/{nome}", tags=["Base"], dependencies=seguro)
        def tabela_generica(nome: str, contrato_id: str | None = None, mes: str | None = None,
                            pagina: int = Query(1, ge=1), por_pagina: int = Query(500, ge=1, le=5000)):
            """Qualquer tabela do sistema, com filtro por contrato e mês quando a tabela tiver essas colunas."""
            return paginar(filtrar(servico.tabela(nome), contrato_id=contrato_id, mes=mes), pagina, por_pagina)

        @app.get("/arvore/{area}", tags=["Documentos"], dependencies=seguro)
        def arvore(area: str):
            """Procedimentos, políticas e o README da área, com o caminho completo."""
            base = servico.base(area)
            arqs = [base / "README.md", *sorted((base / "documentos").rglob("*.md"))]
            return [p.relative_to(base).as_posix() for p in arqs if p.is_file()]

        @app.get("/documento/{area}/{caminho:path}", tags=["Documentos"], dependencies=seguro)
        def documento(area: str, caminho: str):
            """Conteúdo de um documento da área."""
            base = servico.base(area)
            alvo = (base / caminho).resolve()
            if base not in alvo.parents or alvo.suffix != ".md" or not alvo.is_file() \
                    or alvo.relative_to(base).parts[0] not in ("documentos", "README.md"):
                raise HTTPException(404, "Documento não encontrado")
            return PlainTextResponse(alvo.read_text(encoding="utf-8"))

    def tabela(self, nome):
        if nome not in self.tabelas:
            raise HTTPException(503, f"Tabela {nome} não carregada. Rode gerador/gerar_dados.py antes.")
        return self.tabelas[nome]

    def base(self, area):
        if area != self.area:
            raise HTTPException(404, "Esta área não fica neste sistema (veja o Operacional, o sistema de RH ou o servidor de arquivos).")
        return (DADOS / area).resolve()
