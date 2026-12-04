# Procedimento de admissão e desligamento

> Documento fictício da Nimbus Facilities, criado para estudo de RAG e agentes de IA.
> Não é um documento real e não serve de referência jurídica.


## 1. Abertura da vaga
1. A vaga nasce de uma reposição (alguém saiu) ou de uma ampliação de posto.
2. Ampliação de posto só é aberta com termo aditivo assinado. Sem aditivo, a vaga não é autorizada,
   porque a folha sobe e o faturamento não.
3. O gestor do contrato abre a vaga no RH informando contrato, cargo, escala e data de início.

## 2. Admissão
1. Exame admissional (ASO) antes do primeiro dia. Sem ASO apto, o colaborador não entra em posto.
2. Entrega do kit de uniforme e EPI, com registro na ficha individual (`ficha_epi.csv`), com CA e validade.
3. Integração de novos colaboradores (4 horas) na primeira semana.
4. Treinamentos obrigatórios do cargo antes de assumir o posto: NR-06 para todos; NR-10 e NR-35 para
   manutenção; brigada de incêndio para controle de acesso.
5. O prazo entre o desligamento e a reposição não deve passar de 15 dias. Posto descoberto vira
   cobertura, hora extra ou chamado fora do prazo.

## 3. Desligamento
1. Tipos: pedido de demissão, sem justa causa, justa causa e fim de contrato de experiência.
2. Exame demissional obrigatório, qualquer que seja o tipo.
3. Devolução de uniforme, EPI, crachá e chaves, com baixa na ficha.
4. Aviso prévio trabalhado ou indenizado, registrado em `desligamentos.csv`.
5. As verbas são calculadas em `rescisoes.csv`: saldo de salário, aviso indenizado, férias vencidas e
   proporcionais com um terço, 13º proporcional, multa de FGTS e descontos legais.

## 4. Desligamento em lote
Redução de escopo pedida pelo cliente exige aditivo antes do desligamento. O RH não processa
desligamento em lote sem o aditivo ou sem autorização escrita da Diretoria de Operações.

## 5. Indicadores
O RH acompanha por contrato: turnover mensal, prazo médio de reposição, vagas em aberto
(`headcount_mensal.csv`) e custo de rescisão do mês.
