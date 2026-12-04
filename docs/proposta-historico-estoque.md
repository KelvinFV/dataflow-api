# Proposta: histórico de snapshots de estoque

## Estado atual

`inventory_items` contém somente a posição mais recente por produto. Cada novo CSV válido substitui todas as linhas. A API e o dashboard não conseguem comparar snapshots anteriores.

## Plano de implementação

1. Criar uma tabela de snapshots com identificador, data de importação e totais de produtos, alertas e itens esgotados.
2. Criar uma tabela de itens por snapshot, preservando saldo, limite, nome e categoria de cada produto.
3. Alterar a importação para gravar o histórico e atualizar `inventory_items` na mesma transação.
4. Na migração, registrar o estoque atual como o primeiro snapshot histórico, se houver produtos. O downgrade remove somente as tabelas históricas e mantém a tabela atual.
5. Criar consulta paginada dos snapshots mais recentes e consulta dos produtos de um snapshot específico.
6. Adicionar ao dashboard um resumo do histórico de importações e permitir comparar as posições registradas para um produto selecionado.
7. Atualizar README, documentação da API e testes de migração, persistência e interface.

## Arquivos previstos

- `migrations/versions/0003_historico_estoque.py`
- `src/dataflow/adapters/persistence/modelos.py`
- `src/dataflow/adapters/persistence/repositorio_inventario.py`
- `src/dataflow/adapters/http/esquemas.py`
- `src/dataflow/adapters/http/routes/inventario.py`
- `dashboard/src/dados/servico_api.ts`
- `dashboard/src/painel.tsx` e `dashboard/src/painel.css`
- `tests/testes_api_importacoes.py` ou novos testes de estoque, e `dashboard/src/testes/painel.test.tsx`
- `README.md` e `dashboard/README.md`

## Critérios de aceite

- Atualizar o snapshot atual continua atômico e produtos omitidos deixam de constar no saldo atual.
- Cada CSV aceito cria um snapshot imutável; CSV inválido não altera o saldo atual nem cria histórico.
- Uma migração transforma o estoque existente em um snapshot inicial sem perder o saldo atual.
- A consulta de histórico lista snapshots do mais recente para o mais antigo, com paginação limitada.
- A consulta de detalhe retorna os produtos, limites e classificações daquele snapshot, sem misturá-los ao saldo atual.
- O dashboard mostra data e contagens de cada importação e permite comparar o histórico de um produto.
- Os testes cobrem migração, ordenação, paginação, importação válida/inválida e consulta histórica.

## Riscos e decisões

- Cada importação duplica a posição de todos os produtos, aumentando o banco com o tempo. A primeira versão não apagaria histórico automaticamente; uma política de retenção pode ser definida depois, com dados de uso.
- `inventory_items` permanece como consulta rápida do saldo atual, então o repositório grava a mesma posição tanto na tabela atual quanto nas tabelas históricas, em uma única transação.
- O histórico começa com um retrato do saldo atual no momento da migração; não é possível recuperar estados anteriores que nunca foram armazenados.
- O gráfico de comparação é limitado às datas de snapshots importados; não representa movimentações que ocorreram entre dois arquivos.

Esta proposta ainda aguarda aprovação antes da alteração estrutural do banco.
