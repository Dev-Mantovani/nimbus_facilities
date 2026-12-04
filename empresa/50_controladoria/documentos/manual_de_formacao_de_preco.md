# Manual de formação de preço e fechamento do contrato

> Documento fictício da Nimbus Facilities, criado para estudo de RAG e agentes de IA.
> Não é um documento real e não serve de referência jurídica.


## 1. Como o preço é formado
O faturamento mensal contratado sai de uma conta só:

```
faturamento = (mão de obra + materiais) ÷ (1 − meta de lucro − ISS − PIS/COFINS − sede)
```

Onde:

- **mão de obra** = para cada cargo, postos × (salário do posto × fator de encargos + benefícios).
  O fator de encargos cobre INSS, FGTS, férias, 13º e provisões sobre a folha.
- **materiais** = média mensal do Anexo I a preço de tabela.
- **ISS** = alíquota da cidade do contrato (2% a 5%).
- **PIS/COFINS** = 5.5% do faturamento.
- **sede** = 4.5% do faturamento, rateio das despesas corporativas.
- **meta de lucro** = negociada contrato a contrato, de 3.0% a 10.0%.

## 2. O que a planilha NÃO prevê
Este é o ponto que mais explica contrato abaixo da meta, e precisa ser dito com clareza:

1. **Cobertura de faltas.** A planilha prevê o quadro cheio, não o custo de cobrir quem falta.
2. **Hora extra.** Não entra na formação de preço; aparece só no resultado.
3. **Rescisão.** A planilha não provisiona o custo das rescisões do mês. Com a rotatividade
   do setor, esse é um custo recorrente que nasce sem preço correspondente.
4. **Material acima do Anexo I.** O preço considera a quantidade prevista, não a consumida.

Por isso o lucro real de um contrato saudável costuma ficar abaixo da meta da proposta.
Quando a diferença for grande, a Controladoria precisa dizer qual dessas quatro linhas pesou.

## 3. A conta do contrato no fechamento

| Linha | Como se obtém |
| --- | --- |
| Faturamento contratado | Valor da cláusula 4 |
| + Reajuste | Índice da cláusula 4, no mês de aniversário |
| − Glosa de SLA | Cláusula 6, a partir do percentual no prazo do mês |
| = Faturamento real | O que de fato se fatura |
| − Impostos | ISS da cidade + PIS/COFINS |
| − Mão de obra | Salários e encargos, VR, VA, transporte, cobertura de faltas, horas extras e rescisões |
| − Materiais | Notas fiscais do mês, por grupo |
| = Lucro do contrato | Antes do rateio da sede |
| − Despesas da sede | Rateio de 4,5% do faturamento real |
| = Lucro real | É o número que se compara com a meta |

A meta em reais é calculada sobre o faturamento **sem** a glosa: é o lucro que a proposta
prometia. Assim a glosa aparece como perda, e não some da conta.

## 4. Faixas de referência do lucro real
| Faixa | Leitura |
| --- | --- |
| acima de 8% | saudável |
| de 3% a 8% | atenção |
| abaixo de 3% | crítico |

## 5. Fechamento mensal
1. A Controladoria fecha até o 5º dia útil, com a folha do RH e as notas de Suprimentos.
2. A folha de `20_rh/dados/folha_mensal.csv` tem que bater com a linha de mão de obra.
3. A nota de serviço de cada contrato tem que bater com o faturamento real do mês.
4. Contrato abaixo da meta por dois meses seguidos entra na reunião de resultado.
