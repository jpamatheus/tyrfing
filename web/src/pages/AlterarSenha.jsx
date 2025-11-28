import React, { useEffect, useState } from 'react'
import { useOutletContext } from 'react-router-dom'
import { listColaboradores, saveColaborador } from '../api/colaboradoresClient'
import { isSuperUser } from '../api/authClient'

export default function AlterarSenhaPage() {
    const { user } = useOutletContext() || {}
    const [senhaAtual, setSenhaAtual] = useState('')
    const [novaSenha, setNovaSenha] = useState('')
    const [confirmarSenha, setConfirmarSenha] = useState('')
    const [erro, setErro] = useState('')
    const [ok, setOk] = useState('')

    async function onSubmit(e) {
        e.preventDefault()
        setErro('')
        setOk('')

        if (!user?.username && !user?.matricula) {
            setErro('Sessão inválida. Faça login novamente.')
            return
        }

        if (isSuperUser(user)) {
            setErro('Usuário administrador possui senha fixa; alteração não disponível aqui.')
            return
        }

        if (!senhaAtual || !novaSenha || !confirmarSenha) {
            setErro('Preencha todos os campos.')
            return
        }
        if (novaSenha.length < 6) {
            setErro('A nova senha deve ter ao menos 6 caracteres.')
            return
        }
        if (novaSenha !== confirmarSenha) {
            setErro('A confirmação não corresponde à nova senha.')
            return
        }

        try {
            const lista = await listColaboradores()
            const uLogin = String(user?.username || '').toLowerCase()
            const uMat = String(user?.matricula || '')
            const atual = (Array.isArray(lista) ? lista : []).find(x =>
                String(x.login || '').toLowerCase() === uLogin ||
                String(x.matricula || '') === uMat
            )
            if (!atual) {
                setErro('Colaborador não encontrado.')
                return
            }

            // Fallback seguro: se não houver senha definida, considera '123456'
            const expectedSenha = String(atual.senha || '123456')
            if (expectedSenha !== String(senhaAtual)) {
                setErro('Senha atual incorreta.')
                return
            }

            const atualizado = { ...atual, senha: novaSenha }
            await saveColaborador(atualizado)
            setOk('Senha alterada com sucesso.')
            setSenhaAtual('')
            setNovaSenha('')
            setConfirmarSenha('')
        } catch (e) {
            setErro('Falha ao alterar a senha. Tente novamente.')
        }
    }

    return (
        <div className="page">
            <div className="list-header">
                <h2>Alterar Senha</h2>
            </div>
            <div className="card">
                <form onSubmit={onSubmit} className="form-grid-3">
                    <div className="field col-span-3">
                        <label>Usuário</label>
                        <input readOnly value={user?.username || ''} />
                    </div>
                    <div className="field">
                        <label>Senha Atual</label>
                        <input type="password" value={senhaAtual} onChange={e => setSenhaAtual(e.target.value)} placeholder="********" />
                    </div>
                    <div className="field">
                        <label>Nova Senha</label>
                        <input type="password" value={novaSenha} onChange={e => setNovaSenha(e.target.value)} placeholder="********" />
                    </div>
                    <div className="field">
                        <label>Confirmar Nova Senha</label>
                        <input type="password" value={confirmarSenha} onChange={e => setConfirmarSenha(e.target.value)} placeholder="********" />
                    </div>
                    {erro && <div className="col-span-3" style={{ color: 'var(--danger, #c00)' }}>{erro}</div>}
                    {ok && <div className="col-span-3" style={{ color: 'var(--success, #090)' }}>{ok}</div>}
                    <div className="col-span-3">
                        <button type="submit" className="small">Salvar nova senha</button>
                    </div>
                </form>
            </div>
        </div>
    )
}