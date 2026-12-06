"""
documentos_areas.py — documentos de texto de cada área (fictícios).

São escritos a partir dos próprios dados, para o texto e as tabelas nunca
divergirem: a CCT traz o VR que está em beneficios.csv, a descrição de cargos
traz os cargos que existem em colaboradores.csv, e assim por diante.
"""
from pathlib import Path

CABECALHO = ("> Documento fictício da Nimbus Facilities, criado para estudo de RAG e agentes de IA.\n"
             "> Não é um documento real e não serve de referência jurídica.\n")


def _grava(base: Path, area: str, nome: str, texto: str):
    """O título (# ...) fica sempre na primeira linha: é ele que o RAG usa para
    identificar o documento. O aviso de documento fictício vem logo abaixo."""
    p = base / area / "documentos" / nome
    p.parent.mkdir(parents=True, exist_ok=True)
    linhas = texto.strip().splitlines()
    corpo = "\n".join([linhas[0], "", CABECALHO] + linhas[1:])
    p.write_text(corpo.strip() + "\n", encoding="utf-8")


def brl(v):
    return f"R$ {v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


# ------------------------------------------------------------ corporativo
def corporativo(base, organo, regio):
    linhas = ["# Organograma da Nimbus Facilities", "",
              "A Nimbus Facilities presta serviços de limpeza, portaria, recepção, manutenção predial,",
              "jardinagem e copa em 100 contratos, distribuídos em quatro regionais.", "",
              "## Diretoria e gerências", "", "| Área | Cargo | Nome | Reporta a |", "| --- | --- | --- | --- |"]
    for t in organo[organo["cargo"] != "Gestor de contratos"].itertuples():
        linhas.append(f"| {t.area} | {t.cargo} | {t.nome} | {t.reporta_a or '—'} |")
    linhas += ["", "## Regionais", "", "| Regional | Sede | Gerente | Contratos | Colaboradores |",
               "| --- | --- | --- | --- | --- |"]
    for t in regio.itertuples():
        linhas.append(f"| {t.regional} | {t.cidade_sede} | {t.gerente_regional} | {t.contratos} | {t.colaboradores} |")
    n = int((organo["cargo"] == "Gestor de contratos").sum())
    linhas += ["", f"## Gestão de contratos", "",
               f"Os contratos são acompanhados por {n} gestores, que respondem ao Diretor de Operações.",
               "Cada gestor cuida de uma carteira e responde pelo resultado dela: SLA, quadro de pessoal,",
               "consumo de materiais e lucro real contra a meta.", "",
               "O PCM (Planejamento e Controle de Materiais) fica em Suprimentos e atende todos os contratos."]
    _grava(base, "00_corporativo", "organograma.md", "\n".join(linhas))

    _grava(base, "00_corporativo", "codigo_de_conduta.md", """
# Código de conduta

## 1. A quem se aplica
A todos os colaboradores da Nimbus Facilities, próprios e terceiros, em qualquer contrato.

## 2. Relação com o cliente
1. O colaborador atende apenas ao escopo do contrato. Serviço fora do escopo só é executado após
   registro de chamado e aprovação do gestor do contrato.
2. Nenhum colaborador aceita gorjeta, presente ou vantagem de preposto do cliente.
3. Informação do cliente é confidencial, inclusive imagem, acesso e rotina.

## 3. Patrimônio
1. Uniforme, EPI, equipamento e material são da Nimbus e ficam no almoxarifado do contrato.
2. A retirada de equipamento do contrato exige autorização do gestor e registro no inventário.
3. Perda ou dano de EPI deve ser comunicado no mesmo dia ao encarregado.

## 4. Jornada e ponto
1. O registro de ponto é pessoal e intransferível.
2. Hora extra só é válida com autorização prévia do encarregado e do gestor do contrato.
3. Falta não comunicada até o início do turno conta como falta não justificada.

## 5. Compras
Nenhum colaborador compra material em nome da Nimbus sem solicitação registrada. A política de
compras está em `30_suprimentos/documentos/politica_de_compras.md`.

## 6. Canal de denúncia
Suspeita de desvio, assédio ou irregularidade deve ser comunicada ao RH ou ao canal interno.
A empresa não admite retaliação a quem comunica de boa-fé.
""")


# ------------------------------------------------------------ comercial
def comercial(base, contratos, adit):
    por_tipo = adit["tipo"].value_counts().to_dict() if len(adit) else {}
    linhas = ["# Política comercial, reajuste e aditivos", "",
              "## 1. Formação do preço",
              "O preço de cada contrato sai da planilha de formação de preço (Anexo II): quadro de postos,",
              "salário do posto, fator de encargos, benefícios e materiais do Anexo I, mais impostos,",
              "rateio da sede e a meta de lucro negociada. O detalhe está em",
              "`50_controladoria/documentos/manual_de_formacao_de_preco.md`.", "",
              "## 2. Reajuste",
              "1. O reajuste é anual, no mês de aniversário do contrato, pelo índice previsto na cláusula 4",
              "   (IPCA, IGP-M ou INPC).",
              "2. O reajuste de salário por convenção coletiva (CCT) pode cair em mês diferente do reajuste",
              "   do contrato. Quando isso acontece, o custo sobe antes do preço, e o resultado do contrato",
              "   cai até o aniversário. Esse descasamento deve ser apontado no fechamento do mês.",
              "3. Reajuste fora da data-base só por reequilíbrio econômico, com memória de cálculo.", "",
              "## 3. Aditivos",
              "1. Toda mudança de quadro, escopo ou vigência exige termo aditivo assinado antes da execução.",
              "2. Ampliar posto sem aditivo faz a Nimbus pagar a folha sem faturar: é a não conformidade",
              "   comercial mais cara que existe, e aparece como quadro ativo acima do previsto na cláusula 3.",
              "3. Reduzir posto sem aditivo também é irregular: a Nimbus segue faturando um serviço que não",
              "   presta, e o cliente pode pedir devolução.",
              "4. O gestor do contrato é responsável por abrir o pedido de aditivo assim que a mudança for",
              "   solicitada pelo cliente, ainda que verbalmente.", "",
              "## 4. Como conferir",
              "Cruze `40_operacoes/dados/postos_contrato.csv` (previsto) com",
              "`20_rh/dados/headcount_mensal.csv` (ativo). Toda diferença que durar mais de um mês deve ter",
              "um aditivo em `10_comercial_contratos/dados/aditivos.csv`.", ""]
    if por_tipo:
        linhas += ["## 5. Aditivos no período", "", "| Tipo | Quantidade |", "| --- | --- |"]
        for k, v in por_tipo.items():
            linhas.append(f"| {k} | {v} |")
    linhas += ["", "## 6. Renovação",
               "Todo contrato tem vencimento anual, no aniversário do início da vigência (contratos regulares de 5 ou 10 anos e",
               "emergenciais de 1 ano). O Comercial pede o aceite da prorrogação ao cliente 90 dias antes do vencimento e o",
               "cliente responde em até 30 dias. Cliente que não responde até o vencimento encerra o contrato: o silêncio",
               "não prorroga. A tabela `ciclos_renovacao` registra cada ciclo. O gestor leva ao Comercial",
               "o resultado dos últimos 12 meses, o SLA e as pendências de aditivo. Contrato com lucro real",
               "abaixo da meta por três meses seguidos entra em revisão de preço antes da proposta de renovação."]
    _grava(base, "10_comercial_contratos", "politica_comercial_e_reajuste.md", "\n".join(linhas))

    _grava(base, "10_comercial_contratos", "modelo_de_termo_aditivo.md", """
# Modelo de termo aditivo

TERMO ADITIVO Nº TA-____ AO CONTRATO Nº ______

**CONTRATANTE:** ____________________
**CONTRATADA:** Nimbus Facilities (fictícia)

## Cláusula 1 — Objeto
O presente termo altera o contrato acima para: ( ) ampliação de postos ( ) redução de postos
( ) prorrogação de vigência ( ) reequilíbrio econômico ( ) inclusão de serviço.

## Cláusula 2 — Quadro
O quadro previsto passa de ____ para ____ postos, conforme quadro anexo por cargo, com efeito a
partir de __/__/____.

## Cláusula 3 — Faturamento
O faturamento mensal passa de R$ ________ para R$ ________, calculado pela mesma planilha de
formação de preço do contrato original.

## Cláusula 4 — Anexo de materiais
O Anexo I é revisto na mesma proporção do quadro, salvo justificativa técnica registrada.

## Cláusula 5 — Demais condições
Permanecem inalteradas as demais cláusulas do contrato.

_Documento fictício, para estudo._
""")


# ------------------------------------------------------------ RH
def rh(base, contratos, salarios, beneficios, colab, vr_cct, piso, tarifa, indice):
    for reg, vr in vr_cct.items():
        cts = contratos[contratos["regional"] == reg]
        cidades = sorted(set(cts["cidade"]))
        p = piso.get(reg, 1.0)
        linhas = [f"# Convenção coletiva de trabalho — regional {reg} (2026)", "",
                  "Convenção fictícia do sindicato dos empregados em empresas de asseio e conservação,",
                  f"aplicada aos contratos da Nimbus em {', '.join(cidades)}.", "",
                  "## Cláusula 1 — Vigência", "De 1º de janeiro a 31 de dezembro de 2026. Data-base em janeiro.", "",
                  "## Cláusula 2 — Reajuste salarial",
                  f"Reajuste de {indice['INPC'] * 100:.1f}".replace(".", ",") + "% sobre os salários de dezembro de 2025, aplicado na",
                  "folha de janeiro de 2026.", "",
                  "## Cláusula 3 — Piso salarial",
                  f"O piso da regional corresponde a {p * 100:.0f}% da referência nacional da categoria.",
                  "O salário do posto de cada contrato está no Anexo II do contrato e em",
                  "`20_rh/dados/salarios.csv`.", "",
                  "## Cláusula 4 — Vale-refeição",
                  f"Valor mínimo de {brl(vr)} por dia efetivamente trabalhado.",
                  "A empresa pode praticar valor maior, conforme a política do contrato.",
                  "A coparticipação do empregado é de no máximo 20% do valor diário.", "",
                  "## Cláusula 5 — Vale-alimentação",
                  "Não é obrigatório. Quando previsto no contrato, é pago mensalmente, sem coparticipação.", "",
                  "## Cláusula 6 — Vale-transporte",
                  "Devido a todo empregado que o solicitar, com desconto de 6% do salário base, conforme lei.",
                  "Onde houver transporte fretado pela empresa, o vale-transporte não é devido.", "",
                  "## Cláusula 7 — Jornada",
                  "44 horas semanais para a escala 5x2 e 12x36 para os postos de controle de acesso.",
                  "A hora extra é paga com adicional de 50%, e o trabalho noturno com adicional de 20%.", "",
                  "## Cláusula 8 — Uniforme e EPI",
                  "Fornecidos pela empresa, sem custo para o empregado, com registro em ficha individual.", "",
                  "## Cláusula 9 — Estabilidade",
                  "Trinta dias de estabilidade para o empregado que retorna de afastamento por doença."]
        _grava(base, "20_rh", f"cct_{reg.lower().replace('-', '_')}.md", "\n".join(linhas))

    cargos = sorted(set(colab["cargo"]))
    desc = {
        "Auxiliar de Limpeza": ("Limpeza e conservação de áreas comuns, sanitários e áreas técnicas; "
                                "reposição de descartáveis; destinação correta de resíduos.",
                                "Ensino fundamental completo. Treinamento de boas práticas de limpeza e NR-06."),
        "Controlador de Acesso": ("Controle de entrada e saída de pessoas e veículos, monitoramento de câmeras "
                                  "e registro de ocorrências do turno.",
                                  "Ensino médio completo. Brigada de incêndio e NR-06. Escala 12x36."),
        "Recepcionista": ("Atendimento ao público, encaminhamento de visitantes, controle de correspondência "
                          "e apoio administrativo ao cliente.",
                          "Ensino médio completo e curso de atendimento."),
        "Técnico de Manutenção": ("Manutenção predial preventiva e corretiva: elétrica, hidráulica e pequenos "
                                  "reparos civis.",
                                  "Ensino médio técnico. NR-10 e NR-35 obrigatórias e com reciclagem em dia."),
        "Jardineiro": ("Poda, irrigação, adubação e conservação das áreas verdes do contrato.",
                       "Ensino fundamental. NR-35 quando houver poda em altura."),
        "Copeira": ("Preparo e serviço de café e refeições leves, higienização de utensílios e controle de "
                    "insumos de copa.", "Ensino fundamental. Boas práticas de manipulação de alimentos."),
        "Encarregado": ("Conduz a equipe do turno, distribui tarefas, confere presença, abre chamados e faz o "
                        "inventário do almoxarifado no último dia útil do mês.",
                        "Ensino médio completo e experiência na função. Brigada de incêndio."),
        "Supervisor": ("Responde pela operação do contrato no dia a dia: quadro, SLA, consumo de materiais e "
                       "relação com o preposto do cliente.",
                       "Ensino médio completo, desejável superior. Experiência em facilities."),
    }
    linhas = ["# Descrição de cargos", "",
              "Os cargos abaixo são os praticados nos contratos da Nimbus. O salário do posto de cada",
              "contrato está no Anexo II e em `20_rh/dados/salarios.csv`; os benefícios, em",
              "`20_rh/dados/beneficios.csv`.", ""]
    for c in cargos:
        at, sal = desc.get(c, ("", ""))
        n = int((colab["cargo"] == c).sum())
        linhas += [f"## {c}", "", f"**Atribuições.** {at}", "", f"**Requisitos.** {sal}", "",
                   f"**No período:** {n} colaboradores cadastrados neste cargo.", ""]
    _grava(base, "20_rh", "descricao_de_cargos.md", "\n".join(linhas))

    _grava(base, "20_rh", "procedimento_de_admissao_e_desligamento.md", """
# Procedimento de admissão e desligamento

## 1. Abertura da vaga
1. A vaga nasce de uma reposição (alguém saiu) ou de uma ampliação de posto.
2. Ampliação de posto só é aberta com termo aditivo assinado. Sem aditivo, a vaga não é autorizada,
   porque a folha sobe e o faturamento não.
3. O gestor do contrato abre a vaga no RH informando contrato, cargo, escala e data de início.

## 2. Admissão
1. Exame admissional (ASO) antes do primeiro dia. Sem ASO apto, o colaborador não entra em posto.
2. Entrega do kit de uniforme e EPI, com registro na ficha individual (`ficha_epi.csv`), com CA e validade.
3. Integração de novos colaboradores (4 horas) na primeira semana.
4. Treinamentos obrigatórios do cargo antes de assumir o posto: NR-06 para todos; NR-10 e NR-35 para
   manutenção; brigada de incêndio para controle de acesso.
5. O prazo entre o desligamento e a reposição não deve passar de 15 dias. Posto descoberto vira
   cobertura, hora extra ou chamado fora do prazo.

## 3. Desligamento
1. Tipos: pedido de demissão, sem justa causa, justa causa e fim de contrato de experiência.
2. Exame demissional obrigatório, qualquer que seja o tipo.
3. Devolução de uniforme, EPI, crachá e chaves, com baixa na ficha.
4. Aviso prévio trabalhado ou indenizado, registrado em `desligamentos.csv`.
5. As verbas são calculadas em `rescisoes.csv`: saldo de salário, aviso indenizado, férias vencidas e
   proporcionais com um terço, 13º proporcional, multa de FGTS e descontos legais.

## 4. Desligamento em lote
Redução de escopo pedida pelo cliente exige aditivo antes do desligamento. O RH não processa
desligamento em lote sem o aditivo ou sem autorização escrita da Diretoria de Operações.

## 5. Indicadores
O RH acompanha por contrato: turnover mensal, prazo médio de reposição, vagas em aberto
(`headcount_mensal.csv`) e custo de rescisão do mês.
""")

    _grava(base, "20_rh", "politica_de_ferias_absenteismo_e_cobertura.md", """
# Política de férias, absenteísmo e cobertura

## 1. Férias
1. O período aquisitivo é de 12 meses. O gozo deve ocorrer nos 12 meses seguintes.
2. Passado esse prazo, as férias ficam **vencidas** e a empresa paga em dobro. É passivo, e o RH
   acompanha em `ferias.csv` pelo status `Vencida`.
3. A programação de férias é feita com 60 dias de antecedência, junto com o plano de cobertura do posto.
4. Não se programa férias de mais de 20% da equipe do mesmo cargo no mesmo mês.

## 2. Absenteísmo
1. Falta, atestado médico e atraso são registrados em `ocorrencias.csv` e consolidados em
   `ponto_mensal.csv`.
2. A referência de ausências é de **0,40 por posto por mês**. Acima disso, o contrato entra em plano
   de ação com o gestor.
3. Três faltas não justificadas em 30 dias geram advertência; a reincidência vai para o jurídico.

## 3. Cobertura
1. A ausência é coberta por folguista ou por prorrogação de jornada da própria equipe.
2. A cobertura por folguista entra no custo do contrato como **cobertura de faltas**, com o adicional
   previsto no Anexo II do contrato.
3. A prorrogação de jornada entra como **hora extra**, com adicional de 50%, e precisa de autorização
   prévia do encarregado e do gestor.
4. Posto descoberto por mais de um turno conta como chamado fora do prazo e pode gerar glosa.

## 4. Leitura conjunta
Absenteísmo alto costuma aparecer três vezes na mesma conta: mais cobertura, mais hora extra e
SLA pior. Quando o contrato tem glosa por SLA, o efeito no lucro é maior ainda.
""")


# ------------------------------------------------------------ suprimentos
def suprimentos(base):
    _grava(base, "30_suprimentos", "procedimento_de_inventario.md", """
# Procedimento de inventário do almoxarifado

## 1. Quando
No último dia útil de cada mês, em todos os contratos com almoxarifado no local. O encarregado conduz
a contagem e o gestor do contrato confere.

## 2. O que é contado
1. Materiais de consumo (limpeza, copa, descartáveis).
2. Uniformes e EPIs em estoque, separados do que já foi entregue na ficha individual.
3. Equipamentos, identificados um a um, com a situação: em uso, reserva técnica ou parado.

## 3. Registro
O resultado vai para `inventario_mensal.csv`: saldo do sistema, saldo contado e divergência.

## 4. Tolerância
1. Divergência de até 2% do valor contado é aceita e apenas ajustada.
2. Acima de 2%, o gestor abre justificativa e o PCM refaz a contagem do grupo divergente.
3. Divergência acima de 2% em dois meses seguidos vira auditoria do PCM corporativo.

## 5. Limites de estoque
1. Materiais de consumo: no máximo **1,5 mês** de consumo médio.
2. Uniformes e EPIs de reserva: no máximo **10% do quadro ativo** do contrato.
3. Equipamentos: **uma unidade de reserva técnica por tipo**. Equipamento parado sem uso por mais de
   **60 dias** deve ser remanejado para outro contrato ou devolvido à base regional.

## 6. Capital parado
O PCM publica mensalmente o capital parado da carteira: equipamentos parados há mais de 60 dias,
excedente de reserva técnica acima de uma unidade por tipo e materiais acima de 1,5 mês de consumo.
Estoque é ativo e não entra como custo no mês, mas é dinheiro que não gira.
""")


# ------------------------------------------------------------ operações
def operacoes(base):
    _grava(base, "40_operacoes", "procedimento_de_chamados_e_sla.md", """
# Procedimento de chamados e SLA

## 1. Abertura
Todo pedido do cliente fora da rotina vira chamado, com tipo, prioridade e horário de abertura.
Tipos: limpeza corretiva, reposição de material, manutenção predial, controle de acesso,
reclamação do cliente e solicitação extra.

## 2. Prazos por prioridade
| Prioridade | Prazo de atendimento |
| --- | --- |
| Alta | 4 horas |
| Média | 24 horas |
| Baixa | 72 horas |

## 3. Indicador
O percentual no prazo do mês é a divisão dos chamados atendidos dentro do prazo pelo total de
chamados abertos no mês. É esse número que está em `indicadores.csv` e que a cláusula 6 de cada
contrato usa para calcular a glosa.

## 4. Metas e glosa
1. A meta de cada contrato está na cláusula 6 (90%, 92% ou 95%).
2. As regras de glosa variam por contrato: percentual fixo após meses seguidos abaixo da meta, ou
   percentual por ponto abaixo da meta, com teto.
3. Posto descoberto por mais de um turno conta como chamado fora do prazo.

## 5. Causas que mais derrubam o indicador
1. Absenteísmo acima de 0,40 ausência por posto no mês.
2. Quadro ativo abaixo do previsto na cláusula 3, por reposição demorada.
3. Falta de material no almoxarifado, que trava a limpeza corretiva.

## 6. Plano de ação
Dois meses seguidos abaixo da meta: plano de ação assinado pelo gestor, com prazo de 30 dias.
Três meses seguidos: a Diretoria de Operações assume o acompanhamento, e o contrato entra na
revisão de preço da renovação.
""")

    _grava(base, "40_operacoes", "pop_limpeza_e_portaria.md", """
# POP — limpeza e controle de acesso

## Parte A — Limpeza

### A1. Frequências
| Área | Frequência |
| --- | --- |
| Sanitários | 3 vezes ao dia, com checklist por turno |
| Áreas comuns e circulação | 2 vezes ao dia |
| Copa e refeitório | Após cada refeição |
| Áreas técnicas | Semanal |
| Fachada e acessos | Diária |
| Jardim | Conforme contrato, no mínimo quinzenal |

### A2. Produtos
1. Usar somente produto do Anexo I do contrato, na diluição da embalagem.
2. Produto fora do Anexo I só entra com aprovação prévia e por escrito do gestor do contrato.
3. Produto químico fica em armário identificado, com a ficha de segurança disponível.

### A3. EPI obrigatório
Luva nitrílica e máscara para limpeza em geral; óculos de proteção na diluição de químico;
bota de segurança em área molhada.

### A4. Resíduos
Separação em reciclável e não reciclável, com destinação no ponto indicado pelo cliente.

## Parte B — Controle de acesso

### B1. Rotina do turno
1. Conferir o livro de ocorrências do turno anterior antes de assumir o posto.
2. Identificar e registrar visitantes e prestadores; não liberar acesso sem autorização do cliente.
3. Rondas nos horários definidos pelo contrato, com registro.
4. Monitorar câmeras e registrar qualquer anormalidade.

### B2. Troca de turno
O posto não pode ficar descoberto. Se o substituto não chegar, o controlador comunica o encarregado
imediatamente e permanece até a cobertura, com hora extra autorizada.

### B3. Ocorrências
Toda anormalidade vira registro no livro e, quando afeta o cliente, também vira chamado.
""")


# ------------------------------------------------------------ controladoria
def controladoria(base, contratos, fin, iss, pis_cofins, sede):
    faixa = contratos["meta_lucro_pct"]
    linhas = ["# Manual de formação de preço e fechamento do contrato", "",
              "## 1. Como o preço é formado",
              "O faturamento mensal contratado sai de uma conta só:", "",
              "```",
              "faturamento = (mão de obra + materiais) ÷ (1 − meta de lucro − ISS − PIS/COFINS − sede)",
              "```", "",
              "Onde:", "",
              "- **mão de obra** = para cada cargo, postos × (salário do posto × fator de encargos + benefícios).",
              "  O fator de encargos cobre INSS, FGTS, férias, 13º e provisões sobre a folha.",
              "- **materiais** = média mensal do Anexo I a preço de tabela.",
              f"- **ISS** = alíquota da cidade do contrato ({iss[0]:.0f}% a {iss[1]:.0f}%).",
              f"- **PIS/COFINS** = {pis_cofins}% do faturamento.",
              f"- **sede** = {sede}% do faturamento, rateio das despesas corporativas.",
              f"- **meta de lucro** = negociada contrato a contrato, de {faixa.min():.1f}% a {faixa.max():.1f}%.", "",
              "## 2. O que a planilha NÃO prevê",
              "Este é o ponto que mais explica contrato abaixo da meta, e precisa ser dito com clareza:", "",
              "1. **Cobertura de faltas.** A planilha prevê o quadro cheio, não o custo de cobrir quem falta.",
              "2. **Hora extra.** Não entra na formação de preço; aparece só no resultado.",
              "3. **Rescisão.** A planilha não provisiona o custo das rescisões do mês. Com a rotatividade",
              "   do setor, esse é um custo recorrente que nasce sem preço correspondente.",
              "4. **Material acima do Anexo I.** O preço considera a quantidade prevista, não a consumida.", "",
              "Por isso o lucro real de um contrato saudável costuma ficar abaixo da meta da proposta.",
              "Quando a diferença for grande, a Controladoria precisa dizer qual dessas quatro linhas pesou.", "",
              "## 3. A conta do contrato no fechamento", "",
              "| Linha | Como se obtém |", "| --- | --- |",
              "| Faturamento contratado | Valor da cláusula 4 |",
              "| + Reajuste | Índice da cláusula 4, no mês de aniversário |",
              "| − Glosa de SLA | Cláusula 6, a partir do percentual no prazo do mês |",
              "| = Faturamento real | O que de fato se fatura |",
              "| − Impostos | ISS da cidade + PIS/COFINS |",
              "| − Mão de obra | Salários e encargos, VR, VA, transporte, cobertura de faltas, horas extras e rescisões |",
              "| − Materiais | Notas fiscais do mês, por grupo |",
              "| = Lucro do contrato | Antes do rateio da sede |",
              "| − Despesas da sede | Rateio de 4,5% do faturamento real |",
              "| = Lucro real | É o número que se compara com a meta |", "",
              "A meta em reais é calculada sobre o faturamento **sem** a glosa: é o lucro que a proposta",
              "prometia. Assim a glosa aparece como perda, e não some da conta.", "",
              "## 4. Faixas de referência do lucro real",
              "| Faixa | Leitura |", "| --- | --- |",
              "| acima de 8% | saudável |", "| de 3% a 8% | atenção |", "| abaixo de 3% | crítico |", "",
              "## 5. Fechamento mensal",
              "1. A Controladoria fecha até o 5º dia útil, com a folha do RH e as notas de Suprimentos.",
              "2. A folha de `20_rh/dados/folha_mensal.csv` tem que bater com a linha de mão de obra.",
              "3. A nota de serviço de cada contrato tem que bater com o faturamento real do mês.",
              "4. Contrato abaixo da meta por dois meses seguidos entra na reunião de resultado."]
    _grava(base, "50_controladoria", "manual_de_formacao_de_preco.md", "\n".join(linhas))

    _grava(base, "50_controladoria", "politica_de_alcadas_e_faturamento.md", """
# Política de alçadas e faturamento

## 1. Alçadas de aprovação
| Valor | Quem aprova |
| --- | --- |
| Até R$ 5.000,00 | Encarregado do contrato |
| De R$ 5.000,01 a R$ 20.000,00 | Gerente regional |
| Acima de R$ 20.000,00 | Diretoria de Operações |

A alçada vale para compra de material e contratação de serviço. Remanejamento de equipamento entre
contratos não é compra e segue o procedimento de inventário.

## 2. Faturamento
1. A nota fiscal de serviço é emitida até o 3º dia útil do mês seguinte à competência.
2. O valor bruto é o faturamento real do mês: contratado mais reajuste, menos glosa.
3. A glosa é destacada na memória de cálculo enviada ao cliente, com o percentual no prazo do mês.

## 3. Prazos de recebimento
O prazo de pagamento de cada cliente está em `contas_receber.csv`, entre 15 e 45 dias do vencimento.
Título com mais de 30 dias de atraso é escalado ao Comercial e ao gestor do contrato.

## 4. Despesas da sede
O rateio de 4,5% do faturamento real cobre diretoria, RH e DP, financeiro, suprimentos corporativo,
tecnologia e comercial. A abertura por centro de custo está em `despesas_sede.csv`.

## 5. Provisões
A empresa provisiona mensalmente férias e 13º dentro do fator de encargos. **Rescisão não é
provisionada na formação de preço**: o custo entra no mês em que ocorre, e por isso o resultado
mensal oscila com a rotatividade do contrato.
""")
