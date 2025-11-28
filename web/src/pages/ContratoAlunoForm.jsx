import React, { useEffect, useState, useMemo } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { obterAluno, atualizarAluno } from '../api/alunosClient'
import { listTurmas, getTurma, saveTurma } from '../api/turmasClient'
import { getConfig } from '../api/configClient'
import { listYears } from '../api/rhClient'
import { saveContrato, getContrato } from '../api/contratosClient'
import { listColaboradores, getColaborador } from '../api/colaboradoresClient'

const SIGLAS = { Azul: 'AZ', Verde: 'VE', Amarelo: 'AM', Vermelho: 'VM', Violeta: 'VI', Cinza: 'CZ', Preto: 'PR', Branco: 'BR' }
const SIGLAS_BY_LOWER = { azul: 'AZ', verde: 'VE', amarelo: 'AM', vermelho: 'VM', violeta: 'VI', cinza: 'CZ', preto: 'PR', branco: 'BR' }

function maskDateBR(v) {
  const s = String(v || '').replace(/[^\d]/g, '')
  const p1 = s.slice(0, 2)
  const p2 = s.slice(2, 4)
  const p3 = s.slice(4, 8)
  let out = p1
  if (p2) out += '/' + p2
  if (p3) out += '/' + p3
  return out
}
function parseDateBR(s) {
  if (!s) return null
  const m = String(s).match(/^(\d{2})\/(\d{2})\/(\d{4})$/)
  if (!m) return null
  const d = Number(m[1]), mo = Number(m[2]) - 1, y = Number(m[3])
  const dt = new Date(y, mo, d)
  if (isNaN(dt.getTime())) return null
  return dt
}
function formatDateBR(date) {
  if (!(date instanceof Date)) return ''
  const d = String(date.getDate()).padStart(2, '0')
  const m = String(date.getMonth() + 1).padStart(2, '0')
  const y = date.getFullYear()
  return `${d}/${m}/${y}`
}
function daysInMonth(year, monthIndex) {
  return new Date(year, monthIndex + 1, 0).getDate()
}
function addMonthsKeepingDay(date, months) {
  const y = date.getFullYear()
  const m = date.getMonth()
  const d = date.getDate()
  const ny = y + Math.floor((m + months) / 12)
  const nm = (m + months) % 12
  const nd = Math.min(d, daysInMonth(ny, nm))
  return new Date(ny, nm, nd)
}
function diffMonths(fromDate, toDate) {
  const y1 = fromDate.getFullYear(), m1 = fromDate.getMonth()
  const y2 = toDate.getFullYear(), m2 = toDate.getMonth()
  return (y2 - y1) * 12 + (m2 - m1)
}
function parseBRLToNumber(s) {
  if (s === undefined || s === null) return 0
  let str = String(s).trim()
  if (!str) return 0
  // Remove currency and spaces
  str = str.replace(/\s/g, '').replace(/R\$\s?/g, '')
  // Remove thousand separators and normalize decimal
  str = str.replace(/\./g, '').replace(/,/g, '.')
  const n = Number(str)
  return Number.isFinite(n) ? n : 0
}
function formatBRL(n) {
  const num = Number(n) || 0
  return num.toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' })
}
function nowBRDateTime() {
  return new Date()
}
function diffDays(fromDate, toDate) {
  const ms = new Date(toDate).setHours(0,0,0,0) - new Date(fromDate).setHours(0,0,0,0)
  return Math.round(ms / (1000 * 60 * 60 * 24))
}
function normNoAccent(s) {
  return String(s || '')
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .toLowerCase()
}
function applyContratoPlaceholders(template, data) {
  let out = String(template || '')
  Object.keys(data || {}).forEach(k => {
    const v = data[k]
    out = out.replace(new RegExp(`{{\\s*${k}\\s*}}`, 'g'), String(v ?? ''))
  })
  return out
}
function openDocWindow(title, bodyHtml, opts = {}) {
  try {
    const w = window.open('', '_blank')
    if (!w) return
    w.document.write(`
      <html>
        <head><title>${title}</title><meta charset="utf-8" /></head>
        <body style="font-family: system-ui, sans-serif; padding: 16px; background: #111827; color: #e5e7eb">
          ${bodyHtml}
        </body>
      </html>
    `)
    w.document.close()
  } catch {}
}

// Status de parcela: unifica as 4 cores e rótulos
function computeParcelaStatus(vencimentoStr, pagamentoStr) {
  const venc = parseDateBR(vencimentoStr)
  if (pagamentoStr) {
    const pag = parseDateBR(pagamentoStr)
    if (!venc || !pag) return { label: 'Pago', color: '#10b981' }
    const atrasoDias = diffDays(venc, pag)
    return atrasoDias > 0
      ? { label: 'Pago com juros', color: '#3b82f6' }
      : { label: 'Pago', color: '#10b981' }
  }
  const hoje = new Date()
  if (!venc) return { label: 'Aguardando', color: '#f5740bff' }
  const atrasoDias = diffDays(venc, hoje)
  return atrasoDias > 0
    ? { label: 'Atrasado', color: '#ef4444' }
    : { label: 'Aguardando', color: '#f5740bff' }
}

// Atualiza a barra para refletir os 4 status
function PaymentBars({ parcelas }) {
  const width = 420, height = 80, padding = 20
  const max = Math.max(...parcelas.map(p => p.valorBase), 1)
  const barW = (width - padding * 2) / Math.max(parcelas.length, 1)
  return (
    <svg width={width} height={height} style={{ background: '#3c3c3c', borderRadius: 8 }}>
      {parcelas.map((p, i) => {
        const v = p.valorBase
        const h = ((v / max) * (height - padding * 2))
        const x = padding + i * barW
        const y = height - padding - h
        const st = computeParcelaStatus(p.vencimento, p.pagamento)
        return (
          <rect key={i} x={x} y={y} width={barW - 2} height={h} fill={st.color} />
        )
      })}
    </svg>
  )
}

export default function ContratoAlunoForm(props = {}) {
  const navigate = useNavigate()
  const params = useParams()
  const mode = props?.mode || 'novo'
  const contratoId = params?.contratoId || ''
  const routeMatricula = params?.matricula || ''

  const [aluno, setAluno] = useState(null)
  const [config, setConfig] = useState(null)
  const [turmas, setTurmas] = useState([])
  const [turmaSel, setTurmaSel] = useState(null)
  const [rhAnuais, setRhAnuais] = useState([])

  const [form, setForm] = useState({
    id: '',
    tipo: '',
    turmaId: '',
    primeiroVencimento: '',
    mensalidade: 'R$ 0,00',
    desconto: 'R$ 0,00',
    valorFinal: 'R$ 0,00',
    pagamentos: [],
    materias: [],
    dataExtensoContrato: '',
    termosContratoHtml: '',
    liderMatricula: '',
    liderNome: '',
    liderFuncao: '',
  })

  const [saving, setSaving] = useState(false)

  // Init: configurações, turmas e RH anual
  useEffect(() => {
    ;(async () => {
      const cfg = await getConfig()
      setConfig(cfg || null)
      const ts = await listTurmas()
      setTurmas(Array.isArray(ts) ? ts : [])
      try {
        const rh = await listYears()
        setRhAnuais(Array.isArray(rh) ? rh : [])
      } catch {}
    })()
  }, [])

  // Carrega Termos do Contrato e dados do Líder a partir das Configurações
  useEffect(() => {
    ;(async () => {
      if (!config) return

      // 1) Termos do contrato em Configurações
      const termosHtml = String(config?.termosContrato?.html || '')

      // 2) Matrícula do líder indicada em Configurações (se houver)
      let liderMatricula = String(config?.geral?.liderMatricula || '').trim()

      let liderNome = ''
      let liderFuncao = ''

      if (liderMatricula) {
        // Busca direta por matrícula
        try {
          const c = await getColaborador(liderMatricula)
          if (c) {
            liderMatricula = String(c.matricula || '')
            liderNome = String(c.nome || '').toUpperCase()
            liderFuncao = String(c.funcao || c.cargo || 'Líder')
          }
        } catch {}
      } else {
        // Fallback: usa o nome do líder/diretor indicado em Configurações e busca nos colaboradores
        const nomeCfg = String(config?.geral?.liderDiretor || '').toUpperCase().trim()
        if (nomeCfg) {
          try {
            const colabs = await listColaboradores()
            const found = (Array.isArray(colabs) ? colabs : []).find(
              c => String(c.nome || '').toUpperCase() === nomeCfg
            )
            if (found) {
              liderMatricula = String(found.matricula || '')
              liderNome = String(found.nome || '').toUpperCase()
              liderFuncao = String(found.funcao || found.cargo || 'Líder')
            }
          } catch {}
        }
      }

      // Atualiza o form com termos e assinatura do líder
      setForm(prev => ({
        ...prev,
        termosContratoHtml: termosHtml,
        liderMatricula: liderMatricula || prev.liderMatricula || '',
        liderNome: liderNome || prev.liderNome || '',
        liderFuncao: liderFuncao || prev.liderFuncao || ''
      }))
    })()
  }, [config])

  // Carrega aluno e, se houver, contrato pelo ID centralizado
  useEffect(() => {
    ;(async () => {
      const key = props?.matricula || props?.alunoId || routeMatricula || aluno?.matricula
      if (key) {
        const a = await obterAluno(key)
        if (a) setAluno(a)
      }

      if (contratoId) {
        const c = await getContrato(contratoId)
        if (c) {
          setForm(prev => ({
            ...prev,
            id: c.id || prev.id || '',
            tipo: c.tipo || prev.tipo || '',
            turmaId: c.turmaId || prev.turmaId || '',
            primeiroVencimento: c.primeiroVencimento || prev.primeiroVencimento || '',
            mensalidade: c.mensalidade || prev.mensalidade || 'R$ 0,00',
            desconto: c.desconto || prev.desconto || 'R$ 0,00',
            valorFinal: c.valorFinal || prev.valorFinal || 'R$ 0,00',
            pagamentos: Array.isArray(c.pagamentos) ? c.pagamentos : prev.pagamentos,
            materias: Array.isArray(c.materias) ? c.materias : prev.materias,
            dataExtensoContrato: c.dataExtensoContrato || prev.dataExtensoContrato || '',
          }))
          return
        }
      }

      // Fallback antigo (se ainda houver em aluno)
      if (aluno?.contrato) {
        const a = aluno
        setForm(prev => ({
          ...prev,
          id: a?.contrato?.id || prev.id || contratoId || '',
          tipo: a?.contrato?.tipo || prev.tipo || '',
          turmaId: a?.contrato?.turmaId || prev.turmaId || '',
          primeiroVencimento: a?.contrato?.primeiroVencimento || prev.primeiroVencimento || '',
          mensalidade: a?.contrato?.mensalidade || prev.mensalidade || 'R$ 0,00',
          desconto: a?.contrato?.desconto || prev.desconto || 'R$ 0,00',
          valorFinal: a?.contrato?.valorFinal || prev.valorFinal || 'R$ 0,00',
          pagamentos: Array.isArray(a?.contrato?.pagamentos) ? a.contrato.pagamentos : prev.pagamentos,
          materias: Array.isArray(a?.contrato?.materias) ? a.contrato.materias : prev.materias,
          dataExtensoContrato: a?.contrato?.dataExtensoContrato || prev.dataExtensoContrato || '',
        }))
      }
    })()
  }, [props?.matricula, props?.alunoId, routeMatricula, contratoId])

  // Atualiza turma selecionada
  useEffect(() => {
    ;(async () => {
      if (!form.turmaId) { setTurmaSel(null); return }
      try {
        const t = await getTurma(form.turmaId)
        setTurmaSel(t || null)
      } catch {
        const t = (turmas || []).find(tt => String(tt.id) === String(form.turmaId))
        setTurmaSel(t || null)
      }
    })()
  }, [form.turmaId, turmas])

  // Turmas filtradas pelo tipo de contrato selecionado
  const turmasFiltradas = useMemo(() => {
    const tipoStr = String(form.tipo || '').trim().toLowerCase()
    if (!tipoStr) return turmas
    return (turmas || []).filter(t => String(t.contrato || '').trim().toLowerCase() === tipoStr)
  }, [turmas, form.tipo])

  // Se o tipo mudar e a turma atual não for compatível, limpar seleção
  useEffect(() => {
    if (!form.turmaId) return
    const aindaValida = (turmasFiltradas || []).some(t => String(t.id) === String(form.turmaId))
    if (!aindaValida) {
      setForm(prev => ({ ...prev, turmaId: '' }))
    }
  }, [form.tipo, turmasFiltradas, form.turmaId])

  // Define matérias padrão conforme tipo de contrato nas Configurações
  useEffect(() => {
    const tipoStr = String(form.tipo || '').trim().toLowerCase()
    if (!config || !tipoStr) return
    const tipoCfg = (config?.contratos || []).find(c => String(c.cor || '').toLowerCase() === tipoStr)
    if (!tipoCfg) return

    // Suporta os formatos:
    // - tipoCfg.materias: [{ nome, aulas }]
    // - tipoCfg.materia (array ou string "Mat1, Mat2")
    // - tipoCfg.aulas (array ou string "10, 12")
    // - tipoCfg.materia1/materia2/materia3 + aulas1/aulas2/aulas3
    let matsBase = []

    if (Array.isArray(tipoCfg.materias)) {
      matsBase = tipoCfg.materias.map(m => ({ nome: String(m.nome || ''), aulas: Number(m.aulas || 0) }))
    } else {
      // Coleta nomes
      let nomes = []
      if (Array.isArray(tipoCfg.materia)) {
        nomes = tipoCfg.materia.map(s => String(s || '').trim()).filter(s => s.length > 0)
      } else if (typeof tipoCfg.materia === 'string') {
        nomes = String(tipoCfg.materia)
          .split(',')
          .map(s => s.trim())
          .filter(s => s.length > 0)
      }

      // Também considera materia1..materia3
      const possiveisNomes = [tipoCfg.materia1, tipoCfg.materia2, tipoCfg.materia3]
        .map(s => String(s || '').trim())
        .filter(s => s.length > 0)

      // Mescla todas as fontes de nomes
      nomes = [...nomes, ...possiveisNomes]

      // Coleta aulas
      let aulasArr = []
      if (Array.isArray(tipoCfg.aulas)) {
        aulasArr = tipoCfg.aulas.map(v => Number(v || 0))
      } else if (typeof tipoCfg.aulas === 'string') {
        aulasArr = String(tipoCfg.aulas)
          .split(',')
          .map(s => Number((s || '').trim() || 0))
      }

      // Também considera aulas1..aulas3
      const possiveisAulas = [tipoCfg.aulas1, tipoCfg.aulas2, tipoCfg.aulas3]
        .map(v => Number(v || 0))

      // Mescla todas as fontes de aulas
      aulasArr = [...aulasArr, ...possiveisAulas]

      matsBase = nomes.map((nome, idx) => ({
        nome,
        aulas: Number(aulasArr[idx] || 0)
      }))
    }

    // Atualiza form.materias, preservando nota/presença existentes
    setForm(prev => {
      const current = Array.isArray(prev.materias) ? prev.materias : []
      const merged = matsBase.map(m => {
        const hit = current.find(cm => normNoAccent(cm.nome) === normNoAccent(m.nome))
        const totalAulas = Number(m.aulas || 0)
        let notaStr = ''
        let presencaPctStr = ''
        let presencaCount = 0
        if (hit) {
          // Nota
          notaStr = (hit.nota === undefined || hit.nota === null) ? '' : String(hit.nota)
          // Presença: mantém ambos formatos
          if (hit.presencaPct !== undefined && hit.presencaPct !== null && String(hit.presencaPct).trim() !== '') {
            const v = Number(hit.presencaPct)
            if (Number.isFinite(v)) {
              presencaPctStr = String(v)
              presencaCount = totalAulas > 0 ? Math.round((v / 100) * totalAulas) : 0
            }
          } else if (hit.presenca !== undefined && hit.presenca !== null) {
            const v = Number(hit.presenca)
            if (Number.isFinite(v)) {
              presencaCount = v
              presencaPctStr = totalAulas > 0 ? String(Math.round((v / totalAulas) * 100)) : ''
            }
          }
        }
        return {
          nome: m.nome,
          aulas: totalAulas,
          nota: notaStr,
          presencaPct: presencaPctStr,
          presenca: presencaCount
        }
      })
      return { ...prev, materias: merged }
    })
  }, [config, form.tipo])

  // Mensalidade automática com base nas Configurações/RH
  useEffect(() => {
    try {
      const tipoStr = String(form.tipo || '').trim().toLowerCase()
      if (!tipoStr) return
      const tipoCfg = (config?.contratos || []).find(c => String(c.cor || '').toLowerCase() === tipoStr)
      if (!tipoCfg) return

      const dt = parseDateBR(form.dataExtensoContrato)
      const anoContrato = dt ? dt.getFullYear() : null

      // 1) Tenta RH do ano do contrato
      let salarioMinimo = 0
      if (anoContrato) {
        const rhAno = rhAnuais.find(y => String(y.ano) === String(anoContrato))
        salarioMinimo = Number(rhAno?.salarioMinimo || 0)
      }
      // 2) Fallback: último ano disponível no RH
      if (!salarioMinimo) {
        const ordenados = (rhAnuais || []).slice().sort((a, b) => Number(b.ano) - Number(a.ano))
        salarioMinimo = Number(ordenados[0]?.salarioMinimo || 0)
      }

      const percentual = Number(tipoCfg.percentual || 0)

      // 3) Se ainda não há base com salário mínimo/percentual, tentar o valor pré-calculado do contrato nas Configurações
      let base = 0
      if (salarioMinimo && percentual) {
        base = salarioMinimo * (percentual / 100)
      } else {
        const valorCfg = parseBRLToNumber(tipoCfg.valor || 'R$ 0,00')
        base = valorCfg > 0 ? valorCfg : 0
      }

      if (!base) return

      const descontoNum = parseBRLToNumber(form.desconto || 'R$ 0,00')
      const finalNum = Math.max(0, base - descontoNum)

      setForm(prev => ({
        ...prev,
        mensalidade: formatBRL(Math.round(base * 100) / 100),
        valorFinal: formatBRL(Math.round(finalNum * 100) / 100),
      }))
    } catch {}
  }, [form.tipo, form.dataExtensoContrato, config, rhAnuais, form.desconto])

  // Sugere 1º Vencimento com base na Data do Contrato
  useEffect(() => {
    const dt = parseDateBR(form.dataExtensoContrato)
    if (!dt) return
    setForm(prev => {
      if (String(prev.primeiroVencimento || '').trim()) return prev
      const sug = formatDateBR(addMonthsKeepingDay(dt, 1))
      return { ...prev, primeiroVencimento: sug }
    })
  }, [form.dataExtensoContrato])

  // Computa parcelas 12 meses (base: mensalidade sem desconto)
  const parcelas = useMemo(() => {
    const base = parseDateBR(form.primeiroVencimento)
    const valor = parseBRLToNumber(form.mensalidade)
    if (!base || !valor) return []
    const arr = Array.from({ length: 12 }).map((_, i) => {
      const due = addMonthsKeepingDay(base, i)
      const vencimento = formatDateBR(due)
      const pagamento = (form.pagamentos?.[i]?.pagamento || '')
      const status = form.pagamentos?.[i]?.status || { label: '', color: '' }
      return { vencimento, pagamento, status, valorBase: valor }
    })
    return arr
  }, [form.primeiroVencimento, form.mensalidade, form.pagamentos])

  // Cálculo multa 2% + juros 2%/mês (base = mensalidade sem desconto)
  function computeValorAtualizado(valorBase, vencimentoStr, pagamentoStr) {
    const venc = parseDateBR(vencimentoStr)
    const ref = pagamentoStr ? parseDateBR(pagamentoStr) : new Date()
    if (!venc || !ref) return valorBase
    const atrasadoDias = diffDays(venc, ref)
    if (atrasadoDias <= 0) return valorBase
    const monthsLate = Math.floor(Math.max(0, atrasadoDias - 1) / 30)
    const multa = valorBase * 0.02
    const juros = valorBase * 0.02 * monthsLate
    return Math.round((valorBase + multa + juros) * 100) / 100
  }

  // Gráfico de mensalidades (posicionável/redimensionável via props)
  function MensalidadesChart({ data, width = 420, height = 160, style = {}, className = '' }) {
    const padding = 30
    const points = data.map((p, i) => {
      const v = computeValorAtualizado(p.valorBase, p.vencimento, p.pagamento)
      return { x: i, y: v, label: p.vencimento, paid: !!p.pagamento }
    })
    const maxY = Math.max(...points.map(p => p.y), 1)
    const minY = Math.min(...points.map(p => p.y), 0)
    const xScale = (i) => padding + (i / Math.max(points.length - 1, 1)) * (width - padding * 2)
    const yScale = (v) => height - padding - ((v - minY) / Math.max(maxY - minY, 1)) * (height - padding * 2)

    const path = points.map((p, i) => `${i === 0 ? 'M' : 'L'} ${xScale(p.x)} ${yScale(p.y)}`).join(' ')
    return (
      <svg
        width={width}
        height={height}
        className={className}
        style={{ background: '#232323', borderRadius: 8, ...style }}
      >
        <g>
          <line x1={padding} y1={height - padding} x2={width - padding} y2={height - padding} stroke="#6b7280" />
          <line x1={padding} y1={padding} x2={padding} y2={height - padding} stroke="#6b7280" />
          <path d={path} stroke="#3b82f6" fill="none" strokeWidth="2" />
          {points.map((p, i) => (
            <circle key={i} cx={xScale(p.x)} cy={yScale(p.y)} r="3" fill={p.paid ? '#10b981' : '#ef4444'} />
          ))}
          <text x={padding} y={padding - 8} fill="#e5e7eb" fontSize="12">Valores atualizados</text>
          <text x={width - padding - 90} y={height - 8} fill="#e5e7eb" fontSize="12">Meses (12)</text>
        </g>
      </svg>
    )
  }

  async function handleSalvar() {
    try {
      setSaving(true)
      // Normaliza matérias e presença/nota
      const materiasNormalizadas = (form.materias || []).map(m => {
        const aulas = Number(m.aulas || m.aulasMax || 0)
        const notaStr = m.nota === undefined || m.nota === null ? '' : String(m.nota)

        const presCountRaw = m.presenca
        const presPctRaw = m.presencaPct
        let presencaPctStr = ''
        let presencaCount = 0

        if (presCountRaw !== undefined && presCountRaw !== null && String(presCountRaw).trim() !== '' && Number.isFinite(Number(presCountRaw))) {
          const v = Number(presCountRaw)
          presencaCount = v
          presencaPctStr = aulas > 0 ? String(Math.round((v / aulas) * 100)) : ''
        } else if (presPctRaw !== undefined && presPctRaw !== null && String(presPctRaw).trim() !== '' && Number.isFinite(Number(presPctRaw))) {
          const v = Number(presPctRaw)
          presencaPctStr = String(v)
          presencaCount = aulas > 0 ? Math.round((v / 100) * aulas) : 0
        } else {
          presencaPctStr = ''
          presencaCount = 0
        }

        return {
          nome: String(m.nome || ''),
          aulas,
          aulasMax: aulas,
          nota: notaStr,
          presencaPct: presencaPctStr,
          presenca: presencaCount
        }
      })

      // Validação da capacidade da turma e vínculo
      if (form.turmaId) {
        let turma = null
        try { turma = await getTurma(form.turmaId) } catch {}
        if (!turma) turma = (turmas || []).find(t => String(t.id) === String(form.turmaId))
        if (turma) {
          const capacidadeMax = Number(turma.maxAlunos ?? turma.capacidadeMax ?? turma.capacidade ?? 0)
          const alunosVinc = Array.isArray(turma.alunos) ? turma.alunos : []
          const jaVinculado = alunosVinc.some(id => String(id) === String(aluno?.matricula))
          if (capacidadeMax > 0 && !jaVinculado && alunosVinc.length >= capacidadeMax) {
            alert('Capacidade da turma atingida.')
            setSaving(false)
            return
          }
          if (!jaVinculado && aluno?.matricula) {
            const novaTurma = { ...turma, alunos: [...alunosVinc, aluno.matricula] }
            await saveTurma(novaTurma)
          }
        }
      }

      const novoContrato = {
        id: form.id || `${aluno?.matricula || ''}-${Date.now()}`,
        matricula: String(aluno?.matricula || ''),
        tipo: form.tipo,
        turmaId: form.turmaId,
        primeiroVencimento: form.primeiroVencimento,
        mensalidade: form.mensalidade,
        desconto: form.desconto,
        valorFinal: form.valorFinal,
        pagamentos: form.pagamentos,
        materias: materiasNormalizadas,
        dataExtensoContrato: form.dataExtensoContrato,
        atualizadoEm: nowBRDateTime().toISOString()
      }

      // Salva centralmente no store 'contratos'
      const saved = await saveContrato(novoContrato)

      // Opcional: atualizar aluno para remover campo de contrato embutido (compat)
      if (aluno) {
        const alunoAtualizado = { ...aluno }
        delete alunoAtualizado.contrato
        delete alunoAtualizado.contratos
        await atualizarAluno(alunoAtualizado)
        setAluno(alunoAtualizado)
      }

      setForm(prev => ({ ...prev, id: saved.id }))
      alert('Contrato salvo (base central de contratos).')
      setSaving(false)
      navigate(-1)
    } catch (e) {
      console.error(e)
      alert('Erro ao salvar o contrato.')
      setSaving(false)
    }
  }

  // ===== Helpers para PDF =====
  function openHtml(html) {
    const w = window.open('', '_blank')
    if (!w) return
    w.document.write(html)
    w.document.close()
    try { w.focus() } catch {}
  }

  function formatDateLong(date) {
    const d = (date instanceof Date) ? date : new Date(date)
    return d.toLocaleDateString('pt-BR', { day: 'numeric', month: 'long', year: 'numeric' })
  }

  function commonCssAbnt(bgUrl, { landscape = false } = {}) {
      return `
        @page { size: A4 ${landscape ? 'landscape' : 'portrait'}; margin: 0; }

        html, body {
          margin: 0;
          font-family: Arial, sans-serif;
          -webkit-print-color-adjust: exact;
          print-color-adjust: exact;
        }

        /* Fundo full-bleed (tela e impressão) */
        .bg {
          position: fixed;
          inset: 0;
          z-index: -1;
          background: url('${bgUrl}') no-repeat center center;
          background-size: cover;
        }

        /* Margens ABNT via padding na folha */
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

  function getBgFor(doc) {
    if (doc === 'extrato') return '/assets/images/Extrato.jpg'
    if (doc === 'boleto') return '/assets/images/BoletoAluno.jpg'
    return '/assets/images/Huargos-fundo.jpg'
  }

  function calcAtrasoDias(vencStr, pagStr) {
    const now = new Date()
    const venc = parseDateBR(vencStr)
    const ref = pagStr ? parseDateBR(pagStr) : now
    if (!venc) return 0
    const diff = Math.floor((ref - venc) / (1000 * 60 * 60 * 24))
    return diff > 0 ? diff : 0
  }
  // Ajuste: juros só contam após completar 30 dias inteiros de atraso
  function mesesDeAtraso(vencStr, pagStr) {
    const dias = calcAtrasoDias(vencStr, pagStr)
    return Math.floor(Math.max(0, dias - 1) / 30)
  }
  function multaMes(vBase, vencStr, pagStr) {
    const atraso = calcAtrasoDias(vencStr, pagStr)
    return atraso > 0 ? vBase * 0.02 : 0
  }
  function jurosMes(vBase, vencStr, pagStr) {
    const m = mesesDeAtraso(vencStr, pagStr)
    return m > 0 ? vBase * 0.02 * m : 0
  }

  // ===== QRCode Pix (EMVCo) com CRC16 =====
  function buildPixPayload({ key, description, name, city, txid, amount }) {
    // TLV helper
    function tlv(id, value) {
      const v = String(value || '')
      const len = String(v.length).padStart(2, '0')
      return `${id}${len}${v}`
    }
    // CRC16-CCITT (XModem), exigido pela especificação do PIX
    function crc16(payload) {
      let crc = 0xFFFF
      for (let i = 0; i < payload.length; i++) {
        crc ^= payload.charCodeAt(i) << 8
        for (let j = 0; j < 8; j++) {
          if ((crc & 0x8000) !== 0) crc = (crc << 1) ^ 0x1021
          else crc = crc << 1
          crc &= 0xFFFF
        }
      }
      return crc.toString(16).toUpperCase().padStart(4, '0')
    }

    // Limites recomendados (EMVCo)
    const NAME = String(name || '').slice(0, 25)
    const CITY = String(city || '').slice(0, 15)
    const DESC = String(description || '').slice(0, 52)
    const TXID = String(txid || '').slice(0, 25)
    const AMOUNT = Number(amount || 0).toFixed(2)

    // Merchant Account Information (26): GUI + Key + Description (opcional)
    const gui = tlv('00', 'BR.GOV.BCB.PIX')
    const accKey = tlv('01', key)
    const accDesc = DESC ? tlv('02', DESC) : ''
    const merchantAccountInfo = tlv('26', `${gui}${accKey}${accDesc}`)

    // Campos padrão EMVCo
    const payloadFormatIndicator = tlv('00', '01')
    const pointOfInitiationMethod = tlv('01', '12') // estático
    const merchantCategoryCode = tlv('52', '0000')
    const transactionCurrency = tlv('53', '986')
    const transactionAmount = tlv('54', AMOUNT)
    const countryCode = tlv('58', 'BR')
    const merchantName = tlv('59', NAME)
    const merchantCity = tlv('60', CITY)
    const additionalDataField = tlv('62', tlv('05', TXID))

    // Monta sem CRC e aplica em '6304'
    const semCRC = `${payloadFormatIndicator}${pointOfInitiationMethod}${merchantAccountInfo}${merchantCategoryCode}${transactionCurrency}${transactionAmount}${countryCode}${merchantName}${merchantCity}${additionalDataField}6304`
    const crc = crc16(semCRC)
    return `${semCRC}${crc}`
  }
  function buildPixCopiaCola({ chave, nome, cidade, valor, descricao, txid }) {
    return buildPixPayload({ key: chave, description: descricao, name: nome, city: cidade, txid, amount: valor })
  }

  // ===== Geradores de PDFs =====
  function gerarContrato() {
    const bg = getBgFor('contrato')

    // Por extenso: se o usuário informou dd/MM/aaaa, converte para "18 de novembro de 2025"
    const dtContrato = parseDateBR(String(form.dataExtensoContrato || '').trim())
    const dataContratoLong = dtContrato ? formatDateLong(dtContrato) : formatDateLong(new Date())

    const textoContrato = String(form.termosContratoHtml || '').trim() || ''
    const mensalidade = parseBRLToNumber(form.mensalidade || 'R$ 0,00')
    const desconto = parseBRLToNumber(form.desconto || 'R$ 0,00')
    const htmlContrato = (textoContrato || '')
      .replace(/\{contrato\}/g, String(form.tipo || ''))
      .replace(/\{valorContrato\}/g, formatBRL(mensalidade))
      .replace(/\{valorDesconto\}/g, formatBRL(desconto))

    const html = `
<!doctype html><html><head><meta charset="utf-8" />
<title>Contrato — ${aluno?.matricula || ''}</title>
<style>${commonCssAbnt(bg)}</style></head>
<body>
  <div class="bg"></div>
  <div class="sheet">
    <div class="title"><b>Contrato de Prestação de Serviços e Vinculação ao Grupo Huargos</b></div>

    <div class="row">
      <div><span class="label">Matrícula:</span>${aluno?.matricula || ''}</div>
      <div class="col-span-2"><span class="label">Nome:</span>${(aluno?.nome || '').toUpperCase()}</div>
    </div>
    <div class="row">
      <div><span class="label">CPF:</span>${aluno?.cpf || ''}</div>
      <div><span class="label">RG:</span>${aluno?.rg || ''} ${aluno?.orgaoExpedidor || ''}</div>
    </div>
    <div class="row">
      <div><span class="label">Nacionalidade:</span>${aluno?.nacionalidade || ''}</div>
      <div><span class="label">Estado Civil:</span>${aluno?.estadoCivil || ''}</div>
      <div><span class="label">Profissão:</span>${aluno?.profissao || ''}</div>
    </div>
    <div class="row">
      <div class="col-span-3"><span class="label">Endereço:</span>${aluno?.logradouro || ''}, ${aluno?.numero || ''} ${aluno?.complemento || ''}, CEP ${aluno?.cep || ''}, ${aluno?.bairro || ''}, ${aluno?.cidade || ''}/${aluno?.uf || ''}</div>
    </div>

    <div class="content">${htmlContrato}</div>

    <div class="footer">Belém, ${dataContratoLong}</div>
    <div class="signs">
      <div class="sign">${(form.liderNome || 'Líder')}<br/>${(form.liderFuncao || 'Líder')} - ${(form.liderMatricula || '')}</div>
      <div class="sign">${(aluno?.nome || '').toUpperCase()}<br/>${aluno?.matricula || ''}</div>
    </div>
  </div>
</body></html>`
    openHtml(html)
  }

  function gerarExtrato() {
    const bg = getBgFor('extrato')
    const inicio = String(form.primeiroVencimento || '')
    const inicioDate = parseDateBR(inicio) || new Date()
    const terminoDate = new Date(inicioDate); terminoDate.setMonth(terminoDate.getMonth() + 12)
    const contratoAnual = (parcelas || []).reduce((acc, p) => acc + (p.valorBase || 0), 0)
    const descontoNum = parseBRLToNumber(form.desconto || 'R$ 0,00')

    let debitoAtual = 0
    const rows = (parcelas || []).map((p, i) => {
      const pagamentoStr = form.pagamentos?.[i]?.pagamento || ''
      const isPago = String(pagamentoStr || '').trim().length > 0

      const status = computeParcelaStatus(p.vencimento, pagamentoStr)
      const dias = calcAtrasoDias(p.vencimento, pagamentoStr)
      const vBase = p.valorBase || 0
      const multa = multaMes(vBase, p.vencimento, pagamentoStr)
      const juros = jurosMes(vBase, p.vencimento, pagamentoStr)

      // Regra: sem pagamento => desconsiderar desconto; juros/multa sobre o contrato
      const atualizadoVal = isPago ? 0 : Math.max(0, vBase + multa + juros)
      const atualizado = isPago ? 'PAGO' : formatBRL(atualizadoVal)
      if (!isPago) debitoAtual += atualizadoVal

      return `
          <tr>
            <td style="text-align:center">${i + 1}</td>
            <td style="text-align:center">${p.vencimento}</td>
            <td style="text-align:center">${pagamentoStr || '—'}</td>
            <td style="text-align:center">${dias}</td>
            <td style="text-align:right">${formatBRL(vBase)}</td>
            <td style="text-align:right">${formatBRL(descontoNum)}</td>
            <td style="text-align:right">${formatBRL(multa)}</td>
            <td style="text-align:right">${formatBRL(juros)}</td>
            <td style="text-align:right">${atualizado}</td>
          </tr>`
    }).join('')

    const html = `
<!doctype html><html><head><meta charset="utf-8" />
<title>Extrato Financeiro — ${aluno?.matricula || ''}</title>
<style>${commonCssAbnt(bg, { landscape: true })}
/* Compactação específica do Extrato Financeiro */
.title { margin-bottom: 6px; }
.row { gap: 2mm; margin-bottom: 2mm; }
.table-extrato th, .table-extrato td { padding: 2px 4px; font-size: 11px; line-height: 1.3; }
/* Assinatura única centralizada */
.signs.single { display: flex; justify-content: center; margin-top: 6mm; }
.signs.single .sign { width: 60%; margin: 0 auto; border-top: 1px solid #000; padding-top: 2mm; text-align: center; }
.footer { margin-top: 2mm; text-align: center; position: relative; top: -6mm; }
</style></head>
<body>
  <div class="bg"></div>
  <div class="sheet">
    <div class="title"><b>Extrato Financeiro</b></div>

    <div class="row">
      <div><span class="label">Matrícula:</span>${aluno?.matricula || ''}</div>
      <div class="col-span-2"><span class="label">Nome:</span>${(aluno?.nome || '').toUpperCase()}</div>
    </div>
    <div class="row">
      <div><span class="label">Contrato:</span>${form.tipo || ''}</div>
      <div><span class="label">Início:</span>${inicio}</div>
      <div><span class="label">Término:</span>${formatDateBR(terminoDate)}</div>
    </div>

    <table class="table-extrato">
      <thead>
        <tr>
          <th>Parcela</th><th>Vencimento</th><th>Pagamento</th><th>Dias</th><th>Contrato</th><th>Desconto</th><th>Multa</th><th>Juros</th><th>Atualizado</th>
        </tr>
      </thead>
      <tbody style="text-align:center">${rows || ''}</tbody>
    </table>

    <div style="height: 6mm"></div>
    <div><span class="label">Contrato Anual:</span>${formatBRL(contratoAnual)}</div>
    <div><span class="label">Débito Atual:</span>${formatBRL(debitoAtual)}</div>

    <div class="footer">Belém, ${formatDateLong(new Date())}</div>
    <div class="signs single">
      <div class="sign">${(form.liderNome || 'Líder')}<br/>${(form.liderFuncao || 'Líder')} - ${(form.liderMatricula || '')}</div>
    </div>
  </div>
</body></html>`
    openHtml(html)
  }

  function gerarBoletim() {
    const bg = getBgFor('boletim')
    const materias = Array.isArray(form.materias) ? form.materias : []

    // Calcula situação conforme regras: nota e presença/aulas
    function situacaoCalc(m) {
      const nota = Number(m.nota)
      const presenca = Number(m.presenca)
      const aulas = Number(m.aulas ?? m.qtdAulas ?? m.totalAulas)

      if (Number.isFinite(nota) && nota < 6) return 'Reprovado'

      if (Number.isFinite(aulas) && aulas > 0 && Number.isFinite(presenca)) {
        const ratio = presenca / aulas
        if (ratio < 0.5) return 'Reprovado'
      } else if (Number.isFinite(presenca) && presenca >= 0 && presenca <= 100) {
        // Sem total de aulas, considerar presença como percentual
        if (presenca < 50) return 'Reprovado'
      }

      return 'Aprovado'
    }

    // Se alguma matéria estiver reprovada, usa texto de reprovação; senão, texto de aprovação
    const aprovadoAlguma = materias.some(m => situacaoCalc(m) === 'Reprovado')

    const texto = aprovadoAlguma
      ? 'Informamos que o aluno não atingiu os requisitos mínimos de participação e desempenho definidos pelo Regulamento Interno do Grupo Huargos, seja por faltas excessivas, descumprimento de atividades, ausência injustificada ou desempenho insuficiente nas avaliações internas.<br></br> A reprovação exige que o aluno regularize sua situação antes de progredir para o próximo nível. Será necessário agendar reunião com a Direção para orientações, revisão das condutas e definição dos próximos passos.<br></br>O Grupo Huargos mantém seu compromisso com o desenvolvimento integral dos membros e coloca-se à disposição para auxiliar na reestruturação do aluno.'
      : 'Comunicamos que o aluno demonstrou comprometimento, disciplina e participação satisfatória nas atividades do Grupo Huargos, cumprindo os requisitos estabelecidos no Regulamento Interno. Sua dedicação ao desenvolvimento físico, psicológico e filosófico refletiu diretamente no resultado positivo deste período. O Grupo Huargos reconhece seu avanço e reforça sua importância dentro da estrutura organizacional. Continue mantendo o mesmo empenho para evolução contínua.'

    // Situação: mostra a calculada
    const rows = materias.map((m, i) => `
        <tr>
          <td style="text-align:center">${i + 1}</td>
          <td>${m.nome || ''}</td>
          <td style="text-align:center">${m.nota ?? '—'}</td>
          <td style="text-align:center">${m.presenca ?? '—'}</td>
          <td style="text-align:center">${situacaoCalc(m)}</td>
        </tr>
      `).join('')

    const html = `
<!doctype html><html><head><meta charset="utf-8" />
<title>Boletim Anual — ${aluno?.matricula || ''}</title>
<style>
  ${commonCssAbnt(bg)}
  /* Assinatura única centralizada + data por extenso antes da assinatura */
  .footer { margin-top: 8mm; text-align: center; font-size: 14px}
  .signs.single { display: flex; justify-content: center; margin-top: 6mm; }
  .signs.single .sign { width: 60%; margin: 0 auto; border-top: 1px solid #000; padding-top: 2mm; text-align: center; }
</style></head>
<body>
  <div class="bg"></div>
  <div class="sheet">
    <div class="title"><b>Boletim Anual</b></div>

    <div class="row">
      <div><span class="label">Matrícula:</span>${aluno?.matricula || ''}</div>
      <div class="col-span-2"><span class="label">Nome:</span>${(aluno?.nome || '').toUpperCase()}</div>
    </div>
    <div class="row">
      <div><span class="label">Contrato:</span>${form.tipo || ''}</div>
      <div><span class="label">Turma:</span>${form.turmaId || ''}</div>
      <div><span class="label">Horário:</span>${(turmaSel?.inicio || '')} - ${(turmaSel?.termino || '')}</div>
    </div>

    <table>
      <thead><tr><th>#</th><th>Matéria</th><th>Nota</th><th>Presença</th><th>Situação</th></tr></thead>
      <tbody>${rows || ''}</tbody>
    </table>

    <div style="height: 8mm"></div>
    <div class="content">${texto}</div>

    <!-- Data atual por extenso antes da assinatura -->
    <div class="footer">Belém, ${formatDateLong(new Date())}</div>
    <div style="height: 16mm"></div>
    <!-- Uma assinatura centralizada -->
    <div class="signs single">
      <div class="sign">${(form.liderNome || 'Líder')}<br/>${(form.liderFuncao || 'Líder')} - ${(form.liderMatricula || '')}</div>
    </div>
  </div>
</body></html>`
    openHtml(html)
  }

  function gerarCertidao() {
    const bg = getBgFor('certidao')
    const inicio = String(form.primeiroVencimento || '')
    const inicioDate = parseDateBR(inicio) || new Date()
    const terminoDate = new Date(inicioDate); terminoDate.setMonth(terminoDate.getMonth() + 12)
    const mensalidade = parseBRLToNumber(form.mensalidade || 'R$ 0,00')
    const desconto = parseBRLToNumber(form.desconto || 'R$ 0,00')

    let totalDivida = 0
    const rows = (parcelas || []).map((p, i) => {
      const pagamentoStr = form.pagamentos?.[i]?.pagamento || ''
      const pagDt = parseDateBR(pagamentoStr)
      const vBase = p.valorBase || 0
      const multa = multaMes(vBase, p.vencimento, pagamentoStr)
      const juros = jurosMes(vBase, p.vencimento, pagamentoStr)

      const aberto = pagDt ? 0 : Math.max(0, vBase + multa + juros)
      totalDivida += aberto

      return `
          <tr>
            <td style="text-align:center">${p.referencia || String(i + 1).padStart(2, '0')}</td>
            <td style="text-align:center">${p.vencimento || '—'}</td>
            <td style="text-align:center">${pagamentoStr || '—'}</td>
            <td style="text-align:right">${formatBRL(aberto)}</td>
          </tr>
        `
    }).join('')

    // Texto e título conforme positiva/negativa
    const isNegativa = totalDivida <= 0
    const titulo = isNegativa ? 'Certidão Negativa de Débitos' : 'Certidão Positiva de Débitos'
    const textoCertidao = isNegativa
      ? 'Conforme os registros financeiros do Grupo Huargos, certificamos que o aluno não possui débitos em aberto relacionados ao contrato informado.'
      : `Conforme os registros financeiros do Grupo Huargos, certificamos que o aluno possui débitos em aberto relacionados ao contrato informado, totalizando ${formatBRL(totalDivida)}.`

    const html = `
<!doctype html><html><head><meta charset="utf-8" />
<title>Certidão — ${aluno?.matricula || ''}</title>
<style>
  ${commonCssAbnt(bg)}
  /* Data maior e assinatura única centralizada */
  .footer { font-size: 14px; text-align: center; }
  .signs.single { display: flex; justify-content: center; margin-top: 6mm; }
  .signs.single .sign { width: 60%; margin: 0 auto; border-top: 1px solid #000; padding-top: 2mm; text-align: center; }
</style></head>
<body>
  <div class="bg"></div>
  <div class="sheet">
    <div class="title"><b>${titulo}</b></div>

    <div class="row">
      <div><span class="label">Matrícula:</span>${aluno?.matricula || ''}</div>
      <div class="col-span-2"><span class="label">Nome:</span>${(aluno?.nome || '').toUpperCase()}</div>
    </div>
    <div class="row">
      <div><span class="label">Contrato:</span>${form.tipo || ''}</div>
      <div><span class="label">Turma:</span>${form.turmaId || ''}</div>
    </div>
    <div class="row">
      <div class="col-span-3"><span class="label">Período:</span>${formatDateBR(inicioDate)} - ${formatDateBR(terminoDate)}</div>
    </div>
    <div class="row">
      <div><span class="label">Mensalidade:</span>${formatBRL(mensalidade)}</div>
      <div><span class="label">Desconto:</span>${formatBRL(desconto)}</div>
      <div><span class="label">Valor Total:</span>${formatBRL(Math.max(0, mensalidade - desconto))}</div>
    </div>

    <table>
      <thead><tr><th>Referência</th><th>Vencimento</th><th>Pagamento</th><th>Débito</th></tr></thead>
      <tbody>${rows || ''}</tbody>
    </table>

    <div style="height: 6mm"></div>
    <div><span class="label">Total da Dívida:</span>${formatBRL(totalDivida)}</div>

    <div style="height: 6mm"></div>
    <div class="content">${textoCertidao}</div>

    <div class="footer">Belém, ${formatDateLong(new Date())}</div>
    <div style="height: 16mm"></div>
    <div class="signs single">
      <div class="sign">${(form.liderNome || 'Líder')}<br/>${(form.liderFuncao || 'Líder')} - ${(form.liderMatricula || '')}</div>
    </div>
  </div>
</body></html>`
    openHtml(html)
  }

  function gerarRescisao() {
    const bg = getBgFor('rescisao')
    const inicio = String(form.primeiroVencimento || '')
    const inicioDate = parseDateBR(inicio) || new Date()
    const terminoDate = new Date(inicioDate); terminoDate.setMonth(terminoDate.getMonth() + 12)
    const mensalidade = parseBRLToNumber(form.mensalidade || 'R$ 0,00')
    const desconto = parseBRLToNumber(form.desconto || 'R$ 0,00')

    let parcelasNaoPagas = 0
    let somaDebitos = 0
    const hoje = new Date()

    const rows = (parcelas || []).map((p, i) => {
      const pagamentoStr = form.pagamentos?.[i]?.pagamento || ''
      const vBase = p.valorBase || 0
      const vencDate = parseDateBR(p.vencimento)
      const multa = multaMes(vBase, p.vencimento, pagamentoStr)
      const juros = jurosMes(vBase, p.vencimento, pagamentoStr)

      // Regras de débito
      let debito = 0
      if (pagamentoStr) {
        debito = 0
      } else if (vencDate && vencDate > hoje) {
        // futuro e não pago: mensalidade - desconto
        debito = Math.max(0, vBase - desconto)
      } else {
        // vencido e não pago: contrato + multa + juros (sem desconto)
        debito = Math.max(0, vBase + multa + juros)
      }

      if (!pagamentoStr) parcelasNaoPagas++
      somaDebitos += debito

      return `
          <tr>
            <td style="text-align:center">${i + 1}º Mês</td>
            <td style="text-align:center">${p.vencimento}</td>
            <td style="text-align:center">${pagamentoStr || '—'}</td>
            <td style="text-align:center">${formatBRL(debito)}</td>
          </tr>
        `
    }).join('')

    const multaRescisao = somaDebitos * 0.10

    const html = `

<!doctype html><html><head><meta charset="utf-8" />
<title>Rescisão de Contrato — ${aluno?.matricula || ''}</title>
<style>${commonCssAbnt(bg)}</style></head>
<body>
  <div class="bg"></div>
  <div class="sheet">
    <div class="title"><b>Rescisão de Contrato</b></div>

    <div class="row">
      <div><span class="label">Matrícula:</span>${aluno?.matricula || ''}</div>
      <div class="col-span-2"><span class="label">Nome:</span>${(aluno?.nome || '').toUpperCase()}</div>
    </div>
    <div class="row">
      <div><span class="label">Contrato:</span>${form.tipo || ''}</div>
      <div><span class="label">Turma:</span>${form.turmaId || ''}</div>
    </div>
    <div class="row">
      <div class="col-span-3"><span class="label">Período:</span>${formatDateBR(inicioDate)} - ${formatDateBR(terminoDate)}</div>
    </div>
    <div class="row">
      <div><span class="label">Mensalidade:</span>${formatBRL(mensalidade)}</div>
      <div><span class="label">Desconto:</span>${formatBRL(desconto)}</div>
      <div><span class="label">Valor Total:</span>${formatBRL(Math.max(0, mensalidade - desconto))}</div>
    </div>

    <table>
      <thead><tr><th>Referência</th><th>Vencimento</th><th>Pagamento</th><th>Débito</th></tr></thead>
      <tbody>${rows || ''}</tbody>
    </table>

    <div style="height: 6mm"></div>
    <div class="content">
      O presente aluno pretende encerrar seu contrato ainda com meses pendentes, tanto de pagamento quanto de utilização de seu direito, desta forma fica acordado que deverá pagar o valor informado acima, já que ainda faltam ${parcelasNaoPagas} parcelas a serem pagas, acordadas em contrato, sendo assim, o valor informado consiste em 10% da soma de todas as parcelas mensais vincendas, totalizando o valor de ${formatBRL(multaRescisao)}.
    </div>

    <div class="footer">Belém, ${formatDateLong(new Date())}</div>
    <div class="signs">
      <div class="sign">${(form.liderNome || 'Líder')}<br/>${(form.liderFuncao || 'Líder')} - ${(form.liderMatricula || '')}</div>
      <div class="sign">${(aluno?.nome || '').toUpperCase()}<br/>${aluno?.matricula || ''}</div>
    </div>
  </div>
</body></html>`
    openHtml(html)
  }

  function gerarBoleto() {
    const bg = getBgFor('boleto')
    const descontoNum = parseBRLToNumber(form.desconto || 'R$ 0,00')

    const PIX_RECEIVER_KEY = '79398154234'
    const PIX_RECEIVER_NAME = 'Joao Pedro Alves Matheus'
    const PIX_RECEIVER_CITY = 'Sao Paulo'

    // Gera uma seção por parcela (12 páginas)
    const sections = (parcelas || []).map((p, i) => {
      const pagamentoStr = form.pagamentos?.[i]?.pagamento || ''
      const vBase = p.valorBase || 0
      const st = computeParcelaStatus(p.vencimento, pagamentoStr)

      // Multa/Juros baseados na mensalidade sem desconto
      const multa = multaMes(vBase, p.vencimento, pagamentoStr)
      const juros = jurosMes(vBase, p.vencimento, pagamentoStr)

      // Regras de cobrança
      let valorCobranca = 0
      let descontoAplicado = 0
      if (!pagamentoStr) {
        const hoje = new Date()
        const venc = parseDateBR(p.vencimento)
        const atrasoDias = venc ? diffDays(venc, hoje) : 0
        if (atrasoDias > 0) {
          // Atrasado e não pago: sem desconto; com multa+juros em cima do contrato
          valorCobranca = Math.max(0, vBase + multa + juros)
          descontoAplicado = 0
        } else {
          // Aguardando (futuro): contrato - desconto
          valorCobranca = Math.max(0, vBase - descontoNum)
          descontoAplicado = descontoNum
        }
      } else {
        // Pago: sem cobrança
        valorCobranca = 0
        descontoAplicado = descontoNum
      }

      const descricao = `Mensalidade ${aluno?.matricula || ''} Parcela ${i + 1}`
      const txid = '***';
      const pixPayload = valorCobranca > 0
        ? buildPixCopiaCola({
            chave: PIX_RECEIVER_KEY,
            nome: PIX_RECEIVER_NAME,
            cidade: PIX_RECEIVER_CITY,
            valor: valorCobranca,
            descricao,
            txid
          })
        : ''
      const qrUrl = valorCobranca > 0
        ? `https://api.qrserver.com/v1/create-qr-code/?size=180x180&data=${encodeURIComponent(pixPayload)}`
        : ''

      // Uma folha por parcela
      return `
      <div class="bg"></div>
      <div class="sheet" style="page-break-after: always">
        <div class="title"><b>Boleto de Mensalidade — Parcela ${i + 1}</b></div>

        <div class="row">
          <div><span class="label">Matrícula:</span>${aluno?.matricula || ''}</div>
          <div class="col-span-2"><span class="label">Nome:</span>${(aluno?.nome || '').toUpperCase()}</div>
        </div>

        <div class="row">
          <div><span class="label">Vencimento:</span>${p.vencimento}</div>
          <div><span class="label">Pagamento:</span>${pagamentoStr || '—'}</div>
          <div class="right">
            ${valorCobranca > 0
              ? `<img src="${qrUrl}" alt="QR Pix" style="width:180px;height:180px;border:1px solid #333"/>`
              : `<span style="display:inline-block;padding:6px 10px;border:1px solid #333;border-radius:6px;background:#e5e7eb;color:#111827;font-weight:600">PAGO</span>`}
          </div>
        </div>

        <table>
          <thead>
            <tr><th>Contrato</th><th>Desconto</th><th>Multa</th><th>Juros</th><th>Atualizado</th></tr>
          </thead>
          <tbody>
            <tr>
              <td style="text-align:right">${formatBRL(vBase)}</td>
              <td style="text-align:right">${formatBRL(descontoAplicado)}</td>
              <td style="text-align:right">${formatBRL(multa)}</td>
              <td style="text-align:right">${formatBRL(juros)}</td>
              <td style="text-align:right">${valorCobranca > 0 ? formatBRL(valorCobranca) : 'PAGO'}</td>
            </tr>
          </tbody>
        </table>

        <div class="footer">Belém, ${formatDateLong(new Date())}</div>
      </div>
    `
    }).join('')

    const html = `
<!doctype html><html><head><meta charset="utf-8" />
<title>Boleto — ${aluno?.matricula || ''}</title>
<style>${commonCssAbnt(bg)}</style></head>
<body>
  ${sections}
</body></html>`
    openHtml(html)
  }

  // Boleto de uma única parcela (botão por linha)
  function gerarBoletoParcela(index, layout = {}) {
    const bg = getBgFor('boleto')
    const p = (parcelas || [])[index]
    if (!p) return
    const descontoNum = parseBRLToNumber(form.desconto || 'R$ 0,00')
    const pagamentoStr = form.pagamentos?.[index]?.pagamento || ''
    const vBase = p.valorBase || 0

    const multa = multaMes(vBase, p.vencimento, pagamentoStr)
    const juros = jurosMes(vBase, p.vencimento, pagamentoStr)

    let valorCobranca = 0
    let descontoAplicado = 0
    if (!pagamentoStr) {
      const hoje = new Date()
      const venc = parseDateBR(p.vencimento)
      const atrasoDias = venc ? diffDays(venc, hoje) : 0
      if (atrasoDias > 0) {
        // Atraso: sem desconto, com multa e juros sobre o contrato
        valorCobranca = Math.max(0, vBase + multa + juros)
        descontoAplicado = 0
      } else {
        // Aguardando (futuro): contrato - desconto
        valorCobranca = Math.max(0, vBase - descontoNum)
        descontoAplicado = descontoNum
      }
    } else {
      // Já pago
      valorCobranca = 0
      descontoAplicado = descontoNum
    }

    const PIX_RECEIVER_KEY = '79398154234'
    const PIX_RECEIVER_NAME = 'Joao Pedro Alves Matheus'
    const PIX_RECEIVER_CITY = 'Sao Paulo'
    const descricao = `Mensalidade ${aluno?.matricula || ''} Parcela ${index + 1}`
    const txid = '***';
    const pixPayload = valorCobranca > 0 ? buildPixCopiaCola({
      chave: PIX_RECEIVER_KEY,
      nome: PIX_RECEIVER_NAME,
      cidade: PIX_RECEIVER_CITY,
      valor: valorCobranca,
      descricao,
      txid
    }) : ''

    // Tamanho do QR em CSS e URL (px para CSS, NxN para URL)
    const defSizeCss = '250px'
    const qrSizeCss = String(layout?.qrCode?.size || defSizeCss)
    const qrSizeNum = Number(String(qrSizeCss).replace(/[^\d]/g, '')) || 180
    const qrUrl = valorCobranca > 0
      ? `https://api.qrserver.com/v1/create-qr-code/?size=${qrSizeNum}x${qrSizeNum}&data=${encodeURIComponent(pixPayload)}`
      : ''

    const firstName = String(aluno?.nome || '').trim().split(/\s+/)[0] || ''
    const fullName = String(aluno?.nome || '').trim()

    // Defaults de posicionamento/estilo
    const def = {
      firstName: { top: '5mm', left: '35mm', fontSize: '50px', color: '#ffab02' },
      total: { top: '38mm', left: '48mm', fontSize: '30px', color: '#000000ff' },
      dueDate: { top: '38mm', left: '132mm', fontSize: '30px', color: '#ffffffff' },
      discount: { top: '99.5mm', left: '137mm', fontSize: '16px', color: '#bdbdbd' },
      qrCode: { top: '123mm', left: '125mm', size: '200px' },
      qrText: { top: '153mm', left: '10mm', width: '100mm', height: '50mm', fontSize: '16px', color: '#ffffffff' },
      contractType: { top: '202.6mm', left: '31mm', fontSize: '20px', color: '#ffffffff' },
      matricula: { top: '202.6mm', left: '105mm', fontSize: '20px', color: '#ffffffff' },
      fullName: { top: '238.5mm', left: '30mm', fontSize: '18px', color: '#ffffffff' },
      cpf: { top: '246mm', left: '25mm', fontSize: '18px', color: '#ffffffff' },
    }

    const posText = ({ top, left, fontSize, color, width, height, lineHeight }) =>
    `position:absolute;top:${top};left:${left};${width ? `width:${width};` : ''}${height ? `height:${height};` : ''}font-size:${fontSize};color:${color};${lineHeight ? `line-height:${lineHeight};` : ''}`
    // Bloco com tamanho fixo, quebra de linha, fundo transparente e sem borda
    const posBlock = ({ top, left, width, height, fontSize, color, lineHeight }) =>
    `position:absolute;top:${top};left:${left};width:${width};height:${height};font-size:${fontSize};color:${color};${lineHeight ? `line-height:${lineHeight};` : ''}overflow:auto;word-break:break-all;white-space:pre-wrap;background:transparent;`
    const posImg = ({ top, left, size }) =>
      `position:absolute;top:${top};left:${left};width:${size};height:${size};border:1px solid #333;`

    const html = `
<!doctype html><html><head><meta charset="utf-8" />
<title>Boleto Parcela ${index + 1} — ${aluno?.matricula || ''}</title>
<style>
  ${commonCssAbnt(bg)}
  .sheet { position: relative; }
  .label-strong { font-weight: 700; }
  .mono { font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, "Liberation Mono", monospace; }
</style></head>
<body>
  <div class="bg"></div>
  <div class="sheet">
  
    <!-- 1) 1º Nome do Aluno -->
    <div style="${posText({ ...(def.firstName), ...(layout.firstName || {}) })}" class="label-strong">
      ${firstName}
    </div>

    <!-- 2) Valor total -->
    <div style="${posText({ ...(def.total), ...(layout.total || {}) })}">
      ${valorCobranca > 0 ? formatBRL(valorCobranca) : 'PAGO'}
    </div>

    <!-- 3) Vencimento -->
    <div style="${posText({ ...(def.dueDate), ...(layout.dueDate || {}) })}">
      ${p.vencimento}
    </div>

    <!-- 4) Desconto -->
    <div style="${posText({ ...(def.discount), ...(layout.discount || {}) })}">
      ${formatBRL(descontoAplicado)}
    </div>

    <!-- 5) QR Code -->
    ${valorCobranca > 0
      ? `<img src="${qrUrl}" alt="QR Pix" style="${posImg({ ...(def.qrCode), ...(layout.qrCode || {}) })}" />`
      : `<div style="${posText({ ...(def.qrCode), ...(layout.qrCode || {}) })}">PAGO</div>`}

    <!-- 6) Texto do QR Code (Pix Copia e Cola) -->
    <div style="${posBlock({ ...(def.qrText) })}" class="mono">
      ${valorCobranca > 0 ? pixPayload : '—'}
    </div>

    <!-- 7) Tipo de Contrato -->
    <div style="${posText({ ...(def.contractType), ...(layout.contractType || {}) })}">
      ${form.tipo || ''}
    </div>

    <!-- 8) Matrícula -->
    <div style="${posText({ ...(def.matricula), ...(layout.matricula || {}) })}">
      ${aluno?.matricula || ''}
    </div>

    <!-- 9) Nome completo do Aluno -->
    <div style="${posText({ ...(def.fullName), ...(layout.fullName || {}) })}">
      ${(fullName || '').toUpperCase()}
    </div>

    <!-- 10) CPF -->
    <div style="${posText({ ...(def.cpf), ...(layout.cpf || {}) })}">
      ${aluno?.cpf || ''}
    </div>

  </div>
</body></html>`
    openHtml(html)
  }
  function gerarBoletoModelo12(layout = {}) {
    const bg = getBgFor('boleto')
    const PIX_RECEIVER_KEY = '79398154234'
    const PIX_RECEIVER_NAME = 'Joao Pedro Alves Matheus'
    const PIX_RECEIVER_CITY = 'Sao Paulo'

    const def = {
      firstName: { top: '5mm', left: '35mm', fontSize: '50px', color: '#ffab02' },
      total: { top: '38mm', left: '48mm', fontSize: '30px', color: '#000000ff' },
      dueDate: { top: '38mm', left: '132mm', fontSize: '30px', color: '#ffffffff' },
      discount: { top: '99.5mm', left: '137mm', fontSize: '16px', color: '#bdbdbd' },
      qrCode: { top: '123mm', left: '125mm', size: '200px' },
      qrText: { top: '153mm', left: '10mm', width: '100mm', height: '50mm', fontSize: '16px', color: '#ffffffff' },
      contractType: { top: '202.6mm', left: '31mm', fontSize: '20px', color: '#ffffffff' },
      matricula: { top: '202.6mm', left: '105mm', fontSize: '20px', color: '#ffffffff' },
      fullName: { top: '238.5mm', left: '30mm', fontSize: '18px', color: '#ffffffff' },
      cpf: { top: '246mm', left: '25mm', fontSize: '18px', color: '#ffffffff' },
    }
    const posText = ({ top, left, fontSize, color, width, height, lineHeight }) =>
    `position:absolute;top:${top};left:${left};${width ? `width:${width};` : ''}${height ? `height:${height};` : ''}font-size:${fontSize};color:${color};${lineHeight ? `line-height:${lineHeight};` : ''}`
    // Bloco com tamanho fixo, quebra de linha, fundo transparente e sem borda
    const posBlock = ({ top, left, width, height, fontSize, color, lineHeight }) =>
    `position:absolute;top:${top};left:${left};width:${width};height:${height};font-size:${fontSize};color:${color};${lineHeight ? `line-height:${lineHeight};` : ''}overflow:auto;word-break:break-all;white-space:pre-wrap;background:transparent;`
    const posImg = ({ top, left, size }) =>
      `position:absolute;top:${top};left:${left};width:${size};height:${size};border:1px solid #333;`

    const firstName = String(aluno?.nome || '').trim().split(/\s+/)[0] || ''
    const fullName = String(aluno?.nome || '').trim()
    const descontoNum = parseBRLToNumber(form.desconto || 'R$ 0,00')

    const sections = (parcelas || []).map((p, i) => {
      const pagamentoStr = form.pagamentos?.[i]?.pagamento || ''
      const vBase = p.valorBase || 0
      const multa = multaMes(vBase, p.vencimento, pagamentoStr)
      const juros = jurosMes(vBase, p.vencimento, pagamentoStr)

      let valorCobranca = 0
      let descontoAplicado = 0
      if (!pagamentoStr) {
        const hoje = new Date()
        const venc = parseDateBR(p.vencimento)
        const atrasoDias = venc ? diffDays(venc, hoje) : 0
        if (atrasoDias > 0) {
          valorCobranca = Math.max(0, vBase + multa + juros)
          descontoAplicado = 0
        } else {
          valorCobranca = Math.max(0, vBase - descontoNum)
          descontoAplicado = descontoNum
        }
      } else {
        valorCobranca = 0
        descontoAplicado = descontoNum
      }

      const descricao = `Mensalidade ${aluno?.matricula || ''} Parcela ${i + 1}`
      const txid = `ALUNO${aluno?.matricula || ''}-P${i + 1}`
      const pixPayload = valorCobranca > 0 ? buildPixCopiaCola({
        chave: PIX_RECEIVER_KEY,
        nome: PIX_RECEIVER_NAME,
        cidade: PIX_RECEIVER_CITY,
        valor: valorCobranca,
        descricao, txid
      }) : ''
      const qrUrl = valorCobranca > 0 ? `https://api.qrserver.com/v1/create-qr-code/?size=${encodeURIComponent(layout?.qrCode?.size || '180x180')}&data=${encodeURIComponent(pixPayload)}` : ''

      return `
      <div class="bg"></div>
      <div class="sheet" style="page-break-after: always">
        
        <div style="${posText({ ...(def.contractType), ...(layout.contractType || {}) })}">
          ${form.tipo || ''}
        </div>
        <div style="${posText({ ...(def.matricula), ...(layout.matricula || {}) })}">
          ${aluno?.matricula || ''}
        </div>
        <div style="${posText({ ...(def.fullName), ...(layout.fullName || {}) })}">
          ${(fullName || '').toUpperCase()}
        </div>
        <div style="${posText({ ...(def.cpf), ...(layout.cpf || {}) })}">
          ${aluno?.cpf || ''}
        </div>

        <div style="${posText({ ...(def.firstName), ...(layout.firstName || {}) })}" class="label-strong">
          ${firstName}
        </div>
        <div style="${posText({ ...(def.total), ...(layout.total || {}) })}">
          ${valorCobranca > 0 ? formatBRL(valorCobranca) : 'PAGO'}
        </div>
        <div style="${posText({ ...(def.dueDate), ...(layout.dueDate || {}) })}">
          ${p.vencimento}
        </div>
        <div style="${posText({ ...(def.discount), ...(layout.discount || {}) })}">
          ${formatBRL(descontoAplicado)}
        </div>

        ${valorCobranca > 0
          ? `<img src="${qrUrl}" alt="QR Pix" style="${posImg({ ...(def.qrCode), ...(layout.qrCode || {}) })}" />`
          : `<div style="${posText({ ...(def.qrCode), ...(layout.qrCode || {}) })}">PAGO</div>`}

        <div style="${posBlock({ ...(def.qrText), ...(layout.qrText || {}) })}" class="mono">
          ${valorCobranca > 0 ? pixPayload : '—'}
        </div>

      </div>
    `
    }).join('')

    const html = `
<!doctype html><html><head><meta charset="utf-8" />
<title>Boleto — ${aluno?.matricula || ''}</title>
<style>
  ${commonCssAbnt(bg)}
  .sheet { position: relative; }
  .label-strong { font-weight: 700; }
  .mono { font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, "Liberation Mono", monospace; }
</style></head>
<body>
  ${sections}
</body></html>`
    openHtml(html)
  }
  const gerarContratoPDF = gerarContrato
  const gerarExtratoPDF = gerarExtrato
  const gerarBoletimPDF = gerarBoletim
  const gerarCertidaoPDF = gerarCertidao
  const gerarRescisaoPDF = gerarRescisao
  function gerarBoletoPDF() { gerarBoleto() }
  function handleCancelar() {
    navigate(-1)
  }

  return (
    <div className="page">
      <div className="card">
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, minmax(0, 1fr))', gap: 12, marginBottom: 12 }}>
          <div>
            <div style={{ color: '#6b7280', marginBottom: 4 }}>Mensalidade</div>
            <div style={{ fontSize: 18, fontWeight: 700 }}>{form.mensalidade || 'R$ 0,00'}</div>
          </div>
          <div>
            <div style={{ color: '#6b7280', marginBottom: 4 }}>Desconto</div>
            <div style={{ fontSize: 18, fontWeight: 700 }}>{form.desconto || 'R$ 0,00'}</div>
          </div>
          <div>
            <div style={{ color: '#6b7280', marginBottom: 4 }}>Valor Final</div>
            <div style={{ fontSize: 18, fontWeight: 700 }}>{form.valorFinal || form.mensalidade || 'R$ 0,00'}</div>
          </div>
          <div>
            <div style={{ color: '#6b7280', marginBottom: 4 }}>Contrato Anual</div>
            <div style={{ fontSize: 18, fontWeight: 700 }}>
              {formatBRL(parseBRLToNumber(form.valorFinal || form.mensalidade) * 12)}
            </div>
          </div>
        </div>

        {/* Barra de tipo (cores) */}
        <div className="field">
          <PaymentBars parcelas={parcelas} />
        </div>

        {/* Bloco: Tipo de Contrato até Valor Final */}
        <div className="form-grid-3" style={{ marginBottom: 12 }}>
          <div className="field">
            <label>Tipo de Contrato</label>
            <select value={form.tipo} onChange={e => setForm(prev => ({ ...prev, tipo: e.target.value }))}>
              <option value="">Selecione</option>
              {Object.keys(SIGLAS).map(k => <option key={k} value={k}>{k}</option>)}
            </select>
          </div>
          <div className="field">
            <label>Turma</label>
            <select
              value={form.turmaId}
              onChange={e => setForm(prev => ({ ...prev, turmaId: e.target.value }))}
              disabled={!form.tipo}
            >
              <option value="">{form.tipo ? 'Selecione' : 'Selecione o tipo'}</option>
              {(turmasFiltradas || []).map(t => <option key={t.id} value={t.id}>{t.id}</option>)}
            </select>
          </div>
          <div></div>
          <div className="field">
            <label>Data do Contrato</label>
            <input value={form.dataExtensoContrato} onChange={e => setForm(prev => ({ ...prev, dataExtensoContrato: maskDateBR(e.target.value) }))} />
          </div>
          <div className="field">
            <label>1º Vencimento</label>
            <input value={form.primeiroVencimento} onChange={e => setForm(prev => ({ ...prev, primeiroVencimento: maskDateBR(e.target.value) }))} />
          </div>
          <div></div>
          <div className="field">
            <label>Mensalidade</label>
            <input value={form.mensalidade} onChange={e => setForm(prev => ({ ...prev, mensalidade: e.target.value }))} />
          </div>
          <div className="field">
            <label>Desconto (R$)</label>
            <input value={form.desconto} onChange={e => setForm(prev => ({ ...prev, desconto: e.target.value }))} />
          </div>
          <div className="field">
            <label>Valor Final (R$)</label>
            <input value={form.valorFinal} onChange={e => setForm(prev => ({ ...prev, valorFinal: e.target.value }))} />
          </div>
        </div>

        <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap', marginTop: 12 }}>
          <button className="small" onClick={handleSalvar} disabled={saving || !aluno}>{saving ? 'Salvando...' : 'Salvar'}</button>
          <button className="small" onClick={handleCancelar}>Cancelar</button>
        </div>

        {/* Matérias */}
        <div className="field col-span-3" style={{ marginTop: 16 }}>
          <label>Matérias do Contrato</label>
          <div className="table-wrapper">
            <table className="list-table">
              <thead>
                <tr>
                  <th style={{ textAlign: 'center' }}>Matéria</th>
                  <th style={{ textAlign: 'center' }}>Aulas</th>
                  <th style={{ textAlign: 'center' }}>Nota</th>
                  <th style={{ textAlign: 'center' }}>Presença</th>
                  <th style={{ textAlign: 'center' }}>Situação</th>
                </tr>
              </thead>
              <tbody>
                {(form.materias || []).map((m, idx) => (
                  <tr key={idx}>
                    <td style={{ textAlign: 'center' }}>{m.nome}</td>
                    <td style={{ textAlign: 'center' }}>
                      <input style={{ width: 80, textAlign: 'center' }} disabled value={m.aulas} onChange={e => {
                        const val = Number(e.target.value || 0)
                        setForm(prev => {
                          const mats = [...prev.materias]
                          mats[idx] = { ...mats[idx], aulas: val }
                          return { ...prev, materias: mats }
                        })
                      }} />
                    </td>
                    <td style={{ textAlign: 'center' }}>
                      <input style={{ width: 80, textAlign: 'center' }} value={m.nota || ''} onChange={e => {
                        const val = e.target.value
                        setForm(prev => {
                          const mats = [...prev.materias]
                          mats[idx] = { ...mats[idx], nota: val }
                          return { ...prev, materias: mats }
                        })
                      }} />
                    </td>
                    <td style={{ textAlign: 'center' }}>
                      <input style={{ width: 80, textAlign: 'center' }} value={m.presenca || 0} onChange={e => {
                        const val = Number(e.target.value || 0)
                        setForm(prev => {
                          const mats = [...prev.materias]
                          mats[idx] = { ...mats[idx], presenca: val }
                          return { ...prev, materias: mats }
                        })
                      }} />
                    </td>
                    <td style={{ textAlign: 'center' }}>
                      {(() => {
                        const aulas = Number(m.aulas || 0)
                        const presPct = Number(m.presencaPct || 0)
                        const notaNum = Number(m.nota || 0)
                        if (aulas > 0) {
                          const okPres = presPct >= 75 || (m.presenca >= Math.round(0.75 * aulas))
                          const okNota = notaNum >= 6
                          const label = okPres && okNota ? 'Aprovado' : 'Reprovado'
                          const color = label === 'Aprovado' ? '#10b981' : '#ef4444'
                          return <span style={{ color, fontWeight: 600 }}>{label}</span>
                        }
                        return '—'
                      })()}
                    </td>
                  </tr>
                ))}
                {(form.materias || []).length === 0 && (
                  <tr><td colSpan={6} style={{ textAlign: 'center', color: '#6b7280' }}>Nenhuma matéria configurada para este tipo</td></tr>
                )}
              </tbody>
            </table>
          </div>
        </div>

        {/* Pagamentos e gráfico */}
        <div className="field col-span-3" style={{ marginTop: 16 }}>
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 16 }}>
            {/* Bloco esquerdo: lista de pagamentos */}
            <div>
              <label>Pagamentos (12 meses)</label>
              <div className="table-wrapper">
                <table className="list-table">
                  <thead>
                    <tr>
                      <th>#</th>
                      <th>Vencimento</th>
                      <th>Pagamento</th>
                      <th>Valor Base</th>
                      <th>Desconto</th>
                      <th>Atualizado</th>
                      <th>Situação</th>
                      <th>Boleto</th>
                    </tr>
                  </thead>
                  <tbody>
                    {parcelas.map((p, idx) => {
                      const vBase = p.valorBase
                      const pagamentoStr = form.pagamentos?.[idx]?.pagamento || ''
                      const st = computeParcelaStatus(p.vencimento, pagamentoStr)
                      const descontoNum = parseBRLToNumber(form.desconto || 'R$ 0,00')

                      // Atualizado: regra por situação
                      let vAtual = 0
                      if (st.label === 'Pago' || st.label === 'Aguardando') {
                        const total = Math.max(0, vBase - descontoNum)
                        vAtual = total
                      } else {
                        vAtual = computeValorAtualizado(vBase, p.vencimento, pagamentoStr) // usa Base para multa/juros
                      }

                      return (
                        <tr key={idx}>
                          <td style={{ textAlign: 'center' }}>{idx + 1}</td>
                          <td style={{ textAlign: 'center' }}>{p.vencimento}</td>
                          <td style={{ textAlign: 'center' }}>
                            <input
                              style={{ width: 110, textAlign: 'center' }}
                              placeholder="dd/mm/aaaa"
                              value={form.pagamentos?.[idx]?.pagamento || ''}
                              onChange={e => {
                                const val = maskDateBR(e.target.value)
                                setForm(prev => {
                                  const pagamentos = Array.from({ length: 12 }).map((_, i) => {
                                    const base = prev.pagamentos?.[i] || { pagamento: '', status: { label: '', color: '' } }
                                    return base
                                  })
                                  pagamentos[idx] = { ...(pagamentos[idx] || {}), pagamento: val }
                                  return { ...prev, pagamentos }
                                })
                              }}
                            />
                          </td>
                          <td style={{ textAlign: 'center' }}>{formatBRL(vBase)}</td>
                          <td style={{ textAlign: 'center' }}>{formatBRL(descontoNum)}</td>
                          <td style={{ textAlign: 'center' }}>{formatBRL(vAtual)}</td>
                          <td style={{ textAlign: 'center' }}>
                            <span style={{ color: st.color, fontWeight: 600 }}>{st.label}</span>
                          </td>
                          <td style={{ textAlign: 'center' }}>
                            <button className="small" onClick={() => gerarBoletoParcela(idx)}>Boleto</button>
                          </td>
                        </tr>
                      )
                    })}
                    {parcelas.length === 0 && (
                      <tr>
                        <td colSpan={8} style={{ textAlign: 'center', color: '#6b7280' }}>
                          Preencha 1º Vencimento e Mensalidade
                        </td>
                      </tr>
                    )}
                  </tbody>
                </table>
              </div>
            </div>

            {/* Bloco direito: gráfico (aparece apenas se 1º vencimento estiver preenchido) */}
            <div>
              {String(form.primeiroVencimento || '').trim() ? (
                <MensalidadesChart
                  data={parcelas}
                  width={520}
                  height={280}
                  style={{ width: '100%' }}
                />
              ) : (
                <div className="empty" style={{ color: '#6b7280', textAlign: 'center', padding: '12px' }}>
                  Informe o 1º vencimento para visualizar o gráfico.
                </div>
              )}
            </div>
          </div>
          <div className="field" style={{ marginTop: 12, display: 'flex', gap: 8, flexWrap: 'wrap' }}>
            <button className="small" onClick={gerarContratoPDF} disabled={!aluno}>Contrato</button>
            <button className="small" onClick={gerarExtratoPDF} disabled={!aluno || !(parcelas || []).length}>Extrato</button>
            <button className="small" onClick={gerarBoletimPDF} disabled={!aluno || !(form.materias || []).length}>Boletim</button>
            <button className="small" onClick={gerarCertidaoPDF} disabled={!aluno || !(parcelas || []).length}>Certidão</button>
            <button className="small" onClick={gerarRescisaoPDF} disabled={!aluno || !(parcelas || []).length}>Rescisão</button>
            <button className="small" onClick={() => gerarBoletoModelo12()}>Boleto</button>
          </div>
        </div>
      </div>
    </div>
  )
}