# Operações — Nimbus Facilities (dados fictícios)

Chamados, SLA, satisfação, escalas, postos e inspeções de qualidade nos contratos.

Todos os dados desta pasta são fictícios, criados para estudo de RAG e agentes.

## Documentos desta área

- `documentos/manual_operacional.md`
- `documentos/pop_limpeza_e_portaria.md`
- `documentos/procedimento_de_chamados_e_sla.md`

## Dicionário de dados

### chamados.csv

Cada chamado: tipo, prioridade, prazo, tempo de atendimento e se foi no prazo. A contagem e o percentual no prazo somam exatamente os indicadores.

5.000 linhas · 11 colunas

| Coluna | O que é |
| --- | --- |
| chamado_id | Código do chamado. |
| contrato_id | Código do contrato (C001 a C100). |
| mes | Mês de competência (AAAA-MM). |
| data_abertura | Data de abertura do chamado. |
| tipo | Tipo do registro. |
| prioridade | Prioridade do chamado (Alta, Média ou Baixa). |
| prazo_horas | Prazo de atendimento em horas, conforme a prioridade. |
| horas_para_atender | Horas levadas para atender. |
| data_fechamento | Data de fechamento do chamado. |
| no_prazo | Se o chamado foi atendido dentro do prazo. |
| segmento | Segmento do cliente (Shopping, Hospital, Indústria, Escola, Corporativo e outros). |

### escalas.csv

Escala de cada posto: turno, horário e quantidade.

1.198 linhas · 7 colunas

| Coluna | O que é |
| --- | --- |
| contrato_id | Código do contrato (C001 a C100). |
| cargo | Cargo do posto. |
| posto | Nome do posto na escala. |
| escala | Escala do posto (5x2 ou 12x36). |
| turno | Turno do posto. |
| horario | Horário do posto. |
| quantidade | Quantidade. |

### indicadores.csv

Chamados abertos, percentual no prazo e satisfação por contrato e mês.

1.200 linhas · 5 colunas

| Coluna | O que é |
| --- | --- |
| contrato_id | Código do contrato (C001 a C100). |
| mes | Mês de competência (AAAA-MM). |
| chamados_abertos | Chamados abertos no mês. |
| pct_no_prazo | Percentual de chamados atendidos no prazo. É o número que a cláusula 6 usa. |
| satisfacao_cliente | Nota de satisfação do cliente, de 1 a 5. |

### inspecoes_qualidade.csv

Inspeção mensal por área, com nota e itens não conformes.

3.527 linhas · 8 colunas

| Coluna | O que é |
| --- | --- |
| contrato_id | Código do contrato (C001 a C100). |
| mes | Mês de competência (AAAA-MM). |
| data | Data do registro. |
| area_inspecionada | Área avaliada na inspeção. |
| nota | Nota da inspeção, de 0 a 100. |
| itens_nao_conformes | Itens fora do padrão encontrados na inspeção. |
| resultado | Resultado do exame ou da inspeção. |
| responsavel | Responsável pelo registro. |

### postos_contrato.csv

Postos previstos por contrato e cargo (cláusula 3).

715 linhas · 3 colunas

| Coluna | O que é |
| --- | --- |
| contrato_id | Código do contrato (C001 a C100). |
| cargo | Cargo do posto. |
| postos_previstos | Postos previstos na cláusula 3. |
