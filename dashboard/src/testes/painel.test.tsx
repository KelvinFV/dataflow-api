import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import Painel from '../painel'

const indicadores = {
  start_date: '2026-11-01',
  end_date: '2026-11-29',
  time_zone: 'America/Sao_Paulo',
  summary: {
    revenue: '3328.55',
    distinct_orders: 20,
    average_order_value: '166.4275',
    total_quantity: '60',
  },
  daily_evolution: [
    { date: '2026-11-01', revenue: '150.00', distinct_orders: 1, quantity: '3' },
    { date: '2026-11-02', revenue: '210.00', distinct_orders: 2, quantity: '4' },
    { date: '2026-11-03', revenue: '175.00', distinct_orders: 1, quantity: '5' },
    { date: '2026-11-04', revenue: '320.00', distinct_orders: 3, quantity: '8' },
  ],
  by_product: [
    {
      product_id: 'produto-1',
      product_name: 'Café especial',
      revenue: '1500.00',
      distinct_orders: 10,
      quantity: '20',
    },
    {
      product_id: 'produto-2',
      product_name: 'Chá verde',
      revenue: '950.00',
      distinct_orders: 8,
      quantity: '16',
    },
  ],
  by_category: [
    { category: 'Mercearia', revenue: '2000.00', distinct_orders: 15, quantity: '40' },
    { category: 'Bebidas', revenue: '1328.55', distinct_orders: 9, quantity: '20' },
  ],
}

const alerta = {
  current_revenue: '3328.55',
  previous_revenue: '4100.00',
  decline_percentage: '18.8159',
  threshold_percentage: '20',
  alert_triggered: false,
  comparison_start_date: '2026-10-12',
  comparison_end_date: '2026-10-31',
}

const alertasEstoque = {
  snapshot_available: true,
  products_monitored: 50,
  snapshot_updated_at: '2026-12-04T10:00:00-03:00',
  total_alerts: 13,
  out_of_stock_products: 3,
  low_stock_products: 10,
  items: [
    {
      product_id: 'SKU-AMPLIADO-002',
      product_name: 'Chocolate 70% cacau',
      category: 'Mercearia',
      quantity_available: 0,
      reorder_point: 7,
      status: 'OUT_OF_STOCK',
      updated_at: '2026-12-04T10:00:00-03:00',
    },
  ],
}

const historicoEstoque = {
  items: [
    {
      id: 'snapshot-atual',
      imported_at: '2026-12-04T10:00:00-03:00',
      products_total: 2,
      low_stock_products: 1,
      out_of_stock_products: 0,
    },
    {
      id: 'snapshot-anterior',
      imported_at: '2026-12-03T10:00:00-03:00',
      products_total: 2,
      low_stock_products: 0,
      out_of_stock_products: 0,
    },
  ],
  total: 2,
  limit: 10,
  offset: 0,
}

const detalhesHistorico = {
  'snapshot-atual': {
    ...historicoEstoque.items[0],
    total_items: 2,
    items: [
      {
        product_id: 'p-1',
        product_name: 'Café',
        category: 'Mercearia',
        quantity_available: 3,
        reorder_point: 5,
        status: 'LOW_STOCK',
      },
      {
        product_id: 'p-2',
        product_name: 'Chá',
        category: 'Bebidas',
        quantity_available: 8,
        reorder_point: 4,
        status: 'IN_STOCK',
      },
    ],
  },
  'snapshot-anterior': {
    ...historicoEstoque.items[1],
    total_items: 2,
    items: [
      {
        product_id: 'p-1',
        product_name: 'Café',
        category: 'Mercearia',
        quantity_available: 7,
        reorder_point: 5,
        status: 'IN_STOCK',
      },
      {
        product_id: 'p-2',
        product_name: 'Chá',
        category: 'Bebidas',
        quantity_available: 9,
        reorder_point: 4,
        status: 'IN_STOCK',
      },
    ],
  },
}

function criarResposta(conteudo: unknown, status = 200) {
  return new Response(JSON.stringify(conteudo), {
    status,
    headers: { 'Content-Type': 'application/json' },
  })
}

describe('painel de vendas', () => {
  beforeEach(() => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async (entrada: RequestInfo | URL) => {
        const endereco = String(entrada)
        if (endereco.includes('/api/v1/inventory/history/snapshots/')) {
          const id = endereco.split('/').at(-1) as keyof typeof detalhesHistorico
          return criarResposta(detalhesHistorico[id])
        }
        if (endereco.includes('/api/v1/inventory/history?')) return criarResposta(historicoEstoque)
        if (endereco.includes('/api/v1/inventory/alerts')) return criarResposta(alertasEstoque)
        if (endereco.includes('/api/v1/alerts?')) return criarResposta(alerta)
        return criarResposta(indicadores)
      }),
    )
  })

  it('exibe indicadores, opções e dados de desempenho após carregar', async () => {
    render(<Painel />)

    expect(screen.getByRole('status')).toHaveTextContent('Carregando os indicadores')
    expect(await screen.findByText('Receita total')).toBeInTheDocument()
    expect(screen.getByText('20', { selector: 'strong' })).toBeInTheDocument()
    expect(screen.getByRole('row', { name: /Café especial/ })).toBeInTheDocument()
    expect(screen.getByRole('option', { name: 'Mercearia' })).toBeInTheDocument()
    expect(screen.getByText('Queda abaixo do limite de alerta')).toBeInTheDocument()
    expect(
      screen.getByRole('img', { name: 'Evolução diária de receita e pedidos' }),
    ).toBeInTheDocument()
    expect(document.querySelectorAll('.grafico__barra-pedidos')).toHaveLength(4)
    expect(screen.getByRole('heading', { name: 'Alertas de estoque' })).toBeInTheDocument()
    expect(screen.getByRole('row', { name: /Chocolate 70% cacau/ })).toBeInTheDocument()
    expect(screen.getByText('Esgotado')).toBeInTheDocument()
  })

  it('abre a aba de produtos com a lista completa e busca por nome ou código', async () => {
    render(<Painel />)
    await screen.findByText('Receita total')

    fireEvent.click(screen.getByRole('tab', { name: 'Produtos' }))

    expect(screen.getByRole('tab', { name: 'Produtos' })).toHaveAttribute('aria-selected', 'true')
    expect(screen.getByRole('tabpanel', { name: 'Produtos' })).toBeInTheDocument()
    expect(screen.getByRole('row', { name: /Café especial/ })).toBeInTheDocument()
    expect(screen.getByRole('row', { name: /Chá verde/ })).toBeInTheDocument()

    fireEvent.change(screen.getByRole('searchbox', { name: 'Buscar produto por nome ou código' }), {
      target: { value: 'produto-2' },
    })

    expect(screen.getByRole('row', { name: /Chá verde/ })).toBeInTheDocument()
    expect(screen.queryByRole('row', { name: /Café especial/ })).not.toBeInTheDocument()
    expect(screen.getByText('1 produto encontrado')).toBeInTheDocument()
  })

  it('mostra importações anteriores e compara a quantidade de um produto', async () => {
    render(<Painel />)

    expect(await screen.findByRole('heading', { name: 'Histórico de estoque' })).toBeInTheDocument()
    expect(await screen.findByText('2 importações')).toBeInTheDocument()
    expect(screen.getByRole('row', { name: /03\/12\/2026.*2.*0.*0/ })).toBeInTheDocument()
    expect(await screen.findByRole('option', { name: /Café · p-1/ })).toBeInTheDocument()

    fireEvent.change(screen.getByRole('combobox', { name: 'Produto do histórico' }), {
      target: { value: 'p-1' },
    })

    expect(await screen.findByText('-4 unidades de variação')).toBeInTheDocument()
    expect(screen.getByText('3 unidades no snapshot selecionado')).toBeInTheDocument()
    expect(screen.getByText('7 unidades no snapshot comparado')).toBeInTheDocument()
  })

  it('abre a aba de categorias com gráfico e tabela detalhada', async () => {
    render(<Painel />)
    await screen.findByText('Receita total')

    fireEvent.click(screen.getByRole('tab', { name: 'Categorias' }))

    expect(screen.getByRole('tab', { name: 'Categorias' })).toHaveAttribute('aria-selected', 'true')
    expect(screen.getByRole('heading', { name: 'Participação por receita' })).toBeInTheDocument()
    expect(screen.getByRole('row', { name: /Mercearia.*15.*40/ })).toBeInTheDocument()
    expect(screen.getByRole('row', { name: /Bebidas.*9.*20/ })).toBeInTheDocument()
  })

  it('permite navegar pelas abas com as setas do teclado', async () => {
    render(<Painel />)
    await screen.findByText('Receita total')

    const abaProdutos = screen.getByRole('tab', { name: 'Produtos' })
    abaProdutos.focus()
    fireEvent.keyDown(abaProdutos, { key: 'ArrowRight' })

    expect(screen.getByRole('tab', { name: 'Categorias' })).toHaveAttribute('aria-selected', 'true')
    expect(screen.getByRole('tabpanel', { name: 'Categorias' })).toBeInTheDocument()
  })

  it('envia as dimensões selecionadas para a API', async () => {
    render(<Painel />)
    await screen.findByRole('row', { name: /Café especial/ })

    fireEvent.change(screen.getByRole('combobox', { name: 'Filtrar por categoria' }), {
      target: { value: 'Mercearia' },
    })

    await waitFor(() => {
      const chamadas = vi.mocked(fetch).mock.calls.map(([entrada]) => String(entrada))
      expect(
        chamadas.some((url) => url.includes('/metrics?') && url.includes('category=Mercearia')),
      ).toBe(true)
      expect(
        chamadas.some((url) => url.includes('/alerts?') && url.includes('category=Mercearia')),
      ).toBe(true)
      expect(
        chamadas.some(
          (url) => url.includes('/inventory/alerts?') && url.includes('category=Mercearia'),
        ),
      ).toBe(true)
    })
  })

  it('apresenta uma mensagem quando a API falha', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async () => criarResposta({ detail: 'Banco indisponível.' }, 503)),
    )

    render(<Painel />)

    expect(await screen.findByText('Não foi possível carregar o painel.')).toBeInTheDocument()
    expect(screen.getByText('Banco indisponível.')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Tentar novamente' })).toBeInTheDocument()
  })

  it('orienta a importar estoque quando ainda não existe um snapshot', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async (entrada: RequestInfo | URL) =>
        String(entrada).includes('/api/v1/inventory/history?')
          ? criarResposta({ items: [], total: 0, limit: 10, offset: 0 })
          : String(entrada).includes('/api/v1/inventory/alerts')
            ? criarResposta({
                snapshot_available: false,
                products_monitored: 0,
                snapshot_updated_at: null,
                total_alerts: 0,
                out_of_stock_products: 0,
                low_stock_products: 0,
                items: [],
              })
            : String(entrada).includes('/api/v1/alerts?')
              ? criarResposta(alerta)
              : criarResposta(indicadores),
      ),
    )

    render(<Painel />)

    expect(await screen.findByText(/Nenhum snapshot de estoque foi importado/)).toBeInTheDocument()
  })

  it('envia um CSV de vendas e exibe o resumo com erros de validação', async () => {
    const enviar = vi.fn(async (entrada: RequestInfo | URL, _configuracao?: RequestInit) => {
      const endereco = String(entrada)
      if (endereco.includes('/api/v1/inventory/history/snapshots/')) {
        const id = endereco.split('/').at(-1) as keyof typeof detalhesHistorico
        return criarResposta(detalhesHistorico[id])
      }
      if (endereco.includes('/api/v1/inventory/history?')) return criarResposta(historicoEstoque)
      if (endereco.endsWith('/api/v1/imports'))
        return criarResposta({
          id: 'importacao-1',
          filename: 'vendas.csv',
          status: 'COMPLETED_WITH_ERRORS',
          rows_seen: 2,
          accepted_rows: 1,
          rejected_rows: 1,
          duplicate: false,
        })
      if (endereco.endsWith('/api/v1/imports/importacao-1/errors'))
        return criarResposta({
          import_id: 'importacao-1',
          errors: [
            {
              row_number: 3,
              field: 'quantity',
              code: 'invalid_number',
              message: 'A quantidade deve ser positiva.',
            },
          ],
        })
      if (endereco.includes('/api/v1/inventory/alerts')) return criarResposta(alertasEstoque)
      if (endereco.includes('/api/v1/alerts?')) return criarResposta(alerta)
      return criarResposta(indicadores)
    })
    vi.stubGlobal('fetch', enviar)
    render(<Painel />)
    await screen.findByText('Receita total')

    fireEvent.change(screen.getByLabelText('Vendas'), {
      target: { files: [new File(['conteudo'], 'vendas.csv', { type: 'text/csv' })] },
    })
    fireEvent.click(screen.getByRole('button', { name: 'Importar vendas' }))

    expect(await screen.findByText('Importação de vendas concluída')).toBeInTheDocument()
    expect(
      screen.getByText(/Linha 3 · quantity: A quantidade deve ser positiva/),
    ).toBeInTheDocument()
    const chamadaUpload = enviar.mock.calls.find(([entrada]) =>
      String(entrada).endsWith('/api/v1/imports'),
    )
    expect(chamadaUpload).toBeDefined()
    expect(chamadaUpload?.[1]).toMatchObject({ method: 'POST' })
  })

  it('envia o snapshot completo de estoque e mostra os totais importados', async () => {
    const enviar = vi.fn(async (entrada: RequestInfo | URL, _configuracao?: RequestInit) => {
      const endereco = String(entrada)
      if (endereco.includes('/api/v1/inventory/history/snapshots/')) {
        const id = endereco.split('/').at(-1) as keyof typeof detalhesHistorico
        return criarResposta(detalhesHistorico[id])
      }
      if (endereco.includes('/api/v1/inventory/history?')) return criarResposta(historicoEstoque)
      if (endereco.endsWith('/api/v1/inventory'))
        return criarResposta({
          products_imported: 50,
          low_stock_products: 10,
          out_of_stock_products: 3,
        })
      if (endereco.includes('/api/v1/inventory/alerts')) return criarResposta(alertasEstoque)
      if (endereco.includes('/api/v1/alerts?')) return criarResposta(alerta)
      return criarResposta(indicadores)
    })
    vi.stubGlobal('fetch', enviar)
    render(<Painel />)
    await screen.findByText('Receita total')

    fireEvent.change(screen.getByLabelText('Estoque atual'), {
      target: { files: [new File(['snapshot'], 'estoque.csv', { type: 'text/csv' })] },
    })
    fireEvent.click(screen.getByRole('button', { name: 'Importar estoque' }))

    expect(await screen.findByText('Snapshot de estoque atualizado')).toBeInTheDocument()
    expect(screen.getByText('50 produtos monitorados')).toBeInTheDocument()
    const chamadaUpload = enviar.mock.calls.find(([entrada]) =>
      String(entrada).endsWith('/api/v1/inventory'),
    )
    expect(chamadaUpload?.[1]).toMatchObject({ method: 'PUT' })
  })

  it('mostra estado vazio se o período não tiver vendas', async () => {
    const semVendas = {
      ...indicadores,
      summary: { revenue: '0', distinct_orders: 0, average_order_value: null, total_quantity: '0' },
      daily_evolution: [],
      by_product: [],
      by_category: [],
    }
    vi.stubGlobal(
      'fetch',
      vi.fn(async (entrada: RequestInfo | URL) =>
        criarResposta(
          String(entrada).includes('/api/v1/inventory/history?')
            ? historicoEstoque
            : String(entrada).includes('/api/v1/inventory/alerts')
              ? alertasEstoque
              : String(entrada).includes('/api/v1/alerts?')
                ? {
                    ...alerta,
                    current_revenue: '0',
                    previous_revenue: '0',
                    decline_percentage: null,
                  }
                : semVendas,
        ),
      ),
    )

    render(<Painel />)

    expect(await screen.findByText(/Não encontramos vendas nesse recorte/)).toBeInTheDocument()
    expect(screen.getByText('Não há vendas nesse período.', { selector: 'p' })).toBeInTheDocument()
  })
})
