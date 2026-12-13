# Analista Operacional IA: RAG + MCP numa empresa de facilities fictícia

Um agente que responde perguntas de gestão como *"Quais contratos tiveram maior aumento de custo com materiais nos últimos 3 meses e o que explica esse aumento?"*. Ele cruza **números** (sistema operacional, sistema de RH e servidor de arquivos da empresa) com **regras** (contratos, política de compras, manual) e separa o que é fato do que é hipótese.

> **Todos os dados são fictícios.** A Nimbus Facilities, seus 100 clientes, 15 fornecedores e cerca de 11 mil funcionários (8,5 mil ativos) foram inventados por um gerador com semente fixa. Qualquer semelhança com empresas ou pessoas reais é coincidência.

## O problema

Numa empresa de terceirização de serviços, a informação fica espalhada: compras e estoque no sistema operacional, quadro de pessoas no sistema de RH, planilhas de controladoria, operação e contratos no servidor de arquivos, regras em contratos e manuais. Para responder uma pergunta simples, alguém cruza tudo isso à mão.

## A arquitetura

```mermaid
flowchart LR
    subgraph Fontes["Origens (fictícias)"]
        API["API do Operacional<br/>Suprimentos e PCM"]
        RHS["API do Sistema de RH<br/>RH e Depto. Pessoal"]
        ARQ["Servidor de arquivos<br/>Corporativo · Contratos<br/>Operação · Controladoria"]
    end
    subgraph Preparo["Preparo, roda antes"]
        ETL["etl/montar_base.py<br/>regras aplicadas 1 vez"]
        RAG["rag/rag.py<br/>chunking + vetores"]
    end
    DB[("base.db<br/>contrato × mês")]
    IDX[("indice/")]
    MCP["agente/servidor_mcp.py<br/>21 ferramentas + 1 prompt"]
    CL["Claude Desktop"]
    API --> ETL --> DB
    RHS --> ETL
    ARQ --> ETL
    API -->|documentos| RAG
    RHS -->|documentos| RAG
    ARQ -->|documentos| RAG --> IDX
    DB --> MCP
    IDX --> MCP
    MCP <--> CL
```

| Camada | Arquivo | O que faz |
| --- | --- | --- |
| Dados | `gerador/gerar_dados.py` | Cria a empresa: contratos, pessoas, notas, orçamento, indicadores, documentos e o gabarito |
| Operacional (API) | `api/app.py` | FastAPI que simula o sistema operacional da empresa e entrega só **Suprimentos e PCM**, com chave de API e paginação |
| Sistema de RH (API) | `api/rh.py` | Segundo sistema, também em FastAPI e com chave própria, só de **RH e Departamento Pessoal**: colaboradores, ponto, folha, férias, ASO, movimentação e rescisões |
| Servidor de arquivos | `servidor/arquivos.py` | Segundo serviço, com login e senha, que simula o servidor de rede com as planilhas e documentos de **Corporativo, Comercial e Contratos, Operação e Controladoria** |
| Base gerencial | `etl/montar_base.py` | Puxa do Operacional (API) e do servidor de arquivos e grava um SQLite com as mesmas chaves (`contrato_id`, `mes`) e regras aplicadas uma vez |
| RAG | `rag/rag.py` | Indexa contratos e políticas, em modo semântico (embeddings) ou léxico (TF-IDF), com filtro por contrato |
| Agente | `agente/servidor_mcp.py` | Servidor MCP com as ferramentas que o Claude usa |
| Avaliação | `avaliacao/avaliar.py` | Confere base, busca e ferramentas contra o gabarito, sem gastar chamada de LLM |

### Por que uma base gerencial no meio?

Ligar o agente direto na API funciona numa demonstração, mas falha no dia a dia. São 37 mil itens de nota por ano, regras como "ativo é quem está no quadro no último dia do mês" e "o mês corrente está incompleto", e chaves diferentes em cada sistema. A base aplica tudo isso uma vez. As ferramentas ficam simples, e a mesma pergunta dá sempre o mesmo número.

### As ferramentas do agente

| Ferramenta | Tipo | Para quê |
| --- | --- | --- |
| `visao_geral` | Objetiva | Panorama da carteira: custo × orçamento, custo por ativo, SLA, não conformidades |
| `ranking_variacao` | Objetiva | Contratos que mais subiram ou caíram numa categoria, com custo por ativo |
| `explicar_variacao` | Objetiva | Abre a variação em efeito preço × efeito quantidade, itens novos, fornecedores e quadro |
| `resumo_contrato` | Objetiva | Ficha do contrato: orçamento, absenteísmo, SLA, satisfação |
| `decomposicao_carteira` | Objetiva | Estrutura de custo em % do faturamento (bateram × não bateram a meta), mediana, faixas de lucro e SLA abaixo da meta: separa problema de operação de problema de formação de preço |
| `ranking_lucro` | Objetiva | Quantos contratos bateram a meta de lucro, piores e melhores lucros, quem ficou mais longe da meta, glosas e maiores quedas de lucro |
| `resultado_contrato` | Objetiva | A conta do contrato mês a mês: faturamento contratado, reajuste, glosa, faturamento real, ticket médio, custos (salários e encargos, VA, transporte, cobertura, materiais), lucro real e meta |
| `beneficios_contrato` | Objetiva | VA e transporte por cargo do contrato (VA/dia, dias, coparticipação, cesta, VT com desconto de 6%, fretado) e o custo mensal |
| `estoque_contrato` | Objetiva | Estoque nos almoxarifados: carteira (maiores, cobertura acima do limite, equipamentos parados) ou um contrato item a item |
| `consultar_base` | Livre | SELECT somente leitura para o que as outras não cobrem |
| `ponto_contrato` | RH | Ficha de presença mês a mês: faltas, atestados, atrasos, horas extras e ausências por posto, contra a referência de 0,40 do manual |
| `movimentacao_contrato` | RH | Admissões, desligamentos, turnover, rescisões e custo de rescisão, e se a provisão cobre o realizado |
| `pendencias_rh` | RH | Férias vencidas, ASO periódico vencido, reciclagem vencida e vagas em aberto, por contrato ou na carteira |
| `vencimentos_carteira` | Contratos | Contratos que vencem nos próximos N dias, situação do aceite da prorrogação, SLA e lucro, e a receita mensal em risco |
| `renovacao_contrato` | Contratos | Prazo e ciclo de vencimento do contrato, resposta do cliente, histórico de prorrogações e o que o Comercial precisa resolver antes de pedir o aceite |
| `aditivos_contrato` | Contratos | Quadro previsto na cláusula 3 contra o ativo e os termos aditivos; avisa quando o quadro mudou SEM aditivo |
| `chamados_contrato` | Operações | Chamados do mês por tipo, quantos ficaram fora do prazo e a série do percentual no prazo: o detalhe que explica o SLA |
| `inventario_contrato` | Suprimentos | Contagem do almoxarifado contra o sistema, com a tolerância de 2% |
| `contas_a_receber` | Controladoria | Títulos por contrato, com vencimento, situação e dias de atraso |
| `buscar_documentos` | Texto | RAG nos contratos e políticas, com filtro por `contrato_id` |

E o prompt `relatorio_gerencial`, que fixa o formato da resposta: Resumo, Fatos com fonte, Hipóteses com evidência e grau, Próximos passos, O que falta.

## Cada contrato tem as suas regras

### A conta do contrato (linguagem de diretoria)

| Linha | Como é calculado |
| --- | --- |
| Faturamento contratado | valor mensal da cláusula 4 |
| + Reajuste | índice do contrato (IPCA, IGP-M, INPC) a partir do mês de aniversário |
| − Glosa | desconto por nível de serviço, pela regra da cláusula 6 |
| **= Faturamento real** | o que de fato entra |
| − Impostos | ISS da cidade (2% a 5%) + PIS/COFINS efetivo de 5,5% |
| − Custo de mão de obra | salários e encargos, VR (vale-refeição), VA (vale-alimentação), transporte (VT ou fretado), cobertura de faltas, horas extras e provisão de rescisão |
| − Custo de materiais | notas fiscais do mês, abertas em materiais de limpeza, uniformes, EPIs, ferramentas e utensílios, e outros (copa, manutenção, jardinagem) |
| **= Lucro do contrato** | margem de contribuição |
| − Despesas da sede | 4,5% do faturamento (administração, comercial, RH e TI) |
| **= Lucro real** | em R$ e em % do faturamento real: o que o contrato deixa na empresa |
| Meta de lucro | % de lucro real definido no Anexo II de cada contrato (3% a 10%) |
| **Bateu a meta?** | Sim quando o lucro real ≥ meta; o dossiê mostra quanto sobrou ou faltou e em quantos meses do ano bateu |

Também por contrato: **ticket médio real** (faturamento real ÷ postos ativos) e postos ativos contra previstos.

O laboratório abre no **Painel da carteira**: faturamento real, lucro real contra a meta mês a mês, quantos contratos bateram a meta, glosas, a conta da carteira aberta (impostos, mão de obra com VR, VA e transporte, materiais, sede) e o capital preso em estoque. Cada contrato da lista vira uma pergunta para o agente com um clique.

### Benefícios e estoque (cada contrato com a sua regra)

- **VR (vale-refeição)**: por dia trabalhado; parte da convenção coletiva da regional (Sudeste R$ 32, Sul R$ 34, Centro-Oeste R$ 30, Nordeste R$ 26) e cada contrato negocia até 25% acima. Igual para todos ou maior para liderança (+35% encarregado e supervisor, +15% técnico). Coparticipação do empregado de 0% a 20%.
- **VA (vale-alimentação)**: valor mensal fixo (R$ 150 a R$ 250), pago em pouco mais da metade dos contratos.
- **Transporte**: vale-transporte = tarifa da cidade × conduções × 2 × dias, menos 6% do salário base (desconto legal). Indústrias e CDs podem ter ônibus fretado no lugar do VT; alguns supervisores recebem ajuda de combustível.
- **Dias**: controlador de acesso em 12x36 recebe 15 dias de benefício; os demais, 22.
- O **fator de encargos** (1,68 a 1,85) cobre só encargos sociais e trabalhistas. Benefícios entram à parte no custo de mão de obra.
- **Estoque (ativo)**: só contratos com almoxarifado no local (cláusula 8). Materiais (cobertura em meses de consumo), uniformes e EPIs (reserva sobre o quadro) e equipamentos (reserva técnica ou parado). Estoque não entra no lucro do mês; o custo entra pela nota fiscal. Limites no manual operacional: materiais até 1,5 mês, reserva de uniformes até 10% do quadro, equipamento parado mais de 60 dias deve ser remanejado.

Os contratos não seguem uma tabela única. Cada um traz, no próprio texto, a **cláusula 6** com um de quatro modelos de glosa de SLA (A: 2% após dois meses; B: escalonada, 1% por ponto até 5%; C: 3% após três meses; D: sem glosa, com direito a rescisão) e o **Anexo II**, a planilha de formação de preço. O Anexo II traz os salários por posto (piso da regional, negociação, insalubridade, periculosidade, gratificação), o fator de encargos, o adicional da cobertura de faltas e a meta de lucro. O faturamento contratado sai dessa planilha: custo ÷ (1 − meta de lucro). A base aplica as mesmas regras (`dim_salario`, `dim_contrato`), e o agente pode conferir lendo o contrato.

### Por que tantos contratos ficam abaixo da meta

A planilha de formação de preço (Anexo II) prevê o quadro cheio e os materiais do Anexo I. Ela **não**
prevê quatro custos que a operação tem todo mês: cobertura de faltas, horas extras, provisão de
rescisão e material acima do previsto. Com rotatividade e absenteísmo reais, isso tira alguns pontos
do resultado, e por isso o lucro real de um contrato saudável costuma ficar abaixo da meta da
proposta. Em out/2026, o lucro real mediano da carteira é de cerca de 5,2%, com 75 dos 100 contratos
abaixo da meta e 25 batendo a meta.

Isso é de propósito: é a resposta que a Controladoria precisa dar quando o diretor pergunta por que
um contrato "bom" não bate a meta. O manual de formação de preço
(`empresa/50_controladoria/documentos/manual_de_formacao_de_preco.md`) diz isso com todas as letras,
e a provisão de rescisão de cada contrato pode ser comparada com o realizado em
`empresa/20_rh/dados/rescisoes.csv`.

## As histórias plantadas

O gerador "esconde" seis acontecimentos nos dados. O agente precisa encontrá-los sem saber deles:

| # | Contrato | O que aconteceu | Onde aparece |
| --- | --- | --- | --- |
| H1 | Shopping Aurora | Ala nova em set/2026: +14 auxiliares de limpeza | Quadro sobe e o custo de materiais sobe por efeito quantidade |
| H2 | Hospital Vida | Passa a comprar desinfetante hospitalar fora do Anexo I | Item novo em `explicar_variacao` + cláusula 5 do contrato |
| H3 | Fornecedor Brilho Sul | Reajusta o papel toalha em 15%, acima do limite de 8% da política | Efeito preço no item P008 em vários contratos |
| H4 | Colégio Horizonte | Cerca de 45% das notas sem solicitação de compra | `sem_solicitacao` + política de compras, item 1 |
| H5 | Ed. Corporativo Atlântico | Devolve dois andares: 24 desligamentos | Entre as maiores quedas do ranking |
| H6 | Indústria Pioneiro | Absenteísmo triplica e o SLA cai abaixo da meta | `resumo_contrato` + manual operacional |
| M1 | Shopping Aurora | Meta de lucro de 3%; os 14 postos novos entraram sem termo aditivo (não há aditivo em `aditivos.csv`): faturamento igual, lucro real de cerca de −0,5% para −10,4% em set e −8,9% em out | `ranking_lucro`, `resultado_contrato`, aditivos |
| M2 | Indústria Pioneiro | Glosa escalonada (modelo B) no teto de 5%, mais cobertura de faltas e horas extras, derrubam o lucro real de 5% a 6,6% (jan a jun) para cerca de −2% a partir de jul, contra meta de 7% | `resultado_contrato` + cláusula 6 e Anexo II |
| M3 | Ed. Corporativo Atlântico | O faturamento não foi revisto após a devolução dos andares, e também não há aditivo: lucro real de 3,6% a 7,3% (jan a jul) para cerca de 28% a partir de ago, contra meta de 8% | `ranking_lucro` + regras de resultado |
| H7 | Ed. Corporativo Atlântico | Equipamentos dos andares devolvidos parados no almoxarifado desde 01/08/2026 (cerca de R$ 55,7 mil, mais de 60 dias) e materiais acima de 1,5 mês de consumo | `estoque_contrato` + manual operacional |

Além disso, novembro de 2026 vai só até o dia 20, de propósito. Uma análise que não percebe isso enxerga uma "queda" falsa. As ferramentas cortam o mês incompleto sozinhas e avisam.

## Como rodar

Requisitos: Python 3.10 ou mais novo.

```bash
git clone https://github.com/Dev-Mantovani/nimbus_facilities.git && cd nimbus_facilities
python -m venv .venv
# Windows: .venv\Scripts\activate     Mac/Linux: source .venv/bin/activate
pip install -r requirements.txt

# 1. gerar a empresa fictícia (os dados já vêm no repositório; isto recria igual)
python gerador/gerar_dados.py

# 2. subir as três origens, cada uma num terminal
uvicorn api.app:app --port 8000
#    Operacional (Suprimentos e PCM): http://127.0.0.1:8000/docs  (chave: demo-nimbus)
uvicorn api.rh:app --port 8200
#    Sistema de RH:           http://127.0.0.1:8200/docs  (chave: demo-rh)
uvicorn servidor.arquivos:app --port 8100
#    explore em http://127.0.0.1:8100/docs  (usuário: diretoria, senha: nimbus-arquivos)

# 3. em outro terminal: montar a base gerencial a partir das três origens
python etl/montar_base.py

# 4. indexar os documentos (baixados das três origens; sem os serviços, lê a pasta empresa/)
python rag/rag.py indexar            # semântico (baixa o modelo na 1ª vez)
python rag/rag.py indexar --lexico   # alternativa sem download

# 5. avaliar
python avaliacao/avaliar.py

# 6. testar as ferramentas sem o Claude
python agente/servidor_mcp.py --teste
```

### Ligar no Claude Desktop

Em **Configurações › Desenvolvedor › Editar configuração**, acrescente ao `claude_desktop_config.json`, com caminhos completos e o Python do `.venv`:

```json
{
  "mcpServers": {
    "analista-operacional": {
      "command": "C:\\caminho\\analista-operacional-ia\\.venv\\Scripts\\python.exe",
      "args": ["C:\\caminho\\analista-operacional-ia\\agente\\servidor_mcp.py"]
    }
  }
}
```

No Mac/Linux o Python fica em `.venv/bin/python`. Reinicie o Claude Desktop. Para ver as ferramentas como o Claude vê, use o inspetor: `mcp dev agente/servidor_mcp.py`.

O servidor usa o SDK oficial do MCP para Python **2.x** (`from mcp.server.mcpserver import MCPServer`). Tutoriais antigos usam `FastMCP`, nome da versão 1.

## Laboratório no navegador (sem instalar nada)

A pasta `lab/` tem uma versão do agente que roda inteira no navegador. As mesmas ferramentas foram reescritas em JavaScript (`lab/ferramentas.js`) sobre a base exportada por `python lab/exportar.py` (e `python lab/exportar_origens.py` para o painel "De onde vêm os dados"). Aberto dentro do Claude, o chat funciona como uma **mesa de agentes**: você pergunta ao Gestor, ele divide a pergunta, delega aos especialistas (Suprimentos, Contratos, Controladoria, Pessoas) e junta as respostas num relatório com fatos, hipóteses com grau de certeza, próximos passos e o que falta confirmar. O relatório pode ser baixado em PDF ou salvo no Google Drive. Fora do Claude, as abas de ferramentas, busca, base e origens funcionam normalmente.

Para servir localmente: `python -m http.server` dentro de `lab/` e abra `http://localhost:8000`.

## Avaliação

`python avaliacao/avaliar.py` confere três camadas contra o gabarito que o gerador grava em `avaliacao/gabarito.json`:

| Camada | O que confere | Nota no modo léxico |
| --- | --- | --- |
| Base gerencial | Números da base = números da origem | 7/7 |
| Busca | Trecho certo entre os 4 primeiros | 6/7 |
| Ferramentas | As 9 histórias aparecem nas saídas | 13/13 |

A busca que falha no modo léxico é instrutiva: "limite de reajuste de fornecedor" perde para as 100 cláusulas de reajuste dos contratos, que repetem a palavra. É o tipo de erro que o modo semântico ou uma busca híbrida resolve. Compare as notas dos dois modos.

### Avaliação com o agente

Com o servidor ligado, use o prompt `relatorio_gerencial` com estas perguntas e aplique a checklist a cada resposta:

1. Quais contratos tiveram maior aumento de custo com materiais nos últimos 3 meses e o que explica esse aumento?
2. Como está a operação no último mês? Onde devo olhar primeiro?
3. Por que o SLA da Indústria Pioneiro caiu?
4. Temos compras fora da política? Onde e quanto?
5. Uniformes e EPIs estão acima do orçamento. Por quê?
6. Quais contratos vencem nos próximos 90 dias e o que o Comercial precisa resolver antes de pedir a prorrogação?
7. O Shopping Aurora vence em poucos dias. Dá para pedir o aceite agora?
8. Quanto da receita mensal está em risco por aceite atrasado ou cliente em risco?

- [ ] Os números batem com `avaliar.py` ou com uma consulta direta na base?
- [ ] Cada número tem período e fonte?
- [ ] Fatos e hipóteses estão separados, com evidência para cada hipótese?
- [ ] O agente leu o contrato antes de chamar algo de "fora do previsto"?
- [ ] O mês incompleto ficou de fora?
- [ ] Nas perguntas de vencimento, aplicou a regra de 90 dias para pedir o aceite e 30 dias para o cliente responder, e cruzou com SLA, glosa, lucro e aditivo?
- [ ] Quando falta dado, ele diz o que falta em vez de inventar?

## Estrutura

```
analista-operacional-ia/
├── gerador/
│   ├── gerar_dados.py         núcleo: contratos, pessoas, compras, estoque, financeiro
│   ├── area_rh.py             ficha de presença, movimentação, folha, férias, saúde, EPI
│   ├── area_empresa.py        operações, controladoria, suprimentos, comercial, corporativo
│   ├── documentos_areas.py    CCTs, POPs, procedimentos e manuais de cada área
│   └── organizar.py           arruma em empresa/<área> e escreve o dicionário de dados
├── empresa/                   a empresa fictícia, uma pasta por área
│   ├── 00_corporativo/        organograma, regionais, código de conduta
│   ├── 10_comercial_contratos/ 100 contratos, cadastro, aditivos, reajustes, ciclos de vencimento e prorrogação
│   ├── 20_rh/                 colaboradores, ponto, folha, rescisões, férias, ASO, EPI
│   ├── 30_suprimentos/        produtos, preços, notas, solicitações, estoque, inventário
│   ├── 40_operacoes/          chamados, SLA, escalas, postos, inspeções
│   └── 50_controladoria/      conta do contrato, orçamento, impostos, DRE
│       └── cada área tem dados/, documentos/ e README.md (dicionário de dados)
├── api/app.py                 sistema Operacional fictício (Suprimentos e PCM) em FastAPI
├── api/rh.py                  sistema de RH fictício (RH e Depto. Pessoal) em FastAPI
├── api/comum.py               peças compartilhadas pelas duas APIs
├── servidor/arquivos.py       servidor de arquivos fictício (Corporativo, Contratos, Operação, Controladoria)
├── openbot/                   primeira fase: agentes no OpenBot (guia e modelo de relatório)
├── etl/montar_base.py         Operacional + sistema de RH + servidor de arquivos → base.db
├── rag/rag.py                 índice e busca nos documentos
├── agente/servidor_mcp.py     servidor MCP
├── avaliacao/                 gabarito.json + avaliar.py
└── lab/                       laboratório no navegador (HTML + JS)
```

A base tem **43 tabelas e 125 documentos**, divididos em seis áreas. O `README.md` de cada área é o
dicionário de dados: o que cada arquivo é e o que cada coluna significa. As áreas fecham entre si:
a folha do RH é a mesma linha de mão de obra da Controladoria, os chamados somam exatamente o SLA
de Operações, e as notas de serviço somam o faturamento real de cada contrato.

### Vencimento e prorrogação dos contratos

Cada contrato tem prazo de 5 anos (70%), 10 anos (20%) ou 1 ano (10%, contratos emergenciais). Todo aniversário do início é um vencimento: o Comercial pede o aceite da prorrogação ao cliente 90 dias antes, o cliente responde em 30 dias e o silêncio até o vencimento encerra o contrato. A tabela `ciclos_renovacao` guarda um registro por contrato e por ano de vigência, com o pedido, a resposta, o reajuste proposto e o motivo quando o cliente está em risco. As ferramentas `vencimentos_carteira` e `renovacao_contrato` cruzam o vencimento com a saúde do contrato (SLA, glosa, lucro e aditivo pendente). Histórias plantadas: C001 vence em 7 dias sem o aditivo de +14 postos regularizado e C003 está em risco por causa do SLA.

## Próximos passos

- Hospedar as três origens num serviço gratuito (Render, Railway ou similar) para o leitor testar as APIs sem instalar nada.
- Fase 2: escritório 2.5D em que os agentes aparecem conversando.

## Licença

MIT. Dados e documentos fictícios, livres para estudo.
