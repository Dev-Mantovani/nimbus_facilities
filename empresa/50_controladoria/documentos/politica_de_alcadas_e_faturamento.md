# Política de alçadas e faturamento

> Documento fictício da Nimbus Facilities, criado para estudo de RAG e agentes de IA.
> Não é um documento real e não serve de referência jurídica.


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
