import React, { useEffect, useMemo, useRef, useState } from 'react'
import { useNavigate, useOutletContext, useParams } from 'react-router-dom'
import { listReunioes, getReuniao, saveReuniao, gerarProximoProtocolo } from '../api/reunioesClient'
import { listColaboradores } from '../api/colaboradoresClient'
import { getConfig } from '../api/configClient'

function formatDateLong(dateISO) {
  const d = new Date((dateISO || '') + 'T00:00:00')
  return d.toLocaleDateString('pt-BR', { day: 'numeric', month: 'long', year: 'numeric' })
}
function openPrintWindow(html) {
  const w = window.open('', '_blank')
  w.document.open()
  w.document.write(html)
  w.document.close()
  w.focus()
  setTimeout(() => w.print(), 200)
}

export default function ReuniaoFormPage({ isNew = false, readOnly = false }) {
  const navigate = useNavigate()
  const { id } = useParams()
  const { user } = useOutletContext() || {}
  const isNivel3 = user?.role === 'nivel3'
  const somenteVisualizar = readOnly || isNivel3

  const [colabs, setColabs] = useState([])
  const [config, setConfig] = useState(null)
  const [form, setForm] = useState({
    id: '',
    protocolo: '',
    ano: '',
    tipo: 'Ordinária',
    dataReuniao: '',
    assunto: '',
    participantes: [], // [{ matricula, nome }]
    pautaItems: [],
    ataTexto: ''
  })
  const [itemPauta, setItemPauta] = useState('')
  const [saving, setSaving] = useState(false)
  const [erro, setErro] = useState('')
  const itemsCacheRef = useRef([])
  const itemPautaInputRef = useRef(null)

  useEffect(() => {
    ;(async () => {
      const [cList, cfg] = await Promise.all([listColaboradores(), getConfig()])
      setColabs((Array.isArray(cList) ? cList : []).filter(c => String(c.status || 'Ativo').toLowerCase() === 'ativo'))
      setConfig(cfg || null)
    })()
  }, [])

  useEffect(() => {
    ;(async () => {
      // carrega reuniões existentes para cálculo de protocolo
      const existentes = await listReunioes()
      itemsCacheRef.current = Array.isArray(existentes) ? existentes : []
    })()
  }, [])

  useEffect(() => {
    ;(async () => {
      setErro('')
      if (isNew) {
        const today = new Date()
        const ano = today.getFullYear()
        const proto = await gerarProximoProtocolo(ano, itemsCacheRef.current)
        setForm(prev => ({
          ...prev,
          protocolo: proto,
          ano,
          id: proto,
          dataReuniao: `${ano}-${String(today.getMonth() + 1).padStart(2, '0')}-${String(today.getDate()).padStart(2, '0')}`
        }))
        return
      }
      if (id) {
        const r = await getReuniao(id)
        if (!r) {
          setErro('Reunião não encontrada')
          return
        }
        setForm({
          // compat: unifica assunto antigo 1..3 em único campo
          ...r,
          assunto: r.assunto || [r.assunto1, r.assunto2, r.assunto3].filter(Boolean).join(' | ')
        })
      }
    })()
  }, [id, isNew])

  const liderNome = useMemo(() => (config?.geral?.liderDiretor || '').toUpperCase(), [config])
  const liderMatricula = useMemo(() => {
    const found = colabs.find(c => String(c.nome || '').toUpperCase() === liderNome)
    return found?.matricula || ''
  }, [colabs, liderNome])

  function update(k, v) {
    setForm(prev => ({ ...prev, [k]: v }))
  }
  function toggleParticipante(matricula, nome) {
    setForm(prev => {
      const exists = prev.participantes.find(p => p.matricula === matricula)
      const next = exists ? prev.participantes.filter(p => p.matricula !== matricula) : [...prev.participantes, { matricula, nome }]
      return { ...prev, participantes: next }
    })
  }
  async function salvar() {
    if (somenteVisualizar) return
    setSaving(true)
    try {
      // persiste somente o campo 'assunto' (sem assunto1..3)
      const payload = { ...form, assunto: String(form.assunto || '').trim() }
      const saved = await saveReuniao(payload)
      setForm(saved)
      navigate('/reunioes')
    } finally {
      setSaving(false)
    }
  }

  function gerarPautaPDF() {
    const fundo = '/assets/images/Huargos-fundo.jpg'
    const dataLong = formatDateLong(form.dataReuniao)
    const participantes = (form.participantes || []).map(p => `${p.nome} - ${p.matricula}`).join(', ')
    const itens = [...(form.pautaItems || []), 'O que houver']
    const html = `
<!doctype html>
<html>
<head>
<meta charset="utf-8" />
<title>Pauta ${form.protocolo}</title>
<style>
  /* Full-bleed: nenhuma margem na página física */
  @page { size: A4; margin: 0; }

  html, body {
    margin: 0;
    font-family: Arial, sans-serif;
    -webkit-print-color-adjust: exact;
    print-color-adjust: exact;
  }

  /* Fundo ocupa 100% da folha como cabeçalho/rodapé gráfico */
  .bg {
    position: fixed;
    inset: 0;
    background: url('${fundo}') no-repeat center center;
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

  .header { text-align: center; margin-top: 0; }
  .title { font-size: 24px; font-weight: 700; margin-bottom: 20px; }
  .line { display: flex; justify-content: space-between; margin-bottom: 20px; }
  .reuniao-info { font-weight: 700; }
  .content { font-size: 14px; text-align: justify; line-height: 1.5; } /* espaçamento 1,5 */
  .list li { line-height: 1.5; } /* mantém 1,5 também nos itens */
  .footer { margin-top: 32px; text-align: center; } /* afasta mais a data */
  .sign { margin-top: 60px; text-align: center; } /* afasta assinatura da data */
  .sign .name, .sign .matricula { font-weight: 700; display: block; }
  .sign .name { margin-bottom: 12px; } /* espaço entre nome e matrícula */
</style>
</head>
<body>
<div class="bg"></div>
<div class="sheet">
  <div class="header">
    <div class="title">PAUTA</div>
  </div>
  <div class="line">
    <div class="reuniao-info">Reunião ${form.tipo} - ${form.protocolo}</div>
    <div>Data: ${new Date().toLocaleDateString('pt-BR')}</div>
  </div>
  <div class="content">
    Em reunião a ser realizada no dia ${dataLong}, serão discutidos os itens abaixo relacionados:
    <ol class="list">
      ${itens.map(i => `<li>${i}</li>`).join('')}
    </ol>
    Ficam intimados a comparecer nessa data em local escolhido por todos, extraoficialmente: ${participantes}.
  </div>
  <div class="footer">
    Belém/PA, ${new Date().toLocaleDateString('pt-BR', { day: 'numeric', month: 'long', year: 'numeric' })}
  </div>
  <div class="sign">
    <div class="name">${liderNome}</div>
    <div>${liderMatricula}</div>
  </div>
</div>
</body>
</html>`
    openPrintWindow(html)
  }

  function gerarAtaPDF() {
    const fundo = '/assets/images/Huargos-fundo.jpg'
    const assinantes = (form.participantes || [])
    const dataLong = formatDateLong(form.dataReuniao)
    const html = `
<!doctype html>
<html>
<head>
<meta charset="utf-8" />
<title>Ata ${form.protocolo}</title>
<style>
  /* Full-bleed: nenhuma margem na página física */
  @page { size: A4; margin: 0; }

  html, body {
    margin: 0;
    font-family: Arial, sans-serif;
    -webkit-print-color-adjust: exact;
    print-color-adjust: exact;
  }

  /* Fundo cobre toda a folha */
  .bg {
    position: fixed;
    inset: 0;
    background: url('${fundo}') no-repeat center center;
    background-size: cover;
    z-index: -1;
  }

  /* Margens ABNT por padding (repetidas a cada quebra) */
  .sheet {
    position: relative;
    padding: 4.25cm 3cm 2.25cm 3cm;
    -webkit-box-decoration-break: clone;
    box-decoration-break: clone;
  }

  .header, .footer, .signs { page-break-inside: avoid; }
  h1, h2, h3 { page-break-after: avoid; }
  p, li { line-height: 1.5; widows: 3; orphans: 3; }

  .header { text-align: center; margin-top: 0; }
  .title { font-size: 24px; font-weight: 700; margin-bottom: 8px; }
  .line { display: flex; justify-content: space-between; margin-bottom: 20px; }
  .reuniao-info { font-weight: 700; }
  .content { font-size: 14px; text-align: justify; line-height: 1.5; } /* espaçamento 1,5 */
  .footer { margin-top: 32px; text-align: center; } /* afasta mais a data */
  .signs { margin-top: 60px; text-align: center; } /* afasta bloco de assinaturas */
  .sign-item { margin-top: 55px; font-weight: 700; } /* mais espaço entre assinaturas */
</style>
</head>
<body>
<div class="bg"></div>
<div class="sheet">
  <div class="header">
    <div class="title">ATA</div>
  </div>
  <div class="line">
    <div class="reuniao-info">Reunião ${form.tipo} - ${form.protocolo}</div>
  </div>
  <div class="content">
    ${form.ataTexto || ''}
  </div>
  <div class="footer">
    Belém/PA, ${dataLong}
  </div>
  <div class="signs">
    ${assinantes.map(p => `<div class="sign-item">${p.nome}<br/>${p.matricula}</div>`).join('')}
  </div>
</div>
</body>
</html>`
    openPrintWindow(html)
  }

  return (
    <div className="page reuniao-form">
      <div className="list-header">
        <h2>{isNew ? 'Nova Reunião' : `Editar Reunião — ${form.protocolo || id}`}</h2>
        <div className="actions">
          <button className="small" onClick={() => navigate('/reunioes')}>Cancelar</button>
          {!somenteVisualizar && <button className="small" onClick={salvar} disabled={saving}>{saving ? 'Salvando...' : 'Salvar'}</button>}
        </div>
      </div>

      {erro && <div className="error">{erro}</div>}

      <div className="card">
        <div className="form-grid-3">
          {/* 1. Protocolo + Tipo + Data */}
          <div className="field">
            <label>Protocolo</label>
            <input value={form.protocolo} onChange={e => update('protocolo', e.target.value)} disabled />
          </div>
          <div className="field">
            <label>Tipo</label>
            <select value={form.tipo} onChange={e => update('tipo', e.target.value)} disabled={somenteVisualizar}>
              <option>Ordinária</option>
              <option>Extraordinária</option>
            </select>
          </div>
          <div className="field">
            <label>Data da Reunião</label>
            <input
              type="date"
              value={form.dataReuniao}
              onChange={async e => {
                const val = e.target.value
                const ano = String(val || '').slice(0, 4)
                update('dataReuniao', val)
                // Recalcula protocolo baseado no ano da data
                const existentes = Array.isArray(itemsCacheRef.current) ? itemsCacheRef.current : []
                const filtered = existentes.filter(x => String(x.id) !== String(form.id))
                const proto = await gerarProximoProtocolo(ano, filtered)
                update('protocolo', proto)
                update('ano', ano)
                if (isNew) update('id', proto) // em edição mantemos o id
              }}
              disabled={somenteVisualizar}
            />
          </div>

          {/* 2. Assunto (único, ocupa 3 colunas) */}
          <div className="field col-span-3">
            <label>Assunto</label>
            <input
              value={form.assunto}
              onChange={e => update('assunto', e.target.value)}
              disabled={somenteVisualizar}
              placeholder="Assunto da reunião"
            />
          </div>

          {/* 3. Participantes (checkbox antes do nome, alinhado) */}
          <div className="field col-span-3">
            <label>Participantes (Colaboradores ativos)</label>
            <div className="checkbox-list">
              {colabs.map(c => {
                const checked = !!form.participantes.find(p => p.matricula === c.matricula)
                return (
                  <label
                    key={c.matricula}
                    style={{
                      display: 'grid',
                      gridTemplateColumns: '24px 1fr',
                      alignItems: 'center',
                      columnGap: '8px',
                      marginBottom: '4px'
                    }}
                  >
                    <input
                      type="checkbox"
                      checked={checked}
                      onChange={() => toggleParticipante(c.matricula, c.nome)}
                      disabled={somenteVisualizar}
                    />
                    <span>{(c.nome || '').toUpperCase()} — {c.matricula}</span>
                  </label>
                )
              })}
              {colabs.length === 0 && <div>Nenhum colaborador ativo.</div>}
            </div>
          </div>

          {/* 4. Pauta da Reunião */}
          <div className="field col-span-3">
            <label>Pauta da Reunião</label>
            <div style={{ display: 'flex', gap: '8px', marginBottom: '8px' }}>
              <input
              ref={itemPautaInputRef}
              value={itemPauta}
              onChange={e => setItemPauta(e.target.value)}
              placeholder="Item da pauta"
              disabled={somenteVisualizar}
            />
            {!somenteVisualizar && <button
              className="small"
              onClick={() => {
                if (!itemPauta.trim()) {
                  itemPautaInputRef.current?.focus()
                  return
                }
                setForm(prev => ({ ...prev, pautaItems: [...(prev.pautaItems || []), itemPauta.trim()] }))
                setItemPauta('')
                setTimeout(() => itemPautaInputRef.current?.focus(), 0)
              }}
            >
              Adicionar Item
            </button>}
          </div>
            <ul>
              {(form.pautaItems || []).map((it, idx) => (
                <li key={idx} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <span>{it}</span>
                  {!somenteVisualizar && <button className="small" onClick={() => {
                    setForm(prev => ({ ...prev, pautaItems: (prev.pautaItems || []).filter((_, i) => i !== idx) }))
                  }}>Remover</button>}
                </li>
              ))}
              {(form.pautaItems || []).length === 0 && <li>Nenhum item de pauta.</li>}
            </ul>
            <div style={{ marginTop: '8px', display: 'flex', gap: '8px' }}>
              <button className="small" onClick={gerarPautaPDF}>Gerar Pauta (PDF)</button>
            </div>
          </div>

          {/* 5. Ata da Reunião */}
          <div className="field col-span-3">
            <label>Ata da Reunião</label>
            <textarea rows="10" value={form.ataTexto} onChange={e => update('ataTexto', e.target.value)} placeholder="Texto da ata..." disabled={somenteVisualizar} />
            <div style={{ marginTop: '8px', display: 'flex', gap: '8px' }}>
              <button className="small" onClick={gerarAtaPDF}>Gerar Ata (PDF)</button>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}