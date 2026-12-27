# DataFlow API

[![CI](https://github.com/KelvinFV/dataflow-api/actions/workflows/ci.yml/badge.svg)](https://github.com/KelvinFV/dataflow-api/actions/workflows/ci.yml)
[![Python 3.12+](https://img.shields.io/badge/python-3.12%2B-3776AB?logo=python&logoColor=white)](pyproject.toml)
[![Licença: MIT](https://img.shields.io/badge/licen%C3%A7a-MIT-green)](LICENSE)

API de ingestão e análise de dados de vendas: recebe arquivos CSV, valida cada linha, grava os dados no PostgreSQL e entrega indicadores e alertas por uma API REST, uma CLI e um dashboard em React.

## O problema

Pequenos negócios costumam controlar vendas e estoque em planilhas exportadas de sistemas diferentes. Ao consolidar esses arquivos à mão, é comum:

- importar o mesmo arquivo duas vezes e inflar a receita;
- deixar passar linhas com data, preço ou quantidade inválidos;
- perceber tarde uma queda de receita ou um produto esgotado.

O DataFlow automatiza esse fluxo:

| Problema | Como o projeto resolve |
| --- | --- |
| Arquivos repetidos | O hash SHA-256 do conteúdo identifica o reenvio e nada é gravado de novo |
| Dados inválidos | Cada linha é validada; as válidas são gravadas e as rejeitadas ficam consultáveis, com linha, campo e motivo |
| Falta de visão do negócio | Receita, pedidos, ticket médio e evolução diária, por produto e categoria |
| Reação tardia | Alertas de queda de receita e de estoque baixo, com regras explícitas |

## Capturas de tela

<!-- Para publicar uma captura: salve a imagem em docs/imagens/ com o nome indicado,
     apague a linha "Espaço reservado" e tire a linha da imagem do comentário. -->

### Visão geral

> 📷 **Espaço reservado:** `docs/imagens/visao-geral.png` (indicadores, evolução da receita e filtros)

<!-- ![Visão geral do dashboard, com indicadores e evolução da receita](docs/imagens/visao-geral.png) -->

### Alertas de estoque

> 📷 **Espaço reservado:** `docs/imagens/alertas-estoque.png` (produtos no limite ou esgotados)

<!-- ![Lista de produtos com estoque baixo ou esgotado](docs/imagens/alertas-estoque.png) -->

### Importação de CSV

> 📷 **Espaço reservado:** `docs/imagens/importacao-csv.png` (resultado após importar os arquivos)

<!-- ![Resultado da importação dos arquivos CSV](docs/imagens/importacao-csv.png) -->

## Arquitetura

```mermaid
flowchart LR
    CSV["Arquivos CSV"] --> API["API REST (FastAPI)"]
    CSV --> CLI["CLI"]
    DASH["Dashboard (React)"] <--> API
    API --> ING["Leitura e validação"]
    CLI --> ING
    ING --> DB[("PostgreSQL")]
    DB --> IND["Indicadores e alertas"]
    IND --> API
```

O código separa as regras de negócio da entrada e da saída de dados. A API e a CLI usam o mesmo processamento de importação.

```text
src/dataflow/
  domain/                      # regras de negócio: venda, estoque e queda de receita
  adapters/
    http/                      # rotas, contratos e tratamento de erros da API
    ingestion/                 # leitura, validação e processamento dos CSVs
    persistence/               # modelos e consultas SQLAlchemy
  infrastructure/              # configuração por ambiente e logs em JSON
  interface_linha_comando.py   # CLI
migrations/                    # migrações Alembic
tests/                         # testes unitários e de integração
dashboard/                     # interface React
exemplos/                      # CSVs sintéticos para demonstração
```

Decisões principais:

- **Transação única:** a execução da importação e suas linhas são gravadas juntas ou não são gravadas.
- **Precisão monetária:** valores em `NUMERIC` no banco e `Decimal` no Python, sem `float`.
- **Agregação no banco:** os indicadores são calculados em SQL, no fuso `America/Sao_Paulo`.
- **Histórico de estoque:** cada importação válida gera um snapshot imutável, que permite comparar posições.

## Tecnologias

| Área | Ferramentas |
| --- | --- |
| Backend | Python 3.12, FastAPI, Pydantic |
| Dados | PostgreSQL 17, SQLAlchemy 2, Alembic |
| Dashboard | React, TypeScript, Vite |
| Qualidade | pytest, Vitest, Ruff, GitHub Actions |
| Ambiente | Docker e Docker Compose |

## Como rodar localmente

Pré-requisitos: Git e Docker com Docker Compose. O dashboard também precisa do Node.js 20.19+ ou 22.12+.

**1. Clone o repositório e suba a API com o banco**

```bash
git clone https://github.com/KelvinFV/dataflow-api.git
cd dataflow-api
docker compose up --build
```

As migrações são aplicadas na inicialização. O Compose já traz valores padrão para uso local; para mudar portas ou credenciais, copie `.env.example` para `.env` e edite.

- Documentação interativa: <http://localhost:8000/docs>
- Health check: <http://localhost:8000/health>

**2. Abra o dashboard em outro terminal**

```bash
cd dashboard
npm ci
npm run dev
```

Acesse o endereço exibido pelo Vite, normalmente <http://localhost:5173>.

**3. Importe os dados de exemplo**

Na seção **Importar dados** do dashboard, envie os dois arquivos abaixo. Os dados são sintéticos.

| Arquivo | Conteúdo |
| --- | --- |
| `exemplos/vendas_exemplo_ampliado.csv` | 1.200 linhas, 300 pedidos, 50 produtos e 10 categorias, de 1º de outubro a 29 de novembro de 2026 |
| `exemplos/estoque_exemplo.csv` | 50 produtos, 13 no limite ou abaixo dele, sendo três esgotados |

Também é possível importar pela API, a partir da raiz do projeto (no PowerShell, use `curl.exe`):

```bash
curl -F "arquivo=@exemplos/vendas_exemplo_ampliado.csv" http://localhost:8000/api/v1/imports
curl "http://localhost:8000/api/v1/metrics?start_date=2026-11-01&end_date=2026-11-29"
```

Para encerrar, use `Ctrl+C` e `docker compose down`. Os dados ficam no volume do PostgreSQL; `docker compose down -v` apaga também esse volume.

## Principais endpoints

| Método | Rota | Finalidade |
| --- | --- | --- |
| `POST` | `/api/v1/imports` | Importa um CSV de vendas |
| `GET` | `/api/v1/imports/{import_id}/errors` | Lista os erros de validação |
| `GET` | `/api/v1/metrics` | Indicadores por período, produto e categoria |
| `GET` | `/api/v1/alerts` | Queda de receita em relação ao período anterior |
| `PUT` | `/api/v1/inventory` | Substitui o saldo atual de estoque |
| `GET` | `/api/v1/inventory/alerts` | Produtos com estoque baixo ou esgotados |
| `GET` | `/api/v1/inventory/history` | Histórico de snapshots de estoque |

O formato dos CSVs, as regras de cálculo, os códigos de resposta e o uso da CLI estão na [referência técnica](docs/referencia.md).

## Testes

Os testes do backend rodam em um PostgreSQL isolado, sem tocar nos dados da aplicação:

```bash
docker compose --profile testes run --build --rm testes
docker compose stop banco_teste
```

Testes do dashboard:

```bash
cd dashboard
npm ci
npm test
```

O GitHub Actions executa as duas suítes a cada push na `main` e em cada pull request.

## Limites conhecidos

- Importar vendas não reduz o estoque: o saldo vem do último snapshot enviado.
- Os alertas são regras determinísticas, não previsões.
- A API não tem autenticação; o projeto foi feito para execução local e demonstração.

## Mais documentação

- [Referência técnica](docs/referencia.md)
- [Roteiro de demonstração](docs/apresentacao.md)
- [Histórico de estoque](docs/proposta-historico-estoque.md)
- [Dashboard](dashboard/README.md)

## Licença

Distribuído sob a [licença MIT](LICENSE).
