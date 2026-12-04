import type { DesempenhoCategoria, DesempenhoProduto } from '../dados/servico_api'
import { formatarMoeda, formatarQuantidade } from '../utilitarios/formatacao'

export function TabelaProdutos({
  produtos,
  limite = 5,
}: {
  produtos: DesempenhoProduto[]
  limite?: number
}) {
  const ordenados = [...produtos]
    .sort((a, b) => Number(b.revenue) - Number(a.revenue))
    .slice(0, limite)
  return (
    <div className="tabela-conteiner">
      <table>
        <caption className="texto-acessivel">
          Produtos ordenados por receita no período selecionado.
        </caption>
        <thead>
          <tr>
            <th scope="col">Produto</th>
            <th scope="col">Unidades</th>
            <th scope="col">Receita</th>
          </tr>
        </thead>
        <tbody>
          {ordenados.map((produto, indice) => (
            <tr key={produto.product_id}>
              <td>
                <span className="produto-nome">
                  <span className="produto-posicao">{String(indice + 1).padStart(2, '0')}</span>
                  <span>
                    <strong>{produto.product_name}</strong>
                    <small>{produto.product_id}</small>
                  </span>
                </span>
              </td>
              <td>{formatarQuantidade(produto.quantity)}</td>
              <td className="valor-destaque">{formatarMoeda(produto.revenue)}</td>
            </tr>
          ))}
          {ordenados.length === 0 && (
            <tr>
              <td colSpan={3} className="tabela-vazia">
                Sem produtos para exibir.
              </td>
            </tr>
          )}
        </tbody>
      </table>
    </div>
  )
}

export function TabelaCategorias({ categorias }: { categorias: DesempenhoCategoria[] }) {
  const ordenadas = [...categorias].sort((a, b) => Number(b.revenue) - Number(a.revenue))
  return (
    <div className="tabela-conteiner">
      <table>
        <caption className="texto-acessivel">
          Desempenho detalhado das categorias no período selecionado.
        </caption>
        <thead>
          <tr>
            <th scope="col">Categoria</th>
            <th scope="col">Pedidos</th>
            <th scope="col">Unidades</th>
            <th scope="col">Receita</th>
          </tr>
        </thead>
        <tbody>
          {ordenadas.map((categoria) => (
            <tr key={categoria.category}>
              <td className="valor-destaque">{categoria.category}</td>
              <td>{formatarQuantidade(categoria.distinct_orders)}</td>
              <td>{formatarQuantidade(categoria.quantity)}</td>
              <td className="valor-destaque">{formatarMoeda(categoria.revenue)}</td>
            </tr>
          ))}
          {ordenadas.length === 0 && (
            <tr>
              <td colSpan={4} className="tabela-vazia">
                Sem categorias para exibir.
              </td>
            </tr>
          )}
        </tbody>
      </table>
    </div>
  )
}

export function ListaCategorias({ categorias }: { categorias: DesempenhoCategoria[] }) {
  const ordenadas = [...categorias].sort((a, b) => Number(b.revenue) - Number(a.revenue))
  const maiorReceita = Math.max(...ordenadas.map((item) => Number(item.revenue)), 1)
  return (
    <div className="lista-categorias">
      {ordenadas.length === 0 && <p className="tabela-vazia">Sem categorias para exibir.</p>}
      {ordenadas.map((categoria, indice) => (
        <div className="categoria-item" key={categoria.category}>
          <div className="categoria-item__rotulo">
            <span>
              <i className={`categoria-ponto categoria-ponto--${indice % 5}`} />
              {categoria.category}
            </span>
            <strong>{formatarMoeda(categoria.revenue)}</strong>
          </div>
          <div className="barra">
            <span style={{ width: `${(Number(categoria.revenue) / maiorReceita) * 100}%` }} />
          </div>
          <small>{formatarQuantidade(categoria.quantity)} unidades vendidas</small>
        </div>
      ))}
    </div>
  )
}
