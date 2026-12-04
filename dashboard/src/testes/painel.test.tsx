import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import Painel from '../painel'

const indicadores = {
  start_date: '2026-12-01',
  end_date: '2026-12-04',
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
  ],
  by_product: [
    {
      product_id: 'produto-1',
      product_name: 'Café especial',
      revenue: '1500.00',
      distinct_orders: 10,
      quantity: '20',
    },
  ],
  by_category: [{ category: 'Mercearia', revenue: '2000.00', distinct_orders: 15, quantity: '40' }],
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
    expect(screen.getByRole('img', { name: 'Evolução diária da receita' })).toBeInTheDocument()
    expect(screen.getByRole('heading', { name: 'Alertas de estoque' })).toBeInTheDocument()
    expect(screen.getByRole('row', { name: /Chocolate 70% cacau/ })).toBeInTheDocument()
    expect(screen.getByText('Esgotado')).toBeInTheDocument()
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
        String(entrada).includes('/api/v1/inventory/alerts')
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
          String(entrada).includes('/api/v1/inventory/alerts')
            ? alertasEstoque
            : String(entrada).includes('/api/v1/alerts?')
              ? { ...alerta, current_revenue: '0', previous_revenue: '0', decline_percentage: null }
              : semVendas,
        ),
      ),
    )

    render(<Painel />)

    expect(await screen.findByText(/Não encontramos vendas nesse recorte/)).toBeInTheDocument()
    expect(screen.getByText('Não há vendas nesse período.', { selector: 'p' })).toBeInTheDocument()
  })
})
