import wx
import json
import os
from models.colaborador import Colaborador

def set_app_icon(window):
    """Define o ícone da aplicação para uma janela"""
    icon_path = os.path.join("assets", "images", "tyrfing_icon.ico")
    if os.path.exists(icon_path):
        try:
            icon = wx.Icon(icon_path, wx.BITMAP_TYPE_ICO)
            window.SetIcon(icon)
        except Exception as e:
            print(f"Erro ao carregar ícone: {e}")

class MudancaSenhaDialog(wx.Dialog):
    def __init__(self, parent, colaborador_codigo):
        super().__init__(parent, title="Alterar Senha", size=(400, 300))
        self.colaborador_codigo = colaborador_codigo
        
        # Definir ícone da janela
        icon_path = os.path.join("assets", "images", "tyrfing_icon.ico")
        if os.path.exists(icon_path):
            icon = wx.Icon(icon_path, wx.BITMAP_TYPE_ICO)
            self.SetIcon(icon)
        
        # Aplicar tema escuro
        apply_dark_theme(self)
        
        self.init_ui()
        self.Center()
        
    def init_ui(self):
        """Inicializa a interface da janela"""
        panel = wx.Panel(self)
        main_sizer = wx.BoxSizer(wx.VERTICAL)
        
        # Título
        titulo = wx.StaticText(panel, label="Alterar Senha", style=wx.ALIGN_CENTER)
        titulo_font = titulo.GetFont()
        titulo_font.SetPointSize(14)
        titulo_font.SetWeight(wx.FONTWEIGHT_BOLD)
        titulo.SetFont(titulo_font)
        main_sizer.Add(titulo, 0, wx.ALL|wx.ALIGN_CENTER, 15)
        
        # Formulário
        form_sizer = wx.FlexGridSizer(3, 2, 10, 10)
        form_sizer.AddGrowableCol(1)
        
        # Senha atual
        form_sizer.Add(wx.StaticText(panel, label="Senha Atual:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.senha_atual_ctrl = wx.TextCtrl(panel, style=wx.TE_PASSWORD, size=(200, -1))
        form_sizer.Add(self.senha_atual_ctrl, 1, wx.EXPAND)
        
        # Nova senha
        form_sizer.Add(wx.StaticText(panel, label="Nova Senha:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.nova_senha_ctrl = wx.TextCtrl(panel, style=wx.TE_PASSWORD, size=(200, -1))
        form_sizer.Add(self.nova_senha_ctrl, 1, wx.EXPAND)
        
        # Confirmar nova senha
        form_sizer.Add(wx.StaticText(panel, label="Confirmar Senha:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.confirmar_senha_ctrl = wx.TextCtrl(panel, style=wx.TE_PASSWORD, size=(200, -1))
        form_sizer.Add(self.confirmar_senha_ctrl, 1, wx.EXPAND)
        
        main_sizer.Add(form_sizer, 0, wx.ALL|wx.EXPAND, 20)
        
        # Botões
        btn_sizer = wx.BoxSizer(wx.HORIZONTAL)
        
        btn_cancelar = wx.Button(panel, wx.ID_CANCEL, "Cancelar")
        btn_salvar = wx.Button(panel, wx.ID_OK, "Alterar Senha")
        btn_salvar.SetDefault()
        
        btn_sizer.Add(btn_cancelar, 0, wx.RIGHT, 10)
        btn_sizer.Add(btn_salvar, 0)
        
        main_sizer.Add(btn_sizer, 0, wx.ALL|wx.ALIGN_CENTER, 20)
        
        # Eventos
        btn_salvar.Bind(wx.EVT_BUTTON, self.on_alterar_senha)
        btn_cancelar.Bind(wx.EVT_BUTTON, self.on_cancelar)
        
        panel.SetSizer(main_sizer)
        
    def on_alterar_senha(self, event):
        """Processa a alteração de senha"""
        # Obter valores dos campos
        senha_atual = self.senha_atual_ctrl.GetValue().strip()
        nova_senha = self.nova_senha_ctrl.GetValue().strip()
        confirmar_senha = self.confirmar_senha_ctrl.GetValue().strip()
        
        # Validações
        if not senha_atual:
            wx.MessageBox('Digite a senha atual!', 'Erro', wx.OK | wx.ICON_WARNING)
            self.senha_atual_ctrl.SetFocus()
            return
            
        if not nova_senha:
            wx.MessageBox('Digite a nova senha!', 'Erro', wx.OK | wx.ICON_WARNING)
            self.nova_senha_ctrl.SetFocus()
            return
            
        if len(nova_senha) < 4:
            wx.MessageBox('A nova senha deve ter pelo menos 4 caracteres!', 'Erro', wx.OK | wx.ICON_WARNING)
            self.nova_senha_ctrl.SetFocus()
            return
            
        if nova_senha != confirmar_senha:
            wx.MessageBox('As senhas não coincidem!', 'Erro', wx.OK | wx.ICON_WARNING)
            self.confirmar_senha_ctrl.SetFocus()
            return
            
        # Verifica senha atual
        if not self.verificar_senha_atual(senha_atual):
            wx.MessageBox('Senha atual incorreta!', 'Erro', wx.OK | wx.ICON_ERROR)
            self.senha_atual_ctrl.SetFocus()
            return
            
        # Altera a senha
        if self.alterar_senha(nova_senha):
            wx.MessageBox('Senha alterada com sucesso!', 'Sucesso', wx.OK | wx.ICON_INFORMATION)
            self.EndModal(wx.ID_OK)
        else:
            wx.MessageBox('Erro ao alterar senha!', 'Erro', wx.OK | wx.ICON_ERROR)
            
    def on_cancelar(self, event):
        """Cancela a operação"""
        self.EndModal(wx.ID_CANCEL)
        
    def verificar_senha_atual(self, senha_atual):
        """Verifica se a senha atual está correta"""
        try:
            colaboradores = Colaborador.carregar_todos()
            print(f"Debug: Procurando colaborador com código: {self.colaborador_codigo}")
            print(f"Debug: Total de colaboradores carregados: {len(colaboradores)}")
            
            for colaborador in colaboradores:
                codigo_colaborador = colaborador.get('codigo')
                print(f"Debug: Verificando colaborador com código: {codigo_colaborador}")
                if codigo_colaborador == self.colaborador_codigo:
                    print(f"Debug: Colaborador encontrado! Código: {codigo_colaborador}")
                    senha_cadastrada = colaborador.get('senha', '123456')
                    return senha_atual == senha_cadastrada
            
            print(f"Debug: Colaborador com código {self.colaborador_codigo} NÃO foi encontrado!")
            return False
        except Exception as e:
            print(f"Erro ao verificar senha: {e}")
            return False
            
    def salvar_nova_senha(self, nova_senha):
        """Salva a nova senha do colaborador"""
        try:
            colaboradores = Colaborador.carregar_todos()
            colaborador_encontrado = False
            print(f"Debug: Tentando salvar senha para colaborador código: {self.colaborador_codigo}")
            
            for colaborador in colaboradores:
                codigo_colaborador = colaborador.get('codigo')
                if codigo_colaborador == self.colaborador_codigo:
                    print(f"Debug: Colaborador encontrado para salvar senha! Código: {codigo_colaborador}")
                    colaborador['senha'] = nova_senha
                    colaborador_encontrado = True
                    break
            
            if not colaborador_encontrado:
                print(f"Debug: Colaborador com código {self.colaborador_codigo} NÃO foi encontrado para salvar!")
                return False
            
            # Salvar de volta no arquivo
            Colaborador.salvar_todos(colaboradores)
            print("Debug: Senha salva com sucesso!")
            return True
            
        except Exception as e:
            print(f"Erro ao salvar nova senha: {e}")
            return False
    
    def alterar_senha(self, nova_senha):
        """Altera a senha do colaborador"""
        try:
            # Carrega todos os colaboradores
            colaboradores = Colaborador.carregar_todos()
            
            # Encontra e atualiza o colaborador
            for i, colaborador_data in enumerate(colaboradores):
                if colaborador_data.get('codigo') == self.colaborador_codigo:
                    colaboradores[i]['senha'] = nova_senha
                    break
            else:
                return False  # Colaborador não encontrado
                
            # Salva os dados atualizados
            arquivo_path = os.path.join('data', 'colaboradores.json')
            with open(arquivo_path, 'w', encoding='utf-8') as f:
                json.dump(colaboradores, f, ensure_ascii=False, indent=2)
                
            return True
            
        except Exception as e:
            print(f"Erro ao alterar senha: {e}")
            return False