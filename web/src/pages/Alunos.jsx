import React, { useEffect, useMemo, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { listarAlunos } from '../api/alunosClient'

export default function AlunosPage() {
  const [alunos, setAlunos] = useState([])
  const [search, setSearch] = useState('')
  const [loading, setLoading] = useState(true)
  const navigate = useNavigate()

  useEffect(() => {
    async function load() {
      try {
        const data = await listarAlunos()
        setAlunos(Array.isArray(data) ? data : [])
      } finally {
        setLoading(false)
      }
    }
    load()
  }, [])

  const normalizedSearch = useMemo(() => search.trim().toUpperCase(), [search])

  function stripNonDigits(v) {
    return (v || '').replace(/\D/g, '')
  }

  const filtered = useMemo(() => {
    if (!normalizedSearch) return alunos
    return alunos.filter(a => {
      const matricula = (a.matricula || '').toUpperCase()
      const nome = (a.nome || '').toUpperCase()
      const cpf = stripNonDigits(a.cpf || '')
      const queryDigits = stripNonDigits(normalizedSearch)
      return (
        matricula.includes(normalizedSearch) ||
        nome.includes(normalizedSearch) ||
        (!!queryDigits && cpf.includes(queryDigits))
      )
    })
  }, [alunos, normalizedSearch])

  return (
    <div className="page alunos-list">
      <div className="list-header">
        <h2>Alunos</h2>
        <div className="actions">
          <input
            className="search-input"
            placeholder="Pesquisar por matrícula, nome ou CPF"
            value={search}
            onChange={e => setSearch(e.target.value)}
          />
          <Link to="/alunos/novo" className="primary">Novo Cadastro</Link>
        </div>
      </div>

      <div className="table-wrapper">
        <table className="list-table">
          <thead>
            <tr>
              <th>Matrícula</th>
              <th>Nome</th>
              <th>CPF</th>
              <th>Telefone</th>
              <th>E-mail</th>
              <th>Ações</th>
            </tr>
          </thead>
          <tbody>
            {filtered.length === 0 ? (
              <tr>
                <td colSpan="6" className="empty">Nenhum aluno encontrado.</td>
              </tr>
            ) : (
              filtered.map(a => (
                <tr key={a.matricula}>
                  <td>{a.matricula}</td>
                  <td>{(a.nome || '').toUpperCase()}</td>
                  <td>{a.cpf}</td>
                  <td>{a.telefone}</td>
                  <td>{a.email}</td>
                  <td style={{ textAlign: 'center', className: 'actions' }}>
                    <button
                      className="small"
                      onClick={() =>
                        navigate(`/alunos/${encodeURIComponent(a.matricula)}`)
                      }
                    >
                      Editar
                    </button>
                  </td>
                </tr>
              ))
            )}
          </tbody>
          </table>
      </div>
    </div>
  )
}