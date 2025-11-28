import React, { useEffect, useMemo, useState } from 'react'
import { useNavigate, useOutletContext, Link } from 'react-router-dom'
import { listReunioes } from '../api/reunioesClient'

export default function ReunioesListPage() {
  const [items, setItems] = useState([])
  const [q, setQ] = useState('')
  const navigate = useNavigate()
  const { user } = useOutletContext() || {}
  const isNivel3 = user?.role === 'nivel3'

  useEffect(() => {
    ;(async () => {
      const list = await listReunioes()
      setItems(Array.isArray(list) ? list : [])
    })()
  }, [])

  const filtered = useMemo(() => {
    const qq = q.toLowerCase()
    return (items || []).filter(x => {
      const base = `${x.protocolo} ${x.tipo} ${x.dataReuniao} ${(x.assunto || [x.assunto1, x.assunto2, x.assunto3].filter(Boolean).join(' | '))}`.toLowerCase()
      return base.includes(qq)
    })
  }, [items, q])

  return (
    <div className="page reunioes-list">
      <div className="list-header">
        <h2>Reuniões</h2>
        <div className="actions">
          <input
            className="search-input"
            placeholder="Pesquisar por protocolo, tipo, data ou assunto"
            value={q}
            onChange={e => setQ(e.target.value)}
          />
          {!isNivel3 && (
            <Link to="/reunioes/novo" className="primary">Novo Cadastro</Link>
          )}
        </div>
      </div>

      <div className="table-wrapper">
        <table className="list-table">
          <thead>
            <tr>
              <th style={{ width: '120px' }}>Protocolo</th>
              <th style={{ width: '160px' }}>Tipo</th>
              <th style={{ width: '140px' }}>Data</th>
              <th>Assunto</th>
              <th style={{ width: '160px' }}>Ações</th>
            </tr>
          </thead>
          <tbody>
            {filtered.length === 0 ? (
              <tr>
                <td colSpan="5" className="empty" style={{ color: 'var(--muted)' }}>
                  Nenhuma reunião encontrada.
                </td>
              </tr>
            ) : filtered.map(r => (
              <tr key={r.id}>
                <td>{r.protocolo}</td>
                <td>{r.tipo}</td>
                <td>{new Date((r.dataReuniao || '') + 'T00:00:00').toLocaleDateString('pt-BR')}</td>
                <td>{r.assunto || [r.assunto1, r.assunto2, r.assunto3].filter(Boolean).join(' | ')}</td>
                <td style={{ textAlign: 'center', className: "actions"}}>
                  <button
                    className="small"
                    onClick={() => navigate(`/reunioes/${encodeURIComponent(r.id)}`)}
                  >
                    {isNivel3 ? 'Visualizar' : 'Editar'}
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}