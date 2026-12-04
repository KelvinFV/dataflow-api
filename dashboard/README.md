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

O período inicial do painel corresponde ao CSV de demonstração (`2026-11-01` a `2026-11-20`). Importe `exemplos/vendas_exemplo.csv` pela API se esse intervalo ainda não tiver dados no banco.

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
- Evolução diária da receita.
- Receita por categoria e cinco produtos com maior receita.
- Comparação de queda de receita em relação ao período anterior equivalente.

Os valores e filtros são fornecidos pela API. O dashboard não duplica as regras de cálculo do backend. Os dados são exibidos no fuso informado pela API (`America/Sao_Paulo`).
