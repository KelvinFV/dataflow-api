# DataFlow API

Serviço de ingestão e análise de dados de vendas. O DataFlow recebe arquivos CSV, valida e transforma os registros, calcula indicadores e disponibiliza os resultados por uma API REST.

> **Status:** em desenvolvimento. A API oferece importação e análise de vendas, alertas de queda de receita, importação de snapshot de estoque e alertas de saldo baixo. A CLI e o dashboard React apresentam essas informações; o dashboard também permite enviar os CSVs.

## Etapas de implementação

- [x] **1. Planejamento e escopo** — objetivo, casos de uso, regras iniciais e critérios de aceite registrados neste README e no plano do portfólio.
- [x] **2. Fundação da aplicação** — FastAPI, configuração por ambiente, health check, PostgreSQL, Docker Compose e migrações Alembic.
- [x] **3. Ingestão e validação de CSV** — contrato de colunas, validação por linha, erros estruturais e arquivo sintético de exemplo.
- [x] **4. Persistência e idempotência** — registro de importações e vendas aceitas, transações e deduplicação pelo hash do arquivo.
- [x] **5. API de importações** — upload, consulta de execução e consulta de erros, com limite de tamanho.
- [x] **6. Indicadores de vendas** — receita, pedidos, ticket médio, evolução diária e agrupamentos por produto e categoria.
- [x] **7. Alertas determinísticos** — comparação com período anterior equivalente e limite de queda configurável.
- [x] **8. Testes automatizados** — testes unitários e de integração para CSV, importações, indicadores, alertas, estoque, logs e CLI; última execução: 40 testes aprovados.
- [x] **9. Interface de linha de comando** — comando instalável que importa CSV reutilizando validação, persistência e idempotência.
- [x] **10. Revisão final do backend** — suíte de testes, lint, formatação, configuração do Compose, build da API, documentação da API e limitações revisados.
- [x] **11. Dashboard** — interface React responsiva conectada à API, com filtros, indicadores, gráficos, alertas e estados de carregamento, erro e vazio.
- [x] **12. Alertas de estoque** — importação independente de snapshot CSV, consulta de produtos no limite ou esgotados, filtros dimensionais, integração ao dashboard e amostras ampliadas.
- [x] **13. Importação no dashboard** — envio de CSVs de vendas e estoque, resumo dos resultados, erros de validação e atualização dos indicadores.
- [x] **14. Abas analíticas do dashboard** — visão geral, lista pesquisável de produtos e análise de categorias com navegação por teclado.
- [x] **15. Histórico de estoque** — snapshots imutáveis, preservação do saldo anterior na migração, endpoints paginados e comparação por produto no dashboard.
- [ ] **16. Materiais de publicação** — capturas reais e revisão final da apresentação do portfólio.

## Objetivo

Demonstrar uma aplicação backend em Python que processa dados em lote com regras explícitas e resultados reproduzíveis. O serviço complementa o StockFlow: inicialmente trabalha com arquivos CSV de exemplo ou enviados pelo usuário e não depende de uma conexão com o StockFlow, serviços pagos ou APIs externas.

## Escopo da primeira versão

- Importar arquivos CSV de vendas.
- Validar esquema e conteúdo e informar erros por linha.
- Normalizar os registros válidos e persistir execuções e resultados.
- Calcular indicadores por período, produto e categoria.
- Gerar alertas determinísticos de queda de receita usando limites configuráveis.
- Evitar duplicação quando o mesmo arquivo for enviado novamente.
- Disponibilizar a mesma lógica de processamento por API e por CLI.

### Fora do escopo

- Machine learning ou previsões apresentadas como inteligência artificial.
- Interface web não fazia parte da primeira versão do backend; o dashboard final do DataFlow está descrito em seção própria.
- Integração direta com StockFlow ou outros sistemas externos.
- Gestão operacional de pedidos, produtos ou movimentações de estoque.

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

## Casos de uso

1. Enviar um CSV para importação e receber o identificador da execução.
2. Consultar o status da execução, as linhas aceitas e rejeitadas e o resumo de validação.
3. Consultar os erros de validação por linha.
4. Reenviar um arquivo sem duplicar dados ou resultados já importados.
5. Consultar indicadores com período obrigatório e filtros opcionais de produto e categoria.
6. Consultar alertas e os valores usados em cada comparação.
7. Executar a importação por CLI, reutilizando as regras da API.
8. Importar vendas e atualizar o snapshot de estoque pelo dashboard, acompanhando os resultados e erros.

## Dashboard

O dashboard em `dashboard/` apresenta indicadores de vendas e alertas fornecidos pela API. Foi implementado com React, TypeScript e Vite e mantém as regras de cálculo no backend. Consulte [dashboard/README.md](dashboard/README.md) para requisitos, execução, configuração do proxy da API, testes e build.

Consulte [docs/apresentacao.md](docs/apresentacao.md) para o resumo do projeto, roteiro de demonstração e preparação das capturas para o portfólio.

## Stack

- Python 3.12 ou superior.
- FastAPI e Pydantic para HTTP e validação dos contratos.
- SQLAlchemy e consultas SQL para agregações de vendas no banco.
- PostgreSQL e SQLAlchemy para persistência.
- React, TypeScript e Vite para o dashboard de vendas.
- Alembic para migrações versionadas do schema.
- pytest para testes; Ruff para lint e formatação.
- Docker Compose para execução local reproduzível.

As dependências atuais da aplicação estão declaradas em `pyproject.toml`. Configurações locais do banco podem ser definidas em `.env`, criado a partir de `.env.example`; esse arquivo local não deve ser versionado.

## Executar localmente

### Importar pela linha de comando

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

### Executar testes automatizados

Os testes de integração usam um PostgreSQL próprio, com nome `dataflow_test`, iniciado pelo perfil `testes`. Eles não usam o banco normal da aplicação nem os dados existentes no volume `postgres_data`:

```powershell
docker compose --profile testes run --build --rm testes
```

O Compose inicia o banco isolado. Como `run --rm` remove apenas o contêiner de testes, pare o banco isolado após a execução:

```powershell
docker compose stop banco_teste
```

O mesmo ambiente isolado inclui o Ruff para lint e formatação:

```powershell
docker compose --profile testes run --rm testes ruff check src tests
docker compose --profile testes run --rm testes ruff format --check src tests
```

### Com Docker Compose

1. Copie o arquivo de exemplo de ambiente:

   ```powershell
   if (-not (Test-Path .env)) { Copy-Item .env.example .env }
   ```

2. Inicie a API e o PostgreSQL; a migração do banco é aplicada na inicialização da API:

   ```powershell
   docker compose up --build
   ```

3. Acesse a documentação interativa em `http://localhost:8000/docs` e o health check em `http://localhost:8000/health`.

O endpoint de saúde verifica apenas se a API está respondendo; a disponibilidade do PostgreSQL é verificada durante a inicialização, quando as migrações são aplicadas.

Para parar os serviços, use `Ctrl+C` e depois `docker compose down`. Os dados locais do PostgreSQL permanecem no volume `postgres_data`; para reiniciar com o banco vazio, remova esse volume com `docker compose down -v`.

### Sem Docker

Requer Python 3.12 ou superior e PostgreSQL ativo no endereço configurado por `DB_HOST` e `DB_PORT` no `.env`. Crie e ative um ambiente virtual e instale o projeto:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e .
alembic upgrade head
uvicorn dataflow.main:app --reload --app-dir src
```

## Health check inicial

`GET /health` responde `200 OK` com o estado da aplicação:

```json
{"status":"ok"}
```

## Organização prevista

```text
src/dataflow/
  domain/          # tipos, entidades e regras independentes de framework
  application/     # casos de uso e contratos
  adapters/
    http/          # rotas e schemas FastAPI
    ingestion/     # leitura, validação e transformação CSV
    persistence/   # modelos e repositórios PostgreSQL
  infrastructure/ # configuração, logging e composição de dependências
  interface_linha_comando.py
migrations/        # migrações versionadas do PostgreSQL
tests/
  unit/
  integration/
  fixtures/
dashboard/         # interface React, testes e instruções próprias
docs/
```

A estrutura final deve permanecer simples e pode ser ajustada conforme os casos de uso forem implementados. O processamento não deve depender da camada HTTP, para que possa ser testado e executado pela CLI. A aplicação, a rota de health check, o leitor/validador CSV, os modelos de importação, o registro idempotente, os endpoints de upload, os indicadores, os alertas e a CLI já existem.

## Critérios de aceite

- Uma pessoa consegue iniciar a API e o PostgreSQL localmente seguindo apenas o README e o Docker Compose.
- A documentação OpenAPI descreve endpoints, parâmetros, respostas e erros.
- Testes unitários usam conjuntos pequenos de dados conhecidos e verificam os resultados exatos das transformações e dos indicadores.
- CSV vazio, colunas obrigatórias ausentes, datas inválidas, identificadores duplicados e valores fora do domínio têm comportamento explícito e testado.
- Linhas válidas e inválidas são contabilizadas separadamente; os erros identificam a linha e o motivo.
- Reenviar o mesmo conteúdo não duplica registros, indicadores ou alertas.
- Testes de integração cobrem importação, persistência, idempotência e endpoints principais.
- Os filtros de período e dimensão retornam resultados consistentes com as regras documentadas.
- O alerta de queda de receita inclui a janela atual, a janela comparada, os valores e o limite aplicado.
- Logs incluem um identificador de execução e não registram segredos nem dados pessoais desnecessários.
- Configurações sensíveis ficam fora do Git; `.env.example` contém apenas exemplos.
- O README final inclui instruções reais de instalação, configuração, execução, testes, formato CSV e exemplos de chamadas e respostas.

## Próximas etapas

1. Implementar o histórico de estoque após aprovação do plano estrutural.
2. Capturar o dashboard com os CSVs demonstrativos importados e finalizar os materiais de apresentação.

## Licença

Ainda não definida.
