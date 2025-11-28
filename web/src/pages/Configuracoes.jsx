import React, { useEffect, useMemo, useState, useRef } from 'react'
import { useNavigate } from 'react-router-dom'
import { getConfig, saveConfig } from '../api/configClient'
import { listYears, saveYear, deleteYear } from '../api/rhClient'
import { listColaboradores } from '../api/colaboradoresClient'
import { resetAlunosTurmas } from '../api/turmasClient'

const defaultConfig = {
  geral: {
    instituicao: '',
    cnpj: '',
    telefone: '',
    email: '',
    liderDiretor: '',
    cep: '',
    logradouro: '',
    numero: '',
    complemento: '',
    bairro: '',
    cidade: '',
    estado: '',
  },
  cargaHoraria: {
    segunda: '00:00',
    terca: '00:00',
    quarta: '00:00',
    quinta: '00:00',
    sexta: '00:00',
    sabado: '00:00',
    domingo: '00:00',
  },
  contratos: [
    { cor: 'Azul', percentual: '', valor: '', materia1: '', aulas1: 0, materia2: '', aulas2: 0, materia3: '', aulas3: 0 },
    { cor: 'Verde', percentual: '', valor: '', materia1: '', aulas1: 0, materia2: '', aulas2: 0, materia3: '', aulas3: 0 },
    { cor: 'Amarelo', percentual: '', valor: '', materia1: '', aulas1: 0, materia2: '', aulas2: 0, materia3: '', aulas3: 0 },
    { cor: 'Vermelho', percentual: '', valor: '', materia1: '', aulas1: 0, materia2: '', aulas2: 0, materia3: '', aulas3: 0 },
    { cor: 'Violeta', percentual: '', valor: '', materia1: '', aulas1: 0, materia2: '', aulas2: 0, materia3: '', aulas3: 0 },
    { cor: 'Cinza', percentual: '', valor: '', materia1: '', aulas1: 0, materia2: '', aulas2: 0, materia3: '', aulas3: 0 },
    { cor: 'Preto', percentual: '', valor: '', materia1: '', aulas1: 0, materia2: '', aulas2: 0, materia3: '', aulas3: 0 },
    { cor: 'Branco', percentual: '', valor: '', materia1: '', aulas1: 0, materia2: '', aulas2: 0, materia3: '', aulas3: 0 },
  ],
  termosContrato: {
    html: '',
    margens: { topo: 20, direita: 20, inferior: 20, esquerda: 25 }
  },
}

function maskCNPJ(v) {
  const s = (v || '').replace(/\D/g, '').slice(0, 14)
  return s
    .replace(/^(\d{2})(\d)/, '$1.$2')
    .replace(/^(\d{2})\.(\d{3})(\d)/, '$1.$2.$3')
    .replace(/\.(\d{3})(\d)/, '.$1/$2')
    .replace(/(\d{4})(\d)/, '$1-$2')
}

function maskPhoneBR(v) {
  const s = (v || '').replace(/\D/g, '').slice(0, 11)
  return s
    .replace(/^(\d{2})(\d)/, '($1) $2')
    .replace(/(\d{5})(\d)/, '$1-$2')
}

function maskCEP(v) {
  const s = (v || '').replace(/\D/g, '').slice(0, 8)
  return s.replace(/^(\d{5})(\d{0,3})$/, (_, a, b) => (b ? `${a}-${b}` : a))
}

function maskTime(v) {
  const s = (v || '').replace(/[^\d]/g, '').slice(0, 4)
  const hh = s.slice(0, 2)
  const mm = s.slice(2, 4)
  return [hh, mm].filter(Boolean).join(':')
}

export default function ConfiguracoesPage() {
  const [activeTab, setActiveTab] = useState('geral')
  const [config, setConfig] = useState(defaultConfig)
  const [savedConfig, setSavedConfig] = useState(defaultConfig)
  const [rhAnuais, setRhAnuais] = useState([])
  const navigate = useNavigate()
  // Adiciona o estado de importação de RH no escopo do componente
  const [importingRh, setImportingRh] = useState(false)
const [resettingContracts, setResettingContracts] = useState(false)
const [resettingTurmas, setResettingTurmas] = useState(false)

  // Helpers: ano vigente, salário mínimo vigente e cálculo/format
  const currentYear = new Date().getFullYear()
  const salarioMinimoVigente = useMemo(() => {
    const vigente = rhAnuais.find(y => String(y.ano) === String(currentYear))
    return Number(vigente?.salarioMinimo || 0)
  }, [rhAnuais, currentYear])

  const formatBRL = (amount) =>
    Number(amount || 0).toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' })

  const calcValorContrato = (percentual) =>
    salarioMinimoVigente * (Number(percentual || 0) / 100)

  // Mantém os valores dos contratos sincronizados quando o salário mínimo vigente muda
  useEffect(() => {
    setConfig(prev => ({
      ...prev,
      contratos: prev.contratos.map(c => ({
        ...c,
        valor: formatBRL(calcValorContrato(c.percentual))
      }))
    }))
  }, [salarioMinimoVigente])

  useEffect(() => {
    ;(async () => {
      try {
        const cfg = await getConfig()
        if (cfg) {
          setConfig(cfg)
          setSavedConfig(cfg)
          return
        }
      } catch {}
      try {
        const raw = localStorage.getItem('configuracoesSistema')
        if (raw) {
          const parsed = JSON.parse(raw)
          setConfig(parsed)
          setSavedConfig(parsed)
        }
      } catch {}
    })()
  }, [])

  function updateGeral(field, value) {
    setConfig(prev => ({ ...prev, geral: { ...prev.geral, [field]: value } }))
  }

  function updateCarga(field, value) {
    setConfig(prev => ({ ...prev, cargaHoraria: { ...prev.cargaHoraria, [field]: value } }))
  }

  function updateContrato(idx, field, value) {
    setConfig(prev => {
      const list = [...prev.contratos]
      const item = { ...list[idx] }

      if (field === 'percentual') {
        item.percentual = value
        item.valor = formatBRL(calcValorContrato(value))
      } else if (field === 'valor') {
        // Ignora edição manual; mantém sempre calculado
        item.valor = formatBRL(calcValorContrato(item.percentual))
      } else {
        item[field] = value
      }

      list[idx] = item
      return { ...prev, contratos: list }
    })
  }

  function salvar() {
    saveConfig(config).then(() => setSavedConfig(config)).catch(() => setSavedConfig(config))
  }

  function cancelar() {
    setConfig(savedConfig)
  }

  function restaurarPadrao() {
    setConfig(defaultConfig)
  }

  // Preenchimento automático via ViaCEP
  function fillAddressFromCEP(cepMasked) {
    const digits = (cepMasked || '').replace(/\D/g, '')
    if (digits.length !== 8) return
    fetch(`https://viacep.com.br/ws/${digits}/json/`)
      .then(r => r.json())
      .then(data => {
        if (data && !data.erro) {
          setConfig(prev => ({
            ...prev,
            geral: {
              ...prev.geral,
              logradouro: data.logradouro || prev.geral.logradouro,
              bairro: data.bairro || prev.geral.bairro,
              cidade: data.localidade || prev.geral.cidade,
              estado: data.uf || prev.geral.estado,
            },
          }))
        }
      })
      .catch(() => {})
  }

  useEffect(() => {
    ;(async () => {
      try {
        const list = await listYears()
        setRhAnuais(Array.isArray(list) ? list : [])
      } catch {
        try {
          const raw = localStorage.getItem('rhRegrasAnuais')
          const lista = raw ? JSON.parse(raw) : []
          setRhAnuais(Array.isArray(lista) ? lista : [])
        } catch {}
      }
    })()
  }, [])

  // Helpers de RH devem estar dentro do componente
  async function refreshRhList() {
    try {
      const list = await listYears()
      setRhAnuais(Array.isArray(list) ? list : [])
    } catch {
      try {
        const raw = localStorage.getItem('rhRegrasAnuais')
        const lista = raw ? JSON.parse(raw) : []
        setRhAnuais(Array.isArray(lista) ? lista : [])
      } catch {}
    }
  }

  async function handleExportRh() {
    const list = await listYears()
    const data = Array.isArray(list) ? list : []
    const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = 'rh_regras_anuais.json'
    a.click()
    URL.revokeObjectURL(url)
  }

  function handleImportClick() {
    const input = document.getElementById('rh-import-file')
    if (input) input.click()
  }

  async function handleImportFileSelected(e) {
    const file = e.target.files && e.target.files[0]
    if (!file) return
    setImportingRh(true)
    try {
      const text = await file.text()

      // Primeiro tenta parsear direto
      let parsed
      try {
        parsed = JSON.parse(text)
      } catch (err1) {
        // Se falhar, tenta sanitizar e parsear novamente
        const sanitized = sanitizeJson(text)
        try {
          parsed = JSON.parse(sanitized)
        } catch (err2) {
          alert(
            `Falha ao importar JSON: ${err2.message}.
- Verifique:
  1) Chaves e strings entre aspas duplas,
  2) Sem comentários // ou /* */,
  3) Sem vírgulas após o último item.
Exemplo válido: [{"ano":"2025","salarioMinimo":1412}]`
          )
          setImportingRh(false)
          e.target.value = ''
          return
        }
      }

      const items = Array.isArray(parsed) ? parsed : (parsed?.items || [])
      if (!Array.isArray(items) || items.length === 0) {
        alert('Arquivo JSON inválido: esperado um array de objetos com campo "ano".')
        return
      }
      for (const item of items) {
        if (!item.ano) continue
        await saveYear({ ...item, ano: String(item.ano) })
      }
      await refreshRhList()
      alert(`Importação concluída: ${items.length} registros processados.`)
    } catch (err) {
      alert(`Falha ao importar JSON: ${err.message || err}`)
    } finally {
      setImportingRh(false)
      e.target.value = ''
    }
  }

  // Sanitização leve: remove BOM, comentários e vírgulas sobrando
  function sanitizeJson(text) {
    return (text || '')
      .replace(/^\uFEFF/, '')               // remove BOM
      .replace(/\/\*[\s\S]*?\*\//g, '')     // remove comentários de bloco
      .replace(/\/\/.*$/gm, '')             // remove comentários de linha
      .replace(/,\s*([}\]])/g, '$1')        // remove vírgulas antes de } ou ]
  }

  async function onDelete(ano) {
    if (!window.confirm(`Excluir configurações do ano ${ano}?`)) return
    await deleteYear(ano)
    await refreshRhList()
  }
  
  async function handleResetContratos() {
    const ok = window.confirm('Tem certeza que deseja desvincular TODOS os contratos dos alunos? Esta ação é irreversível.')
    if (!ok) return
    setResettingContracts(true)
    try {
      const { desvincularContratosDeTodosAlunos } = await import('../api/alunosClient')
      const res = await desvincularContratosDeTodosAlunos()
      alert(`Contratos removidos de ${res.count} alunos.`)
    } catch (e) {
      console.error(e)
      alert('Falha ao desvincular contratos.')
    } finally {
      setResettingContracts(false)
    }
  }
  
  async function handleResetTurmas() {
    const ok = window.confirm('Tem certeza que deseja ZERAR os alunos de TODAS as turmas? Esta ação é irreversível.')
    if (!ok) return
    setResettingTurmas(true)
    try {
      const res = await resetAlunosTurmas()
      alert(`Alunos removidos de ${res.count} turmas.`)
    } catch (e) {
      console.error(e)
      alert('Falha ao zerar turmas.')
    } finally {
      setResettingTurmas(false)
    }
  }
  
  async function preencherLiderDiretor() {
    try {
      const lista = await listColaboradores()
      const lider = (Array.isArray(lista) ? lista : []).find((x) => {
        const c = String(x.cargo || '').toLowerCase()
        return c.includes('líder') || c.includes('lider')
      })
      if (!lider) {
        alert('Nenhum colaborador com cargo "Líder" encontrado.')
        return
      }
      const nome = String(lider.nome || '').toUpperCase()
      const updated = { ...config, geral: { ...config.geral, liderDiretor: nome } }
      setConfig(updated)
      try {
        await saveConfig(updated)
        setSavedConfig(updated)
        alert(`Líder/Diretor definido como: ${nome}`)
      } catch {
        alert(`Líder/Diretor atualizado localmente para: ${nome}`)
      }
    } catch {
      alert('Falha ao buscar colaboradores. Tente novamente.')
    }
  }

  // Editor de termos do contrato
  const editorRef = useRef(null)

  function applyFormat(cmd) { document.execCommand(cmd, false, null) }
  function insertPlaceholder(ph) { document.execCommand('insertText', false, ph) }

  function onEditorInput() {
    const html = editorRef.current?.innerHTML || ''
    setConfig(prev => ({
      ...prev,
      termosContrato: { ...(prev.termosContrato || {}), html }
    }))
  }

  function setEditorHtml(html) {
    if (editorRef.current) editorRef.current.innerHTML = html || ''
  }

  useEffect(() => {
    if (activeTab === 'carga') setEditorHtml(config.termosContrato?.html || '')
  }, [activeTab])

  // Suporte a margens por trecho (bloco)
  const [selectedTrecho, setSelectedTrecho] = useState(null)

  function findTrechoElement(node) {
    let el = node?.nodeType === 1 ? node : node?.parentElement
    while (el && el !== editorRef.current) {
      if (el.getAttribute && el.getAttribute('data-trecho') === '1') return el
      el = el?.parentElement
    }
    return null
  }

  function updateSelectedTrechoFromSelection() {
    const sel = document.getSelection()
    const node = sel?.anchorNode
    const trecho = findTrechoElement(node)
    setSelectedTrecho(trecho || null)
  }

  useEffect(() => {
    document.addEventListener('selectionchange', updateSelectedTrechoFromSelection)
    return () => document.removeEventListener('selectionchange', updateSelectedTrechoFromSelection)
  }, [])

  function addTrecho() {
    const el = document.createElement('div')
    el.setAttribute('data-trecho', '1')
    el.setAttribute('style', 'margin: 0mm 10mm 0mm 10mm; border: 1px dashed var(--border); padding: 8px;')
    el.innerHTML = '<p>Digite aqui o trecho...</p>'
    const range = document.getSelection()?.getRangeAt(0)
    if (range) {
      range.collapse(false)
      range.insertNode(el)
    } else if (editorRef.current) {
      editorRef.current.appendChild(el)
    }
    setSelectedTrecho(el)
    onEditorInput()
  }

  function setTrechoMargin(side, mm) {
    if (!selectedTrecho) return
    const s = selectedTrecho.style
    const val = `${Number(mm || 0)}mm`
    if (side === 'topo') s.marginTop = val
    if (side === 'direita') s.marginRight = val
    if (side === 'inferior') s.marginBottom = val
    if (side === 'esquerda') s.marginLeft = val
    onEditorInput()
  }

  function getTrechoMargin(side) {
    if (!selectedTrecho) return ''
    const s = selectedTrecho.style
    const map = { topo: s.marginTop, direita: s.marginRight, inferior: s.marginBottom, esquerda: s.marginLeft }
    return String(map[side] || '').replace(/mm$/, '')
  }

  return (
    <div className="page configuracoes">
      <div className="list-header">
        <h2>Configurações do Sistema</h2>
        <div className="actions">
          <button className="small" onClick={salvar}>Salvar</button>
          <button className="small" onClick={cancelar}>Cancelar</button>
          <button className="small" onClick={restaurarPadrao}>Restaurar Padrão</button>
          <button className="small" disabled title="Disponível futuramente">Abrir Pasta</button>
        </div>
      </div>

      <div className="tabs">
        <button className={activeTab === 'geral' ? 'active' : ''} onClick={() => setActiveTab('geral')}>
          Informações Gerais
        </button>
        <button className={activeTab === 'carga' ? 'active' : ''} onClick={() => setActiveTab('carga')}>
          Carga Horária e Contratos
        </button>
        <button className={activeTab === 'rh' ? 'active' : ''} onClick={() => setActiveTab('rh')}>
          Configurações RH
        </button>
      </div>

      {activeTab === 'geral' && (
        <div className="card">
          <h3>Informações Gerais</h3>
          <div className="form-grid-3">
            {/* Linha 1: Nome da Instituição (3 colunas) */}
            <div className="field col-span-3">
              <label>Nome da Instituição</label>
              <input
                value={config.geral.instituicao}
                onChange={e => updateGeral('instituicao', e.target.value)}
              />
            </div>

            {/* Linha 2: CNPJ (1ª) + Líder/Diretor (2ª+3ª) */}
            <div className="field">
              <label>CNPJ</label>
              <input
                value={config.geral.cnpj}
                onChange={e => updateGeral('cnpj', maskCNPJ(e.target.value))}
                placeholder="00.000.000/0000-00"
              />
            </div>
            <div className="field col-span-2">
              <label>Líder/Diretor</label>
              <input
                value={config.geral.liderDiretor}
                onChange={e => updateGeral('liderDiretor', e.target.value)}
              />
              <div style={{ marginTop: '6px' }}>
                <button className="small" onClick={preencherLiderDiretor}>
                  Buscar Líder nos Colaboradores
                </button>
              </div>
            </div>

            {/* Linha 3: Telefone (1ª) + Email (2ª+3ª) */}
            <div className="field">
              <label>Telefone</label>
              <input
                value={config.geral.telefone}
                onChange={e => updateGeral('telefone', maskPhoneBR(e.target.value))}
                placeholder="(00) 00000-0000"
              />
            </div>
            <div className="field col-span-2">
              <label>Email</label>
              <input
                type="email"
                value={config.geral.email}
                onChange={e => updateGeral('email', e.target.value)}
              />
            </div>

            {/* Linha 4: CEP (1ª) + Logradouro (2ª+3ª, auto via ViaCEP) */}
            <div className="field">
              <label>CEP</label>
              <input
                value={config.geral.cep}
                onChange={e => updateGeral('cep', maskCEP(e.target.value))}
                onBlur={e => fillAddressFromCEP(e.target.value)}
                placeholder="00000-000"
              />
            </div>
            <div className="field col-span-2">
              <label>Logradouro</label>
              <input
                value={config.geral.logradouro}
                onChange={e => updateGeral('logradouro', e.target.value)}
              />
            </div>

            {/* Linha 5: Número (1ª) + Complemento (2ª+3ª) */}
            <div className="field">
              <label>Número</label>
              <input
                value={config.geral.numero}
                onChange={e => updateGeral('numero', e.target.value)}
              />
            </div>
            <div className="field col-span-2">
              <label>Complemento</label>
              <input
                value={config.geral.complemento}
                onChange={e => updateGeral('complemento', e.target.value)}
              />
            </div>

            {/* Linha 6: Bairro | Cidade | Estado */}
            <div className="field">
              <label>Bairro</label>
              <input
                value={config.geral.bairro}
                onChange={e => updateGeral('bairro', e.target.value)}
              />
            </div>
            <div className="field">
              <label>Cidade</label>
              <input
                value={config.geral.cidade}
                onChange={e => updateGeral('cidade', e.target.value)}
              />
            </div>
            <div className="field">
              <label>Estado</label>
              <input
                value={config.geral.estado}
                onChange={e => updateGeral('estado', e.target.value)}
              />
            </div>
          </div>
        </div>
      )}

      {activeTab === 'carga' && (
        <div className="card">
          <h3>Carga Horária Diária</h3>

          {/* Dias em uma coluna (apenas coluna 1) */}
          <div className="form-grid-3">
            <div className="one-column-stack">
              <div className="field">
                <label>Segunda</label>
                <input
                  value={config.cargaHoraria.segunda}
                  onChange={e => updateCarga('segunda', maskTime(e.target.value))}
                  placeholder="00:00"
                />
              </div>
              <div className="field">
                <label>Terça</label>
                <input
                  value={config.cargaHoraria.terca}
                  onChange={e => updateCarga('terca', maskTime(e.target.value))}
                  placeholder="00:00"
                />
              </div>
              <div className="field">
                <label>Quarta</label>
                <input
                  value={config.cargaHoraria.quarta}
                  onChange={e => updateCarga('quarta', maskTime(e.target.value))}
                  placeholder="00:00"
                />
              </div>
              <div className="field">
                <label>Quinta</label>
                <input
                  value={config.cargaHoraria.quinta}
                  onChange={e => updateCarga('quinta', maskTime(e.target.value))}
                  placeholder="00:00"
                />
              </div>
              <div className="field">
                <label>Sexta</label>
                <input
                  value={config.cargaHoraria.sexta}
                  onChange={e => updateCarga('sexta', maskTime(e.target.value))}
                  placeholder="00:00"
                />
              </div>
              <div className="field">
                <label>Sábado</label>
                <input
                  value={config.cargaHoraria.sabado}
                  onChange={e => updateCarga('sabado', maskTime(e.target.value))}
                  placeholder="00:00"
                />
              </div>
              <div className="field">
                <label>Domingo</label>
                <input
                  value={config.cargaHoraria.domingo}
                  onChange={e => updateCarga('domingo', maskTime(e.target.value))}
                  placeholder="00:00"
                />
              </div>
            </div>
          </div>

          {/* Contratos por Cor */}
          <div className="contracts-list">
            {config.contratos.map((c, idx) => (
              <div className="contract-card" key={c.cor}>
                <div className="contract-header">Contrato {c.cor}</div>
                <div className="contract-grid">
                  {/* Linha 1: Percentual (1ª) + Valor (2ª) */}
                  <label>
                    Percentual
                    <input
                      type="number"
                      value={c.percentual}
                      onChange={e => updateContrato(idx, 'percentual', e.target.value)}
                    />
                  </label>
                  <label>
                    Valor (R$)
                    <input
                      readOnly
                      value={formatBRL(calcValorContrato(c.percentual))}
                      placeholder="R$ 0,00"
                    />
                  </label>
                  <div className="spacer" />

                  {/* Linha 2: Matéria 1 (col-span-2) + Aulas 1 */}
                  <label className="col-span-2">
                    Matéria 1
                    <input
                      value={c.materia1}
                      onChange={e => updateContrato(idx, 'materia1', e.target.value)}
                      placeholder="Ex: Sutairio Henko Básico"
                    />
                  </label>
                  <label>
                    Aulas 1
                    <input
                      type="number"
                      value={c.aulas1}
                      onChange={e => updateContrato(idx, 'aulas1', Number(e.target.value))}
                    />
                  </label>

                  {/* Linha 3: Matéria 2 (col-span-2) + Aulas 2 */}
                  <label className="col-span-2">
                    Matéria 2
                    <input
                      value={c.materia2}
                      onChange={e => updateContrato(idx, 'materia2', e.target.value)}
                      placeholder="Ex: Armas Básico I"
                    />
                  </label>
                  <label>
                    Aulas 2
                    <input
                      type="number"
                      value={c.aulas2}
                      onChange={e => updateContrato(idx, 'aulas2', Number(e.target.value))}
                    />
                  </label>

                  {/* Linha 4: Matéria 3 (col-span-2) + Aulas 3 */}
                  <label className="col-span-2">
                    Matéria 3
                    <input
                      value={c.materia3}
                      onChange={e => updateContrato(idx, 'materia3', e.target.value)}
                      placeholder="Ex: Estágio Supervisionado"
                    />
                  </label>
                  <label>
                    Aulas 3
                    <input
                      type="number"
                      value={c.aulas3}
                      onChange={e => updateContrato(idx, 'aulas3', Number(e.target.value))}
                    />
                  </label>
                </div>
              </div>
            ))}
          </div>

          {/* Editor de Termos do Contrato */}
    <div className="section-box col-span-3">
      <div className="section-title">Editor de Termos do Contrato</div>
    </div>
    <div className="form-grid-3">
      <div className="field col-span-3">
        <label>Placeholders disponíveis</label>
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8 }}>
          {[
            '{matricula}','{contratante}','{cpf}','{rg}','{nacionalidade}',
            '{profissao}','{estadoCivil}','{endereco}','{telefone}','{email}',
            '{dataContratacao}','{curso}','{inicioTurma}','{terminoTurma}','{valorContrato}'
          ].map(ph => (
            <button type="button" className="small" key={ph} onClick={() => insertPlaceholder(ph)}>
              {ph}
            </button>
          ))}
        </div>
      </div>

      <div className="field col-span-3">
        <label>Termos (conteúdo)</label>
        <div style={{ marginBottom: 8, display: 'flex', gap: 8 }}>
          <button type="button" onClick={() => applyFormat('bold')}>Negrito</button>
          <button type="button" onClick={() => applyFormat('italic')}>Itálico</button>
          <button type="button" onClick={() => applyFormat('underline')}>Sublinhar</button>
          <button type="button" onClick={addTrecho}>Adicionar Trecho</button>
        </div>
        <div
          ref={editorRef}
          contentEditable
          onInput={onEditorInput}
          style={{ minHeight: 180, border: '1px solid var(--border)', padding: 12, borderRadius: 4, background: 'var(--bg)' }}
        />
        <div style={{ marginTop: 6, fontSize: 12, color: 'var(--muted)' }}>
          Dica: clique dentro de um trecho para ajustar suas margens.
        </div>
      </div>

      <div className="field">
        <label>Margem Superior do Trecho (mm)</label>
        <input
          type="number"
          value={getTrechoMargin('topo')}
          onChange={(e) => setTrechoMargin('topo', e.target.value)}
          disabled={!selectedTrecho}
          placeholder={selectedTrecho ? '' : 'Selecione um trecho no editor'}
        />
      </div>
      <div className="field">
        <label>Margem Direita do Trecho (mm)</label>
        <input
          type="number"
          value={getTrechoMargin('direita')}
          onChange={(e) => setTrechoMargin('direita', e.target.value)}
          disabled={!selectedTrecho}
          placeholder={selectedTrecho ? '' : 'Selecione um trecho no editor'}
        />
      </div>
      <div className="field">
        <label>Margem Inferior do Trecho (mm)</label>
        <input
          type="number"
          value={getTrechoMargin('inferior')}
          onChange={(e) => setTrechoMargin('inferior', e.target.value)}
          disabled={!selectedTrecho}
          placeholder={selectedTrecho ? '' : 'Selecione um trecho no editor'}
        />
      </div>
      <div className="field">
        <label>Margem Esquerda do Trecho (mm)</label>
        <input
          type="number"
          value={getTrechoMargin('esquerda')}
          onChange={(e) => setTrechoMargin('esquerda', e.target.value)}
          disabled={!selectedTrecho}
          placeholder={selectedTrecho ? '' : 'Selecione um trecho no editor'}
        />
      </div>
    </div>
  </div>
)}

      {activeTab === 'rh' && (
        <div className="card">
          <div className="list-header">
            <h3>Configurações RH (por ano)</h3>
            <div className="actions">
              <button className="small" onClick={() => navigate('/configuracoes/rh/novo')}>Novo Ano</button>
              <button className="small" onClick={handleExportRh}>Exportar JSON</button>
              <button className="small" onClick={handleImportClick} disabled={importingRh}>
                {importingRh ? 'Importando...' : 'Importar JSON'}
              </button>
              <input
                id="rh-import-file"
                type="file"
                accept=".json,application/json"
                style={{ display: 'none' }}
                onChange={handleImportFileSelected}
              />
            </div>
          </div>
          <div className="rh-list">
            <table>
              <thead>
                <tr>
                  <th style={{ width: '140px' }}>Ano</th>
                  <th>Salário Mínimo (R$)</th>
                  <th style={{ width: '220px' }}>Ações</th>
                </tr>
              </thead>
              <tbody>
                {rhAnuais.length === 0 && (
                  <tr>
                    <td colSpan={3} style={{ color: 'var(--muted)' }}>Nenhum ano cadastrado ainda.</td>
                  </tr>
                )}
                {rhAnuais
                  .slice()
                  .sort((a, b) => String(b.ano).localeCompare(String(a.ano)))
                  .map((item) => (
                  <tr key={item.ano}>
                    <td>{item.ano}</td>
                    <td>{Number(item.salarioMinimo || 0).toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' })}</td>
                    <td>
                      <button className="small" onClick={() => navigate(`/configuracoes/rh/${item.ano}`)}>Editar</button>
                      <button className="small" onClick={() => onDelete(item.ano)} style={{ marginLeft: 8 }}>Excluir</button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Manutenção de dados */}
      <div className="section-box col-span-3">
        <div className="section-title">Manutenção de dados</div>
        <div className="form-actions" style={{ display: 'flex', gap: 8 }}>
          <button
            type="button"
            className="danger"
            onClick={handleResetContratos}
            disabled={resettingContracts}
            title="Remove os campos de contrato (contrato e contratos) de todos os alunos"
          >
            {resettingContracts ? 'Executando...' : 'Zerar contratos dos alunos'}
          </button>
          {/* Novo botão para zerar turmas */}
          <button
            type="button"
            className="danger"
            onClick={handleResetTurmas}
            disabled={resettingTurmas}
            title="Remove TODOS os alunos das turmas (alunos = [])"
          >
            {resettingTurmas ? 'Executando...' : 'Zerar alunos das turmas'}
          </button>
        </div>
      </div>

    </div>
  )
}