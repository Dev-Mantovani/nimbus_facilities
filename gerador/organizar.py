"""
organizar.py — arruma a empresa fictícia em pastas por área.

Cada área fica com empresa/<área>/dados (CSV), empresa/<área>/documentos (texto)
e um README.md que é o dicionário de dados: o que cada arquivo é e o que cada
coluna significa. O README é também o que o RAG indexa para "entender" a base.
"""
import shutil
from pathlib import Path

import pandas as pd

AREAS = {
    "00_corporativo": ("Corporativo",
                       "Estrutura da empresa: organograma, regionais e as políticas que valem para todos."),
    "10_comercial_contratos": ("Comercial e Contratos",
                               "Os 100 contratos em texto, o cadastro comercial, aditivos, reajustes e ciclos de renovação (vencimento anual e aceite do cliente)."),
    "20_rh": ("Recursos Humanos e Departamento Pessoal",
              "Quadro, ficha de presença, movimentação, folha, benefícios, férias, saúde e treinamento."),
    "30_suprimentos": ("Suprimentos e PCM",
                       "Produtos, fornecedores, preços, solicitações, notas fiscais, estoque e inventário."),
    "40_operacoes": ("Operações",
                     "Chamados, SLA, satisfação, escalas, postos e inspeções de qualidade nos contratos."),
    "50_controladoria": ("Controladoria",
                         "Conta de cada contrato, orçamento, faturamento, impostos, despesas da sede e DRE."),
}

# arquivo CSV -> (área, descrição)
DADOS = {
    "organograma": ("00_corporativo", "Diretoria, gerências e gestores de contrato, com quem reporta a quem."),
    "regionais": ("00_corporativo", "As quatro regionais: sede, gerente, contratos, colaboradores e faturamento."),

    "contratos": ("10_comercial_contratos", "Cadastro dos 100 contratos: cliente, segmento, cidade, vigência, "
                                            "faturamento contratado, meta de lucro, regra de glosa, benefícios e almoxarifado."),
    "aditivos": ("10_comercial_contratos", "Termos aditivos assinados, com tipo e impacto no faturamento. "
                                           "Mudança de quadro sem aditivo correspondente é uma não conformidade."),
    "reajustes": ("10_comercial_contratos", "Reajuste anual de cada contrato: índice, mês e valor antes e depois."),
    "ciclos_renovacao": ("10_comercial_contratos", "Um registro por contrato e por ano de vigência: vencimento, pedido de aceite ao cliente, resposta e situação."),

    "colaboradores": ("20_rh", "Cadastro de todos os colaboradores, ativos e desligados, com cargo, escala, "
                               "centro de custo, admissão, desligamento e salário do posto."),
    "ponto_mensal": ("20_rh", "Ficha de presença de cada colaborador por mês: dias previstos e trabalhados, "
                              "faltas, atestados, atrasos e horas extras."),
    "ocorrencias": ("20_rh", "Cada falta, atestado médico ou atraso, com data e colaborador. "
                             "É a origem da ficha de presença e do custo de cobertura."),
    "headcount_mensal": ("20_rh", "Previsto (cláusula 3 do contrato) × ativo por contrato, cargo e mês, "
                                  "com admitidos, desligados e vagas em aberto."),
    "admissoes": ("20_rh", "Admissões do período, com tipo (reposição ou ampliação de posto)."),
    "desligamentos": ("20_rh", "Desligamentos com tipo, motivo, tempo de casa e aviso prévio."),
    "rescisoes": ("20_rh", "Verbas de cada rescisão: saldo, aviso, férias, 13º, multa de FGTS e total."),
    "turnover_mensal": ("20_rh", "Rotatividade por contrato e mês: quadro, admitidos, desligados e turnover."),
    "folha_mensal": ("20_rh", "Folha por contrato, cargo e mês. O total é a mesma linha de mão de obra "
                              "que entra na conta do contrato na Controladoria."),
    "salarios": ("20_rh", "Salário base, adicional e salário do posto por contrato e cargo (Anexo II)."),
    "beneficios": ("20_rh", "VR, VA, vale-transporte e fretado por contrato e cargo, com coparticipação."),
    "ferias": ("20_rh", "Período aquisitivo, limite legal e gozo de férias. Status Vencida é passivo."),
    "asos": ("20_rh", "Atestados de saúde ocupacional: admissional, periódico e demissional, com vencimento."),
    "treinamentos": ("20_rh", "Treinamentos e reciclagens por colaborador. A coluna vigente marca o registro "
                              "mais recente, que é onde se olha para saber quem está vencido."),
    "ficha_epi": ("20_rh", "Entrega de uniforme e EPI por colaborador, com CA e validade (a partir de dez/25)."),

    "produtos": ("30_suprimentos", "Catálogo de materiais, com subcategoria, unidade e fornecedor homologado."),
    "fornecedores": ("30_suprimentos", "Fornecedores cadastrados."),
    "contratos_fornecedores": ("30_suprimentos", "Vigência, índice de reajuste e prazo de pagamento por fornecedor."),
    "tabela_precos": ("30_suprimentos", "Preço acordado por fornecedor, produto e mês."),
    "cotacoes": ("30_suprimentos", "Três cotações por item e mês, com a escolhida marcada."),
    "anexo_materiais": ("30_suprimentos", "Anexo I de cada contrato: quantidade mensal prevista por produto."),
    "solicitacoes": ("30_suprimentos", "Solicitações de compra abertas pelos contratos, com status."),
    "notas_fiscais": ("30_suprimentos", "Notas fiscais de materiais. Nota sem solicitação é compra fora da política."),
    "estoque": ("30_suprimentos", "Saldo do almoxarifado por contrato, mês, categoria e item, com situação "
                                  "(em estoque, reserva técnica ou parado) e data de entrada."),
    "inventario_mensal": ("30_suprimentos", "Contagem mensal: saldo do sistema × contado e a divergência."),

    "indicadores": ("40_operacoes", "Chamados abertos, percentual no prazo e satisfação por contrato e mês."),
    "chamados": ("40_operacoes", "Cada chamado: tipo, prioridade, prazo, tempo de atendimento e se foi no prazo. "
                                 "A contagem e o percentual no prazo somam exatamente os indicadores."),
    "escalas": ("40_operacoes", "Escala de cada posto: turno, horário e quantidade."),
    "postos_contrato": ("40_operacoes", "Postos previstos por contrato e cargo (cláusula 3)."),
    "inspecoes_qualidade": ("40_operacoes", "Inspeção mensal por área, com nota e itens não conformes."),

    "financeiro": ("50_controladoria", "Conta de cada contrato por mês: faturamento contratado + reajuste − glosa "
                                       "= faturamento real; menos impostos, mão de obra e materiais = lucro do "
                                       "contrato; menos despesas da sede = lucro real, comparado com a meta."),
    "orcamento": ("50_controladoria", "Orçamento de materiais por contrato, mês e categoria."),
    "notas_servico": ("50_controladoria", "Nota fiscal de serviço de cada contrato por competência."),
    "contas_receber": ("50_controladoria", "Título de cada nota: vencimento, recebimento e dias de atraso."),
    "impostos_mensais": ("50_controladoria", "ISS por cidade e PIS/COFINS sobre o faturamento real."),
    "despesas_sede": ("50_controladoria", "Despesas da sede por centro de custo. O total é o rateio de 4,5% "
                                          "que entra na conta dos contratos."),
    "dre_mensal": ("50_controladoria", "DRE mensal da empresa, somando os 100 contratos."),
}

# documento -> área
DOCUMENTOS = {
    "manual_operacional.md": "40_operacoes",
    "politica_de_compras.md": "30_suprimentos",
    "regras_de_resultado.md": "50_controladoria",
}

COLUNAS = {
    # chaves
    "contrato_id": "Código do contrato (C001 a C100).", "cliente": "Nome do cliente.",
    "segmento": "Segmento do cliente (Shopping, Hospital, Indústria, Escola, Corporativo e outros).",
    "mes": "Mês de competência (AAAA-MM).", "cargo": "Cargo do posto.",
    "funcionario_id": "Código do colaborador.", "matricula": "Matrícula interna.",
    "produto_id": "Código do produto.", "fornecedor_id": "Código do fornecedor.",
    "item_id": "Código do item no almoxarifado.", "chamado_id": "Código do chamado.",
    "cotacao_id": "Código da cotação (os três fornecedores de uma cotação dividem o mesmo código).",
    "nf_numero": "Número da nota fiscal de material.", "nf_servico": "Número da nota fiscal de serviço.",
    "solicitacao_id": "Código da solicitação de compra. Vazio na nota significa compra sem solicitação.",
    "numero": "Número do documento.", "area": "Área da empresa.", "nome": "Nome da pessoa.",
    # contrato
    "cidade": "Cidade do contrato.", "uf": "Unidade da federação.",
    "regional": "Regional responsável (Sudeste, Sul, Centro-Oeste ou Nordeste).",
    "prazo_anos": "Prazo total do contrato em anos (5, 10 ou 1 para emergencial).",
    "tipo_contrato": "Regular ou Emergencial (1 ano).",
    "ciclo": "Número do ano de vigência (1 é o primeiro ano).",
    "prazo_total_anos": "Prazo total do contrato em anos.",
    "inicio_ciclo": "Início do ano de vigência.", "vencimento": "Vencimento do ciclo (aniversário do contrato).",
    "fim_contrato": "Fim do prazo total do contrato.",
    "data_solicitacao_aceite": "Data em que o Comercial pediu o aceite da prorrogação ao cliente.",
    "prazo_resposta": "Limite de 30 dias para o cliente responder.",
    "resposta_cliente": "Resposta do cliente ao pedido de aceite.", "data_resposta": "Data da resposta do cliente.",
    "reajuste_proposto_pct": "Reajuste proposto na prorrogação, em porcentagem.",
    "motivo_risco": "Motivo apontado pelo cliente quando a prorrogação está em risco.",
    "observacao": "Observação do Comercial.",
    "gestor": "Gestor do contrato.", "inicio_vigencia": "Início da vigência.",
    "fim_vigencia": "Fim da vigência.", "vigencia_inicio": "Início da vigência.",
    "vigencia_fim": "Fim da vigência.", "dias_para_vencer": "Dias até o fim da vigência.",
    "indice_reajuste": "Índice de reajuste do contrato (IPCA, IGP-M ou INPC).",
    "mes_reajuste": "Mês do ano em que o reajuste é aplicado.",
    "headcount_previsto": "Postos previstos na cláusula 3 do contrato.",
    "meta_sla_pct": "Meta de chamados no prazo, em porcentagem (cláusula 6).",
    "servicos": "Serviços contratados.", "regra_glosa": "Regra de glosa de SLA do contrato (A, B, C ou D).",
    "fator_encargos": "Multiplicador do salário que cobre encargos e provisões.",
    "adicional_cobertura_pct": "Adicional pago sobre a diária de quem cobre uma ausência.",
    "meta_lucro_pct": "Meta de lucro negociada no contrato, em porcentagem do faturamento.",
    "almoxarifado_local": "Se o contrato tem almoxarifado cedido no local (Sim ou Não).",
    "iss_pct": "Alíquota de ISS da cidade do contrato.",
    # benefícios
    "politica_vr": "Política de VR do contrato: igual para todos ou diferenciada para liderança.",
    "vr_dia_base": "Valor base do VR por dia no contrato.",
    "coparticipacao_vr_pct": "Parte do VR descontada do colaborador.",
    "vr_dia": "VR por dia do cargo.", "dias_mes": "Dias de trabalho no mês (22 na escala 5x2, 15 na 12x36).",
    "vr_empresa_mes": "Custo mensal de VR para a empresa, por colaborador.",
    "va_empresa_mes": "Custo mensal de VA para a empresa, por colaborador.",
    "va_mensal": "Valor do VA no contrato.", "vt_dia": "Valor do vale-transporte por dia.",
    "desconto_6pct_mes": "Desconto legal de 6% do salário base no vale-transporte.",
    "vt_empresa_mes": "Custo mensal de vale-transporte para a empresa, por colaborador.",
    "fretado_mes": "Custo mensal do transporte fretado, quando o contrato usa fretado.",
    "ajuda_combustivel_mes": "Ajuda de combustível, quando prevista.",
    "transporte_empresa_mes": "Custo mensal de transporte (vale-transporte ou fretado).",
    "beneficios_empresa_mes": "Soma dos benefícios por colaborador no mês.",
    "transporte": "Forma de transporte do contrato (vale-transporte ou fretado).",
    "conducoes_por_trajeto": "Conduções por trajeto consideradas no vale-transporte.",
    "portaria_12x36": "Se o contrato tem posto de portaria em escala 12x36.",
    # pessoas
    "admissao": "Data de admissão.", "desligamento": "Data de desligamento (vazio para quem está ativo).",
    "data_desligamento": "Data de desligamento.", "data_nascimento": "Data de nascimento.",
    "sexo": "Sexo informado no cadastro.", "escala": "Escala do posto (5x2 ou 12x36).",
    "centro_custo": "Centro de custo, um por contrato.",
    "salario_base": "Salário base do cargo, antes de adicionais.",
    "salario_posto": "Salário do posto: base mais adicionais. É a referência da folha.",
    "adicional": "Adicional pago sobre o salário base.", "motivo_adicional": "Motivo do adicional (insalubridade, noturno e outros).",
    "ativos": "Colaboradores ativos no fim do mês.", "previsto": "Postos previstos na cláusula 3.",
    "postos_previstos": "Postos previstos na cláusula 3.",
    "admitidos": "Admitidos no mês.", "desligados": "Desligados no mês.",
    "vagas_abertas": "Postos previstos sem colaborador ativo.",
    "quadro_inicial": "Ativos no primeiro dia do mês.", "quadro_final": "Ativos no último dia do mês.",
    "quadro_medio": "Média entre quadro inicial e final.",
    "turnover_pct": "Rotatividade do mês: média de admitidos e desligados sobre o quadro médio.",
    "tempo_casa_meses": "Tempo de casa em meses.", "aviso_previo": "Aviso prévio trabalhado ou indenizado.",
    "motivo": "Motivo registrado.", "kit_entregue": "Se o kit de uniforme e EPI foi entregue na admissão.",
    # ponto
    "dias_previstos": "Dias de trabalho previstos no mês para o colaborador.",
    "dias_trabalhados": "Dias previstos menos faltas e atestados.",
    "faltas": "Faltas não justificadas no mês.", "atestados": "Atestados médicos no mês.",
    "atrasos": "Atrasos no mês.", "horas_extras": "Horas extras do mês (quantidade, no ponto; valor com encargos, na conta do contrato).",
    "valor_horas_extras": "Valor das horas extras, com adicional de 50% e sem encargos.",
    # rescisão
    "saldo_salario": "Saldo de salário dos dias trabalhados no mês do desligamento.",
    "aviso_previo_indenizado": "Aviso prévio pago em dinheiro.",
    "ferias_vencidas": "Férias não gozadas dentro do prazo legal.",
    "ferias_proporcionais": "Férias proporcionais aos meses do período aquisitivo em curso.",
    "um_terco_ferias": "Um terço constitucional sobre as férias.",
    "decimo_terceiro": "13º salário proporcional aos meses do ano.",
    "multa_fgts": "Multa de 40% sobre o FGTS, nos casos sem justa causa.",
    "descontos": "Descontos legais sobre as verbas.", "total_rescisao": "Total da rescisão.",
    # férias, saúde e treinamento
    "periodo_aquisitivo_inicio": "Início do período aquisitivo de férias.",
    "periodo_aquisitivo_fim": "Fim do período aquisitivo: a partir daí começam os 12 meses para gozar.",
    "limite_para_gozo": "Data limite para gozar sem virar férias vencidas.",
    "gozo_inicio": "Início do gozo das férias.", "dias": "Dias de férias.",
    "treinamento": "Nome do treinamento.", "carga_horaria": "Carga horária em horas.",
    "validade_meses": "Validade do treinamento em meses (0 quando não tem reciclagem).",
    "vencimento": "Data de vencimento.",
    "vigente": "Sim no registro mais recente da pessoa naquele treinamento: é nele que se olha o vencimento.",
    "ca": "Certificado de Aprovação do EPI.", "validade": "Validade do item entregue.",
    "data_entrega": "Data de entrega do uniforme ou EPI.", "resultado": "Resultado do exame ou da inspeção.",
    # folha
    "salarios": "Salários do mês, sem encargos.", "encargos": "Encargos e provisões sobre a folha.",
    "vr": "Custo de vale-refeição no mês.", "va": "Custo de vale-alimentação no mês.",
    "cobertura_faltas": "Custo de cobrir as ausências do mês, com o adicional do contrato.",
    "rescisoes": "Custo das rescisões ocorridas no mês.",
    "total": "Total da linha.",
    # operação
    "chamados_abertos": "Chamados abertos no mês.",
    "pct_no_prazo": "Percentual de chamados atendidos no prazo. É o número que a cláusula 6 usa.",
    "satisfacao_cliente": "Nota de satisfação do cliente, de 1 a 5.",
    "data_abertura": "Data de abertura do chamado.", "data_fechamento": "Data de fechamento do chamado.",
    "prioridade": "Prioridade do chamado (Alta, Média ou Baixa).",
    "prazo_horas": "Prazo de atendimento em horas, conforme a prioridade.",
    "horas_para_atender": "Horas levadas para atender.", "no_prazo": "Se o chamado foi atendido dentro do prazo.",
    "posto": "Nome do posto na escala.", "turno": "Turno do posto.", "horario": "Horário do posto.",
    "area_inspecionada": "Área avaliada na inspeção.", "nota": "Nota da inspeção, de 0 a 100.",
    "itens_nao_conformes": "Itens fora do padrão encontrados na inspeção.",
    "responsavel": "Responsável pelo registro.",
    # suprimentos
    "descricao": "Descrição do item.", "categoria": "Categoria do item.",
    "categorias": "Categorias atendidas pelo fornecedor.",
    "subcategoria": "Subcategoria do produto (químicos, descartáveis, utensílios, uniformes, EPIs e outras).",
    "unidade": "Unidade de medida.", "fornecedor_homologado": "Fornecedor homologado para o produto.",
    "homologado": "Se o fornecedor é homologado.", "razao_social": "Razão social do fornecedor.",
    "preco_acordado": "Preço acordado com o fornecedor no mês.", "preco": "Preço cotado.",
    "escolhido": "Se esta cotação foi a escolhida.",
    "prazo_pagamento_dias": "Prazo de pagamento acordado com o fornecedor.",
    "qtd_mensal_prevista": "Quantidade mensal prevista no Anexo I do contrato.",
    "quantidade": "Quantidade.", "valor_unitario": "Valor unitário em reais.",
    "valor_total": "Valor total em reais.", "data_emissao": "Data de emissão.",
    "data_solicitacao": "Data da solicitação de compra.", "solicitante": "Quem abriu a solicitação.",
    "status": "Situação da solicitação.", "data_entrada": "Data de entrada do item no almoxarifado.",
    "saldo_sistema": "Saldo registrado no sistema.", "saldo_contado": "Saldo apurado na contagem.",
    "divergencia": "Diferença entre contado e sistema, em reais.",
    "divergencia_pct": "Diferença em porcentagem do saldo do sistema.",
    "data_contagem": "Data da contagem do inventário.", "itens": "Quantidade de itens contados.",
    # financeiro
    "faturamento_contratado": "Faturamento mensal previsto na cláusula 4.",
    "reajuste": "Reajuste anual aplicado no mês.",
    "glosa": "Desconto por SLA abaixo da meta, conforme a cláusula 6.",
    "faturamento_real": "Contratado mais reajuste, menos glosa. É o que se fatura.",
    "postos_ativos": "Colaboradores ativos no contrato no fim do mês.",
    "ticket_medio_real": "Faturamento real dividido pelos postos ativos.",
    "impostos": "ISS da cidade mais PIS/COFINS sobre o faturamento real.",
    "custo_mao_de_obra": "Salários e encargos, VR, VA, transporte, cobertura de faltas, horas extras e rescisões.",
    "salarios_encargos": "Salários com encargos do mês.",
    "custo_vr": "Custo de vale-refeição no mês.", "custo_va": "Custo de vale-alimentação no mês.",
    "custo_transporte": "Custo de transporte no mês.", "custo_materiais": "Materiais comprados no mês.",
    "mat_limpeza": "Parte dos materiais em produtos de limpeza e descartáveis.",
    "mat_uniformes": "Parte dos materiais em uniformes.", "mat_epis": "Parte dos materiais em EPIs.",
    "mat_ferramentas": "Parte dos materiais em ferramentas e utensílios.",
    "mat_outros": "Parte dos materiais em copa, manutenção e jardinagem.",
    "lucro_contrato": "Faturamento real menos impostos, mão de obra e materiais.",
    "despesas_sede": "Rateio de 4,5% do faturamento real para a sede.",
    "lucro_real": "Lucro do contrato menos as despesas da sede. É o número comparado com a meta.",
    "lucro_pct": "Lucro real em porcentagem do faturamento real.",
    "meta_lucro": "Meta de lucro em reais, calculada sobre o faturamento sem glosa.",
    "bateu_meta": "Se o lucro real alcançou a meta (Sim ou Não).",
    "diferenca_meta": "Lucro real menos a meta. Negativo é o que faltou.",
    "lucro_contratos": "Soma do lucro dos contratos, antes da sede.",
    "contratos_abaixo_da_meta": "Quantos contratos ficaram abaixo da meta no mês.",
    "valor_previsto": "Valor orçado.", "valor_bruto": "Valor bruto da nota.",
    "valor_liquido": "Valor da nota menos os impostos destacados.",
    "iss": "ISS do mês.", "pis_cofins": "PIS/COFINS do mês.", "pis_cofins_pct": "Alíquota de PIS/COFINS.",
    "total_impostos": "Soma de ISS e PIS/COFINS.", "mes_competencia": "Mês de competência da nota.",
    "vencimento": "Data de vencimento do título.", "data_recebimento": "Data em que o título foi recebido.",
    "dias_atraso": "Dias entre o vencimento e o recebimento.",
    "rateio_pct": "Parte das despesas da sede atribuída ao centro de custo.",
    "centro_custo": "Centro de custo.", "valor": "Valor em reais.",
    "valor_antes": "Valor antes do reajuste.", "valor_depois": "Valor depois do reajuste.",
    "percentual": "Percentual aplicado.", "primeiro_mes": "Primeiro mês com o reajuste aplicado.",
    "impacto_faturamento": "Efeito do aditivo no faturamento mensal, em reais.",
    "impacto_faturamento_pct": "Efeito do aditivo no faturamento mensal, em porcentagem.",
    # corporativo e gerais
    "reporta_a": "A quem o cargo reporta.", "cidade_sede": "Cidade sede da regional.",
    "gerente_regional": "Gerente da regional.", "contratos": "Quantidade de contratos.",
    "colaboradores": "Quantidade de colaboradores ativos.", "cidades": "Cidades atendidas.",
    "data": "Data do registro.", "situacao": "Situação do registro.", "tipo": "Tipo do registro.",
}


def _dicionario(nome, df, desc):
    linhas = [f"### {nome}.csv", "", desc, "",
              f"{len(df):,} linhas · {len(df.columns)} colunas".replace(",", "."), "",
              "| Coluna | O que é |", "| --- | --- |"]
    for c in df.columns:
        linhas.append(f"| {c} | {COLUNAS.get(c, '')} |")
    return "\n".join(linhas) + "\n"


def organizar(raiz: Path):
    origem_d, origem_doc = raiz / "dados", raiz / "documentos"
    base = raiz / "empresa"
    if base.exists():
        shutil.rmtree(base)
    for pasta in AREAS:
        (base / pasta / "dados").mkdir(parents=True, exist_ok=True)
        (base / pasta / "documentos").mkdir(parents=True, exist_ok=True)

    secoes = {a: [] for a in AREAS}
    for nome, (area, desc) in sorted(DADOS.items(), key=lambda kv: (kv[1][0], kv[0])):
        arq = origem_d / f"{nome}.csv"
        if not arq.exists():
            print(f"  ! faltou {nome}.csv")
            continue
        destino = base / area / "dados" / f"{nome}.csv"
        shutil.move(str(arq), destino)
        secoes[area].append(_dicionario(nome, pd.read_csv(destino, nrows=5000), desc))

    # contratos em texto vão para o Comercial; políticas, para a área dona do assunto
    if (origem_doc / "contratos").exists():
        shutil.move(str(origem_doc / "contratos"), str(base / "10_comercial_contratos" / "documentos" / "contratos"))
    for arq in sorted((origem_doc / "politicas").glob("*.md")) if (origem_doc / "politicas").exists() else []:
        shutil.move(str(arq), str(base / DOCUMENTOS.get(arq.name, "00_corporativo") / "documentos" / arq.name))
    shutil.rmtree(origem_d, ignore_errors=True)
    shutil.rmtree(origem_doc, ignore_errors=True)

    _readmes(base, secoes)
    total = sum(len(list((base / a / "dados").glob("*.csv"))) for a in AREAS)
    print(f"\nempresa/: {len(AREAS)} áreas, {total} tabelas")
    for a, (t, _) in AREAS.items():
        n = len(list((base / a / "dados").glob("*.csv")))
        nd = len(list((base / a / "documentos").rglob("*.md")))
        print(f"  {a:24s} {n:>2} tabelas  {nd:>3} documentos")


def atualizar_readmes(raiz: Path):
    """Regera os README depois que os documentos de texto foram escritos."""
    base = raiz / "empresa"
    secoes = {}
    for pasta in AREAS:
        s = []
        for arq in sorted((base / pasta / "dados").glob("*.csv")):
            nome = arq.stem
            s.append(_dicionario(nome, pd.read_csv(arq, nrows=5000), DADOS.get(nome, ("", ""))[1]))
        secoes[pasta] = s
    _readmes(base, secoes)


def _readmes(base: Path, secoes):
    for pasta, (titulo, resumo) in AREAS.items():
        docs = sorted(p for p in (base / pasta / "documentos").rglob("*.md"))
        txt = [f"# {titulo} — Nimbus Facilities (dados fictícios)", "", resumo, "",
               "Todos os dados desta pasta são fictícios, criados para estudo de RAG e agentes.", "",
               "## Documentos desta área", ""]
        if docs:
            for d in docs[:12]:
                txt.append(f"- `{d.relative_to(base / pasta)}`")
            if len(docs) > 12:
                txt.append(f"- (e mais {len(docs) - 12} arquivos)")
        else:
            txt.append("- (nenhum)")
        txt += ["", "## Dicionário de dados", ""]
        txt += secoes[pasta] if secoes[pasta] else ["(sem tabelas nesta área)"]
        (base / pasta / "README.md").write_text("\n".join(txt), encoding="utf-8")
