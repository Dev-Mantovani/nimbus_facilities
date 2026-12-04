# Política de férias, absenteísmo e cobertura

> Documento fictício da Nimbus Facilities, criado para estudo de RAG e agentes de IA.
> Não é um documento real e não serve de referência jurídica.


## 1. Férias
1. O período aquisitivo é de 12 meses. O gozo deve ocorrer nos 12 meses seguintes.
2. Passado esse prazo, as férias ficam **vencidas** e a empresa paga em dobro. É passivo, e o RH
   acompanha em `ferias.csv` pelo status `Vencida`.
3. A programação de férias é feita com 60 dias de antecedência, junto com o plano de cobertura do posto.
4. Não se programa férias de mais de 20% da equipe do mesmo cargo no mesmo mês.

## 2. Absenteísmo
1. Falta, atestado médico e atraso são registrados em `ocorrencias.csv` e consolidados em
   `ponto_mensal.csv`.
2. A referência de ausências é de **0,40 por posto por mês**. Acima disso, o contrato entra em plano
   de ação com o gestor.
3. Três faltas não justificadas em 30 dias geram advertência; a reincidência vai para o jurídico.

## 3. Cobertura
1. A ausência é coberta por folguista ou por prorrogação de jornada da própria equipe.
2. A cobertura por folguista entra no custo do contrato como **cobertura de faltas**, com o adicional
   previsto no Anexo II do contrato.
3. A prorrogação de jornada entra como **hora extra**, com adicional de 50%, e precisa de autorização
   prévia do encarregado e do gestor.
4. Posto descoberto por mais de um turno conta como chamado fora do prazo e pode gerar glosa.

## 4. Leitura conjunta
Absenteísmo alto costuma aparecer três vezes na mesma conta: mais cobertura, mais hora extra e
SLA pior. Quando o contrato tem glosa por SLA, o efeito no lucro é maior ainda.
