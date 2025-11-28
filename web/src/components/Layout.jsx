import React from 'react'
import { Outlet, Link, useLocation } from 'react-router-dom'
import Header from './Header.jsx'

export default function Layout({ user, theme, setTheme, onLogout }) {
  const location = useLocation()
  return (
    <div className="layout">
      <aside className="sidebar">
        <div className="brand">
          <img src="/assets/images/tyrfing.png" alt="Tyrfing" />
        </div>
        <nav className="menu">
          <Link className={location.pathname === '/' ? 'active' : ''} to="/">🏠 Dashboard</Link>
          <Link className={location.pathname === '/alunos' ? 'active' : ''} to="/alunos">👥 Alunos</Link>
          <Link className={location.pathname.startsWith('/colaboradores') ? 'active' : ''} to="/colaboradores">👔 Colaboradores</Link>
          <Link className={location.pathname.startsWith('/turmas') ? 'active' : ''} to="/turmas">🎓 Turmas</Link>
          <Link className={location.pathname === '/ponto' ? 'active' : ''} to="/ponto">🕐 Ponto Eletrônico</Link>
          <Link className={location.pathname.startsWith('/reunioes') ? 'active' : ''} to="/reunioes">📝 Reuniões</Link>
          <Link className={location.pathname.startsWith('/documentos') ? 'active' : ''} to="/documentos">📜 Documentos Oficiais</Link>
          <Link className={location.pathname.startsWith('/processos') ? 'active' : ''} to="/processos">📁 Processos Internos</Link>
          {/* Relatórios: habilitado para superusuário e níveis 1–3 */}
          {(user && (user.role === 'superuser' || user.role === 'nivel1' || user.role === 'nivel2' || user.role === 'nivel3')) ? (
            <Link className={location.pathname === '/relatorios' ? 'active' : ''} to="/relatorios">📊 Relatórios</Link>
          ) : (
            <button disabled>📊 Relatórios</button>
          )}
          <Link className={location.pathname === '/configuracoes' ? 'active' : ''} to="/configuracoes">⚙️ Configurações</Link>
          <Link className={location.pathname === '/minha-senha' ? 'active' : ''} to="/minha-senha">🔒 Alterar Senha</Link>
        </nav>
        <div className="sidebar-footer">
          <button className="logout" onClick={onLogout}>🚪 Logout</button>
        </div>
      </aside>
      <main className="content">
        <Header user={user} theme={theme} setTheme={setTheme} />
        <div className="content-inner">
          <Outlet context={{ user }} />
        </div>
      </main>
    </div>
  )
}