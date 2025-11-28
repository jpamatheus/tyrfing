import React, { useEffect, useState } from 'react';
import { listarAlunos } from '../api/alunosClient';
import { listColaboradores } from '../api/colaboradoresClient';
import { listTurmas } from '../api/turmasClient';
import { listProcessos } from '../api/processosClient';
import { listarTodosPorMes, listarFeriados } from '../api/pontoClient';
import { listAllFerias } from '../api/feriasClient';
import { getYear } from '../api/rhClient';
import { getConfig } from '../api/configClient';
import { listReunioes } from '../api/reunioesClient';

/* ====== Utilidades ====== */
function fmtCurrencyBR(value) {
  if (typeof value !== 'number' || isNaN(value)) return 'R$ 0,00';
  return value.toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' });
}
function toBRDate(d) {
  if (!d) return '';
  const date = typeof d === 'string' ? new Date(d) : d;
  if (isNaN(date.getTime())) return '';
  const dd = String(date.getDate()).padStart(2, '0');
  const mm = String(date.getMonth() + 1).padStart(2, '0');
  const yyyy = date.getFullYear();
  return `${dd}/${mm}/${yyyy}`;
}
function normalizeToISO(s) {
  const str = String(s || '').trim();
  let m = str.match(/^(\d{4})-(\d{2})-(\d{2})$/);
  if (m) return `${m[1]}-${m[2]}-${m[3]}`;
  m = str.match(/^(\d{2})\/(\d{2})\/(\d{4})$/);
  if (m) return `${m[3]}-${m[2]}-${m[1]}`;
  return str;
}
function toLocalDate(s) {
  const str = String(s || '').trim();
  // ISO yyyy-mm-dd
  let m = str.match(/^(\d{4})-(\d{2})-(\d{2})$/);
  if (m) return new Date(Number(m[1]), Number(m[2]) - 1, Number(m[3]));
  // BR dd/mm/yyyy
  m = str.match(/^(\d{2})\/(\d{2})\/(\d{4})$/);
  if (m) return new Date(Number(m[3]), Number(m[2]) - 1, Number(m[1]));
  const d = new Date(str);
  return new Date(d.getFullYear(), d.getMonth(), d.getDate());
}
function parseAnyDateTimeToMonthYear(raw) {
  if (!raw) return null;
  let d = raw;
  if (typeof raw === 'string') {
    const iso = new Date(raw);
    if (!isNaN(iso.getTime())) d = iso;
    else {
      const m = raw.match(/^(\d{2})[\/\-](\d{2})[\/\-](\d{4})(?:\s+(\d{2}):(\d{2})(?::(\d{2}))?)?$/);
      if (m) {
        const [_, dd, mm, yyyy, HH = '00', MM = '00', SS = '00'] = m;
        d = new Date(`${yyyy}-${mm}-${dd}T${HH}:${MM}:${SS}`);
      }
    }
  }
  if (!(d instanceof Date)) return null;
  if (isNaN(d.getTime())) return null;
  return { month: d.getMonth() + 1, year: d.getFullYear(), date: d };
}
function hhmmToMinutes(hhmm) {
  const [h, m] = String(hhmm || '00:00').split(':').map(Number);
  return Math.max(0, (h || 0) * 60 + (m || 0));
}
function toNumberBR(v) {
  if (typeof v === 'number') return Number.isFinite(v) ? v : 0;
  let s = String(v ?? '').trim();
  if (!s) return 0;
  s = s.replace(/[^\d.,-]/g, '');
  const hasComma = s.includes(',');
  const hasDot = s.includes('.');
  if (hasComma && hasDot) {
    s = s.replace(/\./g, '').replace(',', '.');
  } else if (hasComma && !hasDot) {
    s = s.replace(',', '.');
  } else if (hasDot && !hasComma) {
    const lastDot = s.lastIndexOf('.');
    s = s.slice(0, lastDot).replace(/\./g, '') + s.slice(lastDot);
  }
  const n = Number(s);
  return Number.isFinite(n) ? n : 0;
}
function asPercentFraction(p) {
  const n = toNumberBR(p);
  if (!Number.isFinite(n)) return 0;
  return n / 100;
}
function asFactor(f) {
  const n = toNumberBR(f);
  return Number.isFinite(n) && n > 0 ? n : 1;
}
function isExcludedColab(c) {
  const norm = (s) => String(s || '').trim().toLowerCase();
  const idCandidates = [
    norm(c?.usuario),
    norm(c?.username),
    norm(c?.login),
    norm(c?.email ? c.email.split('@')[0] : ''),
    norm(c?.nome),
    norm(c?.perfil),
  ];
  const s = idCandidates.join(' ');
  return /administrador\.norna|administrador\.tyrfing|admin|adm|root|suporte|support|sistema/.test(s);
}
function isWorkday(dateStr, feriadosArr) {
  const iso = normalizeToISO(dateStr);
  const d = toLocalDate(iso);
  const wd = d.getDay();
  if (wd === 0 || wd === 6) return false;
  const isFeriado = (feriadosArr || []).some((f) => {
    const fIso = typeof f === 'string' ? normalizeToISO(f) : normalizeToISO(f?.data);
    return fIso === iso;
  });
  return !isFeriado;
}

/* ====== Relógio Elegante ====== */
function ElegantClock() {
  const [now, setNow] = React.useState(new Date());
  React.useEffect(() => {
    const id = setInterval(() => setNow(new Date()), 1000);
    return () => clearInterval(id);
  }, []);
  const hh = String(now.getHours()).padStart(2, '0');
  const mm = String(now.getMinutes()).padStart(2, '0');
  const size = 44;
  const stroke = 6;
  const r = (size - stroke) / 2;
  const c = 2 * Math.PI * r;
  const percent = (now.getSeconds() / 60);
  const dash = percent * c;
  const fg = 'var(--text, #111827)';
  const track = 'var(--muted, #1f2937)';
  const accent = 'var(--accent, #60a5fa)';
  return (
    <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
      <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`}>
        <circle cx={size / 2} cy={size / 2} r={r} stroke={track} strokeWidth={stroke} fill="none" />
        <circle
          cx={size / 2} cy={size / 2} r={r}
          stroke={accent} strokeWidth={stroke} fill="none"
          strokeDasharray={`${dash} ${c - dash}`} strokeLinecap="round"
          transform={`rotate(-90 ${size / 2} ${size / 2})`}
        />
      </svg>
      <div style={{ fontSize: 28, fontWeight: 600, color: fg, letterSpacing: 0.5 }}>
        {hh}:{mm}
      </div>
    </div>
  );
}

/* ====== Charts (SVG puros) ====== */
function BarChart({ data = [], width = 360, height = 180 }) {
  const bg = 'transparent';
  const bar = 'var(--accent, #4f46e5)';
  const axis = 'var(--muted, #8a8a8a)';
  const label = 'var(--text, #111827)';
  const padding = 24;
  const w = width - padding * 2;
  const h = height - padding * 2;
  const maxVal = Math.max(1, ...data.map(d => d.value || 0));
  const bw = w / Math.max(1, data.length);
  return (
    <svg width={width} height={height} style={{ background: bg }}>
      <g transform={`translate(${padding},${padding})`}>
        <line x1={0} y1={h} x2={w} y2={h} stroke={axis} strokeWidth="1" />
        {data.map((d, i) => {
          const val = d.value || 0;
          const bh = (val / maxVal) * (h - 16);
          const x = i * bw + 6;
          const y = h - bh;
          return (
            <g key={i}>
              <rect x={x} y={y} width={bw - 12} height={bh} fill={bar} rx="4" />
              <text x={x + (bw - 12) / 2} y={h + 12} fill={label} fontSize="11" textAnchor="middle">{d.label || ''}</text>
            </g>
          );
        })}
      </g>
    </svg>
  );
}
function DonutChart({ percent = 0.5, width = 240, height = 180, labelText = '' }) {
  const size = Math.min(width, height) - 24;
  const stroke = 12;
  const r = (size - stroke) / 2;
  const cx = width / 2;
  const cy = height / 2;
  const circumference = 2 * Math.PI * r;
  const offset = circumference * (1 - Math.max(0, Math.min(1, percent)));
  const bg = 'transparent';
  const track = 'var(--muted, #e5e7eb)';
  const val = 'var(--success, #10b981)';
  const text = 'var(--text, #111827)';
  return (
    <svg width={width} height={height} style={{ background: bg }}>
      <g>
        <circle cx={cx} cy={cy} r={r} stroke={track} strokeWidth={stroke} fill="none" />
        <circle
          cx={cx}
          cy={cy}
          r={r}
          stroke={val}
          strokeWidth={stroke}
          fill="none"
          strokeLinecap="round"
          strokeDasharray={`${circumference} ${circumference}`}
          strokeDashoffset={offset}
          transform={`rotate(-90 ${cx} ${cy})`}
        />
        <text x={cx} y={cy} fill={text} fontSize="18" textAnchor="middle" dominantBaseline="middle">
          {labelText}
        </text>
      </g>
    </svg>
  );
}
function LineChart({ points = [], width = 360, height = 180 }) {
  const bg = 'transparent';
  const line = 'var(--accent, #ef4444)';
  const axis = 'var(--muted, #8a8a8a)';
  const label = 'var(--text, #111827)';
  const padding = 24;
  const w = width - padding * 2;
  const h = height - padding * 2;
  const maxVal = Math.max(1, ...points.map(p => p.value || 0));
  const step = w / Math.max(1, (points.length - 1));
  const poly = points.map((p, i) => {
    const x = i * step;
    const y = h - ((p.value || 0) / maxVal) * (h - 12);
    return `${x},${y}`;
  }).join(' ');
  return (
    <svg width={width} height={height} style={{ background: bg }}>
      <g transform={`translate(${padding},${padding})`}>
        <line x1={0} y1={h} x2={w} y2={h} stroke={axis} strokeWidth="1" />
        {points.length > 1 && <polyline points={poly} fill="none" stroke={line} strokeWidth="2" />}
        {points.map((p, i) => {
          const x = i * step;
          const y = h - ((p.value || 0) / maxVal) * (h - 12);
          return (
            <g key={i}>
              <circle cx={x} cy={y} r="3" fill={line} />
              <text x={x} y={h + 12} fill={label} fontSize="11" textAnchor="middle">{p.label || ''}</text>
            </g>
          );
        })}
      </g>
    </svg>
  );
}

/* ====== Página ====== */
export default function DashboardPage() {
  // Contadores e listas base
  const [alunosCount, setAlunosCount] = useState(0);
  const [colabsCount, setColabsCount] = useState(0);
  const [turmasCount, setTurmasCount] = useState(0);
  const [aniversariantesMes, setAniversariantesMes] = useState([]);
  const [audienciasMes, setAudienciasMes] = useState([]);
  const [eventosMes, setEventosMes] = useState([]);

  // Estados operacionais
  const [loading, setLoading] = useState(true);
  const [colabs, setColabs] = useState([]);
  const [pontoMesMap, setPontoMesMap] = useState({});
  const [feriadosMes, setFeriadosMes] = useState([]);
  const [feriasAllByMat, setFeriasAllByMat] = useState({});
  const [contrachequesMes, setContrachequesMes] = useState([]);
  const [rhAno, setRhAno] = useState(null);
  const [config, setConfig] = useState(null);
  const [erroCarregamento, setErroCarregamento] = useState(null);

  // Carregamento inicial: alunos, colabs, turmas, processos e reuniões
  useEffect(() => {
    (async () => {
      try {
        const [alunos, colabsRaw, turmas, processos, reunioes] = await Promise.all([
          listarAlunos(),
          listColaboradores(),
          listTurmas(),
          listProcessos(),
          listReunioes(),
        ]);
        const colabsFiltrados = Array.isArray(colabsRaw) ? colabsRaw.filter(c => !isExcludedColab(c)) : [];
        setAlunosCount(Array.isArray(alunos) ? alunos.length : 0);
        setColabsCount(colabsFiltrados.length);
        setTurmasCount(Array.isArray(turmas) ? turmas.length : 0);

        const now = new Date();
        const mesAtual = now.getMonth() + 1;
        const anoAtual = now.getFullYear();

        // Aniversariantes do mês (alunos + colaboradores)
        const nomesSet = new Set();
        const nomes = [];
        for (const a of (Array.isArray(alunos) ? alunos : [])) {
          const m = String(a.nascimento || a.dataNascimento || '').match(/^(\d{2})\/(\d{2})\/(\d{4})$/);
          if (m && Number(m[2]) === mesAtual) {
            const nome = (a.nome || '').trim();
            const key = nome.toUpperCase();
            if (nome && !nomesSet.has(key)) {
              nomesSet.add(key);
              nomes.push({ nome, dd: Number(m[1]) });
            }
          }
        }
        for (const c of (Array.isArray(colabsFiltrados) ? colabsFiltrados : [])) {
          const m = String(c.nascimento || c.dataNascimento || '').match(/^(\d{2})\/(\d{2})\/(\d{4})$/);
          if (m && Number(m[2]) === mesAtual) {
            const nome = (c.nome || '').trim();
            const key = nome.toUpperCase();
            if (nome && !nomesSet.has(key)) {
              nomesSet.add(key);
              nomes.push({ nome, dd: Number(m[1]) });
            }
          }
        }
        setAniversariantesMes(nomes.map(n => ({
          nome: n.nome,
          diaMes: `${String(n.dd).padStart(2, '0')}/${String(mesAtual).padStart(2, '0')}`,
        })));

        // Audiências e Reuniões do mês/ano
        const auds = [];
        for (const p of (Array.isArray(processos) ? processos : [])) {
          for (const a of (Array.isArray(p.audiencias) ? p.audiencias : [])) {
            const parsed = parseAnyDateTimeToMonthYear(a.dataHora || a.data);
            if (parsed && parsed.month === mesAtual && parsed.year === anoAtual) {
              auds.push({
                dataHora: a.dataHora || a.data,
                assunto: a.assunto || '',
                processo: p.numero || p.processo || '',
              });
            }
          }
        }
        for (const r of (Array.isArray(reunioes) ? reunioes : [])) {
          const parsed = parseAnyDateTimeToMonthYear(r.dataReuniao || r.data || r.dataHora);
          if (parsed && parsed.month === mesAtual && parsed.year === anoAtual) {
            const assuntoCompact = r.assunto || [r.assunto1, r.assunto2, r.assunto3].filter(Boolean).join(' | ');
            auds.push({
              dataHora: r.dataReuniao || r.data || r.dataHora,
              assunto: assuntoCompact || '',
              processo: `Reunião ${(String(r.tipo || '').toLowerCase().includes('extra') ? 'Extraordinária' : 'Ordinária')} — ${r.protocolo || ''}`,
            });
          }
        }
        setAudienciasMes(auds);

        // Eventos do mês unificados
        const eventos = [];
        // 1) Aniversários
        for (const item of nomes) {
          const dd = String(item.dd).padStart(2, '0');
          const mm = String(mesAtual).padStart(2, '0');
          const displayDate = `${dd}/${mm}/${anoAtual}`;
          const dateIso = `${anoAtual}-${mm}-${dd}`;
          eventos.push({ dateIso, displayDate, tipo: 'Aniversário', titulo: item.nome });
        }
        // 2) Audiências/Reuniões
        for (const a of auds) {
          const d = toLocalDate(a.dataHora);
          const dd = String(d.getDate()).padStart(2, '0');
          const mm = String(d.getMonth() + 1).padStart(2, '0');
          const displayDate = `${dd}/${mm}/${d.getFullYear()}`;
          const dateIso = `${d.getFullYear()}-${mm}-${dd}`;
          const isReuniao = String(a.processo || '').startsWith('Reunião ');
          const tipo = isReuniao ? (a.processo.includes('Extraordinária') ? 'Reunião Extraordinária' : 'Reunião Ordinária') : 'Audiência';
          eventos.push({ dateIso, displayDate, tipo, titulo: a.assunto || '' });
        }
        const eventosOrdenados = (eventos || [])
          .filter(e => e && (e.dateIso || e.displayDate))
          .sort((a, b) => {
            const da = new Date(a.dateIso || a.displayDate);
            const db = new Date(b.dateIso || b.displayDate);
            return da - db;
          });
        setEventosMes(eventosOrdenados);
      } catch (err) {
        setErroCarregamento(err?.message || 'Falha ao carregar dados iniciais');
        setAlunosCount(0);
        setColabsCount(0);
        setTurmasCount(0);
        setAniversariantesMes([]);
        setAudienciasMes([]);
        setEventosMes([]);
      }
    })();
  }, []);

  // Competência atual
  const hoje = new Date();
  const ano = hoje.getFullYear();
  const mes = hoje.getMonth() + 1;
  const pad2 = (n) => String(n).padStart(2, '0');
  const todayISO = `${ano}-${pad2(mes)}-${pad2(hoje.getDate())}`;

  // IndexedDB contracheques (fallback para localStorage)
  function ccIdbOpen() {
    return new Promise((resolve, reject) => {
      const req = window.indexedDB.open('contracheques_db', 1);
      req.onupgradeneeded = (e) => {
        const db = e.target.result;
        if (!db.objectStoreNames.contains('records')) db.createObjectStore('records', { keyPath: 'key' });
      };
      req.onsuccess = () => resolve(req.result);
      req.onerror = () => reject(req.error);
    });
  }
  async function ccIdbGetAll() {
    const db = await ccIdbOpen();
    return new Promise((resolve, reject) => {
      const tx = db.transaction('records', 'readonly');
      tx.onerror = () => reject(tx.error);
      const req = tx.objectStore('records').getAll();
      req.onsuccess = () => resolve(req.result || []);
      req.onerror = () => reject(req.error);
    });
  }
  function ccLsGet() {
    try {
      const raw = localStorage.getItem('contracheques_db');
      const json = raw ? JSON.parse(raw) : {};
      return typeof json === 'object' && json ? Object.values(json) : [];
    } catch { return []; }
  }

  // Carregamento operacional da competência
  useEffect(() => {
    let alive = true;
    (async () => {
      setLoading(true);
      try {
        const csRaw = await listColaboradores();
        const fer = await listarFeriados(mes, ano);
        const pts = await listarTodosPorMes({ ano, mes });
        const feriasAll = await listAllFerias();
        let cc = [];
        try { cc = await ccIdbGetAll(); } catch { cc = ccLsGet(); }
        const rh = await getYear(ano);
        const cfg = await getConfig();

        if (!alive) return;
        const cs = Array.isArray(csRaw) ? csRaw.filter(c => !isExcludedColab(c)) : [];
        setColabs(cs);
        setFeriadosMes(Array.isArray(fer) ? fer : []);
        setPontoMesMap(typeof pts === 'object' && pts ? pts : {});
        setFeriasAllByMat(typeof feriasAll === 'object' && feriasAll ? feriasAll : {});
        setContrachequesMes(Array.isArray(cc) ? cc.filter(r => Number(r?.ano) === ano && Number(r?.mes) === mes) : []);
        setRhAno(rh || null);
        setConfig(cfg || null);
      } catch (err) {
        setErroCarregamento(err?.message || 'Falha ao carregar dados da competência');
      } finally {
        if (alive) setLoading(false);
      }
    })();
    return () => { alive = false; };
  }, [ano, mes]);

  // Derivados e KPIs de ponto
  const ativosCompetencia = (colabs || [])
    .filter(c => !isExcludedColab(c))
    .filter(c => {
      const startOfMonth = new Date(ano, mes - 1, 1);
      const endOfMonth = new Date(ano, mes, 0);
      const adm = toLocalDate(c?.admissao);
      const resStr = String(c?.rescisao || '').trim();
      const res = resStr ? toLocalDate(resStr) : null;
      if (adm && !isNaN(adm) && adm > endOfMonth) return false;
      if (res && !isNaN(res) && res < startOfMonth) return false;
      return true;
    });

  // Dias úteis até hoje
  const pad2Mes = pad2(mes)
  const expectedWorkdaysUpToToday = (() => {
    const lastDay = new Date(ano, mes, 0).getDate()
    const ferArr = Array.isArray(feriadosMes) ? feriadosMes : []
    const arr = []
    for (let d = 1; d <= lastDay; d++) {
      const iso = `${ano}-${pad2Mes}-${pad2(d)}`
      if (iso > todayISO) break
      if (isWorkday(iso, ferArr)) arr.push(iso)
    }
    return arr
  })()
  const workdaysCount = expectedWorkdaysUpToToday.length

  // ===== Ajuste do cálculo + DEBUG de ausências =====
  let totalExtrasMin = 0
  let colabsComPontoFechado = 0
  let somaFechamentos = 0 // para média do fechamento
  let diasUteisSemRegistroPorMat = []
  const extrasPorDia = new Map()
  const ausenciasPorDiaCount = new Map()

  // Debug: dias úteis considerados
  console.group('DEBUG Dashboard: Dias úteis considerados até hoje')
  console.log('expectedWorkdaysUpToToday:', expectedWorkdaysUpToToday)
  console.log('workdaysCount:', workdaysCount)
  console.groupEnd()

  // Debug: ausências por colaborador
  console.group('DEBUG Dashboard: Ausências por colaborador (dias ISO sem registro)')
  for (const c of ativosCompetencia) {
    const hist = Array.isArray(pontoMesMap[c.matricula]) ? pontoMesMap[c.matricula] : []
    const ferArr = Array.isArray(feriadosMes) ? feriadosMes : []
    const workHist = hist.filter(h => {
      const iso = normalizeToISO(h?.data)
      return isWorkday(iso, ferArr) && iso <= todayISO
    })
    const presentesSet = new Set(workHist.map(h => normalizeToISO(h?.data)))
    const diasComRegistro = presentesSet.size

    // Razão de fechamento deste colaborador
    const fechamentoRatio = workdaysCount > 0 ? (diasComRegistro / workdaysCount) : 0
    somaFechamentos += fechamentoRatio
    const fechado = fechamentoRatio >= 0.9
    if (fechado) colabsComPontoFechado++

    // Dias sem registro (ausências) para este colaborador
    const diasSemRegistro = expectedWorkdaysUpToToday.filter(iso => !presentesSet.has(iso))
    console.log(`${c.nome} (${c.matricula || 's/mat'}):`, diasSemRegistro)

    // Agrega contagem de ausências por dia
    for (const iso of diasSemRegistro) {
      ausenciasPorDiaCount.set(iso, (ausenciasPorDiaCount.get(iso) || 0) + 1)
    }

    // Acúmulo de extras para gráficos
    for (const h of workHist) {
      const min = hhmmToMinutes(h?.total_horas || '00:00')
      const esperado = expectedMinutesForDate(normalizeToISO(h?.data), config)
      const extraMin = Math.max(0, min - esperado)
      totalExtrasMin += extraMin
      const day = normalizeToISO(h?.data)
      extrasPorDia.set(day, (extrasPorDia.get(day) || 0) + extraMin)
    }

    const semReg = Math.max(0, workdaysCount - diasComRegistro)
    if (semReg > 0) diasUteisSemRegistroPorMat.push({ matricula: c.matricula, nome: c.nome, faltantes: semReg, setor: c.setor || 'Sem Setor' })
  }
  console.groupEnd()

  // Debug: ausências agregadas por dia (quantos colaboradores faltaram em cada dia útil)
  console.group('DEBUG Dashboard: Ausências agregadas por dia (ISO => count)')
  console.table(Array.from(ausenciasPorDiaCount.entries()).map(([iso, count]) => ({ dia: iso, faltantes: count })))
  console.groupEnd()

  // ===== Fechamento de ponto: média por colaborador em % (0..100) =====
  const fechamentoPontoPct = ativosCompetencia.length > 0
    ? Number(((somaFechamentos / ativosCompetencia.length) * 100).toFixed(2))
    : 0
  const donutLabel = `${String(fechamentoPontoPct.toFixed(2)).replace('.', ',')}%`

  // Ordenar ranking de ausências
  diasUteisSemRegistroPorMat.sort((a, b) => b.faltantes - a.faltantes)

  // Gráficos a partir de extrasPorDia (minutos -> horas)
  const extrasByWeekday = { 0:0,1:0,2:0,3:0,4:0,5:0,6:0 };
  for (const [iso, min] of extrasPorDia.entries()) {
    const wd = toLocalDate(iso).getDay();
    extrasByWeekday[wd] += min;
  }
  const horasExtrasSemanais = [
    { label: 'Seg', value: +(extrasByWeekday[1] / 60).toFixed(2) },
    { label: 'Ter', value: +(extrasByWeekday[2] / 60).toFixed(2) },
    { label: 'Qua', value: +(extrasByWeekday[3] / 60).toFixed(2) },
    { label: 'Qui', value: +(extrasByWeekday[4] / 60).toFixed(2) },
    { label: 'Sex', value: +(extrasByWeekday[5] / 60).toFixed(2) },
    { label: 'Sáb', value: +(extrasByWeekday[6] / 60).toFixed(2) },
    { label: 'Dom', value: +(extrasByWeekday[0] / 60).toFixed(2) },
  ];
  const horasExtrasDiarias = Array.from(extrasPorDia.entries())
    .sort((a, b) => new Date(a[0]) - new Date(b[0]))
    .map(([iso, min]) => ({ label: String(toLocalDate(iso).getDate()), value: +(min / 60).toFixed(2) }));

  // ===== Projeção de salário bruto pelas regras do RH (sem contracheques) =====
  function cargoPercentFromRhAno(cargo, rh) {
    const cm = (rh && rh.cargos) || {}
    const toPct = (v) => Number(String(v || 0).replace(',', '.')) || 0
    const k = String(cargo || '').toLowerCase()
    if (k.includes('líder') || k.includes('lider')) return toPct(cm.liderPct) || 100
    if (k.includes('diretor')) return toPct(cm.diretorPct) || 100
    if (k.includes('assistente')) return toPct(cm.assistentePct) || 100
    return toPct(cm.colaboradorPct) || 100
  }

  // Dias úteis do mês de referência (inteiro)
  function countWorkdaysInMonth(anoRef, mesRef, ferArr) {
    const lastDay = new Date(anoRef, mesRef, 0).getDate()
    const m = pad2(mesRef)
    let count = 0
    for (let d = 1; d <= lastDay; d++) {
      const iso = `${anoRef}-${m}-${pad2(d)}`
      if (isWorkday(iso, Array.isArray(ferArr) ? ferArr : [])) count++
    }
    return count
  }

  // Helpers para férias no próximo mês (mesma regra de Relatórios, versão local)
  function brToYearMonth(str) {
    const m = String(str || '').match(/(\d{2})\/(\d{2})\/(\d{4})/)
    return m ? `${m[3]}-${m[2]}` : null
  }
  function isoToYearMonth(iso) {
    const m = String(iso || '').match(/(\d{4})-(\d{2})-(\d{2})/)
    return m ? `${m[1]}-${m[2]}` : null
  }
  function ymKey(anoX, mesX) {
    return `${String(anoX).padStart(4,'0')}-${String(mesX).padStart(2,'0')}`
  }
  function nextMonth(anoX, mesX) {
    const nm = mesX + 1 > 12 ? 1 : mesX + 1
    const na = mesX + 1 > 12 ? anoX + 1 : anoX
    return { ano: na, mes: nm }
  }
  function getFeriasNextMonthRemLocal(matricula, salarioBase, rhYear) {
    try {
      const { ano: na, mes: nm } = nextMonth(ano, mes)
      const nextYM = ymKey(na, nm)
      const list = Array.isArray(feriasAllByMat[String(matricula)] || []) ? feriasAllByMat[String(matricula)] : []
      const match = list.find(f => isoToYearMonth(f.inicioISO) === nextYM)
      if (!match) return { feriasRemuneracao: 0, feriasUmTerco: 0 }
      const feriasPct = Number(String(rhYear?.adicionais?.feriasPct || '33.3333').replace(',', '.')) / 100
      const umTercoVal = (salarioBase || 0) * (feriasPct > 0 ? feriasPct : (1/3))
      const remunVal = (salarioBase || 0)
      return { feriasRemuneracao: remunVal, feriasUmTerco: umTercoVal }
    } catch {
      return { feriasRemuneracao: 0, feriasUmTerco: 0 }
    }
  }

  function projectedGrossForColab(c, rh) {
    // Salário base: salário mínimo x % cargo; fallback para salarioAtual do colaborador
    const salMin = toNumberBR(rh?.salarioMinimo)
    const cargoPct = cargoPercentFromRhAno(c?.cargo, rh)
    const tentativaBase = salMin * (cargoPct / 100)
    const salarioBase = tentativaBase > 0 ? tentativaBase : toNumberBR(c?.salarioAtual)

    // Insalubridade (com fallback para percentuais padrão caso RH esteja vazio)
    const insRules = rh?.insalubridade || {}
    const insSel = String(c?.insalubridade || 'nenhuma').toLowerCase()
    const insPctRaw = Number(String(
      insSel === 'minimo' ? insRules.minimoPct
      : insSel === 'medio' ? insRules.medioPct
      : insSel === 'maximo' ? insRules.maximoPct
      : 0
    ).replace(',', '.')) / 100
    const insPctFinal = insPctRaw > 0
      ? insPctRaw
      : (insSel === 'minimo' ? 0.10 : insSel === 'medio' ? 0.20 : insSel === 'maximo' ? 0.40 : 0)
    const insalubridade = salarioBase * (insPctFinal > 0 ? insPctFinal : 0)

    // Periculosidade (com fallback 30% caso RH esteja vazio)
    const pericPctRaw = Number(String(rh?.adicionais?.periculosidadePct || 0).replace(',', '.')) / 100
    const pericPct = pericPctRaw > 0 ? pericPctRaw : 0.30
    const periculosidade = String(c?.periculosidade || '').toLowerCase() === 'sim'
      ? (salarioBase * (pericPct > 0 ? pericPct : 0))
      : 0

    // Salário Família: prioriza valor do perfil; se indisponível, usa regras do RH
    const sfAtivo = String(c?.salarioFamilia || '').toLowerCase() === 'sim'
    const sfPerfilVal = toNumberBR(c?.salarioFamiliaValor)
    const limiteSF = toNumberBR(rh?.descontos?.limiteSalarioFamilia)
    const quotaSF = toNumberBR(rh?.beneficios?.salarioFamilia)
    const dependentes = Number(c?.dependentes || 0)
    const salarioFamilia = sfAtivo
      ? (sfPerfilVal > 0
          ? sfPerfilVal
          : ((limiteSF > 0 && salarioBase <= limiteSF) ? (dependentes * quotaSF) : 0))
      : 0

    // Dias úteis do mês
    const diasUteisMes = countWorkdaysInMonth(ano, mes, feriadosMes)

    // VA/VT por dia útil (VA usa valor do perfil como fallback)
    const vaPerDiaRh = toNumberBR(rh?.beneficios?.valeAlimentacao)
    const vaPerDiaPerfil = toNumberBR(c?.vaValorDiario)
    const vaPerDia = vaPerDiaRh > 0 ? vaPerDiaRh : vaPerDiaPerfil
    const vaHabilitado = String(c?.vaSimNao || '').toLowerCase() === 'sim'
    const valeAlimentacao = vaHabilitado ? (vaPerDia * diasUteisMes) : 0

    const vtPerDia = toNumberBR(rh?.beneficios?.valeTransporte)
    const vtHabilitado = String(c?.vtSimNao || '').toLowerCase() === 'sim'
    // ATENÇÃO: desconsiderar vtQuantidade, usar apenas valor diário correto do perfil
    const valeTransporte = vtHabilitado ? (vtPerDia * diasUteisMes) : 0

    // Férias (adiantadas quando houver para próximo mês)
    const { feriasRemuneracao, feriasUmTerco } = getFeriasNextMonthRemLocal(c?.matricula, salarioBase, rh)

    const total =
      (salarioBase || 0) +
      (insalubridade || 0) +
      (periculosidade || 0) +
      (salarioFamilia || 0) +
      (valeAlimentacao || 0) +
      (valeTransporte || 0) +
      (feriasRemuneracao || 0) +
      (feriasUmTerco || 0)

    return {
      salarioBase,
      insalubridade,
      periculosidade,
      salarioFamilia,
      valeAlimentacao,
      valeTransporte,
      feriasRemuneracao,
      feriasUmTerco,
      total: Number.isFinite(total) ? total : 0,
    }
  }

  // Base bruta da folha (projetada)
  const colaboradoresAtivosCompetencia = ativosCompetencia
  const brutoFolha = (() => {
    let sum = 0
    for (const c of colaboradoresAtivosCompetencia) {
      const proj = projectedGrossForColab(c, rhAno)
      sum += proj.total
    }
    console.group('DEBUG Folha (Projeção RH)')
    console.log('Fonte: projeção pelas regras do RH', { ano, mes, ativos: colaboradoresAtivosCompetencia.length, totalBrutoProjetado: sum })
    console.groupEnd()
    return sum
  })()

  const descricaoCustoFolha = `Base: bruto projetado por regras do RH (salário mínimo x % cargo + insalubridade + periculosidade + salário família quando elegível + vale alimentação + vale transporte + férias quando houver para o mês seguinte); Encargos: INSS, RAT/SAT ajustado por FAP, Salário-Educação, Sistema S, Incra, FGTS e Provisão de FGTS (40% sobre o FGTS).`;

  // Encargos patronais (percentuais como fração; FAP é fator)
  const inssPatronal = asPercentFraction(config?.inssPatronal ?? 20)
  const ratSatPct = asPercentFraction(config?.ratSat ?? 1)
  const fap = asFactor(config?.fap ?? 1) // fator, não percentual
  const salEduc = asPercentFraction(config?.salarioEducacao ?? 2.5)
  const sistemaS = asPercentFraction(config?.sistemaS ?? 3.1)
  const incra = asPercentFraction(config?.incra ?? 0.2)
  const fgts = asPercentFraction(config?.fgts ?? 8)
  const fgtsProvisaoPct = asPercentFraction(config?.fgtsProvisao ?? 40) // 40% sobre o FGTS
  const ratSatFap = ratSatPct * fap                 // 1% * 1.00 = 1%
  const fgtsProvisaoSobreBase = fgts * fgtsProvisaoPct // 8% * 40% = 3,2%

  console.group('DEBUG Encargos');
  console.table([
    { nome: 'INSS', pct: inssPatronal * 100 },
    { nome: 'RAT/SAT*FAP', pct: ratSatFap * 100 },
    { nome: 'Salário-Educação', pct: salEduc * 100 },
    { nome: 'Sistema S', pct: sistemaS * 100 },
    { nome: 'INCRA', pct: incra * 100 },
    { nome: 'FGTS', pct: fgts * 100 },
    { nome: 'Provisão FGTS', pct: fgtsProvisaoSobreBase * 100 },
  ]);
  console.groupEnd();

  const totalFracaoEncargos =
    inssPatronal +
    ratSatFap +
    salEduc +
    sistemaS +
    incra +
    fgts +
    fgtsProvisaoSobreBase;

  const custoEstimadoFolha = {
    base: brutoFolha,
    total: brutoFolha * (1 + totalFracaoEncargos),
  };
  //const descricaoCustoFolha = `Base: bruto projetado por regras do RH (salário mínimo x % cargo + insalubridade + periculosidade + salário família quando elegível); Encargos: INSS, RAT/SAT ajustado por FAP, Salário-Educação, Sistema S, Incra, FGTS e Provisão de FGTS (40% sobre o FGTS).`;

  // Totais dos encargos (valores em R$ sobre a base bruta)
  const valoresEncargos = {
    inss: custoEstimadoFolha.base * inssPatronal,
    ratSatFap: custoEstimadoFolha.base * ratSatFap,
    salEduc: custoEstimadoFolha.base * salEduc,
    sistemaS: custoEstimadoFolha.base * sistemaS,
    incra: custoEstimadoFolha.base * incra,
    fgts: custoEstimadoFolha.base * fgts,
    fgtsProvisao: custoEstimadoFolha.base * fgtsProvisaoSobreBase,
  };

  // Estilos base com suporte a tema via CSS vars (claro/escuro)
  const pageStyle = { padding: 20, background: 'var(--bg, #0f0f0f)', minHeight: '100dvh', color: 'var(--text, #f0f0f0)' };
  const cardStyle = {
    background: 'var(--card-bg, #1a1a1a)',
    color: 'var(--text, #f0f0f0)',
    border: '1px solid var(--border, #2a2a2a)',
    borderRadius: 12,
    padding: 16,
    boxShadow: '0 4px 12px rgba(0,0,0,0.25)',
  };
  const cardHeaderStyle = { margin: 0, marginBottom: 8, fontSize: 16, fontWeight: 600, color: 'var(--text, #f0f0f0)' };
  const muted = { color: 'var(--muted, #a0a0a0)' };

  // ===== Bruto por Setor (projeção RH por colaborador) =====
  const brutoPorSetorRows = (() => {
    const acc = new Map(); // setor -> soma por componente
    for (const c of colaboradoresAtivosCompetencia) {
      const setor = c?.setor || 'Sem Setor';
      const proj = projectedGrossForColab(c, rhAno);
      const cur = acc.get(setor) || {
        salarioBase: 0, insalubridade: 0, periculosidade: 0, salarioFamilia: 0,
        valeAlimentacao: 0, valeTransporte: 0, feriasRemuneracao: 0, feriasUmTerco: 0, bruto: 0
      }
      cur.salarioBase += proj.salarioBase || 0
      cur.insalubridade += proj.insalubridade || 0
      cur.periculosidade += proj.periculosidade || 0
      cur.salarioFamilia += proj.salarioFamilia || 0
      cur.valeAlimentacao += proj.valeAlimentacao || 0
      cur.valeTransporte += proj.valeTransporte || 0
      cur.feriasRemuneracao += proj.feriasRemuneracao || 0
      cur.feriasUmTerco += proj.feriasUmTerco || 0
      cur.bruto += proj.total || 0
      acc.set(setor, cur)
    }
    const total = Array.from(acc.values()).reduce((a, b) => a + b.bruto, 0);
    const rows = Array.from(acc.entries()).map(([setor, comps]) => ({
      setor,
      ...comps,
      pct: total > 0 ? +(comps.bruto / total).toFixed(4) : 0,
    }));
    rows.sort((a, b) => b.bruto - a.bruto);
    console.group('DEBUG Bruto por Setor (Projeção RH)');
    console.table(rows.map(r => ({
      setor: r.setor, base: r.salarioBase, ins: r.insalubridade, per: r.periculosidade,
      sf: r.salarioFamilia, va: r.valeAlimentacao, vt: r.valeTransporte,
      fer: r.feriasRemuneracao, fer13: r.feriasUmTerco, bruto: r.bruto, pct: r.pct * 100
    })));
    console.groupEnd();
    return rows;
  })()

  // Totais gerais por coluna (somatório de todos os setores)
  const brutoPorSetorTotals = (() => {
    const t = {
      salarioBase: 0, insalubridade: 0, periculosidade: 0, salarioFamilia: 0,
      valeAlimentacao: 0, valeTransporte: 0, feriasRemuneracao: 0, feriasUmTerco: 0, bruto: 0
    }
    for (const r of brutoPorSetorRows) {
      t.salarioBase += r.salarioBase || 0
      t.insalubridade += r.insalubridade || 0
      t.periculosidade += r.periculosidade || 0
      t.salarioFamilia += r.salarioFamilia || 0
      t.valeAlimentacao += r.valeAlimentacao || 0
      t.valeTransporte += r.valeTransporte || 0
      t.feriasRemuneracao += r.feriasRemuneracao || 0
      t.feriasUmTerco += r.feriasUmTerco || 0
      t.bruto += r.bruto || 0
    }
    return t
  })()

  {/* Bruto por setor dentro da mesma coluna do Total estimado */}
  <div style={{ marginTop: 8 }}>
    {brutoPorSetorRows.length === 0 ? (
      <div style={{ ...muted, fontSize: 12 }}>Sem setores.</div>
    ) : (
      <div style={{ overflowX: 'auto', maxWidth: '100%' }}>
      <ul style={{ listStyle: 'none', padding: 0, margin: 0, minWidth: 1120 }}>
        {/* Cabeçalho das colunas */}
        <li
          style={{
            display: 'grid',
            gridTemplateColumns: 'minmax(140px, 1.2fr) repeat(9, minmax(100px, auto))',
            gap: 8,
            alignItems: 'center',
            fontSize: 12,
            padding: '4px 0',
            borderBottom: '2px solid var(--border, #2a2a2a)',
            fontWeight: 700,
            whiteSpace: 'nowrap',
          }}
        >
          <span style={{ ...muted }}>Setor</span>
          <span style={{ textAlign: 'center' }}>Salário Base</span>
          <span style={{ textAlign: 'center' }}>Insalubridade</span>
          <span style={{ textAlign: 'center' }}>Periculosidade</span>
          <span style={{ textAlign: 'center' }}>Salário Família</span>
          <span style={{ textAlign: 'center' }}>Vale Alimentação</span>
          <span style={{ textAlign: 'center' }}>Vale Transporte</span>
          <span style={{ textAlign: 'center' }}>Férias (Rem.)</span>
          <span style={{ textAlign: 'center' }}>Férias (1/3)</span>
          <span style={{ textAlign: 'center' }}>Total</span>
        </li>
        {brutoPorSetorRows.map((row) => (
          <li
            key={row.setor}
            style={{
              display: 'grid',
              gridTemplateColumns: 'minmax(140px, 1.2fr) repeat(9, minmax(100px, auto))',
              gap: 8,
              alignItems: 'center',
              fontSize: 12,
              padding: '2px 0',
              borderBottom: '1px dashed var(--border, #2a2a2a)',
              whiteSpace: 'nowrap',
            }}
          >
            <span style={{ ...muted }}>{row.setor}</span>
            <span style={{ textAlign: 'center' }}>{fmtCurrencyBR(row.salarioBase)}</span>
            <span style={{ textAlign: 'center' }}>{fmtCurrencyBR(row.insalubridade)}</span>
            <span style={{ textAlign: 'center' }}>{fmtCurrencyBR(row.periculosidade)}</span>
            <span style={{ textAlign: 'center' }}>{fmtCurrencyBR(row.salarioFamilia)}</span>
            <span style={{ textAlign: 'center' }}>{fmtCurrencyBR(row.valeAlimentacao)}</span>
            <span style={{ textAlign: 'center' }}>{fmtCurrencyBR(row.valeTransporte)}</span>
            <span style={{ textAlign: 'center' }}>{fmtCurrencyBR(row.feriasRemuneracao)}</span>
            <span style={{ textAlign: 'center' }}>{fmtCurrencyBR(row.feriasUmTerco)}</span>
            <span style={{ fontWeight: 600, textAlign: 'center' }}>{fmtCurrencyBR(row.bruto)}</span>
          </li>
        ))}
      </ul>
      </div>
    )}
  </div>

  // KPIs rápidos
  const totalExtrasHoras = +(totalExtrasMin / 60).toFixed(2);
  const absenteismoPct = (() => {
    const ferArr = Array.isArray(feriadosMes) ? feriadosMes : [];
    const totalEsperado = workdaysCount * ativosCompetencia.length;
    const totalComRegistro = Object.values(pontoMesMap).reduce((acc, arr) => {
      const presentes = new Set(
        (arr || [])
          .filter(h => {
            const iso = normalizeToISO(h?.data);
            return isWorkday(iso, ferArr) && iso <= todayISO;
          })
          .map(h => normalizeToISO(h?.data))
      ).size;
      return acc + presentes;
    }, 0);
    const faltas = Math.max(0, totalEsperado - totalComRegistro);
    return totalEsperado > 0 ? +(faltas / totalEsperado).toFixed(4) : 0;
  })();

  return (
    <div style={pageStyle}>
      {/* Topo: relógio e status */}
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 16 }}>
        <ElegantClock />
        <div style={{ fontSize: 14, ...muted }}>
          {erroCarregamento ? `Erro: ${erroCarregamento}` : (loading ? 'Carregando...' : '')}
        </div>
      </div>

      {/* Resumo rápido: KPIs */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, minmax(0, 1fr))', gap: 12, marginBottom: 16 }}>
        <div style={cardStyle}>
          <div style={{ ...muted, marginBottom: 4 }}>Alunos</div>
          <div style={{ fontSize: 22, fontWeight: 700 }}>{alunosCount}</div>
        </div>
        <div style={cardStyle}>
          <div style={{ ...muted, marginBottom: 4 }}>Colaboradores</div>
          <div style={{ fontSize: 22, fontWeight: 700 }}>{colabsCount}</div>
        </div>
        <div style={cardStyle}>
          <div style={{ ...muted, marginBottom: 4 }}>Turmas</div>
          <div style={{ fontSize: 22, fontWeight: 700 }}>{turmasCount}</div>
        </div>
        <div style={cardStyle}>
          <div style={{ ...muted, marginBottom: 4 }}>Absenteísmo</div>
          <div style={{ fontSize: 22, fontWeight: 700, color: 'var(--accent, #4f46e5)' }}>{Math.round(absenteismoPct * 100)}%</div>
        </div>
      </div>

      {/* Linha 1: Gráficos */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, minmax(0, 1fr))', gap: 16, marginBottom: 16 }}>
        <div style={cardStyle}>
          <h3 style={cardHeaderStyle}>Horas Extras por Semana</h3>
          <BarChart data={horasExtrasSemanais} width={360} height={180} />
          <div style={{ ...muted, marginTop: 6 }}>Total no mês: {totalExtrasHoras}h</div>
        </div>

        <div style={cardStyle}>
          <h3 style={cardHeaderStyle}>Fechamento do Ponto</h3>
          <DonutChart percent={fechamentoPontoPct / 100} labelText={donutLabel} width={320} height={180} />
          <div style={{ color: 'var(--muted, #6b7280)', marginTop: 6 }}>
            Fechados: {colabsComPontoFechado}/{ativosCompetencia.length} Colaboradores
          </div>
        </div>

        <div style={cardStyle}>
          <h3 style={cardHeaderStyle}>Horas Extras (Acumulado)</h3>
          <LineChart points={horasExtrasDiarias} width={360} height={180} />
          <div style={{ ...muted, marginTop: 6 }}>Distribuição diária de extras (h)</div>
        </div>
      </div>

      {/* Linha 2: Coluna 1 = Maiores ausências, Colunas 2-3 = Eventos do Mês */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, minmax(0, 1fr))', gap: 16, marginBottom: 16 }}>
        {/* Coluna 1 - Maiores ausências */}
        <div style={cardStyle}>
          <h3 style={cardHeaderStyle}>Maiores Ausências</h3>
          {diasUteisSemRegistroPorMat.length === 0 ? (
            <div style={muted}>Sem ausências registradas.</div>
          ) : (
            <ul style={{ listStyle: 'none', padding: 0, margin: 0 }}>
              {diasUteisSemRegistroPorMat.slice(0, 8).map((item, idx) => (
                <li key={idx} style={{ padding: '6px 0', borderBottom: '1px solid var(--border, #e5e7eb)' }}>
                  <span style={{ fontWeight: 600 }}>{item?.nome || 'Colaborador'}</span>
                  {' — '}
                  {item?.faltantes ?? 0} dia(s)
                  {' — '}
                  <span style={muted}>{item?.setor || 'Sem Setor'}</span>
                </li>
              ))}
            </ul>
          )}
        </div>

        {/* Colunas 2 e 3 - Eventos do Mês */}
        <div style={{ ...cardStyle, gridColumn: '2 / span 2' }}>
          <h3 style={cardHeaderStyle}>Eventos do Mês</h3>
          {eventosMes.length === 0 ? (
            <div style={muted}>Sem eventos neste mês.</div>
          ) : (
            <ul style={{ listStyle: 'none', padding: 0, margin: 0 }}>
              {eventosMes.map((ev, idx) => (
                <li key={idx} style={{ padding: '6px 0', borderBottom: '1px solid var(--border, #e5e7eb)' }}>
                  {ev.displayDate || ev.dateIso} - {ev.tipo} - {ev.titulo}
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>

      {/* Linha 3: Custo estimado da folha + Bruto por Setor */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, minmax(0, 1fr))', gap: 16 }}>
        <div style={{ ...cardStyle, gridColumn: '1 / span 3' }}>
          <h3 style={cardHeaderStyle}>Custo Estimado da Folha (Mês)</h3>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(8, minmax(120px, 1fr))', gap: 12 }}>
            <div>
              <div style={{ ...muted, textAlign: 'center' }}>Bruto (salários)</div>
              <div style={{ fontSize: 16, fontWeight: 600, textAlign: 'center' }}>{fmtCurrencyBR(custoEstimadoFolha.base)}</div>
            </div>
            <div>
              <div style={{ ...muted, textAlign: 'center' }}>INSS Patronal</div>
              <div style={{ fontWeight: 600, textAlign: 'center' }}>{fmtCurrencyBR(valoresEncargos.inss)}</div>
            </div>
            <div>
              <div style={{ ...muted, textAlign: 'center' }}>Salário-Educação</div>
              <div style={{ fontWeight: 600, textAlign: 'center' }}>{fmtCurrencyBR(valoresEncargos.salEduc)}</div>
            </div>
            <div>
              <div style={{ ...muted, textAlign: 'center' }}>INCRA</div>
              <div style={{ fontWeight: 600, textAlign: 'center' }}>{fmtCurrencyBR(valoresEncargos.incra)}</div>
            </div>
            <div>
              <div style={{ ...muted, textAlign: 'center' }}>RAT/SAT*FAP</div>
              <div style={{ fontWeight: 600, textAlign: 'center' }}>{fmtCurrencyBR(valoresEncargos.ratSatFap)}</div>
            </div>
            <div>
              <div style={{ ...muted, textAlign: 'center' }}>Sistema S</div>
              <div style={{ fontWeight: 600, textAlign: 'center' }}>{fmtCurrencyBR(valoresEncargos.sistemaS)}</div>
            </div>
            <div>
              <div style={{ ...muted, textAlign: 'center' }}>FGTS</div>
              <div style={{ fontWeight: 600, textAlign: 'center' }}>{fmtCurrencyBR(valoresEncargos.fgts)}</div>
            </div>
            <div>
              <div style={{ ...muted, textAlign: 'center' }}>Provisão Multa FGTS</div>
              <div style={{ fontWeight: 600, textAlign: 'center' }}>{fmtCurrencyBR(valoresEncargos.fgtsProvisao)}</div>
            </div>
          </div>
          {/* Bruto por setor em largura total do cartão */}
          <div style={{ marginTop: 12 }}>
            {brutoPorSetorRows.length === 0 ? (
              <div style={{ ...muted, fontSize: 12 }}>Sem setores.</div>
            ) : (
              <ul style={{ listStyle: 'none', padding: 0, margin: 0 }}>
                {/* Cabeçalho */}
                <li
                  style={{
                    display: 'grid',
                    gridTemplateColumns: 'minmax(160px, 1.3fr) repeat(9, minmax(96px, 1fr))',
                    gap: 8,
                    alignItems: 'center',
                    fontSize: 12,
                    padding: '4px 0',
                    borderBottom: '2px solid var(--border, #2a2a2a)',
                    fontWeight: 700,
                  }}
                >
                  <span style={{ ...muted }}>Setor</span>
                  <span style={{ textAlign: 'center' }}>Base</span>
                  <span style={{ textAlign: 'center' }}>Insalubridade</span>
                  <span style={{ textAlign: 'center' }}>Periculosidade</span>
                  <span style={{ textAlign: 'center' }}>Salário Família</span>
                  <span style={{ textAlign: 'center' }}>VA</span>
                  <span style={{ textAlign: 'center' }}>VT</span>
                  <span style={{ textAlign: 'center' }}>Férias (Rem.)</span>
                  <span style={{ textAlign: 'center' }}>Férias (1/3)</span>
                  <span style={{ textAlign: 'center' }}>Total</span>
                </li>
                {/* Linhas */}
                {brutoPorSetorRows.map((row) => (
                  <li
                    key={row.setor}
                    style={{
                      display: 'grid',
                      gridTemplateColumns: 'minmax(160px, 1.3fr) repeat(9, minmax(96px, 1fr))',
                      gap: 8,
                      alignItems: 'center',
                      fontSize: 12,
                      padding: '2px 0',
                      borderBottom: '1px dashed var(--border, #2a2a2a)',
                    }}
                  >
                    <span style={{ ...muted }}>{row.setor}</span>
                    <span style={{ textAlign: 'center' }}>{fmtCurrencyBR(row.salarioBase)}</span>
                    <span style={{ textAlign: 'center' }}>{fmtCurrencyBR(row.insalubridade)}</span>
                    <span style={{ textAlign: 'center' }}>{fmtCurrencyBR(row.periculosidade)}</span>
                    <span style={{ textAlign: 'center' }}>{fmtCurrencyBR(row.salarioFamilia)}</span>
                    <span style={{ textAlign: 'center' }}>{fmtCurrencyBR(row.valeAlimentacao)}</span>
                    <span style={{ textAlign: 'center' }}>{fmtCurrencyBR(row.valeTransporte)}</span>
                    <span style={{ textAlign: 'center' }}>{fmtCurrencyBR(row.feriasRemuneracao)}</span>
                    <span style={{ textAlign: 'center' }}>{fmtCurrencyBR(row.feriasUmTerco)}</span>
                    <span style={{ fontWeight: 600, textAlign: 'center' }}>{fmtCurrencyBR(row.bruto)}</span>
                  </li>
                ))}
                {/* Linha de totais */}
                <li
                  style={{
                    display: 'grid',
                    gridTemplateColumns: 'minmax(160px, 1.3fr) repeat(9, minmax(96px, 1fr))',
                    gap: 8,
                    alignItems: 'center',
                    fontSize: 12,
                    padding: '6px 0',
                    borderTop: '2px solid var(--border, #2a2a2a)',
                    fontWeight: 700,
                  }}
                >
                  <span style={{ ...muted }}>Totais</span>
                  <span style={{ textAlign: 'center' }}>{fmtCurrencyBR(brutoPorSetorTotals.salarioBase)}</span>
                  <span style={{ textAlign: 'center' }}>{fmtCurrencyBR(brutoPorSetorTotals.insalubridade)}</span>
                  <span style={{ textAlign: 'center' }}>{fmtCurrencyBR(brutoPorSetorTotals.periculosidade)}</span>
                  <span style={{ textAlign: 'center' }}>{fmtCurrencyBR(brutoPorSetorTotals.salarioFamilia)}</span>
                  <span style={{ textAlign: 'center' }}>{fmtCurrencyBR(brutoPorSetorTotals.valeAlimentacao)}</span>
                  <span style={{ textAlign: 'center' }}>{fmtCurrencyBR(brutoPorSetorTotals.valeTransporte)}</span>
                  <span style={{ textAlign: 'center' }}>{fmtCurrencyBR(brutoPorSetorTotals.feriasRemuneracao)}</span>
                  <span style={{ textAlign: 'center' }}>{fmtCurrencyBR(brutoPorSetorTotals.feriasUmTerco)}</span>
                  <span style={{ fontWeight: 700, textAlign: 'center' }}>{fmtCurrencyBR(brutoPorSetorTotals.bruto)}</span>
                </li>
              </ul>
            )}
          </div>
          {/* Total estimado + gráficos de pizza */}
          <div style={{ marginTop: 16 }}>
            <div style={{ display: 'flex', alignItems: 'baseline', gap: 8 }}>
              <div style={muted}>Total estimado</div>
              <div style={{ fontSize: 20, fontWeight: 800, color: 'var(--success, #10b981)' }}>{fmtCurrencyBR(custoEstimadoFolha.total)}</div>
            </div>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, minmax(0, 1fr))', gap: 16, marginTop: 8 }}>
              {/* Pizza 1: composição do total estimado por itens */}
              <div style={cardStyle}>
                <PieChart
                  title="Por item de custo"
                  width={360}
                  height={220}
                  items={[
                    { label: 'Bruto (salários)', value: custoEstimadoFolha.base },
                    { label: 'INSS Patronal', value: valoresEncargos.inss },
                    { label: 'Salário-Educação', value: valoresEncargos.salEduc },
                    { label: 'INCRA', value: valoresEncargos.incra },
                    { label: 'RAT/SAT*FAP', value: valoresEncargos.ratSatFap },
                    { label: 'Sistema S', value: valoresEncargos.sistemaS },
                    { label: 'FGTS', value: valoresEncargos.fgts },
                    { label: 'Provisão Multa FGTS', value: valoresEncargos.fgtsProvisao },
                  ]}
                />
              </div>
              {/* Pizza 2: composição por setor do total estimado */}
              <div style={cardStyle}>
                <PieChart
                  title="Por setor"
                  width={360}
                  height={220}
                  items={brutoPorSetorRows.map(r => ({ label: r.setor, value: r.bruto * (1 + totalFracaoEncargos) }))}
                />
              </div>
            </div>
          </div>
          <div style={{ marginTop: 8, ...muted }}>{descricaoCustoFolha}</div>
        </div>
      </div>

    </div>
  );
}

function expectedMinutesForDate(dateStr, config) {
  try {
    const wd = toLocalDate(dateStr).getDay();
    const carga = (config && config.cargaHoraria) || null;
    if (carga && typeof carga === 'object') {
      const keys = ['domingo', 'segunda', 'terca', 'quarta', 'quinta', 'sexta', 'sabado'];
      const key = keys[wd];
      const hhmm = String(carga[key] || '00:00');
      return hhmmToMinutes(hhmm || '00:00');
    }
    // fallback jornadaDiariaMinutos ou padrão 8h em dias úteis
    const jornada = Number((config && config.jornadaDiariaMinutos) || 0);
    if (wd === 0 || wd === 6) return 0;
    if (jornada > 0) return jornada;
    return 8 * 60;
  } catch {
    return 8 * 60;
  }
}
function PieChart({ items = [], width = 360, height = 220, title = '' }) {
  const sum = items.reduce((acc, it) => acc + (Number(it.value) || 0), 0);
  const cx = width / 2;
  const cy = height / 2;
  const r = Math.min(width, height) / 2 - 12;
  let start = 0;
  function polarToCartesian(cx, cy, r, angle) {
    const rad = (angle - 90) * Math.PI / 180;
    return { x: cx + (r * Math.cos(rad)), y: cy + (r * Math.sin(rad)) };
  }
  function arcPath(startAngle, endAngle) {
    const startPt = polarToCartesian(cx, cy, r, endAngle);
    const endPt = polarToCartesian(cx, cy, r, startAngle);
    const largeArcFlag = endAngle - startAngle <= 180 ? 0 : 1;
    return `M ${startPt.x} ${startPt.y} A ${r} ${r} 0 ${largeArcFlag} 0 ${endPt.x} ${endPt.y} L ${cx} ${cy} Z`;
  }
  const palette = ['#34d399','#60a5fa','#f59e0b','#ef4444','#8b5cf6','#10b981','#fb7185','#f472b6','#22d3ee','#a3e635'];
  const slices = items.map((it, idx) => {
    const val = Number(it.value) || 0;
    const pct = sum > 0 ? (val / sum) : 0;
    const sweep = pct * 360;
    const path = arcPath(start, start + sweep);
    const slice = { path, color: it.color || palette[idx % palette.length], pct, label: it.label, value: val };
    start += sweep;
    return slice;
  });
  return (
    <div style={{ display: 'flex', gap: 12 }}>
      <svg width={width} height={height}>
        <g>
          {slices.map((s, i) => (
            <path key={i} d={s.path} fill={s.color} stroke="var(--card-bg, #1a1a1a)" strokeWidth={1} />
          ))}
        </g>
        {title ? <text x={cx} y={20} textAnchor="middle" fill="var(--text, #f0f0f0)" style={{ fontSize: 12 }}>{title}</text> : null}
      </svg>
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(1, minmax(0, 1fr))', gap: 6, alignContent: 'start' }}>
        {slices.map((s, i) => (
          <div key={i} style={{ display: 'flex', alignItems: 'center', gap: 8, fontSize: 12 }}>
            <span style={{ width: 12, height: 12, background: s.color, display: 'inline-block', borderRadius: 2 }}></span>
            <span style={{ color: 'var(--muted, #a0a0a0)' }}>{s.label}</span>
            <span style={{ marginLeft: 'auto', fontWeight: 600 }}>{fmtCurrencyBR(s.value)}</span>
            <span style={{ color: 'var(--muted, #a0a0a0)' }}>{String((s.pct * 100).toFixed(2)).replace('.', ',')}%</span>
          </div>
        ))}
      </div>
    </div>
  );
}