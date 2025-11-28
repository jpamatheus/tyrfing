import React, { useState } from 'react'
import { useNavigate } from 'react-router-dom'

const SUPER_USER = 'administrador.tyrfing'
const SUPER_PASS = '#K@0$#!$3np@!1123581321'

import { listColaboradores } from '../api/colaboradoresClient'

export default function LoginPage({ onLoginSuccess, theme, setTheme }) {
  const [usuario, setUsuario] = useState('')
  const [senha, setSenha] = useState('')
  const [erro, setErro] = useState('')
  const [mostrarSenha, setMostrarSenha] = useState(false)
  const navigate = useNavigate()

  function cargoToRole(cargo) {
    const c = String(cargo || '').toLowerCase()
    if (c.includes('líder')) return 'nivel1'
    if (c.includes('diretor') || c.includes('assistente')) return 'nivel2'
    return 'nivel3'
  }

  async function handleSubmit(e) {
    e.preventDefault()
    if (usuario === SUPER_USER && senha === SUPER_PASS) {
      const u = { username: usuario, role: 'superuser', setor: 'Geral', nivelUsuario: 99 }
      try { localStorage.setItem('authUser', JSON.stringify(u)) } catch {}
      onLoginSuccess(u)
      navigate('/')
      return
    }
    try {
      const list = await listColaboradores()
      const uStr = String(usuario || '').trim().toLowerCase()
      const found = (list || []).find(x => String(x.login || '').toLowerCase() === uStr)
      if (!found) throw new Error('notfound')
      const expectedSenha = String(found.senha || '123456')
      if (expectedSenha !== String(senha)) throw new Error('badpass')
      const isAdmin =
        String(found.login || '').toLowerCase() === SUPER_USER ||
        String(found.matricula || '').toLowerCase() === SUPER_USER
      if (!isAdmin && String(found.status || 'Ativo').toLowerCase() !== 'ativo') throw new Error('inactive')
      const role = cargoToRole(found.cargo)
      const nivelUsuario = role === 'nivel1' ? 1 : role === 'nivel2' ? 2 : 3
      const u = {
        username: found.login,
        role,
        setor: found.setor || 'Geral',
        matricula: found.matricula,
        nivelUsuario
      }
      try { localStorage.setItem('authUser', JSON.stringify(u)) } catch {}
      onLoginSuccess(u)
      navigate('/')
    } catch {
      setErro('Usuário ou senha inválidos.')
    }
  }

  return (
    <div className="login-container">
      <div className="login-card">
        <img className="logo" src="/assets/images/tyrfing.png" alt="Tyrfing" />
        {/* Título removido e substituído pela imagem */}
        {/* <h1 className="title">Tyrfing - Sistema de Gestão</h1> */}
        <form onSubmit={handleSubmit}>
          <label>Usuário</label>
          <input value={usuario} onChange={e => setUsuario(e.target.value)} placeholder="Usuário" />
          <label>Senha</label>
          <div className="password-field">
            <input
              type={mostrarSenha ? 'text' : 'password'}
              value={senha}
              onChange={e => setSenha(e.target.value)}
              placeholder="Senha"
            />
            <button
              type="button"
              className="toggle-password"
              onClick={() => setMostrarSenha(v => !v)}
              aria-label={mostrarSenha ? 'Ocultar senha' : 'Mostrar senha'}
              title={mostrarSenha ? 'Ocultar senha' : 'Mostrar senha'}
            >
              <img
                src={mostrarSenha ? '/assets/images/Visivel.png' : '/assets/images/Invisivel.png'}
                alt={mostrarSenha ? 'Senha visível' : 'Senha oculta'}
              />
            </button>
          </div>
          {erro && <div className="error">{erro}</div>}
          <button type="submit">Entrar</button>
        </form>
        <div className="theme-toggle">
          <span>Tema: {theme === 'dark' ? 'Escuro' : 'Claro'}</span>
          <button onClick={() => setTheme(theme === 'dark' ? 'light' : 'dark')}>
            Alternar tema
          </button>
        </div>
      </div>
    </div>
  )
}