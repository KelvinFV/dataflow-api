export function formatarMoeda(valor: string | number | null): string {
  if (valor === null) return '—'
  return new Intl.NumberFormat('pt-BR', {
    style: 'currency',
    currency: 'BRL',
    maximumFractionDigits: 2,
  }).format(Number(valor))
}

export function formatarQuantidade(valor: string | number): string {
  return new Intl.NumberFormat('pt-BR', { maximumFractionDigits: 2 }).format(Number(valor))
}

export function formatarData(valor: string, opcoes?: Intl.DateTimeFormatOptions): string {
  const [ano, mes, dia] = valor.split('-').map(Number)
  return new Intl.DateTimeFormat('pt-BR', {
    day: '2-digit',
    month: 'short',
    timeZone: 'UTC',
    ...opcoes,
  }).format(new Date(Date.UTC(ano, mes - 1, dia)))
}

export function formatarPercentual(valor: string | null): string {
  if (valor === null) return 'Sem base comparativa'
  const numero = Number(valor)
  const sinal = numero > 0 ? '+' : ''
  return `${sinal}${new Intl.NumberFormat('pt-BR', {
    maximumFractionDigits: 1,
  }).format(numero)}%`
}
