import React, { useEffect, useMemo, useState } from 'react'
import { useOutletContext } from 'react-router-dom'
import { listColaboradores, getColaborador } from '../api/colaboradoresClient'
import { listarHistoricoMes, listarTodosPorMes, listarFeriados } from '../api/pontoClient'
import { listFerias, saveFerias, deleteFerias } from '../api/feriasClient'
import { getYear, listYears } from '../api/rhClient'
import { isSuperUser } from '../api/authClient'

// ===== Utils comuns =====
function pad2(n) { return String(n).padStart(2, '0') }
function hhmmToMinutes(hhmm) {
  if (!hhmm) return 0
  const [h, m] = String(hhmm).split(':').map(Number)
  if (Number.isNaN(h) || Number.isNaN(m)) return 0
  return h * 60 + m
}
function minutesToHHMM(mins) {
  const mm = Math.max(0, mins)
  const h = Math.floor(mm / 60)
  const m = mm % 60
  return `${pad2(h)}:${pad2(m)}`
}
function isWeekend(dateISO) {
  const d = new Date(dateISO + 'T00:00:00')
  const wd = d.getDay()
  return wd === 0 || wd === 6
}
function isWorkday(dateISO, feriados) {
  return !isWeekend(dateISO) && !feriados.includes(dateISO)
}
function weekdayName(dateISO) {
  const dt = new Date(dateISO + 'T00:00:00')
  return dt.toLocaleDateString('pt-BR', { weekday: 'long' })
}
// Arredonda para 2 casas decimais (com fallback seguro)
function round2(n) {
  const v = Number(n || 0)
  if (!Number.isFinite(v)) return 0
  return Math.round(v * 100) / 100
}
function getMonthDays(ano, mes) {
  const start = new Date(Number(ano), Number(mes) - 1, 1)
  const days = []
  while (start.getMonth() === Number(mes) - 1) {
    const y = start.getFullYear()
    const m = pad2(start.getMonth() + 1)
    const d = pad2(start.getDate())
    days.push(`${y}-${m}-${d}`)
    start.setDate(start.getDate() + 1)
  }
  return days
}
function toNumberBR(v) {
  if (typeof v === 'number') return Number.isFinite(v) ? v : 0
  let s = String(v ?? '').trim()
  if (!s) return 0

  // Mantém apenas dígitos, vírgula, ponto e sinal
  s = s.replace(/[^\d.,-]/g, '')

  const hasComma = s.includes(',')
  const hasDot = s.includes('.')

  if (hasComma && hasDot) {
    // Padrão BR: ponto como milhar, vírgula como decimal
    s = s.replace(/\./g, '').replace(',', '.')
  } else if (hasComma && !hasDot) {
    // Só vírgula: trata como decimal
    s = s.replace(',', '.')
  } else if (hasDot && !hasComma) {
    // Só ponto: trata como decimal; remove pontos de milhar extras
    const lastDot = s.lastIndexOf('.')
    s = s.slice(0, lastDot).replace(/\./g, '') + s.slice(lastDot)
  }

  const n = Number(s)
  return Number.isFinite(n) ? n : 0
}

// ===== CSS + impressão HTML (mantido) =====
function commonCss(bgUrl) {
  return `
/* Full-bleed: nenhuma margem na página física */
@page { size: A4; margin: 0; }
html, body { margin: 0; font-family: Arial, sans-serif; -webkit-print-color-adjust: exact; print-color-adjust: exact; }

/* Fundo ocupa 100% da folha como cabeçalho/rodapé gráfico */
.bg {
  position: fixed;
  inset: 0;
  background: url('${bgUrl}') no-repeat center center;
  background-size: cover;
  z-index: -1;
}

/* Margens ABNT aplicadas como padding,
   repetidas em cada página com box-decoration-break */
.sheet {
  position: relative;
  padding: 4.25cm 3cm 2.25cm 3cm; /* topo, direita, baixo, esquerda */
  -webkit-box-decoration-break: clone;
  box-decoration-break: clone;
}

/* Paginação estável */
.header, .footer, .sign { page-break-inside: avoid; }
h1, h2, h3 { page-break-after: avoid; }
p, li { line-height: 1.5; widows: 3; orphans: 3; }
/* Título principal menor */
h2 { font-size: 16px; font-weight: 700; margin: 8px 0 12px; }

/* Conteúdo centralizado */
.center { text-align: center; }

/* Tabelas */
table { border-collapse: collapse; width: 100%; margin: 0 auto; }
th, td { border: 1px solid #555; padding: 6px; font-size: 10px; }
.faltou { color: red; }
.extras { color: green; }

/* Coletivo: uma página por colaborador */
.colab-block { page-break-after: always; }
.colab-block:last-child { page-break-after: auto; }
  `
}
function openHtml(html) {
  const w = window.open('', '_blank')
  w.document.write(html)
  w.document.close()
  w.focus()
}

// ===== Persistência de Contracheque (localStorage) =====
// Estrutura: { [key]: { ano, mes, matricula, itens, meta, createdAt } }
// key = `${ano}-${pad2(mes)}#${matricula}`
const CC_KEY = 'contracheques_db'
function ccLsGet() {
  try {
    const raw = localStorage.getItem(CC_KEY)
    const json = raw ? JSON.parse(raw) : {}
    // Migração: se o storage estiver em formato array, converter para objeto-mapa
    if (Array.isArray(json)) {
      const obj = {}
      for (const rec of json) {
        if (!rec) continue
        const k = ccKey(rec?.ano, rec?.mes, rec?.matricula) || String(Math.random())
        obj[k] = rec
      }
      ccLsSet(obj)
      return obj
    }
    return typeof json === 'object' && json ? json : {}
  } catch { return {} }
}
function ccLsSet(db) {
  try {
    localStorage.setItem(CC_KEY, JSON.stringify(db || {}))
    return true
  } catch (err) {
    console.error('Falha ao salvar contracheques_db:', err)
    return false
  }
}
function ccKey(ano, mes, matricula) {
  return `${ano}-${pad2(mes)}#${matricula}`
}

// ===== Fallback IndexedDB =====
function idbOpen() {
  return new Promise((resolve, reject) => {
    const req = window.indexedDB.open('contracheques_db', 1)
    req.onupgradeneeded = (e) => {
      const db = e.target.result
      if (!db.objectStoreNames.contains('records')) {
        db.createObjectStore('records', { keyPath: 'key' })
      }
    }
    req.onsuccess = () => resolve(req.result)
    req.onerror = () => reject(req.error)
  })
}
async function idbPut(rec) {
  const db = await idbOpen()
  return new Promise((resolve, reject) => {
    const tx = db.transaction('records', 'readwrite')
    tx.oncomplete = () => resolve(true)
    tx.onerror = () => reject(tx.error)
    tx.objectStore('records').put(rec)
  })
}
async function idbGetOne(key) {
  const db = await idbOpen()
  return new Promise((resolve, reject) => {
    const tx = db.transaction('records', 'readonly')
    tx.onerror = () => reject(tx.error)
    const req = tx.objectStore('records').get(key)
    req.onsuccess = () => resolve(req.result || null)
    req.onerror = () => reject(req.error)
  })
}
async function idbGetAll() {
  const db = await idbOpen()
  return new Promise((resolve, reject) => {
    const tx = db.transaction('records', 'readonly')
    tx.onerror = () => reject(tx.error)
    const req = tx.objectStore('records').getAll()
    req.onsuccess = () => resolve(req.result || [])
    req.onerror = () => reject(req.error)
  })
}
async function idbDelete(key) {
  const db = await idbOpen()
  return new Promise((resolve, reject) => {
    const tx = db.transaction('records', 'readwrite')
    tx.oncomplete = () => resolve(true)
    tx.onerror = () => reject(tx.error)
    tx.objectStore('records').delete(key)
  })
}
async function idbClear() {
  const db = await idbOpen()
  return new Promise((resolve, reject) => {
    const tx = db.transaction('records', 'readwrite')
    tx.oncomplete = () => resolve(true)
    tx.onerror = () => reject(tx.error)
    tx.objectStore('records').clear()
  })
}

// ===== Wrappers assíncronos com fallback =====
async function saveContrachequeAsync({ ano, mes, matricula, itens, meta }) {
  const key = ccKey(ano, mes, matricula)
  const rec = { key, ano, mes, matricula, itens: { ...itens }, meta: { ...meta }, createdAt: new Date().toISOString() }
  // Persistir diretamente no IndexedDB para evitar exceder o localStorage
  try {
    await idbPut(rec)
    return { ok: true, backend: 'indexedDB' }
  } catch (err) {
    console.error('IndexedDB falhou ao salvar:', err)
    // Último recurso: tentar cachear no localStorage com purge
    const db = ccLsGet()
    db[key] = rec
    const { ok } = ccTrySetWithPurge(db)
    return { ok, backend: ok ? 'localStorage' : undefined }
  }
}
async function listContrachequesSalvosAsync() {
  // Preferir IndexedDB; se vazio, cair para localStorage
  let arr = []
  try {
    arr = await idbGetAll()
  } catch {
    arr = []
  }
  if (!arr.length) {
    const db = ccLsGet()
    arr = Object.values(db || {})
  }
  return (arr || [])
    .filter(r => r && r.ano && r.mes && r.matricula)
    .sort((a, b) => {
      const da = new Date(a.createdAt || 0).getTime()
      const dbt = new Date(b.createdAt || 0).getTime()
      const ymA = (Number(a.ano) || 0) * 100 + (Number(a.mes) || 0)
      const ymB = (Number(b.ano) || 0) * 100 + (Number(b.mes) || 0)
      if (ymA !== ymB) return ymB - ymA
      return dbt - da
    })
}
async function loadContrachequeAny(ano, mes, matricula) {
  const key = ccKey(ano, mes, matricula)
  // Preferir IndexedDB primeiro
  try {
    const rec = await idbGetOne(key)
    if (rec) return rec
  } catch {}
  // Fallback para localStorage
  const db = ccLsGet()
  if (db[key]) return db[key]
  return null
}
async function deleteContrachequeAsync(ano, mes, matricula) {
  const key = ccKey(ano, mes, matricula)
  // Remove de LS
  const db = ccLsGet()
  if (db[key]) { delete db[key]; ccLsSet(db) }
  // Remove de IDB
  try { await idbDelete(key) } catch {}
}
async function clearContrachequesAsync() {
  try { localStorage.removeItem(CC_KEY) } catch {}
  try { await idbClear() } catch {}
}

// Tenta salvar; se quota excedida, remove registros antigos até caber
function ccTrySetWithPurge(db) {
  let ok = ccLsSet(db)
  if (ok) return { ok: true, purged: 0 }

  let entries = Object.entries(db || {})
  // ordenar por mais antigo primeiro
  entries.sort((a, b) => new Date(a[1]?.createdAt || 0) - new Date(b[1]?.createdAt || 0))

  let purged = 0
  while (!ok && entries.length > 0) {
    const remove = Math.max(1, Math.ceil(entries.length * 0.1)) // remove 10% ou 1
    entries.splice(0, remove)
    const shrunk = Object.fromEntries(entries)
    ok = ccLsSet(shrunk)
    purged += remove
  }
  return { ok, purged }
}

function deleteContracheque(ano, mes, matricula) {
  const db = ccLsGet()
  const key = ccKey(ano, mes, matricula)
  delete db[key]
  ccLsSet(db)
}

function clearContracheques() {
  try { localStorage.removeItem(CC_KEY) } catch {}
}

function saveContracheque({ ano, mes, matricula, itens, meta }) {
  const db = ccLsGet()
  const key = ccKey(ano, mes, matricula)
  db[key] = {
    ano, mes, matricula,
    itens: { ...itens },
    meta: { ...meta },
    createdAt: new Date().toISOString()
  }
  const res = ccTrySetWithPurge(db)
  return res
}
function loadContracheque(ano, mes, matricula) {
  const db = ccLsGet()
  const rec = db[ccKey(ano, mes, matricula)]
  return rec || null
}

export default function RelatoriosPage() {
  // Helpers: comparação por mês/ano e férias no próximo mês
  function brToYearMonth(str) {
    const m = String(str || '').match(/(\d{2})\/(\d{2})\/(\d{4})/)
    return m ? `${m[3]}-${m[2]}` : null
  }
  function isoToYearMonth(iso) {
    const m = String(iso || '').match(/(\d{4})-(\d{2})-(\d{2})/)
    return m ? `${m[1]}-${m[2]}` : null
  }
  function ymKey(ano, mes) {
    return `${String(ano).padStart(4,'0')}-${String(mes).padStart(2,'0')}`
  }
  function nextMonth(ano, mes) {
    const nm = mes + 1 > 12 ? 1 : mes + 1
    const na = mes + 1 > 12 ? ano + 1 : ano
    return { ano: na, mes: nm }
  }
  function isWithinEmploymentPeriod(colab, ano, mes) {
    const admYM = brToYearMonth(colab?.admissao)
    const resYM = brToYearMonth(colab?.rescisao)
    const target = ymKey(ano, mes)
    if (admYM && target < admYM) return false
    if (resYM && target > resYM) return false
    return true
  }
  async function getFeriasNextMonthRem(colabMatricula, ano, mes, salarioBase, rhYear) {
    try {
      const list = await listFerias(colabMatricula)
      const { ano: na, mes: nm } = nextMonth(ano, mes)
      const nextYM = ymKey(na, nm)
      const match = (Array.isArray(list) ? list : []).find(f => isoToYearMonth(f.inicioISO) === nextYM)
      if (!match) return { feriasRemuneracao: 0, feriasUmTerco: 0 }

      const feriasPct = Number(String(rhYear?.adicionais?.feriasPct || '33.3333').replace(',', '.')) / 100
      const umTercoVal = round2((salarioBase || 0) * (feriasPct > 0 ? feriasPct : (1/3)))
      const remunVal = round2(salarioBase || 0)
      return { feriasRemuneracao: remunVal, feriasUmTerco: umTercoVal }
    } catch {
      return { feriasRemuneracao: 0, feriasUmTerco: 0 }
    }
  }

  const { user } = useOutletContext() || {}
  const isSuper = isSuperUser(user)
  const isNivel1 = user?.role === 'nivel1'
  const isNivel2 = user?.role === 'nivel2'
  const isNivel3 = user?.role === 'nivel3'
  const now = new Date()

  // Excluir administradores específicos dos selects de matrícula
  const EXCLUDED_LOGINS = new Set(['administrador.tyrfing'])
  function isExcludedLogin(c) {
    return EXCLUDED_LOGINS.has(String(c?.login || '').toLowerCase())
  }

  // Estados base — declarar antes de qualquer uso em effects/JSX
  const [statusCC, setStatusCC] = useState({ source: 'atual', loadedAt: null })
  const [tab, setTab] = useState('ponto') // 'ponto' | 'contracheque' | 'ferias' | 'cc-salvos'
  const [colabs, setColabs] = useState([])
  const [feriados, setFeriados] = useState([])

  // Estado da listagem de contracheques salvos (usa statusCC/tab)
  const [savedList, setSavedList] = useState([])
  useEffect(() => {
    ;(async () => {
      if (tab === 'cc-salvos') {
        const list = await listContrachequesSalvosAsync()
        setSavedList(Array.isArray(list) ? list : [])
      }
    })()
  }, [tab, statusCC.source])

  // Barra de pesquisa e filtro da lista de contracheques salvos
  const [ccSavedQ, setCcSavedQ] = useState('')
  const savedListMineFiltered = useMemo(() => {
    const q = (ccSavedQ || '').toLowerCase()
    return (savedList || []).filter(rec => {
      const periodo = `${String(rec.mes).padStart(2, '0')}/${rec.ano}`
      const base = `${periodo} ${rec.matricula} ${rec.meta?.nome || ''}`.toLowerCase()
      const matchesSearch = base.includes(q)
      const matchesUser = isSuper ? true : String(rec.matricula) === String(user?.matricula || '')
      return matchesSearch && matchesUser
    })
  }, [savedList, ccSavedQ, isSuper, user?.matricula])

  useEffect(() => {
    ;(async () => {
      try {
        const [cs, fer, anos] = await Promise.all([listColaboradores(), listarFeriados(), listYears()])
        setColabs(Array.isArray(cs) ? cs.filter(c => !isExcludedLogin(c)) : [])
        setFeriados(Array.isArray(fer) ? fer : [])
        setRhYears(Array.isArray(anos) ? anos : [])
      } catch (err) {
        console.error(err)
        alert('Falha ao carregar dados iniciais de relatórios.')
      }
    })()
  }, [])

  // Inicializar a base no primeiro uso
  useEffect(() => {
    try {
      if (!localStorage.getItem(CC_KEY)) ccLsSet({})
    } catch (err) {
      console.error('localStorage indisponível:', err)
    }
  }, [])

  // Auto-seleção de matrícula (guarda para colabs não carregado)
  useEffect(() => {
    if (!Array.isArray(colabs) || colabs.length === 0) return
    // lógica existente de seleção: prioriza user.matricula; senão primeira da lista
    const byMat = (user?.matricula && colabs.find(c => String(c.matricula) === String(user.matricula)))?.matricula
    const byLogin = (user?.username && colabs.find(c => String(c.login || '').toLowerCase() === String(user.username).toLowerCase()))?.matricula
    const first = colabs[0]?.matricula || ''
    const preferida = byMat || byLogin || first

    if (!selMatriculaPonto && preferida) setSelMatriculaPonto(preferida)
    if (!selMatriculaPg && preferida) setSelMatriculaPg(preferida)
  }, [colabs, user])

  // ====== Aba: Ponto ======
  const [anoPonto, setAnoPonto] = useState(now.getFullYear())
  const [mesPonto, setMesPonto] = useState(now.getMonth() + 1)
  const [selMatriculaPonto, setSelMatriculaPonto] = useState('')
  const [historicoPonto, setHistoricoPonto] = useState([])
  const [todosMes, setTodosMes] = useState({})

  useEffect(() => {
    ;(async () => {
      if (selMatriculaPonto) {
        const list = await listarHistoricoMes({ matricula: selMatriculaPonto, ano: anoPonto, mes: mesPonto })
        setHistoricoPonto(Array.isArray(list) ? list : [])
        setTodosMes({})
      } else {
        const map = await listarTodosPorMes({ ano: anoPonto, mes: mesPonto })
        setTodosMes(typeof map === 'object' && map ? map : {})
        setHistoricoPonto([])
      }
    })()
  }, [selMatriculaPonto, anoPonto, mesPonto])

  function calcularDia(dia) {
    const entrada = hhmmToMinutes(dia.entrada)
    const saidaIntervalo = hhmmToMinutes(dia.saida_intervalo)
    const retornoIntervalo = hhmmToMinutes(dia.retorno_intervalo)
    const saida = hhmmToMinutes(dia.saida)
    const intervalo = (retornoIntervalo && saidaIntervalo) ? Math.max(0, retornoIntervalo - saidaIntervalo) : 0
    const worked = (entrada && saida) ? Math.max(0, saida - entrada - intervalo) : 0
    const jornada = isWorkday(dia.data, feriados) ? hhmmToMinutes('08:00') : 0
    const extras = isWorkday(dia.data, feriados) ? Math.max(0, worked - jornada) : 0
    return { horasTrabalhadas: minutesToHHMM(worked), horasExtras: minutesToHHMM(extras) }
  }

  // Impressão do Ponto (mantido)
  function imprimirPontoIndividual() {
    if (!selMatriculaPonto) return
    const colab = colabs.find(c => c.matricula === selMatriculaPonto) || { nome: selMatriculaPonto }
    const histMap = new Map((historicoPonto || []).map(d => [d.data, d]))
    const dias = getMonthDays(anoPonto, mesPonto).map(dateISO => {
      const base = histMap.get(dateISO) || {
        data: dateISO,
        entrada: '',
        saidaIntervalo: '',
        retornoIntervalo: '',
        saida: ''
      }
      const calc = calcularDia({ ...base, data: dateISO })
      return { ...base, ...calc }
    })

    const bg = '/assets/images/Huargos-fundo.jpg'
    const html = `
<!doctype html><html><head><meta charset="utf-8" />
<title>Ponto - ${colab?.nome} ${pad2(mesPonto)}/${anoPonto}</title>
<style>${commonCss(bg)}</style></head>
<body>
  <div class="bg"></div>
  <div class="sheet center">
    <h2>${colab?.nome} - ${pad2(mesPonto)}/${anoPonto}</h2>
    <table>
      <thead>
        <tr><th>Data</th><th>Dia</th><th>Feriado</th><th>Entrada</th><th>Intervalo</th><th>Retorno</th><th>Saída</th><th>Horas</th><th>Extras</th></tr>
      </thead>
      <tbody>
        ${dias.map(d => {
          const faltou = isWorkday(d.data, feriados) && d.horasTrabalhadas === '00:00'
          const extras = d.horasExtras !== '00:00'
          const clsHoras = faltou ? 'faltou' : ''
          const clsExtras = extras ? 'extras' : ''
          const ehFeriado = feriados.includes(d.data) ? 'Sim' : 'Não'
          return `<tr>
            <td>${d.data}</td>
            <td>${weekdayName(d.data)}</td>
            <td>${ehFeriado}</td>
            <td>${d.entrada || ''}</td>
            <td>${d.saida_intervalo || ''}</td>
            <td>${d.retorno_intervalo || ''}</td>
            <td>${d.saida || ''}</td>
            <td class="${clsHoras}">${d.horasTrabalhadas}</td>
            <td class="${clsExtras}">${d.horasExtras}</td>
          </tr>`
        }).join('')}
      </tbody>
    </table>
  </div>
</body></html>`
    openHtml(html)
  }

  function imprimirPontoColetivo() {
    const bg = '/assets/images/Huargos-fundo.jpg'
    const matriculas = Object.keys(todosMes || {})
    const html = `
<!doctype html><html><head><meta charset="utf-8" />
<title>Ponto - Coletivo ${pad2(mesPonto)}/${anoPonto}</title>
<style>${commonCss(bg)}</style></head>
<body>
  <div class="bg"></div>
  ${matriculas.map(matricula => {
    const colab = colabs.find(c => c.matricula === matricula) || { nome: matricula }
    const hist = (todosMes[matricula] || [])
    const histMap = new Map(hist.map(d => [d.data, d]))
    const dias = getMonthDays(anoPonto, mesPonto).map(dateISO => {
      const base = histMap.get(dateISO) || {
        data: dateISO,
        entrada: '',
        saidaIntervalo: '',
        retornoIntervalo: '',
        saida: ''
      }
      const calc = calcularDia({ ...base, data: dateISO })
      return { ...base, ...calc }
    })
    return `<div class="sheet colab-block center">
      <h3>${colab?.nome} - ${pad2(mesPonto)}/${anoPonto}</h3>
      <table>
        <thead>
          <tr><th>Data</th><th>Dia</th><th>Feriado</th><th>Entrada</th><th>Intervalo</th><th>Retorno</th><th>Saída</th><th>Horas</th><th>Extras</th></tr>
        </thead>
        <tbody>
          ${dias.map(d => {
            const faltou = isWorkday(d.data, feriados) && d.horasTrabalhadas === '00:00'
            const extras = d.horasExtras !== '00:00'
            const clsHoras = faltou ? 'faltou' : ''
            const clsExtras = extras ? 'extras' : ''
            const ehFeriado = feriados.includes(d.data) ? 'Sim' : 'Não'
            return `<tr>
              <td>${d.data}</td>
              <td>${weekdayName(d.data)}</td>
              <td>${ehFeriado}</td>
              <td>${d.entrada || ''}</td>
              <td>${d.saida_intervalo || ''}</td>
              <td>${d.retorno_intervalo || ''}</td>
              <td>${d.saida || ''}</td>
              <td class="${clsHoras}">${d.horasTrabalhadas}</td>
              <td class="${clsExtras}">${d.horasExtras}</td>
            </tr>`
          }).join('')}
        </tbody>
      </table>
    </div>`
  }).join('')}
</body></html>`
    openHtml(html)
  }

  // ====== Aba: Contracheque ======
  const [anoPg, setAnoPg] = useState(now.getFullYear())
  const [mesPg, setMesPg] = useState(now.getMonth() + 1)
  const [selMatriculaPg, setSelMatriculaPg] = useState('')
  const [colabPg, setColabPg] = useState(null)

  // Período para geração em lote
  const [mesIniPg, setMesIniPg] = useState(now.getMonth() + 1)
  const [anoIniPg, setAnoIniPg] = useState(now.getFullYear())
  const [mesFimPg, setMesFimPg] = useState(now.getMonth() + 1)
  const [anoFimPg, setAnoFimPg] = useState(now.getFullYear())
  const [gerandoPeriodo, setGerandoPeriodo] = useState(false)

  // Estado dos itens (11 campos)
  const [ajustes, setAjustes] = useState({
    salarioBase: 0,
    horasExtras: 0,
    insalubridade: 0,
    periculosidade: 0,
    salarioFamilia: 0,
    valeTransporte: 0,
    valeAlimentacao: 0,
    descontoHoras: 0,
    inss: 0,
    irrf: 0,
    pensaoAlimenticia: 0,
    // Campos de depuração IRRF
    irrfBase: 0,
    irrfAliq: 0,
    irrfDed: 0,
  })
  // Defaults e normalização de itens do contracheque
  const ajustesDefaults = {
    salarioBase: 0,
    horasExtras: 0,
    insalubridade: 0,
    periculosidade: 0,
    salarioFamilia: 0,
    valeTransporte: 0,
    valeAlimentacao: 0,
    descontoHoras: 0,
    inss: 0,
    irrf: 0,
    pensaoAlimenticia: 0,
    irrfBase: 0,
    irrfAliq: 0,
    irrfDed: 0,
  }
  function normalizeAjustes(itens) {
    const obj = { ...ajustesDefaults, ...(itens || {}) }
    for (const k of Object.keys(ajustesDefaults)) {
      const v = obj[k]
      obj[k] = typeof v === 'number' ? v : Number(v || 0)
    }
    return obj
  }
  
  const [rhYears, setRhYears] = useState([])
  useEffect(() => {
    ;(async () => {
      try {
        const anos = await listYears()
        setRhYears(Array.isArray(anos) ? anos : [])
      } catch {
        setRhYears([])
      }
    })()
  }, [])

  // Derivar rhAno pelo ano selecionado; se inexistente, usar o último disponível
  const rhAno = useMemo(() => {
    if (!Array.isArray(rhYears) || rhYears.length === 0) return null
    const match = rhYears.find(y => String(y.ano) === String(anoPg))
    if (match) return match
    return [...rhYears].sort((a, b) => Number(b.ano || 0) - Number(a.ano || 0))[0] || null
  }, [rhYears, anoPg])

  // Percentual do cargo (por texto) a partir do rhAno
  function cargoPercentFromRhAno(cargo, rh) {
    const cm = (rh && rh.cargos) || {}
    const toPct = (v) => Number(String(v || 0).replace(',', '.')) || 0
    const k = String(cargo || '').toLowerCase()
    if (k.includes('líder') || k.includes('lider')) return toPct(cm.liderPct) || 100
    if (k.includes('diretor')) return toPct(cm.diretorPct) || 100
    if (k.includes('assistente')) return toPct(cm.assistentePct) || 100
    return toPct(cm.colaboradorPct) || 100
  }

  // Carregar registro salvo se existir; senão calcular pelos dados atuais (colaborador + rh + ponto)
  useEffect(() => {
    ;(async () => {
      if (!selMatriculaPg) { setColabPg(null); return }
      const saved = await loadContrachequeAny(anoPg, mesPg, selMatriculaPg)
      const colab = await getColaborador(selMatriculaPg)
      setColabPg(colab || null)

      if (saved && saved.itens) {
        setAjustes(normalizeAjustes(saved.itens))
        setStatusCC({ source: 'salvo', loadedAt: saved.createdAt || new Date().toISOString() })
        return
      }

      if (!colab) return

      // Validação: mês/ano dentro do período do colaborador
      if (!isWithinEmploymentPeriod(colab, anoPg, mesPg)) {
        setStatusCC({ source: 'atual', loadedAt: null })
        setAjustes(normalizeAjustes({}))
        alert('Este mês/ano não está dentro do período de admissão/rescisão do colaborador.')
        return
      }

      // Salário Base: preferir RH (salário mínimo x % cargo); se cargos não configurados, cair para salarioAtual
      let salarioBase = 0
      if (rhAno) {
        const salarioMinimo = toNumberBR(rhAno?.salarioMinimo)
        const cargoPct = cargoPercentFromRhAno(colab.cargo, rhAno) // retorna 0 se não configurado
        const tentativa = salarioMinimo * (cargoPct / 100)
        salarioBase = tentativa > 0 ? tentativa : toNumberBR(colab.salarioAtual)
      } else {
        salarioBase = toNumberBR(colab.salarioAtual)
      }

      // Salário Família
      const salarioFamilia = String(colab.salarioFamilia || '').toLowerCase() === 'sim'
        ? toNumberBR(colab.salarioFamiliaValor)
        : 0

      // Insalubridade/Periculosidade
      let insalubridade = 0
      let periculosidade = 0
      if (rhAno) {
        const insRules = rhAno?.insalubridade || {}
        const insSel = String(colab.insalubridade || 'nenhuma').toLowerCase()
        const insPct = Number(String(
          insSel === 'minimo' ? insRules.minimoPct
          : insSel === 'medio' ? insRules.medioPct
          : insSel === 'maximo' ? insRules.maximoPct
          : 0
        ).replace(',', '.')) / 100
        insalubridade = salarioBase * (insPct > 0 ? insPct : 0)

        const pericPct = Number(String(rhAno?.adicionais?.periculosidadePct || 0).replace(',', '.')) / 100
        periculosidade = String(colab.periculosidade || '').toLowerCase() === 'sim'
          ? (salarioBase * (pericPct > 0 ? pericPct : 0)) : 0
      }

      const pensaoAlimenticia = toNumberBR(colab.pensaoAlimenticia)

      // Férias (adiantamento no mês anterior ao início)
      const { feriasRemuneracao, feriasUmTerco } = await getFeriasNextMonthRem(selMatriculaPg, anoPg, mesPg, salarioBase, rhAno)

      // VT/VA calculados por dias trabalhados no efeito seguinte
      setAjustes(prev => normalizeAjustes({
        ...prev,
        salarioBase,
        salarioFamilia,
        insalubridade,
        periculosidade,
        pensaoAlimenticia,
        valeTransporte: 0,
        valeAlimentacao: 0,
        feriasRemuneracao,
        feriasUmTerco,
      }))
      setStatusCC({ source: 'atual', loadedAt: null })
    })()
  }, [selMatriculaPg, rhAno, anoPg, mesPg, feriados])

  // HE/Desconto por ponto + VT/VA por dias trabalhados — apenas quando fonte for "atual"
  useEffect(() => {
    (async () => {
      if (!selMatriculaPg || statusCC.source === 'salvo') return
      const hist = await listarHistoricoMes({ matricula: selMatriculaPg, ano: anoPg, mes: mesPg })
      const days = getMonthDays(anoPg, mesPg)
      const map = new Map((hist || []).map(d => [d.data, d]))
  
      let extrasMin = 0
      let deficitMin = 0
      let diasTrabalhadosCount = 0
  
      for (const dateISO of days) {
        const base = map.get(dateISO) || { data: dateISO, entrada: '', saidaIntervalo: '', retornoIntervalo: '', saida: '' }
        const calc = calcularDia({ ...base, data: dateISO })
        const workedMin = hhmmToMinutes(calc.horasTrabalhadas)
        const extraMin = hhmmToMinutes(calc.horasExtras)
        const jornadaMin = isWorkday(dateISO, feriados) ? hhmmToMinutes('08:00') : 0
  
        if (workedMin > 0) diasTrabalhadosCount += 1
        if (extraMin > 0) extrasMin += extraMin
        const missing = Math.max(0, jornadaMin - workedMin)
        deficitMin += missing
      }
  
      const salarioBase = ajustes.salarioBase
      const hourly = salarioBase > 0 ? (salarioBase / 220) : 0
      const horasExtrasVal = hourly * (extrasMin / 60) * 1.5
      const descontoHorasVal = hourly * (deficitMin / 60)
  
      // VA por dia trabalhado
      const vaPerDia = toNumberBR(rhAno?.beneficios?.valeAlimentacao)
      const vaVal = String(colabPg?.vaSimNao || '').toLowerCase() === 'sim' ? (vaPerDia * diasTrabalhadosCount) : 0
  
      // VT por dia trabalhado, com regra: VT bruto − 6% do salário base
      const vtPerDia = toNumberBR(rhAno?.beneficios?.valeTransporte)
      const vtQtd = Number(colabPg?.vtQuantidade || 0)
      const vtBruto = vtPerDia * diasTrabalhadosCount * vtQtd
      const vtVal = Math.max(0, vtBruto - (0.06 * (ajustes.salarioBase || 0)))
  
      setAjustes(prev => ({
        ...prev,
        horasExtras: horasExtrasVal,
        descontoHoras: descontoHorasVal,
        valeTransporte: vtVal,
        valeAlimentacao: vaVal
      }))
    })()
  }, [selMatriculaPg, anoPg, mesPg, feriados, ajustes.salarioBase, statusCC.source, rhAno, colabPg])

  // INSS progressivo e IRRF por faixa — arredondados em 2 casas e apenas quando fonte for "atual"
  useEffect(() => {
    if (!selMatriculaPg || !rhAno || statusCC.source === 'salvo') return

  const baseProventos = (
    (ajustes.salarioBase || 0) +
    (ajustes.horasExtras || 0) +
    (ajustes.insalubridade || 0) +
    (ajustes.periculosidade || 0) +
    (ajustes.feriasRemuneracao || 0) +       // NOVO: férias (salário)
    (ajustes.feriasUmTerco || 0)             // NOVO: férias (1/3)
    - (ajustes.descontoHoras || 0)
  )

    const inssFaixas = Array.isArray(rhAno?.inssFaixas) ? [...rhAno.inssFaixas] : []
    inssFaixas.sort((a, b) => Number(a.minimo || 0) - Number(b.minimo || 0))
    function calcINSSProgressivo(valor) {
      if (!valor || !inssFaixas.length) return 0
      let restante = valor
      let total = 0
      for (const fx of inssFaixas) {
        const min = Number(fx.minimo || 0)
        const max = Number(fx.maximo || 0)
        const pct = Number(String(fx.percentual || '0').replace(',', '.')) / 100
        if (restante <= 0 || pct <= 0) continue
        const tetoFaixa = max > 0 ? Math.max(0, Math.min(restante, max - min)) : Math.max(0, restante)
        const parcela = Math.max(0, tetoFaixa)
        total += parcela * pct
        restante -= parcela
      }
      return Math.max(0, total)
    }
    const inssVal = calcINSSProgressivo(baseProventos)

    function calcIRRF(valorBase) {
      const faixas = Array.isArray(rhAno?.irrfFaixas) ? rhAno.irrfFaixas : []
      if (!valorBase || !faixas.length) return { irrf: 0, baseIrrf: 0, aliq: 0, ded: 0 }

      const descontoDep = toNumberBR(rhAno?.descontos?.descontoIrrfDependente)
      const depCount = Number(colabPg?.dependentes || 0)

      const baseIrrf = Math.max(0,
        valorBase
        - inssVal
        - (ajustes.pensaoAlimenticia || 0)
        - (descontoDep * depCount)
      )

      const f = faixas.find(fx => {
        const min = Number(fx.minimo || 0)
        const max = Number(fx.maximo || 0)
        return baseIrrf >= min && (max === 0 || baseIrrf <= max)
      })
      if (!f) return { irrf: 0, baseIrrf, aliq: 0, ded: 0 }

      const aliq = Number(String(f.faixa || '0').replace('%', '').replace(',', '.')) / 100
      const ded = Number(f.desconto || 0)
      const irrf = Math.max(0, baseIrrf * (aliq > 0 ? aliq : 0) - ded)
      return { irrf, baseIrrf, aliq, ded }
    }

    const { irrf, baseIrrf, aliq, ded } = calcIRRF(baseProventos)

    setAjustes(prev => ({
      ...prev,
      // Só atualiza INSS/IRRF finais quando fonte for 'atual'
      inss: statusCC.source === 'atual' ? round2(inssVal) : prev.inss,
      irrf: statusCC.source === 'atual' ? round2(irrf) : prev.irrf,
      // Atualiza sempre os campos de debug
      irrfBase: round2(baseIrrf),
      irrfAliq: aliq,
      irrfDed: round2(ded),
    }))
  }, [
    selMatriculaPg, rhAno, statusCC.source,
    ajustes.salarioBase, ajustes.horasExtras, ajustes.insalubridade, ajustes.periculosidade,
    ajustes.descontoHoras, ajustes.pensaoAlimenticia,
    ajustes.feriasRemuneracao, ajustes.feriasUmTerco,   // NOVO: observar mudanças em férias
    colabPg
])

  async function salvarRegistroCC() {
    if (!selMatriculaPg) { alert('Selecione uma matrícula'); return }
    const colab = colabPg || await getColaborador(selMatriculaPg)
    if (!isWithinEmploymentPeriod(colab, anoPg, mesPg)) {
      alert('Mês/ano fora do período de admissão/rescisão do colaborador. Operação cancelada.')
      return
    }
    const meta = {
      fonte: statusCC.source,
      anoPg, mesPg,
      rhAnoRef: rhAno?.ano,
      cargo: colab?.cargo,
      nome: colab?.nome || selMatriculaPg,
    }
    const res = await saveContrachequeAsync({ ano: anoPg, mes: mesPg, matricula: selMatriculaPg, itens: ajustes, meta })
    if (!res.ok) {
      alert('Falha ao salvar. Verifique permissões do navegador para armazenamento local.')
      return
    }
    setStatusCC(prev => ({ ...prev, source: 'salvo', loadedAt: new Date().toISOString() }))
    const list = await listContrachequesSalvosAsync()
    setSavedList(Array.isArray(list) ? list : [])
    alert('Contracheque salvo com sucesso.')
  }
  function usarDadosAtuais() {
    setStatusCC({ source: 'atual', loadedAt: null })
  }

  // Iterar meses do período (inclusive)
  function* iterateMonths(aIni, mIni, aFim, mFim) {
    let a = Number(aIni), m = Number(mIni)
    const endKey = `${String(aFim).padStart(4,'0')}-${String(mFim).padStart(2,'0')}`
    while (true) {
      yield { ano: a, mes: m }
      if (`${String(a).padStart(4,'0')}-${String(m).padStart(2,'0')}` === endKey) break
      m += 1
      if (m > 12) { m = 1; a += 1 }
    }
  }

  // Cálculo INSS progressivo (reaproveita formato de faixas do rhYear)
  function calcINSSProgressivo(valor, inssFaixas) {
    if (!valor || !Array.isArray(inssFaixas) || inssFaixas.length === 0) return 0
    const faixas = [...inssFaixas].sort((a, b) => Number(a.minimo || 0) - Number(b.minimo || 0))
    let restante = valor
    let total = 0
    for (const fx of faixas) {
      const min = Number(fx.minimo || 0)
      const max = Number(fx.maximo || 0)
      const pct = Number(String(fx.percentual || '0').replace(',', '.')) / 100
      if (restante <= 0 || pct <= 0) continue
      const tetoFaixa = max > 0 ? Math.max(0, Math.min(restante, max - min)) : Math.max(0, restante)
      const parcela = Math.max(0, tetoFaixa)
      total += parcela * pct
      restante -= parcela
    }
    return Math.max(0, total)
  }

  // Cálculo IRRF com dependentes e pensão
  function calcIRRF(baseProventos, rhYear, ajustes, colab) {
    const faixas = Array.isArray(rhYear?.irrfFaixas) ? rhYear.irrfFaixas : []
    if (!baseProventos || faixas.length === 0) return { irrf: 0, baseIrrf: 0, aliq: 0, ded: 0 }

    const descontoDep = toNumberBR(rhYear?.descontos?.descontoIrrfDependente)
    const depCount = Number(colab?.dependentes || 0)
    const inssVal = calcINSSProgressivo(baseProventos, rhYear?.inssFaixas || [])
    const baseIrrf = Math.max(0,
      baseProventos
      - inssVal
      - (ajustes.pensaoAlimenticia || 0)
      - (descontoDep * depCount)
    )

    const f = faixas.find(fx => {
      const min = Number(fx.minimo || 0)
      const max = Number(fx.maximo || 0)
      return baseIrrf >= min && (max === 0 || baseIrrf <= max)
    })
    if (!f) return { irrf: 0, baseIrrf, aliq: 0, ded: 0 }

    const aliq = Number(String(f.faixa || '0').replace('%', '').replace(',', '.')) / 100
    const ded = Number(f.desconto || 0)
    const irrf = Math.max(0, baseIrrf * (aliq > 0 ? aliq : 0) - ded)
    return { irrf, baseIrrf, aliq, ded, inssVal }
  }

  async function gerarContrachequesPeriodo() {
    // Validações básicas
    const mIni = Number(mesIniPg) || 1
    const aIni = Number(anoIniPg) || now.getFullYear()
    const mFim = Number(mesFimPg) || mIni
    const aFim = Number(anoFimPg) || aIni
    if (aIni < 1900 || aFim < 1900 || mIni < 1 || mIni > 12 || mFim < 1 || mFim > 12) {
      alert('Período inválido. Verifique mês/ano.')
      return
    }
    // Compara cronologicamente
    const startKey = `${String(aIni).padStart(4,'0')}-${String(mIni).padStart(2,'0')}`
    const endKey = `${String(aFim).padStart(4,'0')}-${String(mFim).padStart(2,'0')}`
    if (startKey > endKey) {
      alert('Período inválido: início é após o fim.')
      return
    }

    const ativos = (colabs || []).filter(c => String(c.status || 'Ativo').toLowerCase() === 'ativo')
    if (ativos.length === 0) {
      alert('Nenhum colaborador ativo encontrado.')
      return
    }

    const totalMeses = (() => {
      let count = 0
      for (const _ of iterateMonths(aIni, mIni, aFim, mFim)) count++
      return count
    })()
    const ok = window.confirm(`Gerar contracheques de ${String(mIni).padStart(2,'0')}/${aIni} até ${String(mFim).padStart(2,'0')}/${aFim} para ${ativos.length} colaboradores (${totalMeses} meses)?`)
    if (!ok) return

    setGerandoPeriodo(true)
    try {
      let totalGerados = 0

      for (const { ano, mes } of iterateMonths(aIni, mIni, aFim, mFim)) {
        // RH para o ano corrente
        let rhYear = (Array.isArray(rhYears) ? rhYears.find(y => String(y.ano) === String(ano)) : null)
        if (!rhYear) {
          try { rhYear = await getYear(ano) } catch { rhYear = null }
        }

        for (const colab of ativos) {
          // Pula colaboradores fora do período de admissão/rescisão
          if (!isWithinEmploymentPeriod(colab, ano, mes)) continue

          // Salário Base
          let salarioBase = toNumberBR(colab.salarioAtual)
          if (rhYear) {
            const salarioMinimo = toNumberBR(rhYear?.salarioMinimo)
            const cargoPct = cargoPercentFromRhAno(colab.cargo, rhYear) // 0 se não configurado
            const tentativa = salarioMinimo * (cargoPct / 100)
            salarioBase = tentativa > 0 ? tentativa : salarioBase
          }

          // Férias adiantadas (mês anterior ao início)
          const { feriasRemuneracao, feriasUmTerco } = await getFeriasNextMonthRem(colab.matricula, ano, mes, salarioBase, rhYear)

          // Salário Família
          const salarioFamilia = String(colab.salarioFamilia || '').toLowerCase() === 'sim'
            ? toNumberBR(colab.salarioFamiliaValor)
            : 0

          // Insalubridade/Periculosidade
          let insalubridade = 0
          let periculosidade = 0
          if (rhYear) {
            const insRules = rhYear?.insalubridade || {}
            const insSel = String(colab.insalubridade || 'nenhuma').toLowerCase()
            const insPct = Number(String(
              insSel === 'minimo' ? insRules.minimoPct
              : insSel === 'medio' ? insRules.medioPct
              : insSel === 'maximo' ? insRules.maximoPct
              : 0
            ).replace(',', '.')) / 100
            insalubridade = salarioBase * (insPct > 0 ? insPct : 0)

            const pericPct = Number(String(rhYear?.adicionais?.periculosidadePct || 0).replace(',', '.')) / 100
            periculosidade = String(colab.periculosidade || '').toLowerCase() === 'sim'
              ? (salarioBase * (pericPct > 0 ? pericPct : 0)) : 0
          }

          const pensaoAlimenticia = toNumberBR(colab.pensaoAlimenticia)

          // HE/Desconto por ponto + VT/VA por dias trabalhados
          const hist = await listarHistoricoMes({ matricula: colab.matricula, ano, mes })
          const days = getMonthDays(ano, mes)
          const map = new Map((hist || []).map(d => [d.data, d]))

          let extrasMin = 0
          let deficitMin = 0
          let diasTrabalhadosCount = 0

          for (const dateISO of days) {
            const base = map.get(dateISO) || { data: dateISO, entrada: '', saidaIntervalo: '', retornoIntervalo: '', saida: '' }
            const calc = calcularDia({ ...base, data: dateISO })
            const workedMin = hhmmToMinutes(calc.horasTrabalhadas)
            const extraMin = hhmmToMinutes(calc.horasExtras)
            const jornadaMin = isWorkday(dateISO, feriados) ? hhmmToMinutes('08:00') : 0

            if (workedMin > 0) diasTrabalhadosCount += 1
            if (extraMin > 0) extrasMin += extraMin
            const missing = Math.max(0, jornadaMin - workedMin)
            deficitMin += missing
          }

          const hourly = salarioBase > 0 ? (salarioBase / 220) : 0
          const horasExtrasVal = hourly * (extrasMin / 60) * 1.5
          const descontoHorasVal = hourly * (deficitMin / 60)

          // VA por dia trabalhado
          const vaPerDia = toNumberBR(rhYear?.beneficios?.valeAlimentacao)
          const vaVal = String(colab?.vaSimNao || '').toLowerCase() === 'sim' ? (vaPerDia * diasTrabalhadosCount) : 0

          // VT por dia trabalhado, regra: VT bruto − 6% do salário base
          const vtPerDia = toNumberBR(rhYear?.beneficios?.valeTransporte)
          const vtQtd = Number(colab?.vtQuantidade || 0)
          const vtBruto = vtPerDia * diasTrabalhadosCount * vtQtd
          const vtVal = Math.max(0, vtBruto - (0.06 * (salarioBase || 0)))

          const ajustesCalc = normalizeAjustes({
            salarioBase,
            salarioFamilia,
            insalubridade,
            periculosidade,
            pensaoAlimenticia,
            horasExtras: horasExtrasVal,
            descontoHoras: descontoHorasVal,
            valeTransporte: vtVal,
            valeAlimentacao: vaVal,
            feriasRemuneracao,
            feriasUmTerco,
          })

          // INSS/IRRF finais
          const baseProventos = (
            (ajustesCalc.salarioBase || 0) +
            (ajustesCalc.horasExtras || 0) +
            (ajustesCalc.insalubridade || 0) +
            (ajustesCalc.periculosidade || 0) +
            (ajustesCalc.feriasRemuneracao || 0) +   // NOVO: férias (salário)
            (ajustesCalc.feriasUmTerco || 0)         // NOVO: férias (1/3)
            - (ajustesCalc.descontoHoras || 0)
          )
          const { irrf, baseIrrf, aliq, ded, inssVal } = calcIRRF(baseProventos, rhYear, ajustesCalc, colab)
          ajustesCalc.inss = round2(inssVal)
          ajustesCalc.irrf = round2(irrf)
          ajustesCalc.irrfBase = round2(baseIrrf)
          ajustesCalc.irrfAliq = aliq
          ajustesCalc.irrfDed = round2(ded)

          const meta = {
            fonte: 'atual',
            anoPg: ano,
            mesPg: mes,
            rhAnoRef: rhYear?.ano,
            cargo: colab?.cargo,
            nome: colab?.nome || colab?.matricula,
          }
          const res = await saveContrachequeAsync({ ano, mes, matricula: colab.matricula, itens: ajustesCalc, meta })
          if (res?.ok) totalGerados += 1
        }
      }

      alert(`Contracheques gerados e salvos: ${totalGerados}`)
      const list = await listContrachequesSalvosAsync()
      setSavedList(Array.isArray(list) ? list : [])
      setTab('cc-salvos')
    } catch (err) {
      console.error('Erro ao gerar contracheques por período:', err)
      alert('Falha ao gerar contracheques. Verifique o console.')
    } finally {
      setGerandoPeriodo(false)
    }
  }

  async function handleDeleteCC(rec) {
    if (!rec) return
    const ok = window.confirm(`Excluir o contracheque de ${String(rec.mes).padStart(2,'0')}/${rec.ano} - ${rec.matricula}?`)
    if (!ok) return
    await deleteContrachequeAsync(rec.ano, rec.mes, rec.matricula)
    const list = await listContrachequesSalvosAsync()
    setSavedList(Array.isArray(list) ? list : [])
  }

  async function handleClearAll() {
    const ok = window.confirm('Tem certeza que deseja limpar todos os contracheques salvos? Esta ação não pode ser desfeita.')
    if (!ok) return
    await clearContrachequesAsync()
    const list = await listContrachequesSalvosAsync()
    setSavedList(Array.isArray(list) ? list : [])
  }

  // ====== Aba: Férias ======
  const [selMatriculaFerias, setSelMatriculaFerias] = useState('')
  const [feriasList, setFeriasList] = useState([])
  const [inicioISO, setInicioISO] = useState('')
  const [fimISO, setFimISO] = useState('')
  const [periodoAquisitivo, setPeriodoAquisitivo] = useState('')

  // Preenche automaticamente o fim das férias com 30 dias após o início
  useEffect(() => {
    if (!inicioISO) return
    const d = new Date(`${inicioISO}T00:00:00`)
    d.setDate(d.getDate() + 29)
    const endISO = `${d.getFullYear()}-${pad2(d.getMonth() + 1)}-${pad2(d.getDate())}`
    setFimISO(endISO)
  }, [inicioISO])

  useEffect(() => {
    ;(async () => {
      if (!selMatriculaFerias) {
        setFeriasList([])
        return
      }
      const list = await listFerias(selMatriculaFerias)
      setFeriasList(Array.isArray(list) ? list : [])
    })()
  }, [selMatriculaFerias])

  async function handleAddFerias() {
    if (!selMatriculaFerias || !inicioISO || !fimISO) return
    await saveFerias(selMatriculaFerias, { inicioISO, fimISO, periodoAquisitivo })
    const list = await listFerias(selMatriculaFerias)
    setFeriasList(Array.isArray(list) ? list : [])
    setInicioISO('')
    setFimISO('')
    setPeriodoAquisitivo('')
  }
  async function handleDeleteFerias(inicio) {
    if (!selMatriculaFerias || !inicio) return
    await deleteFerias(selMatriculaFerias, inicio)
    const list = await listFerias(selMatriculaFerias)
    setFeriasList(Array.isArray(list) ? list : [])
  }

  // ====== UI ======
  return (
    <div className="page relatorios" style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
      <div className="tabs">
        <button className={tab === 'ponto' ? 'active' : ''} onClick={() => setTab('ponto')}>Ponto</button>
        {isSuper && (
          <button className={tab === 'ferias' ? 'active' : ''} onClick={() => setTab('ferias')}>Férias</button>
        )}
        {isSuper && (
          <button className={tab === 'contracheque' ? 'active' : ''} onClick={() => setTab('contracheque')}>Contracheque</button>
        )}
        <button className={tab === 'cc-salvos' ? 'active' : ''} onClick={() => setTab('cc-salvos')}>Contracheques Salvos</button>
      </div>

      {tab === 'ponto' && (
        <div className="card">
          <div className="form-grid-3">
            <div className="field">
              <label>Ano</label>
              <input type="number" value={anoPonto} onChange={e => setAnoPonto(Number(e.target.value) || now.getFullYear())} />
            </div>
            <div className="field">
              <label>Mês</label>
              <input type="number" value={mesPonto} onChange={e => setMesPonto(Number(e.target.value) || (now.getMonth() + 1))} />
            </div>
            <div className="field">
              <label>Matrícula</label>
              {isSuper ? (
                <select value={selMatriculaPonto} onChange={e => setSelMatriculaPonto(e.target.value)}>
                  <option value="">Todos</option>
                  {(colabs || []).filter(c => !isExcludedLogin(c)).map(c => (
                    <option key={c.matricula} value={c.matricula}>
                      {c.matricula} - {c.nome}
                    </option>
                  ))}
                </select>
              ) : (
                <select value={selMatriculaPonto} disabled>
                  <option value={user?.matricula || ''}>
                    {user?.matricula || ''} - {(colabs || []).find(c => String(c.matricula) === String(user?.matricula || ''))?.nome || user?.username || ''}
                  </option>
                </select>
              )}
            </div>

            <div className="field col-span-3" style={{ display: 'flex', gap: 8 }}>
              <button onClick={imprimirPontoIndividual} disabled={!selMatriculaPonto}>Imprimir Ponto (Individual)</button>
              {isSuper && (
                <button onClick={imprimirPontoColetivo}>Imprimir Ponto (Coletivo)</button>
              )}
            </div>
          </div>
        </div>
      )}

      {tab === 'contracheque' && (
        <div className="card">
          <div className="form-grid-3">
            <div className="field">
              <label>Ano</label>
              <input type="number" value={anoPg} onChange={e => setAnoPg(Number(e.target.value) || now.getFullYear())} />
            </div>
            <div className="field">
              <label>Mês</label>
              <input type="number" value={mesPg} onChange={e => setMesPg(Number(e.target.value) || (now.getMonth() + 1))} />
            </div>
            <div className="field">
              <label>Matrícula</label>
              <select value={selMatriculaPg} onChange={e => setSelMatriculaPg(e.target.value)}>
                <option value="">Selecione</option>
                {(colabs || []).filter(c => !isExcludedLogin(c)).map(c => (
                  <option key={c.matricula} value={c.matricula}>
                    {c.matricula} - {c.nome}
                  </option>
                ))}
              </select>
            </div>

            <div className="field col-span-3" style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
              <span style={{ color: statusCC.source === 'salvo' ? 'var(--success, #090)' : 'var(--muted, #999)' }}>
                {statusCC.source === 'salvo' ? `Registro salvo carregado${statusCC.loadedAt ? ` (${new Date(statusCC.loadedAt).toLocaleString('pt-BR')})` : ''}` : 'Calculado a partir dos dados atuais'}
              </span>
              {statusCC.source === 'salvo' && <button className="small" onClick={usarDadosAtuais}>Usar dados atuais</button>}
              <button className="small" onClick={salvarRegistroCC} disabled={!selMatriculaPg}>Salvar Contracheque</button>
            </div>

            {/* Geração por período para todos colaboradores */}
            <div className="field col-span-3" style={{ marginTop: 12, paddingTop: 12, borderTop: '1px solid var(--border)' }}>
              <label style={{ fontWeight: 'bold' }}>Gerar Contracheques por Período (todos colaboradores ativos)</label>
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 8, marginTop: 8 }}>
                <div className="field">
                  <label>De (Mês)</label>
                  <input type="number" value={mesIniPg} min={1} max={12} onChange={e => setMesIniPg(Number(e.target.value) || 1)} />
                </div>
                <div className="field">
                  <label>De (Ano)</label>
                  <input type="number" value={anoIniPg} onChange={e => setAnoIniPg(Number(e.target.value) || now.getFullYear())} />
                </div>
                <div className="field">
                  <label>Até (Mês)</label>
                  <input type="number" value={mesFimPg} min={1} max={12} onChange={e => setMesFimPg(Number(e.target.value) || mesIniPg)} />
                </div>
                <div className="field">
                  <label>Até (Ano)</label>
                  <input type="number" value={anoFimPg} onChange={e => setAnoFimPg(Number(e.target.value) || anoIniPg)} />
                </div>
              </div>
              <div style={{ display: 'flex', gap: 8, alignItems: 'center', marginTop: 8 }}>
                <button onClick={gerarContrachequesPeriodo} disabled={gerandoPeriodo}>
                  {gerandoPeriodo ? 'Gerando...' : 'Gerar Contracheques (Período)'}
                </button>
                <span style={{ color: 'var(--muted)' }}>
                  Ex.: de 03/2013 até 02/2014. Serão salvos em "Contracheques Salvos".
                </span>
              </div>
            </div>

            <div className="field">
              <label>Salário Base</label>
              <input type="number" value={ajustes.salarioBase ?? 0} onChange={e => setAjustes(a => ({ ...a, salarioBase: Number(e.target.value) || 0 }))} />
            </div>
            <div className="field">
              <label>Horas Extras</label>
              <input type="number" value={ajustes.horasExtras ?? 0} onChange={e => setAjustes(a => ({ ...a, horasExtras: Number(e.target.value) || 0 }))} />
            </div>
            <div className="field">
              <label>Insalubridade</label>
              <input type="number" value={ajustes.insalubridade ?? 0} onChange={e => setAjustes(a => ({ ...a, insalubridade: Number(e.target.value) || 0 }))} />
            </div>
            <div className="field">
              <label>Periculosidade</label>
              <input type="number" value={ajustes.periculosidade ?? 0} onChange={e => setAjustes(a => ({ ...a, periculosidade: Number(e.target.value) || 0 }))} />
            </div>
            <div className="field">
              <label>Salário Família</label>
              <input type="number" value={ajustes.salarioFamilia ?? 0} onChange={e => setAjustes(a => ({ ...a, salarioFamilia: Number(e.target.value) || 0 }))} />
            </div>
            <div className="field">
              <label>Vale Transporte</label>
              <input type="number" value={ajustes.valeTransporte ?? 0} onChange={e => setAjustes(a => ({ ...a, valeTransporte: Number(e.target.value) || 0 }))} />
            </div>
            <div className="field">
              <label>Vale Alimentação</label>
              <input type="number" value={ajustes.valeAlimentacao ?? 0} onChange={e => setAjustes(a => ({ ...a, valeAlimentacao: Number(e.target.value) || 0 }))} />
            </div>
            <div className="field">
              <label>Desconto de Horas</label>
              <input type="number" value={ajustes.descontoHoras ?? 0} onChange={e => setAjustes(a => ({ ...a, descontoHoras: Number(e.target.value) || 0 }))} />
            </div>
            <div className="field">
              <label>INSS</label>
              <input type="number" value={ajustes.inss ?? 0} onChange={e => setAjustes(a => ({ ...a, inss: Number(e.target.value) || 0 }))} />
            </div>
            <div className="field">
              <label>IRRF</label>
              <input type="number" value={ajustes.irrf ?? 0} onChange={e => setAjustes(a => ({ ...a, irrf: Number(e.target.value) || 0 }))} />
            </div>
            <div className="field">
              <label>Pensão Alimentícia</label>
              <input type="number" value={ajustes.pensaoAlimenticia ?? 0} onChange={e => setAjustes(a => ({ ...a, pensaoAlimenticia: Number(e.target.value) || 0 }))} />
            </div>
            <div></div>
            <div>---------------------------------------------------------------------------------</div>
            ------------------------Informações Debug para IRRF------------------------
            <div>---------------------------------------------------------------------------------</div>
            {/* Novos campos de depuração */}
            <div className="field">
              <label>Qtd. Dependentes (debug)</label>
              <input type="number" readOnly value={Number(colabPg?.dependentes || 0)} />
            </div>
            <div className="field">
              <label>Desconto IRRF por dependente (debug)</label>
              <input type="number" readOnly value={toNumberBR(rhAno?.descontos?.descontoIrrfDependente) || 0} />
            </div>
            <div></div>
            <div className="field">
              <label>IRRF Base (debug)</label>
              <input type="number" readOnly value={ajustes.irrfBase || 0} />
            </div>
            <div className="field">
              <label>IRRF Aliq (debug)</label>
              <input type="number" readOnly step="0.0001" value={ajustes.irrfAliq || 0} />
            </div>
            <div className="field">
              <label>IRRF Ded (debug)</label>
              <input type="number" readOnly value={ajustes.irrfDed || 0} />
            </div>
          </div>
        </div>
      )}

      {tab === 'ferias' && (
        <div className="card">
          <div className="form-grid-3">
            <div className="field">
              <label>Matrícula</label>
              <select value={selMatriculaFerias} onChange={e => setSelMatriculaFerias(e.target.value)}>
                <option value="">Selecione</option>
                {(colabs || []).filter(c => !isExcludedLogin(c)).map(c => (
                  <option key={c.matricula} value={c.matricula}>
                    {c.matricula} - {c.nome}
                  </option>
                ))}
              </select>
            </div>
            <div className="field">
              <label>Início</label>
              <input type="date" value={inicioISO} onChange={e => setInicioISO(e.target.value)} />
            </div>
            <div className="field">
              <label>Fim</label>
              <input type="date" value={fimISO} onChange={e => setFimISO(e.target.value)} />
            </div>
            <div className="field col-span-3">
              <label>Período Aquisitivo</label>
              <input type="text" value={periodoAquisitivo} onChange={e => setPeriodoAquisitivo(e.target.value)} />
            </div>
            <div className="field col-span-3" style={{ display: 'flex', gap: 8 }}>
              <button onClick={handleAddFerias} disabled={!selMatriculaFerias || !inicioISO || !fimISO}>Adicionar</button>
            </div>
            <div className="field col-span-3">
              <ul>
                {(feriasList || []).map(f => (
                  <li key={f.inicioISO} style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                    <span>{f.inicioISO} — {f.fimISO} {f.periodoAquisitivo ? `(${f.periodoAquisitivo})` : ''}</span>
                    <button className="small" onClick={() => handleDeleteFerias(f.inicioISO)}>Excluir</button>
                  </li>
                ))}
              </ul>
            </div>
          </div>
        </div>
      )}
{tab === 'cc-salvos' && (
        <div className="card">
          <div className="form-grid-1">
            <div className="field col-span-1" style={{ display:'flex', justifyContent:'space-between', alignItems:'center', gap:8 }}>
              <h3 style={{ margin: 0 }}>Contracheques Salvos</h3>
              <div style={{ display:'flex', gap:8 }}>
                <input
                  className="search-input"
                  placeholder="Pesquisar por período, matrícula ou nome"
                  value={ccSavedQ}
                  onChange={e => setCcSavedQ(e.target.value)}
                />
                <button
                  className="small"
                  onClick={async () => { await clearContrachequesAsync(); const list = await listContrachequesSalvosAsync(); setSavedList(Array.isArray(list) ? list : []) }}
                >
                  Limpar todos
                </button>
              </div>
            </div>
            <div className="field col-span-1">
              {(savedListMineFiltered || []).length === 0 ? (
                <div style={{ color: 'var(--muted, #666)' }}>
                  Nenhum contracheque salvo encontrado.
                </div>
              ) : (
                <div className="table-wrapper">
                  <table className="list-table">
                    <thead>
                      <tr>
                        <th style={{ width: '120px' }}>Período</th>
                        <th style={{ width: '140px' }}>Matrícula</th>
                        <th>Nome</th>
                        <th style={{ width: '160px' }}>Fonte</th>
                        <th style={{ width: '220px' }}>Salvo em</th>
                        <th style={{ width: '200px' }}>Ações</th>
                      </tr>
                    </thead>
                    <tbody>
                      {(savedListMineFiltered || []).map(rec => (
                        <tr key={`${rec.ano}-${String(rec.mes).padStart(2,'0')}#${rec.matricula}`}>
                          <td style={{ textAlign: 'center' }}>{String(rec.mes).padStart(2,'0')}/{rec.ano}</td>
                          <td style={{ textAlign: 'center' }}>{rec.matricula}</td>
                          <td>{rec.meta?.nome || ''}</td>
                          <td style={{ textAlign: 'center' }}>{rec.meta?.fonte === 'salvo' ? 'Registro Salvo' : 'Calculado'}</td>
                          <td style={{ textAlign: 'center' }}>{new Date(rec.createdAt || Date.now()).toLocaleString('pt-BR')}</td>
                          <td className="actions" style={{ display:'flex', gap:8, justifyContent:'center' }}>
                            <button
                              className="small"
                              onClick={() => gerarContrachequePDF(rec)}
                            >
                              PDF
                            </button>
                            <button
                              className="small"
                              onClick={async () => { await deleteContrachequeAsync(rec.ano, rec.mes, rec.matricula); const list = await listContrachequesSalvosAsync(); setSavedList(Array.isArray(list) ? list : []) }}
                            >
                              Excluir
                            </button>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          </div>
        </div>
      )}
      </div>
    )
}

// Formatação em BRL para PDF
function formatBRL(n) {
  return Number(n || 0).toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' })
}

// Listar todos os contracheques salvos
function listContrachequesSalvos() {
  const db = ccLsGet()
  const arr = (Array.isArray(db) ? db : Object.values(db || {}))
    .filter(r => r && r.ano && r.mes && r.matricula)
    .sort((a, b) => {
      // ordenar por ano/mes desc, depois createdAt desc
      const da = new Date(a.createdAt || 0).getTime()
      const dbt = new Date(b.createdAt || 0).getTime()
      const ymA = (Number(a.ano) || 0) * 100 + (Number(a.mes) || 0)
      const ymB = (Number(b.ano) || 0) * 100 + (Number(b.mes) || 0)
      if (ymA !== ymB) return ymB - ymA
      return dbt - da
    })
  return arr
}

// Gerar PDF do contracheque salvo (detalhado)
async function gerarContrachequePDF(rec) {
  // Preparos
  const bg = '/assets/images/Huargos-fundo.jpg'
  const it = rec?.itens || {}
  const meta = rec?.meta || {}
  const to = (v) => toNumberBR(v)

  // Carregar dados do colaborador para preencher CPF/RG/NIT/setor/cargo/função e dependentes
  const colab = await getColaborador(rec.matricula)
  const rgOrg = colab?.orgaoExpedidor || ''
  const dependentes = Number(colab?.dependentes || 0)

  // Feriados e histórico de ponto para calcular carga horária do mês, HE e desconto de horas
  const feriadosMes = await listarFeriados(rec.mes, rec.ano)
  const diasMes = getMonthDays(rec.ano, rec.mes)
  const cargaHorariaMesHoras = diasMes.filter(d => isWorkday(d, Array.isArray(feriadosMes) ? feriadosMes : [])).length * 8

  const hist = await listarHistoricoMes({ matricula: rec.matricula, ano: rec.ano, mes: rec.mes })
  const map = new Map((hist || []).map(d => [d.data, d]))

  let extrasMin = 0
  let deficitMin = 0
  let diasTrabalhadosCount = 0
  for (const dateISO of diasMes) {
    const base = map.get(dateISO) || { data: dateISO, entrada: '', saida_intervalo: '', retorno_intervalo: '', saida: '' }
    const entrada = base.entrada || ''
    const saidaIntervalo = base.saida_intervalo || base.saidaIntervalo || ''
    const retornoIntervalo = base.retorno_intervalo || base.retornoIntervalo || ''
    const saida = base.saida || ''
    const dayWorkedMin = (() => {
      const worked = hhmmToMinutes(base.total_horas || '00:00')
      if (worked > 0) return worked
      const pairs = [entrada, saidaIntervalo, retornoIntervalo, saida].filter(Boolean)
      if (pairs.length >= 2) {
        const [h1, h2] = [pairs[0], pairs[pairs.length - 1]]
        return Math.max(0, hhmmToMinutes(h2) - hhmmToMinutes(h1))
      }
      return 0
    })()
    const jornadaMin = isWorkday(dateISO, Array.isArray(feriadosMes) ? feriadosMes : []) ? hhmmToMinutes('08:00') : 0
    const extraMin = Math.max(0, dayWorkedMin - jornadaMin)
    const missingMin = Math.max(0, jornadaMin - dayWorkedMin)
    if (dayWorkedMin > 0) diasTrabalhadosCount += 1
    if (extraMin > 0) extrasMin += extraMin
    if (missingMin > 0) deficitMin += missingMin
  }

  // Bases e totais
  const basePrevidencia = Math.max(0,
    (to(it.salarioBase) || 0) +
    (to(it.horasExtras) || 0) +
    (to(it.insalubridade) || 0) +
    (to(it.periculosidade) || 0) -
    (to(it.descontoHoras) || 0)
  )
  const inssVal = to(it.inss) || 0
  const irrfVal = to(it.irrf) || 0
  const pensaoVal = to(it.pensaoAlimenticia) || 0

  // Percentuais para INSS e IRRF
  const inssAliqPct = basePrevidencia > 0 ? ((inssVal / basePrevidencia) * 100) : 0
  const irrfAliqPctSaved = Number(it.irrfAliq || 0) * 100

  // Base IR — preferir salvo; se não houver, aproximar com a regra aplicada no cálculo
  let baseIR = Number(it.irrfBase || 0)
  if (!baseIR) {
    const rh = await getYear(meta?.rhAnoRef || rec.ano)
    const descontoDep = toNumberBR(rh?.descontos?.descontoIrrfDependente)
    baseIR = Math.max(0, basePrevidencia - inssVal - pensaoVal - (descontoDep * dependentes))
  }

  // FGTS (8% sobre a base previdência)
  const fgtsVal = round2(basePrevidencia * 0.08)

  // Totais
  const proventos = (
    to(it.salarioBase) +
    to(it.horasExtras) +
    to(it.insalubridade) +
    to(it.periculosidade) +
    to(it.salarioFamilia) +
    to(it.valeTransporte) +
    to(it.valeAlimentacao) +
    (to(it.feriasRemuneracao) || 0) +
    (to(it.feriasUmTerco) || 0)
  )
  const descontos = (
    to(it.descontoHoras) +
    to(it.inss) +
    to(it.irrf) +
    to(it.pensaoAlimenticia)
  )
  const liquido = Math.max(0, proventos - descontos)

  // Mês por extenso
  const meses = ['Janeiro','Fevereiro','Março','Abril','Maio','Junho','Julho','Agosto','Setembro','Outubro','Novembro','Dezembro']
  const mesExt = meses[(Number(rec.mes) || 1) - 1] || String(rec.mes)

  // Linhas das rubricas (ocultando valores zerados)
  const competenciaStr = `${String(rec.mes).padStart(2, '0')}/${rec.ano}`
  const heHHMM = minutesToHHMM(extrasMin)
  const descHHMM = minutesToHHMM(deficitMin)
  const insPct = (to(it.salarioBase) > 0 && to(it.insalubridade) > 0) ? round2((to(it.insalubridade) / to(it.salarioBase)) * 100) : 0
  const pericPct = (to(it.salarioBase) > 0 && to(it.periculosidade) > 0) ? round2((to(it.periculosidade) / to(it.salarioBase)) * 100) : 0
  const periodoAquisitivo = (await (async () => { const f = await listFerias(rec.matricula); return f?.[0]?.periodoAquisitivo || ''; })())

  const rows = [
    { codigo: '1000', desc: 'Salário Base', info: `${cargaHorariaMesHoras}h`, comp: competenciaStr, vant: to(it.salarioBase), descR$: 0 },
    { codigo: '1003', desc: 'Horas Extras', info: `${heHHMM}h`, comp: competenciaStr, vant: to(it.horasExtras), descR$: 0 },
    { codigo: '1202', desc: 'Insalubridade', info: `${insPct || 0}%`, comp: competenciaStr, vant: to(it.insalubridade), descR$: 0 },
    { codigo: '1203', desc: 'Periculosidade', info: `${pericPct || 0}%`, comp: competenciaStr, vant: to(it.periculosidade), descR$: 0 },
    { codigo: '1009', desc: 'Salário Família', info: ` ${dependentes}`, comp: competenciaStr, vant: to(it.salarioFamilia), descR$: 0 },
    { codigo: '1810', desc: 'Vale Transporte', info: ` ${diasTrabalhadosCount}`, comp: competenciaStr, vant: to(it.valeTransporte), descR$: 0 },
    { codigo: '1801', desc: 'Vale Alimentação', info: `${diasTrabalhadosCount}`, comp: competenciaStr, vant: to(it.valeAlimentacao), descR$: 0 },
    { codigo: '9209', desc: 'Desconto de Horas', info: `${descHHMM}h`, comp: competenciaStr, vant: 0, descR$: to(it.descontoHoras) },
    { codigo: '9201', desc: 'INSS', info: `${round2(inssAliqPct)}%`, comp: competenciaStr, vant: 0, descR$: to(it.inss) },
    { codigo: '9203', desc: 'IRRF', info: `${round2(irrfAliqPctSaved)}%`, comp: competenciaStr, vant: 0, descR$: to(it.irrf) },
    { codigo: '9213', desc: 'Pensão Alimentícia', info: '-', comp: competenciaStr, vant: 0, descR$: pensaoVal },
    { codigo: '1019', desc: 'Férias (Remuneração)', info: `${periodoAquisitivo}`, comp: competenciaStr, vant: to(it.feriasRemuneracao || 0), descR$: 0 },
    { codigo: '1020', desc: 'Férias (1/3)', info: `${periodoAquisitivo}`, comp: competenciaStr, vant: to(it.feriasUmTerco || 0), descR$: 0 },
  ].filter(r => Number(r.vant || 0) > 0 || Number(r.descR$ || 0) > 0)

  // Mensagem mensal
  const mensagens = {
    1: 'Janeiro Branco e Roxo - Comece o ano cuidando da mente e do corpo. Falar é o primeiro passo para cuidar de si.',
    2: 'Fevereiro Roxo e Laranja - Lúpus, Alzheimer, Fibromialgia e Leucemia: Quem ama, cuida. A conscientização é o melhor remédio contra o preconceito e o esquecimento.',
    3: 'Março Azul-Marinho - Câncer Colorretal: A prevenção salva vidas. Faça seus exames e incentive quem você ama a fazer o mesmo.',
    4: 'Abril Azul e Verde - Autismo e Saúde do Cérebro: Respeito e compreensão constroem um mundo mais inclusivo e saudável.',
    5: 'Maio Amarelo - Segurança no Trânsito: No trânsito, o cuidado salva vidas. Seja a mudança que o trânsito precisa.',
    6: 'Junho Vermelho e Laranja - Doação de Sangue e Prevenção do Câncer de Mama: Doar sangue é doar vida. Prevenir é um ato de amor próprio.',
    7: 'Julho Amarelo e Verde - Hepatites Virais e Câncer de Cabeça e Pescoço: Vacinar, prevenir e cuidar: três passos simples para viver com mais saúde.',
    8: 'Agosto Dourado e Lilás - Aleitamento Materno e Combate à Violência contra a Mulher: Amamentar é um ato de amor. Respeitar e proteger mulheres também.',
    9: 'Setembro Amarelo e Vermelho - Prevenção do Suicídio e Saúde do Coração: Ouvir pode salvar uma vida. Cuidar do coração é cuidar de quem você ama.',
    10: 'Outubro Rosa e Laranja - Câncer de Mama e Câncer de Pele: A detecção precoce é a melhor proteção. Cuide-se, inspire outras pessoas a fazer o mesmo.',
    11: 'Novembro Azul e Dourado - Câncer de Próstata e Câncer Infantojuvenil: Prevenir é um gesto de coragem. Valorize a saúde em todas as idades.',
    12: 'Dezembro Vermelho e Laranja - AIDS e Câncer de Pele: Amor e proteção andam juntos: previna-se e cuide da sua pele.',
  }
  const msgMes = mensagens[Number(rec.mes) || 1]

  // Helper HTML para uma folha
  const renderFolha = (titulo, dadosTopo) => `
    <div class="sheet">
      <div style="display:grid; grid-template-columns: 1fr 1fr 1fr; gap: 6px; align-items:center; margin-bottom: 12px;">
        <div style="grid-column: 1 / span 3; text-align:center; font-weight:bold; font-size: 18px;">${titulo}</div>
        <div style="display:flex; flex-direction:column;">
          <div><strong>Matrícula</strong></div>
          <div>${rec.matricula}</div>
        </div>
        <div style="display:flex; flex-direction:column;">
          <div><strong>Setor</strong></div>
          <div>${colab?.setor || ''}</div>
        </div>
        <div style="display:flex; flex-direction:column;">
          <div><strong>Competência</strong></div>
          <div>${mesExt}/${rec.ano}</div>
        </div>
        <div></div>
        <div style="grid-column: 1 / span 3; display:flex; flex-direction:column;">
          <div><strong>Nome</strong></div>
          <div>${colab?.nome || meta.nome || ''}</div>
        </div>
        <div style="display:flex; flex-direction:column;">
          <div><strong>Cargo</strong></div>
          <div>${colab?.cargo || meta.cargo || ''}</div>
        </div>
        <div style="grid-column: 2 / span 2; display:flex; flex-direction:column;">
          <div><strong>Função</strong></div>
          <div>${colab?.funcao || ''}</div>
        </div>
        <div style="display:flex; flex-direction:column;">
          <div><strong>CPF</strong></div>
          <div>${colab?.cpf || ''}</div>
        </div>
        <div style="display:flex; flex-direction:column;">
          <div><strong>RG</strong></div>
          <div>${colab?.rg || ''}${rgOrg ? ` - ${rgOrg}` : ''}</div>
        </div>
        <div style="display:flex; flex-direction:column;">
          <div><strong>NIT</strong></div>
          <div>${colab?.nit || ''}</div>
        </div>
        <div style="display:flex; flex-direction:column;">
          <div><strong>Carga horária do mês</strong></div>
          <div>${cargaHorariaMesHoras}h</div>
        </div>
        <div></div>
        <div></div>
      </div>

      <table style="width:100%; border-collapse:collapse; font-size:14px;">
        <thead>
          <tr>
            <th style="text-align:center; border-bottom:1px solid #999; padding:4px;">Código</th>
            <th style="text-align:center; border-bottom:1px solid #999; padding:4px;">Descrição (Rubrica)</th>
            <th style="text-align:center; border-bottom:1px solid #999; padding:4px;">Informações</th>
            <th style="text-align:center; border-bottom:1px solid #999; padding:4px;">Competência</th>
            <th style="text-align:center; border-bottom:1px solid #999; padding:4px;">Vantagens (R$)</th>
            <th style="text-align:center; border-bottom:1px solid #999; padding:4px;">Desconto (R$)</th>
          </tr>
        </thead>
        <tbody>
          ${rows.map(r => `
            <tr>
              <td style="padding:4px; text-align:center;">${r.codigo}</td>
              <td style="padding:4px; text-align:left;">${r.desc}</td>
              <td style="padding:4px; text-align:center;">${r.info || ''}</td>
              <td style="padding:4px; text-align:center;">${r.comp}</td>
              <td style="padding:4px; text-align:center;">${Number(r.vant) > 0 ? formatBRL(r.vant) : ''}</td>
              <td style="padding:4px; text-align:center;">${Number(r.descR$) > 0 ? formatBRL(r.descR$) : ''}</td>
            </tr>
          `).join('')}
        </tbody>
      </table>

      <div style="margin-top:12px;">
        <div><strong>Total Bruto (R$):</strong> ${formatBRL(proventos)}</div>
        <div><strong>Total Descontos (R$):</strong> ${formatBRL(descontos)}</div>
        <div><strong>Total Líquido (R$):</strong> ${formatBRL(liquido)}</div>
      </div>

      <div style="margin-top:12px;">
        <div><strong>Base Previdência (R$):</strong> ${formatBRL(basePrevidencia)}</div>
        <div><strong>Base IR (R$):</strong> ${formatBRL(baseIR)}</div>
        <div><strong>FGTS (8%):</strong> ${formatBRL(fgtsVal)}</div>
      </div>

      <div class="footer" style="margin-top:18px; font-size:12px; color:#333;">${msgMes}</div>
    </div>
  `

  // 13º salário — segunda folha em nov/dez
  let html13 = ''
  if (Number(rec.mes) === 11 || Number(rec.mes) === 12) {
    // Helpers para período de vínculo
    function brToYearMonth(str) {
      const m = String(str || '').match(/(\d{2})\/(\d{2})\/(\d{4})/)
      return m ? `${m[3]}-${m[2]}` : null
    }
    function ymKey(ano, mes) {
      return `${String(ano).padStart(4,'0')}-${String(mes).padStart(2,'0')}`
    }

    // Meses trabalhados no ano de referência (até nov para 1ª parcela; até dez para total)
    const admYM = brToYearMonth(colab?.admissao)
    const resYM = brToYearMonth(colab?.rescisao)
    const limitMonth = Number(rec.mes) === 11 ? 11 : 12
    let mesesTrabalhados = 0
    for (let m = 1; m <= limitMonth; m++) {
      const ym = ymKey(rec.ano, m)
      const okAdm = !admYM || ym >= admYM
      const okRes = !resYM || ym <= resYM
      if (okAdm && okRes) mesesTrabalhados += 1
    }

    // Proporcionalidade: total do 13º = salárioBase * mesesTrabalhados/12
    const valor13Total = round2((to(it.salarioBase) || 0) * (mesesTrabalhados / 12))
    const primeiraParcela13 = round2(valor13Total / 2)

    let inss13 = 0, irrf13 = 0, basePrev13 = 0, baseIR13 = 0
    let liquido13 = primeiraParcela13

    if (Number(rec.mes) === 12) {
      // Em dezembro, descontos sobre o TOTAL do 13º (não apenas a 2ª parcela)
      const rh = await getYear(meta?.rhAnoRef || rec.ano)
      const inssFaixas = Array.isArray(rh?.inssFaixas) ? [...rh.inssFaixas] : []
      inssFaixas.sort((a, b) => Number(a.minimo || 0) - Number(a.minimo || 0))
      const calcINSSProgressivo = (valor) => {
        if (!valor || !inssFaixas.length) return 0
        let restante = valor, total = 0
        for (const fx of inssFaixas) {
          const min = Number(fx.minimo || 0)
          const max = Number(fx.maximo || 0)
          const pct = Number(String(fx.percentual || '0').replace(',', '.')) / 100
          if (restante <= 0 || pct <= 0) continue
          const tetoFaixa = max > 0 ? Math.max(0, Math.min(restante, max - min)) : Math.max(0, restante)
          total += tetoFaixa * pct
          restante -= tetoFaixa
        }
        return Math.max(0, total)
      }
      inss13 = round2(calcINSSProgressivo(valor13Total))
      const descontoDep = toNumberBR(rh?.descontos?.descontoIrrfDependente)
      basePrev13 = valor13Total
      baseIR13 = Math.max(0, valor13Total - inss13 - pensaoVal - (descontoDep * dependentes))
      const faixas = Array.isArray(rh?.irrfFaixas) ? rh.irrfFaixas : []
      const fx = faixas.find(f => {
        const min = Number(f.minimo || 0)
        const max = Number(f.maximo || 0)
        return baseIR13 >= min && (max === 0 || baseIR13 <= max)
      })
      const aliq13 = fx ? Number(String(fx.faixa || '0').replace('%','').replace(',','.')) / 100 : 0
      const ded13 = fx ? Number(fx.desconto || 0) : 0
      irrf13 = round2(Math.max(0, baseIR13 * aliq13 - ded13))

      // Valor líquido a pagar em dezembro = total − descontos − 1ª parcela já paga
      liquido13 = Math.max(0, valor13Total - inss13 - irrf13 - primeiraParcela13)
    } else {
      // Novembro: 1ª parcela sem descontos
      inss13 = 0
      irrf13 = 0
      basePrev13 = 0
      baseIR13 = 0
      liquido13 = primeiraParcela13
    }

    // FGTS: 8% sobre o 13º — usar TOTAL em dezembro; em novembro, sobre a parcela
  const fgts13 = round2(((Number(rec.mes) === 12 ? valor13Total : primeiraParcela13) || 0) * 0.08)
  const competenciaStr = `${String(rec.mes).padStart(2, '0')}/${rec.ano}`
  // Valor da parcela a exibir nas vantagens: novembro=1ª parcela; dezembro=2ª parcela (total - 1ª)
  const parcela13 = Number(rec.mes) === 11 ? primeiraParcela13 : (valor13Total - primeiraParcela13)
  const rows13 = [
    { codigo: '1000', desc: '13º salário (parcela)', info: `Parcela: ${Number(rec.mes) === 11 ? '1ª' : '2ª'}`, comp: competenciaStr, vant: parcela13, descR$: 0 },
    ...(Number(rec.mes) === 12 ? [
      { codigo: '9201', desc: 'INSS (13º)', info: '-', comp: competenciaStr, vant: 0, descR$: inss13 },
      { codigo: '9203', desc: 'IRRF (13º)', info: '-', comp: competenciaStr, vant: 0, descR$: irrf13 },
    ] : []),
  ]

    html13 = `
      <div class="sheet" style="page-break-before: always;">
        <div style="display:grid; grid-template-columns: 1fr 1fr 1fr; gap: 6px; align-items:center; margin-bottom: 12px;">
          <div style="grid-column: 1 / span 3; text-align:center; font-weight:bold; font-size: 18px;">CONTRACHEQUE - 13º SALÁRIO</div>
          <div style="display:flex; flex-direction:column;">
            <div><strong>Matrícula</strong></div>
            <div>${rec.matricula}</div>
          </div>
          <div style="display:flex; flex-direction:column;">
            <div><strong>Competência</strong></div>
            <div>${mesExt}/${rec.ano}</div>
          </div>
          <div></div>
          <div style="grid-column: 1 / span 3; display:flex; flex-direction:column;">
            <div><strong>Nome</strong></div>
            <div>${colab?.nome || meta.nome || ''}</div>
          </div>
        </div>
        <table style="width:100%; border-collapse:collapse; font-size:14px;">
          <thead>
            <tr>
              <th style="text-align:center; border-bottom:1px solid #999; padding:4px;">Código</th>
              <th style="text-align:center; border-bottom:1px solid #999; padding:4px;">Descrição</th>
              <th style="text-align:center; border-bottom:1px solid #999; padding:4px;">Informações</th>
              <th style="text-align:center; border-bottom:1px solid #999; padding:4px;">Competência</th>
              <th style="text-align:center; border-bottom:1px solid #999; padding:4px;">Vantagens (R$)</th>
              <th style="text-align:center; border-bottom:1px solid #999; padding:4px;">Desconto (R$)</th>
            </tr>
          </thead>
          <tbody>
            ${rows13.map(r => `
              <tr>
                <td style="padding:4px; text-align:center;">${r.codigo}</td>
                <td style="padding:4px; text-align:left;">${r.desc}</td>
                <td style="padding:4px; text-align:center;">${r.info || ''}</td>
                <td style="padding:4px; text-align:center;">${r.comp}</td>
                <td style="padding:4px; text-align:center;">${Number(r.vant) > 0 ? formatBRL(r.vant) : ''}</td>
                <td style="padding:4px; text-align:center;">${Number(r.descR$) > 0 ? formatBRL(r.descR$) : ''}</td>
              </tr>
            `).join('')}
          </tbody>
        </table>
        <div style="margin-top:12px;">
          <div><strong>Total Bruto (R$):</strong> ${formatBRL(parcela13)}</div>
          <div><strong>Total Descontos (R$):</strong> ${formatBRL((inss13 + irrf13))}</div>
          <div><strong>Total Líquido (R$):</strong> ${formatBRL(liquido13)}</div>
        </div>
        <div style="margin-top:12px;">
          <div><strong>Base Previdência (R$):</strong> ${formatBRL(basePrev13)}</div>
          <div><strong>Base IR (R$):</strong> ${formatBRL(baseIR13)}</div>
          <div><strong>FGTS (8%):</strong> ${formatBRL(fgts13)}</div>
        </div>
      </div>
    `
  }

  // HTML final com fundo + folhas
  const html = `
<!doctype html><html><head><meta charset="utf-8" />
<title>Contracheque ${String(rec.mes).padStart(2,'0')}/${rec.ano} - ${rec.matricula}</title>
<style>${commonCss(bg)}</style></head>
<body>
  <div class="bg"></div>
  ${renderFolha('CONTRACHEQUE', {})}
  ${html13}
  <script>window.onload = () => { setTimeout(() => window.print(), 300) }</script>
</body>
</html>`
  openHtml(html)
}