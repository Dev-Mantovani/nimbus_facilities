# Corporativo — Nimbus Facilities (dados fictícios)

Estrutura da empresa: organograma, regionais e as políticas que valem para todos.

Todos os dados desta pasta são fictícios, criados para estudo de RAG e agentes.

## Documentos desta área

- `documentos/codigo_de_conduta.md`
- `documentos/organograma.md`

## Dicionário de dados

### organograma.csv

Diretoria, gerências e gestores de contrato, com quem reporta a quem.

16 linhas · 4 colunas

| Coluna | O que é |
| --- | --- |
| area | Área da empresa. |
| cargo | Cargo do posto. |
| nome | Nome da pessoa. |
| reporta_a | A quem o cargo reporta. |

### regionais.csv

As quatro regionais: sede, gerente, contratos, colaboradores e faturamento.

4 linhas · 7 colunas

| Coluna | O que é |
| --- | --- |
| regional | Regional responsável (Sudeste, Sul, Centro-Oeste ou Nordeste). |
| cidade_sede | Cidade sede da regional. |
| gerente_regional | Gerente da regional. |
| contratos | Quantidade de contratos. |
| colaboradores | Quantidade de colaboradores ativos. |
| faturamento_contratado | Faturamento mensal previsto na cláusula 4. |
| cidades | Cidades atendidas. |
