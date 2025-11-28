import React, { useEffect, useState } from 'react'
import { Routes, Route, Navigate } from 'react-router-dom'
import Layout from './components/Layout'
import LoginPage from './pages/Login'
import DashboardPage from './pages/Dashboard'
import AlunosPage from './pages/Alunos'
import AlunoFormPage from './pages/AlunoForm'
import ConfiguracoesPage from './pages/Configuracoes'
import ConfigRHFormPage from './pages/ConfigRHForm'
import ColaboradoresListPage from './pages/ColaboradoresList'
import ColaboradorFormPage from './pages/ColaboradorForm'
import AlterarSenhaPage from './pages/AlterarSenha'
import TurmasListPage from './pages/TurmasList'
import TurmaFormPage from './pages/TurmaForm'
import ReunioesListPage from './pages/ReunioesList'
import ReuniaoFormPage from './pages/ReuniaoForm'
import ContratoAlunoFormPage from './pages/ContratoAlunoForm'
import PontoEletronicoPage from './pages/PontoEletronico';
import DocumentosPage from './pages/Documentos'  // NOVO
import ProcessosListPage from './pages/ProcessosList'
import ProcessoFormPage from './pages/ProcessoForm'
import RelatoriosPage from './pages/Relatorios' // NOVO

export default function App() {
    const [authed, setAuthed] = useState(() => {
      try { return !!localStorage.getItem('authUser') } catch { return false }
    })
    const [user, setUser] = useState(() => {
      try {
        const raw = localStorage.getItem('authUser')
        return raw ? JSON.parse(raw) : null
      } catch {
        return null
      }
    })
    const [theme, setTheme] = useState(() => {
      try { return localStorage.getItem('theme') || 'light' } catch { return 'light' }
    })

    useEffect(() => {
        document.body.classList.toggle('dark', theme === 'dark')
        try { localStorage.setItem('theme', theme) } catch {}
    }, [theme])

    return (
    <>
      {authed ? (
        <Routes>
          <Route
            element={
              <Layout
                user={user}
                theme={theme}
                setTheme={setTheme}
                onLogout={() => {
                  setAuthed(false)
                  setUser(null)
                  try { localStorage.removeItem('authUser') } catch {}
                }}
              />
            }
          >
            {/* Acesso geral */}
            <Route path="/" element={<DashboardPage />} />
            <Route path="/alunos" element={<AlunosPage />} />
            {/* Nivel 3 não edita alunos */}
            <Route path="/alunos/novo" element={user && user.role === 'nivel3' ? <Navigate to="/alunos" replace /> : <AlunoFormPage />} />
            <Route path="/alunos/:matricula" element={user && user.role === 'nivel3' ? <Navigate to="/alunos" replace /> : <AlunoFormPage />} />
            {/* Configurações: somente superuser e nivel1 */}
            <Route path="/configuracoes" element={user && (user.role === 'superuser' || user.role === 'nivel1') ? <ConfiguracoesPage /> : <Navigate to="/" replace />} />
            {/* Formulários RH (seguem mesma regra de configurações) */}
            <Route path="/configuracoes/rh/novo" element={user && (user.role === 'superuser' || user.role === 'nivel1') ? <ConfigRHFormPage mode="novo" /> : <Navigate to="/" replace />} />
            <Route path="/configuracoes/rh/:ano" element={user && (user.role === 'superuser' || user.role === 'nivel1') ? <ConfigRHFormPage mode="editar" /> : <Navigate to="/" replace />} />
            {/* Colaboradores */}
            <Route path="/colaboradores" element={<ColaboradoresListPage />} />
            <Route path="/colaboradores/novo" element={<ColaboradorFormPage isNew />} />
            <Route path="/colaboradores/:matricula" element={<ColaboradorFormPage />} />
            {/* Relatórios: permitido para superuser e níveis 1–3 */}
            <Route
              path="/relatorios"
              element={
                user && (
                  user.role === 'superuser' ||
                  user.role === 'nivel1' ||
                  user.role === 'nivel2' ||
                  user.role === 'nivel3'
                )
                  ? <RelatoriosPage />
                  : <Navigate to="/" replace />
              }
            />
            {/* Ponto Eletrônico */}
            <Route path="/ponto" element={<PontoEletronicoPage />} />
            {/* Reuniões */}
            <Route path="/reunioes" element={<ReunioesListPage />} />
            <Route path="/reunioes/novo" element={user && user.role === 'nivel3' ? <Navigate to="/reunioes" replace /> : <ReuniaoFormPage isNew />} />
            <Route path="/reunioes/:id" element={user && user.role === 'nivel3' ? <ReuniaoFormPage readOnly /> : <ReuniaoFormPage />} />

            {/* Turmas */}
            <Route path="/turmas" element={<TurmasListPage />} />
            <Route path="/turmas/novo" element={user && user.role === 'superuser' ? <TurmaFormPage isNew /> : <Navigate to="/turmas" replace />} />
            <Route path="/turmas/:id" element={<TurmaFormPage />} />

            {/* Documentos */}
            <Route path="/documentos" element={<DocumentosPage />} />
            {/* Processos */}
            <Route path="/processos" element={<ProcessosListPage />} />
            <Route path="/processos/novo" element={<ProcessoFormPage isNew />} />
            <Route path="/processos/:id" element={<ProcessoFormPage />} />
            {/* Contratos do Aluno */}
            <Route path="/alunos/:matricula/contratos/novo" element={<ContratoAlunoFormPage mode="novo" />} />
            <Route path="/alunos/:matricula/contratos/:contratoId" element={<ContratoAlunoFormPage mode="editar" />} />
            <Route path="/minha-senha" element={<AlterarSenhaPage />} />
          </Route>
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      ) : (
        <LoginPage
          onLoginSuccess={(u) => {
            setUser(u)
            setAuthed(true)
          }}
          theme={theme}
          setTheme={setTheme}
        />
      )}
    </>
  )
}