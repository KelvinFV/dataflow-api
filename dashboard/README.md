# DataFlow Dashboard

Interface React responsiva para consultar os indicadores e alertas de vendas da DataFlow API.

## Requisitos

- Node.js 20.19+ ou 22.12+.
- DataFlow API em execução em `http://localhost:8000`.

## Executar localmente

1. Inicie a API e o PostgreSQL na raiz do repositório:

   ```powershell
   docker compose up --build
   ```

2. Em outro terminal, entre nesta pasta e instale as dependências:

   ```powershell
   cd dashboard
   npm ci
   ```

3. Inicie o servidor de desenvolvimento:

   ```powershell
   npm run dev
   ```

4. Acesse o endereço exibido pelo Vite, normalmente `http://localhost:5173`.

O Vite encaminha `/api`, `/docs`, `/openapi.json` e `/health` para a API local. Para usar outro endereço, copie `.env.example` para `.env.local` e ajuste `DATAFLOW_API_PROXY_TARGET`. Em uma instalação publicada, configure `VITE_API_URL` com a URL acessível pelo navegador.

O período inicial do painel corresponde ao CSV ampliado (`2026-11-01` a `2026-11-29`). Na seção **Importar dados**, selecione `exemplos/vendas_exemplo_ampliado.csv` para carregar 1.200 linhas de vendas (300 pedidos em 60 dias) e `exemplos/estoque_exemplo.csv` para preencher os alertas. A tela mostra aceitas/rejeitadas e exemplos dos erros de validação; o envio de estoque informa o total de alertas e esgotados. O CSV de estoque substitui o snapshot inteiro, e importar vendas não altera os saldos.

## Testes e build

```powershell
npm test
npm run typecheck
npm run lint
npm run format:check
npm run build
```

## Indicadores apresentados

- Receita, pedidos distintos, ticket médio e quantidade de itens.
- Evolução diária de receita e pedidos, com escalas próprias para cada indicador.
- Receita por categoria e cinco produtos com maior receita.
- Comparação de queda de receita em relação ao período anterior equivalente.
- Alertas de estoque baixo e produtos esgotados, com filtros por produto e categoria.
- Abas de visão geral, produtos e categorias. A aba de produtos lista todos os itens do período e permite buscar pelo nome ou código; categorias têm gráfico e tabela de pedidos, unidades e receita.
- Histórico paginado de snapshots de estoque, com contagens por importação e comparação da quantidade de um produto entre duas posições registradas.

Os valores e filtros são fornecidos pela API. O dashboard não duplica as regras de cálculo do backend. Os dados são exibidos no fuso informado pela API (`America/Sao_Paulo`).
