"""
avaliar.py — dá nota à base, à busca e às ferramentas, contra o gabarito plantado.

O gerador sabe o que "aconteceu" na empresa fictícia (gabarito.json). Este script
confere se cada camada consegue enxergar isso, sem gastar nenhuma chamada de LLM:

  1. Base gerencial: os números batem com os dados de origem?
  2. Busca (RAG): o trecho certo aparece entre os 4 primeiros?
  3. Ferramentas: as histórias aparecem nas saídas que o agente vai ler?

Uso:  python avaliacao/avaliar.py
"""
import json
import re
import sqlite3
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "rag"))
sys.path.insert(0, str(RAIZ / "agente"))
import rag  # noqa: E402
import servidor_mcp as s  # noqa: E402

G = json.loads((RAIZ / "avaliacao" / "gabarito.json").read_text(encoding="utf-8"))
N = G["numeros"]
resultado = {}


def checar(camada, nome, ok, detalhe=""):
    resultado.setdefault(camada, []).append(ok)
    print(f"  {'OK    ' if ok else 'FALHOU'} {nome}{'  | ' + detalhe if detalhe else ''}")


# ------------------------------------------------------------ 1. base
print("\n1. Base gerencial x gabarito")
con = sqlite3.connect(RAIZ / "base.db")
um = lambda sql, *p: con.execute(sql, p).fetchone()[0]
casos = [
    ("contratos", um("SELECT COUNT(*) FROM dim_contrato"), N["contratos"]),
    ("ativos fim out/2026", um("SELECT SUM(ativos) FROM fato_quadro WHERE mes='2026-10'"), N["ativos_fim_out_2026"]),
    ("ativos C001 fim ago/2026", um("SELECT SUM(ativos) FROM fato_quadro WHERE mes='2026-08' AND contrato_id='C001'"),
     N["ativos_C001_fim_ago_2026"]),
    ("ativos C001 fim out/2026", um("SELECT SUM(ativos) FROM fato_quadro WHERE mes='2026-10' AND contrato_id='C001'"),
     N["ativos_C001_fim_out_2026"]),
    ("valor total de NF", round(um("SELECT SUM(valor_total) FROM fato_custos"), 2), N["valor_nf_total"]),
    ("valor de NF out/2026", round(um("SELECT SUM(valor_total) FROM fato_custos WHERE mes='2026-10'"), 2),
     N["valor_nf_out_2026"]),
    ("NF sem solicitação C004 set-out", um("SELECT SUM(sem_solicitacao) FROM fato_custos WHERE contrato_id='C004' "
                                         "AND mes IN ('2026-09','2026-10')"), N["nf_sem_solicitacao_C004_set_out_2026"]),
]
for nome, obtido, esperado in casos:
    checar("base", nome, abs(obtido - esperado) <= abs(esperado) * 0.001, f"base {obtido} | gabarito {esperado}")

# ------------------------------------------------------------ 2. busca
print("\n2. Busca nos documentos (arquivo esperado entre os 4 primeiros trechos)")
buscas = [
    ("Qual o índice de reajuste do contrato do Hospital Vida?", None, "contratos/C002.md", "Cláusula 4"),
    ("O que acontece com materiais fora do anexo?", "C002", "contratos/C002.md", "Cláusula 5"),
    ("Quantos postos de auxiliar de limpeza o Shopping Aurora prevê?", None, "contratos/C001.md", "Cláusula 3"),
    ("Compra sem solicitação é permitida?", None, "politica_de_compras.md", "Solicitação"),
    ("Qual o limite de reajuste aceito de fornecedor?", None, "politica_de_compras.md", "Reajuste"),
    ("Qual a taxa de referência de absenteísmo?", None, "manual_operacional.md", "Absenteísmo"),
    ("Qual a glosa se o SLA ficar abaixo da meta?", "C003", "contratos/C003.md", "Nível de serviço"),
]
for pergunta, contrato, arquivo, secao in buscas:
    trechos = rag.buscar(pergunta, k=4, contrato_id=contrato)
    ok = any(arquivo in t["fonte"] and secao in t["secao"] for t in trechos)
    checar("busca", pergunta, ok, f"top-1: {trechos[0]['fonte'].split('/')[-1]} > {trechos[0]['secao'][:30]}")

# ------------------------------------------------------------ 3. ferramentas
print("\n3. As histórias aparecem nas ferramentas?")
top = [t["contrato_id"] for t in G["top3_aumento_materiais_ago_out_vs_mai_jul"]]
rk = s.ranking_variacao()
altas = rk.split("Maiores quedas")[0]
checar("ferramentas", "H1/H2 ranking: os 3 do gabarito no topo",
       all(c in altas.split("\n", 6)[-1][:1200] for c in top), f"esperado {top}")
checar("ferramentas", "ranking exclui o mês incompleto", "excluído por estar incompleto" in rk)
e1 = s.explicar_variacao("C001")
checar("ferramentas", "H1 Shopping Aurora: quadro sobe em set/2026", "2026-09: 1" in e1 and "(+1" in e1)
e2 = s.explicar_variacao("C002")
checar("ferramentas", "H2 Hospital Vida: P040 aparece como ITEM NOVO", "P040" in e2 and "ITEM NOVO" in e2)
d2 = s.buscar_documentos("anexo de materiais desinfetante hospitalar", "C002")
checar("ferramentas", "H2 contrato C002 traz a cláusula de repasse", "Materiais não listados no Anexo I" in d2)
checar("ferramentas", "H3 papel toalha com efeito preço positivo",
       any("P008" in l and "R$ -" not in l.split("R$")[2] for l in e2.splitlines() if l.startswith("P008")))
e4 = s.explicar_variacao("C004")
checar("ferramentas", "H4 Colégio Horizonte: itens sem solicitação no período",
       int(e4.split("No período recente: ")[1].split(" itens")[0]) > 10)
checar("ferramentas", "H5 Edifício Corporativo Atlântico entre as maiores quedas", "C005" in rk.split("Maiores quedas")[1])
r3 = s.resumo_contrato("C003")
checar("ferramentas", "H6 Indústria Pioneiro: SLA abaixo de 85% em out/2026",
       G["numeros"]["pct_no_prazo_C003_out_2026"] < 85 and str(G["numeros"]["pct_no_prazo_C003_out_2026"]) in r3)

rm = s.ranking_lucro()
piores = rm.split("Maiores distâncias abaixo da meta")[0]
linha_c001 = [l for l in piores.splitlines() if l.startswith("C001")]
checar("ferramentas", "M1 Shopping Aurora entre os piores lucros, com prejuízo e sem bater a meta",
       bool(linha_c001) and "R$ -" in linha_c001[0] and "Não" in linha_c001[0])
checar("ferramentas", "M2 Indústria Pioneiro entre as maiores quedas de lucro", "C003" in rm.split("Maiores quedas de lucro")[1])
rc3 = s.resultado_contrato("C003")
out3 = [l for l in rc3.splitlines() if l.startswith("2026-10")][0]
checar("ferramentas", "M2 Indústria Pioneiro com glosa e sem bater a meta em out/2026",
       out3.split("R$")[3].strip().split()[0] != "0,00" and out3.rstrip().endswith("Não"))
checar("ferramentas", "M3 Ed. Corporativo Atlântico é o melhor lucro", [l for l in rm.split("Melhores lucros:")[1].splitlines() if re.match(r"C\d{3}", l)][0].startswith("C005"))

est = s.estoque_contrato()
checar("ferramentas", "H7 Ed. Corporativo Atlântico com equipamentos parados há mais de 60 dias",
       any(l.strip().startswith("C005") and int(l.split()[-1]) > 60 for l in est.split("Equipamentos parados")[1].splitlines()[2:] if l.strip()))
fret = G["beneficios"]["contratos_com_fretado"][0]
checar("ferramentas", f"Benefícios: {fret} usa fretado e não paga vale-transporte", "fretado" in s.beneficios_contrato(fret).lower()
       and "R$ 0,00" in [l for l in s.beneficios_contrato(fret).splitlines() if "Auxiliar de Limpeza" in l][0])

checar("ferramentas", "H2 Hospital Vida: P040 fora do Anexo I", any("P040" in l and "FORA DO ANEXO" in l for l in s.consumo_vs_anexo("C002").splitlines()))

vc = s.vencimentos_carteira(120)
checar("ferramentas", "Vencimentos: mix de prazos 70% de 5 anos, 20% de 10 e 10% emergenciais",
       "1 ano (emergencial): 10 | 5 anos: 70 | 10 anos: 20" in vc)
checar("ferramentas", "Vencimentos: C001 com aceite atrasado e C003 com cliente em risco",
       "C001 Shopping Aurora" in vc.split("Aceite atrasado (")[1].split("\n")[0] and "C003 Indústria Pioneiro" in vc.split("Cliente em risco:")[1].split("\n")[0])
rc1, rc3 = s.renovacao_contrato("C001"), s.renovacao_contrato("C003")
checar("ferramentas", "Renovação C001: exige regularizar o aditivo antes de pedir o aceite", "sem termo aditivo" in rc1 and "regularizar" in rc1)
checar("ferramentas", "Renovação C003: SLA abaixo da meta pesa na prorrogação", "abaixo da meta de 95%" in rc3 and "Em risco" in rc3 and "R$ 22.081,06" in rc3)

print("\nResumo")
for camada, oks in resultado.items():
    print(f"  {camada:12s} {sum(oks)}/{len(oks)}")
print("\nAs perguntas abertas (com o Claude) estão no README, seção 'Avaliação com o agente'.")
