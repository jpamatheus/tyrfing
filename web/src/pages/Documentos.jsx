import React, { useEffect, useState, useRef, useMemo } from 'react'
import { useOutletContext } from 'react-router-dom'
import { listDocs, saveDoc, deleteDoc, saveRegulamentoPDF, getRegulamentoPDFDataUrl } from '../api/documentosClient'
import { listColaboradores } from '../api/colaboradoresClient'
import { isSuperUser } from '../api/authClient'

export default function DocumentosPage() {
  const { user } = useOutletContext() || {}
  const isSuper = isSuperUser(user)
  const isLider = user?.role === 'nivel1'
  const [tab, setTab] = useState('memorandos')
  const [items, setItems] = useState([])
  const [query, setQuery] = useState('')

  // Form principal — inclui data e protocolo; descrição armazena HTML
  const [form, setForm] = useState({
    id: '',
    titulo: '',
    texto: '',
    autor: '',     // nome completo do colaborador; sempre bloqueado
    autorFuncao: '', // função de quem cadastrou (não usar cargo)
    autorMatricula: '', // matrícula de quem cadastrou
    setor: '',
    data: '',      // ISO yyyy-mm-dd
    protocolo: ''  // M-AAAA.xxx | R-AAAA.xxx | E-AAAA.xxx
  })

  // Dados do autor (para PDF)
  const [autorInfo, setAutorInfo] = useState({ nome: '', funcao: '', matricula: '' })

  // Editor rico
  const editorRef = useRef(null)
  function applyFormat(cmd) { document.execCommand(cmd, false, null) }
  function onEditorInput() {
    const html = editorRef.current?.innerHTML || ''
    setForm(prev => ({ ...prev, texto: html }))
  }
  function setEditorHtml(html) {
    if (editorRef.current) editorRef.current.innerHTML = html || ''
  }

  // Helpers de data e protocolo
  function parseISODateLocal(iso) {
    if (!iso) return null
    const [y, m, d] = String(iso).split('-').map(Number)
    if (!y || !m || !d) return null
    return new Date(y, m - 1, d) // interpreta como data local
  }
  function formatDateBR(iso) {
    const dt = parseISODateLocal(iso)
    if (!dt) return ''
    const dd = String(dt.getDate()).padStart(2, '0')
    const mm = String(dt.getMonth() + 1).padStart(2, '0')
    const yyyy = dt.getFullYear()
    return `${dd}/${mm}/${yyyy}`
  }
  function formatDateLong(iso) {
    const dt = parseISODateLocal(iso)
    if (!dt) return ''
    const meses = ['janeiro','fevereiro','março','abril','maio','junho','julho','agosto','setembro','outubro','novembro','dezembro']
    return `${dt.getDate()} de ${meses[dt.getMonth()]} de ${dt.getFullYear()}`
  }
  function isoDateLocal(date = new Date()) {
    const y = date.getFullYear()
    const m = String(date.getMonth() + 1).padStart(2, '0')
    const d = String(date.getDate()).padStart(2, '0')
    return `${y}-${m}-${d}`
  }

  function letterByTab(t) {
    return t === 'memorandos' ? 'M' : (t === 'requisicoes' ? 'R' : 'E')
  }
  function computeNextProtocol(t, dateISO, existingList) {
    const year = String(dateISO || '').slice(0, 4)
    const letter = letterByTab(t)
    const list = Array.isArray(existingList) ? existingList : []
    const sameYear = list.filter(d => String(d.protocolo || '').startsWith(`${letter}-${year}`))
    const seqs = sameYear
      .map(d => String(d.protocolo || '').split('.')[1])
      .map(s => parseInt(s || '0', 10))
      .filter(n => !Number.isNaN(n))
    const next = (seqs.length ? Math.max(...seqs) + 1 : 1)
    const seqStr = String(next).padStart(3, '0')
    return `${letter}-${year}.${seqStr}`
  }

  // Carrega lista e preenche Autor + Setor + Data + Protocolo inicial
  useEffect(() => {
    ;(async () => {
      const itemsList = await listDocs(tab)
      setItems(itemsList)
      const setorDefault = isSuper ? '' : (user?.setor || 'Geral')
      const defaultDate = isoDateLocal()  // <-- evita UTC e o "dia anterior"

      try {
        const colabs = await listColaboradores()
        const me =
          (user?.matricula && (colabs || []).find(c => String(c.matricula) === String(user.matricula))) ||
          ((user?.username || '') && (colabs || []).find(c => String(c.login || '').toLowerCase() === String(user.username).toLowerCase()))
        const nomeCompleto = me?.nome || ''
        setAutorInfo({ nome: nomeCompleto, funcao: me?.funcao || '', matricula: me?.matricula || '' })
        setForm(prev => ({
          ...prev,
          autor: nomeCompleto,
          autorFuncao: me?.funcao || '',
          autorMatricula: me?.matricula || '',
          setor: setorDefault,
          data: prev.data || defaultDate,
          protocolo: prev.protocolo || computeNextProtocol(tab, (prev.data || defaultDate), itemsList)
        }))
      } catch {
        setAutorInfo({ nome: '', funcao: '', matricula: '' })
        setForm(prev => ({
          ...prev,
          autor: '',
          autorFuncao: '',
          autorMatricula: '',
          setor: setorDefault,
          data: prev.data || defaultDate,
          protocolo: prev.protocolo || computeNextProtocol(tab, (prev.data || defaultDate), itemsList)
        }))
      }
      setEditorHtml('')
    })()
  }, [tab, isSuper, user?.username, user?.setor, user?.matricula])

  // Editar item: carrega HTML no editor
  function handleEdit(it) {
    setForm({ ...it })
    setEditorHtml(it.texto || '')
  }

  // Salvar (mantém protocolo)
  async function handleSave() {
    const proto = form.protocolo || computeNextProtocol(tab, form.data, items)
    const payload = { ...form, protocolo: proto }
    await saveDoc(tab, payload)
    const itemsList = await listDocs(tab)
    setItems(itemsList)
    setForm({
      id: '',
      titulo: '',
      texto: '',
      autor: autorInfo.nome || '',
      autorFuncao: autorInfo.funcao || '',
      autorMatricula: autorInfo.matricula || '',
      setor: isSuper ? '' : (user?.setor || 'Geral'),
      data: isoDateLocal(),  // mantém data local
      protocolo: ''
    })
    setEditorHtml('')
  }

  async function handleDelete(id) {
    await deleteDoc(tab, id)
    const itemsList = await listDocs(tab)
    setItems(itemsList)
  }

  async function handleUploadRegulamento(e) {
    const f = e.target.files?.[0]
    if (!f) return
    try {
      await saveRegulamentoPDF(f)
      alert('Regulamento carregado com sucesso.')
    } catch {
      alert('Falha ao carregar Regulamento. Tente novamente.')
    } finally {
      // limpa input para permitir reupload do mesmo arquivo
      e.target.value = ''
    }
  }

  async function handleViewRegulamento() {
    const url = await getRegulamentoPDFDataUrl()
    if (!url) {
      alert('Nenhum Regulamento Interno carregado ainda.')
      return
    }
    const w = window.open()
    w.document.write(`<iframe src="${url}" style="width:100%;height:100%;border:0"></iframe>`)
  }

  // PDFs — CSS comum (margens ABNT via padding)
  function commonCss(bgUrl) {
    return `
@page { size: A4; margin: 0; }
html, body { margin: 0; font-family: Arial, sans-serif; -webkit-print-color-adjust: exact; print-color-adjust: exact; }
.bg { position: fixed; inset: 0; background: url('${bgUrl}') no-repeat center center; background-size: cover; z-index: -1; }
/* Margens ABNT via padding: topo 3cm, direita 2cm, baixo 2cm, esquerda 3cm */
.sheet { position: relative; padding: 4.25cm 3cm 2.25cm 3cm; -webkit-box-decoration-break: clone; box-decoration-break: clone; }
p, li { line-height: 1.5; widows: 3; orphans: 3; }
.header, .footer, .signs, .sign { page-break-inside: avoid; }
.center { text-align: center; }
.justify { text-align: justify; }
.bold { font-weight: 700; }
.title { font-size: 16px; font-weight: 700; margin-bottom: 12px; text-align: justify; }
.line { display: flex; left-content: space-between; margin-bottom: 12px; }
.footer { margin-top: 40px; text-align: center; }
.signs { margin-top: 80px; text-align: center; }
.sign { font-weight: 700; margin-top: 12px; }
    `
  }
  function openHtml(html) {
    const w = window.open('', '_blank')
    w.document.write(html)
    w.document.close()
    w.focus()
  }

  function gerarMemorandoPDF(doc) {
    const bg = setorToFundo(doc.setor || user?.setor, 'Huargos')
    const dataBR = formatDateBR(doc.data)
    const dataLong = formatDateLong(doc.data)
    const autorNome = doc.autor || ''
    const autorFuncao = (doc.autorFuncao || '').toUpperCase()
    const autorMatricula = doc.autorMatricula || ''
    const html = `
<!doctype html><html><head><meta charset="utf-8" />
<title>Memorando ${doc.protocolo || ''}</title>
<style>${commonCss(bg)}</style></head>
<body>
  <div class="bg"></div>
  <div class="sheet">
    <div class="title">MEMORANDO</div>
    <div class="line"><div class="bold">Número:</div><div>${doc.protocolo || ''}</div></div>
    <div class="line"><div class="bold">Data:</div><div>${dataBR}</div></div>
    <div class="line"><div class="bold">Assunto:</div><div>${doc.titulo || ''}</div></div>
    <div class="content justify">${doc.texto || ''}</div>
    <div class="footer">Belém/PA, ${dataLong}</div>
    <div class="signs">
      <div class="sign">${autorNome}</div>
      <div class="sign">${autorFuncao ? `${autorFuncao} - ` : ''}${autorMatricula}</div>
    </div>
  </div>
</body></html>`
    openHtml(html)
  }

  function gerarRequisicaoPDF(doc) {
    const bg = setorToFundo(doc.setor || user?.setor, 'Huargos')
    const dataLong = formatDateLong(doc.data)
    const autorNome = doc.autor || ''
    const autorFuncao = (doc.autorFuncao || '').toUpperCase()
    const autorMatricula = doc.autorMatricula || ''
    const html = `
<!doctype html><html><head><meta charset="utf-8" />
<title>Requisição ${doc.protocolo || ''}</title>
<style>${commonCss(bg)}</style></head>
<body>
  <div class="bg"></div>
  <div class="sheet">
    <div class="title bold">REQUISIÇÃO - ${doc.protocolo || ''}</div>
    <div class="content justify">${doc.texto || ''}</div>
    <div class="footer">${dataLong}</div>
    <div class="signs">
      <div class="sign">${autorNome}</div>
      <div class="sign">${autorFuncao ? `${autorFuncao} - ` : ''}${autorMatricula}</div>
    </div>
  </div>
</body></html>`
    openHtml(html)
  }

  function gerarEmendaPDF(doc) {
    const bg = `/assets/images/Huargos-fundo.jpg`
    const dataLong = formatDateLong(doc.data)
    const autorNome = doc.autor || ''
    const autorFuncao = (doc.autorFuncao || '').toUpperCase()
    const boldLider = `${autorFuncao || 'LÍDER'}, ${autorNome}`
    const html = `
<!doctype html><html><head><meta charset="utf-8" />
<title>Emenda ${doc.protocolo || ''}</title>
<style>${commonCss(bg)}</style></head>
<body>
  <div class="bg"></div>
  <div class="sheet">
    <div class="justify bold">Emenda ao regulamento Interno de Huargos nº ${doc.protocolo || ''}</div>
    <div style="text-align: right; font-weight: 700; margin-top: 8px;">${(doc.titulo || '')}</div>
    <div style="text-align: right; font-weight: 700; margin-bottom: 16px;">Publicado em: ${dataLong}</div>
    <div class="justify" style="width: 50%; margin-top: 8px;">
      O <span class="bold">${boldLider}</span>, pelo poder que a ele cabe, vem, por meio deste, apresentar esta emenda, a qual reza que:
    </div>
    <div class="content justify" style="margin-top: 10px;">${doc.texto || ''}</div>
  </div>
</body></html>`
    openHtml(html)
  }

  function gerarPDF(doc) {
    if (tab === 'memorandos') return gerarMemorandoPDF(doc)
    if (tab === 'requisicoes') return gerarRequisicaoPDF(doc)
    return gerarEmendaPDF(doc)
  }

  const canCreateEmendas = isSuper || isLider

  // Filtro da lista (título, protocolo, autor, setor)
  const filtered = useMemo(() => {
    const q = String(query || '').trim().toLowerCase()
    const base = Array.isArray(items) ? items : [] // garante array
    if (!q) return base
    return base.filter(it => (
      String(it.titulo || '').toLowerCase().includes(q) ||
      String(it.protocolo || '').toLowerCase().includes(q) ||
      String(it.autor || '').toLowerCase().includes(q) ||
      String(it.setor || '').toLowerCase().includes(q)
    ))
  }, [items, query])

  return (
    <div className="page documentos" style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
      <div className="list-header" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <h2>Documentos</h2>
        <div className="actions" style={{ display: 'flex', gap: 8 }}>
          {isSuper && (
            <label className="primary">
              Upload Regulamento Interno
              <input type="file" accept="application/pdf" style={{ display: 'none' }} onChange={handleUploadRegulamento} />
            </label>
          )}
          <button className="primary" onClick={handleViewRegulamento}>Visualizar Regulamento Interno</button>
        </div>
      </div>

      {/* Abas */}
      <div className="tabs" style={{ marginBottom: 4, display: 'flex', gap: 8 }}>
        <button className={tab === 'memorandos' ? 'active' : ''} onClick={() => setTab('memorandos')}>Memorandos</button>
        <button className={tab === 'requisicoes' ? 'active' : ''} onClick={() => setTab('requisicoes')}>Requisições</button>
        <button className={tab === 'emendas' ? 'active' : ''} onClick={() => setTab('emendas')}>Emendas</button>
      </div>

      {/* Formulário — agora com padrão form-grid-3 (3 colunas, gaps maiores) */}
      <div className="card" style={{ padding: 16 }}>
        <div className="form-grid-3">
          {/* 1. Título (colunas 1–2) e Protocolo (coluna 3) */}
          <div className="field col-span-2">
            <label>Título</label>
            <input value={form.titulo} onChange={e => setForm(prev => ({ ...prev, titulo: e.target.value }))} />
          </div>
          <div className="field">
            <label>Protocolo</label>
            <input readOnly value={form.protocolo} placeholder="Gerado automaticamente" />
          </div>

          {/* 2. Data, Autor, Setor */}
          <div className="field">
            <label>Data</label>
            <input type="date" value={form.data || ''} onChange={e => onChangeDate(e.target.value)} />
          </div>
          <div className="field">
            <label>Autor</label>
            <input disabled value={form.autor} placeholder="(nome do colaborador)" />
          </div>
          <div className="field">
            <label>Setor</label>
            <input disabled value={form.setor} placeholder={isSuper ? '(definido automaticamente)' : ''} />
          </div>

          {/* 3. Descrição (ocupando as 3 colunas) com editor rico */}
          <div className="field col-span-3">
            <label>Descrição</label>
            <div style={{ marginBottom: 8, display: 'flex', gap: 8 }}>
              <button type="button" onClick={() => applyFormat('bold')}>Negrito</button>
              <button type="button" onClick={() => applyFormat('italic')}>Itálico</button>
              <button type="button" onClick={() => applyFormat('underline')}>Sublinhar</button>
            </div>
            <div
              ref={editorRef}
              contentEditable
              onInput={onEditorInput}
              style={{ minHeight: 140, border: '1px solid var(--border)', padding: 8, borderRadius: 4, background: 'var(--bg)' }}
            />
          </div>
        </div>

        <div className="actions" style={{ marginTop: 12, display: 'flex', gap: 8 }}>
          {(tab !== 'emendas' || canCreateEmendas) ? (
            <button className="primary" onClick={handleSave}>{form.id ? 'Atualizar' : 'Salvar'}</button>
          ) : (
            <button className="primary" disabled title="Somente Líder ou Superusuário">Salvar</button>
          )}
          <button onClick={() => gerarPDF({
            ...form,
            protocolo: form.protocolo || computeNextProtocol(tab, form.data, items)
          })}>Gerar PDF</button>
          {form.id && (
            <button onClick={() => {
              setForm({
                id: '',
                titulo: '',
                texto: '',
                autor: autorInfo.nome || '',
                autor: autorInfo.nome || '',
                setor: isSuper ? '' : (user?.setor || 'Geral'),
                data: isoDateLocal(),  // corrigido: data local, sem UTC
                protocolo: ''
              })
              setEditorHtml('')
            }}>Limpar</button>
          )}
        </div>
      </div>

      {/* Busca + Lista ocupando toda a largura, conteúdo centralizado */}
      <div className="card" style={{ padding: 12 }}>
        <div style={{ display: 'flex', justifyContent: 'center', marginBottom: 8 }}>
          <input
            style={{ width: '60%', minWidth: 280 }}
            placeholder="Pesquisar por título, protocolo, autor ou setor..."
            value={query}
            onChange={e => setQuery(e.target.value)}
          />
        </div>
        <div className="table-wrapper" style={{ width: '100%' }}>
          <table className="list-table" style={{ width: '100%', tableLayout: 'fixed' }}>
            <thead>
              <tr>
                <th style={{ textAlign: 'center' }}>Título</th>
                <th style={{ textAlign: 'center' }}>Protocolo</th>
                <th style={{ textAlign: 'center' }}>Data</th>
                <th style={{ textAlign: 'center' }}>Autor</th>
                <th style={{ textAlign: 'center' }}>Setor</th>
                <th style={{ textAlign: 'center', width: '260px' }}>Ações</th>
              </tr>
            </thead>
            <tbody>
              {(filtered || []).length === 0 ? (
                <tr><td colSpan={6} style={{ textAlign: 'center' }}>Nenhum documento</td></tr>
              ) : (
                filtered.map(it => (
                  <tr key={it.id}>
                    <td style={{ textAlign: 'center' }}>{it.titulo}</td>
                    <td style={{ textAlign: 'center' }}>{it.protocolo}</td>
                    <td style={{ textAlign: 'center' }}>{formatDateBR(it.data)}</td>
                    <td style={{ textAlign: 'center' }}>{it.autor}</td>
                    <td style={{ textAlign: 'center' }}>{it.setor}</td>
                    <td className="actions" style={{ textAlign: 'center' }}>
                      <div style={{ display: 'flex', gap: 6, justifyContent: 'center' }}>
                        <button className="small" onClick={() => handleEdit(it)}>Editar</button>
                        <button className="small" onClick={() => handleDelete(it.id)}>Excluir</button>
                        <button className="small" onClick={() => gerarPDF(it)}>PDF</button>
                      </div>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}

function setorToFundo(setor, padrao = 'Huargos') {
  const original = String(setor || '').trim()
  const s = original.toLowerCase()
  // Mapas especiais por área corporativa
  if (s.includes('rh')) return '/assets/images/Huargos-fundo-RH.jpg'
  if (s.includes('gestão') || s.includes('gestao')) return '/assets/images/Huargos-fundo-Gestao.jpg'
  if (s.includes('financeiro')) return '/assets/images/Huargos-fundo-Financeiro.jpg'
  if (s.includes('ti')) return '/assets/images/Huargos-fundo-TI.jpg'
  if (!original) return `/assets/images/${padrao}-fundo.jpg`
  if (s.includes('huargos') || s.includes('geral')) return '/assets/images/Huargos-fundo.jpg'
  // Demais setores usam o arquivo "<Setor>-fundo.jpg" exatamente como em /public/assets/images
  return `/assets/images/${original}-fundo.jpg`
}

function onChangeDate(nextISO) {
  // Recalcular o protocolo ao alterar a data
  setForm(prev => ({
    ...prev,
    data: nextISO,
    protocolo: prev.protocolo || computeNextProtocol(tab, nextISO, items)
  }))
}