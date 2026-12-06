# Política comercial, reajuste e aditivos

> Documento fictício da Nimbus Facilities, criado para estudo de RAG e agentes de IA.
> Não é um documento real e não serve de referência jurídica.


## 1. Formação do preço
O preço de cada contrato sai da planilha de formação de preço (Anexo II): quadro de postos,
salário do posto, fator de encargos, benefícios e materiais do Anexo I, mais impostos,
rateio da sede e a meta de lucro negociada. O detalhe está em
`50_controladoria/documentos/manual_de_formacao_de_preco.md`.

## 2. Reajuste
1. O reajuste é anual, no mês de aniversário do contrato, pelo índice previsto na cláusula 4
   (IPCA, IGP-M ou INPC).
2. O reajuste de salário por convenção coletiva (CCT) pode cair em mês diferente do reajuste
   do contrato. Quando isso acontece, o custo sobe antes do preço, e o resultado do contrato
   cai até o aniversário. Esse descasamento deve ser apontado no fechamento do mês.
3. Reajuste fora da data-base só por reequilíbrio econômico, com memória de cálculo.

## 3. Aditivos
1. Toda mudança de quadro, escopo ou vigência exige termo aditivo assinado antes da execução.
2. Ampliar posto sem aditivo faz a Nimbus pagar a folha sem faturar: é a não conformidade
   comercial mais cara que existe, e aparece como quadro ativo acima do previsto na cláusula 3.
3. Reduzir posto sem aditivo também é irregular: a Nimbus segue faturando um serviço que não
   presta, e o cliente pode pedir devolução.
4. O gestor do contrato é responsável por abrir o pedido de aditivo assim que a mudança for
   solicitada pelo cliente, ainda que verbalmente.

## 4. Como conferir
Cruze `40_operacoes/dados/postos_contrato.csv` (previsto) com
`20_rh/dados/headcount_mensal.csv` (ativo). Toda diferença que durar mais de um mês deve ter
um aditivo em `10_comercial_contratos/dados/aditivos.csv`.

## 5. Aditivos no período

| Tipo | Quantidade |
| --- | --- |
| Ampliação de postos | 18 |
| Inclusão de serviço | 9 |
| Redução de postos | 8 |
| Reequilíbrio econômico | 6 |
| Prorrogação de vigência | 6 |

## 6. Renovação
Todo contrato tem vencimento anual, no aniversário do início da vigência (contratos regulares de 5 ou 10 anos e
emergenciais de 1 ano). O Comercial pede o aceite da prorrogação ao cliente 90 dias antes do vencimento e o
cliente responde em até 30 dias. Cliente que não responde até o vencimento encerra o contrato: o silêncio
não prorroga. A tabela `ciclos_renovacao` registra cada ciclo. O gestor leva ao Comercial
o resultado dos últimos 12 meses, o SLA e as pendências de aditivo. Contrato com lucro real
abaixo da meta por três meses seguidos entra em revisão de preço antes da proposta de renovação.
