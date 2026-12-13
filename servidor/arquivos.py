"""
arquivos.py — servidor de arquivos fictício da Nimbus Facilities.

Simula o servidor de rede onde a empresa guarda as planilhas e os documentos de
Corporativo, Comercial e Contratos, Operação e Controladoria (algo como
\\\\srv-nimbus\\diretoria). Não é um sistema transacional: é pasta com arquivo.
Rodar:   uvicorn servidor.arquivos:app --port 8100
Acesso:  usuário  diretoria   senha  nimbus-arquivos  (ou NIMBUS_ARQ_USUARIO / NIMBUS_ARQ_SENHA)

RH, Departamento Pessoal, Suprimentos e PCM ficam no Operacional (api/app.py), não aqui.
"""
import os
import secrets
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.security import HTTPBasic, HTTPBasicCredentials

RAIZ = Path(__file__).resolve().parent.parent / "empresa"
USUARIO = os.environ.get("NIMBUS_ARQ_USUARIO", "diretoria")
SENHA = os.environ.get("NIMBUS_ARQ_SENHA", "nimbus-arquivos")
COMPARTILHAMENTOS = {"00_corporativo": "Corporativo", "10_comercial_contratos": "Comercial e Contratos",
                     "40_operacoes": "Operação", "50_controladoria": "Controladoria"}

app = FastAPI(title="Nimbus Facilities — servidor de arquivos (fictício)",
              description="Pastas e arquivos de Corporativo, Comercial e Contratos, Operação e Controladoria.",
              version="1.0.0")
basico = HTTPBasic()


def autenticar(c: HTTPBasicCredentials = Depends(basico)):
    ok = secrets.compare_digest(c.username, USUARIO) and secrets.compare_digest(c.password, SENHA)
    if not ok:
        raise HTTPException(401, "Usuário ou senha inválidos", headers={"WWW-Authenticate": "Basic"})


def resolver(area: str, caminho: str = "") -> Path:
    """Caminho dentro de um compartilhamento. Só entram dados/, documentos/ e o README da área."""
    if area not in COMPARTILHAMENTOS:
        raise HTTPException(404, "Compartilhamento não encontrado neste servidor (RH e Suprimentos ficam no Operacional).")
    base = (RAIZ / area).resolve()
    alvo = (base / caminho).resolve()
    topo = alvo.relative_to(base).parts[:1] if alvo != base else ()
    if (alvo != base and base not in alvo.parents) or (topo and topo[0] not in ("dados", "documentos", "README.md")):
        raise HTTPException(404, "Caminho não encontrado")
    return alvo


@app.get("/", dependencies=[Depends(autenticar)], tags=["pastas"])
def compartilhamentos():
    """Lista os compartilhamentos do servidor e quantos arquivos há em cada subpasta."""
    return [{"compartilhamento": a, "nome": n,
             "dados": len(list((RAIZ / a / "dados").glob("*.csv"))),
             "documentos": len(list((RAIZ / a / "documentos").rglob("*.md")))} for a, n in COMPARTILHAMENTOS.items()]


@app.get("/pastas/{area}/{caminho:path}", dependencies=[Depends(autenticar)], tags=["pastas"])
def listar(area: str, caminho: str):
    """Arquivos de uma pasta (dados, documentos ou documentos/contratos)."""
    pasta = resolver(area, caminho)
    if not pasta.is_dir():
        raise HTTPException(404, "Pasta não encontrada")
    return [{"arquivo": p.name, "bytes": p.stat().st_size} for p in sorted(pasta.iterdir()) if p.is_file()]


@app.get("/arvore/{area}", dependencies=[Depends(autenticar)], tags=["pastas"])
def arvore(area: str):
    """Todos os documentos (.md) do compartilhamento, com o caminho completo, mais o README da área."""
    base = resolver(area)
    arqs = [base / "README.md", *sorted((base / "documentos").rglob("*.md"))]
    return [p.relative_to(base).as_posix() for p in arqs if p.is_file()]


@app.get("/arquivo/{area}/{caminho:path}", dependencies=[Depends(autenticar)], tags=["pastas"])
def baixar(area: str, caminho: str):
    """Baixa um arquivo."""
    alvo = resolver(area, caminho)
    if not alvo.is_file():
        raise HTTPException(404, "Arquivo não encontrado")
    return FileResponse(alvo, media_type="text/csv; charset=utf-8" if alvo.suffix == ".csv" else "text/markdown; charset=utf-8")
