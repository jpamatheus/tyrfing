import React, { useEffect, useMemo, useState } from 'react'
import { Link, useNavigate, useOutletContext } from 'react-router-dom'
import { listProcessos } from '../api/processosClient'

function podeEditar(user, proc) {
  // Edita se última tramitação destino == setor do usuário; Arquivo só Edax
  const destinoUlt = (proc.tramitacoes || []).length ? proc.tramitacoes[proc.tramitacoes.length - 1].destino : ''
  const setorUser = user?.setor || ''
  const isArquivo = String(destinoUlt).trim().toLowerCase() === 'arquivo'
  if (isArquivo) return String(setorUser).trim().toLowerCase() === 'edax'
  return String(destinoUlt).trim().toLowerCase() === String(setorUser).trim().toLowerCase()
}

export default function ProcessosListPage() {
  const [items, setItems] = useState([])
  const [q, setQ] = useState('')
  const navigate = useNavigate()
  const { user } = useOutletContext() || {}

  useEffect(() => {
    ;(async () => {
      const list = await listProcessos()
      setItems(Array.isArray(list) ? list : [])
    })()
  }, [])

  const filtered = useMemo(() => {
    const qq = q.toLowerCase()
    const baseList = Array.isArray(items) ? items : []
    return baseList.filter(p => {
      const base = `${p.numero} ${(p.autores || []).join(', ')} ${(p.reus || []).join(', ')} ${p.assunto} ${p.classe} ${p.setorJulgador}`
      return base.toLowerCase().includes(qq)
    })
  }, [items, q])

  return (
    <div className="page processos-list">
      <div
        className="list-header"
        style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '12px' }}
      >
        <h2>Processos</h2>
        <div className="actions" style={{ display: 'flex', gap: '8px', alignItems: 'center' }}>
          <input
            className="search-input"
            placeholder="Pesquisar por número, partes, assunto..."
            value={q}
            onChange={e => setQ(e.target.value)}
            style={{ width: '280px' }}
          />
          <Link className="primary" to="/processos/novo">Novo Cadastro</Link>
        </div>
      </div>
      <div className="table-wrapper">
        <table className="list-table">
          <thead>
            <tr>
              <th style={{ width: '200px' }}>Número do Processo</th>
              <th style={{ width: '300px' }}>Autores</th>
              <th style={{ width: '300px' }}>Réus</th>
              <th style={{ width: '200px' }}>Assunto</th>
              <th style={{ width: '140px' }}>Classe</th>
              <th style={{ width: '50px' }}>Prioridade</th>
              <th style={{ width: '130px' }}>Setor</th>
              <th style={{ width: '50px' }}>Transito</th>
              <th style={{ width: '160px' }}>Tramitação</th>
              <th style={{ width: '80px' }}>Ações</th>
            </tr>
          </thead>
          <tbody>
            {(filtered || []).length === 0 ? (
              <tr>
                <td colSpan={10} className="empty" style={{ color: 'var(--muted)' }}>
                  Nenhum processo
                </td>
              </tr>
            ) : filtered.map(p => {
              const transito = !!p.transitoEmJulgado
              const pode = podeEditar(user, p)
              const lastRec = (p.tramitacoes || []).slice().reverse().find(t => !!t.dataHoraRecebimento)?.dataHoraRecebimento || '-'
              return (
                <tr key={p.id}>
                  <td style={{ textAlign: 'center' }}>{p.numero}</td>
                  <td style={{ textAlign: 'center' }}>{(p.autores || []).join(', ')}</td>
                  <td style={{ textAlign: 'center' }}>{(p.reus || []).join(', ')}</td>
                  <td style={{ textAlign: 'center' }}>{p.assunto || '-'}</td>
                  <td style={{ textAlign: 'center' }}>{p.classe || '-'}</td>
                  <td style={{ textAlign: 'center' }}>{p.prioridade ? 'Sim' : 'Não'}</td>
                  <td style={{ textAlign: 'center' }}>{p.setorJulgador || '-'}</td>
                  <td style={{ textAlign: 'center' }}>{transito ? 'Sim' : 'Não'}</td>
                  <td style={{ textAlign: 'center' }}>{lastRec}</td>
                  <td className="actions">
                    <button
                      className="small"
                      onClick={() => navigate(`/processos/${encodeURIComponent(p.id)}`)}
                    >
                      {pode ? 'Visualizar' : 'Visualizar'}
                    </button>
                  </td>
                </tr>
              )
            })}
          </tbody>
        </table>
      </div>
    </div>
  )
}