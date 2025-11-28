import React, { useEffect, useState } from 'react'
import { useNavigate, useOutletContext, Link } from 'react-router-dom'
import { listColaboradores, deleteColaborador } from '../api/colaboradoresClient'
import { isSuperUser } from '../api/authClient'

export default function ColaboradoresListPage() {
  const [items, setItems] = useState([])
  const [q, setQ] = useState('')
  const navigate = useNavigate()
  const { user } = useOutletContext() || {}
  const isSuperAdmin = isSuperUser(user)

  useEffect(() => {
    ;(async () => {
      const list = await listColaboradores()
      const base = Array.isArray(list) ? list : []
      const filteredByUser = isSuperAdmin
        ? base
        : base.filter(x => String(x.login || '').toLowerCase() === String(user?.username || '').toLowerCase())
      setItems(filteredByUser)
    })()
  }, [isSuperAdmin, user?.username])

  const filtered = items.filter(x => {
    const s = `${x.matricula} ${(x.nome || '').toUpperCase()} ${x.cpf} ${x.telefone} ${x.email}`.toLowerCase()
    return s.includes(q.toLowerCase())
  })

  async function onDelete(matricula) {
    if (!window.confirm('Excluir colaborador?')) return
    await deleteColaborador(matricula)
    setItems(prev => prev.filter(x => x.matricula !== matricula))
  }

  return (
    <div className="page colaboradores-list">
      <div className="list-header">
        <h2>Colaboradores</h2>
        <div className="actions">
          <input
            className="search-input"
            placeholder="Pesquisar por matrícula, nome ou CPF"
            value={q}
            onChange={e => setQ(e.target.value)}
          />
          {isSuperAdmin && (
            <Link to="/colaboradores/novo" className="primary">Novo Cadastro</Link>
          )}
        </div>
      </div>
      <div className="table-wrapper">
        <table className="list-table">
          <thead>
            <tr>
              <th style={{width: '120px'}}>Matrícula</th>
              <th>Nome</th>
              <th style={{width: '140px'}}>CPF</th>
              <th style={{width: '140px'}}>Telefone</th>
              <th>E-mail</th>
              <th style={{width: '220px'}}>Ações</th>
            </tr>
          </thead>
          <tbody>
            {filtered.length === 0 && (
              <tr><td colSpan={6} className="empty" style={{color: 'var(--muted)'}}>Nenhum colaborador encontrado.</td></tr>
            )}
            {filtered.map(item => (
              <tr key={item.matricula}>
                <td>{item.matricula}</td>
                <td>{(item.nome || '').toUpperCase()}</td>
                <td>{item.cpf}</td>
                <td>{item.telefone}</td>
                <td>{item.email}</td>
                <td style={{ textAlign: 'center', className: 'actions' }}>
                  <button className="small" onClick={() => navigate(`/colaboradores/${item.matricula}`)}>Editar</button>
                  {isSuperAdmin && (
                    <button className="small" onClick={() => onDelete(item.matricula)}>Excluir</button>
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