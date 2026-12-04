# Recursos Humanos e Departamento Pessoal — Nimbus Facilities (dados fictícios)

Quadro, ficha de presença, movimentação, folha, benefícios, férias, saúde e treinamento.

Todos os dados desta pasta são fictícios, criados para estudo de RAG e agentes.

## Documentos desta área

- `documentos/cct_centro_oeste.md`
- `documentos/cct_nordeste.md`
- `documentos/cct_sudeste.md`
- `documentos/cct_sul.md`
- `documentos/descricao_de_cargos.md`
- `documentos/politica_de_ferias_absenteismo_e_cobertura.md`
- `documentos/procedimento_de_admissao_e_desligamento.md`

## Dicionário de dados

### admissoes.csv

Admissões do período, com tipo (reposição ou ampliação de posto).

1.478 linhas · 7 colunas

| Coluna | O que é |
| --- | --- |
| funcionario_id | Código do colaborador. |
| nome | Nome da pessoa. |
| contrato_id | Código do contrato (C001 a C100). |
| cargo | Cargo do posto. |
| data | Data do registro. |
| tipo | Tipo do registro. |
| kit_entregue | Se o kit de uniforme e EPI foi entregue na admissão. |

### asos.csv

Atestados de saúde ocupacional: admissional, periódico e demissional, com vencimento.

5.000 linhas · 7 colunas

| Coluna | O que é |
| --- | --- |
| funcionario_id | Código do colaborador. |
| contrato_id | Código do contrato (C001 a C100). |
| cargo | Cargo do posto. |
| tipo | Tipo do registro. |
| data | Data do registro. |
| vencimento | Data de vencimento do título. |
| resultado | Resultado do exame ou da inspeção. |

### beneficios.csv

VR, VA, vale-transporte e fretado por contrato e cargo, com coparticipação.

800 linhas · 14 colunas

| Coluna | O que é |
| --- | --- |
| contrato_id | Código do contrato (C001 a C100). |
| cargo | Cargo do posto. |
| vr_dia | VR por dia do cargo. |
| dias_mes | Dias de trabalho no mês (22 na escala 5x2, 15 na 12x36). |
| coparticipacao_vr_pct | Parte do VR descontada do colaborador. |
| vr_empresa_mes | Custo mensal de VR para a empresa, por colaborador. |
| va_empresa_mes | Custo mensal de VA para a empresa, por colaborador. |
| vt_dia | Valor do vale-transporte por dia. |
| desconto_6pct_mes | Desconto legal de 6% do salário base no vale-transporte. |
| vt_empresa_mes | Custo mensal de vale-transporte para a empresa, por colaborador. |
| fretado_mes | Custo mensal do transporte fretado, quando o contrato usa fretado. |
| ajuda_combustivel_mes | Ajuda de combustível, quando prevista. |
| transporte_empresa_mes | Custo mensal de transporte (vale-transporte ou fretado). |
| beneficios_empresa_mes | Soma dos benefícios por colaborador no mês. |

### colaboradores.csv

Cadastro de todos os colaboradores, ativos e desligados, com cargo, escala, centro de custo, admissão, desligamento e salário do posto.

5.000 linhas · 15 colunas

| Coluna | O que é |
| --- | --- |
| funcionario_id | Código do colaborador. |
| matricula | Matrícula interna. |
| nome | Nome da pessoa. |
| data_nascimento | Data de nascimento. |
| sexo | Sexo informado no cadastro. |
| cargo | Cargo do posto. |
| contrato_id | Código do contrato (C001 a C100). |
| centro_custo | Centro de custo. |
| escala | Escala do posto (5x2 ou 12x36). |
| dias_mes | Dias de trabalho no mês (22 na escala 5x2, 15 na 12x36). |
| admissao | Data de admissão. |
| desligamento | Data de desligamento (vazio para quem está ativo). |
| situacao | Situação do registro. |
| salario_base | Salário base do cargo, antes de adicionais. |
| salario_posto | Salário do posto: base mais adicionais. É a referência da folha. |

### desligamentos.csv

Desligamentos com tipo, motivo, tempo de casa e aviso prévio.

1.488 linhas · 10 colunas

| Coluna | O que é |
| --- | --- |
| funcionario_id | Código do colaborador. |
| nome | Nome da pessoa. |
| contrato_id | Código do contrato (C001 a C100). |
| cargo | Cargo do posto. |
| admissao | Data de admissão. |
| data_desligamento | Data de desligamento. |
| tempo_casa_meses | Tempo de casa em meses. |
| tipo | Tipo do registro. |
| motivo | Motivo registrado. |
| aviso_previo | Aviso prévio trabalhado ou indenizado. |

### ferias.csv

Período aquisitivo, limite legal e gozo de férias. Status Vencida é passivo.

5.000 linhas · 9 colunas

| Coluna | O que é |
| --- | --- |
| funcionario_id | Código do colaborador. |
| contrato_id | Código do contrato (C001 a C100). |
| cargo | Cargo do posto. |
| periodo_aquisitivo_inicio | Início do período aquisitivo de férias. |
| periodo_aquisitivo_fim | Fim do período aquisitivo: a partir daí começam os 12 meses para gozar. |
| limite_para_gozo | Data limite para gozar sem virar férias vencidas. |
| gozo_inicio | Início do gozo das férias. |
| dias | Dias de férias. |
| status | Situação da solicitação. |

### ficha_epi.csv

Entrega de uniforme e EPI por colaborador, com CA e validade (a partir de dez/25).

5.000 linhas · 9 colunas

| Coluna | O que é |
| --- | --- |
| funcionario_id | Código do colaborador. |
| contrato_id | Código do contrato (C001 a C100). |
| cargo | Cargo do posto. |
| produto_id | Código do produto. |
| descricao | Descrição do item. |
| quantidade | Quantidade. |
| data_entrega | Data de entrega do uniforme ou EPI. |
| ca | Certificado de Aprovação do EPI. |
| validade | Validade do item entregue. |

### folha_mensal.csv

Folha por contrato, cargo e mês. O total é a mesma linha de mão de obra que entra na conta do contrato na Controladoria.

5.000 linhas · 14 colunas

| Coluna | O que é |
| --- | --- |
| contrato_id | Código do contrato (C001 a C100). |
| cargo | Cargo do posto. |
| mes | Mês de competência (AAAA-MM). |
| ativos | Colaboradores ativos no fim do mês. |
| salarios | Salários do mês, sem encargos. |
| encargos | Encargos e provisões sobre a folha. |
| vr | Custo de vale-refeição no mês. |
| va | Custo de vale-alimentação no mês. |
| transporte | Forma de transporte do contrato (vale-transporte ou fretado). |
| cobertura_faltas | Custo de cobrir as ausências do mês, com o adicional do contrato. |
| horas_extras | Horas extras do mês (quantidade, no ponto; valor com encargos, na conta do contrato). |
| provisao_rescisao |  |
| rescisoes_realizadas |  |
| total | Total da linha. |

### headcount_mensal.csv

Previsto (cláusula 3 do contrato) × ativo por contrato, cargo e mês, com admitidos, desligados e vagas em aberto.

5.000 linhas · 8 colunas

| Coluna | O que é |
| --- | --- |
| contrato_id | Código do contrato (C001 a C100). |
| cargo | Cargo do posto. |
| mes | Mês de competência (AAAA-MM). |
| previsto | Postos previstos na cláusula 3. |
| ativos | Colaboradores ativos no fim do mês. |
| admitidos | Admitidos no mês. |
| desligados | Desligados no mês. |
| vagas_abertas | Postos previstos sem colaborador ativo. |

### ocorrencias.csv

Cada falta, atestado médico ou atraso, com data e colaborador. É a origem da ficha de presença e do custo de cobertura.

5.000 linhas · 4 colunas

| Coluna | O que é |
| --- | --- |
| funcionario_id | Código do colaborador. |
| contrato_id | Código do contrato (C001 a C100). |
| data | Data do registro. |
| tipo | Tipo do registro. |

### ponto_mensal.csv

Ficha de presença de cada colaborador por mês: dias previstos e trabalhados, faltas, atestados, atrasos e horas extras.

5.000 linhas · 12 colunas

| Coluna | O que é |
| --- | --- |
| funcionario_id | Código do colaborador. |
| contrato_id | Código do contrato (C001 a C100). |
| cargo | Cargo do posto. |
| mes | Mês de competência (AAAA-MM). |
| escala | Escala do posto (5x2 ou 12x36). |
| dias_previstos | Dias de trabalho previstos no mês para o colaborador. |
| faltas | Faltas não justificadas no mês. |
| atestados | Atestados médicos no mês. |
| atrasos | Atrasos no mês. |
| dias_trabalhados | Dias previstos menos faltas e atestados. |
| horas_extras | Horas extras do mês (quantidade, no ponto; valor com encargos, na conta do contrato). |
| valor_horas_extras | Valor das horas extras, com adicional de 50% e sem encargos. |

### rescisoes.csv

Verbas de cada rescisão: saldo, aviso, férias, 13º, multa de FGTS e total.

1.488 linhas · 14 colunas

| Coluna | O que é |
| --- | --- |
| funcionario_id | Código do colaborador. |
| contrato_id | Código do contrato (C001 a C100). |
| cargo | Cargo do posto. |
| data | Data do registro. |
| tipo | Tipo do registro. |
| saldo_salario | Saldo de salário dos dias trabalhados no mês do desligamento. |
| aviso_previo_indenizado | Aviso prévio pago em dinheiro. |
| ferias_vencidas | Férias não gozadas dentro do prazo legal. |
| ferias_proporcionais | Férias proporcionais aos meses do período aquisitivo em curso. |
| um_terco_ferias | Um terço constitucional sobre as férias. |
| decimo_terceiro | 13º salário proporcional aos meses do ano. |
| multa_fgts | Multa de 40% sobre o FGTS, nos casos sem justa causa. |
| descontos | Descontos legais sobre as verbas. |
| total_rescisao | Total da rescisão. |

### salarios.csv

Salário base, adicional e salário do posto por contrato e cargo (Anexo II).

800 linhas · 6 colunas

| Coluna | O que é |
| --- | --- |
| contrato_id | Código do contrato (C001 a C100). |
| cargo | Cargo do posto. |
| salario_base | Salário base do cargo, antes de adicionais. |
| adicional | Adicional pago sobre o salário base. |
| motivo_adicional | Motivo do adicional (insalubridade, noturno e outros). |
| salario_posto | Salário do posto: base mais adicionais. É a referência da folha. |

### treinamentos.csv

Treinamentos e reciclagens por colaborador. A coluna vigente marca o registro mais recente, que é onde se olha para saber quem está vencido.

5.000 linhas · 10 colunas

| Coluna | O que é |
| --- | --- |
| funcionario_id | Código do colaborador. |
| contrato_id | Código do contrato (C001 a C100). |
| cargo | Cargo do posto. |
| treinamento | Nome do treinamento. |
| data | Data do registro. |
| carga_horaria | Carga horária em horas. |
| validade_meses | Validade do treinamento em meses (0 quando não tem reciclagem). |
| vencimento | Data de vencimento do título. |
| situacao | Situação do registro. |
| vigente | Sim no registro mais recente da pessoa naquele treinamento: é nele que se olha o vencimento. |

### turnover_mensal.csv

Rotatividade por contrato e mês: quadro, admitidos, desligados e turnover.

1.200 linhas · 8 colunas

| Coluna | O que é |
| --- | --- |
| contrato_id | Código do contrato (C001 a C100). |
| mes | Mês de competência (AAAA-MM). |
| quadro_inicial | Ativos no primeiro dia do mês. |
| admitidos | Admitidos no mês. |
| desligados | Desligados no mês. |
| quadro_final | Ativos no último dia do mês. |
| quadro_medio | Média entre quadro inicial e final. |
| turnover_pct | Rotatividade do mês: média de admitidos e desligados sobre o quadro médio. |
