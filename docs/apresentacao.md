# DataFlow — material de apresentação

## Apresentação curta

DataFlow é um serviço de inteligência de dados desenvolvido com Python, FastAPI e PostgreSQL. Ele importa vendas e snapshots de estoque em CSV, valida os registros e oferece indicadores e alertas por uma API REST e um dashboard em React.

## O que o projeto demonstra

- Validação de arquivos CSV, com rejeição de linhas e motivos consultáveis.
- Persistência transacional e prevenção de reenvio duplicado de vendas por hash do arquivo.
- Indicadores de receita, pedidos, ticket médio e desempenho por período, produto e categoria.
- Alertas determinísticos de queda de receita e de estoque baixo ou esgotado.
- API documentada com OpenAPI, CLI, migrações Alembic e testes automatizados.
- Dashboard responsivo com filtros, importação de CSV, indicadores e estados de erro e carregamento.
- Abas analíticas para visão geral, consulta pesquisável de produtos e comparação de categorias.

## Como reproduzir a demonstração

Na raiz do repositório, inicie a API e o PostgreSQL:

```powershell
docker compose up --build
```

Em outro terminal, inicie o dashboard:

```powershell
cd dashboard
npm ci
npm run dev
```

Abra o endereço mostrado pelo Vite, normalmente `http://localhost:5173`. Na seção **Importar dados**, selecione os dois arquivos de demonstração:

- `exemplos/vendas_exemplo_ampliado.csv`: 1.200 linhas, 300 pedidos, 50 produtos e 10 categorias.
- `exemplos/estoque_exemplo.csv`: 50 produtos, com 13 no limite ou abaixo dele e três esgotados.

O painel inicia no intervalo de 1 a 29 de novembro de 2026; as vendas de demonstração vão de 1º de outubro a 29 de novembro de 2026. Os dados são sintéticos.

## Capturas para a publicação

As capturas precisam ser feitas com o dashboard em execução e os dois CSVs importados. Salve imagens reais em `docs/imagens/` com estes nomes sugeridos:

1. `visao-geral.png` — indicadores, evolução da receita e filtros.
2. `alertas-estoque.png` — resumo e lista de produtos no limite ou esgotados.
3. `importacao-csv.png` — resultados exibidos após importar os arquivos.

Depois, inclua as imagens nesta página ou no README principal usando links relativos. Ainda não há capturas versionadas neste diretório.

## Limites conhecidos

- O saldo de estoque representa o snapshot enviado mais recentemente; o histórico guarda os snapshots importados, mas não as movimentações entre eles.
- Importar vendas não reduz automaticamente o estoque.
- Os alertas são regras explícitas baseadas nos dados importados, não previsões.
- O projeto não se conecta ao StockFlow nem a serviços externos.
