import type { IndicadorDiario } from '../dados/servico_api'
import { formatarData, formatarMoeda } from '../utilitarios/formatacao'

type Props = { dados: IndicadorDiario[]; dataInicial: string; dataFinal: string }

const largura = 760
const altura = 250
const margem = { topo: 18, direita: 56, inferior: 38, esquerda: 82 }

export function GraficoEvolucao({ dados, dataInicial, dataFinal }: Props) {
  const valores = dados.map((item) => Number(item.revenue))
  const maximo = Math.max(...valores, 1)
  const minimo = Math.min(...valores, 0)
  const intervalo = maximo - minimo || 1
  const maximoPedidos = Math.max(...dados.map((item) => item.distinct_orders), 1)
  const areaLargura = largura - margem.esquerda - margem.direita
  const areaAltura = altura - margem.topo - margem.inferior
  const instanteInicial = Date.parse(`${dataInicial}T00:00:00Z`)
  const instanteFinal = Date.parse(`${dataFinal}T00:00:00Z`)
  const duracaoPeriodo = instanteFinal - instanteInicial
  const pontos = dados.map((item) => {
    const instante = Date.parse(`${item.date}T00:00:00Z`)
    const posicaoNoPeriodo =
      duracaoPeriodo <= 0
        ? 0.5
        : Math.min(1, Math.max(0, (instante - instanteInicial) / duracaoPeriodo))
    const x = margem.esquerda + posicaoNoPeriodo * areaLargura
    const y = margem.topo + ((maximo - Number(item.revenue)) / intervalo) * areaAltura
    return { x, y, item }
  })
  const larguraBarra = Math.min(13, areaLargura / Math.max(dados.length * 1.6, 1))
  const caminho = pontos.map(({ x, y }, indice) => `${indice ? 'L' : 'M'} ${x} ${y}`).join(' ')
  const rotulos = Array.from(new Set([0, Math.floor((dados.length - 1) / 2), dados.length - 1]))

  if (dados.length === 0) {
    return (
      <div className="estado-vazio grafico-vazio">
        <span className="estado-vazio__icone" aria-hidden="true">
          ↗
        </span>
        <p>Não há vendas nesse período.</p>
        <span>Escolha outras datas ou importe um CSV.</span>
      </div>
    )
  }

  return (
    <div className="grafico" role="img" aria-label="Evolução diária de receita e pedidos">
      <svg viewBox={`0 0 ${largura} ${altura}`} preserveAspectRatio="none">
        <title>Receita e pedidos por dia</title>
        <desc>Colunas azuis mostram os pedidos e a linha mostra a receita diária em reais.</desc>
        <defs>
          <linearGradient id="gradiente-receita" x1="0" x2="0" y1="0" y2="1">
            <stop offset="0%" stopColor="#b9d5ff" />
            <stop offset="100%" stopColor="#ffffff" />
          </linearGradient>
        </defs>
        {[0, 1, 2, 3].map((passo) => {
          const y = margem.topo + (passo / 3) * areaAltura
          const valor = maximo - (passo / 3) * intervalo
          return (
            <g key={passo}>
              <line
                x1={margem.esquerda}
                x2={largura - margem.direita}
                y1={y}
                y2={y}
                className="grafico__grade"
              />
              <text x={margem.esquerda - 12} y={y + 4} textAnchor="end" className="grafico__eixo">
                {new Intl.NumberFormat('pt-BR', {
                  notation: 'compact',
                  maximumFractionDigits: 1,
                }).format(valor)}
              </text>
              <text
                x={largura - margem.direita + 9}
                y={y + 4}
                textAnchor="start"
                className="grafico__eixo"
              >
                {Math.round(maximoPedidos * (1 - passo / 3))}
              </text>
            </g>
          )
        })}
        {pontos.length > 1 && (
          <path
            d={`${caminho} L ${pontos[pontos.length - 1].x} ${altura - margem.inferior} L ${pontos[0].x} ${altura - margem.inferior} Z`}
            className="grafico__area"
          />
        )}
        {pontos.map(({ x, item }) => {
          const alturaBarra = (item.distinct_orders / maximoPedidos) * areaAltura
          return (
            <rect
              key={`pedidos-${item.date}`}
              aria-hidden="true"
              x={x - larguraBarra / 2}
              y={altura - margem.inferior - alturaBarra}
              width={larguraBarra}
              height={alturaBarra}
              rx="2"
              className="grafico__barra-pedidos"
            >
              <title>{`${formatarData(item.date, { year: 'numeric' })}: ${item.distinct_orders} pedidos`}</title>
            </rect>
          )
        })}
        {pontos.length > 1 && <path d={caminho} className="grafico__linha" />}
        {pontos.map(({ x, y, item }) => (
          <g key={item.date} className="grafico__ponto">
            <circle cx={x} cy={y} r="4" />
            <title>{`${formatarData(item.date, { year: 'numeric' })}: ${formatarMoeda(item.revenue)}`}</title>
          </g>
        ))}
        {rotulos.map((indice) => {
          const ponto = pontos[indice]
          if (!ponto) return null
          return (
            <text
              key={ponto.item.date}
              x={ponto.x}
              y={altura - 10}
              textAnchor="middle"
              className="grafico__eixo"
            >
              {formatarData(ponto.item.date)}
            </text>
          )
        })}
      </svg>
    </div>
  )
}
