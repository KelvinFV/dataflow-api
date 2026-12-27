# Referência técnica

Detalhes de contratos, regras e operação do DataFlow. Para a visão geral e a execução com Docker Compose, consulte o [README](../README.md). Execute os comandos a partir da raiz do repositório.

## Arquivo CSV

O contrato inicial usa CSV separado por vírgulas, codificado em UTF-8 (com ou sem BOM) e com cabeçalho. A ordem das colunas pode variar; nomes de coluna são exatos após remover espaços nas extremidades. Cada linha representa um item de um pedido:

| Coluna | Descrição | Regra inicial |
| --- | --- | --- |
| `sale_id` | Identificador único da linha de venda | Obrigatório e não vazio |
| `order_id` | Identificador do pedido | Obrigatório e não vazio; pode aparecer em várias linhas |
| `occurred_at` | Data e hora da venda | ISO 8601 com fuso horário |
| `product_id` | Identificador do produto | Obrigatório e não vazio |
| `product_name` | Nome do produto | Obrigatório e não vazio |
| `category` | Categoria do produto | Obrigatória e não vazia |
| `quantity` | Quantidade vendida | Número positivo |
| `unit_price` | Preço por unidade em BRL | Número positivo, ponto como separador decimal |

O valor da linha é calculado pelo serviço como `quantity × unit_price`; ele não é recebido do CSV. Quantidade e preço aceitam números decimais finitos maiores que zero, com ponto como separador decimal. A data e hora deve seguir ISO 8601 e incluir fuso horário. Espaços nas extremidades dos valores são removidos antes da validação; os demais valores são preservados. `sale_id`, `order_id` e `product_id` aceitam até 128 caracteres; `product_name` e `category`, até 255.

```csv
sale_id,order_id,occurred_at,product_id,product_name,category,quantity,unit_price
item-001,pedido-100,2026-12-01T10:30:00-03:00,prod-01,Café,Mercearia,2,18.50
item-002,pedido-100,2026-12-01T10:30:00-03:00,prod-02,Filtro de papel,Acessórios,1,9.90
```

O leitor e validador ficam independentes da camada HTTP. Cabeçalho vazio, coluna obrigatória ausente, coluna desconhecida/duplicada, codificação inválida ou CSV malformado rejeitam o arquivo inteiro. Linhas vazias são ignoradas; linha com quantidade de valores diferente do cabeçalho é rejeitada. Erros de conteúdo são reportados por linha e campo, e as demais linhas válidas continuam disponíveis para processamento. `sale_id` duplicado dentro do arquivo rejeita a ocorrência válida posterior; uma linha inválida não reserva esse identificador. `order_id` pode aparecer em várias linhas. A deduplicação entre uploads é feita pelo SHA-256 do conteúdo integral do arquivo. Um arquivo já registrado retorna a execução existente e não grava linhas novamente.

## Persistência de importações

Cada execução guarda o SHA-256, nome do arquivo, estado final, contagem de linhas e erros de validação. Os estados são `COMPLETED`, `COMPLETED_WITH_ERRORS` e `FAILED`. Os registros válidos são gravados como linhas de venda na mesma transação da execução; valores decimais são mantidos como `NUMERIC` no PostgreSQL. O conteúdo original do arquivo não é armazenado. O schema é criado e atualizado por migrações Alembic versionadas.

## API disponível

| Método | Rota | Finalidade |
| --- | --- | --- |
| `POST` | `/api/v1/imports` | Envia um CSV pelo campo multipart `arquivo` (limite de 10 MiB) |
| `GET` | `/api/v1/imports/{import_id}` | Consulta estado e contagens da importação |
| `GET` | `/api/v1/imports/{import_id}/errors` | Consulta os erros detalhados de validação |
| `GET` | `/api/v1/metrics` | Consulta indicadores por período e filtros de produto/categoria |
| `GET` | `/api/v1/alerts` | Compara a receita com o período anterior e avalia o limite de queda |
| `PUT` | `/api/v1/inventory` | Valida e substitui o snapshot completo enviado no campo multipart `arquivo` |
| `GET` | `/api/v1/inventory/alerts` | Lista produtos no limite ou abaixo dele; filtros opcionais `product_id` e `category` |
| `GET` | `/api/v1/inventory/history` | Lista snapshots recentes com paginação por `limit` (1–100) e `offset` |
| `GET` | `/api/v1/inventory/history/snapshots/{snapshot_id}` | Consulta os itens preservados em um snapshot; filtro opcional `product_id` |
| `GET` | `/health` | Verifica se o processo HTTP está respondendo |

O primeiro envio retorna `201 Created`. O mesmo conteúdo reenviado retorna `200 OK` com `duplicate: true` e o identificador da execução já existente. Um CSV estruturalmente inválido também recebe uma execução persistida com estado `FAILED`; linhas inválidas dentro de um arquivo legível resultam em `COMPLETED_WITH_ERRORS`. Arquivos acima de 10 MiB recebem `413 Request Entity Too Large` e não são persistidos.

Erros HTTP e de validação usam o mesmo formato: `detail` contém um `code` estável, uma mensagem legível em português e uma lista `errors` (vazia quando o erro não aponta campos). Erros de parâmetros apontam cada campo em `field`, por exemplo `query.start_date`. Exemplo de data ausente:

```json
{
  "detail": {
    "code": "invalid_request",
    "message": "A requisição possui parâmetros inválidos.",
    "errors": [
      {
        "field": "query.end_date",
        "code": "missing",
        "message": "Campo obrigatório."
      }
    ]
  }
}
```

Os contratos, exemplos de sucesso e respostas de erro estão publicados na documentação interativa em `/docs` e no schema `/openapi.json`.

Exemplo no PowerShell, usando o CSV incluído no repositório:

```powershell
curl.exe -F "arquivo=@exemplos/vendas_exemplo.csv" http://localhost:8000/api/v1/imports
```

Use o `id` da resposta para consultar o resumo ou os erros:

```powershell
curl.exe http://localhost:8000/api/v1/imports/ID_DA_IMPORTACAO
curl.exe http://localhost:8000/api/v1/imports/ID_DA_IMPORTACAO/errors
```

O CSV de exemplo contém dados sintéticos: 60 linhas de venda distribuídas em 20 pedidos, com três itens por pedido, 15 produtos e seis categorias. As datas cobrem o período de 1 a 20 de novembro de 2026, com fuso `-03:00`. A soma de `quantity × unit_price` é `R$ 3.328,55`. Não há dados de clientes reais.

O arquivo foi importado pela API: as 60 linhas foram aceitas, nenhuma foi rejeitada e a consulta de erros retornou uma lista vazia. O reenvio do mesmo conteúdo retornou `200 OK` com `duplicate: true`.

### Amostra ampliada

`exemplos/vendas_exemplo_ampliado.csv` é uma amostra sintética determinística com 1.200 linhas em 300 pedidos, 50 produtos distribuídos em 10 categorias e datas de 1º de outubro a 29 de novembro de 2026. Os preços unitários e as quantidades variam ao longo dos dias e pedidos para demonstrar mudanças nos gráficos. A receita total da amostra é `R$ 189.059,92`. O CSV original permanece disponível. Para recriar as amostras ampliadas, execute `python scripts/gerar_arquivos_demonstracao.py`.

### CSV de estoque

O estoque usa o arquivo separado `exemplos/estoque_exemplo.csv`, com `product_id`, `product_name`, `category`, `quantity_available` e `reorder_point`. Saldos e limites são inteiros não negativos. A importação substitui atomicamente o snapshot atual inteiro; se o CSV for inválido, o saldo anterior é preservado. Há alerta quando `quantity_available <= reorder_point`; saldo zero é classificado como esgotado. Importar vendas não deduz unidades do estoque, pois ainda não há registro de movimentações.

O exemplo contém 50 produtos, dos quais 13 estão no limite ou abaixo dele, incluindo três esgotados. Seus identificadores correspondem aos da amostra ampliada de vendas.

Cada importação válida cria um registro imutável do snapshot além de substituir o saldo atual, tudo na mesma transação. A migração `0003_historico_estoque` registra o saldo existente como snapshot inicial, quando há produtos; ela não recupera posições anteriores à migração. O histórico está disponível em `GET /api/v1/inventory/history?limit=20&offset=0` e cada composição em `GET /api/v1/inventory/history/snapshots/{snapshot_id}`. A rota de detalhe pode receber `product_id` para retornar somente a posição daquele produto. No dashboard, a seção **Histórico de estoque** lista importações e compara a quantidade de um produto entre snapshots. O histórico não representa movimentações ocorridas entre duas importações e não tem retenção automática.

## Indicadores

- **Receita:** soma de `quantity × unit_price` dos itens válidos.
- **Pedidos:** quantidade distinta de `order_id`.
- **Ticket médio:** receita dividida pela quantidade distinta de pedidos; zero pedidos resulta em indicador não calculável, sem divisão por zero.
- **Evolução temporal:** receita e pedidos agrupados por dia.
- **Desempenho por produto e categoria:** receita e quantidade vendida.

`GET /api/v1/metrics` exige `start_date` e `end_date` no formato `AAAA-MM-DD`, ambos inclusivos no fuso `America/Sao_Paulo`. Os filtros opcionais `product_id` e `category` são aplicados ao resumo e a todos os agrupamentos. Períodos invertidos retornam `422 Unprocessable Entity`. Períodos sem vendas retornam receita e quantidade iguais a zero, ticket médio nulo e agrupamentos vazios. Os valores monetários e quantidades são serializados como decimais para preservar precisão.

Exemplo de consulta:

```powershell
curl.exe "http://localhost:8000/api/v1/metrics?start_date=2026-11-01&end_date=2026-11-20&category=Mercearia"
```

A resposta contém `summary` (receita, pedidos distintos, ticket médio e quantidade), `daily_evolution`, `by_product` e `by_category`. A evolução diária converte os instantes persistidos para `America/Sao_Paulo` antes de agrupar. As agregações consideram as linhas aceitas e persistidas; importações parciais contribuem com suas linhas válidas.

## Alertas

A regra compara a receita do período consultado com a janela imediatamente anterior de mesma duração, aplicando os mesmos filtros dimensionais. `GET /api/v1/alerts` exige `start_date` e `end_date` inclusivos no fuso `America/Sao_Paulo`; também aceita `product_id` e `category`. A resposta informa as duas janelas, receitas, percentual de queda, limite aplicado e `alert_triggered`.

O limite é configurado pela variável `ALERTA_QUEDA_RECEITA_PERCENTUAL`, com padrão de `20` por cento e faixa permitida maior que zero até `100`. No Compose local, defina essa variável no `.env`; o `.env.example` mostra o valor padrão. O percentual é arredondado para duas casas na resposta, mas a decisão compara o valor exato com o limite. Se a receita anterior for zero, o percentual fica nulo e o alerta não é acionado; receita atual zero com receita anterior positiva representa queda de 100%. A regra é determinística e não representa previsão nem recomendação automatizada.

Exemplo:

```powershell
curl.exe "http://localhost:8000/api/v1/alerts?start_date=2026-11-01&end_date=2026-11-07"
```

### Importar e consultar alertas de estoque

Importe o snapshot independente e consulte itens que precisam de reposição:

```powershell
curl.exe -X PUT -F "arquivo=@exemplos/estoque_exemplo.csv" http://localhost:8000/api/v1/inventory
curl.exe "http://localhost:8000/api/v1/inventory/alerts"
curl.exe "http://localhost:8000/api/v1/inventory/alerts?category=Mercearia"
```

A resposta informa se existe snapshot, quantos produtos correspondem aos filtros, data da atualização, totais de alertas e itens. No dashboard, produto e categoria também filtram o saldo atual; datas não se aplicam ao estoque.

## Logs

Cada importação concluída ou repetida gera uma linha JSON com identificador, estado, contagens e indicação de duplicidade. O log não inclui nome do arquivo, conteúdo importado ou credenciais. API e CLI usam o mesmo evento de processamento.

## Importar pela linha de comando

Com o PostgreSQL em execução e as variáveis de conexão configuradas no `.env`, instale o projeto no ambiente virtual:

```powershell
python -m pip install -e .
```

No Windows, execute pelo módulo Python para evitar bloqueios de políticas locais contra executáveis de script:

```powershell
.\.venv\Scripts\python.exe -m dataflow.interface_linha_comando importar .\exemplos\vendas_exemplo.csv
```

Em ambientes onde o executável de scripts do ambiente virtual é permitido, também é possível usar `dataflow importar exemplos/vendas_exemplo.csv`.

O comando exibe o identificador, estado, contagens de linhas e erros encontrados. Os códigos de saída são `0` para importação concluída ou duplicada, `2` para importação parcial com linhas rejeitadas e `1` para falha do arquivo, limite excedido ou erro de banco. Arquivos acima de 10 MiB são recusados.

## Lint e formatação

O ambiente isolado de testes inclui o Ruff para lint e formatação:

```powershell
docker compose --profile testes run --rm testes ruff check src tests
docker compose --profile testes run --rm testes ruff format --check src tests
```

## Executar sem Docker

Requer Python 3.12 ou superior e PostgreSQL ativo no endereço configurado por `DB_HOST` e `DB_PORT` no `.env`. Crie e ative um ambiente virtual e instale o projeto:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e .
alembic upgrade head
uvicorn dataflow.main:app --reload --app-dir src
```
