import React, { useEffect, useMemo, useState } from 'react'
import { useNavigate, useParams, useOutletContext } from 'react-router-dom'
import { listColaboradores, getColaborador, saveColaborador } from '../api/colaboradoresClient'
import { listYears, getYear } from '../api/rhClient'
import { isSuperUser } from '../api/authClient'

function maskCPF(v) {
  const s = (v || '').replace(/\D/g, '').slice(0, 11)
  return s.replace(/^(\d{3})(\d)/, '$1.$2').replace(/^(\d{3})\.(\d{3})(\d)/, '$1.$2.$3').replace(/\.(\d{3})(\d)/, '.$1-$2')
}
function maskPhone(v) {
      const s = (v || '').replace(/\D/g, '').slice(0, 11)
      return s.replace(/^(\d{2})(\d)/, '($1) $2').replace(/(\d{5})(\d)/, '$1-$2')
    }
    function maskCEP(v) {
      const s = (v || '').replace(/\D/g, '').slice(0, 8)
      return s.replace(/^(\d{2})(\d{0,3})(\d{0,3})$/, (_, a, b, c) => [a, b, c].filter(Boolean).join('.'))
    }
    // Máscara para datas no formato dd/mm/aaaa
    function maskDateBR(v) {
      const s = String(v || '').replace(/\D/g, '').slice(0, 8)
      if (s.length <= 2) return s
      if (s.length <= 4) return `${s.slice(0, 2)}/${s.slice(2)}`
      return `${s.slice(0, 2)}/${s.slice(2, 4)}/${s.slice(4)}`
    }
    // Máscara para NIT no formato 000.00000.00-0
    function maskNIT(v) {
      const s = String(v || '').replace(/\D/g, '').slice(0, 11) // 3+5+2+1 = 11 dígitos
      if (s.length <= 3) return s
      if (s.length <= 8) return `${s.slice(0, 3)}.${s.slice(3)}`
      if (s.length <= 10) return `${s.slice(0, 3)}.${s.slice(3, 8)}.${s.slice(8)}`
      return `${s.slice(0, 3)}.${s.slice(3, 8)}.${s.slice(8, 10)}-${s.slice(10)}`
    }
function toLoginFromName(name) {
  const s = (name || '').trim().normalize('NFD').replace(/[\u0300-\u036f]/g, '')
  const parts = s.split(/\s+/)
  const first = (parts[0] || '').toLowerCase()
  const last = (parts[parts.length - 1] || '').toLowerCase()
  return [first, last].filter(Boolean).join('.')
}
function parseYearFromDateBR(d) {
  const m = String(d || '').match(/(\d{2})\/(\d{2})\/(\d{4})/)
  return m ? Number(m[3]) : new Date().getFullYear()
}
function formatBRL(n) {
    return Number(n || 0).toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' })
}
function toNumberBR(v) {
    const raw = v
    if (typeof raw === 'number') return Number.isFinite(raw) ? raw : 0

    let s = String(raw ?? '').trim()
    if (!s) return 0

    // mantemos apenas dígitos, vírgula, ponto e sinal
    s = s.replace(/[^\d.,-]/g, '')

    const hasComma = s.includes(',')
    const hasDot = s.includes('.')

    if (hasComma && hasDot) {
        // Caso “1.234,56”: ponto milhar, vírgula decimal
        s = s.replace(/\./g, '').replace(',', '.')
    } else if (hasComma) {
        // Caso “1234,56”: vírgula decimal
        s = s.replace(',', '.')
    } else {
        // Caso “1234.56” ou “1234”: ponto decimal ou inteiro
        // não remover o ponto (é decimal); apenas usar como está
    }

    const n = parseFloat(s)
    return Number.isFinite(n) ? n : 0
}


export default function ColaboradorFormPage({ isNew }) {
  const { matricula: routeMatricula } = useParams()
  const navigate = useNavigate()
  const { user } = useOutletContext() || {}
  const isSuperAdmin = isSuperUser(user)

  const [tab, setTab] = useState('pessoal')
  const [rhAnuais, setRhAnuais] = useState([])
  const [form, setForm] = useState({
    matricula: '',
    nome: '',
    cpf: '',
    rg: '',
    orgaoExpedidor: '',
    sexo: '',
    nascimento: '',
    idade: '',
    estadoCivil: '',
    nacionalidade: '',
    profissao: '',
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
    estado: '',
    setor: '',
    cargo: '',
    funcao: '',
    status: 'Ativo',
    admissao: '',
    rescisao: '',
    tempoEmpresa: '',
    nit: '',
    salarioAtual: '',
    dependentes: 0,
    salarioFamilia: 'não',
    salarioFamiliaValor: '',
    salarioFamiliaStatus: '',
    vtQuantidade: 0,
    vtValor: '',
    vaSimNao: 'não',
    vaValorDiario: '',
    insalubridade: 'Nenhuma',
    periculosidade: 'não',
    pensaoAlimenticia: '',
    login: '',
    senha: '123456',
    salarioFamiliaStatus: '',
    vtSimNao: 'não',
    vtValor: '',
    vaSimNao: 'não',
    vaValorDiario: '',
    insalubridade: 'Nenhuma',
    periculosidade: 'não',
    pensaoAlimenticia: '',
    login: '',
    senha: '123456',
    salarioFamiliaStatus: '',
  })

  useEffect(() => {
    ;(async () => {
      try {
        const list = await listYears()
        setRhAnuais(Array.isArray(list) ? list : [])
      } catch {}
    })()
  }, [])

  useEffect(() => {
    ;(async () => {
      if (isNew) {
        // matrícula sequencial
        const all = await listColaboradores()
        const nums = (all || []).map(x => Number(String(x.matricula || '').replace(/^MCH/, '')) || 0)
        const next = Math.max(0, ...nums) + 1
        const matricula = `MCH${String(next).padStart(4, '0')}`
        setForm(prev => ({ ...prev, matricula }))
      } else if (routeMatricula) {
        const item = await getColaborador(routeMatricula)
        if (item) {
          setForm({ ...item })
        }
      }
    })()
  }, [isNew, routeMatricula])

  // Campo login automático pelo nome
  useEffect(() => {
    setForm(prev => ({ ...prev, login: toLoginFromName(prev.nome) }))
  }, [form.nome])

  // Status depende da rescisão
  useEffect(() => {
    setForm(prev => ({ ...prev, status: prev.rescisao ? 'Inativo' : 'Ativo' }))
  }, [form.rescisao])

  // Idade a partir da data de nascimento
  useEffect(() => {
    const m = String(form.nascimento || '').match(/(\d{2})\/(\d{2})\/(\d{4})/)
    if (m) {
      const [_, dd, mm, yyyy] = m
      const dob = new Date(Number(yyyy), Number(mm) - 1, Number(dd))
      const today = new Date()
      let age = today.getFullYear() - dob.getFullYear()
      const adj = (today.getMonth() < dob.getMonth()) || (today.getMonth() === dob.getMonth() && today.getDate() < dob.getDate())
      if (adj) age -= 1
      setForm(prev => ({ ...prev, idade: String(age) }))
    }
  }, [form.nascimento])

  // Tempo de empresa: usa hoje como fim, a menos que rescisão esteja preenchida
  useEffect(() => {
    const t = calcTempoEmpresa(form.admissao, form.rescisao)
    setForm(prev => ({ ...prev, tempoEmpresa: t }))
  }, [form.admissao, form.rescisao])

  // Salário mínimo do ano vigente (ex.: 2025) + percentual por cargo com fallback de 100%
  const salarioMinimoVigente = useMemo(() => {
    const ano = new Date().getFullYear()
    const vigente = rhAnuais.find(y => String(y.ano) === String(ano))
    return toNumberBR(vigente?.salarioMinimo)
  }, [rhAnuais])

  const cargoPercentVigente = useMemo(() => {
    const ano = new Date().getFullYear()
    const vigente = rhAnuais.find(y => String(y.ano) === String(ano)) || {}
    const pctMap = vigente.cargos || {}
    const key = (form.cargo || '').toLowerCase()
    const pct = (
      key.includes('líder') || key.includes('lider') ? toNumberBR(pctMap.liderPct)
      : key.includes('diretor') ? toNumberBR(pctMap.diretorPct)
      : key.includes('assistente') ? toNumberBR(pctMap.assistentePct)
      : toNumberBR(pctMap.colaboradorPct)
    )
    // fallback para 100% se vier 0/NaN
    return pct > 0 ? pct : 100
  }, [rhAnuais, form.cargo])

  useEffect(() => {
    const base = salarioMinimoVigente
    const pct = cargoPercentVigente
    const val = base * (pct / 100)
    setForm(prev => ({ ...prev, salarioAtual: formatBRL(val) }))
  }, [salarioMinimoVigente, cargoPercentVigente])

  // Salário Família: ano vigente (limite e quota)
  useEffect(() => {
    const ano = new Date().getFullYear()
    const vigente = rhAnuais.find(y => String(y.ano) === String(ano)) || {}

    const limiteRaw = toNumberBR(vigente?.descontos?.limiteSalarioFamilia)
    const quotaRaw = toNumberBR(vigente?.beneficios?.salarioFamilia)
    const limite = Number.isFinite(limiteRaw) && limiteRaw > 0 ? limiteRaw : 0
    const quota = Number.isFinite(quotaRaw) && quotaRaw > 0 ? quotaRaw : 0

    const salarioNum = toNumberBR(form.salarioAtual)
    const beneficioAtivo = String(form.salarioFamilia).toLowerCase() === 'sim'
    const elegivel = beneficioAtivo && limite > 0 && salarioNum <= limite
    const valor = elegivel ? (Number(form.dependentes || 0) * quota) : 0

    const statusMsg =
      !beneficioAtivo ? 'Benefício desativado'
      : (limite <= 0 ? 'Limite não configurado para o ano vigente'
      : (salarioNum > limite ? `Acima do limite vigente (${formatBRL(limite)}) — não elegível`
      : `Dentro do limite vigente (${formatBRL(limite)}) — elegível`))

    setForm(prev => ({
      ...prev,
      salarioFamiliaValor: formatBRL(valor),
      salarioFamiliaStatus: statusMsg
    }))
  }, [form.dependentes, form.salarioFamilia, rhAnuais, form.salarioAtual])

  // Vale Alimentação: ano vigente (exibe quando “Sim”)
  useEffect(() => {
    const ano = new Date().getFullYear()
    const vigente = rhAnuais.find(y => String(y.ano) === String(ano)) || {}
    const vaDaily = toNumberBR(vigente?.beneficios?.valeAlimentacao)
    const valor = String(form.vaSimNao).toLowerCase() === 'sim' ? vaDaily : 0
    setForm(prev => ({ ...prev, vaValorDiario: formatBRL(valor) }))
  }, [form.vaSimNao, rhAnuais])

  // Vale Transporte: ano vigente (sem limite salarial)
  useEffect(() => {
    const ano = new Date().getFullYear()
    const vigente = rhAnuais.find(y => String(y.ano) === String(ano)) || {}
    const vtUnit = toNumberBR(vigente?.beneficios?.valeTransporte)
    const valor = Number(form.vtQuantidade || 0) * vtUnit
    setForm(prev => ({ ...prev, vtValor: formatBRL(valor) }))
  }, [form.vtQuantidade, rhAnuais])

  async function fillAddressFromCEP(cepMasked) {
    const digits = (cepMasked || '').replace(/\D/g, '')
    if (digits.length !== 8) return
    const url = `https://viacep.com.br/ws/${digits}/json/`
    try {
      const data = await (await fetch(url)).json()
      if (data && !data.erro) {
        setForm(prev => ({
          ...prev,
          logradouro: data.logradouro || prev.logradouro,
          bairro: data.bairro || prev.bairro,
          cidade: data.localidade || prev.cidade,
          estado: data.uf || prev.estado,
        }))
      }
    } catch {}
  }

  function update(field, value) {
    setForm(prev => ({ ...prev, [field]: value }))
  }

  async function salvar() {
    const payload = { 
      ...form, 
      tempoEmpresa: calcTempoEmpresa(form.admissao, form.rescisao)
    }
    await saveColaborador(payload)
    navigate('/colaboradores')
  }
   // Opções de Estado Civil dependentes do sexo
  const mascList = useMemo(() => ['solteiro', 'casado', 'separado', 'divorciado', 'viúvo', 'união estável'], [])
  const femList = useMemo(() => ['solteira', 'casada', 'separada', 'divorciada', 'viúva', 'união estável'], [])
  const estadoCivilOptions = useMemo(() => {
    if (form.sexo === 'masculino') return mascList
    if (form.sexo === 'feminino') return femList
    return []
  }, [form.sexo, mascList, femList])

  // Normaliza Estado Civil ao trocar sexo (ajusta o gênero automaticamente)
  useEffect(() => {
    const curr = (form.estadoCivil || '').toLowerCase()
    const idxMasc = mascList.indexOf(curr)
    const idxFem = femList.indexOf(curr)
    if (!estadoCivilOptions.includes(curr)) {
      if (form.sexo === 'masculino' && idxFem >= 0) {
        update('estadoCivil', mascList[idxFem])
      } else if (form.sexo === 'feminino' && idxMasc >= 0) {
        update('estadoCivil', femList[idxMasc])
      } else if (estadoCivilOptions.length) {
        update('estadoCivil', estadoCivilOptions[0])
      }
    }
  }, [form.sexo, estadoCivilOptions])

  return (
    <div className="page">
      <div className="list-header">
        <h2>{isNew ? 'Novo Colaborador' : 'Editar Colaborador'}</h2>
        <div className="actions">
          <button className="small" onClick={() => navigate('/colaboradores')}>Voltar</button>
          <button className="small" onClick={salvar}>Salvar</button>
        </div>
      </div>

      <div className="tabs">
        <button className={tab === 'pessoal' ? 'active' : ''} onClick={() => setTab('pessoal')}>Dados Pessoais</button>
        <button className={tab === 'funcionais' ? 'active' : ''} onClick={() => setTab('funcionais')}>Dados Funcionais</button>
      </div>

      {tab === 'pessoal' && (
        <div className="card">
          <div className="form-grid-3">
            <div className="field col-span-2">
              <label>Nome</label>
              <input value={form.nome} onChange={e => update('nome', e.target.value.toUpperCase())} />
            </div>
            <div className="field">
              <label>CPF</label>
              <input value={form.cpf} onChange={e => update('cpf', maskCPF(e.target.value))} placeholder="000.000.000-00" />
            </div>

            <div className="field">
              <label>RG</label>
              <input value={form.rg} onChange={e => update('rg', e.target.value)} />
            </div>
            <div className="field">
              <label>Orgão Expedidor</label>
              <input value={form.orgaoExpedidor} onChange={e => update('orgaoExpedidor', e.target.value)} />
            </div>
            <div className="field">
              <label>Sexo</label>
              <select value={form.sexo} onChange={e => update('sexo', e.target.value)}>
                <option value="">Selecione</option>
                <option value="masculino">Masculino</option>
                <option value="feminino">Feminino</option>
              </select>
            </div>

            <div className="field">
              <label>Nascimento</label>
              <input value={form.nascimento} onChange={e => update('nascimento', maskDateBR(e.target.value))} placeholder="dd/mm/aaaa" />
            </div>
            <div className="field">
              <label>Idade</label>
              <input readOnly value={form.idade} />
            </div>
            <div className="field">
              <label>Estado Civil</label>
              <select value={form.estadoCivil} onChange={e => update('estadoCivil', e.target.value)}>
                <option value="">Selecione</option>
                {estadoCivilOptions.map(opt => <option key={opt} value={opt}>{opt}</option>)}
              </select>
            </div>

            <div className="field">
              <label>Nacionalidade</label>
              <input value={form.nacionalidade} onChange={e => update('nacionalidade', e.target.value)} />
            </div>
            <div className="field">
              <label>Profissão</label>
              <input value={form.profissao} onChange={e => update('profissao', e.target.value)} />
            </div>
            <div className="field">
              {/* vazio */}
            </div>

            <div className="field">
              <label>Título</label>
              <input value={form.titulo} onChange={e => update('titulo', e.target.value)} />
            </div>
            <div className="field">
              <label>Aura</label>
              <input value={form.aura} onChange={e => update('aura', e.target.value)} />
            </div>
            <div className="field">{/* vazio */}</div>

            <div className="field">
              <label>Telefone</label>
              <input value={form.telefone} onChange={e => update('telefone', maskPhone(e.target.value))} placeholder="(00) 00000-0000" />
            </div>
            <div className="field col-span-2">
              <label>E-mail</label>
              <input type="email" value={form.email} onChange={e => update('email', e.target.value)} />
            </div>

            <div className="field">
              <label>CEP</label>
              <input value={form.cep} onChange={e => update('cep', maskCEP(e.target.value))} onBlur={e => fillAddressFromCEP(e.target.value)} placeholder="00.000-000" />
            </div>
            <div className="field col-span-2">
              <label>Logradouro</label>
              <input value={form.logradouro} onChange={e => update('logradouro', e.target.value)} />
            </div>

            <div className="field">
              <label>Número</label>
              <input value={form.numero} onChange={e => update('numero', e.target.value)} />
            </div>
            <div className="field col-span-2">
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
              <label>Estado</label>
              <input value={form.estado} onChange={e => update('estado', e.target.value)} />
            </div>
          </div>
        </div>
      )}

      {tab === 'funcionais' && (
        <div className="card">
          <div className="form-grid-3">
            <div className="field">
              <label>Setor</label>
              <select value={form.setor} onChange={e => update('setor', e.target.value)}>
                <option value="">Selecione</option>
                <option value="Zerotes">Zerotes</option>
                <option value="Edax">Edax</option>
                <option value="Anansis">Anansis</option>
                <option value="Ordo Draconum">Ordo Draconum</option>
              </select>
            </div>
            <div className="field col-span-2" style={{ display: 'flex', alignItems: 'center' }}>
              {form.setor ? (
                <img alt={form.setor} src={`/assets/images/${form.setor}.png`} style={{ height: 200 }} />
              ) : (
                <div style={{ color: 'var(--muted)' }}>Selecione o setor para ver a imagem</div>
              )}
            </div>

            <div className="field">
              <label>Matrícula</label>
              <input readOnly value={form.matricula} />
            </div>
            <div className="field">
              <label>Login</label>
              <input readOnly value={form.login} />
            </div>
            <div className="field">
              <label>Senha</label>
              <div className="password-field">
                <input
                  type="password"
                  readOnly
                  value={form.senha}
                  placeholder="********"
                />
                {isSuperAdmin && (
                  <button
                    type="button"
                    className="toggle-password"
                    onClick={() => setForm(prev => ({ ...prev, senha: '123456' }))}
                    aria-label="Resetar senha"
                    title="Resetar senha"
                  >
                    Resetar
                  </button>
                )}
              </div>
            </div>

            <div className="field">
              <label>Cargo</label>
              <select value={form.cargo} onChange={e => update('cargo', e.target.value)}>
                <option value="">Selecione</option>
                <option value="Líder">Líder</option>
                <option value="Diretor">Diretor</option>
                <option value="Assistente">Assistente</option>
                <option value="Colaborador">Colaborador</option>
              </select>
            </div>
            <div className="field">
              <label>Função</label>
              <input value={form.funcao} onChange={e => update('funcao', e.target.value)} />
            </div>
            <div className="field">
              <label>Status</label>
              <input readOnly value={form.status} />
            </div>

            <div className="field">
              <label>Data Admissão</label>
              <input value={form.admissao} onChange={e => update('admissao', maskDateBR(e.target.value))} placeholder="dd/mm/aaaa" />
            </div>
            <div className="field">
              <label>Data Rescisão</label>
              <input value={form.rescisao} onChange={e => update('rescisao', maskDateBR(e.target.value))} placeholder="dd/mm/aaaa" />
            </div>
            <div className="field">
              <label>Tempo de Empresa</label>
              <input readOnly value={form.tempoEmpresa} />
            </div>

            <div className="field">
              <label>NIT</label>
              <input value={form.nit} onChange={e => update('nit', maskNIT(e.target.value))} placeholder="000.00000.00-0" />
            </div>
            <div className="field">{/* vazio */}</div>
            <div className="field">{/* vazio */}</div>
            <div className="field">
              <label>Percentual do Cargo</label>
              <input readOnly value={`${cargoPercentVigente}%`} />
            </div>
            <div className="field">
              <label>Salário Atual</label>
              <input readOnly value={form.salarioAtual} />
            </div>
            <div className="field">{/* vazio */}</div>
            <div className="field">
              <label>Dependentes</label>
              <input type="number" value={form.dependentes} onChange={e => update('dependentes', Number(e.target.value || 0))} />
            </div>
            <div className="field">{/* vazio */}</div>
            <div className="field">{/* vazio */}</div>
            <div className="field">
              <label>Salário Família</label>
              <select value={form.salarioFamilia} onChange={e => update('salarioFamilia', e.target.value)}>
                <option value="não">Não</option>
                <option value="sim">Sim</option>
              </select>
            </div>
            <div className="field">
              <label>Valor Salário Família</label>
              <input readOnly value={form.salarioFamiliaValor} />
            </div>
            <div className="field">
              <label>Status Salário Família</label>
              <input readOnly value={form.salarioFamiliaStatus} />
            </div>

            <div className="field">
              <label>Vale Transporte (quantidade)</label>
              <input type="number" value={form.vtQuantidade} onChange={e => update('vtQuantidade', Number(e.target.value || 0))} />
            </div>
            <div className="field">
              <label>Valor VT</label>
              <input readOnly value={form.vtValor} />
            </div>
            <div className="field">{/* vazio */}</div>

            <div className="field">
              <label>Vale Alimentação</label>
              <select value={form.vaSimNao} onChange={e => update('vaSimNao', e.target.value)}>
                <option value="não">Não</option>
                <option value="sim">Sim</option>
              </select>
            </div>
            <div className="field">
              <label>Valor Diário</label>
              <input readOnly value={form.vaValorDiario} />
            </div>
            <div className="field">{/* vazio */}</div>

            <div className="field">
              <label>Insalubridade</label>
              <select value={form.insalubridade} onChange={e => update('insalubridade', e.target.value)}>
                <option value="nenhuma">Nenhuma</option>
                <option value="minimo">Mínimo</option>
                <option value="medio">Médio</option>
                <option value="maximo">Máximo</option>
              </select>
            </div>
            <div className="field">
              <label>Periculosidade</label>
              <select value={form.periculosidade} onChange={e => update('periculosidade', e.target.value)}>
                <option value="não">Não</option>
                <option value="sim">Sim</option>
              </select>
            </div>
            <div className="field">
              <label>Pensão Alimentícia</label>
              <input value={form.pensaoAlimenticia} onChange={e => update('pensaoAlimenticia', e.target.value)} placeholder="R$ 0,00" />
            </div>
            {/* Salário Maternidade (visível para sexo feminino) */}
            {String(form.sexo).toLowerCase() === 'feminino' && (
              <>
                <div className="field">
                  <label>Salário Maternidade</label>
                  <select value={form.salarioMaternidadeSimNao} onChange={e => update('salarioMaternidadeSimNao', e.target.value)}>
                    <option value="não">Não</option>
                    <option value="sim">Sim</option>
                  </select>
                </div>
                <div className="field">
                  <label>Percentual (%)</label>
                  <input type="number" value={form.salarioMaternidadePct} onChange={e => update('salarioMaternidadePct', e.target.value)} />
                </div>
                <div className="field">{/* vazio para alinhamento */}</div>
              </>
            )}
          </div>
        </div>
      )}
    </div>
  )
}

function parseDateBR(s) {
  const m = String(s || '').match(/(\d{2})\/(\d{2})\/(\d{4})/)
  if (!m) return null
  const [_, dd, mm, yyyy] = m
  return new Date(Number(yyyy), Number(mm) - 1, Number(dd))
}
function calcTempoEmpresa(admStr, rescisaoStr) {
  const start = parseDateBR(admStr)
  if (!start) return ''
  const end = parseDateBR(rescisaoStr) || new Date()
  let years = end.getFullYear() - start.getFullYear()
  let months = end.getMonth() - start.getMonth()
  let days = end.getDate() - start.getDate()
  if (days < 0) {
    months -= 1
    const lastDayPrevMonth = new Date(end.getFullYear(), end.getMonth(), 0).getDate()
    days += lastDayPrevMonth
  }
  if (months < 0) {
    months += 12
    years -= 1
  }
  if (years < 0) {
    years = 0
    months = 0
  }
  return `${years} ano(s) e ${months} mês(es)`
}