import { useState, type FormEvent } from 'react'
import {
  consultarErrosImportacao,
  importarCsvEstoque,
  importarCsvVendas,
  type ErroValidacaoImportacao,
  type ResultadoImportacaoEstoque,
  type ResultadoImportacaoVendas,
} from '../dados/servico_api'

const LIMITE_ARQUIVO_BYTES = 10 * 1024 * 1024

export function ImportarArquivos({ aoConcluir }: { aoConcluir: () => void }) {
  const [arquivoVendas, setArquivoVendas] = useState<File | null>(null)
  const [arquivoEstoque, setArquivoEstoque] = useState<File | null>(null)
  const [enviandoVendas, setEnviandoVendas] = useState(false)
  const [enviandoEstoque, setEnviandoEstoque] = useState(false)
  const [erroVendas, setErroVendas] = useState<string | null>(null)
  const [erroEstoque, setErroEstoque] = useState<string | null>(null)
  const [detalheErrosIndisponivel, setDetalheErrosIndisponivel] = useState(false)
  const [resultadoVendas, setResultadoVendas] = useState<ResultadoImportacaoVendas | null>(null)
  const [errosValidacao, setErrosValidacao] = useState<ErroValidacaoImportacao[]>([])
  const [resultadoEstoque, setResultadoEstoque] = useState<ResultadoImportacaoEstoque | null>(null)

  async function enviarVendas(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault()
    if (!arquivoVendas) return
    setErroVendas(null)
    setResultadoVendas(null)
    setErrosValidacao([])
    setDetalheErrosIndisponivel(false)

    const erroArquivo = validarArquivo(arquivoVendas)
    if (erroArquivo) {
      setErroVendas(erroArquivo)
      return
    }

    setEnviandoVendas(true)
    try {
      const resultado = await importarCsvVendas(arquivoVendas)
      setResultadoVendas(resultado)
      if (resultado.rejected_rows > 0) {
        try {
          const consulta = await consultarErrosImportacao(resultado.id)
          setErrosValidacao(consulta.errors)
        } catch {
          setDetalheErrosIndisponivel(true)
        }
      }
      aoConcluir()
    } catch (falha) {
      setErroVendas(mensagemErro(falha))
    } finally {
      setEnviandoVendas(false)
    }
  }

  async function enviarEstoque(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault()
    if (!arquivoEstoque) return
    setErroEstoque(null)
    setResultadoEstoque(null)

    const erroArquivo = validarArquivo(arquivoEstoque)
    if (erroArquivo) {
      setErroEstoque(erroArquivo)
      return
    }

    setEnviandoEstoque(true)
    try {
      const resultado = await importarCsvEstoque(arquivoEstoque)
      setResultadoEstoque(resultado)
      aoConcluir()
    } catch (falha) {
      setErroEstoque(mensagemErro(falha))
    } finally {
      setEnviandoEstoque(false)
    }
  }

  return (
    <section className="cartao cartao-importacao" aria-labelledby="titulo-importacao">
      <div className="cartao__cabecalho cartao-importacao__cabecalho">
        <div>
          <h2 id="titulo-importacao">Importar dados</h2>
          <p>Envie arquivos CSV para atualizar os indicadores e os alertas.</p>
        </div>
        <span className="importacao-limite">Até 10 MiB por arquivo</span>
      </div>

      <div className="grade-importacao">
        <form className="formulario-importacao" onSubmit={enviarVendas}>
          <label htmlFor="arquivo-vendas">Vendas</label>
          <p>CSV com os registros de vendas e itens dos pedidos.</p>
          <input
            id="arquivo-vendas"
            type="file"
            accept=".csv,text/csv"
            aria-describedby="ajuda-vendas"
            onChange={(evento) => {
              setArquivoVendas(evento.target.files?.[0] ?? null)
              setErroVendas(null)
              setResultadoVendas(null)
            }}
          />
          <small id="ajuda-vendas">
            O mesmo arquivo pode ser reenviado sem duplicar registros.
          </small>
          <button type="submit" disabled={!arquivoVendas || enviandoVendas}>
            {enviandoVendas ? 'Importando vendas…' : 'Importar vendas'}
          </button>
          {erroVendas && (
            <p className="importacao-erro" role="alert">
              {erroVendas}
            </p>
          )}
          {resultadoVendas && (
            <div className="importacao-resultado" role="status">
              <strong>
                {resultadoVendas.duplicate
                  ? 'Arquivo já importado'
                  : resultadoVendas.status === 'FAILED'
                    ? 'Arquivo não processado'
                    : 'Importação de vendas concluída'}
              </strong>
              <span>
                {resultadoVendas.accepted_rows} aceitas · {resultadoVendas.rejected_rows} rejeitadas
              </span>
              {errosValidacao.length > 0 && (
                <ul>
                  {errosValidacao.slice(0, 3).map((erro, indice) => (
                    <li key={`${erro.row_number}-${erro.field}-${indice}`}>
                      Linha {erro.row_number ?? 'cabeçalho'}
                      {erro.field ? ` · ${erro.field}` : ''}: {erro.message}
                    </li>
                  ))}
                </ul>
              )}
              {resultadoVendas.rejected_rows > 3 && (
                <small>
                  Mais {resultadoVendas.rejected_rows - 3} erros na documentação da API.
                </small>
              )}
              {detalheErrosIndisponivel && (
                <small>Não foi possível carregar a lista detalhada de erros.</small>
              )}
            </div>
          )}
        </form>

        <form className="formulario-importacao" onSubmit={enviarEstoque}>
          <label htmlFor="arquivo-estoque">Estoque atual</label>
          <p>CSV com o saldo disponível e o limite mínimo de cada produto.</p>
          <input
            id="arquivo-estoque"
            type="file"
            accept=".csv,text/csv"
            aria-describedby="ajuda-estoque"
            onChange={(evento) => {
              setArquivoEstoque(evento.target.files?.[0] ?? null)
              setErroEstoque(null)
              setResultadoEstoque(null)
            }}
          />
          <small id="ajuda-estoque">Cada envio substitui o snapshot completo de estoque.</small>
          <button type="submit" disabled={!arquivoEstoque || enviandoEstoque}>
            {enviandoEstoque ? 'Importando estoque…' : 'Importar estoque'}
          </button>
          {erroEstoque && (
            <p className="importacao-erro" role="alert">
              {erroEstoque}
            </p>
          )}
          {resultadoEstoque && (
            <div className="importacao-resultado" role="status">
              <strong>Snapshot de estoque atualizado</strong>
              <span>{resultadoEstoque.products_imported} produtos monitorados</span>
              <span>
                {resultadoEstoque.low_stock_products} com estoque baixo ·{' '}
                {resultadoEstoque.out_of_stock_products} esgotados
              </span>
            </div>
          )}
        </form>
      </div>
    </section>
  )
}

function validarArquivo(arquivo: File): string | null {
  if (!arquivo.name.toLocaleLowerCase('pt-BR').endsWith('.csv')) {
    return 'Selecione um arquivo com extensão .csv.'
  }
  if (arquivo.size > LIMITE_ARQUIVO_BYTES) {
    return 'O arquivo ultrapassa o limite de 10 MiB.'
  }
  return null
}

function mensagemErro(falha: unknown): string {
  return falha instanceof Error ? falha.message : 'Não foi possível importar o arquivo.'
}
