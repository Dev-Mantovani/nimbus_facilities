# Controladoria — Nimbus Facilities (dados fictícios)

Conta de cada contrato, orçamento, faturamento, impostos, despesas da sede e DRE.

Todos os dados desta pasta são fictícios, criados para estudo de RAG e agentes.

## Documentos desta área

- `documentos/manual_de_formacao_de_preco.md`
- `documentos/politica_de_alcadas_e_faturamento.md`
- `documentos/regras_de_resultado.md`

## Dicionário de dados

### contas_receber.csv

Título de cada nota: vencimento, recebimento e dias de atraso.

1.200 linhas · 8 colunas

| Coluna | O que é |
| --- | --- |
| nf_servico | Número da nota fiscal de serviço. |
| contrato_id | Código do contrato (C001 a C100). |
| mes_competencia | Mês de competência da nota. |
| vencimento | Data de vencimento do título. |
| data_recebimento | Data em que o título foi recebido. |
| valor | Valor em reais. |
| dias_atraso | Dias entre o vencimento e o recebimento. |
| situacao | Situação do registro. |

### despesas_sede.csv

Despesas da sede por centro de custo. O total é o rateio de 4,5% que entra na conta dos contratos.

72 linhas · 4 colunas

| Coluna | O que é |
| --- | --- |
| mes | Mês de competência (AAAA-MM). |
| centro_custo | Centro de custo. |
| rateio_pct | Parte das despesas da sede atribuída ao centro de custo. |
| valor | Valor em reais. |

### dre_mensal.csv

DRE mensal da empresa, somando os 100 contratos.

12 linhas · 13 colunas

| Coluna | O que é |
| --- | --- |
| mes | Mês de competência (AAAA-MM). |
| faturamento_contratado | Faturamento mensal previsto na cláusula 4. |
| reajuste | Reajuste anual aplicado no mês. |
| glosa | Desconto por SLA abaixo da meta, conforme a cláusula 6. |
| faturamento_real | Contratado mais reajuste, menos glosa. É o que se fatura. |
| impostos | ISS da cidade mais PIS/COFINS sobre o faturamento real. |
| custo_mao_de_obra | Salários e encargos, VR, VA, transporte, cobertura de faltas, horas extras e rescisões. |
| custo_materiais | Materiais comprados no mês. |
| lucro_contratos | Soma do lucro dos contratos, antes da sede. |
| despesas_sede | Rateio de 4,5% do faturamento real para a sede. |
| lucro_real | Lucro do contrato menos as despesas da sede. É o número comparado com a meta. |
| lucro_pct | Lucro real em porcentagem do faturamento real. |
| contratos_abaixo_da_meta | Quantos contratos ficaram abaixo da meta no mês. |

### financeiro.csv

Conta de cada contrato por mês: faturamento contratado + reajuste − glosa = faturamento real; menos impostos, mão de obra e materiais = lucro do contrato; menos despesas da sede = lucro real, comparado com a meta.

1.200 linhas · 31 colunas

| Coluna | O que é |
| --- | --- |
| contrato_id | Código do contrato (C001 a C100). |
| mes | Mês de competência (AAAA-MM). |
| faturamento_contratado | Faturamento mensal previsto na cláusula 4. |
| reajuste | Reajuste anual aplicado no mês. |
| glosa | Desconto por SLA abaixo da meta, conforme a cláusula 6. |
| faturamento_real | Contratado mais reajuste, menos glosa. É o que se fatura. |
| postos_ativos | Colaboradores ativos no contrato no fim do mês. |
| ticket_medio_real | Faturamento real dividido pelos postos ativos. |
| impostos | ISS da cidade mais PIS/COFINS sobre o faturamento real. |
| custo_mao_de_obra | Salários e encargos, VR, VA, transporte, cobertura de faltas, horas extras e rescisões. |
| salarios_encargos | Salários com encargos do mês. |
| custo_vr | Custo de vale-refeição no mês. |
| custo_va | Custo de vale-alimentação no mês. |
| custo_transporte | Custo de transporte no mês. |
| cobertura_faltas | Custo de cobrir as ausências do mês, com o adicional do contrato. |
| horas_extras | Horas extras do mês (quantidade, no ponto; valor com encargos, na conta do contrato). |
| provisao_rescisao |  |
| rescisoes_realizadas |  |
| custo_materiais | Materiais comprados no mês. |
| mat_limpeza | Parte dos materiais em produtos de limpeza e descartáveis. |
| mat_uniformes | Parte dos materiais em uniformes. |
| mat_epis | Parte dos materiais em EPIs. |
| mat_ferramentas | Parte dos materiais em ferramentas e utensílios. |
| mat_outros | Parte dos materiais em copa, manutenção e jardinagem. |
| lucro_contrato | Faturamento real menos impostos, mão de obra e materiais. |
| despesas_sede | Rateio de 4,5% do faturamento real para a sede. |
| lucro_real | Lucro do contrato menos as despesas da sede. É o número comparado com a meta. |
| lucro_pct | Lucro real em porcentagem do faturamento real. |
| meta_lucro | Meta de lucro em reais, calculada sobre o faturamento sem glosa. |
| bateu_meta | Se o lucro real alcançou a meta (Sim ou Não). |
| diferenca_meta | Lucro real menos a meta. Negativo é o que faltou. |

### impostos_mensais.csv

ISS por cidade e PIS/COFINS sobre o faturamento real.

1.200 linhas · 9 colunas

| Coluna | O que é |
| --- | --- |
| contrato_id | Código do contrato (C001 a C100). |
| mes | Mês de competência (AAAA-MM). |
| faturamento_real | Contratado mais reajuste, menos glosa. É o que se fatura. |
| cidade | Cidade do contrato. |
| iss_pct | Alíquota de ISS da cidade do contrato. |
| iss | ISS do mês. |
| pis_cofins_pct | Alíquota de PIS/COFINS. |
| pis_cofins | PIS/COFINS do mês. |
| total_impostos | Soma de ISS e PIS/COFINS. |

### notas_servico.csv

Nota fiscal de serviço de cada contrato por competência.

1.200 linhas · 9 colunas

| Coluna | O que é |
| --- | --- |
| nf_servico | Número da nota fiscal de serviço. |
| contrato_id | Código do contrato (C001 a C100). |
| mes_competencia | Mês de competência da nota. |
| data_emissao | Data de emissão. |
| valor_bruto | Valor bruto da nota. |
| iss | ISS do mês. |
| pis_cofins | PIS/COFINS do mês. |
| valor_liquido | Valor da nota menos os impostos destacados. |
| situacao | Situação do registro. |

### orcamento.csv

Orçamento de materiais por contrato, mês e categoria.

5.000 linhas · 4 colunas

| Coluna | O que é |
| --- | --- |
| contrato_id | Código do contrato (C001 a C100). |
| mes | Mês de competência (AAAA-MM). |
| categoria | Categoria do item. |
| valor_previsto | Valor orçado. |
