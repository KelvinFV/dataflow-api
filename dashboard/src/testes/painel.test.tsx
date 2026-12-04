import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import Painel from '../painel'

const indicadores = {
  start_date: '2026-11-01',
  end_date: '2026-11-20',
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
        if (endereco.includes('/alerts?')) return criarResposta(alerta)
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
          String(entrada).includes('/alerts?')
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
