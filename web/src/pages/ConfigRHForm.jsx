import React, { useEffect, useMemo, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { getYear, saveYear } from '../api/rhClient'

const emptyConfig = {
  ano: '',
  salarioMinimo: '',
  beneficios: {
    salarioFamilia: '',
    valeTransporte: '',
    valeAlimentacao: '',
  },
  insalubridade: { minimoPct: '', medioPct: '', maximoPct: '' },
  adicionais: { periculosidadePct: '', noturnoPct: '', feriasPct: '' },
  cargos: {
    liderPct: '', diretorPct: '', assistentePct: '', colaboradorPct: ''
  },
  descontos: { fgtsPct: '', limiteSalarioFamilia: '' },
  inssFaixas: [
    { percentual: '', minimo: '', maximo: '' },
    { percentual: '', minimo: '', maximo: '' },
    { percentual: '', minimo: '', maximo: '' },
    { percentual: '', minimo: '', maximo: '' },
  ],
  irrfFaixas: [
    { faixa: '0%', minimo: '', maximo: '', desconto: '' },
    { faixa: '7,5%', minimo: '', maximo: '', desconto: '' },
    { faixa: '15%', minimo: '', maximo: '', desconto: '' },
    { faixa: '22,5%', minimo: '', maximo: '', desconto: '' },
    { faixa: '27,5%', minimo: '', maximo: '', desconto: '' },
  ],
  // garante que exista mesmo para anos antigos
  encargosPatronais: {
    inssPatronalPct: '',
    ratSatPct: '',
    fapPct: '',
    salarioEducacaoPct: '',
    sistemaSPct: '',
    incraPct: '',
    fgtsProvisaoPct: '8',
  },
}

export default function ConfigRHFormPage({ mode }) {
  const navigate = useNavigate()
  const { ano } = useParams()
  const [form, setForm] = useState(emptyConfig)
  const isEdit = mode === 'editar'
  const [errors, setErrors] = useState({})

  useEffect(() => {
    ;(async () => {
      if (isEdit && ano) {
        try {
          const found = await getYear(ano)
          if (found) {
            // mescla com defaults para prevenir objetos undefined
            setForm({
              ...emptyConfig,
              ...found,
              beneficios: { ...emptyConfig.beneficios, ...(found.beneficios || {}) },
              insalubridade: { ...emptyConfig.insalubridade, ...(found.insalubridade || {}) },
              adicionais: { ...emptyConfig.adicionais, ...(found.adicionais || {}) },
              cargos: { ...emptyConfig.cargos, ...(found.cargos || {}) },
              descontos: { ...emptyConfig.descontos, ...(found.descontos || {}) },
              encargosPatronais: { ...emptyConfig.encargosPatronais, ...(found.encargosPatronais || {}) },
              inssFaixas: Array.isArray(found.inssFaixas) ? found.inssFaixas : emptyConfig.inssFaixas,
              irrfFaixas: Array.isArray(found.irrfFaixas) ? found.irrfFaixas : emptyConfig.irrfFaixas,
            })
          }
        } catch {
          try {
            const raw = localStorage.getItem('rhRegrasAnuais')
            const lista = raw ? JSON.parse(raw) : []
            const f = (lista || []).find((x) => String(x.ano) === String(ano))
            if (f) {
              setForm({
                ...emptyConfig,
                ...f,
                beneficios: { ...emptyConfig.beneficios, ...(f.beneficios || {}) },
                insalubridade: { ...emptyConfig.insalubridade, ...(f.insalubridade || {}) },
                adicionais: { ...emptyConfig.adicionais, ...(f.adicionais || {}) },
                cargos: { ...emptyConfig.cargos, ...(f.cargos || {}) },
                descontos: { ...emptyConfig.descontos, ...(f.descontos || {}) },
                encargosPatronais: { ...emptyConfig.encargosPatronais, ...(f.encargosPatronais || {}) },
                inssFaixas: Array.isArray(f.inssFaixas) ? f.inssFaixas : emptyConfig.inssFaixas,
                irrfFaixas: Array.isArray(f.irrfFaixas) ? f.irrfFaixas : emptyConfig.irrfFaixas,
              })
            }
          } catch {}
        }
      } else {
        setForm(emptyConfig)
      }
    })()
  }, [isEdit, ano])

  const salarioMinimoNum = useMemo(() => Number(form.salarioMinimo || 0), [form.salarioMinimo])
  const cargoValores = useMemo(() => {
    const pctToVal = (pct) => salarioMinimoNum * (Number(pct || 0) / 100)
    return {
      liderVal: pctToVal(form.cargos.liderPct),
      diretorVal: pctToVal(form.cargos.diretorPct),
      assistenteVal: pctToVal(form.cargos.assistentePct),
      colaboradorVal: pctToVal(form.cargos.colaboradorPct),
    }
  }, [form.cargos, salarioMinimoNum])

  function update(path, value) {
    setForm((prev) => {
      const copy = structuredClone(prev)
      const parts = path.split('.')
      let obj = copy
      for (let i = 0; i < parts.length - 1; i++) {
        const key = parts[i]
        if (obj[key] == null || typeof obj[key] !== 'object') {
          obj[key] = {}
        }
        obj = obj[key]
      }
      obj[parts[parts.length - 1]] = value
      return copy
    })
  }

  function updateArray(path, index, field, value) {
    setForm((prev) => {
      const copy = structuredClone(prev)
      const parts = path.split('.')
      let obj = copy
      for (let i = 0; i < parts.length; i++) obj = obj[parts[i]]
      obj[index][field] = value
      return copy
    })
  }

  function validate(data) {
    const errs = {}
    const anoStr = String(data.ano || '').trim()
    if (!anoStr) errs.ano = 'Obrigatório'
    else if (!/^\d{4}$/.test(anoStr)) errs.ano = 'Ano inválido (use 4 dígitos)'

    const salMin = Number(data.salarioMinimo || 0)
    if (!salMin || salMin <= 0) errs.salarioMinimo = 'Obrigatório e maior que zero'

    return errs
  }

  useEffect(() => {
    setErrors(validate(form))
  }, [form])

  function salvar() {
    const v = validate(form)
    if (Object.keys(v).length > 0) {
      setErrors(v)
      alert('Preencha os campos obrigatórios corretamente.')
      return
    }
    saveYear(form)
      .then(() => navigate('/configuracoes'))
      .catch(() => navigate('/configuracoes'))
  }

  return (
    <div className="page configuracoes">
      <div className="list-header">
        <h2>{isEdit ? `Editar RH - ${form.ano}` : 'Novo Ano RH'}</h2>
        <div className="actions">
          <button className="small" onClick={() => navigate('/configuracoes')}>Cancelar</button>
          <button className="small" onClick={salvar}>Salvar</button>
        </div>
      </div>

      <div className="card">
        <div className="form-grid-3">
          {/* 1. Ano (1) e Salário Mínimo (2) */}
          <div className="field">
            <label>Ano de Referência</label>
            <input value={form.ano} onChange={(e) => setForm({ ...form, ano: e.target.value })} placeholder="2025" />
            {errors.ano && <div style={{ color: 'var(--danger, #c00)', fontSize: 12 }}>{errors.ano}</div>}
          </div>
          <div className="field">
            <label>Salário Mínimo (R$)</label>
            <input type="number" value={form.salarioMinimo} onChange={(e) => setForm({ ...form, salarioMinimo: e.target.value })} />
            {errors.salarioMinimo && <div style={{ color: 'var(--danger, #c00)', fontSize: 12 }}>{errors.salarioMinimo}</div>}
          </div>
          <div className="spacer" />

          {/* Box Benefícios Básicos */}
          <div className="col-span-3 section-box">
            <div className="section-title">Benefícios Básicos</div>
          </div>
          <div className="field">
            <label>Salário Família (R$)</label>
            <input type="number" value={form.beneficios.salarioFamilia} onChange={(e) => update('beneficios.salarioFamilia', e.target.value)} />
          </div>
          <div className="field">
            <label>Vale Transporte (R$)</label>
            <input type="number" value={form.beneficios.valeTransporte} onChange={(e) => update('beneficios.valeTransporte', e.target.value)} />
          </div>
          <div className="field">
            <label>Vale Alimentação (R$)</label>
            <input type="number" value={form.beneficios.valeAlimentacao} onChange={(e) => update('beneficios.valeAlimentacao', e.target.value)} />
          </div>

          {/* Adicional de Insalubridade */}
          <div className="col-span-3 section-box">
            <div className="section-title">Adicional de Insalubridade</div>
          </div>
          <div className="field">
            <label>Mínimo (%)</label>
            <input type="number" value={form.insalubridade.minimoPct} onChange={(e) => update('insalubridade.minimoPct', e.target.value)} />
          </div>
          <div className="field">
            <label>Médio (%)</label>
            <input type="number" value={form.insalubridade.medioPct} onChange={(e) => update('insalubridade.medioPct', e.target.value)} />
          </div>
          <div className="field">
            <label>Máximo (%)</label>
            <input type="number" value={form.insalubridade.maximoPct} onChange={(e) => update('insalubridade.maximoPct', e.target.value)} />
          </div>

          {/* Outros adicionais */}
          <div className="col-span-3 section-box">
            <div className="section-title">Outros Adicionais</div>
          </div>
          <div className="field">
            <label>Periculosidade (%)</label>
            <input type="number" value={form.adicionais.periculosidadePct} onChange={(e) => update('adicionais.periculosidadePct', e.target.value)} />
          </div>
          <div className="field">
            <label>Noturno (%)</label>
            <input type="number" value={form.adicionais.noturnoPct} onChange={(e) => update('adicionais.noturnoPct', e.target.value)} />
          </div>
          <div className="field">
            <label>Férias (%)</label>
            <input type="number" value={form.adicionais.feriasPct} onChange={(e) => update('adicionais.feriasPct', e.target.value)} />
          </div>

          {/* Salário Por Cargo */}
          <div className="col-span-3 section-box">
            <div className="section-title">Salário Por Cargo (Percentual do Salário Mínimo)</div>
          </div>
          {/* Líder */}
          <div className="field col-span-3"><label><strong>Líder</strong></label></div>
          <div className="field">
            <label>Percentual (%)</label>
            <input type="number" value={form.cargos.liderPct} onChange={(e) => update('cargos.liderPct', e.target.value)} />
          </div>
          <div className="field">
            <label>Valor (R$)</label>
            <input readOnly value={cargoValores.liderVal.toFixed(2)} />
          </div>
          <div className="spacer" />
          {/* Diretor */}
          <div className="field col-span-3"><label><strong>Diretor</strong></label></div>
          <div className="field">
            <label>Percentual (%)</label>
            <input type="number" value={form.cargos.diretorPct} onChange={(e) => update('cargos.diretorPct', e.target.value)} />
          </div>
          <div className="field">
            <label>Valor (R$)</label>
            <input readOnly value={cargoValores.diretorVal.toFixed(2)} />
          </div>
          <div className="spacer" />
          {/* Assistente */}
          <div className="field col-span-3"><label><strong>Assistente</strong></label></div>
          <div className="field">
            <label>Percentual (%)</label>
            <input type="number" value={form.cargos.assistentePct} onChange={(e) => update('cargos.assistentePct', e.target.value)} />
          </div>
          <div className="field">
            <label>Valor (R$)</label>
            <input readOnly value={cargoValores.assistenteVal.toFixed(2)} />
          </div>
          <div className="spacer" />
          {/* Colaborador */}
          <div className="field col-span-3"><label><strong>Colaborador</strong></label></div>
          <div className="field">
            <label>Percentual (%)</label>
            <input type="number" value={form.cargos.colaboradorPct} onChange={(e) => update('cargos.colaboradorPct', e.target.value)} />
          </div>
          <div className="field">
            <label>Valor (R$)</label>
            <input readOnly value={cargoValores.colaboradorVal.toFixed(2)} />
          </div>
          <div className="spacer" />

          {/* Descontos */}
          <div className="col-span-3 section-box">
            <div className="section-title">Descontos</div>
          </div>
          <div className="field">
            <label>FGTS (%)</label>
            <input type="number" value={form.descontos.fgtsPct} onChange={(e) => update('descontos.fgtsPct', e.target.value)} />
          </div>
          <div className="field">
            <label>Limite Salário Família (R$)</label>
            <input type="number" value={form.descontos.limiteSalarioFamilia} onChange={(e) => update('descontos.limiteSalarioFamilia', e.target.value)} />
          </div>
          <div className="field">
            <label>Desconto IRRF por dependente (R$)</label>
            <input
              type="number"
              value={form.descontos.descontoIrrfDependente}
              onChange={(e) => update('descontos.descontoIrrfDependente', e.target.value)}
            />
          </div>
          <div className="spacer" />

          {/* INSS (Faixas) */}
          <div className="col-span-3 section-box">
            <div className="section-title">INSS (Faixas)</div>
          </div>
          {form.inssFaixas.map((faixa, i) => (
            <React.Fragment key={i}>
              <div className="field">
                <label>Percentual (%)</label>
                <input type="number" value={faixa.percentual} onChange={(e) => updateArray('inssFaixas', i, 'percentual', e.target.value)} />
              </div>
              <div className="field">
                <label>Mínimo (R$)</label>
                <input type="number" value={faixa.minimo} onChange={(e) => updateArray('inssFaixas', i, 'minimo', e.target.value)} />
              </div>
              <div className="field">
                <label>Máximo (R$)</label>
                <input type="number" value={faixa.maximo} onChange={(e) => updateArray('inssFaixas', i, 'maximo', e.target.value)} />
              </div>
            </React.Fragment>
          ))}

          {/* IRRF (Faixas) */}
          <div className="col-span-3 section-box">
            <div className="section-title">IRRF (Faixas)</div>
          </div>
          {form.irrfFaixas.map((faixa, i) => (
            <React.Fragment key={faixa.faixa}>
              <div className="field">
                <label>{faixa.faixa} - Mínimo (R$)</label>
                <input type="number" value={faixa.minimo} onChange={(e) => updateArray('irrfFaixas', i, 'minimo', e.target.value)} />
              </div>
              <div className="field">
                <label>{faixa.faixa} - Máximo (R$)</label>
                <input type="number" value={faixa.maximo} onChange={(e) => updateArray('irrfFaixas', i, 'maximo', e.target.value)} />
              </div>
              <div className="field">
                <label>{faixa.faixa} - Desconto (R$)</label>
                <input type="number" value={faixa.desconto} onChange={(e) => updateArray('irrfFaixas', i, 'desconto', e.target.value)} />
              </div>
            </React.Fragment>
          ))}
        </div>
      </div>
      <div className="card">
        <div className="form-grid-3">
          {/* Encargos do Empregador */}
          <div className="col-span-3 section-box">
            <div className="section-title">Encargos do Empregador</div>
          </div>
          <div className="field">
            <label>INSS Patronal (%)</label>
            <input type="number" value={form.encargosPatronais?.inssPatronalPct || ''} onChange={(e) => update('encargosPatronais.inssPatronalPct', e.target.value)} />
          </div>
          <div className="field">
            <label>RAT/SAT (%)</label>
            <input type="number" value={form.encargosPatronais?.ratSatPct || ''} onChange={(e) => update('encargosPatronais.ratSatPct', e.target.value)} />
          </div>
          <div className="field">
            <label>FAP (%)</label>
            <input type="number" value={form.encargosPatronais?.fapPct || ''} onChange={(e) => update('encargosPatronais.fapPct', e.target.value)} />
          </div>
          <div className="field">
            <label>Salário-Educação (%)</label>
            <input type="number" value={form.encargosPatronais?.salarioEducacaoPct || ''} onChange={(e) => update('encargosPatronais.salarioEducacaoPct', e.target.value)} />
          </div>
          <div className="field">
            <label>Sistema S (%)</label>
            <input type="number" value={form.encargosPatronais?.sistemaSPct || ''} onChange={(e) => update('encargosPatronais.sistemaSPct', e.target.value)} />
          </div>
          <div className="field">
            <label>INCRA (%)</label>
            <input type="number" value={form.encargosPatronais?.incraPct || ''} onChange={(e) => update('encargosPatronais.incraPct', e.target.value)} />
          </div>
          <div className="field">
            <label>Provisão de FGTS (%)</label>
            <input type="number" value={form.encargosPatronais?.fgtsProvisaoPct || ''} onChange={(e) => update('encargosPatronais.fgtsProvisaoPct', e.target.value)} />
          </div>
        </div>
      </div>
    </div>
  )
}