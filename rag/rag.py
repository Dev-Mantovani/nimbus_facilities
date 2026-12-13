"""
rag.py — RAG feito à mão sobre contratos, políticas e manuais da Nimbus.

Uso:
  python rag/rag.py indexar                      # usa embeddings (modo semântico)
  python rag/rag.py indexar --lexico             # usa TF-IDF (sem baixar modelo)
  python rag/rag.py buscar "índice de reajuste do Hospital Vida"
  python rag/rag.py buscar "materiais fora do anexo" --contrato C002

Dois modos de busca, para você comparar:
  semântico = embeddings multilíngues (acha sinônimos, entende o sentido)
  léxico    = TF-IDF (acha palavras exatas, como códigos e nomes próprios)
"""
import json
import pickle
import re
import sys
import os
from pathlib import Path

import numpy as np

RAIZ = Path(__file__).resolve().parent.parent
DOCS = RAIZ / "empresa"   # documentos e README de cada área
INDICE = RAIZ / "indice"
MODELO = "paraphrase-multilingual-MiniLM-L12-v2"
TAMANHO_MAX = 1200   # caracteres por pedaço
K = 4


# ------------------------------------------------------------ passo 1: ler e quebrar
OPERACIONAL = os.environ.get("NIMBUS_API_URL", "http://127.0.0.1:8000")
ARQUIVOS = os.environ.get("NIMBUS_ARQ_URL", "http://127.0.0.1:8100")
CHAVE = {"X-API-Key": os.environ.get("NIMBUS_API_KEY", "demo-nimbus")}
RH = os.environ.get("NIMBUS_RH_URL", "http://127.0.0.1:8200")
CHAVE_RH = {"X-API-Key": os.environ.get("NIMBUS_RH_KEY", "demo-rh")}
LOGIN = (os.environ.get("NIMBUS_ARQ_USUARIO", "diretoria"), os.environ.get("NIMBUS_ARQ_SENHA", "nimbus-arquivos"))
AREAS_OP = ("30_suprimentos",)
AREAS_RH = ("20_rh",)
AREAS_SERVIDOR = ("00_corporativo", "10_comercial_contratos", "40_operacoes", "50_controladoria")


def _documentos_das_origens():
    """Baixa os documentos de onde eles ficam: Suprimentos no Operacional, RH no sistema de RH, as demais áreas no servidor de arquivos.
    Devolve None se algum serviço não estiver no ar (aí lemos da pasta local)."""
    import httpx
    docs = []
    try:
        with httpx.Client(base_url=OPERACIONAL, headers=CHAVE, timeout=30) as op, \
                httpx.Client(base_url=RH, headers=CHAVE_RH, timeout=30) as rh, \
                httpx.Client(base_url=ARQUIVOS, auth=LOGIN, timeout=30) as srv:
            for area in AREAS_OP:
                for cam in op.get(f"/arvore/{area}").raise_for_status().json():
                    docs.append((RAIZ / "empresa" / area / cam, op.get(f"/documento/{area}/{cam}").raise_for_status().text))
            for area in AREAS_RH:
                for cam in rh.get(f"/arvore/{area}").raise_for_status().json():
                    docs.append((RAIZ / "empresa" / area / cam, rh.get(f"/documento/{area}/{cam}").raise_for_status().text))
            for area in AREAS_SERVIDOR:
                for cam in srv.get(f"/arvore/{area}").raise_for_status().json():
                    docs.append((RAIZ / "empresa" / area / cam, srv.get(f"/arquivo/{area}/{cam}").raise_for_status().text))
    except httpx.HTTPError:
        return None
    return docs


def ler_documentos():
    """Lê os documentos das origens (Operacional, sistema de RH e servidor de arquivos); sem os serviços, cai para a pasta empresa/."""
    docs = _documentos_das_origens()
    if docs is not None:
        print(f"  {len(docs)} documentos baixados das origens (Operacional, sistema de RH e servidor de arquivos)")
        yield from sorted(docs, key=lambda d: str(d[0]))
        return
    print("  Operacional, sistema de RH ou servidor de arquivos fora do ar: lendo a pasta empresa/ local")
    for arq in sorted(DOCS.rglob("*")):
        if arq.suffix == ".md":
            yield arq, arq.read_text(encoding="utf-8")
        elif arq.suffix == ".pdf":
            from pypdf import PdfReader
            yield arq, "\n\n".join(p.extract_text() or "" for p in PdfReader(arq).pages)


def quebrar(texto, arquivo):
    """Um pedaço por seção '## '. O título do documento vai na frente de cada pedaço."""
    titulo = texto.strip().splitlines()[0].lstrip("# ").strip()
    contrato = re.match(r"C\d{3}", arquivo.stem)
    pedacos = []
    for secao in re.split(r"\n(?=## )", texto):
        cab = secao.strip().splitlines()[0].lstrip("# ").strip()
        blocos, atual = [], ""
        for par in secao.split("\n\n"):
            if atual and len(atual) + len(par) > TAMANHO_MAX:
                blocos.append(atual)
                atual = ""
            atual += par + "\n\n"
        blocos.append(atual)
        for b in blocos:
            corpo = "\n".join(b.strip().splitlines()[1:])
            if len(corpo.strip()) >= 60:      # pula pedaços só com título
                pedacos.append({"fonte": str(arquivo.relative_to(RAIZ)), "secao": cab,
                                "contrato_id": contrato.group(0) if contrato else None,
                                "texto": f"[{titulo} > {cab}]\n{b.strip()}"})
    return pedacos


# ------------------------------------------------------------ passo 2: vetorizar
class Semantico:
    nome = "semantico"

    def __init__(self):
        from sentence_transformers import SentenceTransformer
        self.m = SentenceTransformer(MODELO)

    def ajustar(self, textos):
        return self.vetorizar(textos)

    def vetorizar(self, textos):
        return self.m.encode(textos, normalize_embeddings=True)


class Lexico:
    nome = "lexico"

    def __init__(self, vetorizador=None):
        from sklearn.feature_extraction.text import TfidfVectorizer
        self.v = vetorizador or TfidfVectorizer(strip_accents="unicode", lowercase=True,
                                                ngram_range=(1, 2), sublinear_tf=True)

    def ajustar(self, textos):
        return self.v.fit_transform(textos).toarray().astype(np.float32)

    def vetorizar(self, textos):
        return self.v.transform(textos).toarray().astype(np.float32)


def indexar(lexico=False):
    pedacos = [p for arq, txt in ler_documentos() for p in quebrar(txt, arq)]
    motor = None
    if not lexico:
        try:
            motor = Semantico()
        except Exception as e:  # sem internet para baixar o modelo, por exemplo
            print(f"Modelo semântico indisponível ({type(e).__name__}). Usando o modo léxico.")
    motor = motor or Lexico()
    vetores = motor.ajustar([p["texto"] for p in pedacos])
    vetores /= np.linalg.norm(vetores, axis=1, keepdims=True) + 1e-9   # cosseno = produto escalar
    INDICE.mkdir(exist_ok=True)
    np.save(INDICE / "vetores.npy", vetores)
    (INDICE / "pedacos.json").write_text(json.dumps(pedacos, ensure_ascii=False), encoding="utf-8")
    (INDICE / "motor.pkl").write_bytes(pickle.dumps(motor.v if motor.nome == "lexico" else "semantico"))
    print(f"{len(pedacos)} pedaços, modo {motor.nome}, matriz {vetores.shape}")


# ------------------------------------------------------------ passo 3: buscar
_cache = {}


def _carregar():
    if not _cache:
        _cache["vetores"] = np.load(INDICE / "vetores.npy")
        _cache["pedacos"] = json.loads((INDICE / "pedacos.json").read_text(encoding="utf-8"))
        salvo = pickle.loads((INDICE / "motor.pkl").read_bytes())
        _cache["motor"] = Semantico() if salvo == "semantico" else Lexico(salvo)
    return _cache


def buscar(pergunta, k=K, contrato_id=None):
    """Os k pedaços mais parecidos com a pergunta. contrato_id filtra por metadado."""
    c = _carregar()
    q = c["motor"].vetorizar([pergunta])[0]
    q /= np.linalg.norm(q) + 1e-9
    notas = c["vetores"] @ q
    if contrato_id:
        # filtro por metadado: só o contrato pedido + documentos gerais (políticas)
        ok = np.array([p["contrato_id"] in (contrato_id, None) for p in c["pedacos"]])
        notas = np.where(ok, notas, -1)
    melhores = np.argsort(-notas)[:k]
    return [{**c["pedacos"][i], "nota": round(float(notas[i]), 3)} for i in melhores]


if __name__ == "__main__":
    args = sys.argv[1:]
    if args[:1] == ["indexar"]:
        indexar(lexico="--lexico" in args)
    elif args[:1] == ["buscar"] and len(args) >= 2:
        contrato = args[args.index("--contrato") + 1] if "--contrato" in args else None
        for t in buscar(args[1], contrato_id=contrato):
            print(f"\n--- {t['nota']:.3f}  {t['fonte']} > {t['secao']}\n{t['texto'][:400]}")
    else:
        print(__doc__)
