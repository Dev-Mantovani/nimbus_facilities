# Procedimento de inventário do almoxarifado

> Documento fictício da Nimbus Facilities, criado para estudo de RAG e agentes de IA.
> Não é um documento real e não serve de referência jurídica.


## 1. Quando
No último dia útil de cada mês, em todos os contratos com almoxarifado no local. O encarregado conduz
a contagem e o gestor do contrato confere.

## 2. O que é contado
1. Materiais de consumo (limpeza, copa, descartáveis).
2. Uniformes e EPIs em estoque, separados do que já foi entregue na ficha individual.
3. Equipamentos, identificados um a um, com a situação: em uso, reserva técnica ou parado.

## 3. Registro
O resultado vai para `inventario_mensal.csv`: saldo do sistema, saldo contado e divergência.

## 4. Tolerância
1. Divergência de até 2% do valor contado é aceita e apenas ajustada.
2. Acima de 2%, o gestor abre justificativa e o PCM refaz a contagem do grupo divergente.
3. Divergência acima de 2% em dois meses seguidos vira auditoria do PCM corporativo.

## 5. Limites de estoque
1. Materiais de consumo: no máximo **1,5 mês** de consumo médio.
2. Uniformes e EPIs de reserva: no máximo **10% do quadro ativo** do contrato.
3. Equipamentos: **uma unidade de reserva técnica por tipo**. Equipamento parado sem uso por mais de
   **60 dias** deve ser remanejado para outro contrato ou devolvido à base regional.

## 6. Capital parado
O PCM publica mensalmente o capital parado da carteira: equipamentos parados há mais de 60 dias,
excedente de reserva técnica acima de uma unidade por tipo e materiais acima de 1,5 mês de consumo.
Estoque é ativo e não entra como custo no mês, mas é dinheiro que não gira.
