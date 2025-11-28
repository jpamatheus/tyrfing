import React, { useEffect, useState, useMemo } from 'react'
import { useNavigate, useParams, useOutletContext, Link } from 'react-router-dom'
import { criarAluno, atualizarAluno, listarAlunos, gerarProximaMatricula, obterAluno } from '../api/alunosClient'
import { isSuperUser } from '../api/authClient'
import { listContratosByMatricula, deleteContrato } from '../api/contratosClient'

export default function AlunoForm() {
  const navigate = useNavigate()
  const { user } = useOutletContext() || {}
  const isSuperAdmin = isSuperUser(user)
  const { matricula: matriculaParam } = useParams()
  const isNew = !matriculaParam
  const matricula = matriculaParam

  const [activeTab, setActiveTab] = useState('dados')
  const [saving, setSaving] = useState(false)
  const [erro, setErro] = useState('')

  const [form, setForm] = useState({
    matricula: '',
    nome: '',
    cpf: '',
    rg: '',
    orgaoExpedidor: '',
    nacionalidade: '',
    nascimento: '',
    idade: '',
    sexo: '',
    estadoCivil: '',
    titulo: '',
    aura: '',
    telefone: '',
    email: '',
    cep: '',
    logradouro: '',
    numero: '',
    complemento: '',
    bairro: '',
    cidade: '',
    uf: ''
  })

  // Lista de contratos pelo novo store central (fora do JSX)
  const [contratos, setContratos] = useState([])

  useEffect(() => {
    async function init() {
      setErro('')
      if (isNew) {
        const data = await listarAlunos()
        const lista = Array.isArray(data) ? data : []
        const next = gerarProximaMatricula(lista)
        setForm(prev => ({ ...prev, matricula: next }))
      } else {
        const a = await obterAluno(matricula)
        if (!a) {
          setErro('Aluno não encontrado')
          return
        }
        setForm(a)
      }
    }
    init()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [isNew, matricula])

  function update(field, value) {
    setForm(prev => ({ ...prev, [field]: value }))
  }

  function maskDigits(value, maxDigits) {
    return (value || '').replace(/\D/g, '').slice(0, maxDigits)
  }

  function maskCpf(value) {
    const d = maskDigits(value, 11)
    const p1 = d.slice(0, 3)
    const p2 = d.slice(3, 6)
    const p3 = d.slice(6, 9)
    const p4 = d.slice(9, 11)
    let out = ''
    if (p1) out = p1
    if (p2) out += '.' + p2
    if (p3) out += '.' + p3
    if (p4) out += '-' + p4
    return out
  }

  function maskTelefone(value) {
    const d = maskDigits(value, 11)
    const p1 = d.slice(0, 2)
    const p2 = d.slice(2, 7)
    const p3 = d.slice(7, 11)
    let out = ''
    if (p1) out = '(' + p1 + ')'
    if (p2) out += ' ' + p2
    if (p3) out += '-' + p3
    return out
  }

  function maskCep(value) {
    const d = maskDigits(value, 8)
    const p1 = d.slice(0, 2)
    const p2 = d.slice(2, 5)
    const p3 = d.slice(5, 8)
    let out = ''
    if (p1) out = p1
    if (p2) out += '.' + p2
    if (p3) out += '-' + p3
    return out
  }

  function maskDate(value) {
    const d = maskDigits(value, 8)
    const p1 = d.slice(0, 2)
    const p2 = d.slice(2, 4)
    const p3 = d.slice(4, 8)
    let out = ''
    if (p1) out = p1
    if (p2) out += '/' + p2
    if (p3) out += '/' + p3
    return out
  }

  function calcAgeFromDateStr(str) {
    const parts = (str || '').split('/')
    if (parts.length !== 3) return ''
    const [dd, mm, yyyy] = parts.map(s => parseInt(s, 10))
    if (!dd || !mm || !yyyy) return ''
    const birth = new Date(yyyy, mm - 1, dd)
    if (isNaN(birth.getTime())) return ''
    const today = new Date()
    let age = today.getFullYear() - birth.getFullYear()
    const m = today.getMonth() - birth.getMonth()
    if (m < 0 || (m === 0 && today.getDate() < birth.getDate())) age--
    return age.toString()
  }

  async function buscarCep() {
    setErro('')
    try {
      const digits = (form.cep || '').replace(/\D/g, '')
      if (digits.length !== 8) { setErro('CEP inválido'); return }
      const resp = await fetch(`https://viacep.com.br/ws/${digits}/json/`)
      const json = await resp.json()
      if (json.erro) { setErro('CEP não encontrado'); return }
      update('logradouro', json.logradouro || '')
      update('bairro', json.bairro || '')
      update('cidade', json.localidade || '')
      update('uf', json.uf || '')
    } catch {
      setErro('Falha ao consultar CEP')
    }
  }

  const estadoCivilOptions = useMemo(() => {
    if (form.sexo === 'Masculino') {
      return ['solteiro', 'casado', 'separado', 'divorciado', 'viúvo', 'união estável']
    }
    if (form.sexo === 'Feminino') {
      return ['solteira', 'casada', 'separada', 'divorciada', 'viúva', 'união estável']
    }
    return []
  }, [form.sexo])

  async function handleSalvar(e) {
    if (e && typeof e.preventDefault === 'function') e.preventDefault()
    setErro('')
    setSaving(true)
    try {
      const payload = {
        ...form,
        nome: (form.nome || '').toUpperCase(),
        idade: calcAgeFromDateStr(form.nascimento)
      }
      if (isNew) {
        if (!payload.matricula || !payload.nome || !payload.cpf) {
          setErro('Preencha matrícula, nome e CPF')
          setSaving(false)
          return
        }
        await criarAluno(payload)
      } else {
        await atualizarAluno(payload)
      }
      navigate('/alunos')
    } catch {
      setErro(isNew ? 'Erro ao salvar cadastro' : 'Erro ao salvar alterações')
    } finally {
      setSaving(false)
    }
  }

  // Busca automática de CEP quando completar 8 dígitos
  useEffect(() => {
    const digits = (form.cep || '').replace(/\D/g, '')
    if (digits.length !== 8) return
    const t = setTimeout(() => {
      buscarCep()
    }, 300)
    return () => clearTimeout(t)
  }, [form.cep])

  // Carrega contratos sempre que a matrícula estiver disponível
  useEffect(() => {
    ;(async () => {
      const m = String(form.matricula || '')
      if (!m) { setContratos([]); return }
      try {
        const list = await listContratosByMatricula(m)
        setContratos(Array.isArray(list) ? list : [])
      } catch {
        setContratos([])
      }
    })()
  }, [form.matricula])

  async function handleExcluirContrato(id) {
    try {
      await deleteContrato(id)
      const list = await listContratosByMatricula(form.matricula)
      setContratos(Array.isArray(list) ? list : [])
    } catch (e) {
      console.error(e)
      alert('Erro ao excluir contrato.')
    }
  }

  return (
    <div className="page aluno-form">
      <div className="form-header">
        <h2>{isNew ? 'Novo Aluno' : 'Editar Aluno'}</h2>
        <div className="tabs">
          <button className={activeTab === 'dados' ? 'active' : ''} onClick={() => setActiveTab('dados')}>Dados Pessoais</button>
          <button className={activeTab === 'contratual' ? 'active' : ''} onClick={() => setActiveTab('contratual')}>Contratual</button>
          {/* Removida a aba Boletim */}
        </div>
      </div>
      <div className="form-actions" style={{ gridColumn: 'span 3', display: 'flex', gap: 8, justifyContent: 'flex-end' }}>
        <button type="button" onClick={() => navigate('/alunos')}>Cancelar</button>
        <button type="button" disabled={saving} onClick={handleSalvar}>{isNew ? 'Salvar' : 'Atualizar'}</button>
      </div>

      {erro && <div className="error">{erro}</div>}

      {activeTab === 'dados' && (
        <form onSubmit={handleSalvar} className="form-grid-3">
          {/* 1. Matrícula e Nome */}
          <div className="field">
            <label>Matrícula</label>
            <input value={form.matricula} readOnly />
          </div>
          <div className="field">{/* vazio */}</div>
          <div className="field" style={{ gridColumn: 'span 2' }}>
            <label>Nome</label>
            <input value={form.nome} onChange={e => update('nome', e.target.value.toUpperCase())} />
          </div>

          {/* 2. CPF, RG, Orgão expedidor */}
          <div className="field">
            <label>CPF</label>
            <input value={form.cpf} onChange={e => update('cpf', maskCpf(e.target.value))} placeholder="000.000.000-00" />
          </div>
          <div className="field">
            <label>RG</label>
            <input value={form.rg} onChange={e => update('rg', e.target.value)} />
          </div>
          <div className="field">
            <label>Orgão Expedidor</label>
            <input value={form.orgaoExpedidor} onChange={e => update('orgaoExpedidor', e.target.value)} />
          </div>
          <div className="field">{/* vazio */}</div>
          
          {/* 3. Nacionalidade, Nascimento, Idade */}
          <div className="field">
            <label>Nacionalidade</label>
            <input value={form.nacionalidade} onChange={e => update('nacionalidade', e.target.value)} />
          </div>
          <div className="field">
            <label>Sexo</label>
            <select value={form.sexo} onChange={e => update('sexo', e.target.value)}>
              <option value=""></option>
              <option value="Masculino">Masculino</option>
              <option value="Feminino">Feminino</option>
            </select>
          </div>
          <div className="field">
            <label>Estado Civil</label>
            <select value={form.estadoCivil} onChange={e => update('estadoCivil', e.target.value)}>
              <option value=""></option>
              {estadoCivilOptions.map(opt => <option key={opt} value={opt}>{opt}</option>)}
            </select>
          </div>
          <div className="field">
            <label>Nascimento</label>
            <input value={form.nascimento} onChange={e => update('nascimento', maskDate(e.target.value))} placeholder="dd/mm/aaaa" />
          </div>
          <div className="field">
            <label>Idade</label>
            <input value={calcAgeFromDateStr(form.nascimento)} readOnly />
          </div>
          <div className="field">{/* vazio */}</div>
          
          {/* 4. Sexo, Estado civil, Título */}
          <div className="field">
            <label>Título</label>
            <input value={form.titulo} onChange={e => update('titulo', e.target.value)} />
          </div>

          {/* 5. Aura, Telefone, Email */}
          <div className="field">
            <label>Aura</label>
            <input value={form.aura} onChange={e => update('aura', e.target.value)} />
          </div>
          <div className="field">{/* vazio */}</div>
          <div className="field">
            <label>Telefone</label>
            <input value={form.telefone} onChange={e => update('telefone', maskTelefone(e.target.value))} placeholder="(00) 00000-0000" />
          </div>
          <div className="field">
            <label>E-mail</label>
            <input value={form.email} onChange={e => update('email', e.target.value)} />
          </div>
          <div className="field">{/* vazio */}</div>
          
          {/* 6. Endereço */}
          <div className="field">
            <label>CEP</label>
            <input
              value={form.cep}
              onChange={e => update('cep', maskCep(e.target.value))}
              placeholder="00.000-000"
            />
          </div>

          <div className="field" style={{ gridColumn: 'span 2' }}>
            <label>Logradouro</label>
            <input value={form.logradouro} onChange={e => update('logradouro', e.target.value)} />
          </div>
          <div className="field">
            <label>Número</label>
            <input value={form.numero} onChange={e => update('numero', e.target.value)} />
          </div>
          <div className="field">
            <label>Complemento</label>
            <input value={form.complemento} onChange={e => update('complemento', e.target.value)} />
          </div>
          <div className="field">
            <label>Bairro</label>
            <input value={form.bairro} onChange={e => update('bairro', e.target.value)} />
          </div>
          <div className="field">
            <label>Cidade</label>
            <input value={form.cidade} onChange={e => update('cidade', e.target.value)} />
          </div>
          <div className="field">
            <label>UF</label>
            <input value={form.uf} onChange={e => update('uf', e.target.value)} />
          </div>
        </form>
      )}

      {activeTab === 'contratual' && (
        <div className="card">
          <div className="list-header">
            <h3>Contratos do Aluno</h3>
            <div className="actions">
              <Link
                to={`/alunos/${encodeURIComponent(form.matricula)}/contratos/novo`}
                className="primary"
              >
                Novo Contrato
              </Link>
            </div>
          </div>
          <div className="table-wrapper">
            <table className="list-table">
              <thead>
                <tr>
                  <th style={{ textAlign: 'center' }}>Tipo</th>
                  <th style={{ textAlign: 'center' }}>Turma</th>
                  <th style={{ textAlign: 'center' }}>Mensalidade</th>
                  <th style={{ textAlign: 'center' }}>1º Vencimento</th>
                  <th style={{ width: '220px', textAlign: 'center' }}>Ações</th>
                </tr>
              </thead>
              <tbody>
                {(contratos || []).length === 0 ? (
                  <tr><td colSpan={5} className="empty">Nenhum contrato.</td></tr>
                ) : (
                  (contratos || []).map(c => (
                    <tr key={c.id}>
                      <td style={{ textAlign: 'center' }}>{c.tipo}</td>
                      <td style={{ textAlign: 'center' }}>{c.turmaId}</td>
                      <td style={{ textAlign: 'center' }}>{c.valorFinal || c.mensalidade}</td>
                      <td style={{ textAlign: 'center' }}>{c.primeiroVencimento}</td>
                      <td className="actions">
                        <button
                          className="small"
                          onClick={() =>
                            navigate(`/alunos/${encodeURIComponent(form.matricula)}/contratos/${encodeURIComponent(c.id)}`)
                          }
                        >
                          Editar
                        </button>
                        {isSuperAdmin && (
                          <button
                            className="small"
                            onClick={() => handleExcluirContrato(c.id)}
                          >
                            Excluir
                          </button>
                        )}
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  )
}