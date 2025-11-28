import wx
import os
from datetime import datetime
from gui.panels.dashboard_panel import DashboardPanel
from gui.panels.alunos_panel import AlunosPanel
from gui.panels.colaboradores_panel import ColaboradoresPanel
from gui.panels.turmas_panel import TurmasPanel
from gui.panels.configuracao_panel import ConfiguracaoPanel
from gui.panels.financeiro_panel import FinanceiroPanel
from gui.panels.relatorios_panel import RelatoriosPanel
from gui.dialogs.mudanca_senha_dialog import MudancaSenhaDialog
from config.themes import apply_dark_theme
from gui.panels.ponto_panel import PontoPanel
# Removidos os imports pesados do topo; estes serão importados sob demanda:
# - RelatoriosPanel (pandas/matplotlib/seaborn)
# - ProcessosPanel (reportlab)
# - ReunioesPanel (reportlab)
# - RegulamentoPanel (reportlab)

def set_app_icon(window):
    """Define o ícone da aplicação para uma janela"""
    icon_path = os.path.join("assets", "images", "tyrfing_icon.ico")
    if os.path.exists(icon_path):
        try:
            icon = wx.Icon(icon_path, wx.BITMAP_TYPE_ICO)
            window.SetIcon(icon)
        except Exception as e:
            print(f"Erro ao carregar ícone: {e}")

class UnifiedWindow(wx.Frame):
    def __init__(self, colaborador_data=None):
        super().__init__(None, title="Tyrfing - Sistema de Gestão de Dados", size=(1400, 800))
        
        # Definir ícone da janela
        icon_path = os.path.join("assets", "images", "tyrfing_icon.ico")
        if os.path.exists(icon_path):
            icon = wx.Icon(icon_path, wx.BITMAP_TYPE_ICO)
            self.SetIcon(icon)
        
        # Dados do colaborador logado
        self.colaborador_data = colaborador_data or {}
        self.username = self.colaborador_data.get('nome', 'Usuário')
        self.cargo = self.colaborador_data.get('cargo', 'Colaborador')
        self.setor = self.colaborador_data.get('setor', 'Geral')
        self.nivel_acesso = self.get_nivel_acesso()
        
        self.current_panel = None
        
        # Aplicar tema escuro
        apply_dark_theme(self)
        
        self.init_ui()
        self.Center()
        self.Maximize()  # Adicionar esta linha para abrir maximizado
        self.Show()
    
    def get_nivel_acesso(self):
        """Determina o nível de acesso baseado no cargo"""
        cargo_lower = self.cargo.lower()
        if 'diretor' in cargo_lower or 'assistente de diretoria' in cargo_lower:
            return 'manager'
        elif 'líder' in cargo_lower or 'lider' in cargo_lower:
            return 'admin'
        else:
            return 'user'
    
    def init_ui(self):
        # Painel principal
        main_panel = wx.Panel(self)
        main_panel.SetBackgroundColour(wx.Colour(45, 45, 45))
        main_sizer = wx.BoxSizer(wx.HORIZONTAL)
        
        # Menu lateral
        self.create_sidebar(main_panel, main_sizer)
        
        # Área de conteúdo
        self.content_panel = wx.Panel(main_panel)
        self.content_panel.SetBackgroundColour(wx.Colour(60, 60, 60))
        self.content_sizer = wx.BoxSizer(wx.VERTICAL)
        self.content_panel.SetSizer(self.content_sizer)
        
        main_sizer.Add(self.content_panel, 1, wx.EXPAND | wx.ALL, 5)
        main_panel.SetSizer(main_sizer)
        
        # Barra de status
        self.CreateStatusBar()
        self.GetStatusBar().SetBackgroundColour(wx.Colour(35, 35, 35))
        self.GetStatusBar().SetForegroundColour(wx.Colour(255, 255, 255))
        self.SetStatusText(f"Bem-vindo ao Tyrfing - {self.get_greeting()}, {self.username}!")
        
        # Mostrar dashboard por padrão
        self.show_dashboard()
    
    def create_sidebar(self, parent, sizer):
        # Painel do menu lateral
        sidebar = wx.Panel(parent, size=(250, -1))
        sidebar.SetBackgroundColour(wx.Colour(35, 35, 35))
        
        sidebar_sizer = wx.BoxSizer(wx.VERTICAL)
        
        # Logo Tyrfing
        logo_path = os.path.join("assets", "images", "Tyrfing.png")
        if os.path.exists(logo_path):
            try:
                logo_image = wx.Image(logo_path, wx.BITMAP_TYPE_PNG)
                # Redimensionar mantendo proporção
                logo_size = 120
                img_width, img_height = logo_image.GetSize()
                if img_width > img_height:
                    new_width = logo_size
                    new_height = int((img_height * logo_size) / img_width)
                else:
                    new_height = logo_size
                    new_width = int((img_width * logo_size) / img_height)
                
                logo_image = logo_image.Scale(new_width, new_height, wx.IMAGE_QUALITY_HIGH)
                logo_bitmap = wx.StaticBitmap(sidebar, bitmap=wx.Bitmap(logo_image))
                sidebar_sizer.Add(logo_bitmap, 0, wx.ALL | wx.CENTER, 15)
            except Exception as e:
                # Fallback para texto se a imagem não carregar
                logo_text = wx.StaticText(sidebar, label="TYRFING")
                logo_text.SetFont(wx.Font(18, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_BOLD))
                logo_text.SetForegroundColour(wx.Colour(100, 149, 237))
                sidebar_sizer.Add(logo_text, 0, wx.ALL | wx.CENTER, 15)
        else:
            # Fallback para texto se a imagem não existir
            logo_text = wx.StaticText(sidebar, label="TYRFING")
            logo_text.SetFont(wx.Font(18, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_BOLD))
            logo_text.SetForegroundColour(wx.Colour(100, 149, 237))
            sidebar_sizer.Add(logo_text, 0, wx.ALL | wx.CENTER, 15)
        
        # Informações do usuário
        user_info_panel = wx.Panel(sidebar)
        user_info_panel.SetBackgroundColour(wx.Colour(45, 45, 45))
        user_info_sizer = wx.BoxSizer(wx.VERTICAL)
        
        # Saudação com horário
        greeting = self.get_greeting()
        greeting_text = wx.StaticText(user_info_panel, label=f"{greeting}!")
        greeting_text.SetFont(wx.Font(10, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_NORMAL))
        greeting_text.SetForegroundColour(wx.Colour(200, 200, 200))
        user_info_sizer.Add(greeting_text, 0, wx.ALL | wx.CENTER, 2)
        
        # Nome do usuário
        name_text = wx.StaticText(user_info_panel, label=self.username)
        name_text.SetFont(wx.Font(10, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_BOLD))
        name_text.SetForegroundColour(wx.Colour(255, 255, 255))
        user_info_sizer.Add(name_text, 0, wx.ALL | wx.CENTER, 2)
        
        # Cargo e setor
        role_text = wx.StaticText(user_info_panel, label=f"{self.cargo} - {self.setor}")
        role_text.SetFont(wx.Font(9, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_ITALIC, wx.FONTWEIGHT_NORMAL))
        role_text.SetForegroundColour(wx.Colour(180, 180, 180))
        user_info_sizer.Add(role_text, 0, wx.ALL | wx.CENTER, 2)
        
        user_info_panel.SetSizer(user_info_sizer)
        sidebar_sizer.Add(user_info_panel, 0, wx.EXPAND | wx.ALL, 10)
        
        # Separador
        line = wx.StaticLine(sidebar)
        line.SetBackgroundColour(wx.Colour(70, 70, 70))
        sidebar_sizer.Add(line, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 15)
        
        # Botões do menu baseados no nível de acesso
        menu_items = self.get_menu_items()
        
        for label, handler, enabled in menu_items:
            btn = wx.Button(sidebar, label=label, size=(220, 45))
            btn.SetBackgroundColour(wx.Colour(70, 70, 70))
            btn.SetForegroundColour(wx.Colour(255, 255, 255))
            btn.SetFont(wx.Font(10, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_NORMAL))
            
            if enabled:
                btn.Bind(wx.EVT_BUTTON, handler)
                # Efeito hover
                btn.Bind(wx.EVT_ENTER_WINDOW, lambda evt, b=btn: b.SetBackgroundColour(wx.Colour(100, 149, 237)))
                btn.Bind(wx.EVT_LEAVE_WINDOW, lambda evt, b=btn: b.SetBackgroundColour(wx.Colour(70, 70, 70)))
            else:
                btn.Enable(False)
                btn.SetBackgroundColour(wx.Colour(50, 50, 50))
                btn.SetForegroundColour(wx.Colour(120, 120, 120))
            
            sidebar_sizer.Add(btn, 0, wx.ALL | wx.EXPAND, 3)
        
        # Espaçador
        sidebar_sizer.AddStretchSpacer()
        
        # Botão de alterar senha
        senha_btn = wx.Button(sidebar, label="🔑 Alterar Senha", size=(220, 45))
        senha_btn.SetBackgroundColour(wx.Colour(108, 117, 125))
        senha_btn.SetForegroundColour(wx.Colour(255, 255, 255))
        senha_btn.SetFont(wx.Font(10, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_NORMAL))
        senha_btn.Bind(wx.EVT_BUTTON, self.on_alterar_senha)
        # Efeito hover
        senha_btn.Bind(wx.EVT_ENTER_WINDOW, lambda evt: senha_btn.SetBackgroundColour(wx.Colour(128, 137, 145)))
        senha_btn.Bind(wx.EVT_LEAVE_WINDOW, lambda evt: senha_btn.SetBackgroundColour(wx.Colour(108, 117, 125)))
        sidebar_sizer.Add(senha_btn, 0, wx.ALL | wx.EXPAND, 3)
        
        # Botão de logout
        exit_btn = wx.Button(sidebar, label="🚪 Logout", size=(220, 45))
        exit_btn.SetBackgroundColour(wx.Colour(220, 53, 69))
        exit_btn.SetForegroundColour(wx.Colour(255, 255, 255))
        exit_btn.SetFont(wx.Font(10, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_BOLD))
        exit_btn.Bind(wx.EVT_BUTTON, self.on_logout)
        sidebar_sizer.Add(exit_btn, 0, wx.ALL | wx.EXPAND, 10)
        
        sidebar.SetSizer(sidebar_sizer)
        sizer.Add(sidebar, 0, wx.EXPAND)
    
    def get_menu_items(self):
        """Retorna itens do menu baseados no nível de acesso"""
        base_items = [
            ("🏠 Dashboard", self.show_dashboard, True),
            ("👥 Alunos", self.show_alunos, True),
        ]
        
        # Colaboradores - apenas para managers e admins
        if self.nivel_acesso in ['manager', 'admin']:
            base_items.append(("👔 Colaboradores", self.show_colaboradores, True))
        else:
            base_items.append(("👔 Colaboradores", None, False))
        
        # Turmas - apenas para managers e admins
        if self.nivel_acesso in ['manager', 'admin']:
            base_items.append(("🎓 Turmas", self.show_turmas, True))
        else:
            base_items.append(("🎓 Turmas", None, False))
        
        # Ponto Eletrônico - todos os usuários podem acessar
        base_items.append(("🕐 Ponto Eletrônico", self.show_ponto, True))

        # Reuniões - todos os usuários podem acessar
        base_items.append(("📝 Reuniões", self.show_reunioes, True))

        # Regulamento Interno - todos os usuários podem acessar
        base_items.append(("📜 Documentos Oficiais", self.show_regulamento, True))
        
        # Processos - por cargo (diretor, líder/lider, assistente de diretoria)
        def _normalize(s):
            return (s or "").strip().lower().replace("í", "i").replace("é", "e").replace("á", "a").replace("ç", "c")
        cargo_norm = _normalize(self.cargo)
        processos_enabled = (
            "diretor" in cargo_norm or
            "lider" in cargo_norm or
            "assistente de diretoria" in cargo_norm
        )
        base_items.append(("📁 Processos", self.show_processos if processos_enabled else None, processos_enabled))
        
        # Relatórios - apenas para admins
        if self.nivel_acesso == 'admin':
            base_items.extend([
                ("📊 Relatórios", self.show_relatorios, True),
                ("💰 Financeiro", self.show_financeiro, True),
                ("⚙️ Configurações", self.show_configuracoes, True)
            ])
        else:
            base_items.extend([
                ("📊 Relatórios", None, False),
                ("💰 Financeiro", None, False),
                ("⚙️ Configurações", None, False)
            ])
        
        return base_items
    
    def get_greeting(self):
        """Retorna saudação baseada no horário atual"""
        hora = datetime.now().hour
        if 5 <= hora < 12:
            return "Bom dia"
        elif 12 <= hora < 18:
            return "Boa tarde"
        else:
            return "Boa noite"
    
    def clear_content(self):
        """Limpa o conteúdo atual de forma segura"""
        try:
            self.content_panel.Freeze()
        except Exception:
            pass

        if self.current_panel:
            # Parar timer se existir (ex.: PontoPanel)
            try:
                timer = getattr(self.current_panel, "timer", None)
                if timer and hasattr(timer, "Stop"):
                    timer.Stop()
            except Exception:
                pass

            # Destruir explicitamente o painel atual
            try:
                self.current_panel.Hide()
            except Exception:
                pass
            try:
                self.current_panel.Destroy()
            except Exception:
                pass

            self.current_panel = None

        # Limpar o sizer sem destruir novamente os filhos
        try:
            self.content_sizer.Clear(False)
        except Exception:
            # Se o sizer estiver inválido, recria
            self.content_sizer = wx.BoxSizer(wx.VERTICAL)
            self.content_panel.SetSizer(self.content_sizer)

        # Garantir que não restem filhos órfãos
        try:
            self.content_panel.DestroyChildren()
        except Exception:
            pass

        try:
            self.content_panel.Thaw()
        except Exception:
            pass

        self.content_panel.Layout()
        self.Layout()
        self.Refresh()

    def show_dashboard(self, event=None):
        """Mostra o painel do dashboard"""
        self.clear_content()
        
        # Verifica se o sizer ainda existe
        if not self.content_sizer:
            self.content_sizer = wx.BoxSizer(wx.VERTICAL)
            self.content_panel.SetSizer(self.content_sizer)
        
        self.current_panel = DashboardPanel(self.content_panel)
        apply_dark_theme(self.current_panel)
        self.content_sizer.Add(self.current_panel, 1, wx.EXPAND)
        self.content_panel.Layout()
        self.Layout()
        self.Refresh()
        self.SetStatusText("Dashboard - Visão Geral do Sistema", 0)

    def show_alunos(self, event=None):
        """Mostra o painel de alunos"""
        self.clear_content()
        
        # Verifica se o sizer ainda existe
        if not self.content_sizer:
            self.content_sizer = wx.BoxSizer(wx.VERTICAL)
            self.content_panel.SetSizer(self.content_sizer)
        
        self.current_panel = AlunosPanel(self.content_panel)
        apply_dark_theme(self.current_panel)
        self.content_sizer.Add(self.current_panel, 1, wx.EXPAND)
        self.content_panel.Layout()
        self.Layout()
        self.Refresh()
        self.SetStatusText("Módulo Alunos - Gestão de Estudantes", 0)

    def show_colaboradores(self, event=None):
        """Mostra o painel de colaboradores"""
        if self.nivel_acesso not in ['manager', 'admin']:
            wx.MessageBox("Acesso negado! Você não tem permissão para acessar este módulo.", 
                         "Acesso Restrito", wx.OK | wx.ICON_WARNING)
            return
        
        self.clear_content()
        
        # Verifica se o sizer ainda existe
        if not self.content_sizer:
            self.content_sizer = wx.BoxSizer(wx.VERTICAL)
            self.content_panel.SetSizer(self.content_sizer)
        
        self.current_panel = ColaboradoresPanel(self.content_panel)
        apply_dark_theme(self.current_panel)
        self.content_sizer.Add(self.current_panel, 1, wx.EXPAND)
        self.content_panel.Layout()
        self.Layout()
        self.Refresh()
        self.SetStatusText("Módulo Colaboradores - Gestão de Funcionários", 0)
    
    def show_turmas(self, event=None):
        """Mostra o painel de turmas"""
        if self.nivel_acesso not in ['manager', 'admin']:
            wx.MessageBox("Acesso negado! Você não tem permissão para acessar este módulo.", 
                         "Acesso Restrito", wx.OK | wx.ICON_WARNING)
            return
        
        self.clear_content()
        self.current_panel = TurmasPanel(self.content_panel)
        apply_dark_theme(self.current_panel)
        self.content_sizer.Add(self.current_panel, 1, wx.EXPAND)
        self.content_panel.Layout()
        self.SetStatusText("Módulo Turmas - Gestão de Classes e Estudantes", 0)

    def show_relatorios(self, event=None):
        """Mostra o painel de relatórios"""
        if self.nivel_acesso != 'admin':
            wx.MessageBox("Acesso negado! Apenas administradores podem acessar os relatórios.", 
                         "Acesso Restrito", wx.OK | wx.ICON_WARNING)
            return

        # Import sob demanda com mensagem clara quando faltar dependências
        try:
            from gui.panels.relatorios_panel import RelatoriosPanel
        except Exception as e:
            wx.MessageBox(
                "Módulo de Relatórios indisponível.\n"
                "Instale as dependências: pandas, matplotlib e seaborn.\n\n"
                f"Detalhe: {e}",
                "Dependências ausentes",
                wx.OK | wx.ICON_WARNING
            )
            return
        
        self.clear_content()
        if not self.content_sizer:
            self.content_sizer = wx.BoxSizer(wx.VERTICAL)
            self.content_panel.SetSizer(self.content_sizer)
        self.current_panel = RelatoriosPanel(self.content_panel)
        apply_dark_theme(self.current_panel)
        self.content_sizer.Add(self.current_panel, 1, wx.EXPAND)
        self.content_panel.Layout()
        self.Layout()
        self.Refresh()
        self.SetStatusText("Módulo Relatórios - Análises e Estatísticas", 0)

    def show_financeiro(self, event=None):
        """Mostra o painel financeiro"""
        try:
            self.clear_content()
            # Verificar se o usuário tem permissão
            if self.nivel_acesso != 'admin':
                wx.MessageBox(
                    "Acesso negado. Apenas administradores podem acessar o módulo financeiro.",
                    "Acesso Negado",
                    wx.OK | wx.ICON_WARNING
                )
                return
            if not self.content_sizer:
                self.content_sizer = wx.BoxSizer(wx.VERTICAL)
                self.content_panel.SetSizer(self.content_sizer)
            self.current_panel = FinanceiroPanel(self.content_panel, self.colaborador_data)
            from config.themes import apply_dark_theme
            apply_dark_theme(self.current_panel)
            self.content_sizer.Add(self.current_panel, 1, wx.EXPAND | wx.ALL, 5)
            self.content_panel.Layout()
            self.Layout()
            self.Refresh()
            self.SetStatusText("Módulo Financeiro - Folha e Contracheques", 0)
        except Exception as e:
            wx.MessageBox(f"Erro ao carregar painel financeiro: {str(e)}", "Erro", wx.OK | wx.ICON_ERROR)
    
    def show_ponto(self, event=None):
        """Mostra o painel de ponto eletrônico"""
        try:
            self.clear_content()

            if not self.content_sizer:
                self.content_sizer = wx.BoxSizer(wx.VERTICAL)
                self.content_panel.SetSizer(self.content_sizer)

            self.current_panel = PontoPanel(self.content_panel, self.colaborador_data)
            apply_dark_theme(self.current_panel)
            self.content_sizer.Add(self.current_panel, 1, wx.EXPAND | wx.ALL, 5)
            self.content_panel.Layout()
            self.Layout()
            self.Refresh()
            self.SetStatusText("Módulo Ponto Eletrônico - Registro de Frequência", 0)
        except Exception as e:
            wx.MessageBox(f"Erro ao carregar painel de ponto eletrônico: {str(e)}", "Erro", wx.OK | wx.ICON_ERROR)

    def show_processos(self, event=None):
        """Mostra o painel de processos"""
        try:
            from gui.panels.processos_panel import ProcessosPanel
        except Exception as e:
            wx.MessageBox(
                "Módulo de Processos indisponível.\n"
                "Instale a dependência: reportlab.\n\n"
                f"Detalhe: {e}",
                "Dependências ausentes",
                wx.OK | wx.ICON_WARNING
            )
            return

        self.clear_content()
        cargo = (self.cargo or "").strip().lower().replace("í", "i").replace("é", "e").replace("á", "a").replace("ç", "c")
        if not ("diretor" in cargo or "lider" in cargo or "assistente de diretoria" in cargo):
            wx.MessageBox(
                "Acesso negado. Apenas diretores, líderes e assistentes de diretoria podem acessar o módulo de processos.",
                "Acesso Negado",
                wx.OK | wx.ICON_WARNING
            )
            return

        if not self.content_sizer:
            self.content_sizer = wx.BoxSizer(wx.VERTICAL)
            self.content_panel.SetSizer(self.content_sizer)
        self.current_panel = ProcessosPanel(self.content_panel, self.colaborador_data)
        apply_dark_theme(self.current_panel)
        self.content_sizer.Add(self.current_panel, 1, wx.EXPAND | wx.ALL, 5)
        self.content_panel.Layout()
        self.Layout()
        self.Refresh()
        self.SetStatusText("Módulo Processos - Gestão Jurídico-administrativa", 0)

    def show_reunioes(self, event=None):
        """Mostra o painel de reuniões"""
        # Import sob demanda com mensagem clara quando faltar dependências
        try:
            from gui.panels.reunioes_panel import ReunioesPanel
        except Exception as e:
            wx.MessageBox(
                "Módulo de Reuniões indisponível.\n"
                "Instale a dependência: reportlab.\n\n"
                f"Detalhe: {e}",
                "Dependências ausentes",
                wx.OK | wx.ICON_WARNING
            )
            return

        self.clear_content()
        if not self.content_sizer:
            self.content_sizer = wx.BoxSizer(wx.VERTICAL)
            self.content_panel.SetSizer(self.content_sizer)

        self.current_panel = ReunioesPanel(self.content_panel, self.colaborador_data)
        apply_dark_theme(self.current_panel)
        self.content_sizer.Add(self.current_panel, 1, wx.EXPAND | wx.ALL, 5)
        self.content_panel.Layout()
        self.Layout()
        self.Refresh()
        self.SetStatusText("Módulo Reuniões - Gestão de Reuniões", 0)
    
    def show_configuracoes(self, event=None):
        """Mostra o painel de configurações"""
        if self.nivel_acesso != 'admin':
            wx.MessageBox("Acesso negado! Apenas administradores podem acessar as configurações.", 
                         "Acesso Restrito", wx.OK | wx.ICON_WARNING)
            return
        
        self.clear_content()
        self.current_panel = ConfiguracaoPanel(self.content_panel)
        apply_dark_theme(self.current_panel)
        self.content_sizer.Add(self.current_panel, 1, wx.EXPAND)
        self.content_panel.Layout()
        self.SetStatusText("Módulo Configurações - Configurações do Sistema", 0)

    def show_regulamento(self, event=None):
        """Mostra o painel de Regulamento Interno"""
        # Import sob demanda com mensagem clara quando faltar dependências
        try:
            from gui.panels.regulamento_panel import RegulamentoPanel
        except Exception as e:
            wx.MessageBox(
                "Módulo de Regulamento Interno indisponível.\n"
                "Instale a dependência: reportlab.\n\n"
                f"Detalhe: {e}",
                "Dependências ausentes",
                wx.OK | wx.ICON_WARNING
            )
            return

        self.clear_content()
        if not self.content_sizer:
            self.content_sizer = wx.BoxSizer(wx.VERTICAL)
            self.content_panel.SetSizer(self.content_sizer)

        self.current_panel = RegulamentoPanel(self.content_panel, self.colaborador_data)
        apply_dark_theme(self.current_panel)
        self.content_sizer.Add(self.current_panel, 1, wx.EXPAND | wx.ALL, 5)
        self.content_panel.Layout()
        self.Layout()
        self.Refresh()
        self.SetStatusText("Módulo Regulamento Interno - Emendas, Requisições e Memorandos", 0)
        
    def on_alterar_senha(self, event):
        """Abre a janela de alteração de senha"""
        colaborador_codigo = self.colaborador_data.get('codigo')
        if not colaborador_codigo:
            wx.MessageBox('Erro: Código do colaborador não encontrado!', 'Erro', wx.OK | wx.ICON_ERROR)
            return
            
        dialog = MudancaSenhaDialog(self, colaborador_codigo)
        result = dialog.ShowModal()
        dialog.Destroy()
        
        if result == wx.ID_OK:
            # Senha alterada com sucesso - pode adicionar ações adicionais aqui se necessário
            pass
    
    def on_exit(self, event=None):
        """Sair do sistema"""
        dlg = wx.MessageDialog(self, 
                              f"Olá {self.username},\n\nDeseja realmente sair do sistema Tyrfing?", 
                              "Confirmar Saída", 
                              wx.YES_NO | wx.ICON_QUESTION)
        dlg.SetBackgroundColour(wx.Colour(45, 45, 45))
        dlg.SetForegroundColour(wx.Colour(255, 255, 255))
        
        if dlg.ShowModal() == wx.ID_YES:
            self.Close()
        dlg.Destroy()
    
    def on_logout(self, event=None):
        """Fazer logout e retornar à tela de login"""
        dlg = wx.MessageDialog(self, 
                              f"Olá {self.username},\n\nDeseja realmente fazer logout do sistema Tyrfing?", 
                              "Confirmar Logout", 
                              wx.YES_NO | wx.ICON_QUESTION)
        dlg.SetBackgroundColour(wx.Colour(45, 45, 45))
        dlg.SetForegroundColour(wx.Colour(255, 255, 255))
        
        if dlg.ShowModal() == wx.ID_YES:
            # Fechar a janela atual
            self.Hide()
            
            # Importar e mostrar a tela de login
            from main import LoginDialog
            login_dialog = LoginDialog(None)
            
            if login_dialog.ShowModal() == wx.ID_OK:
                # Se o login for bem-sucedido, criar nova janela principal
                colaborador_data = login_dialog.get_colaborador_data()
                login_dialog.Destroy()
                
                # Fechar a janela atual e criar uma nova
                self.Destroy()
                
                from gui.unified_window import UnifiedWindow
                new_frame = UnifiedWindow(colaborador_data)
                new_frame.Show()
            else:
                # Se cancelar o login, fechar a aplicação
                login_dialog.Destroy()
                self.Destroy()
        
        dlg.Destroy()

    def OnClose(self, event):
        """Evento de fechamento da janela"""
        import os
        import sys
        
        # Fechar o CMD se estiver rodando
        try:
            # Força o fechamento do processo pai (CMD)
            os.system('taskkill /f /im cmd.exe')
        except:
            pass
            
        self.Destroy()
        
        # Força o encerramento completo da aplicação
        sys.exit(0)