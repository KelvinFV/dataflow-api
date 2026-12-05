import { useEffect, useMemo, useRef, useState, type KeyboardEvent } from 'react'
import {
  consultarAlerta,
  consultarAlertasEstoque,
  consultarIndicadores,
  consultarOpcoesDimensoes,
  enderecoApi,
  type FiltrosPainel,
  type RespostaAlerta,
  type RespostaAlertasEstoque,
  type RespostaIndicadores,
} from './dados/servico_api'
import { GraficoEvolucao } from './componentes/GraficoEvolucao'
import { ListaCategorias, TabelaCategorias, TabelaProdutos } from './componentes/TabelaDesempenho'
import { TabelaEstoque } from './componentes/TabelaEstoque'
import { ImportarArquivos } from './componentes/ImportarArquivos'
import { HistoricoEstoque } from './componentes/HistoricoEstoque'
import {
  formatarData,
  formatarMoeda,
  formatarPercentual,
  formatarQuantidade,
} from './utilitarios/formatacao'
import './painel.css'

type DadosPainel = {
  indicadores: RespostaIndicadores
  alerta: RespostaAlerta
  estoque: RespostaAlertasEstoque
  opcoes: RespostaIndicadores
}

type ResultadoConsulta = { chave: string; erro: string | null }
type AbaPainel = 'visao-geral' | 'produtos' | 'categorias'

const ordemAbas: AbaPainel[] = ['visao-geral', 'produtos', 'categorias']

const filtrosIniciais: FiltrosPainel = {
  dataInicial: '2026-11-01',
  dataFinal: '2026-11-29',
}

function Icone({
  nome,
}: {
  nome:
    | 'marca'
    | 'calendario'
    | 'vendas'
    | 'pedido'
    | 'ticket'
    | 'caixa'
    | 'alerta'
    | 'documento'
    | 'atualizar'
}) {
  const caminhos = {
    marca: (
      <>
        <path d="M4 17V9m6 8V4m6 13v-5m6 5V7" />
        <path d="M2 21h20" />
      </>
    ),
    calendario: (
      <>
        <rect x="3" y="5" width="18" height="16" rx="2" />
        <path d="M16 3v4M8 3v4M3 10h18" />
      </>
    ),
    vendas: (
      <>
        <path d="M3 17 9 11l4 4 8-9" />
        <path d="M15 6h6v6" />
      </>
    ),
    pedido: (
      <>
        <path d="M8 6h13M8 12h13M8 18h13" />
        <circle cx="3" cy="6" r="1" />
        <circle cx="3" cy="12" r="1" />
        <circle cx="3" cy="18" r="1" />
      </>
    ),
    ticket: (
      <>
        <path d="M3 7a2 2 0 0 0 0 4v2a2 2 0 0 0 0 4h18a2 2 0 0 0 0-4v-2a2 2 0 0 0 0-4Z" />
        <path d="M13 7v2m0 3v2m0 3v2" />
      </>
    ),
    caixa: (
      <>
        <path d="m3 7 9-4 9 4-9 4-9-4Z" />
        <path d="M3 7v10l9 4 9-4V7M12 11v10" />
      </>
    ),
    alerta: (
      <>
        <path d="M10.3 3.9 2.4 17.5A2 2 0 0 0 4.1 20h15.8a2 2 0 0 0 1.7-2.5L13.7 3.9a2 2 0 0 0-3.4 0Z" />
        <path d="M12 9v4m0 3h.01" />
      </>
    ),
    documento: (
      <>
        <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8Z" />
        <path d="M14 2v6h6M8 13h8m-8 4h8" />
      </>
    ),
    atualizar: (
      <>
        <path d="M20 7v5h-5" />
        <path d="M4 17v-5h5" />
        <path d="M5.6 9a7 7 0 0 1 11.6-2L20 12M4 12l2.8 5a7 7 0 0 0 11.6-2" />
      </>
    ),
  }
  return (
    <svg
      aria-hidden="true"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.8"
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      {caminhos[nome]}
    </svg>
  )
}

function CartaoIndicador({
  titulo,
  valor,
  detalhe,
  icone,
}: {
  titulo: string
  valor: string
  detalhe: string
  icone: 'vendas' | 'pedido' | 'ticket' | 'caixa'
}) {
  return (
    <article className="cartao-indicador">
      <div className="cartao-indicador__topo">
        <span>{titulo}</span>
        <span className="cartao-indicador__icone">
          <Icone nome={icone} />
        </span>
      </div>
      <strong className="cartao-indicador__valor">{valor}</strong>
      <span className="cartao-indicador__detalhe">{detalhe}</span>
    </article>
  )
}

export default function Painel() {
  const [abaAtiva, setAbaAtiva] = useState<AbaPainel>('visao-geral')
  const [buscaProduto, setBuscaProduto] = useState('')
  const referenciasAbas = useRef<Record<AbaPainel, HTMLButtonElement | null>>({
    'visao-geral': null,
    produtos: null,
    categorias: null,
  })
  const [filtros, setFiltros] = useState(filtrosIniciais)
  const [dados, setDados] = useState<DadosPainel | null>(null)
  const [resultadoConsulta, setResultadoConsulta] = useState<ResultadoConsulta | null>(null)
  const [numeroAtualizacao, setNumeroAtualizacao] = useState(0)
  const [atualizadoEm, setAtualizadoEm] = useState<Date | null>(null)
  const datasValidas = Boolean(
    filtros.dataInicial && filtros.dataFinal && filtros.dataInicial <= filtros.dataFinal,
  )
  const chaveConsulta = `${JSON.stringify(filtros)}:${numeroAtualizacao}`
  const carregando = datasValidas && resultadoConsulta?.chave !== chaveConsulta
  const erro = resultadoConsulta?.chave === chaveConsulta ? resultadoConsulta.erro : null

  useEffect(() => {
    if (!datasValidas) return

    const controlador = new AbortController()
    const chave = chaveConsulta

    Promise.all([
      consultarIndicadores(filtros, controlador.signal),
      consultarOpcoesDimensoes(filtros, controlador.signal),
      consultarAlerta(filtros, controlador.signal),
      consultarAlertasEstoque(filtros, controlador.signal),
    ])
      .then(([indicadores, opcoes, alerta, estoque]) => {
        setDados({ indicadores, opcoes, alerta, estoque })
        setAtualizadoEm(new Date())
        setResultadoConsulta({ chave, erro: null })
      })
      .catch((falha: unknown) => {
        if (falha instanceof DOMException && falha.name === 'AbortError') return
        setResultadoConsulta({
          chave,
          erro: falha instanceof Error ? falha.message : 'Não foi possível carregar os dados.',
        })
      })

    return () => controlador.abort()
  }, [chaveConsulta, datasValidas, filtros])

  const produtos = useMemo(() => dados?.opcoes.by_product ?? [], [dados])
  const categorias = useMemo(() => dados?.opcoes.by_category ?? [], [dados])
  const produtosFiltrados = useMemo(() => {
    const termo = buscaProduto.trim().toLocaleLowerCase('pt-BR')
    if (!termo) return dados?.indicadores.by_product ?? []
    return (dados?.indicadores.by_product ?? []).filter(
      (produto) =>
        produto.product_name.toLocaleLowerCase('pt-BR').includes(termo) ||
        produto.product_id.toLocaleLowerCase('pt-BR').includes(termo),
    )
  }, [buscaProduto, dados])
  const resumo = dados?.indicadores.summary
  function alterarFiltro(chave: keyof FiltrosPainel, valor: string) {
    setFiltros((atuais) => ({ ...atuais, [chave]: valor || undefined }))
  }

  function atualizarPainel() {
    setNumeroAtualizacao((atual) => atual + 1)
  }

  function selecionarAba(aba: AbaPainel) {
    setAbaAtiva(aba)
    if (aba !== 'produtos') setBuscaProduto('')
  }

  function navegarAbas(evento: KeyboardEvent<HTMLButtonElement>, abaAtual: AbaPainel) {
    const indiceAtual = ordemAbas.indexOf(abaAtual)
    let proximoIndice = indiceAtual
    if (evento.key === 'ArrowDown' || evento.key === 'ArrowRight') {
      proximoIndice = (indiceAtual + 1) % ordemAbas.length
    } else if (evento.key === 'ArrowUp' || evento.key === 'ArrowLeft') {
      proximoIndice = (indiceAtual - 1 + ordemAbas.length) % ordemAbas.length
    } else if (evento.key === 'Home') {
      proximoIndice = 0
    } else if (evento.key === 'End') {
      proximoIndice = ordemAbas.length - 1
    } else {
      return
    }
    evento.preventDefault()
    const proximaAba = ordemAbas[proximoIndice]
    selecionarAba(proximaAba)
    referenciasAbas.current[proximaAba]?.focus()
  }

  return (
    <div className="estrutura">
      <aside className="barra-lateral">
        <a className="marca" href="#inicio" aria-label="DataFlow, início">
          <span className="marca__icone">
            <Icone nome="marca" />
          </span>
          <span>
            dataflow<span className="marca__ponto">.</span>
          </span>
        </a>
        <div className="navegacao__titulo">ESPAÇO DE TRABALHO</div>
        <nav aria-label="Navegação principal" role="tablist" aria-orientation="vertical">
          <button
            ref={(elemento) => {
              referenciasAbas.current['visao-geral'] = elemento
            }}
            className={`navegacao__item ${abaAtiva === 'visao-geral' ? 'navegacao__item--ativo' : ''}`}
            type="button"
            role="tab"
            id="aba-visao-geral"
            aria-label="Visão geral"
            aria-controls="painel-visao-geral"
            aria-selected={abaAtiva === 'visao-geral'}
            tabIndex={abaAtiva === 'visao-geral' ? 0 : -1}
            onClick={() => selecionarAba('visao-geral')}
            onKeyDown={(evento) => navegarAbas(evento, 'visao-geral')}
          >
            <span className="navegacao__simbolo">▦</span>Visão geral
          </button>
          <button
            ref={(elemento) => {
              referenciasAbas.current.produtos = elemento
            }}
            className={`navegacao__item ${abaAtiva === 'produtos' ? 'navegacao__item--ativo' : ''}`}
            type="button"
            role="tab"
            id="aba-produtos"
            aria-label="Produtos"
            aria-controls="painel-produtos"
            aria-selected={abaAtiva === 'produtos'}
            tabIndex={abaAtiva === 'produtos' ? 0 : -1}
            onClick={() => selecionarAba('produtos')}
            onKeyDown={(evento) => navegarAbas(evento, 'produtos')}
          >
            <span className="navegacao__simbolo">◫</span>Produtos
          </button>
          <button
            ref={(elemento) => {
              referenciasAbas.current.categorias = elemento
            }}
            className={`navegacao__item ${abaAtiva === 'categorias' ? 'navegacao__item--ativo' : ''}`}
            type="button"
            role="tab"
            id="aba-categorias"
            aria-label="Categorias"
            aria-controls="painel-categorias"
            aria-selected={abaAtiva === 'categorias'}
            tabIndex={abaAtiva === 'categorias' ? 0 : -1}
            onClick={() => selecionarAba('categorias')}
            onKeyDown={(evento) => navegarAbas(evento, 'categorias')}
          >
            <span className="navegacao__simbolo">◷</span>Categorias
          </button>
        </nav>
        <div className="barra-lateral__rodape">
          <div className="api-status" aria-live="polite">
            <span
              className={`api-status__ponto ${erro ? 'api-status__ponto--erro' : carregando ? 'api-status__ponto--carregando' : ''}`}
            />
            <span>API DataFlow</span>
            <small>{erro ? 'indisponível' : carregando ? 'conectando' : 'conectada'}</small>
          </div>
          <a className="documentacao" href={`${enderecoApi}/docs`} target="_blank" rel="noreferrer">
            <Icone nome="documento" /> Documentação da API <span aria-hidden="true">↗</span>
          </a>
          <span className="versao">DATAFLOW ANALYTICS · V1.0</span>
        </div>
      </aside>

      <main className="conteudo" id="inicio">
        <header className="cabecalho">
          <div className="cabecalho__contexto">
            <span>DataFlow</span>
            <span aria-hidden="true">/</span>
            <strong>
              {abaAtiva === 'visao-geral'
                ? 'Visão geral'
                : abaAtiva === 'produtos'
                  ? 'Produtos'
                  : 'Categorias'}
            </strong>
          </div>
          <div className="cabecalho__acoes">
            {atualizadoEm && (
              <span className="atualizado">
                Atualizado às{' '}
                {new Intl.DateTimeFormat('pt-BR', { hour: '2-digit', minute: '2-digit' }).format(
                  atualizadoEm,
                )}
              </span>
            )}
            <button
              className="botao-icone"
              type="button"
              onClick={atualizarPainel}
              aria-label="Atualizar dados"
              title="Atualizar dados"
            >
              <Icone nome="atualizar" />
            </button>
            <span className="avatar" aria-label="Painel de demonstração">
              DF
            </span>
          </div>
        </header>

        <section className="pagina" id="visao-geral">
          <div className="titulo-pagina">
            <div>
              <span className="sobretitulo">ANÁLISE DE VENDAS</span>
              <h1>
                {abaAtiva === 'visao-geral'
                  ? 'Visão geral'
                  : abaAtiva === 'produtos'
                    ? 'Produtos'
                    : 'Categorias'}
              </h1>
              <p>
                {abaAtiva === 'visao-geral'
                  ? 'Acompanhe o desempenho das suas vendas em um só lugar.'
                  : abaAtiva === 'produtos'
                    ? 'Pesquise e compare os produtos no período selecionado.'
                    : 'Compare receita, pedidos e unidades por categoria.'}
              </p>
            </div>
            <div className="periodo-resumo">
              <span className="periodo-resumo__icone">
                <Icone nome="calendario" />
              </span>
              <span>
                {formatarData(filtros.dataInicial, { year: 'numeric' })} —{' '}
                {formatarData(filtros.dataFinal, { year: 'numeric' })}
              </span>
            </div>
          </div>

          <section className="filtros" aria-label="Filtros do painel">
            <div className="filtros__titulo">
              <span className="filtros__marca" />
              <div>
                <strong>Refinar dados</strong>
                <small>Os indicadores acompanham os filtros aplicados</small>
              </div>
            </div>
            <label className="campo-data">
              <span>De</span>
              <input
                aria-label="Data inicial"
                type="date"
                value={filtros.dataInicial}
                max={filtros.dataFinal || undefined}
                onChange={(evento) => alterarFiltro('dataInicial', evento.target.value)}
              />
            </label>
            <label className="campo-data">
              <span>Até</span>
              <input
                aria-label="Data final"
                type="date"
                value={filtros.dataFinal}
                min={filtros.dataInicial}
                max={obterDataAtual()}
                onChange={(evento) => alterarFiltro('dataFinal', evento.target.value)}
              />
            </label>
            <label className="campo-selecao">
              <span>Produto</span>
              <select
                aria-label="Filtrar por produto"
                value={filtros.identificadorProduto ?? ''}
                onChange={(evento) => alterarFiltro('identificadorProduto', evento.target.value)}
              >
                <option value="">Todos os produtos</option>
                {produtos.map((produto) => (
                  <option key={produto.product_id} value={produto.product_id}>
                    {produto.product_name}
                  </option>
                ))}
              </select>
            </label>
            <label className="campo-selecao">
              <span>Categoria</span>
              <select
                aria-label="Filtrar por categoria"
                value={filtros.categoria ?? ''}
                onChange={(evento) => alterarFiltro('categoria', evento.target.value)}
              >
                <option value="">Todas as categorias</option>
                {categorias.map((item) => (
                  <option key={item.category} value={item.category}>
                    {item.category}
                  </option>
                ))}
              </select>
            </label>
            <button
              className="botao-limpar"
              type="button"
              onClick={() => setFiltros(filtrosIniciais)}
            >
              Limpar
            </button>
          </section>

          {abaAtiva === 'visao-geral' && <ImportarArquivos aoConcluir={atualizarPainel} />}

          {!datasValidas && (
            <div className="aviso aviso--erro" role="alert">
              A data inicial deve ser anterior ou igual à data final.
            </div>
          )}
          {erro && (
            <div className="aviso aviso--erro" role="alert">
              <span>
                <strong>Não foi possível carregar o painel.</strong>
                <br />
                {erro}
                <br />
                <small>Confira se a API está em execução e tente novamente.</small>
              </span>
              <button type="button" onClick={atualizarPainel}>
                Tentar novamente
              </button>
            </div>
          )}

          {!datasValidas || (erro && !dados) ? null : carregando && !dados ? (
            <div className="carregamento" role="status">
              <span className="carregamento__giro" />
              Carregando os indicadores…
            </div>
          ) : (
            <>
              {abaAtiva === 'visao-geral' && (
                <section
                  className="conteudo-aba"
                  id="painel-visao-geral"
                  role="tabpanel"
                  aria-labelledby="aba-visao-geral"
                  tabIndex={0}
                >
                  {carregando && (
                    <div className="barra-atualizacao" role="status">
                      Atualizando dados…
                    </div>
                  )}
                  <div className="grade-indicadores" aria-live="polite">
                    <CartaoIndicador
                      titulo="Receita total"
                      valor={formatarMoeda(resumo?.revenue ?? '0')}
                      detalhe="No período selecionado"
                      icone="vendas"
                    />
                    <CartaoIndicador
                      titulo="Pedidos"
                      valor={formatarQuantidade(resumo?.distinct_orders ?? 0)}
                      detalhe="Pedidos únicos"
                      icone="pedido"
                    />
                    <CartaoIndicador
                      titulo="Ticket médio"
                      valor={formatarMoeda(resumo?.average_order_value ?? null)}
                      detalhe="Receita por pedido"
                      icone="ticket"
                    />
                    <CartaoIndicador
                      titulo="Itens vendidos"
                      valor={formatarQuantidade(resumo?.total_quantity ?? 0)}
                      detalhe="Unidades no período"
                      icone="caixa"
                    />
                  </div>

                  {dados?.alerta && (
                    <section
                      className={`cartao-alerta ${dados.alerta.alert_triggered ? 'cartao-alerta--ativo' : ''}`}
                      aria-label="Alerta de queda de receita"
                    >
                      <span className="cartao-alerta__icone">
                        <Icone nome="alerta" />
                      </span>
                      <div className="cartao-alerta__texto">
                        <strong>
                          {dados.alerta.alert_triggered
                            ? 'Queda de receita identificada'
                            : dados.alerta.decline_percentage === null
                              ? 'Sem base para comparação'
                              : Number(dados.alerta.decline_percentage) > 0
                                ? 'Queda abaixo do limite de alerta'
                                : 'Receita sem queda no período'}
                        </strong>
                        <span>
                          {dados.alerta.decline_percentage === null
                            ? `Sem receita no período comparativo (${formatarData(dados.alerta.comparison_start_date, { year: 'numeric' })} a ${formatarData(dados.alerta.comparison_end_date, { year: 'numeric' })}).`
                            : Number(dados.alerta.decline_percentage) > 0
                              ? `Queda de ${formatarPercentual(String(-Number(dados.alerta.decline_percentage)))} em relação ao período anterior. Atual: ${formatarMoeda(dados.alerta.current_revenue)}; anterior: ${formatarMoeda(dados.alerta.previous_revenue)}.`
                              : `Receita igual ou maior que no período anterior. Atual: ${formatarMoeda(dados.alerta.current_revenue)}; anterior: ${formatarMoeda(dados.alerta.previous_revenue)}.`}
                        </span>
                      </div>
                      <span
                        className={`cartao-alerta__status ${dados.alerta.alert_triggered ? 'cartao-alerta__status--ativo' : Number(dados.alerta.decline_percentage ?? 0) > 0 ? 'cartao-alerta__status--monitorar' : ''}`}
                      >
                        {dados.alerta.alert_triggered
                          ? 'ATENÇÃO'
                          : dados.alerta.decline_percentage === null
                            ? 'SEM BASE'
                            : Number(dados.alerta.decline_percentage) > 0
                              ? 'ACOMPANHAR'
                              : 'SEM QUEDA'}
                      </span>
                    </section>
                  )}

                  <section className="cartao cartao-estoque" aria-labelledby="titulo-estoque">
                    <div className="cartao__cabecalho">
                      <div>
                        <h2 id="titulo-estoque">Alertas de estoque</h2>
                        <p>Produtos no limite mínimo ou sem unidades disponíveis</p>
                      </div>
                      {dados?.estoque.snapshot_available && (
                        <span className="etiqueta-contagem">
                          {formatarQuantidade(dados.estoque.total_alerts)} alertas
                        </span>
                      )}
                    </div>
                    {!dados?.estoque.snapshot_available ? (
                      <p className="estoque-vazio">
                        Nenhum snapshot de estoque foi importado. Envie o arquivo de estoque pela
                        rota PUT /api/v1/inventory na documentação da API.
                      </p>
                    ) : (
                      <>
                        <div className="estoque-resumo" aria-label="Resumo do estoque">
                          <span>
                            <strong>{formatarQuantidade(dados.estoque.products_monitored)}</strong>{' '}
                            produtos monitorados
                          </span>
                          <span>
                            <strong>{formatarQuantidade(dados.estoque.low_stock_products)}</strong>{' '}
                            com estoque baixo
                          </span>
                          <span>
                            <strong>
                              {formatarQuantidade(dados.estoque.out_of_stock_products)}
                            </strong>{' '}
                            esgotados
                          </span>
                        </div>
                        <TabelaEstoque itens={dados.estoque.items} />
                        {dados.estoque.snapshot_updated_at && (
                          <small className="estoque-atualizacao">
                            Saldo informado em{' '}
                            {new Intl.DateTimeFormat('pt-BR', {
                              dateStyle: 'short',
                              timeStyle: 'short',
                            }).format(new Date(dados.estoque.snapshot_updated_at))}
                          </small>
                        )}
                      </>
                    )}
                  </section>

                  <HistoricoEstoque chaveAtualizacao={numeroAtualizacao} />

                  {resumo && Number(resumo.revenue) === 0 && !erro && (
                    <div className="aviso aviso--neutro">
                      <span>
                        Não encontramos vendas nesse recorte. Ajuste o período ou importe os dados
                        de exemplo.
                      </span>
                      <a href={`${enderecoApi}/docs`} target="_blank" rel="noreferrer">
                        Abrir documentação da API ↗
                      </a>
                    </div>
                  )}

                  <div className="grade-analises">
                    <section className="cartao" aria-labelledby="titulo-evolucao">
                      <div className="cartao__cabecalho">
                        <div>
                          <h2 id="titulo-evolucao">Evolução da receita</h2>
                          <p>Vendas diárias no período selecionado</p>
                        </div>
                        <div className="legendas-grafico" aria-label="Legenda do gráfico">
                          <span className="legenda legenda--receita">
                            <i /> Receita
                          </span>
                          <span className="legenda legenda--pedidos">
                            <i /> Pedidos
                          </span>
                        </div>
                      </div>
                      <GraficoEvolucao
                        dados={dados?.indicadores.daily_evolution ?? []}
                        dataInicial={filtros.dataInicial}
                        dataFinal={filtros.dataFinal}
                      />
                    </section>
                    <section
                      className="cartao cartao-categorias"
                      aria-labelledby="titulo-categorias"
                    >
                      <div className="cartao__cabecalho">
                        <div>
                          <h2 id="titulo-categorias">Por categoria</h2>
                          <p>Participação por receita</p>
                        </div>
                        <span className="cartao__mais" aria-hidden="true">
                          •••
                        </span>
                      </div>
                      <ListaCategorias categorias={dados?.indicadores.by_category ?? []} />
                    </section>
                    <section className="cartao cartao-produtos" aria-labelledby="titulo-produtos">
                      <div className="cartao__cabecalho">
                        <div>
                          <h2 id="titulo-produtos">Produtos mais vendidos</h2>
                          <p>Maiores receitas no período selecionado</p>
                        </div>
                      </div>
                      <TabelaProdutos produtos={dados?.indicadores.by_product ?? []} />
                    </section>
                  </div>

                  <footer className="rodape-painel">
                    <span>DataFlow Analytics</span>
                    <span>Dados em {dados?.indicadores.time_zone ?? 'America/Sao_Paulo'}</span>
                    <span>Indicadores baseados em vendas importadas</span>
                  </footer>
                </section>
              )}

              {abaAtiva === 'produtos' && (
                <section
                  className="conteudo-aba"
                  id="painel-produtos"
                  role="tabpanel"
                  aria-labelledby="aba-produtos"
                  tabIndex={0}
                >
                  <div className="resumo-dimensao">
                    <article className="resumo-dimensao__cartao">
                      <span>Produtos no período</span>
                      <strong>
                        {formatarQuantidade(dados?.indicadores.by_product.length ?? 0)}
                      </strong>
                    </article>
                    <article className="resumo-dimensao__cartao">
                      <span>Receita total</span>
                      <strong>{formatarMoeda(resumo?.revenue ?? '0')}</strong>
                    </article>
                    <article className="resumo-dimensao__cartao">
                      <span>Unidades vendidas</span>
                      <strong>{formatarQuantidade(resumo?.total_quantity ?? 0)}</strong>
                    </article>
                  </div>
                  <section
                    className="cartao cartao-produtos"
                    aria-labelledby="titulo-lista-produtos"
                  >
                    <div className="cartao__cabecalho cabecalho-dimensao">
                      <div>
                        <h2 id="titulo-lista-produtos">Desempenho por produto</h2>
                        <p>Ordenado pela receita no período selecionado</p>
                      </div>
                      <label className="busca-produto">
                        <span>Buscar produto</span>
                        <input
                          type="search"
                          value={buscaProduto}
                          onChange={(evento) => setBuscaProduto(evento.target.value)}
                          placeholder="Nome ou código"
                          aria-label="Buscar produto por nome ou código"
                        />
                      </label>
                    </div>
                    <p className="resultado-busca" aria-live="polite">
                      {formatarQuantidade(produtosFiltrados.length)}{' '}
                      {produtosFiltrados.length === 1
                        ? 'produto encontrado'
                        : 'produtos encontrados'}
                    </p>
                    <TabelaProdutos
                      produtos={produtosFiltrados}
                      limite={produtosFiltrados.length}
                    />
                  </section>
                </section>
              )}

              {abaAtiva === 'categorias' && (
                <section
                  className="conteudo-aba conteudo-aba--categorias"
                  id="painel-categorias"
                  role="tabpanel"
                  aria-labelledby="aba-categorias"
                  tabIndex={0}
                >
                  <div className="resumo-dimensao">
                    <article className="resumo-dimensao__cartao">
                      <span>Categorias no período</span>
                      <strong>
                        {formatarQuantidade(dados?.indicadores.by_category.length ?? 0)}
                      </strong>
                    </article>
                    <article className="resumo-dimensao__cartao">
                      <span>Receita total</span>
                      <strong>{formatarMoeda(resumo?.revenue ?? '0')}</strong>
                    </article>
                    <article className="resumo-dimensao__cartao">
                      <span>Pedidos distintos</span>
                      <strong>{formatarQuantidade(resumo?.distinct_orders ?? 0)}</strong>
                    </article>
                  </div>
                  <section className="cartao" aria-labelledby="titulo-resumo-categorias">
                    <div className="cartao__cabecalho">
                      <div>
                        <h2 id="titulo-resumo-categorias">Participação por receita</h2>
                        <p>Receita e unidades vendidas por categoria</p>
                      </div>
                    </div>
                    <ListaCategorias categorias={dados?.indicadores.by_category ?? []} />
                    <TabelaCategorias categorias={dados?.indicadores.by_category ?? []} />
                  </section>
                </section>
              )}
            </>
          )}
        </section>
      </main>
    </div>
  )
}

function obterDataAtual(): string {
  const agora = new Date()
  return `${agora.getFullYear()}-${String(agora.getMonth() + 1).padStart(2, '0')}-${String(agora.getDate()).padStart(2, '0')}`
}
