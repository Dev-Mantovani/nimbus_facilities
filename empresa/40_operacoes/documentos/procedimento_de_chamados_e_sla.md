# Procedimento de chamados e SLA

> Documento fictício da Nimbus Facilities, criado para estudo de RAG e agentes de IA.
> Não é um documento real e não serve de referência jurídica.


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
