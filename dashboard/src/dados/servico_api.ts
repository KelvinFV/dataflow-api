export type FiltrosPainel = {
  dataInicial: string
  dataFinal: string
  identificadorProduto?: string
  categoria?: string
}

export type IndicadorDiario = {
  date: string
  revenue: string
  distinct_orders: number
  quantity: string
}

export type DesempenhoProduto = {
  product_id: string
  product_name: string
  revenue: string
  distinct_orders: number
  quantity: string
}

export type DesempenhoCategoria = {
  category: string
  revenue: string
  distinct_orders: number
  quantity: string
}

export type RespostaIndicadores = {
  start_date: string
  end_date: string
  time_zone: string
  summary: {
    revenue: string
    distinct_orders: number
    average_order_value: string | null
    total_quantity: string
  }
  daily_evolution: IndicadorDiario[]
  by_product: DesempenhoProduto[]
  by_category: DesempenhoCategoria[]
}

export type RespostaAlerta = {
  current_revenue: string
  previous_revenue: string
  decline_percentage: string | null
  threshold_percentage: string
  alert_triggered: boolean
  comparison_start_date: string
  comparison_end_date: string
}

export type ItemAlertaEstoque = {
  product_id: string
  product_name: string
  category: string
  quantity_available: number
  reorder_point: number
  status: 'LOW_STOCK' | 'OUT_OF_STOCK'
  updated_at: string
}

export type RespostaAlertasEstoque = {
  snapshot_available: boolean
  products_monitored: number
  snapshot_updated_at: string | null
  total_alerts: number
  out_of_stock_products: number
  low_stock_products: number
  items: ItemAlertaEstoque[]
}

export type ErroValidacaoImportacao = {
  row_number: number | null
  field: string | null
  code: string
  message: string
}

export type ResultadoImportacaoVendas = {
  id: string
  filename: string
  status: 'COMPLETED' | 'COMPLETED_WITH_ERRORS' | 'FAILED'
  rows_seen: number
  accepted_rows: number
  rejected_rows: number
  duplicate: boolean
}

export type ResultadoImportacaoEstoque = {
  products_imported: number
  low_stock_products: number
  out_of_stock_products: number
}

export type SnapshotEstoque = {
  id: string
  imported_at: string
  products_total: number
  low_stock_products: number
  out_of_stock_products: number
}

export type RespostaHistoricoEstoque = {
  items: SnapshotEstoque[]
  total: number
  limit: number
  offset: number
}

export type ItemSnapshotEstoque = {
  product_id: string
  product_name: string
  category: string
  quantity_available: number
  reorder_point: number
  status: string
}

export type DetalheSnapshotEstoque = SnapshotEstoque & {
  total_items: number
  items: ItemSnapshotEstoque[]
}

export const enderecoApi = (import.meta.env.VITE_API_URL ?? '').replace(/\/$/, '')

async function obterJson<T>(caminho: string, sinal: AbortSignal): Promise<T> {
  const resposta = await fetch(`${enderecoApi}${caminho}`, {
    headers: { Accept: 'application/json' },
    signal: sinal,
  })

  if (!resposta.ok) {
    let detalhe = `A API respondeu com o status ${resposta.status}.`
    try {
      const corpo = (await resposta.json()) as {
        detail?: string | { message?: string }
      }
      if (typeof corpo.detail === 'string') detalhe = corpo.detail
      else if (corpo.detail?.message) detalhe = corpo.detail.message
    } catch {
      // Mantém a mensagem de status quando a resposta não contém JSON.
    }
    throw new Error(detalhe)
  }

  return (await resposta.json()) as T
}

function montarParametros(filtros: FiltrosPainel, incluirDimensoes = true): string {
  const parametros = new URLSearchParams({
    start_date: filtros.dataInicial,
    end_date: filtros.dataFinal,
  })

  if (incluirDimensoes && filtros.identificadorProduto) {
    parametros.set('product_id', filtros.identificadorProduto)
  }
  if (incluirDimensoes && filtros.categoria) {
    parametros.set('category', filtros.categoria)
  }

  return parametros.toString()
}

export function consultarIndicadores(
  filtros: FiltrosPainel,
  sinal: AbortSignal,
): Promise<RespostaIndicadores> {
  return obterJson(`/api/v1/metrics?${montarParametros(filtros)}`, sinal)
}

export function consultarOpcoesDimensoes(
  filtros: FiltrosPainel,
  sinal: AbortSignal,
): Promise<RespostaIndicadores> {
  return obterJson(`/api/v1/metrics?${montarParametros(filtros, false)}`, sinal)
}

export function consultarAlerta(
  filtros: FiltrosPainel,
  sinal: AbortSignal,
): Promise<RespostaAlerta> {
  return obterJson(`/api/v1/alerts?${montarParametros(filtros)}`, sinal)
}

export function consultarAlertasEstoque(
  filtros: FiltrosPainel,
  sinal: AbortSignal,
): Promise<RespostaAlertasEstoque> {
  const parametros = new URLSearchParams()
  if (filtros.identificadorProduto) parametros.set('product_id', filtros.identificadorProduto)
  if (filtros.categoria) parametros.set('category', filtros.categoria)
  const consulta = parametros.size ? `?${parametros.toString()}` : ''
  return obterJson(`/api/v1/inventory/alerts${consulta}`, sinal)
}

export function consultarHistoricoEstoque(
  limite: number,
  deslocamento: number,
  sinal: AbortSignal,
): Promise<RespostaHistoricoEstoque> {
  return obterJson(`/api/v1/inventory/history?limit=${limite}&offset=${deslocamento}`, sinal)
}

export function consultarDetalheSnapshot(
  identificador: string,
  sinal: AbortSignal,
): Promise<DetalheSnapshotEstoque> {
  return obterJson(`/api/v1/inventory/history/snapshots/${identificador}`, sinal)
}

async function enviarCsv<T>(caminho: string, arquivo: File, metodo: 'POST' | 'PUT'): Promise<T> {
  const formulario = new FormData()
  formulario.set('arquivo', arquivo)
  const resposta = await fetch(`${enderecoApi}${caminho}`, {
    method: metodo,
    headers: { Accept: 'application/json' },
    body: formulario,
  })

  if (!resposta.ok) {
    let mensagem = `A API respondeu com o status ${resposta.status}.`
    try {
      const corpo = (await resposta.json()) as {
        detail?: string | { message?: string }
      }
      if (typeof corpo.detail === 'string') mensagem = corpo.detail
      else if (corpo.detail?.message) mensagem = corpo.detail.message
    } catch {
      // Mantém a mensagem de status quando a resposta não contém JSON.
    }
    throw new Error(mensagem)
  }

  return (await resposta.json()) as T
}

export function importarCsvVendas(arquivo: File): Promise<ResultadoImportacaoVendas> {
  return enviarCsv('/api/v1/imports', arquivo, 'POST')
}

export function importarCsvEstoque(arquivo: File): Promise<ResultadoImportacaoEstoque> {
  return enviarCsv('/api/v1/inventory', arquivo, 'PUT')
}

export function consultarErrosImportacao(
  identificador: string,
): Promise<{ errors: ErroValidacaoImportacao[] }> {
  return obterJson(`/api/v1/imports/${identificador}/errors`, new AbortController().signal)
}
