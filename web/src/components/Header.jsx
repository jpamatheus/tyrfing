import React, { useEffect, useState } from 'react'
import { getNivelUsuario, normalizeRole, isSuperUser } from '../api/authClient'
import { listColaboradores } from '../api/colaboradoresClient'

function getGreeting() {
  const hr = new Date().getHours()
  if (hr < 12) return 'Bom dia'
  if (hr < 18) return 'Boa tarde'
  return 'Boa noite'
}

export default function Header({ user, theme, setTheme }) {
  const [displayName, setDisplayName] = useState(user?.username || 'Usuário')
  const [genero, setGenero] = useState('')

  useEffect(() => {
    ;(async () => {
      try {
        const colabs = await listColaboradores()
        const byMat = (user?.matricula && (colabs || []).find(c => String(c.matricula) === String(user.matricula))) || null
        const byLogin = (!byMat && user?.username && (colabs || []).find(c => String(c.login || '').toLowerCase() === String(user.username).toLowerCase())) || null
        const me = byMat || byLogin
        const nome = me?.nome || user?.username || 'Usuário'
        const sexo = String(me?.sexo || '').toLowerCase()
        setDisplayName(nome)
        setGenero(sexo) // 'masculino' | 'feminino' | ''
      } catch {
        setDisplayName(user?.username || 'Usuário')
        setGenero('')
      }
    })()
  }, [user?.matricula, user?.username])

  const nivel = getNivelUsuario(user)
  const roleNorm = normalizeRole(user?.role || user?.nivelUsuario)
  const statusMsg = isSuperUser(user) ? 'Superusuário (nível 99)' : `Nível ${nivel} (${roleNorm})`

  const bemVindo = genero === 'feminino' ? 'Bem-vinda' : genero === 'masculino' ? 'Bem-vindo' : 'Bem-vindo(a)'

  return (
    <div className="header">
      <div className="left">
        <div className="status">{bemVindo} ao Tyrfing — {getGreeting()}, {displayName}!</div>
        {/* Perfil atual removido conforme solicitação */}
      </div>
      <div className="right">
        <button onClick={() => setTheme(theme === 'dark' ? 'light' : 'dark')}>
          {theme === 'dark' ? '🌙 Escuro' : '☀️ Claro'}
        </button>
      </div>
    </div>
  )
}