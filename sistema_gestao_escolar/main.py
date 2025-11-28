import wx
import sys
import os
from models.colaborador import Colaborador
from gui.unified_window import UnifiedWindow
# Remover o import do tema que está causando conflito
# from config.themes import apply_dark_theme

def set_app_icon(window):
    """Define o ícone da aplicação para uma janela"""
    icon_path = os.path.join("assets", "images", "tyrfing_icon.ico")
    if os.path.exists(icon_path):
        try:
            icon = wx.Icon(icon_path, wx.BITMAP_TYPE_ICO)
            window.SetIcon(icon)
        except Exception as e:
            print(f"Erro ao carregar ícone: {e}")

class LoginDialog(wx.Dialog):
    def __init__(self, parent):
        super().__init__(parent, title="Tyrfing - Login do Sistema", size=(420, 700))
        self.colaborador_logado = None
        
        # Definir cor de fundo da janela
        self.SetBackgroundColour(wx.Colour(28, 28, 28))
        
        # Definir ícone da janela
        icon_path = os.path.join("assets", "images", "tyrfing_icon.ico")
        if os.path.exists(icon_path):
            icon = wx.Icon(icon_path, wx.BITMAP_TYPE_ICO)
            self.SetIcon(icon)
        
        self.init_ui()
        self.Center()
        
        # Forçar atualização das cores
        self.SetBackgroundColour(wx.Colour(28, 28, 28))
        self.Refresh()
        self.Update()
    
    def init_ui(self):
        # Criar painel principal com fundo preto
        panel = wx.Panel(self, style=wx.BORDER_NONE)
        panel.SetBackgroundColour(wx.Colour(28, 28, 28))
        
        # Sizer principal
        main_sizer = wx.BoxSizer(wx.VERTICAL)
        
        # Logo/Título
        logo_path = os.path.join("assets", "images", "Tyrfing.png")
        if os.path.exists(logo_path):
            try:
                logo_image = wx.Image(logo_path, wx.BITMAP_TYPE_PNG)
                if logo_image.IsOk():
                    logo_image = logo_image.Scale(320, 320, wx.IMAGE_QUALITY_HIGH)
                    logo_bitmap = wx.StaticBitmap(panel, bitmap=wx.Bitmap(logo_image))
                    main_sizer.Add(logo_bitmap, 0, wx.ALL | wx.CENTER, 20)
                else:
                    # Fallback para texto se a imagem não carregou
                    title = wx.StaticText(panel, label="TYRFING")
                    title.SetFont(wx.Font(20, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_BOLD))
                    title.SetForegroundColour(wx.Colour(100, 149, 237))
                    main_sizer.Add(title, 0, wx.ALL | wx.CENTER, 20)
            except Exception as e:
                print(f"Erro ao carregar logo: {e}")
                title = wx.StaticText(panel, label="TYRFING")
                title.SetFont(wx.Font(20, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_BOLD))
                title.SetForegroundColour(wx.Colour(100, 149, 237))
                main_sizer.Add(title, 0, wx.ALL | wx.CENTER, 20)
        else:
            title = wx.StaticText(panel, label="TYRFING")
            title.SetFont(wx.Font(20, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_BOLD))
            title.SetForegroundColour(wx.Colour(100, 149, 237))
            main_sizer.Add(title, 0, wx.ALL | wx.CENTER, 20)
        
        # Subtítulo
        subtitle = wx.StaticText(panel, label="Sistema de Gestão de Dados")
        subtitle.SetFont(wx.Font(10, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_ITALIC, wx.FONTWEIGHT_NORMAL))
        subtitle.SetForegroundColour(wx.Colour(180, 180, 180))
        main_sizer.Add(subtitle, 0, wx.ALL | wx.CENTER, 5)
        
        # Campos de login
        form_sizer = wx.FlexGridSizer(2, 2, 15, 10)
        form_sizer.AddGrowableCol(1)
        
        # Login
        login_label = wx.StaticText(panel, label="Login:")
        login_label.SetFont(wx.Font(10, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_NORMAL))
        login_label.SetForegroundColour(wx.Colour(255, 255, 255))
        self.login_ctrl = wx.TextCtrl(panel, size=(200, 20), style=wx.TE_PROCESS_ENTER)
        self.login_ctrl.SetBackgroundColour(wx.Colour(40, 40, 40))
        self.login_ctrl.SetForegroundColour(wx.Colour(255, 255, 255))
        
        form_sizer.Add(login_label, 0, wx.ALIGN_CENTER_VERTICAL)
        form_sizer.Add(self.login_ctrl, 1, wx.EXPAND)
        
        # Senha
        senha_label = wx.StaticText(panel, label="Senha:")
        senha_label.SetFont(wx.Font(10, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_NORMAL))
        senha_label.SetForegroundColour(wx.Colour(255, 255, 255))
        
        # Container para senha e botão mostrar/ocultar
        senha_sizer = wx.BoxSizer(wx.HORIZONTAL)
        
        self.senha_ctrl = wx.TextCtrl(panel, size=(170, 20), style=wx.TE_PASSWORD | wx.TE_PROCESS_ENTER)
        self.senha_ctrl.SetBackgroundColour(wx.Colour(40, 40, 40))
        self.senha_ctrl.SetForegroundColour(wx.Colour(255, 255, 255))
        
        # Botão para mostrar/ocultar senha
        visivel_path = os.path.join('assets', 'images', 'Visivel.png')
        invisivel_path = os.path.join('assets', 'images', 'Invisivel.png')
        
        altura_campo = 20
        
        try:
            if os.path.exists(visivel_path) and os.path.exists(invisivel_path):
                visivel_img = wx.Image(visivel_path, wx.BITMAP_TYPE_PNG)
                invisivel_img = wx.Image(invisivel_path, wx.BITMAP_TYPE_PNG)
                
                if visivel_img.IsOk() and invisivel_img.IsOk():
                    visivel_img = visivel_img.Scale(altura_campo, altura_campo, wx.IMAGE_QUALITY_HIGH)
                    invisivel_img = invisivel_img.Scale(altura_campo, altura_campo, wx.IMAGE_QUALITY_HIGH)
                    
                    self.visivel_bitmap = wx.Bitmap(visivel_img)
                    self.invisivel_bitmap = wx.Bitmap(invisivel_img)
                else:
                    self.visivel_bitmap = wx.ArtProvider.GetBitmap(wx.ART_FIND, wx.ART_BUTTON, (altura_campo, altura_campo))
                    self.invisivel_bitmap = wx.ArtProvider.GetBitmap(wx.ART_FIND_AND_REPLACE, wx.ART_BUTTON, (altura_campo, altura_campo))
            else:
                self.visivel_bitmap = wx.ArtProvider.GetBitmap(wx.ART_FIND, wx.ART_BUTTON, (altura_campo, altura_campo))
                self.invisivel_bitmap = wx.ArtProvider.GetBitmap(wx.ART_FIND_AND_REPLACE, wx.ART_BUTTON, (altura_campo, altura_campo))
        except Exception as e:
            print(f"Erro ao carregar imagens: {e}")
            self.visivel_bitmap = wx.ArtProvider.GetBitmap(wx.ART_FIND, wx.ART_BUTTON, (altura_campo, altura_campo))
            self.invisivel_bitmap = wx.ArtProvider.GetBitmap(wx.ART_FIND_AND_REPLACE, wx.ART_BUTTON, (altura_campo, altura_campo))
        
        self.toggle_senha_btn = wx.BitmapButton(panel, bitmap=self.invisivel_bitmap, size=(altura_campo, altura_campo))
        self.toggle_senha_btn.SetBackgroundColour(wx.Colour(40, 40, 40))
        self.toggle_senha_btn.Bind(wx.EVT_BUTTON, self.on_toggle_senha)
        
        senha_sizer.Add(self.senha_ctrl, 1, wx.EXPAND)
        senha_sizer.Add(self.toggle_senha_btn, 0, wx.LEFT, 5)
        
        form_sizer.Add(senha_label, 0, wx.ALIGN_CENTER_VERTICAL)
        form_sizer.Add(senha_sizer, 1, wx.EXPAND)
        
        main_sizer.Add(form_sizer, 0, wx.ALL | wx.EXPAND, 25)
        
        # Botões
        btn_sizer = wx.BoxSizer(wx.HORIZONTAL)
        
        login_btn = wx.Button(panel, label="Entrar", size=(100, 35))
        login_btn.SetBackgroundColour(wx.Colour(70, 130, 180))
        login_btn.SetForegroundColour(wx.Colour(255, 255, 255))
        login_btn.SetFont(wx.Font(10, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_BOLD))
        login_btn.Bind(wx.EVT_BUTTON, self.on_login)
        
        cancel_btn = wx.Button(panel, label="Cancelar", size=(100, 35))
        cancel_btn.SetBackgroundColour(wx.Colour(139, 0, 0))
        cancel_btn.SetForegroundColour(wx.Colour(225, 225, 225))
        cancel_btn.SetFont(wx.Font(10, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_BOLD))
        cancel_btn.Bind(wx.EVT_BUTTON, self.on_cancel)
        
        btn_sizer.Add(login_btn, 0, wx.ALL, 8)
        btn_sizer.Add(cancel_btn, 0, wx.ALL, 8)
        
        main_sizer.Add(btn_sizer, 0, wx.ALL | wx.CENTER, 15)
        
        # Informações de versão e copyright
        version_sizer = wx.BoxSizer(wx.VERTICAL)
        
        version_label = wx.StaticText(panel, label="Tyrfing - Sistema de Gestão de Dados v1.0")
        version_label.SetFont(wx.Font(9, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_ITALIC, wx.FONTWEIGHT_NORMAL))
        version_label.SetForegroundColour(wx.Colour(180, 180, 180))
        version_sizer.Add(version_label, 0, wx.ALIGN_CENTER | wx.ALL, 2)
        
        copyright_label = wx.StaticText(panel, label="© 2013 Huargos Grupo. Todos os direitos reservados.")
        copyright_label.SetFont(wx.Font(8, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_NORMAL))
        copyright_label.SetForegroundColour(wx.Colour(150, 150, 150))
        version_sizer.Add(copyright_label, 0, wx.ALIGN_CENTER | wx.ALL, 2)
        
        main_sizer.Add(version_sizer, 0, wx.ALL | wx.CENTER, 10)
        
        panel.SetSizer(main_sizer)
        
        # Criar um sizer para a janela principal e adicionar o painel
        window_sizer = wx.BoxSizer(wx.VERTICAL)
        window_sizer.Add(panel, 1, wx.EXPAND)
        self.SetSizer(window_sizer)
        
        # Bind Enter key events
        self.login_ctrl.Bind(wx.EVT_TEXT_ENTER, self.on_login)
        self.senha_ctrl.Bind(wx.EVT_TEXT_ENTER, self.on_login)
        
        # Definir botão padrão
        login_btn.SetDefault()
        
        # Focar no campo de login
        self.login_ctrl.SetFocus()
        
        # Forçar aplicação das cores
        panel.SetBackgroundColour(wx.Colour(28, 28, 28))
        self.SetBackgroundColour(wx.Colour(28, 28, 28))
        panel.Refresh()
        self.Refresh()
    
    def get_colaborador_data(self):
        return self.colaborador_logado
    
    def on_toggle_senha(self, event):
        # Obter o valor atual e a posição do cursor
        valor_atual = self.senha_ctrl.GetValue()
        posicao_cursor = self.senha_ctrl.GetInsertionPoint()
        
        # Obter o sizer pai
        senha_sizer = self.senha_ctrl.GetParent().GetSizer().GetItem(3).GetSizer()  # form_sizer item 3 (senha_sizer)
        
        # Remover o controle atual do sizer
        senha_sizer.Detach(self.senha_ctrl)
        
        # Destruir o controle atual
        self.senha_ctrl.Destroy()
        
        # Criar novo controle com estilo oposto
        if hasattr(self, '_senha_visivel') and self._senha_visivel:
            # Estava visível, agora ocultar
            self.senha_ctrl = wx.TextCtrl(self.senha_ctrl.GetParent(), size=(170, 30), style=wx.TE_PASSWORD | wx.TE_PROCESS_ENTER)
            self.toggle_senha_btn.SetBitmap(self.invisivel_bitmap)
            self._senha_visivel = False
        else:
            # Estava oculta, agora mostrar
            self.senha_ctrl = wx.TextCtrl(self.senha_ctrl.GetParent(), size=(170, 30), style=wx.TE_PROCESS_ENTER)
            self.toggle_senha_btn.SetBitmap(self.visivel_bitmap)
            self._senha_visivel = True
        
        # Aplicar estilo escuro
        self.senha_ctrl.SetBackgroundColour(wx.Colour(40, 40, 40))
        self.senha_ctrl.SetForegroundColour(wx.Colour(255, 255, 255))
        
        # Bind do evento Enter
        self.senha_ctrl.Bind(wx.EVT_TEXT_ENTER, self.on_login)
        
        # Restaurar o valor e posição do cursor
        self.senha_ctrl.SetValue(valor_atual)
        self.senha_ctrl.SetInsertionPoint(posicao_cursor)
        
        # Adicionar o novo controle no sizer na posição correta (primeira posição)
        senha_sizer.Insert(0, self.senha_ctrl, 1, wx.EXPAND)
        
        # Atualizar o layout
        senha_sizer.Layout()
        self.Layout()
    
    def on_login(self, event):
        login = self.login_ctrl.GetValue().strip()
        senha = self.senha_ctrl.GetValue().strip()
        
        if not login or not senha:
            wx.MessageBox("Por favor, preencha login e senha!", "Erro", wx.OK | wx.ICON_ERROR)
            # Limpar senha em caso de erro
            self.senha_ctrl.SetValue("")
            return
        
        # Buscar colaborador por login
        colaboradores = Colaborador.carregar_todos()
        colaborador_encontrado = None
        
        for colab in colaboradores:
            if colab.get('login', '').lower() == login.lower():
                colaborador_encontrado = colab
                break
        
        if not colaborador_encontrado:
            wx.MessageBox("Login não encontrado!", "Erro de Autenticação", wx.OK | wx.ICON_ERROR)
            # Limpar senha em caso de erro
            self.senha_ctrl.SetValue("")
            return
        
        # Verificar senha
        senha_correta = colaborador_encontrado.get('senha', '123456')
        if senha != senha_correta:
            wx.MessageBox("Senha incorreta!", "Erro de Autenticação", wx.OK | wx.ICON_ERROR)
            # Limpar senha em caso de erro
            self.senha_ctrl.SetValue("")
            return
        
        # Login bem-sucedido
        self.colaborador_logado = colaborador_encontrado
        self.EndModal(wx.ID_OK)
    
    def on_cancel(self, event):
        self.EndModal(wx.ID_CANCEL)

class SistemaGestaoApp(wx.App):
    def OnInit(self):
        try:
            # Configurar caminhos para executável
            if getattr(sys, 'frozen', False):
                # Executável PyInstaller
                application_path = sys._MEIPASS
                base_path = os.path.dirname(sys.executable)
            else:
                # Desenvolvimento
                application_path = os.path.dirname(os.path.abspath(__file__))
                base_path = application_path
            
            # Definir caminhos globais
            os.environ['APP_PATH'] = application_path
            os.environ['BASE_PATH'] = base_path
            
            # Configurar ícone da aplicação
            icon_path = os.path.join(application_path, 'assets', 'images', 'tyrfing_icon.ico')
            if os.path.exists(icon_path):
                self.SetAppName("Sistema de Gestão Escolar")
            
            # Mostrar tela de login
            login_dialog = LoginDialog(None)
            # REMOVER esta linha que estava causando o problema:
            # apply_dark_theme(login_dialog)
            
            if login_dialog.ShowModal() == wx.ID_OK:
                colaborador_data = login_dialog.get_colaborador_data()
                login_dialog.Destroy()
                
                # Importar janela principal somente após login, evitando falhas de import
                from gui.unified_window import UnifiedWindow
                
                # Criar janela principal
                frame = UnifiedWindow(colaborador_data)
                frame.Show()
                return True
            else:
                login_dialog.Destroy()
                return False
                
        except Exception as e:
            wx.MessageBox(f"Erro ao inicializar aplicação: {str(e)}", 
                         "Erro", wx.OK | wx.ICON_ERROR)
            return False

def main():
    # Verificar se os diretórios necessários existem
    directories = ['data', 'assets/images', 'config']
    for directory in directories:
        if not os.path.exists(directory):
            try:
                os.makedirs(directory, exist_ok=True)
            except Exception as e:
                print(f"Erro ao criar diretório {directory}: {e}")
    
    # Inicializar aplicação
    app = SistemaGestaoApp()
    app.MainLoop()

if __name__ == '__main__':
    main()