# Suprimentos e PCM — Nimbus Facilities (dados fictícios)

Produtos, fornecedores, preços, solicitações, notas fiscais, estoque e inventário.

Todos os dados desta pasta são fictícios, criados para estudo de RAG e agentes.

## Documentos desta área

- `documentos/politica_de_compras.md`
- `documentos/procedimento_de_inventario.md`

## Dicionário de dados

### anexo_materiais.csv

Anexo I de cada contrato: quantidade mensal prevista por produto.

3.057 linhas · 3 colunas

| Coluna | O que é |
| --- | --- |
| contrato_id | Código do contrato (C001 a C100). |
| produto_id | Código do produto. |
| qtd_mensal_prevista | Quantidade mensal prevista no Anexo I do contrato. |

### contratos_fornecedores.csv

Vigência, índice de reajuste e prazo de pagamento por fornecedor.

15 linhas · 9 colunas

| Coluna | O que é |
| --- | --- |
| fornecedor_id | Código do fornecedor. |
| razao_social | Razão social do fornecedor. |
| categorias | Categorias atendidas pelo fornecedor. |
| vigencia_inicio | Início da vigência. |
| vigencia_fim | Fim da vigência. |
| indice_reajuste | Índice de reajuste do contrato (IPCA, IGP-M ou INPC). |
| prazo_pagamento_dias | Prazo de pagamento acordado com o fornecedor. |
| homologado | Se o fornecedor é homologado. |
| situacao | Situação do registro. |

### cotacoes.csv

Três cotações por item e mês, com a escolhida marcada.

1.440 linhas · 6 colunas

| Coluna | O que é |
| --- | --- |
| cotacao_id | Código da cotação (os três fornecedores de uma cotação dividem o mesmo código). |
| mes | Mês de competência (AAAA-MM). |
| produto_id | Código do produto. |
| fornecedor_id | Código do fornecedor. |
| preco | Preço cotado. |
| escolhido | Se esta cotação foi a escolhida. |

### estoque.csv

Saldo do almoxarifado por contrato, mês, categoria e item, com situação (em estoque, reserva técnica ou parado) e data de entrada.

5.000 linhas · 10 colunas

| Coluna | O que é |
| --- | --- |
| contrato_id | Código do contrato (C001 a C100). |
| mes | Mês de competência (AAAA-MM). |
| categoria | Categoria do item. |
| item_id | Código do item no almoxarifado. |
| descricao | Descrição do item. |
| quantidade | Quantidade. |
| valor_unitario | Valor unitário em reais. |
| valor_total | Valor total em reais. |
| situacao | Situação do registro. |
| data_entrada | Data de entrada do item no almoxarifado. |

### fornecedores.csv

Fornecedores cadastrados.

15 linhas · 2 colunas

| Coluna | O que é |
| --- | --- |
| fornecedor_id | Código do fornecedor. |
| razao_social | Razão social do fornecedor. |

### inventario_mensal.csv

Contagem mensal: saldo do sistema × contado e a divergência.

2.904 linhas · 10 colunas

| Coluna | O que é |
| --- | --- |
| contrato_id | Código do contrato (C001 a C100). |
| mes | Mês de competência (AAAA-MM). |
| data_contagem | Data da contagem do inventário. |
| categoria | Categoria do item. |
| itens | Quantidade de itens contados. |
| saldo_sistema | Saldo registrado no sistema. |
| saldo_contado | Saldo apurado na contagem. |
| divergencia | Diferença entre contado e sistema, em reais. |
| divergencia_pct | Diferença em porcentagem do saldo do sistema. |
| situacao | Situação do registro. |

### notas_fiscais.csv

Notas fiscais de materiais. Nota sem solicitação é compra fora da política.

5.000 linhas · 9 colunas

| Coluna | O que é |
| --- | --- |
| nf_numero | Número da nota fiscal de material. |
| data_emissao | Data de emissão. |
| contrato_id | Código do contrato (C001 a C100). |
| fornecedor_id | Código do fornecedor. |
| produto_id | Código do produto. |
| quantidade | Quantidade. |
| valor_unitario | Valor unitário em reais. |
| valor_total | Valor total em reais. |
| solicitacao_id | Código da solicitação de compra. Vazio na nota significa compra sem solicitação. |

### produtos.csv

Catálogo de materiais, com subcategoria, unidade e fornecedor homologado.

40 linhas · 6 colunas

| Coluna | O que é |
| --- | --- |
| produto_id | Código do produto. |
| descricao | Descrição do item. |
| subcategoria | Subcategoria do produto (químicos, descartáveis, utensílios, uniformes, EPIs e outras). |
| categoria | Categoria do item. |
| unidade | Unidade de medida. |
| fornecedor_homologado | Fornecedor homologado para o produto. |

### solicitacoes.csv

Solicitações de compra abertas pelos contratos, com status.

5.000 linhas · 7 colunas

| Coluna | O que é |
| --- | --- |
| solicitacao_id | Código da solicitação de compra. Vazio na nota significa compra sem solicitação. |
| contrato_id | Código do contrato (C001 a C100). |
| produto_id | Código do produto. |
| quantidade | Quantidade. |
| data_solicitacao | Data da solicitação de compra. |
| solicitante | Quem abriu a solicitação. |
| status | Situação da solicitação. |

### tabela_precos.csv

Preço acordado por fornecedor, produto e mês.

480 linhas · 4 colunas

| Coluna | O que é |
| --- | --- |
| mes | Mês de competência (AAAA-MM). |
| fornecedor_id | Código do fornecedor. |
| produto_id | Código do produto. |
| preco_acordado | Preço acordado com o fornecedor no mês. |
