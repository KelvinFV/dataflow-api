import type { ItemAlertaEstoque } from '../dados/servico_api'

export function TabelaEstoque({ itens }: { itens: ItemAlertaEstoque[] }) {
  if (itens.length === 0) {
    return <p className="estoque-vazio">Nenhum produto está no limite mínimo de estoque.</p>
  }

  return (
    <div className="tabela-rolagem">
      <table className="tabela-estoque">
        <thead>
          <tr>
            <th scope="col">Produto</th>
            <th scope="col">Categoria</th>
            <th scope="col">Disponível</th>
            <th scope="col">Limite mínimo</th>
            <th scope="col">Situação</th>
          </tr>
        </thead>
        <tbody>
          {itens.map((item) => (
            <tr key={item.product_id}>
              <th scope="row">
                <span>{item.product_name}</span>
                <small>{item.product_id}</small>
              </th>
              <td>{item.category}</td>
              <td>{item.quantity_available}</td>
              <td>{item.reorder_point}</td>
              <td>
                <span
                  className={`estoque-situacao ${item.status === 'OUT_OF_STOCK' ? 'estoque-situacao--esgotado' : ''}`}
                >
                  {item.status === 'OUT_OF_STOCK' ? 'Esgotado' : 'Estoque baixo'}
                </span>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
