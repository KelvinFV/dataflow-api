import { useEffect, useMemo, useState } from 'react'
import {
  consultarDetalheSnapshot,
  consultarHistoricoEstoque,
  type DetalheSnapshotEstoque,
  type RespostaHistoricoEstoque,
} from '../dados/servico_api'
import { formatarQuantidade } from '../utilitarios/formatacao'

const tamanhoPagina = 10

export function HistoricoEstoque({ chaveAtualizacao }: { chaveAtualizacao: number }) {
  const [historico, setHistorico] = useState<RespostaHistoricoEstoque | null>(null)
  const [detalheAtual, setDetalheAtual] = useState<DetalheSnapshotEstoque | null>(null)
  const [detalheAnterior, setDetalheAnterior] = useState<DetalheSnapshotEstoque | null>(null)
  const [snapshotAtual, setSnapshotAtual] = useState('')
  const [snapshotAnterior, setSnapshotAnterior] = useState('')
  const [produto, setProduto] = useState('')
  const [deslocamento, setDeslocamento] = useState(0)
  const [erro, setErro] = useState<string | null>(null)
  const [carregando, setCarregando] = useState(true)

  useEffect(() => {
    const controlador = new AbortController()
    consultarHistoricoEstoque(tamanhoPagina, deslocamento, controlador.signal)
      .then((resultado) => {
        setHistorico(resultado)
        setErro(null)
        setSnapshotAtual(resultado.items[0]?.id ?? '')
        setSnapshotAnterior(resultado.items[1]?.id ?? '')
      })
      .catch((falha: unknown) => {
        if (falha instanceof DOMException && falha.name === 'AbortError') return
        setErro(falha instanceof Error ? falha.message : 'Não foi possível carregar o histórico.')
      })
      .finally(() => setCarregando(false))
    return () => controlador.abort()
  }, [chaveAtualizacao, deslocamento])

  useEffect(() => {
    if (!snapshotAtual) return
    const controlador = new AbortController()
    consultarDetalheSnapshot(snapshotAtual, controlador.signal)
      .then(setDetalheAtual)
      .catch((falha: unknown) => {
        if (falha instanceof DOMException && falha.name === 'AbortError') return
        setErro(falha instanceof Error ? falha.message : 'Não foi possível consultar o snapshot.')
      })
    return () => controlador.abort()
  }, [snapshotAtual])

  useEffect(() => {
    if (!snapshotAnterior) return
    const controlador = new AbortController()
    consultarDetalheSnapshot(snapshotAnterior, controlador.signal)
      .then(setDetalheAnterior)
      .catch((falha: unknown) => {
        if (falha instanceof DOMException && falha.name === 'AbortError') return
        setErro(falha instanceof Error ? falha.message : 'Não foi possível consultar o snapshot.')
      })
    return () => controlador.abort()
  }, [snapshotAnterior])

  const produtos = useMemo(() => detalheAtual?.items ?? [], [detalheAtual])
  const produtoSelecionado = produtos.some((item) => item.product_id === produto)
    ? produto
    : (produtos[0]?.product_id ?? '')
  const posicaoAtual = produtos.find((item) => item.product_id === produtoSelecionado)
  const posicaoAnterior = detalheAnterior?.items.find(
    (item) => item.product_id === produtoSelecionado,
  )
  const variacao = useMemo(() => {
    if (!posicaoAtual || !posicaoAnterior) return null
    return posicaoAtual.quantity_available - posicaoAnterior.quantity_available
  }, [posicaoAtual, posicaoAnterior])

  function formatarInstante(valor: string) {
    return new Intl.DateTimeFormat('pt-BR', { dateStyle: 'short', timeStyle: 'short' }).format(
      new Date(valor),
    )
  }

  return (
    <section className="cartao cartao-historico" aria-labelledby="titulo-historico-estoque">
      <div className="cartao__cabecalho">
        <div>
          <h2 id="titulo-historico-estoque">Histórico de estoque</h2>
          <p>Snapshots importados e comparação de saldo por produto</p>
        </div>
        {historico && <span className="etiqueta-contagem">{historico.total} importações</span>}
      </div>

      {carregando && !historico ? (
        <p className="estoque-vazio" role="status">Carregando histórico…</p>
      ) : erro ? (
        <p className="historico-erro" role="alert">{erro}</p>
      ) : !historico?.total ? (
        <p className="estoque-vazio">Nenhum histórico disponível. Importe um snapshot de estoque.</p>
      ) : (
        <>
          <div className="tabela-conteiner">
            <table className="tabela-historico">
              <thead>
                <tr>
                  <th>Importado em</th>
                  <th>Produtos</th>
                  <th>Estoque baixo</th>
                  <th>Esgotados</th>
                  <th>Ação</th>
                </tr>
              </thead>
              <tbody>
                {historico.items.map((snapshot) => (
                  <tr key={snapshot.id}>
                    <td>{formatarInstante(snapshot.imported_at)}</td>
                    <td>{formatarQuantidade(snapshot.products_total)}</td>
                    <td>{formatarQuantidade(snapshot.low_stock_products)}</td>
                    <td>{formatarQuantidade(snapshot.out_of_stock_products)}</td>
                    <td>
                      <button
                        className="botao-historico"
                        type="button"
                        aria-label={`Comparar a partir de ${formatarInstante(snapshot.imported_at)}`}
                        onClick={() => setSnapshotAtual(snapshot.id)}
                      >
                        {snapshot.id === snapshotAtual ? 'Selecionado' : 'Comparar'}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="controles-historico">
            <button
              type="button"
              className="botao-historico"
              disabled={deslocamento === 0}
              onClick={() => setDeslocamento((atual) => Math.max(0, atual - tamanhoPagina))}
            >
              Mais recentes
            </button>
            <span>
              {deslocamento + 1}–{Math.min(deslocamento + tamanhoPagina, historico.total)} de{' '}
              {historico.total}
            </span>
            <button
              type="button"
              className="botao-historico"
              disabled={deslocamento + tamanhoPagina >= historico.total}
              onClick={() => setDeslocamento((atual) => atual + tamanhoPagina)}
            >
              Anteriores
            </button>
          </div>

          <div className="comparacao-historico">
            <h3>Comparar posição de um produto</h3>
            <div className="campos-historico">
              <label>
                <span>Snapshot atual</span>
                <select aria-label="Snapshot atual" value={snapshotAtual} onChange={(evento) => setSnapshotAtual(evento.target.value)}>
                  {historico.items.map((item) => <option key={item.id} value={item.id}>{formatarInstante(item.imported_at)} · {item.products_total} produtos</option>)}
                </select>
              </label>
              <label>
                <span>Comparar com</span>
                <select aria-label="Snapshot de comparação" value={snapshotAnterior} onChange={(evento) => setSnapshotAnterior(evento.target.value)}>
                  <option value="">Selecione uma importação</option>
                  {historico.items.filter((item) => item.id !== snapshotAtual).map((item) => <option key={item.id} value={item.id}>{formatarInstante(item.imported_at)} · {item.products_total} produtos</option>)}
                </select>
              </label>
              <label>
                <span>Produto</span>
                <select aria-label="Produto do histórico" value={produtoSelecionado} onChange={(evento) => setProduto(evento.target.value)} disabled={!produtos.length}>
                  {produtos.map((item) => <option key={item.product_id} value={item.product_id}>{item.product_name} · {item.product_id}</option>)}
                </select>
              </label>
            </div>
            {snapshotAnterior && produtoSelecionado && (
              <div className="resultado-comparacao" aria-live="polite">
                <span>{posicaoAtual ? formatarQuantidade(posicaoAtual.quantity_available) : 'Ausente'} unidades no snapshot selecionado</span>
                <span>{posicaoAnterior ? formatarQuantidade(posicaoAnterior.quantity_available) : 'Ausente'} unidades no snapshot comparado</span>
                <strong>
                  {variacao === null
                    ? 'Produto não consta nos dois snapshots.'
                    : `${variacao > 0 ? '+' : ''}${formatarQuantidade(variacao)} unidades de variação`}
                </strong>
              </div>
            )}
          </div>
        </>
      )}
    </section>
  )
}
