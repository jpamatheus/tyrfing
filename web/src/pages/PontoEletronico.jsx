// Importações (ajuste para usar o mesmo padrão de ProcessoForm.jsx)
import { useEffect, useMemo, useState } from 'react';
import {
  listarGradeMes,
  listarFeriados,
  salvarFeriados,
  salvarDia,
  apagarDia,
  registrarEvento,
  exportPontoGeral,
  importPontoGeral,
  listarFeriadosFull,
} from '../api/pontoClient';
import { listColaboradores } from '../api/colaboradoresClient';
import { isSuperUser, userFromColaborador, setActingUser, getActingUser } from '../api/authClient'
import { useOutletContext } from 'react-router-dom'

function pad(n) { return String(n).padStart(2, '0'); }
function monthDays(year, month) {
  const last = new Date(year, month, 0).getDate();
  return Array.from({ length: last }, (_, i) => `${year}-${pad(month)}-${pad(i + 1)}`);
}
function isWeekend(dateStr) {
  const [y, m, d] = dateStr.split('-').map(Number);
  const wd = new Date(y, m - 1, d).getDay();
  return wd === 0 || wd === 6;
}
function formatDateBR(dateStr) {
  const [y, m, d] = dateStr.split('-').map(Number);
  return `${pad(d)}/${pad(m)}/${y}`;
}
function weekdayLabel(dateStr) {
  const [y, m, d] = dateStr.split('-').map(Number);
  const wd = new Date(y, m - 1, d).getDay();
  const nomes = ['Domingo', 'Segunda', 'Terça', 'Quarta', 'Quinta', 'Sexta', 'Sábado'];
  return nomes[wd];
}
function hhmmToMinutes(hhmm) {
  if (!hhmm || !/^\d{2}:\d{2}$/.test(hhmm)) return 0;
  const [h, m] = hhmm.split(':').map(Number);
  return h * 60 + m;
}
function minutesToHHMM(min) {
  const sign = min < 0 ? '-' : '';
  const abs = Math.abs(min);
  const h = Math.floor(abs / 60);
  const m = abs % 60;
  return `${sign}${pad(h)}:${pad(m)}`;
}
function computeDayMinutes(rec) {
  const inMin = hhmmToMinutes(rec.entrada);
  const outMin = hhmmToMinutes(rec.saida);
  const outInt = hhmmToMinutes(rec.saida_intervalo);
  const retInt = hhmmToMinutes(rec.retorno_intervalo);
  if (!inMin || !outMin) return 0;
  const work = outMin - inMin;
  const intervalo = (outInt && retInt) ? (retInt - outInt) : 0;
  const total = work - intervalo;
  return total > 0 ? total : 0;
}
export default function PontoEletronico() {
  const { user } = useOutletContext() || {}
  const isSuper = isSuperUser(user)

  // Declara o resolvedor de contexto (usado abaixo, estava faltando)
  function resolveUserContext(fallbackId) {
    const acting = getActingUser();
    const ownId = String(
      acting?.matricula ||
      localStorage.getItem('colaboradorId') ||
      fallbackId ||
      ''
    );
    const nivel = Number(acting?.nivelUsuario ?? 3);
    return { colaboradorOwnId: ownId, nivelUsuario: nivel, isSuper: false };
  }

  // Relógio
  const [now, setNow] = useState(new Date());
  useEffect(() => {
    const t = setInterval(() => setNow(new Date()), 1000);
    return () => clearInterval(t);
  }, []);

  const [mes, setMes] = useState(now.getMonth() + 1);
  const [ano, setAno] = useState(now.getFullYear());

  const [colaboradores, setColaboradores] = useState([]);
  const [colaboradorId, setColaboradorId] = useState('');
  const [ctx, setCtx] = useState({ isSuper: false, nivelUsuario: 3, colaboradorOwnId: '' });

  const [feriados, setFeriados] = useState([]);

  const [feriadosTodos, setFeriadosTodos] = useState([]);
  const [grade, setGrade] = useState([]);

  const [loading, setLoading] = useState(false);
  const [msg, setMsg] = useState('');

  const diasMes = useMemo(() => monthDays(ano, mes), [ano, mes]);
  const feriadosMesObjs = useMemo(() => {
    const m = String(mes).padStart(2, '0'); const y = String(ano);
    const out = [];
    for (const it of feriadosTodos) {
      const iso = String(it?.data || it?.date || '');
      if (!/^\d{4}-\d{2}-\d{2}$/.test(iso)) continue;
      const [yy, mm] = iso.split('-');
      if (yy === y && mm === m) out.push({ ...it, data: iso });
    }
    return out;
  }, [feriadosTodos, mes, ano]);
  const feriadoSet = useMemo(() => new Set(feriadosMesObjs.map((f) => f.data)), [feriadosMesObjs]);
  
  // Carregar feriados quando mes/ano mudam (com fallback seguro)
  useEffect(() => {
    let cancel = false;
    (async () => {
      try {
        const lista = await listarFeriados(mes, ano);
        if (!cancel) setFeriados(Array.isArray(lista) ? lista : []);
      } catch {
        if (!cancel) setFeriados([]);
      }
    })();
    return () => { cancel = true; };
  }, [mes, ano]);

  // Mapa de registros por data (robusto)
  const gradeMap = useMemo(() => {
    const map = new Map();
    if (Array.isArray(grade)) {
      for (const r of grade) {
        if (r && r.data) map.set(r.data, r);
      }
    }
    return map;
  }, [grade]);

  // Util: YYYY-MM-DD
  const toDateStr = (y, m, d) => `${y}-${String(m).padStart(2, '0')}-${String(d).padStart(2, '0')}`;

  const [horaAtual, setHoraAtual] = useState('');

  useEffect(() => {
    const format = () => {
      const agora = new Date();
      const hh = String(agora.getHours()).padStart(2, '0');
      const mm = String(agora.getMinutes()).padStart(2, '0');
      const ss = String(agora.getSeconds()).padStart(2, '0');
      setHoraAtual(`${hh}:${mm}:${ss}`);
    };
    format(); // inicializa imediatamente
    const id = setInterval(format, 1000);
    return () => clearInterval(id);
  }, []);
  
  // Lista TODOS os dias do mês (mes: 1–12)
  const diasDoMes = useMemo(() => {
    const totalDias = new Date(ano, mes, 0).getDate();
    const arr = [];
    const feriadosLista = Array.isArray(feriados) ? feriados : [];
    for (let dia = 1; dia <= totalDias; dia++) {
      const dataStr = toDateStr(ano, mes, dia);
      const jsDate = new Date(ano, mes - 1, dia);
      const weekday = jsDate.getDay(); // 0=Dom, 6=Sáb
      const isWeekend = weekday === 0 || weekday === 6;
      const feriado = feriadosLista.find((f) => (f?.data || f?.date || f) === dataStr) || null;
      arr.push({ data: dataStr, weekday, isWeekend, feriado });
    }
    return arr;
  }, [ano, mes, feriados]);

  useEffect(() => {
    (async () => {
      try {
        // Semear o usuário atual no storage para o seed de colaboradores funcionar
        if (user) setActingUser(user);

        const data = await listColaboradores();
        setColaboradores(Array.isArray(data) ? data : []);

        const first = (Array.isArray(data) && data.length) ? data[0] : null;
        const firstId = first?.matricula ?? first?.id ?? first?.colaborador_id ?? '';

        const newCtx = resolveUserContext(firstId);
        const resolvedCtx = { ...newCtx, isSuper }; // alinha com ProcessoForm
        setCtx(resolvedCtx);

        const targetId = (isSuper ? (firstId || newCtx.colaboradorOwnId) : (resolvedCtx.colaboradorOwnId || firstId));
        setColaboradorId(targetId || '');
      } catch {
        setColaboradores([]);
        const newCtx = resolveUserContext('');
        const resolvedCtx = { ...newCtx, isSuper };
        setCtx(resolvedCtx);
        setColaboradorId(resolvedCtx.colaboradorOwnId || '');
      }
    })();
  }, [user?.username, isSuper]);

  async function loadAll() {
    if (!colaboradorId) return;
    setLoading(true); setMsg('');
    try {
      const [g, ferAll] = await Promise.all([
        listarGradeMes({ ano, mes, matricula: colaboradorId }),
        listarFeriadosFull(mes, ano),
      ]);
      const map = new Map((Array.isArray(g) ? g : []).map((r) => [r.data, r]));
      const completa = diasMes.map((d) => {
        const base = { colaborador_id: colaboradorId, data: d, entrada: '', saida_intervalo: '', retorno_intervalo: '', saida: '', observacoes: '' };
        return map.get(d) ? { ...base, ...map.get(d) } : base;
      });
      setGrade(completa);
      setFeriadosTodos(ferAll || []);
    } catch (e) {
      setMsg(`Erro ao carregar: ${e.message}`);
    } finally {
      setLoading(false);
    }
  }
  useEffect(() => { loadAll(); }, [colaboradorId, mes, ano, ctx.isSuper])

  function isEditableDay(dateStr) { return (ctx.isSuper || isSuper) && !isWeekend(dateStr) && !feriadoSet.has(dateStr); }
  function updateLinha(index, field, value) {
    setGrade((prev) => { const arr = [...prev]; arr[index] = { ...arr[index], [field]: value }; return arr; });
  }
  async function handleSalvarLinha(rec) {
    if (!isEditableDay(rec.data)) { setMsg('Edição bloqueada em sábados, domingos ou feriados.'); return; }
    setLoading(true); setMsg('');
    try { await salvarDia({ ...rec, colaborador_id: colaboradorId }, true); setMsg(`Editado: ${formatDateBR(rec.data)}`); }
    catch (e) { setMsg(`Erro ao salvar: ${e.message}`); }
    finally { setLoading(false); }
  }

  // Box Ponto — registra evento com hora atual
  async function registrar(tipo) {
    setLoading(true); setMsg('');
    try {
      await registrarEvento({ colaborador_id: colaboradorId, tipo }, (ctx.isSuper || isSuper));
      setMsg(`Evento registrado: ${tipo}`);
      await loadAll();
    } catch (e) { setMsg(`Erro ao registrar: ${e.message}`); }
    finally { setLoading(false); }
  }

  // Feriados: adicionar/remover/editar
  async function handleSalvarFeriados() {
    if (!(ctx.isSuper || isSuper)) return;
    setLoading(true); setMsg('');
    try { await salvarFeriados(feriadosTodos, true); setMsg('Feriados salvos.'); }
    catch (e) { setMsg(`Erro ao salvar feriados: ${e.message}`); }
    finally { setLoading(false); loadAll(); }
  }
  function addFeriadoVariavel(brDateStr, descricao) {
    const m = brDateStr.match(/(\d{2})\/(\d{2})\/(\d{4})/); if (!m) { setMsg('Data específica inválida (dd/mm/aaaa).'); return; }
    const [_, dd, mm, yyyy] = m; const iso = `${yyyy}-${mm}-${dd}`;
    setFeriadosTodos((prev) => [...prev, { tipo: 'variavel', data: iso, date: iso, descricao: descricao || '' }]);
  }
  function addFeriadoFixo(brDayMonth, descricao) {
    const m = brDayMonth.match(/(\d{2})\/(\d{2})/); if (!m) { setMsg('Data fixa inválida (dd/mm).'); return; }
    const [_, dd, mm] = m; const ySel = String(ano); const iso = `${ySel}-${mm}-${dd}`;
    setFeriadosTodos((prev) => [...prev, { tipo: 'fixo', date: iso, descricao: descricao || '' }]);
  }
  function updateDescricao(isoDate, desc) {
    setFeriadosTodos((prev) => prev.map((it) => {
      const dateStr = String(it?.data || it?.date || '');
      if (dateStr === isoDate) return { ...it, descricao: desc, date: dateStr };
      return it;
    }));
  }
  function removeFeriadoData(isoDate) {
    setFeriadosTodos((prev) => prev.filter((it) => {
      const dateStr = String(it?.data || it?.date || '');
      return dateStr !== isoDate;
    }));
  }

  const diasTrabalhados = useMemo(() => grade.filter((r) => computeDayMinutes(r) > 0).length, [grade]);
  const totalMinutos = useMemo(() => grade.reduce((sum, r) => sum + computeDayMinutes(r), 0), [grade]);

  return (
    <div style={{ padding: 16 }}>
      {/* Relógio centralizado e mais elegante */}
      <section style={{ display: 'flex', justifyContent: 'center', marginBottom: 16 }}>
        <div className="relogio-ponto" style={{ fontSize: 32, fontWeight: 600, letterSpacing: 1 }}>
          {horaAtual /* assume estado existente com hora atual */}
        </div>
      </section>

      {/* Grade 3 colunas ocupando a página inteira */}
      <div className="grid-col-span-3" style={{ width: '100%', maxWidth: '100%' }}>
        <div className="field">
          <label>Filtros</label>
          <div style={{ display: 'flex', gap: 8, alignItems: 'center', flexWrap: 'wrap' }}>
            <label>
              Mês:
              <select value={mes} onChange={(e) => setMes(Number(e.target.value))} style={{ marginLeft: 6 }}>
                {Array.from({ length: 12 }, (_, i) => i + 1).map((m) => (
                  <option key={m} value={m}>{pad(m)}</option>
                ))}
              </select>
            </label>
            <label>
              Ano:
              <input type="number" value={ano} onChange={(e) => setAno(Number(e.target.value))} style={{ width: 90, marginLeft: 6 }} />
            </label>
            <label>
              Colaborador:
              <select
                value={colaboradorId}
                onChange={(e) => setColaboradorId(e.target.value)}
                style={{ marginLeft: 6 }}
                disabled={!ctx.isSuper && !isSuper}
              >
                {colaboradores.map((c) => {
                  const id = c.matricula ?? c.id ?? c.colaborador_id;
                  const nome = c.nome || c.nomeCompleto || `Colab ${id}`;
                  return <option key={id} value={id}>{id} — {nome}</option>;
                })}
              </select>
            </label>
            <button onClick={loadAll} disabled={loading}>Atualizar</button>
          </div>
          
          {(ctx.isSuper || isSuper) && (
          <div className="form-grid-3">
            <div className="field" style={{ gridColumn: '1 / -1' }}>
              <label>Cadastro manual de ponto</label>
              <div className="form-grid-3" style={{ gridTemplateColumns: 'repeat(6, minmax(0, 1fr))', gap: 8 }}>
                <input id="mp-data" placeholder="dd/mm/aaaa" />
                <input id="mp-entrada" placeholder="HH:MM" />
                <input id="mp-saida-int" placeholder="HH:MM" />
                <input id="mp-retorno-int" placeholder="HH:MM" />
                <input id="mp-saida" placeholder="HH:MM" />
                <button
                  onClick={async () => {
                    const dataStr = document.getElementById('mp-data').value;
                    const e1 = document.getElementById('mp-entrada').value;
                    const si = document.getElementById('mp-saida-int').value;
                    const ri = document.getElementById('mp-retorno-int').value;
                    const sd = document.getElementById('mp-saida').value;
                    const m = dataStr.match(/(\d{2})\/(\d{2})\/(\d{4})/);
                    if (!m) { setMsg('Data inválida (dd/mm/aaaa).'); return; }
                    const [_, dd, mm, yyyy] = m;
                    const iso = `${yyyy}-${mm}-${dd}`;
                    setLoading(true); setMsg('');
                    try {
                      await salvarDia({ colaborador_id: colaboradorId, data: iso, entrada: e1 || '', saida_intervalo: si || '', retorno_intervalo: ri || '', saida: sd || '' }, true);
                      setMsg('Ponto manual inserido.');
                    } catch (e) {
                      setMsg(`Erro ao inserir ponto manual: ${e.message}`);
                    } finally { setLoading(false); loadAll(); }
                  }}
                  disabled={loading}
                >
                  Inserir ponto manual
                </button>
              </div>
            </div>
          </div>
                )}
          <div style={{ marginTop: 6, fontSize: 13 }}>
            Dias Trabalhados: {diasTrabalhados} | Total: {minutesToHHMM(totalMinutos)}
          </div>
        </div>
      </div>

      {/* 3. Box Ponto (4 colunas) */}
      <div className="grid-col-span-3">
        <div className="field" style={{ gridColumn: '2 / 4' }}>
          <label>Ponto (hoje)</label>
          <div className="form-grid-3" style={{ gridTemplateColumns: 'repeat(4, minmax(0, 1fr))' }}>
            <div className="field">
              <label>Entrada</label>
              <div style={{ display: 'flex', gap: 8, alignItems: 'center' }}>
                <span>{now.toLocaleTimeString('pt-BR')}</span>
                <button onClick={() => registrar('entrada')} disabled={loading}>Marcar</button>
              </div>
            </div>
            <div className="field">
              <label>Saída Intervalo</label>
              <div style={{ display: 'flex', gap: 8, alignItems: 'center' }}>
                <span>{now.toLocaleTimeString('pt-BR')}</span>
                <button onClick={() => registrar('saida_intervalo')} disabled={loading}>Marcar</button>
              </div>
            </div>
            <div className="field">
              <label>Retorno Intervalo</label>
              <div style={{ display: 'flex', gap: 8, alignItems: 'center' }}>
                <span>{now.toLocaleTimeString('pt-BR')}</span>
                <button onClick={() => registrar('retorno_intervalo')} disabled={loading}>Marcar</button>
              </div>
            </div>
            <div className="field">
              <label>Saída</label>
              <div style={{ display: 'flex', gap: 8, alignItems: 'center' }}>
                <span>{now.toLocaleTimeString('pt-BR')}</span>
                <button onClick={() => registrar('saida')} disabled={loading}>Marcar</button>
              </div>
            </div>
          </div>
        </div>

        <div className="field" />
      </div>

      {/* Tabela do mês ocupa 3 colunas */}
      <section className="grid-col-span-3">
        <table className="tabela-ponto" style={{ width: '100%' }}>
          <thead>
            <tr>
              <th style={{ textAlign: 'center' }}>Data</th>
              <th style={{ textAlign: 'center' }}>Dia</th>
              <th style={{ textAlign: 'center' }}>Entrada</th>
              <th style={{ textAlign: 'center' }}>Saída Intervalo</th>
              <th style={{ textAlign: 'center' }}>Retorno Intervalo</th>
              <th style={{ textAlign: 'center' }}>Saída</th>
              <th style={{ textAlign: 'center' }}>Total</th>
              {(ctx.isSuper || isSuper) && <th style={{ textAlign: 'center' }}>Ações</th>}
            </tr>
          </thead>
          <tbody>
            {diasDoMes.map((d) => {
              const r = gradeMap.get(d.data) || {};
              const isFeriado = Boolean(d.feriado);
              const isWeekendFlag = d.isWeekend;
              const isVermelho = isWeekendFlag || isFeriado;
              const idx = grade.findIndex(g => g.data === d.data);
              return (
                <tr
                  key={d.data}
                  className={isWeekendFlag ? 'fim-de-semana' : (isFeriado ? 'feriado' : '')}
                  style={{ color: isVermelho ? 'red' : undefined }}
                >
                  <td style={{ textAlign: 'center' }}>{formatDateBR(d.data)}</td>
                  <td style={{ textAlign: 'center' }}>{['Domingo','Segunda','Terça','Quarta','Quinta','Sexta','Sábado'][d.weekday]}</td>
                  <td style={{ textAlign: 'center' }}>{r.entrada || '-'}</td>
                  <td style={{ textAlign: 'center' }}>{r.saida_intervalo || '-'}</td>
                  <td style={{ textAlign: 'center' }}>{r.retorno_intervalo || '-'}</td>
                  <td style={{ textAlign: 'center' }}>{r.saida || '-'}</td>
                  <td style={{ textAlign: 'center' }}>{r.total_horas || '-'}</td>
                  {(ctx.isSuper || isSuper) && (
                    <td>
                      <div style={{ display: 'flex', gap: 6, alignItems: 'center', justifyContent: 'center' }}>
                        <input
                          placeholder="Justificativa/observações"
                          value={(grade[idx]?.observacoes ?? '')}
                          onChange={(e) => updateLinha(idx, 'observacoes', e.target.value)}
                          style={{ minWidth: 200 }}
                          disabled={!isEditableDay(d.data)}
                        />
                        <button
                          onClick={() => handleSalvarLinha(grade[idx])}
                          disabled={loading || !isEditableDay(d.data)}
                        >
                          Salvar
                        </button>
                        <button
                          onClick={async () => {
                            setLoading(true); setMsg('');
                            try {
                              await apagarDia({ data: d.data, colaborador_id: colaboradorId });
                              setMsg(`Apagado: ${formatDateBR(d.data)}`);
                            } catch (e) {
                              setMsg(`Erro ao apagar: ${e.message}`);
                            } finally {
                              setLoading(false);
                              loadAll();
                            }
                          }}
                          disabled={loading || !isEditableDay(d.data)}
                        >
                          Apagar
                        </button>
                      </div>
                    </td>
                  )}
                </tr>
              );
            })}
          </tbody>
        </table>
      </section>

      {/* A partir daqui (Cadastro manual de ponto em diante) fica invisível para não-superusuário */}
      {(ctx.isSuper || isSuper) && (
        <>
          {/* 6. Box Cadastro de Feriados */}
          <div className="form-grid-3">
            <div className="field">
              <label>Cadastro de Feriados</label>
              <>
                <div style={{ display: 'flex', gap: 8, alignItems: 'flex-end', flexWrap: 'wrap' }}>
                  <div>
                    <label>Tipo</label>
                    <select id="tipoFeriadoSel" defaultValue="fixo">
                      <option value="fixo">Fixo (dia/mês)</option>
                      <option value="variavel">Específico (dd/mm/aaaa)</option>
                    </select>
                  </div>
                  <div>
                    <label>Data</label>
                    <input id="dataFeriadoInput" placeholder="dd/mm ou dd/mm/aaaa" />
                  </div>
                  <div style={{ flex: 1 }}>
                    <label>Descrição</label>
                    <input id="descFeriadoInput" placeholder="Descrição do feriado" />
                  </div>
                  <button
                    onClick={() => {
                      const tipo = document.getElementById('tipoFeriadoSel').value;
                      const dataStr = document.getElementById('dataFeriadoInput').value;
                      const desc = document.getElementById('descFeriadoInput').value;
                      if (tipo === 'variavel') addFeriadoVariavel(dataStr, desc);
                      else addFeriadoFixo(dataStr, desc);
                      document.getElementById('dataFeriadoInput').value = '';
                      document.getElementById('descFeriadoInput').value = '';
                    }}
                    disabled={loading}
                  >
                    Adicionar
                  </button>
                  <button onClick={handleSalvarFeriados} disabled={loading}>Salvar feriados</button>
                </div>
                <div style={{ fontSize: 12, color: '#666', marginTop: 6 }}>
                  Fixo: dd/mm (repete todo ano). Específico: dd/mm/aaaa.
                </div>
              </>
            </div>
          </div>

          {/* 7. Box Lista de Feriados (3 colunas) */}
          <div className="form-grid-3">
            <div className="field" style={{ gridColumn: '1 / -1' }}>
              <label>Lista de Feriados</label>
              <table style={{ width: '100%', borderCollapse: 'collapse' }}>
                <thead>
                  <tr>
                    <th style={{ borderBottom: '1px solid #ccc', textAlign: 'left' }}>Data</th>
                    <th style={{ borderBottom: '1px solid #ccc', textAlign: 'left' }}>Tipo</th>
                    <th style={{ borderBottom: '1px solid #ccc', textAlign: 'left' }}>Descrição</th>
                    <th style={{ borderBottom: '1px solid #ccc' }}>Ação</th>
                  </tr>
                </thead>
                <tbody>
                  {feriadosMesObjs.map((f) => (
                    <tr key={`${f.tipo}-${f.data}`}>
                      <td style={{ padding: '6px 8px' }}>{formatDateBR(f.data)}</td>
                      <td style={{ padding: '6px 8px' }}>{f.tipo === 'fixo' ? 'Fixo' : 'Específico'}</td>
                      <td style={{ padding: '6px 8px' }}>
                        <input value={f.descricao || ''} onChange={(e) => updateDescricao(f.data, e.target.value)} />
                      </td>
                      <td style={{ padding: '6px 8px' }}>
                        <button onClick={() => removeFeriadoData(f.data)} disabled={loading}>Remover</button>
                      </td>
                    </tr>
                  ))}
                  {feriadosMesObjs.length === 0 && (
                    <tr><td colSpan={4} style={{ padding: '6px 8px', color: '#666' }}>Sem feriados neste mês.</td></tr>
                  )}
                </tbody>
              </table>
            </div>
          </div>

          {/* 8. Exportar/Importar Ponto Geral */}
          <div className="form-grid-3">
            <div className="field">
              <label>Exportar/Importar Ponto Geral</label>
              <div style={{ display: 'flex', gap: 10, alignItems: 'center', flexWrap: 'wrap' }}>
                <button
                  onClick={async () => {
                    setLoading(true); setMsg('');
                    try {
                      const dump = await exportPontoGeral();
                      const blob = new Blob([JSON.stringify(dump, null, 2)], { type: 'application/json' });
                      const url = URL.createObjectURL(blob);
                      const a = document.createElement('a');
                      a.href = url;
                      a.download = `ponto_geral.json`;
                      document.body.appendChild(a);
                      a.click();
                      a.remove();
                      URL.revokeObjectURL(url);
                      setMsg('Exportado ponto geral em JSON.');
                    } catch (e) {
                      setMsg(`Erro ao exportar: ${e.message}`);
                    } finally { setLoading(false); }
                  }}
                  disabled={loading}
                >
                  Exportar JSON (Ponto Geral)
                </button>

                <input id="pontoImportFile" type="file" accept="application/json" />
                <label style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                  <input id="pontoImportReplace" type="checkbox" />
                  Substituir tudo (limpar antes)
                </label>
                <button
                  onClick={async () => {
                    const input = document.getElementById('pontoImportFile');
                    const replace = !!document.getElementById('pontoImportReplace')?.checked;
                    const file = input?.files?.[0];
                    if (!file) { setMsg('Selecione um arquivo JSON.'); return; }
                    setLoading(true); setMsg('');
                    try {
                      const text = await file.text();
                      const res = await importPontoGeral(text, replace);
                      setMsg(`Importado: ${res.registros} registros, ${res.feriados} feriados.`);
                      // Atualiza grade do mês corrente
                      await loadAll();
                    } catch (e) {
                      setMsg(`Erro ao importar: ${e.message}`);
                    } finally { setLoading(false); }
                  }}
                  disabled={loading}
                >
                  Importar JSON (Ponto Geral)
                </button>
              </div>
              <div style={{ fontSize: 12, color: '#666', marginTop: 6 }}>
                Exporta/importa todos os registros e feriados do ponto local.
              </div>
            </div>
          </div>
        </>
      )}

      {msg && <div style={{ marginTop: 8, fontSize: 12 }}>{msg}</div>}
    </div>
  );
}