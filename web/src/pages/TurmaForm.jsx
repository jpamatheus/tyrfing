import React, { useEffect, useMemo, useState } from 'react'
import { useNavigate, useOutletContext, useParams } from 'react-router-dom'
import { listTurmas, getTurma, saveTurma } from '../api/turmasClient'
import { listColaboradores } from '../api/colaboradoresClient'
import { listarAlunos } from '../api/alunosClient'

const SIGLAS = {
  'Azul': 'AZ',
  'Verde': 'VD',
  'Amarelo': 'AM',
  'Vermelho': 'VM',
  'Violeta': 'VL',
  'Cinza': 'CZ',
  'Preto': 'PT',
  'Branco': 'BR',
}

function maskTime(v) {
  const s = (v || '').replace(/[^\d]/g, '').slice(0, 4)
  const hh = s.slice(0, 2)
  const mm = s.slice(2, 4)
  return [hh, mm].filter(Boolean).join(':')
}

function addTime(hhmmStart, hhmmDur) {
  const [sh, sm] = (hhmmStart || '00:00').split(':').map(n => parseInt(n || 0, 10))
  const [dh, dm] = (hhmmDur || '00:00').split(':').map(n => parseInt(n || 0, 10))
  let total = sh * 60 + sm + dh * 60 + dm
  total = ((total % (24 * 60)) + (24 * 60)) % (24 * 60)
  const h = String(Math.floor(total / 60)).padStart(2, '0')
  const m = String(total % 60).padStart(2, '0')
  return `${h}:${m}`
}

// Mascara de data BR (dd/mm/aaaa)
function maskDateBR(v) {
  const s = (v || '').replace(/\D/g, '').slice(0, 8)
  const d = s.slice(0, 2)
  const m = s.slice(2, 4)
  const a = s.slice(4, 8)
  return [d, m, a].filter(Boolean).join('/')
}
// Parse e Format BR (dd/mm/aaaa)
function parseDateBR(s) {
  const [d, m, a] = String(s || '').split('/').map(Number)
  if (!d || !m || !a) return null
  const dt = new Date(a, m - 1, d)
  return Number.isFinite(dt.getTime()) ? dt : null
}
function formatDateBR(date) {
  const dd = String(date.getDate()).padStart(2, '0')
  const mm = String(date.getMonth() + 1).padStart(2, '0')
  const yyyy = date.getFullYear()
  return `${dd}/${mm}/${yyyy}`
}

export default function TurmaFormPage({ isNew }) {
  const navigate = useNavigate()
  const { id } = useParams()
  const { user } = useOutletContext() || {}

  const [form, setForm] = useState({
    id: '',
    contrato: '',
    mestreMatricula: '',
    mestreNome: '',
    maxAlunos: 0,
    tempoAula: '00:00',
    inicio: '00:00',
    termino: '00:00',
    // Datas da turma (dd/mm/aaaa)
    dataInicio: '',
    dataTermino: '',
    alunos: [],
  })
  const [alunosComputed, setAlunosComputed] = useState([])
  const [mestres, setMestres] = useState([])
  const [turmas, setTurmas] = useState([])
  const [todosAlunos, setTodosAlunos] = useState([]) // lista completa para mapear matrículas -> dados

  useEffect(() => {
    ;(async () => {
      const colabs = await listColaboradores()
      const ativos = (Array.isArray(colabs) ? colabs : []).filter(x => String(x.status || 'Ativo').toLowerCase() === 'ativo')
      setMestres(ativos.map(x => ({
        matricula: x.matricula,
        nome: x.nome,
      })))
    })()
  }, [])

  useEffect(() => {
    ;(async () => {
      const all = await listTurmas()
      setTurmas(Array.isArray(all) ? all : [])
    })()
  }, [])

  // Carrega todos os alunos
  useEffect(() => {
    ;(async () => {
      const list = await listarAlunos()
      setTodosAlunos(Array.isArray(list) ? list : [])
    })()
  }, [])

  useEffect(() => {
    ;(async () => {
      if (!isNew && id) {
        const existing = await getTurma(id)
        if (existing) {
          setForm({
            id: existing.id || '',
            contrato: existing.contrato || '',
            mestreMatricula: existing.mestreMatricula || '',
            mestreNome: existing.mestreNome || '',
            maxAlunos: existing.maxAlunos || 0,
            tempoAula: existing.tempoAula || '00:00',
            inicio: existing.inicio || '00:00',
            termino: existing.termino || '00:00',
            // Datas da turma
            dataInicio: existing.dataInicio || '',
            dataTermino: existing.dataTermino || '',
            alunos: Array.isArray(existing.alunos) ? existing.alunos : [],
          })
          setAlunosComputed(Array.isArray(existing.alunos) ? existing.alunos : [])
        }
      }
    })()
  }, [isNew, id])

  // Mapeia matrículas para objetos de alunos
  useEffect(() => {
    const detalhes = (form.alunos || []).map(a => {
      const matricula = typeof a === 'string' ? a : a?.matricula
      return todosAlunos.find(x => x.matricula === matricula)
    }).filter(Boolean)
    setAlunosComputed(detalhes)
  }, [form.alunos, todosAlunos])

  const anoAtual = useMemo(() => new Date().getFullYear(), [])
  const nextId = useMemo(() => {
    const sigla = SIGLAS[form.contrato] || ''
    if (!sigla) return ''
    const sameYearSigla = turmas.filter(t => (t.id || '').startsWith(`${sigla}${anoAtual}`))
    const seq = String(sameYearSigla.length + 1).padStart(3, '0')
    return `${sigla}${anoAtual}-${seq}`
  }, [form.contrato, turmas, anoAtual])

  useEffect(() => {
    if (isNew) {
      setForm(prev => ({
        ...prev,
        id: prev.id || nextId
      }))
    }
  }, [isNew, nextId])

  useEffect(() => {
    const end = addTime(form.inicio, form.tempoAula)
    setForm(prev => ({ ...prev, termino: end }))
  }, [form.inicio, form.tempoAula])

  // Calcula término: 12 meses após dataInicio, menos 1 dia
  useEffect(() => {
    const start = parseDateBR(form.dataInicio)
    if (!start) {
      setForm(prev => ({ ...prev, dataTermino: '' }))
      return
    }
    const endDate = new Date(start.getFullYear(), start.getMonth() + 12, start.getDate())
    endDate.setDate(endDate.getDate() - 1)
    const terminoStr = formatDateBR(endDate)
    setForm(prev => ({ ...prev, dataTermino: terminoStr }))
  }, [form.dataInicio])

  function update(field, value) {
    setForm(prev => ({ ...prev, [field]: value }))
  }

  function onMestreChange(value) {
    const [matricula, nome] = String(value).split('|')
    setForm(prev => ({ ...prev, mestreMatricula: matricula || '', mestreNome: nome || '' }))
  }

  async function salvar() {
    // Persiste somente matrículas
    const alunosMatriculas = (Array.isArray(form.alunos) && typeof form.alunos[0] === 'string')
      ? form.alunos
      : alunosComputed.map(a => a.matricula)

    const payload = {
      ...form,
      id: form.id || nextId,
      contrato: form.contrato,
      alunos: alunosMatriculas,
    }
    await saveTurma(payload)
    navigate('/turmas')
  }

  // Helper para abrir a janela do PDF
  function openHtml(html) {
    const w = window.open('', '_blank')
    if (!w) return
    w.document.write(html)
    w.document.close()
    try { w.focus() } catch {}
  }

  // CSS ABNT idêntico ao usado em Extrato dos Alunos
  function commonCssAbnt(bgUrl, { landscape = false } = {}) {
    return `
      @page { size: A4 ${landscape ? 'landscape' : 'portrait'}; margin: 0; }
  
      html, body {
        margin: 0;
        font-family: Arial, sans-serif;
        -webkit-print-color-adjust: exact;
        print-color-adjust: exact;
      }
  
      .bg {
        position: fixed;
        inset: 0;
        z-index: -1;
        background: url('${bgUrl}') no-repeat center center;
        background-size: cover;
      }
  
      .sheet {
        position: relative;
        z-index: 0;
        box-sizing: border-box;
        padding: 4.25cm 3cm 2.25cm 3cm; /* topo, direita, baixo, esquerda */
        -webkit-box-decoration-break: clone;
        box-decoration-break: clone;
      }
  
      .title { font-size: 18px; font-weight: 700; text-align: center; margin-bottom: 4mm; }
      .row { display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 4mm; margin-bottom: 2mm; }
      .col-span-2 { grid-column: 2 / span 2; }
      .col-span-3 { grid-column: 1 / span 3; }
      .label { font-weight: 700; margin-right: 2mm; }
      .content { font-size: 14px; text-align: justify; line-height: 1.5; }
  
      table { width: 100%; border-collapse: collapse; font-size: 12px; page-break-inside: auto; }
      thead { display: table-header-group; }
      tfoot { display: table-footer-group; }
      th, td { border: 1px solid #444; padding: 3px 6px; }
      th { background: #f0f0f0; }
      tr { page-break-inside: avoid; page-break-after: auto; }
  
      .footer { margin-top: 8mm; font-size: 14px; text-align: center; page-break-inside: avoid; }
      .signs { display: grid; grid-template-columns: 1fr 1fr; gap: 10mm; margin-top: 18mm; page-break-inside: avoid; }
      .sign { border-top: 1px solid #000; padding-top: 2mm; text-align: center; font-size: 12px; font-weight: 700 }
  
      .right { text-align: right; }
      p { orphans: 3; widows: 3; }
    `
  }

  function gerarFrequencia() {
    const bg = '/assets/images/Extrato.jpg'
    const turmaId = form.id || ''
    const mestreNome = form.mestreNome || ''
    const mestreMatricula = form.mestreMatricula || ''
    const inicio = form.inicio || '00:00'
    const termino = form.termino || '00:00'
  
    const alunosList = (alunosComputed || []).map(a => ({
      nome: (a?.nome || '').toUpperCase(),
      matricula: a?.matricula || '',
    }))
  
    const meses = Array.from({ length: 12 }).map((_, i) => i + 1)
    const squares = Array.from({ length: 4 }).map(() => '<span class="square"></span>').join('')
  
    const alunosBlocks = alunosList.length
      ? alunosList.map(a => {
          const mesesRow = meses.map(m => `
            <div class="month">
              <div class="month-label">Mês ${m}</div>
              <div class="month-squares">${squares}</div>
            </div>
          `).join('')
          return `
            <div class="aluno-block">
              <div class="aluno-header">
                <div class="aluno-nome"><span class="label">Nome do Aluno:</span> ${a.nome}</div>
                <div class="aluno-matricula"><span class="label">Matrícula:</span> ${a.matricula}</div>
              </div>
              <div class="months-row">
                ${mesesRow}
              </div>
            </div>
          `
        }).join('')
      : `<div class="empty">Nenhum aluno cadastrado nesta turma.</div>`
  
    const html = `
<!doctype html><html><head><meta charset="utf-8" />
<title>Frequência — ${turmaId}</title>
<style>
  ${commonCssAbnt(bg, { landscape: true })}

  /* Cabeçalho em form-grid-3 */
  .form-grid-3 {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 12px;
    align-items: start;
    margin-bottom: 10mm;
  }
  .field { display: flex; flex-direction: column; gap: 6px; }
  .field .label { color: #374151; font-size: 12px; }
  .value { font-size: 16px; font-weight: 600; color: #111827; }

  /* Lista de alunos e meses */
  .aluno-block { margin-bottom: 10mm; page-break-inside: avoid; }
  .aluno-header { display: grid; grid-template-columns: 2fr 1fr; gap: 8px; margin-bottom: 4mm; }
  .aluno-nome, .aluno-matricula { font-size: 14px; color: #111827; }
  .months-row { display: grid; grid-template-columns: repeat(4, 1fr); gap: 6px; }
  .month { border: 1px dashed #9ca3af; border-radius: 6px; padding: 6px; background: rgba(255,255,255,0.66); }
  .month-label { font-size: 12px; color: #374151; margin-bottom: 6px; }
  .month-squares { display: flex; gap: 6px; }
  .square { width: 6mm; height: 6mm; border: 1px solid #374151; border-radius: 2px; background: transparent; }

  /* Estilo genérico anterior de assinatura: sem borda e sem padding-top */
  .signs { display: grid; grid-template-columns: 1fr 1fr; gap: 10mm; margin-top: 18mm; page-break-inside: avoid; }
  .sign { text-align: center; font-size: 12px; font-weight: 700; border-top: none; padding-top: 0; }

  /* Assinatura do mestre: sem linha, matrícula abaixo do nome */
  .sign { margin-top: 12mm; display: flex; flex-direction: column; align-items: center; gap: 2mm; border: none; border-top: none; padding-top: 0; }
  .sign-name { font-size: 14px; font-weight: 700; color: #111827; text-align: center; }
  .sign-id { font-size: 14px; color: #111827; text-align: center; }
</style></head>
<body>
  <div class="bg"></div>
  <div class="sheet">
    <div class="title"><b>Frequência</b></div>

    <div class="form-grid-3">
      <div class="field">
        <div class="label">Turma</div>
        <div class="value">${turmaId}</div>
      </div>
      <div class="field">
        <div class="label">Mestre</div>
        <div class="value">${mestreNome}</div>
      </div>
      <div class="field">
        <div class="label">Horários</div>
        <div class="value">Início ${inicio} — Término ${termino}</div>
      </div>
    </div>

    ${alunosBlocks}

    <div style="height: 12mm"></div>
    <div class="sign">
      <div class="sign-name">${mestreNome || 'Mestre'}</div>
      <div class="sign-id">${mestreMatricula || ''}</div>
    </div>
  </div>
</body></html>`
    openHtml(html)
  }

  return (
    <div className="page turma-form">
      <div className="list-header">
        <h2>{isNew ? 'Nova Turma' : `Editar Turma — ${form.id}`}</h2>
        <div className="actions">
          <button className="small" onClick={() => navigate('/turmas')}>Cancelar</button>
          <button className="small" onClick={salvar}>Salvar</button>
          <button className="small" onClick={gerarFrequencia}>Gerar Frequência</button>
        </div>
      </div>

      <div className="card">
        <div className="form-grid-3">
          {/* 1. ID + Contrato */}
          <div className="field">
            <label>ID da Turma</label>
            <input value={form.id} onChange={e => update('id', e.target.value)} placeholder="AZ2025-001" />
          </div>
          <div className="field">
            <label>Contrato</label>
            <select value={form.contrato} onChange={e => update('contrato', e.target.value)}>
              <option value="">Selecione</option>
              {Object.keys(SIGLAS).map(k => (<option key={k} value={k}>{k}</option>))}
            </select>
          </div>
          <div className="field">{/* vazio */}</div>

          {/* 2. Mestre + Máximo */}
          <div className="field">
            <label>Mestre</label>
            <select value={`${form.mestreMatricula}|${form.mestreNome}`} onChange={e => onMestreChange(e.target.value)}>
              <option value="|">Selecione</option>
              {mestres.map(m => (
                <option key={m.matricula} value={`${m.matricula}|${m.nome}`}>{m.nome}</option>
              ))}
            </select>
          </div>
          <div className="field">
            <label>Máximo de Alunos</label>
            <input type="number" value={form.maxAlunos} onChange={e => update('maxAlunos', Number(e.target.value || 0))} />
          </div>
          <div className="field">{/* vazio */}</div>

          {/* 3. Tempo + Início + Término(calculado) */}
          <div className="field">
            <label>Tempo de Aula</label>
            <input value={form.tempoAula} onChange={e => update('tempoAula', maskTime(e.target.value))} placeholder="00:00" />
          </div>
          <div className="field">
            <label>Horário de Início</label>
            <input value={form.inicio} onChange={e => update('inicio', maskTime(e.target.value))} placeholder="00:00" />
          </div>
          <div className="field">
            <label>Horário de Término</label>
            <input readOnly value={form.termino} placeholder="00:00" />
          </div>

          {/* Datas de Início e Término (dd/mm/aaaa) */}
          <div className="field">
            <label>Data de Início</label>
            <input
              value={form.dataInicio}
              onChange={e => update('dataInicio', maskDateBR(e.target.value))}
              placeholder="dd/mm/aaaa"
            />
          </div>
          <div className="field">
            <label>Data de Término</label>
            <input
              readOnly
              value={form.dataTermino}
              placeholder="dd/mm/aaaa"
            />
          </div>
          <div className="field">{/* vazio */}</div>

          {/* 4. Tabela de alunos da turma */}
          <div className="col-span-3">
            <div className="list-header" style={{ padding: 0 }}>
              <h3>Alunos da Turma</h3>
            </div>
            <div className="table-wrapper" style={{ width: '100%' }}>
              <table className="list-table" style={{ width: '100%', tableLayout: 'fixed' }}>
                <colgroup>
                  <col style={{ width: '14%' }} />
                  <col style={{ width: '32%' }} />
                  <col style={{ width: '16%' }} />
                  <col style={{ width: '16%' }} />
                  <col style={{ width: '22%' }} />
                </colgroup>
                <thead>
                  <tr>
                    <th style={{ textAlign: 'center' }}>Matrícula</th>
                    <th style={{ textAlign: 'center' }}>Nome</th>
                    <th style={{ textAlign: 'center' }}>CPF</th>
                    <th style={{ textAlign: 'center' }}>Telefone</th>
                    <th style={{ textAlign: 'center' }}>E-mail</th>
                  </tr>
                </thead>
                <tbody>
                  {alunosComputed.length === 0 && (
                    <tr>
                      <td colSpan={5} className="empty" style={{ color: 'var(--muted)' }}>
                        Nenhum aluno cadastrado nesta turma.
                      </td>
                    </tr>
                  )}
                  {alunosComputed.map(a => (
                    <tr key={a.matricula}>
                      <td style={{ textAlign: 'center' }}>{a.matricula}</td>
                      <td style={{ textAlign: 'center' }}>{(a.nome || '').toUpperCase()}</td>
                      <td style={{ textAlign: 'center' }}>{a.cpf}</td>
                      <td style={{ textAlign: 'center', whiteSpace: 'nowrap' }}>{a.telefone}</td>
                      <td style={{ textAlign: 'center' }}>{a.email}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}