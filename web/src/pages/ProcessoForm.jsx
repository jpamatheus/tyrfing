import React, { useEffect, useMemo, useState } from 'react'
import { useNavigate, useOutletContext, useParams } from 'react-router-dom'
import { listColaboradores } from '../api/colaboradoresClient'
import { getProcesso, saveProcesso, deleteProcesso, maskNumeroProcesso, gerarNumeroProcesso, gerarProtocoloDocumento, setorCode } from '../api/processosClient'
import { isSuperUser } from '../api/authClient'
import { saveDoc } from '../api/documentosClient'

const SETORES = ['Zerotes', 'Edax', 'Ordo Draconum', 'Anansis']
const CLASSES = ['Procedimento Comum', 'Procedimento Extraordinário']
const TIPOS_CUSTAS = ['Inicial', 'Recursal', 'Pericial']

function parseISODateLocal(iso) {
  if (!iso) return null
  if (/^\d{4}-\d{2}-\d{2}$/.test(iso)) {
    const [y, m, d] = iso.split('-').map(Number)
    return new Date(y, m - 1, d)
  }
  return new Date(iso)
}

function fmtDateBR(iso) {
  const d = parseISODateLocal(iso)
  return d ? d.toLocaleDateString('pt-BR') : ''
}

// Data por extenso em pt-BR (ex.: 11 de novembro de 2025)
function fmtDateLongBR(iso) {
    const d = parseISODateLocal(iso)
    if (!d) return ''
    const dia = d.getDate()
    const meses = ['janeiro','fevereiro','março','abril','maio','junho','julho','agosto','setembro','outubro','novembro','dezembro']
    const mes = meses[d.getMonth()]
    const ano = d.getFullYear()
    return `${dia} de ${mes} de ${ano}`
}

// Data/hora local ISO -> dd/mm/aaaa hh:mm
function fmtDateTimeBR(isoLocalDateTime) {
  if (!isoLocalDateTime) return ''
  const s = String(isoLocalDateTime).replace('T', ' ')
  const m = s.match(/^(\d{4})-(\d{2})-(\d{2})\s+(\d{2}):(\d{2})/)
  if (!m) return s
  const [, yyyy, mm, dd, HH, MM] = m
  return `${dd}/${mm}/${yyyy} ${HH}:${MM}`
}

// dd/mm/aaaa hh:mm -> aaaa-mm-dd hh:mm (local)
function parseDateTimeBR(brDateTimeStr) {
  if (!brDateTimeStr) return ''
  const s = String(brDateTimeStr).trim()
  const m = s.match(/^(\d{2})\/(\d{2})\/(\d{4})\s+(\d{2}):(\d{2})$/)
  if (!m) return ''
  const [, dd, mm, yyyy, HH, MM] = m
  return `${yyyy}-${mm}-${dd} ${HH}:${MM}`
}

// Nome completo do usuário atual: tenta user.nome, depois resolve via colabs (matrícula ou login)
function getUsuarioNomeCompleto(user, colabs) {
    if (user?.nome) return user.nome
    const byMatricula = user?.matricula && (colabs || []).find(c => String(c.matricula) === String(user.matricula))
    if (byMatricula?.nome) return byMatricula.nome
    const byLogin = (user?.username) && (colabs || []).find(c => String(c.login || '').toLowerCase() === String(user.username).toLowerCase())
    if (byLogin?.nome) return byLogin.nome
    return user?.username || ''
}

function origemFromDefinicao(def) {
    const map = { 'Juizo': 'Juizo', 'Autor': 'Autor', 'Reu': 'Reu', 'Terceiro Interessado': 'Terceiro' }
    return map[def] || 'Sistema'
}

function nowISODate() {
  const d = new Date()
  const y = d.getFullYear()
  const m = String(d.getMonth() + 1).padStart(2, '0')
  const day = String(d.getDate()).padStart(2, '0')
  return `${y}-${m}-${day}`
}

function nowISODateTime() {
  const d = new Date()
  const y = d.getFullYear()
  const m = String(d.getMonth() + 1).padStart(2, '0')
  const day = String(d.getDate()).padStart(2, '0')
  const hh = String(d.getHours()).padStart(2, '0')
  const mm = String(d.getMinutes()).padStart(2, '0')
  return `${y}-${m}-${day} ${hh}:${mm}`
}


export default function ProcessoFormPage({ isNew = false }) {
  function applyFormat(cmd) { document.execCommand(cmd, false, null) }
  const navigate = useNavigate()
  const { id } = useParams()
  const { user } = useOutletContext() || {}
  const isSuper = isSuperUser(user)
  const [colabs, setColabs] = useState([])
  const [form, setForm] = useState({
        id: '',
        numero: '',
        apenso: '',
        documentoPrevento: '',
        autores: [],
        reus: [],
        procuradoresAutores: [],
        procuradoresReus: [],
        setorJulgador: '',
        julgadorMatricula: '',
        julgadorNome: '',
        classe: CLASSES[0],
        prioridade: false,
        assunto: '',
        dataInicio: nowISODate(),
        valorCausa: 0,
        transitoEmJulgado: '',
        custas: [],
        documentos: [],
        tramitacoes: [],
        audiencias: [],
    })
// Estados auxiliares para inputs controlados das listas
    const [novoAutor, setNovoAutor] = useState('')
    const [novoReu, setNovoReu] = useState('')
    const [novoProcAutor, setNovoProcAutor] = useState('')
    const [novoProcReu, setNovoProcReu] = useState('')
    
  // Definição e assuntos de Documentos (Juizo vs Outros)
  const [docDef, setDocDef] = useState('Juizo') // Autor | Reu | Juizo | Terceiro Interessado
  const assuntosJuizo = ['Arquivamento', 'Audiência', 'Desarquivamento', 'Despacho', 'Decisão Interlocutória', 'Sentença', 'Intimação', 'Citação', 'Certidão']
  const assuntosOutros = ['Inicial', 'Contestação', 'Recurso', 'Pedido de Desarquivamento', 'Petição Avulsa']
  const [docAssunto, setDocAssunto] = useState(assuntosJuizo[0])
  useEffect(() => {
    setDocAssunto(docDef === 'Juizo' ? assuntosJuizo[0] : assuntosOutros[0])
  }, [docDef])

  // Determina o setor que possui o processo com base na última confirmação de recebimento
  function getSetorControle(trams) {
    const list = Array.isArray(trams) ? trams : []
    if (list.length === 0) return ''
    const last = list[list.length - 1]
    if (last?.dataHoraRecebimento) return last.destino || ''
    // Se a última não foi recebida, buscar a última tramitação confirmada
    for (let i = list.length - 1; i >= 0; i--) {
      if (list[i]?.dataHoraRecebimento) return list[i].destino || ''
    }
    return '' // nenhuma confirmação até agora
  }

  const somenteVisualizar = useMemo(() => {
    if (isSuper) return false
    if (isNew) return false
    const setorControle = getSetorControle(form.tramitacoes)
    const setorUser = String(user?.setor || '').trim().toLowerCase()
    const setorCtrlLow = String(setorControle || '').trim().toLowerCase()
    // Regra especial: Arquivo só permite Edax
    if (setorCtrlLow === 'arquivo') return setorUser !== 'edax'
    // Sem confirmação de recebimento -> apenas visualização (até alguém receber)
    if (!setorCtrlLow) return true
    return setorUser !== setorCtrlLow
  }, [form.tramitacoes, user?.setor, isSuper, isNew])

  // Permissão de salvar: superusuário ou nível 1/2 no mesmo setor do julgador
  const nivelUsuario = Number(user?.nivelUsuario ?? 99)
  const sameSector = String(user?.setor || '').trim().toLowerCase() === String(form.setorJulgador || '').trim().toLowerCase()
  const canSave = isSuper || ((nivelUsuario === 1 || nivelUsuario === 2) && sameSector)

  useEffect(() => {
    ;(async () => {
      const cList = await listColaboradores()
      const ativos = (Array.isArray(cList) ? cList : []).filter(c => String(c.status || 'Ativo').toLowerCase() === 'ativo')
      setColabs(ativos)
    })()
  }, [])

  // Mescla apenas campos definidos para evitar sobrescrever com undefined
  function mergeDefined(base, patch) {
      const out = { ...base }
      Object.keys(patch || {}).forEach(k => {
        const v = patch[k]
        if (v !== undefined) out[k] = v
      })
      return out
    }

  useEffect(() => {
      ;(async () => {
        if (!isNew && id) {
          const p = await getProcesso(id) // await the Promise
          if (p) {
            setForm(prev => mergeDefined(prev, p)) // avoid undefined fields
          }
        }
      })()
    }, [id, isNew])

  // Atualizações
  function update(k, v) { setForm(prev => ({ ...prev, [k]: v })) }
  function pushArr(k, v) { setForm(prev => ({ ...prev, [k]: [...(prev[k] || []), v] })) }
  function removeArr(k, idx) { setForm(prev => ({ ...prev, [k]: (prev[k] || []).filter((_, i) => i !== idx) })) }
  function normalizeProtocolo(raw, anoBase) {
    const digits = String(raw || '').replace(/\D+/g, '')
    const year = String(anoBase || nowISODate()).slice(0, 4)
    const rest = digits.replace(/^\d{4}/, '') // remove ano se vier no início
    const seq = (rest.slice(0, 5) || '').padEnd(5, '0')
    const suf = (rest.slice(5, 7) || '').padEnd(2, '0')
    return `${year}.${seq}-${suf}`
  }

  // Julgador disponível por setor (diretor, líder ou vinculados ao setor)
  const julgadores = useMemo(() => {
    const sj = form.setorJulgador
    return colabs.filter(c => {
      const cargo = String(c.cargo || c.funcao || '').toLowerCase()
      const setor = String(c.setor || '').toLowerCase()
      const sjLow = String(sj || '').toLowerCase()
      const isDirOuLider = cargo.includes('diretor') || cargo.includes('líder')
      const vinculado = setor === sjLow
      return (isDirOuLider || vinculado)
    })
  }, [colabs, form.setorJulgador])

  // Salvar: gera número único e tramitação inicial
  async function salvar() {
    const copy = { ...form }

    // Verificação de permissão básica: superusuário ou nível 1/2 no mesmo setor do julgador
    const nivelUsuario = Number(user?.nivelUsuario ?? 99)
    const sameSector = String(user?.setor || '').trim().toLowerCase() === String(copy.setorJulgador || '').trim().toLowerCase()
    const canSave = isSuper || ((nivelUsuario === 1 || nivelUsuario === 2) && sameSector)
    if (!canSave) {
      alert('Você não tem permissão para salvar este processo.')
      return
    }

    if (!copy.numero) {
      // Geração fica no client; aqui apenas garantimos id
      copy.numero = await gerarNumeroProcesso({ dataInicioISO: copy.dataInicio, setorVinculo: copy.setorJulgador })
    }
    copy.id = copy.id || copy.numero
    if (!Array.isArray(copy.tramitacoes) || copy.tramitacoes.length === 0) {
      const dh = nowISODateTime()
      copy.tramitacoes = [{
        destino: copy.setorJulgador || '',
        dataHoraEnvio: dh,
        info: 'Cadastro inicial e tramitação ao setor de julgamento',
        enviadoPor: 'SISTEMA',
        setorOrigem: 'Protocolo',
        recebidoPor: '',
        dataHoraRecebimento: ''
      }]
    }
    // IMPORTANTE: aguardar e não guardar Promise no estado
    const saved = await saveProcesso(copy)
    setForm(saved)
    navigate('/processos')
  }

  // Excluir: somente disponível para superusuário e quando não for novo processo
  async function excluir() {
    const targetId = form.id || id || form.numero
    if (!targetId) {
      alert('Processo sem identificador.')
      return
    }
    const ok = window.confirm('Tem certeza que deseja excluir este processo?')
    if (!ok) return
    await deleteProcesso(targetId)
    navigate('/processos')
  }

  // Custas: cálculo de valor pelo tipo
  function calcularValorCusta(tipo) {
    const base = Number(form.valorCausa || 0)
    if (tipo === 'Inicial') return Math.round(base * 0.10 * 100) / 100
    if (tipo === 'Recursal') return Math.round(base * 0.50 * 100) / 100
    if (tipo === 'Pericial') return Math.round(base * 0.30 * 100) / 100
    return 0
  }
  function adicionarCusta(custa) {
    const next = { ...custa, valor: calcularValorCusta(custa.tipo) }
    setForm(prev => ({ ...prev, custas: [...(prev.custas || []), next] }))
    // Cria documento automático na box de documentos, reutilizando o protocolo da Custa
    const dataProtocolo = nowISODate()
    const ano = String(dataProtocolo).slice(0, 4)
    // const protocolo = gerarProtocoloDocumento(ano, form.documentos) // não gerar novo
    const doc = {
      protocoladoPor: 'Sistema',
      assunto: `Custas ${next.tipo}`,
      dataProtocolo,
      isJuizo: false,
      tipo: 'Custas',
      protocolo: next.protocolo,
      conteudo: '',
      fileDataUrl: '',
    }
    setForm(prev => ({ ...prev, documentos: [...(prev.documentos || []), doc] }))
  }

  // PDF — documentos do Juízo (ABNT + fundo jurídico)
  function commonCss(bgUrl) {
    return `
@page { size: A4; margin: 0; }
html, body { margin: 0; font-family: Arial, sans-serif; -webkit-print-color-adjust: exact; print-color-adjust: exact; }
.bg { position: fixed; inset: 0; background: url('${bgUrl}') no-repeat center center; background-size: cover; z-index: -1; }
.sheet { position: relative; padding: 4.25cm 3cm 2.25cm 3cm; -webkit-box-decoration-break: clone; box-decoration-break: clone; }
p, li { line-height: 1.5; widows: 3; orphans: 3; }
.header, .footer, .signs, .sign { page-break-inside: avoid; }
.center { text-align: center; }
.justify { text-align: justify; }
.bold { font-weight: 700; }
.line { display: flex; justify-content: space-between; margin-bottom: 12px; }
.footer { margin-top: 40px; text-align: center; }
.signs { margin-top: 32px; text-align: center; }
.sign { font-weight: 700; margin-top: 12px; }

/* Espelho do Processo helpers */
.section-title { font-weight: 700; text-align: left; border-bottom: 1px solid #000; padding-bottom: 3mm; margin: 0 0 6mm 0; }
.kv { display: grid; grid-template-columns: 40% 60%; row-gap: 6px; column-gap: 12px; }
.kv .label { font-weight: 700; color: #111; }
.kv .value { color: #111; }
.table { width: 100%; border-collapse: collapse; }
.table th { text-align: center; border-bottom: 1px solid #000; padding: 6px; font-weight: 700; }
.table td { text-align: center; padding: 6px; }
.spacer-2 { height: 10mm; }
.spacer-1 { height: 5mm; }
.doc-page { page-break-before: always; }
`
  }
  function openHtml(html) {
    const w = window.open('', '_blank')
    w.document.write(html)
    w.document.close()
    w.focus()
  }
  // Carrega pdf-lib via CDN (se ainda não estiver no window)
  async function loadPdfLib() {
    if (window.PDFLib) return window.PDFLib
    await new Promise((resolve, reject) => {
      const s = document.createElement('script')
      s.src = 'https://cdn.jsdelivr.net/npm/pdf-lib@1.17.1/dist/pdf-lib.min.js'
      s.onload = resolve
      s.onerror = reject
      document.head.appendChild(s)
    })
    return window.PDFLib
  }

  // Helpers de dados/arquivos
  async function fetchBytes(url) {
    const res = await fetch(url)
    return await res.arrayBuffer()
  }
  function isPdfUrl(dataUrlOrUrl) {
    const s = String(dataUrlOrUrl || '').toLowerCase()
    return s.includes('application/pdf') || s.endsWith('.pdf')
  }
  function isImageUrl(dataUrlOrUrl) {
    const s = String(dataUrlOrUrl || '').toLowerCase()
    return s.includes('image/') || s.endsWith('.png') || s.endsWith('.jpg') || s.endsWith('.jpeg')
  }
  function stripHtml(html) {
    const div = document.createElement('div')
    div.innerHTML = String(html || '')
    const text = div.innerText || div.textContent || ''
    return String(text).replace(/\r\n/g, '\n')
  }
  function gerarPdfJuizo(doc) {
    const bg = '/assets/images/Juridico-fundo.jpg'
    const titulo = `Documento do Juízo — ${doc.protocolo}`
    const nomeAssinante = (doc.criadoPor || getUsuarioNomeCompleto(user, colabs))
    const matriculaAssinante =
      (doc.criadoPorMatricula) ||
      ((colabs || []).find(c => String(c.nome || '').toUpperCase() === String((doc.criadoPor || '')).toUpperCase())?.matricula) ||
      (user?.matricula || '')
    const html = `
<!doctype html><html><head><meta charset="utf-8" /><title>${titulo}</title>
<style>
  ${commonCss(bg)}
  /* Cabeçalho fixo acima das margens (fora da área de padding da .sheet) */
  .hdr-top-right {
    position: fixed;
    top: 25mm;
    right: 10mm;
    text-align: center;
    font-weight: 700;
    font-size: 11px
  }
  /* Assinatura mais abaixo na página do Juízo */
  .signs-lower {
    margin-top: 10mm; /* ajuste fino conforme necessário */
  }
</style></head>
<body>
<div class="bg"></div>

<!-- Cabeçalho fixo: à direita e acima das margens da .sheet -->
<div class="hdr-top-right">
  <div>${form.numero}</div>
  <div>${doc.protocolo}</div>
</div>

<div class="sheet">
    <!-- Assunto imediatamente antes do conteúdo -->
    <div class="bold" style="margin: 14px 0;">${doc.assunto || ''}</div>

    <div class="content justify">${doc.conteudo || ''}</div>

    <!-- Rodapé com local e data do protocolo por extenso -->
    <div class="footer">Belém/PA, ${fmtDateLongBR(doc.dataProtocolo)}</div>
  </div>

    <!-- Assinatura do usuário que gerou o documento, mais abaixo -->
    <div class="signs signs-lower">
      <div class="sign">${nomeAssinante}${matriculaAssinante ? '<br/>' + matriculaAssinante : ''}</div>
    </div>
</body></html>`
    openHtml(html)
  }

  // Espelho do Processo (HTML único): folha de informações + páginas dos documentos
  function gerarEspelhoProcessoHtml() {
    const bg = '/assets/images/Juridico-fundo.jpg'

    // Ordenação: por data e Juízo primeiro
    const docsAll = [...(form.documentos || [])]
    docsAll.sort((a, b) => String(a.dataProtocolo || '').localeCompare(String(b.dataProtocolo || '')))
    const docsJuizo = docsAll.filter(d => !!d.isJuizo)
    const docsOutros = docsAll.filter(d => !d.isJuizo)
    const ordered = [...docsJuizo, ...docsOutros]

    // Dados da folha de informações
    const processoNumero = form.numero || ''
    const assunto = form.assunto || ''
    const setorJulgador = form.setorJulgador || ''
    const classe = form.classe || ''
    const prioridade = form.prioridade ? 'Sim' : 'Não'
    const lastEnvio = (form.tramitacoes || []).length
      ? (form.tramitacoes || [])[form.tramitacoes.length - 1]?.dataHoraEnvio
      : ''
    const ultimaDistribuicaoISO = lastEnvio || (form.dataInicio || '')
    const ultimaDistribuicaoBR = fmtDateBR(String(ultimaDistribuicaoISO).slice(0, 10))
    const valorCausa = Number(form.valorCausa || 0).toFixed(2)

    const partesRows = [
      ...(form.autores || []).map((n, i) => ({
        parte: `${n} (Autor)`,
        procurador: (form.autoresProcuradores || [])[i] || '-'
      })),
      ...(form.reus || []).map((n, i) => ({
        parte: `${n} (Reu)`,
        procurador: (form.reusProcuradores || [])[i] || '-'
      })),
    ]

    const TRAM_W = { origem: '16%', envio: '18%', destino: '16%', receb: '18%', info: '32%' }
    const tramRows = (form.tramitacoes || []).map(t => ({
      origem: t.setorOrigem || '-',
      envio: fmtDateTimeBR(t.dataHoraEnvio),
      destino: t.destino || '-',
      receb: t.dataHoraRecebimento ? fmtDateTimeBR(t.dataHoraRecebimento) : '-',
      info: t.info || '-',
    }))

    // Link do protocolo (abre anexo se houver)
    const docLink = d => {
      const href = d.fileDataUrl ? d.fileDataUrl : '#'
      return `<a href="${href}" target="_blank" rel="noopener">${d.protocolo}</a>`
    }

    // Páginas dos documentos (Juízo com layout de Visualizar)
    const pagesHtml = ordered.map(d => {
      const nomeAssinante = d.criadoPor || getUsuarioNomeCompleto(user, colabs) || ''
      const matriculaAssinante =
        d.criadoPorMatricula ||
        ((colabs || []).find(c => String(c.nome || '').toUpperCase() === String((d.criadoPor || '')).toUpperCase())?.matricula) ||
        (user?.matricula || '')
      const footerData = fmtDateLongBR(d.dataProtocolo)

      if (d.isJuizo) {
        return `
    <!-- Página do documento (Juízo) -->
    <div class="doc-page">
      <!-- Cabeçalho fixo igual ao Visualizar -->
      <div class="hdr-top-right">
        <div>${processoNumero}</div>
        <div>${d.protocolo}</div>
      </div>
      <div class="sheet">
        <div class="bold" style="margin: 14px 0;">${d.assunto || ''}</div>
        <div class="content justify">${d.conteudo || ''}</div>
        <div class="footer">Belém/PA, ${footerData}</div>
      </div>
      <div class="signs signs-lower">
        <div class="sign">${nomeAssinante}${matriculaAssinante ? '<br/>' + matriculaAssinante : ''}</div>
      </div>
    </div>
    ${d.fileDataUrl ? `
    <div class="sheet doc-page">
      <iframe src="${d.fileDataUrl}" style="width:100%;height:220mm;border:0;"></iframe>
    </div>
    ` : ''}
        `
      }

      // Documento de partes/terceiros
      return `
    <div class="sheet doc-page">
      <div class="bold center" style="font-size: 16px; margin-bottom: 6mm;">Documento do Processo</div>
      <div style="text-align:center; margin-bottom: 6mm;">
        <div><b>Protocolo:</b> ${d.protocolo}</div>
        <div><b>Data:</b> ${fmtDateBR(d.dataProtocolo)}</div>
        <div><b>Assunto:</b> ${d.assunto || ''}</div>
      </div>
      ${d.fileDataUrl ? `<iframe src="${d.fileDataUrl}" style="width:100%; height:220mm; border:0;"></iframe>` : `<div style="text-align:center; color:#555;">Sem anexo disponível</div>`}
    </div>
      `
    }).join('')

    // HTML completo: folha + páginas dos docs
    const html = `
<!doctype html><html><head><meta charset="utf-8" />
<title>Espelho do Processo — ${processoNumero}</title>
<style>
  ${commonCss(bg)}
  .section-title { font-weight: 700; text-align: left; border-bottom: 1px solid #000; padding-bottom: 3mm; margin: 0 0 6mm 0; }
  .kv { display: grid; grid-template-columns: 40% 60%; row-gap: 6px; }
  .kv .label { font-weight: 700; color: #111; }
  .kv .value { color: #111; }
  .table { width: 100%; border-collapse: collapse; }
  .table th { text-align: center; border-bottom: 1px solid #000; padding: 6px; font-weight: 700; }
  .table td { text-align: center; padding: 6px; }
  .spacer-2 { height: 10mm; }
</style>
</head>
<body>
<div class="bg"></div>
<div class="sheet">
  <div class="bold center" style="font-size: 18px; margin-bottom: 8mm;">Consulta Processual</div>
  <div class="kv">
    <div class="label">Assunto</div><div class="value">${assunto}</div>
    <div class="label">Número</div><div class="value">${processoNumero}</div>
    <div class="label">Setor</div><div class="value">${setorJulgador}</div>
    <div class="label">Distribuição</div><div class="value">${ultimaDistribuicaoBR}</div>
    <div class="label">Valor</div><div class="value">R$ ${valorCausa}</div>
    <div class="label">Classe</div><div class="value">${classe}</div>
    <div class="label">Prioridade</div><div class="value">${prioridade}</div>
  </div>
  <div class="spacer-2"></div>
  <div class="section-title">Partes</div>
  <table class="table">
    <thead><tr><th>Parte</th><th>Procurador</th></tr></thead>
    <tbody>
      ${partesRows.map(r => `<tr><td>${r.parte}</td><td>${r.procurador}</td></tr>`).join('')}
    </tbody>
  </table>
  <div class="spacer-2"></div>
  <div class="section-title">Tramitações</div>
  <table class="table">
    <thead><tr>
      <th style="width:${TRAM_W.origem}">Origem</th>
      <th style="width:${TRAM_W.envio}">Envio</th>
      <th style="width:${TRAM_W.destino}">Destino</th>
      <th style="width:${TRAM_W.receb}">Receb.</th>
      <th style="width:${TRAM_W.info}">Informação</th>
    </tr></thead>
    <tbody>
      ${tramRows.map(t => `<tr>
        <td>${t.origem}</td>
        <td>${t.envio}</td>
        <td>${t.destino}</td>
        <td>${t.receb}</td>
        <td>${t.info}</td>
      </tr>`).join('')}
    </tbody>
  </table>
  <div class="spacer-2"></div>
  <div class="section-title">Documentos</div>
  <table class="table">
    <thead><tr><th>Protocolo</th><th>Data</th><th>Assunto</th><th>Origem</th></tr></thead>
    <tbody>
      ${docsAll.map(d => `<tr>
        <td>${docLink(d)}</td>
        <td>${fmtDateBR(d.dataProtocolo)}</td>
        <td>${d.assunto || ''}</td>
        <td>${d.protocoladoPor || (d.isJuizo ? 'Juizo' : 'Autor')}</td>
      </tr>`).join('')}
    </tbody>
  </table>
</div>

${pagesHtml}
</body></html>
`
    openHtml(html)
  }

  // Espelho do Processo (PDF único com anexos completos + links)
  async function gerarEspelhoProcessoPdf() {
    const { PDFDocument, StandardFonts, rgb, PDFName } = await loadPdfLib()

    const pdf = await PDFDocument.create()
    const font = await pdf.embedFont(StandardFonts.Helvetica)
    const fontBold = await pdf.embedFont(StandardFonts.HelveticaBold)
    const a4 = { w: 595.28, h: 841.89 }
    const margin = { l: 85, r: 85, t: 120, b: 64 }

    // Fundo jurídico
    const bgBytes = await fetchBytes('/assets/images/Juridico-fundo.jpg')
    const bgImg = await pdf.embedJpg(bgBytes)
    const drawBg = (page) => page.drawImage(bgImg, { x: 0, y: 0, width: a4.w, height: a4.h })

    // Bloco de texto com quebra automática + JUSTIFICADO, preservando '\n'
    const drawTextBlock = (page, text, x, y, opts = {}) => {
      const size = opts.size || 12
      const color = opts.color || rgb(0, 0, 0)
      const fnt = opts.bold ? fontBold : font
      const maxWidth = opts.maxWidth || (a4.w - margin.l - margin.r)
      const lineHeight = opts.lineHeight || 16
      const paragraphs = String(text || '').split('\n') // preserva quebras de linha

      const spaceW = fnt.widthOfTextAtSize(' ', size)
      let cursorY = y

      for (let p = 0; p < paragraphs.length; p++) {
        const raw = paragraphs[p]
        const words = String(raw || '').split(/\s+/).filter(Boolean)

        // Linha vazia (quebra manual): apenas desce o cursor
        if (words.length === 0) {
          cursorY -= lineHeight
          continue
        }

        // Quebra em linhas pelo maxWidth
        const lines = []
        let lineWords = []
        let lineWidth = 0

        for (let i = 0; i < words.length; i++) {
          const w = words[i]
          const wWidth = fnt.widthOfTextAtSize(w, size)
          const needed = lineWords.length === 0 ? wWidth : (lineWidth + spaceW + wWidth)
          if (needed <= maxWidth) {
            lineWords.push(w)
            lineWidth = lineWords.length === 1 ? wWidth : (lineWidth + spaceW + wWidth)
          } else {
            lines.push({ words: lineWords.slice(), width: lineWidth })
            lineWords = [w]
            lineWidth = wWidth
          }
        }
        if (lineWords.length) lines.push({ words: lineWords.slice(), width: lineWidth })

        // Desenho com justificação (última linha não é justificada)
        for (let li = 0; li < lines.length; li++) {
          const { words: lw, width } = lines[li]
          const isLast = (li === lines.length - 1)

          if (lw.length === 0) {
            cursorY -= lineHeight
            continue
          }

          if (isLast || lw.length === 1) {
            page.drawText(lw.join(' '), { x, y: cursorY, size, color, font: fnt })
          } else {
            const gaps = lw.length - 1
            const extra = Math.max(0, maxWidth - width)
            const extraPerGap = extra / gaps
            let cx = x
            for (let wi = 0; wi < lw.length; wi++) {
              const w = lw[wi]
              const wWidth = fnt.widthOfTextAtSize(w, size)
              page.drawText(w, { x: cx, y: cursorY, size, color, font: fnt })
              if (wi < lw.length - 1) {
                cx += wWidth + spaceW + extraPerGap
              }
            }
          }

          cursorY -= lineHeight
        }
      }

      return cursorY
    }

    // Conversão mm -> pt e px -> pt (+ helper)
    const MM_TO_PT = 2.834645669
    const mmToPt = mm => Number(String(mm).replace(/[^\d.]/g, '')) * MM_TO_PT
    const PX_TO_PT = 0.75
    const pxToPt = px => Number(String(px).replace(/[^\d.]/g, '')) * PX_TO_PT

    function createGoToLink(pdfDoc, PDFNameLocal, targetPageRef, rect) {
      return pdfDoc.context.register(
        pdfDoc.context.obj({
          Type: 'Annot',
          Subtype: 'Link',
          Rect: [rect.x, rect.y, rect.x + rect.w, rect.y + rect.h],
          Border: [0, 0, 0],
          Dest: [targetPageRef, 'XYZ', null, null, null],
        })
      )
    }

    // Página de boleto de custas em PDF (usa BOLETO_LAYOUT)
    async function addBoletoCustasPage(pdfDoc, a4size, marginObj, fontReg, fontB, c) {
      const page = pdfDoc.addPage([a4size.w, a4size.h])

      // Fundo do boleto
      const fundoBytes = await fetchBytes('/assets/images/Fundo_custas.png')
      const fundoImg = await pdfDoc.embedPng(fundoBytes)
      page.drawImage(fundoImg, { x: 0, y: 0, width: a4size.w, height: a4size.h })

      // Cálculos financeiros
      const hoje = new Date()
      const refDate = c.pagamento ? new Date(`${c.pagamento}T00:00:00`) : hoje
      const createdBR = c.pagamento ? fmtDateBR(c.pagamento) : hoje.toLocaleDateString('pt-BR')
      const vencBR = fmtDateBR(c.vencimento)
      const valorDoc = Number(c.valor || 0)
      let mesesAtraso = 0
      let multa = 0
      let juros = 0
      if (c.vencimento) {
        const venc = new Date(`${c.vencimento}T00:00:00`)
        const diffMs = refDate - venc
        if (diffMs > 0) {
          mesesAtraso = Math.floor(diffMs / (1000 * 60 * 60 * 24 * 30))
          multa = valorDoc * 0.02
          juros = valorDoc * 0.02 * mesesAtraso
        }
      }
      const desconto = Number(c.desconto || 0)
      const outrasDeducoes = 0
      const outrosAcrescimos = 0
      const valorAPagar = Math.round((valorDoc + multa + juros - desconto) * 100) / 100

      // PIX + QR
      const PIX_RECEIVER_KEY = '79398154234'
      const PIX_RECEIVER_NAME = 'Joao Pedro Alves Matheus'
      const PIX_RECEIVER_CITY = 'Sao Paulo'
      const descricao = `Custas Proc ${form.numero}`
      const txid = '***'
      const pixPayload = buildPixCopiaCola({
        chave: PIX_RECEIVER_KEY,
        nome: PIX_RECEIVER_NAME,
        cidade: PIX_RECEIVER_CITY,
        valor: valorAPagar,
        descricao,
        txid,
      })
      const qrUrl = `https://api.qrserver.com/v1/create-qr-code/?size=160x160&data=${encodeURIComponent(pixPayload)}`
      const qrBytes = await fetchBytes(qrUrl)
      const qrImg = await pdfDoc.embedPng(qrBytes)

      // Desenha nas posições do BOLETO_LAYOUT: x,y em mm e tamanho em px (convertido para pt)
      const drawAt = (it, text, opts = {}) => {
        const sizePt = pxToPt(it.fontSize) || 12
        // Corrige baseline: PDF usa baseline; queremos posicionar pelo "top" como no CSS
        const yTop = a4size.h - mmToPt(it.y)
        const yBaseline = yTop - sizePt
        page.drawText(String(text), {
          x: mmToPt(it.x),
          y: yBaseline,
          size: sizePt,
          font: it.bold ? fontB : fontReg,
          ...(opts || {}),
        })
      }

      drawAt(BOLETO_LAYOUT.valorAPagar, `R$ ${valorAPagar.toFixed(2)}`)
      drawAt(BOLETO_LAYOUT.vencimento, vencBR)
      drawAt(BOLETO_LAYOUT.vencpt1, vencBR)
      drawAt(BOLETO_LAYOUT.vencpt2, vencBR)

      drawAt(BOLETO_LAYOUT.pagador, c.pagador)
      drawAt(BOLETO_LAYOUT.pag, c.pagador)
      drawAt(BOLETO_LAYOUT.nossoNumero, c.protocolo)
      drawAt(BOLETO_LAYOUT.valorDocumento, `R$ ${valorDoc.toFixed(2)}`)

      drawAt(BOLETO_LAYOUT.processamento, createdBR)
      drawAt(BOLETO_LAYOUT.protocolo, c.protocolo)

      drawAt(BOLETO_LAYOUT.valdoc, `R$ ${valorDoc.toFixed(2)}`)
      drawAt(BOLETO_LAYOUT.desconto, `R$ ${desconto.toFixed(2)}`)
      drawAt(BOLETO_LAYOUT.outrasDeducoes, `R$ ${outrasDeducoes.toFixed(2)}`)
      drawAt(BOLETO_LAYOUT.moraMulta, `R$ ${(multa + juros).toFixed(2)}`)
      drawAt(BOLETO_LAYOUT.outrosAcrescimos, `R$ ${outrosAcrescimos.toFixed(2)}`)

      drawAt(BOLETO_LAYOUT.dataDocumento, createdBR)
      drawAt(BOLETO_LAYOUT.numeroProcesso, form.numero)

      drawAt(BOLETO_LAYOUT.valorCobrado, `R$ ${valorAPagar.toFixed(2)}`)

      // QR Code usando coordenadas em mm (origem top-left)
      const qrSizePt = mmToPt(BOLETO_LAYOUT.qrCode.size)
      const qrX = mmToPt(BOLETO_LAYOUT.qrCode.x)
      const qrTop = mmToPt(BOLETO_LAYOUT.qrCode.y)
      page.drawImage(qrImg, {
        x: qrX,
        y: a4size.h - qrTop - qrSizePt,
        width: qrSizePt,
        height: qrSizePt,
      })
    }

    // 1) Folha de informações (com hyperlinks nos protocolos)
    const firstPage = pdf.addPage([a4.w, a4.h])
    drawBg(firstPage)

    const titulo = 'Consulta Processual'
    const tituloSize = 16
    const tituloWidth = fontBold.widthOfTextAtSize(titulo, tituloSize)
    firstPage.drawText(titulo, {
      x: (a4.w - tituloWidth) / 2,
      y: a4.h - margin.t,
      size: tituloSize,
      font: fontBold,
    })

    const lastEnvio = (form.tramitacoes || []).length
      ? (form.tramitacoes || [])[form.tramitacoes.length - 1]?.dataHoraEnvio
      : ''
    const ultimaDistribuicaoISO = lastEnvio || (form.dataInicio || '')
    const ultimaDistribuicaoBR = fmtDateBR(String(ultimaDistribuicaoISO).slice(0, 10))

    const kv = [
      ['Assunto', form.assunto || ''],
      ['Número', form.numero || ''],
      ['Setor', form.setorJulgador || ''],
      ['Distribuição', ultimaDistribuicaoBR],
      ['Valor', `R$ ${Number(form.valorCausa || 0).toFixed(2)}`],
      ['Classe', form.classe || ''],
      ['Prioridade', form.prioridade ? 'Sim' : 'Não'],
    ]
    let y = a4.h - margin.t - 28
    kv.forEach(([k, v]) => {
      firstPage.drawText(`${k}:`, { x: margin.l, y, size: 12, font: fontBold })
      firstPage.drawText(String(v), { x: margin.l + 140, y, size: 12, font })
      y -= 18
    })

    y -= 20
    firstPage.drawText('Partes', { x: margin.l, y, size: 12, font: fontBold })
    y -= 16
    ;[
      ...(form.autores || []).map((n, i) => `${n} (Autor) — ${((form.autoresProcuradores || [])[i] || '-')}`),
      ...(form.reus || []).map((n, i) => `${n} (Reu) — ${((form.reusProcuradores || [])[i] || '-')}`)
    ].forEach(row => { firstPage.drawText(row, { x: margin.l, y, size: 11, font }); y -= 14 })

    y -= 20
    firstPage.drawText('Tramitações', { x: margin.l, y, size: 12, font: fontBold })
    y -= 16
    ;(form.tramitacoes || []).forEach(t => {
      const linha = `${t.setorOrigem || ''}  •  Envio: ${fmtDateTimeBR(t.dataHoraEnvio)}  •  Destino: ${t.destino || ''}  •  Receb.: ${t.dataHoraRecebimento ? fmtDateTimeBR(t.dataHoraRecebimento) : '-'}`
      firstPage.drawText(linha, { x: margin.l, y, size: 10, font })
      y -= 13
    })

    // Lista de documentos (com hyperlink por protocolo)
    y -= 18
    firstPage.drawText('Documentos', { x: margin.l, y, size: 12, font: fontBold })
    y -= 16

    const docsAll = [...(form.documentos || [])].sort((a, b) =>
      String(a.dataProtocolo || '').localeCompare(String(b.dataProtocolo || ''))
    )

    const protoRects = []
    docsAll.forEach(d => {
      const protoText = String(d.protocolo || '')
      const protoSize = 10
      const protoWidth = font.widthOfTextAtSize(protoText, protoSize)
      firstPage.drawText(protoText, { x: margin.l, y, size: protoSize, font })
      protoRects.push({ protocolo: d.protocolo, x: margin.l, y: y - 2, w: protoWidth, h: 12 })

      const origem = d.protocoladoPor || (d.isJuizo ? 'Juizo' : 'Autor')
      const linhaResto = `  •  ${fmtDateBR(d.dataProtocolo)}  •  ${d.assunto || ''}  •  ${origem}`
      firstPage.drawText(linhaResto, { x: margin.l + protoWidth, y, size: 10, font })
      y -= 13
    })

    // Adiciona páginas dos documentos e mapeia protocolo -> página
    const protoToPageRef = {}

    const addJuizoDocPages = async (doc) => {
      const startIndex = pdf.getPageCount()
      const page = pdf.addPage([a4.w, a4.h])
      drawBg(page)

      // Cabeçalho fixo à direita (top:25mm; right:10mm; 11px; centralizado)
      const hdrFontSizePt = pxToPt(11)
      const hdrBlockW = mmToPt(40) // largura virtual para centralizar os dois textos
      const hdrTopBaselineY = a4.h - mmToPt(25) - hdrFontSizePt
      const hdrCenterX = a4.w - mmToPt(10) - (hdrBlockW / 2)

      const numeroProc = String(form.numero || '')
      const protoDoc = String(doc.protocolo || '')

      const numWidth = fontBold.widthOfTextAtSize(numeroProc, hdrFontSizePt)
      page.drawText(numeroProc, {
        x: hdrCenterX - (numWidth / 2),
        y: hdrTopBaselineY,
        size: hdrFontSizePt,
        font: fontBold,
      })

      const protoWidth = font.widthOfTextAtSize(protoDoc, hdrFontSizePt)
      page.drawText(protoDoc, {
        x: hdrCenterX - (protoWidth / 2),
        y: hdrTopBaselineY - 18, // espaçamento entre linhas da header (~18pt visual)
        size: hdrFontSizePt,
        font: font,
      })

      // Assunto em negrito com margin-top: 14px
      page.drawText(String(doc.assunto || ''), {
        x: margin.l,
        y: a4.h - margin.t - pxToPt(14),
        size: 12,
        font: fontBold,
      })

      // Conteúdo justificado no bloco da .sheet
      let contentY = a4.h - margin.t - pxToPt(14) - 20
      contentY = drawTextBlock(page, stripHtml(doc.conteudo || ''), margin.l, contentY, {
        size: 12,
        lineHeight: 16,
        maxWidth: (a4.w - margin.l - margin.r),
      })

      // Rodapé com data por extenso, centralizado, com margin-top: 40px após o conteúdo
      const footerY = contentY - pxToPt(40)
      const footerText = `Belém/PA, ${fmtDateLongBR(doc.dataProtocolo)}`
      const footerSize = 11
      const footerWidth = font.widthOfTextAtSize(footerText, footerSize)
      page.drawText(footerText, {
        x: (a4.w - footerWidth) / 2,
        y: footerY,
        size: footerSize,
        font,
      })

      // Assinatura centralizada com margin-top: 32px + 10mm após o footer
      const nomeAssinante = doc.criadoPor || getUsuarioNomeCompleto(user, colabs) || ''
      const matriculaAssinante =
        doc.criadoPorMatricula ||
        ((colabs || []).find(c => String(c.nome || '').toUpperCase() === String((doc.criadoPor || '')).toUpperCase())?.matricula) ||
        (user?.matricula || '')
      const signSize = 11
      const signBaseY = footerY - pxToPt(32) - mmToPt(10)

      const nameWidth = fontBold.widthOfTextAtSize(nomeAssinante, signSize)
      page.drawText(nomeAssinante, {
        x: (a4.w - nameWidth) / 2,
        y: signBaseY,
        size: signSize,
        font: fontBold,
      })

      if (matriculaAssinante) {
        const matWidth = fontBold.widthOfTextAtSize(matriculaAssinante, signSize)
        page.drawText(matriculaAssinante, {
          x: (a4.w - matWidth) / 2,
          y: signBaseY - 14,
          size: signSize,
          font: fontBold,
        })
      }

      // Anexo PDF/Imagem (mantido)
      if (doc.fileDataUrl && isPdfUrl(doc.fileDataUrl)) {
        const bytes = await fetchBytes(doc.fileDataUrl)
        const src = await PDFDocument.load(bytes)
        const pages = await pdf.copyPages(src, src.getPageIndices())
        pages.forEach(p => pdf.addPage(p))
      } else if (doc.fileDataUrl && isImageUrl(doc.fileDataUrl)) {
        const imgBytes = await fetchBytes(doc.fileDataUrl)
        const isPng = String(doc.fileDataUrl).toLowerCase().includes('.png') || String(doc.fileDataUrl).toLowerCase().includes('image/png')
        const img = isPng ? await pdf.embedPng(imgBytes) : await pdf.embedJpg(imgBytes)
        const p2 = pdf.addPage([a4.w, a4.h])
        drawBg(p2)
        const maxW = a4.w - margin.l - margin.r
        const maxH = a4.h - margin.t - margin.b
        const scale = Math.min(maxW / img.width, maxH / img.height)
        const w = img.width * scale
        const h = img.height * scale
        p2.drawImage(img, { x: margin.l + (maxW - w) / 2, y: margin.b + (maxH - h) / 2, width: w, height: h })
      }

      return pdf.getPage(startIndex).ref
    }

    for (const d of docsAll) {
      const startCount = pdf.getPageCount()
      if (d.isJuizo) {
        protoToPageRef[d.protocolo] = await addJuizoDocPages(d)
      } else {
        const defNorm = String(d.definicao || d.assunto || d.tipo || '').toLowerCase()
        const isCustasDoc = defNorm.includes('custas')
        if (isCustasDoc) {
          const c = (form.custas || []).find(x => String(x.protocolo) === String(d.protocolo))
          if (c) {
            await addBoletoCustasPage(pdf, a4, margin, font, fontBold, c)
            protoToPageRef[d.protocolo] = pdf.getPage(startCount).ref
            continue
          }
        }
        if (d.fileDataUrl) {
          if (isPdfUrl(d.fileDataUrl)) {
            const bytes = await fetchBytes(d.fileDataUrl)
            const src = await PDFDocument.load(bytes)
            const pages = await pdf.copyPages(src, src.getPageIndices())
            pages.forEach(p => pdf.addPage(p))
          } else if (isImageUrl(d.fileDataUrl)) {
            const imgBytes = await fetchBytes(d.fileDataUrl)
            const isPng = String(d.fileDataUrl).toLowerCase().includes('.png') || String(d.fileDataUrl).toLowerCase().includes('image/png')
            const img = isPng ? await pdf.embedPng(imgBytes) : await pdf.embedJpg(imgBytes)
            const p = pdf.addPage([a4.w, a4.h])
            drawBg(p)
            const maxW = a4.w - margin.l - margin.r
            const maxH = a4.h - margin.t - margin.b
            const scale = Math.min(maxW / img.width, maxH / img.height)
            const w = img.width * scale
            const h = img.height * scale
            p.drawImage(img, { x: margin.l + (maxW - w) / 2, y: margin.b + (maxH - h) / 2, width: w, height: h })
          } else {
            const p = pdf.addPage([a4.w, a4.h])
            drawBg(p)
            p.drawText('Documento sem anexo suportado', { x: margin.l, y: a4.h - margin.t, size: 12, font })
            p.drawText(`${d.protocolo} • ${fmtDateBR(d.dataProtocolo)} • ${d.assunto || ''}`, { x: margin.l, y: a4.h - margin.t - 18, size: 11, font })
          }
        } else {
          const p = pdf.addPage([a4.w, a4.h])
          drawBg(p)
          p.drawText('Documento sem anexo', { x: margin.l, y: a4.h - margin.t, size: 12, font })
          p.drawText(`${d.protocolo} • ${fmtDateBR(d.dataProtocolo)} • ${d.assunto || ''}`, { x: margin.l, y: a4.h - margin.t - 18, size: 11, font })
        }
        protoToPageRef[d.protocolo] = pdf.getPage(startCount).ref
      }
    }

    // Hiperlinks nos protocolos da folha inicial
    const links = []
    protoRects.forEach(r => {
      const targetRef = protoToPageRef[r.protocolo]
      if (!targetRef) return
      const link = createGoToLink(pdf, PDFName, targetRef, r)
      links.push(link)
    })
    if (links.length) {
      firstPage.node.set(PDFName.of('Annots'), pdf.context.obj(links))
    }

    // Abrir PDF final
    const bytes = await pdf.save()
    const blob = new Blob([bytes], { type: 'application/pdf' })
    const url = URL.createObjectURL(blob)
    window.open(url, '_blank')
  }

  // PDF Boleto de custas
  // Layout do boleto feito exclusivamente por código (edite aqui)
  const BOLETO_DEBUG_GRID = false

  const BOLETO_LAYOUT = {
    valorAPagar:     { x: '58mm',  y: '69mm',  fontSize: '14px', bold: true },
    vencimento:      { x: '55mm',  y: '76mm',  fontSize: '14px', bold: true },
    vencpt1:         { x: '168mm',  y: '100mm',  fontSize: '12px', bold: false },
    vencpt2:         { x: '168mm',  y: '185mm',  fontSize: '12px', bold: false },

    pagador:         { x: '32mm',  y: '120mm', fontSize: '12px', bold: false },
    pag:             { x: '32mm',  y: '268mm', fontSize: '12px', bold: false },
    nossoNumero:     { x: '160mm', y: '120mm', fontSize: '12px', bold: false },
    valorDocumento:  { x: '162mm', y: '131mm', fontSize: '12px', bold: false },

    processamento:   { x: '130mm', y: '220mm', fontSize: '12px', bold: false },
    protocolo:       { x: '158mm', y: '220mm', fontSize: '12px', bold: false },

    valdoc:          { x: '160mm', y: '228mm', fontSize: '12px', bold: false },
    desconto:        { x: '160mm', y: '236mm', fontSize: '12px', bold: false },
    outrasDeducoes:  { x: '160mm', y: '245mm', fontSize: '12px', bold: false },
    moraMulta:       { x: '160mm', y: '254mm', fontSize: '12px', bold: false },
    outrosAcrescimos:{ x: '160mm', y: '262mm', fontSize: '12px', bold: false },

    numeroProcesso:  { x: '52mm',  y: '220mm', fontSize: '11px', bold: false },
    dataDocumento:   { x: '31mm',  y: '220mm', fontSize: '12px', bold: false },

    valorCobrado:    { x: '160mm', y: '271mm', fontSize: '13px', bold: true },

    qrCode:          { x: '142mm', y: '28mm',  size: '45mm' }
  }

  function styleText(it) {
    return `position:absolute; left:${it.x}; top:${it.y}; font-size:${it.fontSize}; font-weight:${it.bold ? '700' : '400'};`
  }

  // Helpers para payload PIX estático (EMVCo) + CRC16
  function tlv(id, value) {
    const len = String(value.length).padStart(2, '0')
    return `${id}${len}${value}`
  }
  function crc16(payload) {
    // CRC16-CCITT (XModem), conforme especificação PIX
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
  function buildPixPayload({ key, description, name, city, txid, amount }) {
    // Limites recomendados (PixJS / EMVCo)
    const NAME = String(name || '').slice(0, 25)
    const CITY = String(city || '').slice(0, 15)
    const DESC = String(description || '').slice(0, 52)
    const TXID = String(txid || '').slice(0, 25)
    const AMOUNT = Number(amount || 0).toFixed(2)

    // Merchant Account Information (26): GUI + Key + Description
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

  // Compatível com "Pix Copia e Cola"
  function buildPixCopiaCola({ chave, nome, cidade, valor, descricao, txid }) {
    return buildPixPayload({ key: chave, description: descricao, name: nome, city: cidade, txid, amount: valor })
  }

  function gerarBoleto(c) {
    const fundo = '/assets/images/Fundo_custas.png'
    const hoje = new Date()
    const refDate = c.pagamento ? new Date(`${c.pagamento}T00:00:00`) : hoje
    const createdBR = c.pagamento ? fmtDateBR(c.pagamento) : hoje.toLocaleDateString('pt-BR')
    const vencBR = fmtDateBR(c.vencimento)
    const valorDoc = Number(c.valor || 0)

    // Multa e juros apenas se a referência for após o vencimento
    let mesesAtraso = 0
    let multa = 0
    let juros = 0
    if (c.vencimento) {
      const venc = new Date(`${c.vencimento}T00:00:00`)
      const diffMs = refDate - venc
      if (diffMs > 0) {
        mesesAtraso = Math.floor(diffMs / (1000 * 60 * 60 * 24 * 30))
        multa = valorDoc * 0.02
        juros = valorDoc * 0.02 * mesesAtraso
      }
    }
    const desconto = Number(c.desconto || 0)
    const outrasDeducoes = 0
    const outrosAcrescimos = 0
    const valorAPagar = Math.round((valorDoc + multa + juros - desconto) * 100) / 100

    // Dados do PIX - ajuste estes valores conforme sua instituição
    const PIX_RECEIVER_KEY = '79398154234';              // chave Pix (CPF)
    const PIX_RECEIVER_NAME = 'Joao Pedro Alves Matheus';
    const PIX_RECEIVER_CITY = 'Sao Paulo';

    const descricao = `Custas Proc ${form.numero}`;      // pode ajustar conforme seu layout
    const txid = '***';                                  // usar fixo se quiser (ex: `PROC${form.numero}-P${c.protocolo}`)

    const pixPayload = buildPixCopiaCola({
      chave: PIX_RECEIVER_KEY,
      nome: PIX_RECEIVER_NAME,
      cidade: PIX_RECEIVER_CITY,
      valor: valorAPagar,
      descricao,
      txid
    })

    const qrUrl = `https://api.qrserver.com/v1/create-qr-code/?size=160x160&data=${encodeURIComponent(pixPayload)}`

    const html = `
<!doctype html><html><head><meta charset="utf-8" />
<title>Boleto ${c.protocolo}</title>
<style>
  @page { size: A4; margin: 0; }
  html, body { margin: 0; font-family: Arial, sans-serif; -webkit-print-color-adjust: exact; print-color-adjust: exact; }
  .bg { position: fixed; inset: 0; background: url('${fundo}') no-repeat center center; background-size: cover; z-index: -1; }
  .sheet { position: relative; width: 210mm; height: 297mm; }
  .grid { position:absolute; inset:0; background:
    linear-gradient(to right, rgba(0,0,0,.08) 1px, transparent 1px) 0 0/10mm 10mm,
    linear-gradient(to bottom, rgba(0,0,0,.08) 1px, transparent 1px) 0 0/10mm 10mm;
    display:${BOLETO_DEBUG_GRID ? 'block' : 'none'};
  }
</style>
</head>
<body>
<div class="bg"></div>
<div class="sheet">
  <div style="${styleText(BOLETO_LAYOUT.valorAPagar)}">R$ ${valorAPagar.toFixed(2)}</div>
  <div style="${styleText(BOLETO_LAYOUT.vencimento)}">${vencBR}</div>
  <div style="${styleText(BOLETO_LAYOUT.vencpt1)}">${vencBR}</div>
  <div style="${styleText(BOLETO_LAYOUT.vencpt2)}">${vencBR}</div>

  <div style="${styleText(BOLETO_LAYOUT.pagador)}">${c.pagador}</div>
  <div style="${styleText(BOLETO_LAYOUT.pag)}">${c.pagador}</div>
  <div style="${styleText(BOLETO_LAYOUT.nossoNumero)}">${c.protocolo}</div>
  <div style="${styleText(BOLETO_LAYOUT.valorDocumento)}">R$ ${valorDoc.toFixed(2)}</div>

  <div style="${styleText(BOLETO_LAYOUT.processamento)}">${createdBR}</div>
  <div style="${styleText(BOLETO_LAYOUT.protocolo)}">${c.protocolo}</div>

  <div style="${styleText(BOLETO_LAYOUT.valdoc)}">R$ ${valorDoc.toFixed(2)}</div>
  <div style="${styleText(BOLETO_LAYOUT.desconto)}">R$ ${desconto.toFixed(2)}</div>
  <div style="${styleText(BOLETO_LAYOUT.outrasDeducoes)}">R$ ${outrasDeducoes.toFixed(2)}</div>
  <div style="${styleText(BOLETO_LAYOUT.moraMulta)}">R$ ${(multa + juros).toFixed(2)}</div>
  <div style="${styleText(BOLETO_LAYOUT.outrosAcrescimos)}">R$ ${outrosAcrescimos.toFixed(2)}</div>

  <div style="${styleText(BOLETO_LAYOUT.dataDocumento)}">${createdBR}</div>
  <div style="${styleText(BOLETO_LAYOUT.numeroProcesso)}">${form.numero}</div>

  <div style="${styleText(BOLETO_LAYOUT.valorCobrado)}">R$ ${valorAPagar.toFixed(2)}</div>

  <img src="${qrUrl}" alt="QR Pix"
       style="position:absolute; left:${BOLETO_LAYOUT.qrCode.x}; top:${BOLETO_LAYOUT.qrCode.y}; width:${BOLETO_LAYOUT.qrCode.size}; height:${BOLETO_LAYOUT.qrCode.size};" />
</div>
</body></html>`
    const w = window.open('', '_blank')
    w.document.write(html); w.document.close(); w.focus()
  }

  return (
    <div className="page processo-form">
        <div className="list-header">
            <h2>{isNew ? 'Novo Processo' : `Processo — ${form.numero || id}`}</h2>
            <div className="actions" style={{ display: 'flex', gap: 8 }}>
            <button className="small" onClick={gerarEspelhoProcessoPdf}>Espelho do Processo</button>
            {isSuper && !isNew && (
              <button className="small" onClick={excluir}>Excluir</button>
            )}
            {canSave && (
              <button className="small" onClick={salvar}>Salvar</button>
            )}
            <button className="small" onClick={() => navigate('/processos')}>Cancelar</button>
          </div>
        </div>

      {/* Cabeçalho: Número, Valor da Causa, Data de Início */}
      <div className="form-grid-3">
        <div className="field">
          <label>Número do Processo</label>
          <input
            value={form.numero || ''}
            onChange={e => update('numero', maskNumeroProcesso(e.target.value))}
            readOnly={isNew || (!isSuper && !!form.id)}
          />
        </div>
        <div className="field">
          <label>Valor da Causa (R$)</label>
          <input
            type="number"
            value={form.valorCausa ?? ''}
            onChange={e => update('valorCausa', e.target.value)}
            readOnly={!isSuper && !!form.id && !isNew}
          />
        </div>
        <div className="field">
          <label>Data de Início</label>
          <input type="date" value={form.dataInicio || ''} onChange={e => update('dataInicio', e.target.value)} />
        </div>
      </div>
      {/* 2. Processo apenso e Documento prevento */}
      <div className="form-grid-3">
        <div className="field">
          <label>Processo Apenso (opcional)</label>
          <input
            value={form.apenso || ''}
            onChange={e => update('apenso', maskNumeroProcesso(e.target.value))}
            readOnly={!isSuper && !!form.id && !isNew}
            placeholder="0000000-00.0000.000.0001"
          />
        </div>
        <div className="field">
          <label>Documento Prevento</label>
          <input
            value={form.documentoPrevento || ''}
            onChange={e => update('documentoPrevento', e.target.value)}
            readOnly={isNew || (!isSuper && !!form.id)}
            placeholder="Gerado ao cadastrar documento Inicial"
          />
        </div>
        <div className="field"></div>
      </div>

      {/* Setor/Julgador */}
      <div className="form-grid-3">
        <div className="field">
          <label>Setor Julgador</label>
          <select
            value={form.setorJulgador || ''}
            onChange={e => update('setorJulgador', e.target.value)}
            disabled={!isSuper && !!form.id && !isNew}
          >
            <option value="">Selecione...</option>
            {SETORES.map(s => <option key={s} value={s}>{s}</option>)}
          </select>
        </div>
        <div className="field">
          <label>Julgador</label>
          <select
            value={form.julgadorMatricula || ''}
            onChange={e => {
              const m = e.target.value
              const found = colabs.find(c => String(c.matricula) === String(m))
              update('julgadorMatricula', m)
              update('julgadorNome', found?.nome || '')
            }}
            disabled={!isSuper && !!form.id && !isNew}
          >
            <option value="">Selecione...</option>
            {julgadores.map(c => <option key={c.matricula} value={c.matricula}>{c.nome} — {c.matricula}</option>)}
          </select>
        </div>
        <div className="field"></div>
      </div>
      {/* 5. Classe, Prioridade, Assunto */}
      <div className="form-grid-3">
        <div className="field">
          <label>Classe</label>
          <select
            value={form.classe}
            onChange={e => update('classe', e.target.value)}
            disabled={!isSuper && !!form.id && !isNew}
          >
            {CLASSES.map(c => <option key={c} value={c}>{c}</option>)}
          </select>
        </div>
        <div className="field">
          <label>Prioridade</label>
          <select
            value={form.prioridade ? 'sim' : 'nao'}
            onChange={e => update('prioridade', e.target.value === 'sim')}
            disabled={!isSuper && !!form.id && !isNew}
          >
            <option value="nao">Não</option>
            <option value="sim">Sim</option>
          </select>
        </div>
        <div className="field">
          <label>Assunto</label>
          <input
            value={form.assunto}
            onChange={e => update('assunto', e.target.value)}
            readOnly={!isSuper && !!form.id && !isNew}
          />
        </div>
      </div>
      {/* 6. Transito em julgado */}
      <div className="form-grid-3">
        <div className="field">
          <label>Transito em Julgado</label>
          <input
            type="date"
            value={form.transitoEmJulgado || ''}
            onChange={e => update('transitoEmJulgado', e.target.value)}
            disabled={!isSuper && !!form.transitoEmJulgado && !isNew}
          />
          <div style={{ fontSize: 12, color: 'var(--muted)' }}>
            {form.transitoEmJulgado ? fmtDateBR(form.transitoEmJulgado) : 'Não transitou'}
          </div>
        </div>
        <div className="field"></div>
        <div className="field"></div>
      </div>

      {/* 7. Partes do Processo */}
      <div className="card">
        <h3>Partes do Processo</h3>
  
        {/* Autores */}
        <div className="form-grid-3">
          <div className="field">
            <label>Autor</label>
            <input id="autor-nome" placeholder="Nome do autor" />
          </div>
          <div className="field">
            <label>Procurador do Autor</label>
            <input id="autor-proc" placeholder="Nome do procurador do autor" />
          </div>
          <div className="field">
            <label>Ações</label>
            <button onClick={() => {
              const nome = String(document.getElementById('autor-nome').value || '').trim()
              const proc = String(document.getElementById('autor-proc').value || '').trim()
              if (!nome) { alert('Informe o nome do autor.'); return }
              setForm(prev => ({
                ...prev,
                autores: [...(prev.autores || []), nome],
                autoresProcuradores: [...(prev.autoresProcuradores || []), proc]
              }))
              document.getElementById('autor-nome').value = ''
              document.getElementById('autor-proc').value = ''
            }}>Adicionar Autor</button>
          </div>
        </div>
        <div className="table-wrapper" style={{ marginTop: 8 }}>
          <table className="list-table">
            <thead>
              <tr>
                <th>Autor</th>
                <th style={{ width: '220px' }}>Procurador</th>
                <th style={{ width: '140px' }}>Ações</th>
              </tr>
            </thead>
            <tbody>
              {(form.autores || []).map((a, i) => (
                <tr key={i}>
                  <td style={{ textAlign: 'center' }}>{a}</td>
                  <td style={{ textAlign: 'center' }}>{(form.autoresProcuradores || [])[i] || '-'}</td>
                  <td className="actions">
                    <div style={{ display: 'flex', gap: 6, justifyContent: 'center' }}>
                      {isSuper && (
                        <button className="small" onClick={() => {
                          const novoAutor = window.prompt('Autor:', a || '') ?? a
                          const novoProc = window.prompt('Procurador do Autor:', (form.autoresProcuradores || [])[i] || '') ?? (form.autoresProcuradores || [])[i]
                          setForm(prev => {
                            const autores = [...(prev.autores || [])]
                            const autoresProcuradores = [...(prev.autoresProcuradores || [])]
                            autores[i] = String(novoAutor || '').trim()
                            autoresProcuradores[i] = String(novoProc || '').trim()
                            return { ...prev, autores, autoresProcuradores }
                          })
                        }}>Editar</button>
                      )}
                      <button
                        className="small"
                        disabled={user?.matricula !== form.julgadorMatricula}
                        onClick={() => {
                          setForm(prev => {
                            const autores = (prev.autores || []).filter((_, idx) => idx !== i)
                            const autoresProcuradores = (prev.autoresProcuradores || []).filter((_, idx) => idx !== i)
                            return { ...prev, autores, autoresProcuradores }
                          })
                        }}
                      >Excluir</button>
                    </div>
                  </td>
                </tr>
              ))}
              {(form.autores || []).length === 0 && <tr><td colSpan={3} className="empty" style={{ textAlign: 'center' }}>Nenhum autor</td></tr>}
            </tbody>
          </table>
        </div>
  
        {/* Réus */}
        <div className="form-grid-3" style={{ marginTop: 16 }}>
          <div className="field">
            <label>Réu</label>
            <input id="reu-nome" placeholder="Nome do réu" />
          </div>
          <div className="field">
            <label>Procurador do Réu</label>
            <input id="reu-proc" placeholder="Nome do procurador do réu" />
          </div>
          <div className="field">
            <label>Ações</label>
            <button onClick={() => {
              const nome = String(document.getElementById('reu-nome').value || '').trim()
              const proc = String(document.getElementById('reu-proc').value || '').trim()
              if (!nome) { alert('Informe o nome do réu.'); return }
              setForm(prev => ({
                ...prev,
                reus: [...(prev.reus || []), nome],
                reusProcuradores: [...(prev.reusProcuradores || []), proc]
              }))
              document.getElementById('reu-nome').value = ''
              document.getElementById('reu-proc').value = ''
            }}>Adicionar Réu</button>
          </div>
        </div>
        <div className="table-wrapper" style={{ marginTop: 8 }}>
          <table className="list-table">
            <thead>
              <tr>
                <th>Réu</th>
                <th style={{ width: '220px' }}>Procurador</th>
                <th style={{ width: '140px' }}>Ações</th>
              </tr>
            </thead>
            <tbody>
              {(form.reus || []).map((r, i) => (
                <tr key={i}>
                  <td style={{ textAlign: 'center' }}>{r}</td>
                  <td style={{ textAlign: 'center' }}>{(form.reusProcuradores || [])[i] || '-'}</td>
                  <td className="actions">
                    <div style={{ display: 'flex', gap: 6, justifyContent: 'center' }}>
                      {isSuper && (
                        <button className="small" onClick={() => {
                          const novoReu = window.prompt('Réu:', r || '') ?? r
                          const novoProc = window.prompt('Procurador do Réu:', (form.reusProcuradores || [])[i] || '') ?? (form.reusProcuradores || [])[i]
                          setForm(prev => {
                            const reus = [...(prev.reus || [])]
                            const reusProcuradores = [...(prev.reusProcuradores || [])]
                            reus[i] = String(novoReu || '').trim()
                            reusProcuradores[i] = String(novoProc || '').trim()
                            return { ...prev, reus, reusProcuradores }
                          })
                        }}>Editar</button>
                      )}
                      <button
                        className="small"
                        disabled={user?.matricula !== form.julgadorMatricula}
                        onClick={() => {
                          setForm(prev => {
                            const reus = (prev.reus || []).filter((_, idx) => idx !== i)
                            const reusProcuradores = (prev.reusProcuradores || []).filter((_, idx) => idx !== i)
                            return { ...prev, reus, reusProcuradores }
                          })
                        }}
                      >Excluir</button>
                    </div>
                  </td>
                </tr>
              ))}
              {(form.reus || []).length === 0 && <tr><td colSpan={3} className="empty" style={{ textAlign: 'center' }}>Nenhum réu</td></tr>}
            </tbody>
          </table>
        </div>
      </div>
  
      {/* 7. Box de Custas */}
      <div className="card">
        <h3>Custas</h3>
        <div className="form-grid-3">
          <div className="field">
            <label>Pagador</label>
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 8 }}>
              <select id="custas-pagador-sel">
                {([...new Set([...(form.autores || []), ...(form.reus || [])])]).map(n => <option key={n} value={n}>{n}</option>)}
                <option value="__outro__">Outro (digitar)</option>
              </select>
              <input id="custas-pagador-outro" placeholder="Nome do pagador (se Outro)" />
            </div>
          </div>
          <div className="field">
            <label>Tipo</label>
            <select id="custas-tipo">
              {TIPOS_CUSTAS.map(t => <option key={t} value={t}>{t}</option>)}
            </select>
          </div>
          <div className="field">
            <label>Vencimento</label>
            <input type="date" id="custas-venc" />
          </div>
          <div className="field">
            <label>Data de Pagamento</label>
            <input type="date" id="custas-pagto" />
          </div>
          <div className="field">
            <label>Registro (Data/Hora do pagamento)</label>
            <input id="custas-dh-pagto" placeholder="AAAA-MM-DD HH:MM" />
          </div>
          <div className="field">
            <label>Desconto/Abatimento (R$)</label>
            <input type="number" id="custas-desc" defaultValue={0} />
          </div>
          <div className="field">
            <label>Ações</label>
            <button onClick={async () => {
              const pagSel = document.getElementById('custas-pagador-sel').value
              const pagOutro = document.getElementById('custas-pagador-outro').value.trim()
              const pagador = pagSel === '__outro__' ? pagOutro : pagSel
              const tipo = document.getElementById('custas-tipo').value
              const vencimento = document.getElementById('custas-venc').value
              const pagamento = document.getElementById('custas-pagto').value
              const dataHoraRegistro = document.getElementById('custas-dh-pagto').value.trim()
              const desconto = Number(document.getElementById('custas-desc').value || 0)
              const ano = String(form.dataInicio || '').slice(0, 4)
              const existentes = [
                ...(form.documentos || []),
                ...((form.custas || []).map(c => ({ protocolo: c.protocolo })))
              ]
              const protocolo = await gerarProtocoloDocumento(ano, existentes)
              const c = { pagador, tipo, vencimento, pagamento, desconto, protocolo, dataHoraRegistro }
              adicionarCusta(c)
            }}>Adicionar Custa</button>
          </div>
        </div>
      
      {/* Tabela de custas (dentro do box) */}
      <div className="table-wrapper" style={{ marginTop: 8 }}>
        <table className="list-table">
          <thead>
            <tr>
              <th style={{ width: '160px' }}>Protocolo</th>
              <th style={{ width: '160px' }}>Tipo</th>
              <th>Pagador</th>
              <th style={{ width: '140px' }}>Vencimento</th>
              <th style={{ width: '140px' }}>Pagamento</th>
              <th style={{ width: '140px' }}>Ações</th>
            </tr>
          </thead>
          <tbody>
            {(form.custas || []).map((c, i) => (
              <tr key={i}>
                <td style={{ textAlign: 'center' }}>{c.protocolo}</td>
                <td style={{ textAlign: 'center' }}>{c.tipo}</td>
                <td style={{ textAlign: 'center' }}>{c.pagador}</td>
                <td style={{ textAlign: 'center' }}>{fmtDateBR(c.vencimento)}</td>
                <td style={{ textAlign: 'center' }}>{fmtDateBR(c.pagamento)}</td>
                <td className="actions">
                  <div style={{ display: 'flex', gap: 6, justifyContent: 'center' }}>
                    {/* Definir pagamento manualmente por boleto */}
                    <button
                      className="small"
                      onClick={() => {
                        const pagamento = window.prompt('Pagamento (AAAA-MM-DD):', c.pagamento || '') ?? c.pagamento
                        if (pagamento) {
                          setForm(prev => {
                            const custas = [...(prev.custas || [])]
                            custas[i] = { ...custas[i], pagamento }
                            return { ...prev, custas }
                          })
                        }
                      }}
                    >
                      Pagamento
                    </button>
                    {isSuper && (
                      <button className="small" onClick={() => {
                        const pagador = window.prompt('Pagador:', c.pagador || '') ?? c.pagador
                        const tipo = window.prompt('Tipo:', c.tipo || '') ?? c.tipo
                        const vencimento = window.prompt('Vencimento (AAAA-MM-DD):', c.vencimento || '') ?? c.vencimento
                        const pagamento = window.prompt('Pagamento (AAAA-MM-DD):', c.pagamento || '') ?? c.pagamento
                        const dataHoraRegistro = window.prompt('Registro (AAAA-MM-DD HH:MM):', c.dataHoraRegistro || '') ?? c.dataHoraRegistro
                        const desconto = Number(window.prompt('Desconto:', String(c.desconto || 0)) ?? c.desconto)
                        const protocolo = window.prompt('Protocolo:', c.protocolo || '') ?? c.protocolo
                        const valor = calcularValorCusta(tipo)
                        setForm(prev => {
                          const custas = [...(prev.custas || [])]
                          custas[i] = { ...custas[i], pagador, tipo, vencimento, pagamento, desconto, protocolo, valor, dataHoraRegistro }
                          return { ...prev, custas }
                        })
                      }}>Editar</button>
                    )}
                    <button className="small" onClick={() => {
                      setForm(prev => ({ ...prev, custas: (prev.custas || []).filter((_, idx) => idx !== i) }))
                    }}>Excluir</button>
                  </div>
                </td>
              </tr>
            ))}
            {(form.custas || []).length === 0 && (
              <tr><td colSpan={7} className="empty" style={{ textAlign: 'center' }}>Nenhuma custa</td></tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
      {/* 8. Box de Documentos */}
      <div className="card">
        <h3>Documentos do Processo</h3>
        <div className="form-grid-3">
          <div className="field">
            <label>Definição</label>
            <select value={docDef} onChange={e => setDocDef(e.target.value)}>
              <option value="Autor">Autor</option>
              <option value="Reu">Reu</option>
              <option value="Juizo">Juizo</option>
              <option value="Terceiro Interessado">Terceiro Interessado</option>
            </select>
          </div>
          <div className="field">
            <label>Assunto</label>
            <select value={docAssunto} onChange={e => setDocAssunto(e.target.value)}>
              {(docDef === 'Juizo' ? assuntosJuizo : assuntosOutros).map(a => <option key={a} value={a}>{a}</option>)}
            </select>
          </div>
          <div className="field">
            <label>Data do Protocolo</label>
            <input type="date" id="doc-data" defaultValue={nowISODate()} />
          </div>
          {docDef === 'Juizo' ? (
            <div className="field col-span-3">
              <label>Conteúdo (Juízo)</label>
              {/* Toolbar de formatação */}
              <div style={{ display: 'flex', gap: 8, marginBottom: 8 }}>
                <button type="button" className="small" onClick={() => applyFormat('bold')}>Negrito</button>
                <button type="button" className="small" onClick={() => applyFormat('italic')}>Itálico</button>
                <button type="button" className="small" onClick={() => applyFormat('underline')}>Sublinhar</button>
              </div>
              {/* Área editável rica */}
              <div
                id="doc-conteudo"
                contentEditable
                style={{
                  width: '100%',
                  minHeight: 160,
                  border: '1px solid #ccc',
                  borderRadius: 4,
                  padding: 8
                }}
                placeholder="Conteúdo do documento do Juízo"
              ></div>

              {/* Anexo PDF opcional para Juízo */}
              <div style={{ marginTop: 12 }}>
                <label>Anexo (PDF opcional)</label>
                <input type="file" id="doc-upload-juizo" accept="application/pdf" />
              </div>
            </div>
          ) : (
            <div className="field col-span-3">
              <label>Upload do Documento</label>
              <input type="file" id="doc-upload" accept="application/pdf,image/*" />
            </div>
          )}
          <div className="field">
            <button onClick={async () => {
                const dataProtocolo = document.getElementById('doc-data').value
                const ano = String(dataProtocolo || nowISODate()).slice(0, 4)
                const existentes = [
                    ...(form.documentos || []),
                    ...((form.custas || []).map(c => ({ protocolo: c.protocolo })))
                ]
                const protocolo = await gerarProtocoloDocumento(ano, existentes)

                if (docDef === 'Juizo') {
                  const conteudo = document.getElementById('doc-conteudo').innerHTML
                  const fileInput = document.getElementById('doc-upload-juizo')
                  const file = fileInput && fileInput.files && fileInput.files[0]
                  const criadoPor = getUsuarioNomeCompleto(user, colabs) || ''
                  const criadoPorSetor = user?.setor || ''
                  const criadoPorUsuarioId = user?.id || user?.uid || ''
                  const criadoPorMatricula = user?.matricula || ''
                  if (file) {
                    const reader = new FileReader()
                    reader.onload = async () => {
                      const fileDataUrl = reader.result
                      const processoId = form.id || id || form.numero
                      const doc = {
                        protocoladoPor: origemFromDefinicao(docDef),
                        definicao: docDef,
                        assunto: docAssunto,
                        dataProtocolo,
                        isJuizo: true,
                        protocolo,
                        conteudo,
                        fileDataUrl,
                        criadoPor,
                        criadoPorSetor,
                        criadoPorUsuarioId,
                        criadoPorMatricula,
                      }
                      setForm(prev => {
                        const nextDocs = [...(prev.documentos || []), doc]
                        const isInicial = String(doc.assunto || '').toLowerCase() === 'inicial'
                        return { ...prev, documentos: nextDocs, ...(isInicial ? { documentoPrevento: protocolo } : {}) }
                      })
                      await saveDoc('processo_doc', { ...doc, processoId })
                      if (fileInput) fileInput.value = ''
                    }
                    reader.onerror = async () => {
                      const processoId = form.id || id || form.numero
                      const doc = {
                        protocoladoPor: origemFromDefinicao(docDef),
                        definicao: docDef,
                        assunto: docAssunto,
                        dataProtocolo,
                        isJuizo: true,
                        protocolo,
                        conteudo,
                        fileDataUrl: '',
                        criadoPor,
                        criadoPorSetor,
                        criadoPorUsuarioId,
                        criadoPorMatricula,
                      }
                      setForm(prev => {
                        const nextDocs = [...(prev.documentos || []), doc]
                        const isInicial = String(doc.assunto || '').toLowerCase() === 'inicial'
                        return { ...prev, documentos: nextDocs, ...(isInicial ? { documentoPrevento: protocolo } : {}) }
                      })
                      await saveDoc('processo_doc', { ...doc, processoId })
                      if (fileInput) fileInput.value = ''
                    }
                    reader.readAsDataURL(file)
                  } else {
                    const processoId = form.id || id || form.numero
                    const doc = {
                      protocoladoPor: origemFromDefinicao(docDef),
                      definicao: docDef,
                      assunto: docAssunto,
                      dataProtocolo,
                      isJuizo: true,
                      protocolo,
                      conteudo,
                      fileDataUrl: '',
                      criadoPor,
                      criadoPorSetor,
                      criadoPorUsuarioId,
                      criadoPorMatricula,
                    }
                    setForm(prev => {
                      const nextDocs = [...(prev.documentos || []), doc]
                      const isInicial = String(doc.assunto || '').toLowerCase() === 'inicial'
                      return { ...prev, documentos: nextDocs, ...(isInicial ? { documentoPrevento: protocolo } : {}) }
                    })
                    await saveDoc('processo_doc', { ...doc, processoId })
                    const fileInput = document.getElementById('doc-upload-juizo')
                    if (fileInput) fileInput.value = ''
                  }
                } else {
                  const fileInput = document.getElementById('doc-upload')
                  const file = fileInput && fileInput.files && fileInput.files[0]
                  if (file) {
                    const reader = new FileReader()
                    reader.onload = async () => {
                      const fileDataUrl = reader.result
                      const processoId = form.id || id || form.numero
                      const doc = {
                        protocoladoPor: origemFromDefinicao(docDef),
                        definicao: docDef,
                        assunto: docAssunto,
                        dataProtocolo,
                        isJuizo: false,
                        protocolo,
                        conteudo: '',
                        fileDataUrl,
                      }
                      setForm(prev => {
                        const nextDocs = [...(prev.documentos || []), doc]
                        const isInicial = String(doc.assunto || '').toLowerCase() === 'inicial'
                        return { ...prev, documentos: nextDocs, ...(isInicial ? { documentoPrevento: protocolo } : {}) }
                      })
                      await saveDoc('processo_doc', { ...doc, processoId })
                    }
                    reader.onerror = async () => {
                      const processoId = form.id || id || form.numero
                      const doc = {
                        protocoladoPor: origemFromDefinicao(docDef),
                        definicao: docDef,
                        assunto: docAssunto,
                        dataProtocolo,
                        isJuizo: false,
                        protocolo,
                        conteudo: '',
                        fileDataUrl: '',
                      }
                      setForm(prev => {
                        const nextDocs = [...(prev.documentos || []), doc]
                        const isInicial = String(doc.assunto || '').toLowerCase() === 'inicial'
                        return { ...prev, documentos: nextDocs, ...(isInicial ? { documentoPrevento: protocolo } : {}) }
                      })
                      await saveDoc('processo_doc', { ...doc, processoId })
                    }
                    reader.readAsDataURL(file)
                  } else {
                    const processoId = form.id || id || form.numero
                    const doc = {
                      protocoladoPor: origemFromDefinicao(docDef),
                      definicao: docDef,
                      assunto: docAssunto,
                      dataProtocolo,
                      isJuizo: false,
                      protocolo,
                      conteudo: '',
                      fileDataUrl: '',
                    }
                    setForm(prev => {
                      const nextDocs = [...(prev.documentos || []), doc]
                      const isInicial = String(doc.assunto || '').toLowerCase() === 'inicial'
                      return { ...prev, documentos: nextDocs, ...(isInicial ? { documentoPrevento: protocolo } : {}) }
                    })
                    await saveDoc('processo_doc', { ...doc, processoId })
                  }
                }
            }}>Salvar Documento</button>
          </div>
        </div>

        <div className="table-wrapper" style={{ marginTop: 8 }}>
            <table className="list-table">
                <thead>
                <tr>
                    <th style={{ width: '160px' }}>Protocolo</th>
                    <th style={{ width: '160px' }}>Data</th>
                    <th>Assunto</th>
                    <th style={{ width: '160px' }}>Origem</th>
                    <th>Criado Por</th>
                    <th style={{ width: '140px' }}>Ações</th>
                </tr>
                </thead>
                <tbody>
                {(form.documentos || []).map((d, i) => (
                    <tr key={i}>
                    <td style={{ textAlign: 'center' }}>{d.protocolo}</td>
                    <td style={{ textAlign: 'center' }}>{fmtDateBR(d.dataProtocolo)}</td>
                    <td style={{ textAlign: 'center' }}>{d.assunto}</td>
                    <td style={{ textAlign: 'center' }}>{d.protocoladoPor}</td>
                    <td style={{ textAlign: 'center' }}>{d.criadoPor} </td>
                    <td className="actions">
                        <div style={{ display: 'flex', gap: 6, justifyContent: 'center' }}>
                        {/* Visualizar/Abrir */}
                        {d.isJuizo ? (
                          <>
                            <button className="small" onClick={() => gerarPdfJuizo(d)}>Visualizar</button>
                            <button
                              className="small"
                              onClick={() => {
                                if (d.fileDataUrl) {
                                  const w = window.open('', '_blank')
                                  w.document.write(`<iframe src="${d.fileDataUrl}" style="width:100%;height:100vh;border:0;"></iframe>`)
                                  w.document.close(); w.focus()
                                }
                              }}
                              disabled={!d.fileDataUrl}
                            >
                              Anexo
                            </button>
                          </>
                        ) : (
                          <button
  className="small"
  onClick={() => {
    // Detecta documento de Custas pelo assunto/definição/tipo
    const isCustasDoc = String(d.definicao || d.assunto || d.tipo || '').toLowerCase().includes('custas')
    if (isCustasDoc) {
      const c = (form.custas || []).find(x => String(x.protocolo) === String(d.protocolo))
      if (!c) {
        alert('Custas não encontradas para este protocolo.')
        return
      }
      // Referência: data de pagamento (se houver) ou data atual
      gerarBoleto(c)
      return
    }
    // Não é custas: abre anexo se houver
    if (d.fileDataUrl) {
      const w = window.open('', '_blank')
      w.document.write(`<iframe src="${d.fileDataUrl}" style="width:100%;height:100vh;border:0;"></iframe>`)
      w.document.close(); w.focus()
    } else {
      alert('Nenhum anexo disponível para este documento.')
    }
  }}
>
  Abrir
</button>
                        )}
                        {/* Editar protocolo/data (superusuário) */}
                        {isSuper && (
                            <button className="small" onClick={() => {
                              setForm(prev => {
                                const atual = (prev.documentos || [])[i] || d
                                const novoProt = window.prompt('Novo protocolo do documento:', atual.protocolo || '') ?? atual.protocolo
                                const novaData = window.prompt('Nova data de protocolo (AAAA-MM-DD):', atual.dataProtocolo || '') ?? atual.dataProtocolo
                                const novoAssunto = window.prompt('Assunto:', atual.assunto || '') ?? atual.assunto

                                const sugDef = atual.definicao || (atual.isJuizo ? 'Juizo' : (atual.protocoladoPor === 'Sistema' ? 'Sistema' : 'Autor'))
                                const defRaw = window.prompt('Origem/Definição (Juizo, Autor, Reu, Terceiro Interessado, Sistema):', sugDef) ?? sugDef
                                const defNorm = String(defRaw || '').trim().toLowerCase()
                                const novaDefinicao =
                                  defNorm === 'juizo' ? 'Juizo'
                                  : defNorm === 'autor' ? 'Autor'
                                  : defNorm === 'réu' || defNorm === 'reu' ? 'Reu'
                                  : defNorm.startsWith('terceiro') ? 'Terceiro Interessado'
                                  : defNorm === 'sistema' || defNorm === 'custas' ? 'Custas'
                                  : (atual.definicao || 'Juizo')

                                const novoCriadoPor = window.prompt('Criado por (nome completo):', atual.criadoPor || getUsuarioNomeCompleto(user, colabs) || '') ?? (atual.criadoPor || getUsuarioNomeCompleto(user, colabs) || '')
                                const novoCriadoPorMatricula = window.prompt('Matrícula do criador:', atual.criadoPorMatricula || user?.matricula || '') ?? (atual.criadoPorMatricula || user?.matricula || '')

                                const novoProtFmt = normalizeProtocolo(novoProt, (novaData || atual.dataProtocolo || nowISODate()))
                                const novoProtocoladoPor = (novaDefinicao === 'Custas') ? 'Sistema' : origemFromDefinicao(novaDefinicao)
                                const novoIsJuizo = (novaDefinicao === 'Juizo')

                                const docs = [...(prev.documentos || [])]
                                docs[i] = {
                                  ...atual,
                                  protocolo: novoProtFmt,
                                  dataProtocolo: String(novaData || '').trim(),
                                  assunto: String(novoAssunto || '').trim(),
                                  definicao: novaDefinicao,
                                  protocoladoPor: novoProtocoladoPor,
                                  isJuizo: novoIsJuizo,
                                  criadoPor: String(novoCriadoPor || '').trim(),
                                  criadoPorMatricula: String(novoCriadoPorMatricula || '').trim(),
                                }
                                return { ...prev, documentos: docs }
                              })
                            }}>Editar</button>
                        )}
                        {/* Excluir (restrito ao julgador) */}
                        <button className="small" disabled={user?.matricula !== form.julgadorMatricula} onClick={() => {
                            setForm(prev => ({ ...prev, documentos: (prev.documentos || []).filter((_, idx) => idx !== i) }))
                        }}>Excluir</button>
                        </div>
                    </td>
                    </tr>
                ))}
                {(form.documentos || []).length === 0 && (
                    <tr>
                    <td colSpan={5} className="empty" style={{ textAlign: 'center' }}>Nenhum documento</td>
                    </tr>
                )}
                </tbody>
            </table>
        </div>
        </div>

      {/* 9. Box de Tramitações */}
      <div className="card">
        <h3>Tramitações</h3>
        <div className="form-grid-3">
          <div className="field">
            <label>Destino</label>
            <select id="tram-destino">
              {SETORES.concat(['Arquivo']).map(s => <option key={s} value={s}>{s}</option>)}
            </select>
          </div>
          <div className="field">
            <label>Data e hora do envio (dd/mm/aaaa hh:mm)</label>
            <input id="tram-dh-envio" defaultValue={fmtDateTimeBR(nowISODateTime())} />
          </div>
          <div className="field">
            <label>Informação</label>
            <input id="tram-info" />
          </div>
          <div className="field">
            <button onClick={() => {
              const destino = document.getElementById('tram-destino').value
              const info = document.getElementById('tram-info').value
              const enviadoPor = getUsuarioNomeCompleto(user, colabs) || ''
              // Origem: se última tramitação teve destino "Arquivo", próxima origem = "Arquivo"
              const last = (form.tramitacoes || []).length ? form.tramitacoes[form.tramitacoes.length - 1] : null
              const lastDestLow = String(last?.destino || '').trim().toLowerCase()
              const setorOrigem = lastDestLow === 'arquivo' ? 'Arquivo' : (user?.setor || '')
              const val = document.getElementById('tram-dh-envio').value
              const parsed = parseDateTimeBR(val)
              const dataHoraEnvio = parsed || nowISODateTime()
              const t = { destino, dataHoraEnvio, info, enviadoPor, setorOrigem, recebidoPor: '', dataHoraRecebimento: '' }
              setForm(prev => ({ ...prev, tramitacoes: [...(prev.tramitacoes || []), t] }))
            }}>Tramitar</button>
          </div>
        </div>
      
        <div className="table-wrapper" style={{ marginTop: 8 }}>
            <table className="list-table">
                <thead>
                <tr>
                    <th style={{ width: '120px' }}>Origem</th>
                    <th style={{ width: '120px' }}>Destino</th>
                    <th>Enviado por</th>
                    <th style={{ width: '135px' }}>Envio</th>
                    <th>Recebido por</th>
                    <th style={{ width: '135px' }}>Recebimento</th>
                    <th>Informação</th>
                    <th style={{ width: '140px' }}>Ações</th>
                </tr>
                </thead>
                <tbody>
                {(form.tramitacoes || []).map((t, i) => {
                    const recebido = !!t.dataHoraRecebimento
                    return (
                    <tr key={i}>
                        <td style={{ textAlign: 'center' }}>{t.setorOrigem}</td>
                        <td style={{ textAlign: 'center' }}>{t.destino}</td>
                        <td style={{ textAlign: 'center' }}>{t.enviadoPor}</td>
                        <td style={{ textAlign: 'center' }}>{fmtDateTimeBR(t.dataHoraEnvio)}</td>
                        <td style={{ textAlign: 'center' }}>{t.recebidoPor || '-'}</td>
                        <td style={{ textAlign: 'center' }}>{t.dataHoraRecebimento ? fmtDateTimeBR(t.dataHoraRecebimento) : '-'}</td>
                        <td style={{ textAlign: 'center' }}>{t.info || '-'}</td>
                        <td className="actions">
                        <button
                            className="small"
                            disabled={recebido}
                            onClick={() => {
                            setForm(prev => {
                                const arr = [...prev.tramitacoes]
                                arr[i] = { ...arr[i], recebidoPor: getUsuarioNomeCompleto(user, colabs) || '', dataHoraRecebimento: nowISODateTime() }
                                return { ...prev, tramitacoes: arr }
                            })
                            }}
                        >
                            Receber
                        </button>
                        {isSuper && (
                            <button
                            className="small"
                            onClick={() => {
                                const setorOrigem = window.prompt('Setor Origem:', t.setorOrigem || '') ?? t.setorOrigem
                                const destino = window.prompt('Destino:', t.destino || '') ?? t.destino
                                const enviadoPor = window.prompt('Enviado Por:', t.enviadoPor || '') ?? t.enviadoPor
                                const recebidoPor = window.prompt('Recebido Por:', t.recebidoPor || '') ?? t.recebidoPor

                                const sugEnv = t.dataHoraEnvio ? fmtDateTimeBR(t.dataHoraEnvio) : fmtDateTimeBR(nowISODateTime())
                                const sugRec = t.dataHoraRecebimento ? fmtDateTimeBR(t.dataHoraRecebimento) : ''
                                const envRaw = window.prompt('Envio (dd/mm/aaaa hh:mm):', sugEnv) ?? sugEnv
                                const recRaw = window.prompt('Recebimento (dd/mm/aaaa hh:mm):', sugRec) ?? sugRec
                                const dataHoraEnvio = parseDateTimeBR(envRaw) || t.dataHoraEnvio
                                const dataHoraRecebimento = recRaw ? (parseDateTimeBR(recRaw) || t.dataHoraRecebimento) : t.dataHoraRecebimento

                                const info = window.prompt('Informação:', t.info || '') ?? t.info

                                setForm(prev => {
                                    const arr = [...prev.tramitacoes]
                                    arr[i] = { ...arr[i], setorOrigem, destino, enviadoPor, recebidoPor, dataHoraEnvio, dataHoraRecebimento, info }
                                    return { ...prev, tramitacoes: arr }
                                })
                            }}
                            >
                            Editar
                            </button>
                        )}
                        <button
                            className="small"
                            onClick={() => {
                            setForm(prev => ({ ...prev, tramitacoes: (prev.tramitacoes || []).filter((_, idx) => idx !== i) }))
                            }}
                        >
                            Excluir
                        </button>
                        </td>
                    </tr>
                    )
                })}
                {(form.tramitacoes || []).length === 0 && (
                    <tr>
                    <td colSpan={8} className="empty" style={{ textAlign: 'center' }}>Nenhuma tramitação</td>
                    </tr>
                )}
                </tbody>
            </table>
            </div>
        </div>


      {/* 10. Box de Audiências */}
      <div className="card">
        <h3>Audiências</h3>
        <div className="form-grid-3">
          <div className="field">
            <label>Data e hora da audiência</label>
            <input id="aud-dh" placeholder="AAAA-MM-DD HH:MM" />
          </div>
          <div className="field">
            <label>Assunto</label>
            <select id="aud-assunto">
              <option>Conciliação</option>
              <option>Instrução e Julgamento</option>
              <option>Classificação</option>
              <option>Readaptação</option>
            </select>
          </div>
          <div className="field">
            <label>Realizada em (dd/mm/aaaa hh:mm)</label>
            <input id="aud-realizado" placeholder="dd/mm/aaaa hh:mm" />
          </div>
          <div className="field">
            <button onClick={() => {
              const dataHora = document.getElementById('aud-dh').value
              const assunto = document.getElementById('aud-assunto').value
              const realizadaEmRaw = document.getElementById('aud-realizado').value
              const realizadaEm = realizadaEmRaw ? parseDateTimeBR(realizadaEmRaw) : ''
              const t = { dataHora, assunto, realizadaEm }
              setForm(prev => ({ ...prev, audiencias: [...(prev.audiencias || []), t] }))
            }}>Adicionar</button>
          </div>
        </div>

        <div className="table-wrapper" style={{ marginTop: 8 }}>
          <table className="list-table">
            <thead>
              <tr>
                <th style={{ width: '160px' }}>Data/Hora</th>
                <th>Assunto</th>
                <th style={{ width: '180px' }}>Realização</th>
                <th style={{ width: '140px' }}>Ações</th>
              </tr>
            </thead>
            <tbody>
              {(form.audiencias || []).map((a, i) => (
                <tr key={i}>
                  <td style={{ textAlign: 'center' }}>{fmtDateTimeBR(a.dataHora)}</td>
                  <td style={{ textAlign: 'center' }}>{a.assunto}</td>
                  <td style={{ textAlign: 'center' }}>{a.realizadaEm ? fmtDateTimeBR(a.realizadaEm) : '-'}</td>
                  <td className="actions">
                    <div style={{ display: 'flex', gap: 6, justifyContent: 'center' }}>
                      {isSuper && (
                        <button className="small" onClick={() => {
                          const dataHoraRaw = window.prompt('Data/Hora (dd/mm/aaaa hh:mm):', fmtDateTimeBR(a.dataHora) || fmtDateTimeBR(nowISODateTime())) ?? fmtDateTimeBR(a.dataHora)
                          const realizadaEmRaw = window.prompt('Realizada em (dd/mm/aaaa hh:mm):', a.realizadaEm ? fmtDateTimeBR(a.realizadaEm) : '') ?? (a.realizadaEm ? fmtDateTimeBR(a.realizadaEm) : '')
                          const assunto = window.prompt('Assunto:', a.assunto || '') ?? a.assunto
                          const dataHora = parseDateTimeBR(dataHoraRaw) || a.dataHora
                          const realizadaEm = realizadaEmRaw ? (parseDateTimeBR(realizadaEmRaw) || a.realizadaEm) : a.realizadaEn
                          setForm(prev => {
                            const arr = [...(prev.audiencias || [])]
                            arr[i] = { ...arr[i], dataHora, realizadaEm, assunto }
                            return { ...prev, audiencias: arr }
                          })
                        }}>Editar</button>
                      )}
                      <button className="small" onClick={() => {
                        setForm(prev => ({ ...prev, audiencias: (prev.audiencias || []).filter((_, idx) => idx !== i) }))
                      }}>Excluir</button>
                    </div>
                  </td>
                </tr>
              ))}
              {(form.audiencias || []).length === 0 && (
                <tr><td colSpan={4} className="empty" style={{ textAlign: 'center' }}>Nenhuma audiência</td></tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}