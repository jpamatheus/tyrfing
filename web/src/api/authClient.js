export function isSuperUser(user) {
  const uname = String(
    user?.username || user?.login || localStorage.getItem('usuarioNome') || ''
  ).toLowerCase();
  const role = String(user?.role || '').toLowerCase();
  return uname === 'administrador.tyrfing' || role === 'superuser';
}
export function userFromColaborador(c) {
  const matricula = String(c?.matricula || c?.id || c?.colaborador_id || '');
  const username = String(c?.login || c?.email || matricula || '');
  const nome = String(c?.nome || c?.nomeCompleto || username || '');
  const role =
    username.toLowerCase() === 'administrador.tyrfing' ? 'superuser' : 'user';
  return { matricula, username, nome, role };
}

export function parseNivel(nivelOrRole) {
  const s = String(nivelOrRole || '').trim().toLowerCase();
  if (!s) return 3;
  if (s === 'superuser') return 99;
  const match = s.match(/nivel\s*(\d+)|^(\d+)$/);
  const n = match ? Number(match[1] || match[2]) : NaN;
  return Number.isFinite(n) ? n : 3;
}

export function getNivelUsuario(user) {
  const fromProp = Number(user?.nivelUsuario);
  if (Number.isFinite(fromProp)) return fromProp;
  const role = String(user?.role || '').toLowerCase();
  return parseNivel(role);
}
export function normalizeRole(roleOrNivel) {
  const n = parseNivel(roleOrNivel);
  if (n === 99) return 'superuser';
  return `nivel${n}`;
}
export function setActingUser(user) {
  try {
    const withNivel = user && user.nivelUsuario == null
      ? { ...user, nivelUsuario: getNivelUsuario(user) }
      : user;
    localStorage.setItem('authUser', JSON.stringify(withNivel));
    localStorage.setItem('usuarioNome', String(withNivel?.username || withNivel?.nome || ''));
    localStorage.setItem('login', String(withNivel?.username || ''));
    localStorage.setItem('colaboradorId', String(withNivel?.matricula || ''));
  } catch {}
}

export function getActingUser() {
  try {
    const raw = localStorage.getItem('authUser');
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}
