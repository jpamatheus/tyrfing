import React, { useEffect, useState } from 'react'
import { useNavigate, useOutletContext, Link } from 'react-router-dom'
import { listTurmas, deleteTurma } from '../api/turmasClient'
import { isSuperUser } from '../api/authClient'

export default function TurmasListPage() {
  const [items, setItems] = useState([])
  const [q, setQ] = useState('')
  const navigate = useNavigate()
  const { user } = useOutletContext() || {}
  const isSuperAdmin = isSuperUser(user)

  useEffect(() => {
    ;(async () => {
      const list = await listTurmas()
      setItems(Array.isArray(list) ? list : [])
    })()
  }, [])

  const filtered = items.filter(x => {
    const s = `${x.id} ${(x.mestreNome || '').toUpperCase()} ${x.maxAlunos} ${x.alunos?.length || 0} ${x.inicio}-${x.termino}`.toLowerCase()
    return s.includes(q.toLowerCase())
  })

  async function onDelete(id) {
    if (!window.confirm('Excluir turma?')) return
    await deleteTurma(id)
    setItems(prev => prev.filter(x => x.id !== id))
  }

  return (
    <div className="page turmas-list">
      <div className="list-header">
        <h2>Turmas</h2>
        <div className="actions">
          <input
            className="search-input"
            placeholder="Pesquisar por ID, mestre ou horário"
            value={q}
            onChange={e => setQ(e.target.value)}
          />
          {isSuperAdmin && (
            <Link to="/turmas/novo" className="primary">Novo Cadastro</Link>
          )}
        </div>
      </div>
      <div className="table-wrapper">
        <table className="list-table" style={{ width: '100%', tableLayout: 'auto' }}>
          {/* colgroup removido para liberar a largura e distribuição automática */}
          <thead>
            <tr>
              <th style={{ textAlign: 'center' }}>ID da Turma</th>
              <th style={{ textAlign: 'center' }}>Mestre</th>
              <th style={{ textAlign: 'center' }}>Qtd. Alunos</th>
              <th style={{ textAlign: 'center' }}>Máx. Alunos</th>
              <th style={{ textAlign: 'center' }}>Horário (Início - Fim)</th>
              <th style={{ textAlign: 'center' }}>Ações</th>
            </tr>
          </thead>
          <tbody>
            {filtered.length === 0 && (
              <tr>
                <td colSpan={6} className="empty" style={{ color: 'var(--muted)' }}>
                  Nenhuma turma encontrada.
                </td>
              </tr>
            )}
            {filtered.map(item => (
              <tr key={item.id}>
                <td style={{ textAlign: 'center' }}>{item.id}</td>
                <td style={{ textAlign: 'center' }}>{(item.mestreNome || '').toUpperCase()}</td>
                <td style={{ textAlign: 'center' }}>{item.alunos?.length || 0}</td>
                <td style={{ textAlign: 'center' }}>{item.maxAlunos || 0}</td>
                <td style={{ textAlign: 'center', whiteSpace: 'nowrap' }}>
                  {item.inicio} - {item.termino}
                </td>
                <td style={{ textAlign: 'center', className: 'actions' }}>
                  <button className="small" onClick={() => navigate(`/turmas/${item.id}`)}>Editar</button>
                  {isSuperAdmin && (
                    <button className="small" onClick={() => onDelete(item.id)}>Excluir</button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}