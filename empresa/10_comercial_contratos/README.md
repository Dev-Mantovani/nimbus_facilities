# Comercial e Contratos — Nimbus Facilities (dados fictícios)

Os 100 contratos em texto, o cadastro comercial, aditivos, reajustes e renovações.

Todos os dados desta pasta são fictícios, criados para estudo de RAG e agentes.

## Documentos desta área

- `documentos/contratos/C001.md`
- `documentos/contratos/C002.md`
- `documentos/contratos/C003.md`
- `documentos/contratos/C004.md`
- `documentos/contratos/C005.md`
- `documentos/contratos/C006.md`
- `documentos/contratos/C007.md`
- `documentos/contratos/C008.md`
- `documentos/contratos/C009.md`
- `documentos/contratos/C010.md`
- `documentos/contratos/C011.md`
- `documentos/contratos/C012.md`
- (e mais 90 arquivos)

## Dicionário de dados

### aditivos.csv

Termos aditivos assinados, com tipo e impacto no faturamento. Mudança de quadro sem aditivo correspondente é uma não conformidade.

47 linhas · 7 colunas

| Coluna | O que é |
| --- | --- |
| contrato_id | Código do contrato (C001 a C100). |
| numero | Número do documento. |
| data | Data do registro. |
| tipo | Tipo do registro. |
| descricao | Descrição do item. |
| impacto_faturamento_pct | Efeito do aditivo no faturamento mensal, em porcentagem. |
| impacto_faturamento | Efeito do aditivo no faturamento mensal, em reais. |

### contratos.csv

Cadastro dos 100 contratos: cliente, segmento, cidade, vigência, faturamento contratado, meta de lucro, regra de glosa, benefícios e almoxarifado.

100 linhas · 28 colunas

| Coluna | O que é |
| --- | --- |
| contrato_id | Código do contrato (C001 a C100). |
| cliente | Nome do cliente. |
| segmento | Segmento do cliente (Shopping, Hospital, Indústria, Escola, Corporativo e outros). |
| cidade | Cidade do contrato. |
| uf | Unidade da federação. |
| regional | Regional responsável (Sudeste, Sul, Centro-Oeste ou Nordeste). |
| gestor | Gestor do contrato. |
| inicio_vigencia | Início da vigência. |
| indice_reajuste | Índice de reajuste do contrato (IPCA, IGP-M ou INPC). |
| mes_reajuste | Mês do ano em que o reajuste é aplicado. |
| headcount_previsto | Postos previstos na cláusula 3 do contrato. |
| meta_sla_pct | Meta de chamados no prazo, em porcentagem (cláusula 6). |
| servicos | Serviços contratados. |
| faturamento_contratado | Faturamento mensal previsto na cláusula 4. |
| regra_glosa | Regra de glosa de SLA do contrato (A, B, C ou D). |
| fator_encargos | Multiplicador do salário que cobre encargos e provisões. |
| adicional_cobertura_pct | Adicional pago sobre a diária de quem cobre uma ausência. |
| meta_lucro_pct | Meta de lucro negociada no contrato, em porcentagem do faturamento. |
| politica_vr | Política de VR do contrato: igual para todos ou diferenciada para liderança. |
| vr_dia_base | Valor base do VR por dia no contrato. |
| coparticipacao_vr_pct | Parte do VR descontada do colaborador. |
| va_mensal | Valor do VA no contrato. |
| transporte | Forma de transporte do contrato (vale-transporte ou fretado). |
| conducoes_por_trajeto | Conduções por trajeto consideradas no vale-transporte. |
| portaria_12x36 | Se o contrato tem posto de portaria em escala 12x36. |
| iss_pct | Alíquota de ISS da cidade do contrato. |
| taxa_provisao_rescisao_pct |  |
| almoxarifado_local | Se o contrato tem almoxarifado cedido no local (Sim ou Não). |

### reajustes.csv

Reajuste anual de cada contrato: índice, mês e valor antes e depois.

100 linhas · 9 colunas

| Coluna | O que é |
| --- | --- |
| contrato_id | Código do contrato (C001 a C100). |
| cliente | Nome do cliente. |
| indice_reajuste | Índice de reajuste do contrato (IPCA, IGP-M ou INPC). |
| mes_reajuste | Mês do ano em que o reajuste é aplicado. |
| primeiro_mes | Primeiro mês com o reajuste aplicado. |
| percentual | Percentual aplicado. |
| valor_antes | Valor antes do reajuste. |
| valor_depois | Valor depois do reajuste. |
| situacao | Situação do registro. |

### renovacoes.csv

Fim de vigência de cada contrato e situação da renovação.

100 linhas · 8 colunas

| Coluna | O que é |
| --- | --- |
| contrato_id | Código do contrato (C001 a C100). |
| cliente | Nome do cliente. |
| inicio_vigencia | Início da vigência. |
| fim_vigencia | Fim da vigência. |
| dias_para_vencer | Dias até o fim da vigência. |
| situacao | Situação do registro. |
| faturamento_contratado | Faturamento mensal previsto na cláusula 4. |
| gestor | Gestor do contrato. |
