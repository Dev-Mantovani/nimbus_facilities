"""Exporta lab/origens.json: o que cada origem (Operacional e servidor de arquivos) oferece, com amostra real das primeiras linhas."""
import json
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
EMP = RAIZ / "empresa"
NOMES = {"00_corporativo": "Corporativo", "10_comercial_contratos": "Comercial e Contratos", "20_rh": "RH e Departamento Pessoal",
         "30_suprimentos": "Suprimentos e PCM", "40_operacoes": "Operação", "50_controladoria": "Controladoria"}
ROTAS_OP = {"fornecedores": "/fornecedores", "produtos": "/produtos", "tabela_precos": "/tabela-precos", "notas_fiscais": "/notas-fiscais",
             "solicitacoes": "/solicitacoes", "colaboradores": "/funcionarios", "ocorrencias": "/ocorrencias", "anexo_materiais": "/anexo-materiais",
             "salarios": "/salarios", "beneficios": "/beneficios", "estoque": "/estoque"}


def tabelas(areas):
    saida = []
    for area in areas:
        for arq in sorted((EMP / area / "dados").glob("*.csv")):
            df = pd.read_csv(arq)
            amostra = df.head(4).astype(object).where(df.head(4).notna(), "").astype(str).values.tolist()
            saida.append({"area": area, "nome_area": NOMES[area], "tabela": arq.stem, "arquivo": f"{area}/dados/{arq.name}",
                          "linhas": len(df), "colunas": list(df.columns), "amostra": amostra,
                          "rota": ROTAS_OP.get(arq.stem, f"/tabelas/{arq.stem}")})
    return saida


def documentos(areas):
    return {a: len(list((EMP / a / "documentos").rglob("*.md"))) for a in areas}


op = ("30_suprimentos",); rh = ("20_rh",); srv = ("00_corporativo", "10_comercial_contratos", "40_operacoes", "50_controladoria")
out = {"operacional": {"nome": "API do Operacional", "areas": [NOMES[a] for a in op], "docs": "http://127.0.0.1:8000/docs", "base": "http://127.0.0.1:8000",
               "acesso": "cabeçalho X-API-Key: demo-nimbus", "tabelas": tabelas(op), "documentos": documentos(op)},
       "rh": {"nome": "API do Sistema de RH", "areas": [NOMES[a] for a in rh], "docs": "http://127.0.0.1:8200/docs", "base": "http://127.0.0.1:8200",
              "acesso": "cabeçalho X-API-Key: demo-rh", "tabelas": tabelas(rh), "documentos": documentos(rh)},
       "servidor": {"nome": "Servidor de arquivos", "areas": [NOMES[a] for a in srv], "docs": "http://127.0.0.1:8100/docs", "base": "http://127.0.0.1:8100",
                    "acesso": "usuário diretoria · senha nimbus-arquivos", "tabelas": tabelas(srv), "documentos": documentos(srv)}}
(RAIZ / "lab" / "origens.json").write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
print("origens.json:", round((RAIZ / "lab" / "origens.json").stat().st_size / 1024), "KB")
