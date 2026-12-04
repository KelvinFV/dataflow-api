# Histórico de snapshots de estoque

## Estado

Etapa implementada. Cada arquivo de estoque válido cria um snapshot histórico imutável e substitui o saldo atual na mesma transação. A migração `0003_historico_estoque` registra a posição que já existia como snapshot inicial, quando há produtos.

## Contrato da API

- `GET /api/v1/inventory/history?limit=20&offset=0` lista as importações mais recentes, com `limit` entre 1 e 100, `offset` não negativo e contagem total.
- `GET /api/v1/inventory/history/snapshots/{snapshot_id}` retorna o resumo e os produtos preservados no snapshot. O filtro `product_id` limita a lista a uma posição.
- Snapshot inexistente retorna `404`; parâmetros ou identificadores inválidos retornam `422` no envelope padrão de erros.

## Comportamento da migração

O upgrade cria tabelas para snapshots e posições. Se `inventory_items` já contiver produtos, grava um primeiro snapshot com as contagens e a data mais recente de atualização encontrada. Se a tabela estiver vazia, o histórico inicia vazio. O downgrade remove apenas as tabelas históricas e mantém `inventory_items`.

## Dashboard

A seção **Histórico de estoque** lista snapshots paginados, com data, produtos monitorados, itens em estoque baixo e itens esgotados. É possível escolher duas importações e comparar o saldo de um produto.

## Critérios cobertos

- Uma importação válida grava o snapshot e substitui o saldo atual atomicamente.
- Um CSV inválido não cria snapshot nem altera o saldo atual.
- O histórico tem ordenação temporal decrescente e paginação limitada.
- A consulta histórica preserva os dados de cada posição sem depender do saldo atual.
- Testes de integração verificam importação, filtros, paginação, snapshots inexistentes e migração inicial; testes do dashboard cobrem listagem e comparação.

## Limitações

O snapshot da migração representa somente o saldo no momento da atualização; não recupera posições passadas que nunca foram salvas. O histórico não registra movimentações entre arquivos e ainda não tem política automática de retenção. Cada importação mantém uma cópia de todos os produtos enviados.
