import wx
import wx.grid
import wx.lib.masked as masked
import json
import os
from datetime import datetime
import requests
from models.colaborador import Colaborador

class ColaboradoresPanel(wx.Panel):
    def __init__(self, parent):
        super().__init__(parent)
        self.colaborador_atual = None
        self.modo_edicao = False
        self.init_ui()
        self.carregar_colaboradores()
        
    def init_ui(self):
        """Inicializa a interface do usuário"""
        main_sizer = wx.BoxSizer(wx.VERTICAL)
        
        # Painel de botões
        btn_panel = wx.Panel(self)
        btn_sizer = wx.BoxSizer(wx.HORIZONTAL)
        
        self.btn_novo = wx.Button(btn_panel, label="Novo")
        self.btn_editar = wx.Button(btn_panel, label="Editar")
        self.btn_excluir = wx.Button(btn_panel, label="Excluir")
        self.btn_salvar = wx.Button(btn_panel, label="Salvar")
        self.btn_cancelar = wx.Button(btn_panel, label="Cancelar")
        
        btn_sizer.Add(self.btn_novo, 0, wx.ALL, 5)
        btn_sizer.Add(self.btn_editar, 0, wx.ALL, 5)
        btn_sizer.Add(self.btn_excluir, 0, wx.ALL, 5)
        btn_sizer.Add(self.btn_salvar, 0, wx.ALL, 5)
        btn_sizer.Add(self.btn_cancelar, 0, wx.ALL, 5)
        
        btn_panel.SetSizer(btn_sizer)
        main_sizer.Add(btn_panel, 0, wx.ALL|wx.EXPAND, 5)
        
        # Notebook para abas
        self.notebook = wx.Notebook(self)
        
        # Aba de consulta
        self.consulta_panel = self.create_consulta_tab()
        self.notebook.AddPage(self.consulta_panel, "Consulta")
        
        # Aba de cadastro
        self.cadastro_panel = self.create_cadastro_tab()
        self.notebook.AddPage(self.cadastro_panel, "Cadastro")
        
        main_sizer.Add(self.notebook, 1, wx.ALL|wx.EXPAND, 5)
        
        # Bind dos eventos
        self.btn_novo.Bind(wx.EVT_BUTTON, self.on_novo)
        self.btn_editar.Bind(wx.EVT_BUTTON, self.on_editar)
        self.btn_excluir.Bind(wx.EVT_BUTTON, self.on_excluir)
        self.btn_salvar.Bind(wx.EVT_BUTTON, self.on_salvar)
        self.btn_cancelar.Bind(wx.EVT_BUTTON, self.on_cancelar)
        
        self.configurar_botoes_inicial()
        self.SetSizer(main_sizer)
        
    def create_consulta_tab(self):
        """Cria a aba de consulta"""
        panel = wx.Panel(self.notebook)
        sizer = wx.BoxSizer(wx.VERTICAL)
        
        # Campo de busca
        search_sizer = wx.BoxSizer(wx.HORIZONTAL)
        search_sizer.Add(wx.StaticText(panel, label="Buscar:"), 0, wx.ALIGN_CENTER_VERTICAL|wx.RIGHT, 5)
        self.search_ctrl = wx.TextCtrl(panel, size=(300, -1), style=wx.TE_PROCESS_ENTER)
        search_sizer.Add(self.search_ctrl, 1, wx.EXPAND|wx.RIGHT, 5)
        
        btn_buscar = wx.Button(panel, label="Buscar")
        search_sizer.Add(btn_buscar, 0)
        
        sizer.Add(search_sizer, 0, wx.ALL|wx.EXPAND, 10)
        
        # Grid de colaboradores
        self.grid = wx.grid.Grid(panel)
        self.grid.CreateGrid(0, 6)  # 6 colunas para colaboradores
        self.grid.SetColLabelValue(0, "Matrícula")  # Código será chamado de Matrícula
        self.grid.SetColLabelValue(1, "Nome")
        self.grid.SetColLabelValue(2, "CPF")
        self.grid.SetColLabelValue(3, "Setor")
        self.grid.SetColLabelValue(4, "Cargo")
        self.grid.SetColLabelValue(5, "Status")
        
        # Ajustar largura das colunas
        self.grid.SetColSize(0, 100)
        self.grid.SetColSize(1, 200)
        self.grid.SetColSize(2, 120)
        self.grid.SetColSize(3, 120)
        self.grid.SetColSize(4, 120)
        self.grid.SetColSize(5, 80)
        
        sizer.Add(self.grid, 1, wx.ALL|wx.EXPAND, 10)
        
        # Bind eventos
        btn_buscar.Bind(wx.EVT_BUTTON, self.on_buscar)
        self.search_ctrl.Bind(wx.EVT_TEXT_ENTER, self.on_buscar)
        self.search_ctrl.Bind(wx.EVT_TEXT, self.on_buscar)  # Busca em tempo real
        self.grid.Bind(wx.grid.EVT_GRID_SELECT_CELL, self.on_grid_select)
        
        panel.SetSizer(sizer)
        return panel
        
    def create_cadastro_tab(self):
        """Cria a aba de cadastro"""
        panel = wx.Panel(self.notebook)
        sizer = wx.BoxSizer(wx.VERTICAL)
        
        # Notebook interno para dados pessoais e funcionais
        self.cadastro_notebook = wx.Notebook(panel)
        
        # Aba Pessoal
        self.pessoal_panel = self.create_pessoal_tab(self.cadastro_notebook)
        self.cadastro_notebook.AddPage(self.pessoal_panel, "Pessoal")
        
        # Aba Funcional
        self.funcional_panel = self.create_funcional_tab(self.cadastro_notebook)
        self.cadastro_notebook.AddPage(self.funcional_panel, "Funcional")
        
        sizer.Add(self.cadastro_notebook, 1, wx.ALL|wx.EXPAND, 5)
        
        panel.SetSizer(sizer)
        return panel
        
    def create_pessoal_tab(self, parent):
        """Cria a aba de dados pessoais"""
        panel = wx.Panel(parent)
        sizer = wx.BoxSizer(wx.VERTICAL)
        
        # Título
        title = wx.StaticText(panel, label="Dados Pessoais")
        title_font = title.GetFont()
        title_font.SetPointSize(12)
        title_font.SetWeight(wx.FONTWEIGHT_BOLD)
        title.SetFont(title_font)
        sizer.Add(title, 0, wx.ALL|wx.CENTER, 10)
        
        # Grid de campos
        grid_sizer = wx.FlexGridSizer(10, 4, 10, 10)  # Aumentar para 10 linhas
        grid_sizer.AddGrowableCol(1)
        grid_sizer.AddGrowableCol(3)
        
        # Nome
        grid_sizer.Add(wx.StaticText(panel, label="Nome:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.nome_ctrl = wx.TextCtrl(panel, size=(200, -1))
        grid_sizer.Add(self.nome_ctrl, 1, wx.EXPAND)
        
        # CPF
        grid_sizer.Add(wx.StaticText(panel, label="CPF:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.cpf_ctrl = masked.TextCtrl(panel, mask="###.###.###-##", size=(120, -1))
        grid_sizer.Add(self.cpf_ctrl, 0)
        
        # RG
        grid_sizer.Add(wx.StaticText(panel, label="RG:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.rg_ctrl = wx.TextCtrl(panel, size=(120, -1))
        grid_sizer.Add(self.rg_ctrl, 0)
        
        # Órgão Expedidor
        grid_sizer.Add(wx.StaticText(panel, label="Órgão Expedidor:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.orgao_expedidor_ctrl = wx.TextCtrl(panel, size=(100, -1))
        grid_sizer.Add(self.orgao_expedidor_ctrl, 0)
        
        # Nascimento
        grid_sizer.Add(wx.StaticText(panel, label="Nascimento:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.nascimento_ctrl = masked.TextCtrl(panel, mask="##/##/####", size=(100, -1))
        grid_sizer.Add(self.nascimento_ctrl, 0)
        
        # Idade
        grid_sizer.Add(wx.StaticText(panel, label="Idade:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.idade_ctrl = wx.TextCtrl(panel, size=(60, -1), style=wx.TE_READONLY)
        self.idade_ctrl.SetBackgroundColour(wx.Colour(240, 240, 240))
        grid_sizer.Add(self.idade_ctrl, 0)
        
        # Sexo
        grid_sizer.Add(wx.StaticText(panel, label="Sexo:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.sexo_ctrl = wx.ComboBox(panel, choices=["Masculino", "Feminino"], style=wx.CB_READONLY, size=(120, -1))
        grid_sizer.Add(self.sexo_ctrl, 0)
        
        # Estado Civil
        grid_sizer.Add(wx.StaticText(panel, label="Estado Civil:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.estado_civil_ctrl = wx.ComboBox(panel, style=wx.CB_READONLY, size=(120, -1))
        # Inicializar com opções padrão (será atualizado quando o sexo for selecionado)
        opcoes_iniciais = ["solteiro(a)", "casado(a)", "divorciado(a)", "viúvo(a)", "união estável"]
        self.estado_civil_ctrl.AppendItems(opcoes_iniciais)
        grid_sizer.Add(self.estado_civil_ctrl, 0)
        
        # Nacionalidade
        grid_sizer.Add(wx.StaticText(panel, label="Nacionalidade:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.nacionalidade_ctrl = wx.TextCtrl(panel, size=(150, -1))
        grid_sizer.Add(self.nacionalidade_ctrl, 0)
        
        # Profissão
        grid_sizer.Add(wx.StaticText(panel, label="Profissão:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.profissao_ctrl = wx.TextCtrl(panel, size=(150, -1))
        grid_sizer.Add(self.profissao_ctrl, 0)
        
        # Telefone (nova linha)
        grid_sizer.Add(wx.StaticText(panel, label="Telefone:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.telefone_ctrl = masked.TextCtrl(panel, mask="(##) # ####-####", size=(140, -1))
        grid_sizer.Add(self.telefone_ctrl, 0)
        
        # Email
        grid_sizer.Add(wx.StaticText(panel, label="Email:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.email_ctrl = wx.TextCtrl(panel, size=(200, -1))
        grid_sizer.Add(self.email_ctrl, 1, wx.EXPAND)
        
        # CEP
        grid_sizer.Add(wx.StaticText(panel, label="CEP:"), 0, wx.ALIGN_CENTER_VERTICAL)
        cep_sizer = wx.BoxSizer(wx.HORIZONTAL)
        self.cep_ctrl = masked.TextCtrl(panel, mask="#####-###", size=(80, -1))
        btn_buscar_cep = wx.Button(panel, label="Buscar", size=(60, -1))
        cep_sizer.Add(self.cep_ctrl, 0, wx.RIGHT, 5)
        cep_sizer.Add(btn_buscar_cep, 0)
        grid_sizer.Add(cep_sizer, 0)
        
        # Endereço
        grid_sizer.Add(wx.StaticText(panel, label="Endereço:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.endereco_ctrl = wx.TextCtrl(panel, size=(200, -1))
        grid_sizer.Add(self.endereco_ctrl, 1, wx.EXPAND)
        
        # Número
        grid_sizer.Add(wx.StaticText(panel, label="Número:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.numero_ctrl = wx.TextCtrl(panel, size=(80, -1))
        grid_sizer.Add(self.numero_ctrl, 0)
        
        # Complemento
        grid_sizer.Add(wx.StaticText(panel, label="Complemento:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.complemento_ctrl = wx.TextCtrl(panel, size=(200, -1))
        grid_sizer.Add(self.complemento_ctrl, 1, wx.EXPAND)
        
        # Bairro
        grid_sizer.Add(wx.StaticText(panel, label="Bairro:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.bairro_ctrl = wx.TextCtrl(panel, size=(150, -1))
        grid_sizer.Add(self.bairro_ctrl, 0)
        
        # Cidade
        grid_sizer.Add(wx.StaticText(panel, label="Cidade:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.cidade_ctrl = wx.TextCtrl(panel, size=(150, -1))
        grid_sizer.Add(self.cidade_ctrl, 0)
        
        # Estado
        grid_sizer.Add(wx.StaticText(panel, label="Estado:"), 0, wx.ALIGN_CENTER_VERTICAL)
        from config.settings import ESTADOS_BRASILEIROS
        self.estado_ctrl = wx.ComboBox(panel, choices=ESTADOS_BRASILEIROS, style=wx.CB_READONLY, size=(120, -1))
        grid_sizer.Add(self.estado_ctrl, 0)
        btn_sizer = wx.BoxSizer(wx.HORIZONTAL)
        btn_pasta = wx.Button(panel, label="Abrir Pasta")
        btn_pasta.Bind(wx.EVT_BUTTON, self.on_abrir_pasta_colaborador)
        btn_sizer.Add(btn_pasta, 0, wx.ALL, 5)
        sizer.Add(grid_sizer, 1, wx.ALL|wx.EXPAND, 10)
        
        sizer.Add(btn_sizer, 0, wx.ALL|wx.ALIGN_CENTER, 10)
        
        # Bind eventos
        self.nome_ctrl.Bind(wx.EVT_KILL_FOCUS, self.on_nome_kill_focus)
        self.nascimento_ctrl.Bind(wx.EVT_KILL_FOCUS, self.on_nascimento_kill_focus)
        self.sexo_ctrl.Bind(wx.EVT_COMBOBOX, self.on_sexo_changed)
        btn_buscar_cep.Bind(wx.EVT_BUTTON, self.on_buscar_cep)
        
        panel.SetSizer(sizer)
        return panel
        
    def create_funcional_tab(self, parent):
        """Cria a aba de dados funcionais"""
        panel = wx.Panel(parent)
        main_sizer = wx.BoxSizer(wx.VERTICAL)
        
        # Seção superior com imagem do setor (altura reduzida)
        setor_section = wx.StaticBoxSizer(wx.VERTICAL, panel, "Setor")
        
        # Setor com imagem em posição fixa (altura reduzida)
        setor_sizer = wx.BoxSizer(wx.HORIZONTAL)
        from config.settings import SETORES
        self.setor_ctrl = wx.ComboBox(panel, choices=SETORES, style=wx.CB_READONLY, size=(50, -1))
        setor_sizer.Add(self.setor_ctrl, 1, wx.EXPAND|wx.RIGHT, 20)
        
        # Imagem do setor com altura reduzida
        self.setor_image = wx.StaticBitmap(panel, size=(150, 150))  # Reduzido de 150x150 para 100x100
        setor_sizer.Add(self.setor_image, 0, wx.ALIGN_CENTER_VERTICAL)
        
        setor_section.Add(setor_sizer, 0, wx.ALL|wx.EXPAND, 5)  # Reduzido padding de 10 para 5
        main_sizer.Add(setor_section, 0, wx.ALL|wx.EXPAND, 5)  # Reduzido padding de 10 para 5
        
        # Criar ScrolledWindow para os campos
        scroll_panel = wx.ScrolledWindow(panel, style=wx.VSCROLL)
        scroll_panel.SetScrollRate(0, 20)
        scroll_sizer = wx.BoxSizer(wx.VERTICAL)
        
        # Grid para organizar os demais campos - expandido para 17 linhas x 2 colunas
        grid_sizer = wx.FlexGridSizer(17, 2, 10, 10)  # 17 linhas, 2 colunas para incluir todos os campos
        grid_sizer.AddGrowableCol(1)
        
        # Matrícula (código) - CORRIGIDO: usar scroll_panel como parent
        grid_sizer.Add(wx.StaticText(scroll_panel, label="Código:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.codigo_ctrl = wx.TextCtrl(scroll_panel, size=(150, -1), style=wx.TE_READONLY)
        self.codigo_ctrl.SetBackgroundColour(wx.Colour(240, 240, 240))
        grid_sizer.Add(self.codigo_ctrl, 0, wx.EXPAND)
        
        # Login - CORRIGIDO: usar scroll_panel como parent
        grid_sizer.Add(wx.StaticText(scroll_panel, label="Login:"), 0, wx.ALIGN_CENTER_VERTICAL)
        login_sizer = wx.BoxSizer(wx.HORIZONTAL)
        self.login_ctrl = wx.TextCtrl(scroll_panel, size=(200, -1), style=wx.TE_READONLY)
        btn_gerar_login = wx.Button(scroll_panel, label="Gerar", size=(60, -1))
        login_sizer.Add(self.login_ctrl, 1, wx.EXPAND|wx.RIGHT, 5)
        login_sizer.Add(btn_gerar_login, 0)
        grid_sizer.Add(login_sizer, 0, wx.EXPAND)
        
        # Senha (abaixo do login) - CORRIGIDO: usar scroll_panel como parent
        grid_sizer.Add(wx.StaticText(scroll_panel, label="Senha:"), 0, wx.ALIGN_CENTER_VERTICAL)
        senha_sizer = wx.BoxSizer(wx.HORIZONTAL)
        self.senha_ctrl = wx.TextCtrl(scroll_panel, size=(200, -1), style=wx.TE_PASSWORD | wx.TE_READONLY)
        btn_resetar_senha = wx.Button(scroll_panel, label="Resetar", size=(60, -1))
        senha_sizer.Add(self.senha_ctrl, 1, wx.EXPAND|wx.RIGHT, 5)
        senha_sizer.Add(btn_resetar_senha, 0)
        grid_sizer.Add(senha_sizer, 0, wx.EXPAND)
        
        # Cargo - CORRIGIDO: usar scroll_panel como parent
        grid_sizer.Add(wx.StaticText(scroll_panel, label="Cargo:"), 0, wx.ALIGN_CENTER_VERTICAL)
        from config.settings import CARGOS
        self.cargo_ctrl = wx.ComboBox(scroll_panel, choices=CARGOS, style=wx.CB_READONLY, size=(200, -1))
        # Ao lado de Cargo, adicionar Função com preenchimento manual em caixa alta
        cargo_funcao_sizer = wx.BoxSizer(wx.HORIZONTAL)
        cargo_funcao_sizer.Add(self.cargo_ctrl, 0, wx.RIGHT, 10)
        cargo_funcao_sizer.Add(wx.StaticText(scroll_panel, label="Função:"), 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 5)
        self.funcao_ctrl = wx.TextCtrl(scroll_panel, size=(200, -1))
        # Bind para manter caixa alta enquanto digita
        self.funcao_ctrl.Bind(wx.EVT_TEXT, self.on_funcao_text)
        cargo_funcao_sizer.Add(self.funcao_ctrl, 1, wx.EXPAND)
        grid_sizer.Add(cargo_funcao_sizer, 0, wx.EXPAND)
        
        # Status - CORRIGIDO: usar scroll_panel como parent
        grid_sizer.Add(wx.StaticText(scroll_panel, label="Status:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.status_ctrl = wx.ComboBox(scroll_panel, choices=["Ativo", "Inativo"], style=wx.CB_READONLY, size=(150, -1))
        # Definir status padrão como Ativo
        self.status_ctrl.SetSelection(0)  # Ativo
        grid_sizer.Add(self.status_ctrl, 0)
        
        # Data de Admissão + Data de Rescisão (lado a lado)
        grid_sizer.Add(wx.StaticText(scroll_panel, label="Data Admissão:"), 0, wx.ALIGN_CENTER_VERTICAL)
        admissao_rescisao_sizer = wx.BoxSizer(wx.HORIZONTAL)
        self.data_admissao_ctrl = masked.TextCtrl(scroll_panel, mask="##/##/####", size=(120, -1))
        admissao_rescisao_sizer.Add(self.data_admissao_ctrl, 0, wx.RIGHT, 10)
        admissao_rescisao_sizer.Add(wx.StaticText(scroll_panel, label="Data Rescisão:"), 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 5)
        self.data_rescisao_ctrl = masked.TextCtrl(scroll_panel, mask="##/##/####", size=(120, -1))
        admissao_rescisao_sizer.Add(self.data_rescisao_ctrl, 0)
        grid_sizer.Add(admissao_rescisao_sizer, 0, wx.EXPAND)
        
        # Tempo de Empresa - CORRIGIDO: usar scroll_panel como parent
        grid_sizer.Add(wx.StaticText(scroll_panel, label="Tempo Empresa:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.tempo_empresa_ctrl = wx.TextCtrl(scroll_panel, size=(200, -1), style=wx.TE_READONLY)
        self.tempo_empresa_ctrl.SetBackgroundColour(wx.Colour(240, 240, 240))
        grid_sizer.Add(self.tempo_empresa_ctrl, 0, wx.EXPAND)
        
        # Salário - CORRIGIDO: usar scroll_panel como parent
        grid_sizer.Add(wx.StaticText(scroll_panel, label="Salário:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.salario_ctrl = wx.TextCtrl(scroll_panel, size=(150, -1))
        grid_sizer.Add(self.salario_ctrl, 0)
        
        # NIT - CORRIGIDO: usar scroll_panel como parent
        grid_sizer.Add(wx.StaticText(scroll_panel, label="NIT:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.nit_ctrl = wx.TextCtrl(scroll_panel, size=(150, -1))
        grid_sizer.Add(self.nit_ctrl, 0)
        
        # Nível de Acesso (readonly) - CORRIGIDO: usar scroll_panel como parent
        grid_sizer.Add(wx.StaticText(scroll_panel, label="Nível Acesso:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.nivel_acesso_ctrl = wx.TextCtrl(scroll_panel, size=(150, -1), style=wx.TE_READONLY)
        self.nivel_acesso_ctrl.SetBackgroundColour(wx.Colour(240, 240, 240))
        grid_sizer.Add(self.nivel_acesso_ctrl, 0)
        
        # NOVOS CAMPOS ADICIONADOS - CORRIGIDO: usar scroll_panel como parent
        
        # Dependentes
        grid_sizer.Add(wx.StaticText(scroll_panel, label="Dependentes:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.dependentes_ctrl = wx.SpinCtrl(scroll_panel, min=0, max=20, initial=0, size=(100, -1))
        grid_sizer.Add(self.dependentes_ctrl, 0)
        
        # Salário Família
        grid_sizer.Add(wx.StaticText(scroll_panel, label="Salário Família:"), 0, wx.ALIGN_CENTER_VERTICAL)
        salario_familia_sizer = wx.BoxSizer(wx.HORIZONTAL)
        self.salario_familia_ctrl = wx.ComboBox(scroll_panel, choices=["Não", "Sim"], style=wx.CB_READONLY, size=(80, -1))
        self.salario_familia_ctrl.SetSelection(0)  # Padrão: Não
        self.salario_familia_valor_ctrl = wx.TextCtrl(scroll_panel, size=(100, -1), style=wx.TE_READONLY)
        self.salario_familia_valor_ctrl.SetBackgroundColour(wx.Colour(240, 240, 240))
        salario_familia_sizer.Add(self.salario_familia_ctrl, 0, wx.RIGHT, 5)
        salario_familia_sizer.Add(wx.StaticText(scroll_panel, label="Valor:"), 0, wx.ALIGN_CENTER_VERTICAL|wx.RIGHT, 5)
        salario_familia_sizer.Add(self.salario_familia_valor_ctrl, 0)
        grid_sizer.Add(salario_familia_sizer, 0, wx.EXPAND)
        
        # VT (Vale Transporte) - CORRIGIDO: usar scroll_panel como parent
        grid_sizer.Add(wx.StaticText(scroll_panel, label="VT (Passagens):"), 0, wx.ALIGN_CENTER_VERTICAL)
        vt_sizer = wx.BoxSizer(wx.HORIZONTAL)
        self.vt_ctrl = wx.SpinCtrl(scroll_panel, min=0, max=100, initial=0, size=(80, -1))
        self.vt_valor_ctrl = wx.TextCtrl(scroll_panel, size=(100, -1), style=wx.TE_READONLY)
        self.vt_valor_ctrl.SetBackgroundColour(wx.Colour(240, 240, 240))
        vt_sizer.Add(self.vt_ctrl, 0, wx.RIGHT, 5)
        vt_sizer.Add(wx.StaticText(scroll_panel, label="Valor:"), 0, wx.ALIGN_CENTER_VERTICAL|wx.RIGHT, 5)
        vt_sizer.Add(self.vt_valor_ctrl, 0)
        grid_sizer.Add(vt_sizer, 0, wx.EXPAND)
        
        # VA (Vale Alimentação) - CORRIGIDO: usar scroll_panel como parent
        grid_sizer.Add(wx.StaticText(scroll_panel, label="Vale Alimentação:"), 0, wx.ALIGN_CENTER_VERTICAL)
        va_sizer = wx.BoxSizer(wx.HORIZONTAL)
        self.va_ctrl = wx.ComboBox(scroll_panel, choices=["Não", "Sim"], style=wx.CB_READONLY, size=(80, -1))
        self.va_ctrl.SetSelection(0)  # Padrão: Não
        self.va_valor_ctrl = wx.TextCtrl(scroll_panel, size=(100, -1), style=wx.TE_READONLY)
        self.va_valor_ctrl.SetBackgroundColour(wx.Colour(240, 240, 240))
        va_sizer.Add(self.va_ctrl, 0, wx.RIGHT, 5)
        va_sizer.Add(wx.StaticText(scroll_panel, label="Valor:"), 0, wx.ALIGN_CENTER_VERTICAL|wx.RIGHT, 5)
        va_sizer.Add(self.va_valor_ctrl, 0)
        grid_sizer.Add(va_sizer, 0, wx.EXPAND)
        
        # Adicional de Insalubridade - CORRIGIDO: usar scroll_panel como parent
        grid_sizer.Add(wx.StaticText(scroll_panel, label="Adic. Insalubridade:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.insalubridade_ctrl = wx.ComboBox(scroll_panel, choices=["Nenhum", "Mínimo", "Médio", "Máximo"], style=wx.CB_READONLY, size=(150, -1))
        self.insalubridade_ctrl.SetSelection(0)  # Padrão: Nenhum
        grid_sizer.Add(self.insalubridade_ctrl, 0)
        
        # Adicional de Periculosidade - CORRIGIDO: usar scroll_panel como parent
        grid_sizer.Add(wx.StaticText(scroll_panel, label="Adic. Periculosidade:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.periculosidade_ctrl = wx.ComboBox(scroll_panel, choices=["Não", "Sim"], style=wx.CB_READONLY, size=(80, -1))
        self.periculosidade_ctrl.SetSelection(0)  # Padrão: Não
        grid_sizer.Add(self.periculosidade_ctrl, 0)
        
        # Pensão Alimentícia - CORRIGIDO: usar scroll_panel como parent
        grid_sizer.Add(wx.StaticText(scroll_panel, label="Pensão Alimentícia:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.pensao_ctrl = wx.TextCtrl(scroll_panel, size=(150, -1))
        self.pensao_ctrl.Bind(wx.EVT_KILL_FOCUS, self.on_pensao_kill_focus)
        grid_sizer.Add(self.pensao_ctrl, 0)
        
        # Adicionar o grid_sizer ao scroll_sizer e configurar o scroll_panel
        scroll_sizer.Add(grid_sizer, 1, wx.ALL|wx.EXPAND, 10)
        scroll_panel.SetSizer(scroll_sizer)
        main_sizer.Add(scroll_panel, 1, wx.EXPAND)
        
        # Bind eventos (sem duplicação)
        self.data_admissao_ctrl.Bind(wx.EVT_KILL_FOCUS, self.on_data_admissao_kill_focus)
        self.data_rescisao_ctrl.Bind(wx.EVT_KILL_FOCUS, self.on_data_admissao_kill_focus)
        self.salario_ctrl.Bind(wx.EVT_KILL_FOCUS, self.on_salario_kill_focus)
        btn_gerar_login.Bind(wx.EVT_BUTTON, self.on_gerar_login)
        btn_resetar_senha.Bind(wx.EVT_BUTTON, self.on_resetar_senha)
        self.setor_ctrl.Bind(wx.EVT_COMBOBOX, self.on_setor_changed)
        self.cargo_ctrl.Bind(wx.EVT_COMBOBOX, self.on_cargo_changed)
        
        # Novos eventos para cálculos automáticos
        self.dependentes_ctrl.Bind(wx.EVT_SPINCTRL, self.on_dependentes_changed)
        self.salario_familia_ctrl.Bind(wx.EVT_COMBOBOX, self.on_salario_familia_changed)
        self.vt_ctrl.Bind(wx.EVT_SPINCTRL, self.on_vt_changed)
        self.va_ctrl.Bind(wx.EVT_COMBOBOX, self.on_va_changed)
        self.insalubridade_ctrl.Bind(wx.EVT_COMBOBOX, self.on_insalubridade_changed)
        self.periculosidade_ctrl.Bind(wx.EVT_COMBOBOX, self.on_periculosidade_changed)
        
        panel.SetSizer(main_sizer)
        return panel

    def on_resetar_senha(self, event):
        """Reseta a senha para 123456"""
        self.senha_ctrl.SetValue("123456")
        wx.MessageBox("Senha resetada para: 123456", "Senha Resetada", wx.OK | wx.ICON_INFORMATION)
    
    def on_setor_changed(self, event):
        """Atualiza a imagem do setor quando selecionado"""
        setor = self.setor_ctrl.GetValue()
        if setor:
            self.carregar_imagem_setor(setor)
    
    def on_cargo_changed(self, event):
        """Evento quando o cargo é alterado"""
        # Calcular salário baseado no cargo
        self.calcular_salario_por_cargo()
        
        # Recalcular outros valores que dependem do salário
        self.calcular_salario_familia()
        self.calcular_vt()
        
        # Atualizar nível de acesso
        cargo = self.cargo_ctrl.GetValue()
        niveis = {
            'Líder': 'admin',
            'Diretor': 'manager', 
            'Assistente de Diretoria': 'manager',
            'Colaborador': 'user'
        }
        nivel = niveis.get(cargo, 'user')
        self.nivel_acesso_ctrl.SetValue(nivel)
        
        event.Skip()

    def on_funcao_text(self, event):
        # Mantém o texto sempre em caixa alta sem loop de eventos e preserva posição do cursor
        texto = self.funcao_ctrl.GetValue()
        upper = texto.upper()
        if texto != upper:
            pos = self.funcao_ctrl.GetInsertionPoint()
            self.funcao_ctrl.ChangeValue(upper)
            try:
                self.funcao_ctrl.SetInsertionPoint(pos)
            except:
                pass
    
    def on_dependentes_changed(self, event):
        """Recalcula salário família quando número de dependentes muda"""
        self.calcular_salario_familia()
        event.Skip()
    
    def on_salario_familia_changed(self, event):
        """Recalcula salário família quando opção muda"""
        self.calcular_salario_familia()
        event.Skip()
    
    def on_vt_changed(self, event):
        """Recalcula valor do VT quando número de passagens muda"""
        self.calcular_vt()
        event.Skip()
    
    def on_va_changed(self, event):
        """Recalcula valor do VA quando opção muda"""
        self.calcular_va()
        event.Skip()
        
    def on_insalubridade_changed(self, event):
        """Recalcula adicional de insalubridade quando grau muda"""
        self.calcular_adicional_insalubridade()
        event.Skip()
        
    def on_periculosidade_changed(self, event):
        """Recalcula adicional de periculosidade quando opção muda"""
        self.calcular_adicional_periculosidade()
        event.Skip()
    
    def calcular_salario_familia(self):
        """Calcula valor do salário família baseado no salário atual e número de dependentes"""
        try:
            # Usar regras do ano corrente
            from datetime import datetime
            ano = datetime.now().year
            valor_por_dependente = 62.04
            limite_salario_familia = 1754.18
            try:
                if os.path.exists('data/rh_regras_anuais.json'):
                    with open('data/rh_regras_anuais.json', 'r', encoding='utf-8') as f:
                        regras = json.load(f)
                    for item in regras:
                        if str(item.get('ano')) == str(ano):
                            valor_por_dependente = float(str(item.get('salario_familia_valor', valor_por_dependente)).replace(',', '.'))
                            limite_salario_familia = float(str(item.get('salario_familia_limite', limite_salario_familia)).replace(',', '.'))
                            break
            except Exception:
                pass

            salario_atual = self.obter_salario_numerico()
            dependentes = int(str(self.dependentes_ctrl.GetValue())) if str(self.dependentes_ctrl.GetValue()).isdigit() else 0

            if salario_atual > limite_salario_familia:
                if self.salario_familia_ctrl.GetStringSelection() == "Sim":
                    wx.MessageBox(
                        f"Salário atual (R$ {salario_atual:.2f}) acima do limite (R$ {limite_salario_familia:.2f}). O campo será alterado para 'Não'.",
                        "Salário Família - Limite Excedido",
                        wx.OK | wx.ICON_WARNING
                    )
                    self.salario_familia_ctrl.SetStringSelection("Não")
                self.salario_familia_valor_ctrl.SetValue("R$ 0,00")
            else:
                if self.salario_familia_ctrl.GetStringSelection() == "Sim" and dependentes > 0:
                    valor_total = dependentes * valor_por_dependente
                    self.salario_familia_valor_ctrl.SetValue(f"R$ {valor_total:.2f}".replace('.', ','))
                else:
                    self.salario_familia_valor_ctrl.SetValue("R$ 0,00")
                    
        except Exception as e:
            print(f"Erro ao calcular salário família: {e}")
            self.salario_familia_valor_ctrl.SetValue("R$ 0,00")
    
    def calcular_vt(self):
        """Calcula o valor do VT baseado no número de passagens"""
        try:
            from datetime import datetime
            ano = datetime.now().year
            valor_passagem = 4.60
            try:
                if os.path.exists('data/rh_regras_anuais.json'):
                    with open('data/rh_regras_anuais.json', 'r', encoding='utf-8') as f:
                        regras = json.load(f)
                    for item in regras:
                        if str(item.get('ano')) == str(ano):
                            valor_passagem = float(str(item.get('vale_transporte', valor_passagem)).replace(',', '.'))
                            break
            except Exception:
                pass

            passagens = self.vt_ctrl.GetValue()
            if passagens == 0:
                self.vt_valor_ctrl.SetValue("R$ 0,00")
                return

            dias_uteis = 22
            desconto_max_percent = 6.0
            valor_total_vt = passagens * valor_passagem * dias_uteis

            salario_atual = self.obter_salario_numerico()
            desconto_max = salario_atual * (desconto_max_percent / 100)

            valor_desconto_funcionario = min(valor_total_vt, desconto_max)
            valor_liquido_empresa = valor_total_vt - valor_desconto_funcionario

            self.vt_valor_ctrl.SetValue(f"R$ {valor_liquido_empresa:,.2f}".replace(',', 'X').replace('.', ',').replace('X', '.'))
            
        except Exception as e:
            print(f"Erro ao calcular VT: {e}")
            self.vt_valor_ctrl.SetValue("R$ 0,00")
    
    def calcular_va(self):
        """Calcula o valor do VA baseado em dias trabalhados no mês"""
        try:
            from datetime import datetime
            ano = datetime.now().year
            valor_diario = 25.00
            try:
                if os.path.exists('data/rh_regras_anuais.json'):
                    with open('data/rh_regras_anuais.json', 'r', encoding='utf-8') as f:
                        regras = json.load(f)
                    for item in regras:
                        if str(item.get('ano')) == str(ano):
                            valor_diario = float(str(item.get('vale_alimentacao', valor_diario)).replace(',', '.'))
                            break
            except Exception:
                pass

            if self.va_ctrl.GetValue() == "Sim":
                dias_trabalhados = 22
                valor_mensal = valor_diario * dias_trabalhados
                desconto_funcionario_percent = 0.0
                desconto_funcionario = valor_mensal * (desconto_funcionario_percent / 100)
                valor_liquido = valor_mensal - desconto_funcionario
                self.va_valor_ctrl.SetValue(f"R$ {valor_liquido:,.2f}".replace(',', 'X').replace('.', ',').replace('X', '.'))
            else:
                self.va_valor_ctrl.SetValue("R$ 0,00")
        except Exception as e:
            print(f"Erro ao calcular VA: {e}")
            self.va_valor_ctrl.SetValue("R$ 0,00")
    
    def on_pensao_kill_focus(self, event):
        """Aplica máscara monetária na pensão alimentícia"""
        valor = self.pensao_ctrl.GetValue().replace('R$ ', '').replace('.', '').replace(',', '.')
        try:
            valor_float = float(valor)
            valor_formatado = f"R$ {valor_float:,.2f}".replace(',', 'X').replace('.', ',').replace('X', '.')
            self.pensao_ctrl.SetValue(valor_formatado)
        except ValueError:
            pass
        event.Skip()
    
    def carregar_configuracoes_rh(self):
        """Carrega as configurações RH do arquivo JSON"""
        try:
            if os.path.exists('data/configuracoes.json'):
                with open('data/configuracoes.json', 'r', encoding='utf-8') as f:
                    configuracoes = json.load(f)
                # Retorna as configurações completas, não apenas a seção 'rh'
                return configuracoes
            return {}
        except Exception as e:
            print(f"Erro ao carregar configurações RH: {e}")
            return {}
            
    def obter_salario_numerico(self):
        """Obtém o valor numérico do salário atual"""
        try:
            salario_texto = self.salario_ctrl.GetValue()
            # Remove formatação (R$, pontos e vírgulas)
            salario_limpo = salario_texto.replace('R$', '').replace('.', '').replace(',', '.').strip()
            return float(salario_limpo) if salario_limpo else 0.0
        except:
            return 0.0

    def calcular_adicional_insalubridade(self):
        """Calcula o adicional de insalubridade baseado no grau selecionado"""
        try:
            grau = self.insalubridade_ctrl.GetValue()
            if grau == "Nenhum":
                return 0.0
            
            # Carregar configurações RH
            config_rh = self.carregar_configuracoes_rh()
            graus_config = config_rh.get('insalubridade', {})
            
            # Obter salário mínimo das configurações gerais
            with open('data/configuracoes.json', 'r', encoding='utf-8') as f:
                configuracoes = json.load(f)
            salario_minimo = float(configuracoes.get('salario_minimo', '1412,00').replace(',', '.'))
            
            # Percentuais baseados nas configurações
            percentual = graus_config.get(grau.lower(), 0)
            if percentual:
                percentual_num = float(percentual)
                valor_adicional = salario_minimo * (percentual_num / 100)
                return valor_adicional
                
        except Exception as e:
            print(f"Erro ao calcular adicional de insalubridade: {e}")
        return 0.0
        
    def calcular_adicional_periculosidade(self):
        """Calcula o adicional de periculosidade baseado na configuração"""
        try:
            tem_periculosidade = self.periculosidade_ctrl.GetValue() == "Sim"
            if not tem_periculosidade:
                return 0.0
            
            # Carregar configurações RH
            config_rh = self.carregar_configuracoes_rh()
            percentual_config = config_rh.get('periculosidade_percentual', '30.0')
            
            # Obter salário base
            salario_base = self.obter_salario_numerico()
            
            # Calcular adicional (30% do salário base por padrão)
            percentual_num = float(percentual_config)
            valor_adicional = salario_base * (percentual_num / 100)
            return valor_adicional
            
        except Exception as e:
            print(f"Erro ao calcular adicional de periculosidade: {e}")
        return 0.0
        
    def calcular_adicional_noturno(self, horas_noturnas=0):
        """Calcula o adicional noturno baseado nas horas trabalhadas no período noturno"""
        try:
            if horas_noturnas <= 0:
                return 0.0
            
            # Carregar configurações RH
            config_rh = self.carregar_configuracoes_rh()
            percentual_config = config_rh.get('noturno_percentual', '20.0')
            
            # Obter salário base e calcular valor da hora
            salario_base = self.obter_salario_numerico()
            
            # Considerando 220 horas mensais (padrão CLT)
            valor_hora_normal = salario_base / 220
            
            # Calcular adicional noturno (20% sobre a hora normal por padrão)
            percentual_num = float(percentual_config)
            valor_hora_noturna = valor_hora_normal * (1 + percentual_num / 100)
            
            # Valor total do adicional (diferença entre hora noturna e normal)
            adicional_por_hora = valor_hora_noturna - valor_hora_normal
            valor_total_adicional = adicional_por_hora * horas_noturnas
            
            return valor_total_adicional
            
        except Exception as e:
            print(f"Erro ao calcular adicional noturno: {e}")
        return 0.0
    
    def calcular_salario_por_cargo(self):
        """Calcula o salário baseado no cargo e percentual do salário mínimo"""
        try:
            cargo_selecionado = self.cargo_ctrl.GetValue()
            if not cargo_selecionado:
                return

            # Obter salário mínimo com base nas regras anuais (ano corrente)
            try:
                from datetime import datetime
                ano = datetime.now().year
                salario_minimo = None
                # Tenta arquivo de regras anuais
                if os.path.exists('data/rh_regras_anuais.json'):
                    with open('data/rh_regras_anuais.json', 'r', encoding='utf-8') as f:
                        regras = json.load(f)
                    for item in regras:
                        if str(item.get('ano')) == str(ano):
                            salario_minimo = float(str(item.get('salario_minimo', '0')).replace(',', '.'))
                            break
                # Fallback para configuracoes.json
                if salario_minimo is None:
                    with open('data/configuracoes.json', 'r', encoding='utf-8') as f:
                        configuracoes = json.load(f)
                    salario_minimo = float(str(configuracoes.get('salario_minimo', '1412,00')).replace(',', '.'))
            except Exception:
                salario_minimo = 1412.00

            # Preferir novos percentuais por cargo, se presentes
            percentual_encontrado = None
            try:
                with open('data/configuracoes.json', 'r', encoding='utf-8') as f:
                    configuracoes = json.load(f)
                mapa_pct = configuracoes.get('salario_por_cargo_percentuais', {})
                if mapa_pct:
                    pct_str = mapa_pct.get(cargo_selecionado)
                    if pct_str is not None and str(pct_str).strip():
                        percentual_encontrado = float(str(pct_str).replace(',', '.'))
            except Exception:
                pass

            # Fallback para grid antigo se não encontrou
            if percentual_encontrado is None:
                try:
                    salario_por_cargo = configuracoes.get('salario_por_cargo', [])
                    for item in salario_por_cargo:
                        if isinstance(item, dict) and (item.get('Cargo') == cargo_selecionado or item.get('cargo') == cargo_selecionado):
                            percentual_str = item.get('Percentual do SM (%)', item.get('percentual_do_sm_(%)', '100.00'))
                            percentual_encontrado = float(str(percentual_str).replace(',', '.'))
                            break
                except Exception:
                    pass

            # Percentuais padrão se nada encontrado
            if percentual_encontrado is None:
                percentuais_padrao = {
                    'Diretor': 300.0,
                    'Líder': 350.0,
                    'Assistente de Diretoria': 150.0,
                    'Colaborador': 100.0
                }
                percentual_encontrado = percentuais_padrao.get(cargo_selecionado, 100.0)

            salario_calculado = salario_minimo * (percentual_encontrado / 100)
            salario_formatado = f"R$ {salario_calculado:,.2f}".replace(',', 'X').replace('.', ',').replace('X', '.')
            self.salario_ctrl.SetValue(salario_formatado)

            # Recalcular benefícios que dependem do salário
            self.calcular_salario_familia()
            self.calcular_vt()
            
        except Exception as e:
            print(f"Erro ao calcular salário por cargo: {e}")
    
    def carregar_imagem_setor(self, setor):
        """Carrega a imagem do setor"""
        try:
            # Caminho da imagem baseado no nome do setor
            image_path = f"assets/images/{setor}.png"
            if os.path.exists(image_path):
                image = wx.Image(image_path, wx.BITMAP_TYPE_PNG)
                # Redimensiona para 150x150 (tamanho do StaticBitmap)
                image = image.Scale(150, 150, wx.IMAGE_QUALITY_HIGH)
                bitmap = wx.Bitmap(image)
                self.setor_image.SetBitmap(bitmap)
            else:
                # Imagem padrão se não encontrar
                self.setor_image.SetBitmap(wx.Bitmap(150, 150))
        except Exception as e:
            print(f"Erro ao carregar imagem do setor: {e}")
            self.setor_image.SetBitmap(wx.Bitmap(150, 150))
        
    def on_nome_kill_focus(self, event):
        """Converte nome para maiúsculo"""
        nome = self.nome_ctrl.GetValue().upper()
        self.nome_ctrl.SetValue(nome)
        event.Skip()
        
    def on_nascimento_kill_focus(self, event):
        """Calcula idade quando sai do campo nascimento"""
        self.calcular_idade()
        event.Skip()
        
    def on_data_admissao_kill_focus(self, event):
        """Calcula tempo de empresa quando sai do campo data admissão"""
        self.calcular_tempo_empresa()
        event.Skip()
        
    def on_salario_kill_focus(self, event):
        """Aplica máscara monetária no salário"""
        valor = self.salario_ctrl.GetValue().replace('R$ ', '').replace('.', '').replace(',', '.')
        try:
            valor_float = float(valor)
            valor_formatado = f"R$ {valor_float:,.2f}".replace(',', 'X').replace('.', ',').replace('X', '.')
            self.salario_ctrl.SetValue(valor_formatado)
        except ValueError:
            pass
        event.Skip()
        
    def on_sexo_changed(self, event):
        """Atualiza opções de estado civil baseado no sexo"""
        sexo = self.sexo_ctrl.GetValue()
        valor_atual = self.estado_civil_ctrl.GetValue()  # Preservar seleção atual
        
        if sexo == "Masculino":
            opcoes = ["solteiro", "casado", "divorciado", "viúvo", "união estável"]
        elif sexo == "Feminino":
            opcoes = ["solteira", "casada", "divorciada", "viúva", "união estável"]
        else:
            opcoes = ["solteiro(a)", "casado(a)", "divorciado(a)", "viúvo(a)", "união estável"]
        
        self.estado_civil_ctrl.Clear()
        self.estado_civil_ctrl.AppendItems(opcoes)
        
        # Tentar manter a seleção anterior se compatível
        if valor_atual:
            # Mapear valores entre gêneros
            mapeamento = {
                "solteiro": "solteira", "solteira": "solteiro",
                "casado": "casada", "casada": "casado",
                "divorciado": "divorciada", "divorciada": "divorciado",
                "viúvo": "viúva", "viúva": "viúvo"
            }
            
            if valor_atual in opcoes:
                self.estado_civil_ctrl.SetValue(valor_atual)
            elif valor_atual in mapeamento and mapeamento[valor_atual] in opcoes:
                self.estado_civil_ctrl.SetValue(mapeamento[valor_atual])
        
    def on_buscar_cep(self, event):
        """Busca endereço pelo CEP"""
        cep = self.cep_ctrl.GetValue().replace('-', '')
        if len(cep) == 8:
            try:
                response = requests.get(f"https://viacep.com.br/ws/{cep}/json/")
                if response.status_code == 200:
                    data = response.json()
                    if 'erro' not in data:
                        # Mapeamento UF para nome completo do estado
                        uf_para_estado = {
                            'AC': 'Acre', 'AL': 'Alagoas', 'AP': 'Amapá', 'AM': 'Amazonas',
                            'BA': 'Bahia', 'CE': 'Ceará', 'DF': 'Distrito Federal', 'ES': 'Espírito Santo',
                            'GO': 'Goiás', 'MA': 'Maranhão', 'MT': 'Mato Grosso', 'MS': 'Mato Grosso do Sul',
                            'MG': 'Minas Gerais', 'PA': 'Pará', 'PB': 'Paraíba', 'PR': 'Paraná',
                            'PE': 'Pernambuco', 'PI': 'Piauí', 'RJ': 'Rio de Janeiro', 'RN': 'Rio Grande do Norte',
                            'RS': 'Rio Grande do Sul', 'RO': 'Rondônia', 'RR': 'Roraima', 'SC': 'Santa Catarina',
                            'SP': 'São Paulo', 'SE': 'Sergipe', 'TO': 'Tocantins'
                        }
                        
                        self.endereco_ctrl.SetValue(data.get('logradouro', ''))
                        self.bairro_ctrl.SetValue(data.get('bairro', ''))
                        self.cidade_ctrl.SetValue(data.get('localidade', ''))
                        
                        # Converte UF para nome completo do estado
                        uf = data.get('uf', '')
                        estado_nome = uf_para_estado.get(uf, '')
                        if estado_nome:
                            self.estado_ctrl.SetValue(estado_nome)
                    else:
                        wx.MessageBox("CEP não encontrado!", "Erro", wx.OK | wx.ICON_ERROR)
                else:
                    wx.MessageBox("Erro ao consultar CEP!", "Erro", wx.OK | wx.ICON_ERROR)
            except Exception as e:
                wx.MessageBox(f"Erro na consulta: {str(e)}", "Erro", wx.OK | wx.ICON_ERROR)
        else:
            wx.MessageBox("CEP deve ter 8 dígitos!", "Erro", wx.OK | wx.ICON_ERROR)
            
    def on_gerar_login(self, event):
        """Gera login baseado no nome"""
        nome = self.nome_ctrl.GetValue().strip()
        if nome:
            # Pega primeiro nome e último sobrenome
            partes = nome.split()
            if len(partes) >= 2:
                login = f"{partes[0].lower()}.{partes[-1].lower()}"
            else:
                login = partes[0].lower()
            
            # Remove acentos e caracteres especiais
            login = login.replace('ã', 'a').replace('á', 'a').replace('à', 'a').replace('â', 'a')
            login = login.replace('é', 'e').replace('ê', 'e').replace('í', 'i').replace('ó', 'o')
            login = login.replace('ô', 'o').replace('ú', 'u').replace('ü', 'u').replace('ç', 'c')
            
            self.login_ctrl.SetValue(login)
        else:
            wx.MessageBox("Preencha o nome primeiro!", "Aviso", wx.OK | wx.ICON_WARNING)
            
    def calcular_idade(self):
        """Calcula idade baseada na data de nascimento"""
        nascimento_str = self.nascimento_ctrl.GetValue()
        if nascimento_str and len(nascimento_str) == 10:
            try:
                nascimento = datetime.strptime(nascimento_str, "%d/%m/%Y")
                hoje = datetime.now()
                idade = hoje.year - nascimento.year
                if hoje.month < nascimento.month or (hoje.month == nascimento.month and hoje.day < nascimento.day):
                    idade -= 1
                self.idade_ctrl.SetValue(str(idade))
            except ValueError:
                self.idade_ctrl.SetValue("")
                
    def calcular_tempo_empresa(self):
        """Calcula tempo de empresa baseado na data de admissão e, se houver, na rescisão"""
        admissao_str = self.data_admissao_ctrl.GetValue()
        rescisao_str = self.data_rescisao_ctrl.GetValue() if hasattr(self, 'data_rescisao_ctrl') else ""
        if admissao_str and len(admissao_str) == 10:
            try:
                admissao = datetime.strptime(admissao_str, "%d/%m/%Y")
                fim = datetime.now()
                if rescisao_str and len(rescisao_str) == 10:
                    try:
                        fim = datetime.strptime(rescisao_str, "%d/%m/%Y")
                    except ValueError:
                        fim = datetime.now()

                if fim < admissao:
                    self.tempo_empresa_ctrl.SetValue("Menos de 1 mês")
                    return

                anos = fim.year - admissao.year
                meses = fim.month - admissao.month

                if meses < 0:
                    anos -= 1
                    meses += 12

                if anos > 0 and meses > 0:
                    tempo = f"{anos} ano(s) e {meses} mês(es)"
                elif anos > 0:
                    tempo = f"{anos} ano(s)"
                elif meses > 0:
                    tempo = f"{meses} mês(es)"
                else:
                    tempo = "Menos de 1 mês"

                self.tempo_empresa_ctrl.SetValue(tempo)
            except ValueError:
                self.tempo_empresa_ctrl.SetValue("")
                
    def gerar_codigo(self):
        """Gera um código único para o colaborador no formato MCH0001"""
        colaboradores = Colaborador.carregar_todos()
        
        if colaboradores:
            # Extrai os números dos códigos existentes (removendo o prefixo MCH)
            codigos_numericos = []
            for colab_data in colaboradores:
                codigo = colab_data.get('codigo', '')
                if codigo and codigo.startswith('MCH'):
                    try:
                        numero = int(codigo[3:])  # Remove 'MCH' e converte para int
                        codigos_numericos.append(numero)
                    except (ValueError, TypeError):
                        continue
            
            if codigos_numericos:
                maior_id = max(codigos_numericos)
                novo_id = maior_id + 1
            else:
                novo_id = 1
        else:
            novo_id = 1
        
        return f"MCH{novo_id:04d}"
        
    def configurar_botoes_inicial(self):
        """Configura estado inicial dos botões"""
        self.btn_novo.Enable(True)
        self.btn_editar.Enable(False)
        self.btn_excluir.Enable(False)
        self.btn_salvar.Enable(False)
        self.btn_cancelar.Enable(False)
        self.notebook.SetSelection(0)  # Mostra aba de consulta
        
    def on_novo(self, event):
        """Inicia cadastro de novo colaborador"""
        self.modo_edicao = False
        self.colaborador_atual = None
        self.limpar_campos()
        self.codigo_ctrl.SetValue(self.gerar_codigo())
        
        self.btn_novo.Enable(False)
        self.btn_editar.Enable(False)
        self.btn_excluir.Enable(False)
        self.btn_salvar.Enable(True)
        
        self.notebook.SetSelection(1)  # Mostra aba de cadastro
        self.nome_ctrl.SetFocus()
        
    def on_editar(self, event):
        """Inicia edição do colaborador selecionado"""
        row = self.grid.GetGridCursorRow()
        if row >= 0:
            codigo = self.grid.GetCellValue(row, 0)  # Agora busca pelo código
            colaborador_data = Colaborador.buscar_por_codigo(codigo)
            
            if colaborador_data:
                self.modo_edicao = True
                self.colaborador_atual = colaborador_data
                self.carregar_dados_colaborador(colaborador_data)
                
                self.btn_novo.Enable(False)
                self.btn_editar.Enable(False)
                self.btn_excluir.Enable(False)
                self.btn_salvar.Enable(True)
                self.btn_cancelar.Enable(True)
                
                self.notebook.SetSelection(1)  # Mostra aba de cadastro
                self.nome_ctrl.SetFocus()
            else:
                wx.MessageBox("Colaborador não encontrado!", "Erro", wx.OK | wx.ICON_ERROR)
        else:
            wx.MessageBox("Selecione um colaborador para editar!", "Aviso", wx.OK | wx.ICON_WARNING)
            
    def on_excluir(self, event):
        """Exclui o colaborador selecionado"""
        row = self.grid.GetGridCursorRow()
        if row >= 0:
            colaborador_id = self.grid.GetCellValue(row, 0)
            nome = self.grid.GetCellValue(row, 1)
            
            dlg = wx.MessageDialog(self, f"Deseja realmente excluir o colaborador {nome}?", 
                                 "Confirmar Exclusão", wx.YES_NO | wx.ICON_QUESTION)
            
            if dlg.ShowModal() == wx.ID_YES:
                if Colaborador.excluir(colaborador_id):
                    wx.MessageBox("Colaborador excluído com sucesso!", "Sucesso", wx.OK | wx.ICON_INFORMATION)
                    self.carregar_colaboradores()
                    self.configurar_botoes_inicial()
                else:
                    wx.MessageBox("Erro ao excluir colaborador!", "Erro", wx.OK | wx.ICON_ERROR)
            
            dlg.Destroy()
        else:
            wx.MessageBox("Selecione um colaborador para excluir!", "Aviso", wx.OK | wx.ICON_WARNING)
            
    def on_salvar(self, event):
        """Salva o colaborador"""
        if self.validar_campos():
            try:
                dados = self.coletar_dados()
                
                if self.modo_edicao and self.colaborador_atual:
                    # Atualização - manter o código existente
                    dados['codigo'] = self.colaborador_atual.codigo  # Corrigido: usar atributo em vez de ['id']
                    colaborador = Colaborador(**dados)
                    if colaborador.salvar():
                        wx.MessageBox("Colaborador atualizado com sucesso!", "Sucesso", wx.OK | wx.ICON_INFORMATION)
                        self.carregar_colaboradores()
                        self.configurar_botoes_inicial()
                        self.limpar_campos()
                    else:
                        wx.MessageBox("Erro ao atualizar colaborador!", "Erro", wx.OK | wx.ICON_ERROR)
                else:
                    # Novo cadastro
                    colaborador = Colaborador(**dados)
                    if colaborador.salvar():
                        wx.MessageBox("Colaborador cadastrado com sucesso!", "Sucesso", wx.OK | wx.ICON_INFORMATION)
                        self.carregar_colaboradores()
                        self.configurar_botoes_inicial()
                        self.limpar_campos()
                    else:
                        wx.MessageBox("Erro ao cadastrar colaborador!", "Erro", wx.OK | wx.ICON_ERROR)
                        
            except Exception as e:
                wx.MessageBox(f"Erro ao salvar: {str(e)}", "Erro", wx.OK | wx.ICON_ERROR)
                
    def on_cancelar(self, event):
        """Cancela a operação atual"""
        self.limpar_campos()
        self.configurar_botoes_inicial()
        
    def on_buscar(self, event):
        """Busca colaboradores"""
        termo = self.search_ctrl.GetValue().strip().upper()
        colaboradores = Colaborador.carregar_todos()
        
        if termo:
            colaboradores_filtrados = []
            for colaborador in colaboradores:
                if (termo in colaborador.get('nome', '').upper() or 
                    termo in colaborador.get('cpf', '') or
                    termo in colaborador.get('matricula', '') or
                    termo in colaborador.get('cargo', '').upper() or
                    termo in colaborador.get('setor', '').upper()):
                    colaboradores_filtrados.append(colaborador)
            colaboradores = colaboradores_filtrados
            
        self.atualizar_grid(colaboradores)
        
    def on_grid_select(self, event):
        """Evento de seleção no grid"""
        row = event.GetRow()
        if row >= 0:
            self.btn_editar.Enable(True)
            self.btn_excluir.Enable(True)
        event.Skip()
        
    def validar_campos(self):
        """Valida os campos obrigatórios"""
        if not self.nome_ctrl.GetValue().strip():
            wx.MessageBox("Nome é obrigatório!", "Erro", wx.OK | wx.ICON_ERROR)
            self.nome_ctrl.SetFocus()
            return False
            
        if not self.cpf_ctrl.GetValue().strip():
            wx.MessageBox("CPF é obrigatório!", "Erro", wx.OK | wx.ICON_ERROR)
            self.cpf_ctrl.SetFocus()
            return False
            
        # Validar CPF
        cpf = self.cpf_ctrl.GetValue().replace('.', '').replace('-', '')
        if not self.validar_cpf(cpf):
            wx.MessageBox("CPF inválido!", "Erro", wx.OK | wx.ICON_ERROR)
            self.cpf_ctrl.SetFocus()
            return False
            
        if not self.codigo_ctrl.GetValue().strip():
            wx.MessageBox("Código é obrigatório!", "Erro", wx.OK | wx.ICON_ERROR)
            return False
            
        return True
        
    def validar_cpf(self, cpf):
        """Valida CPF"""
        if len(cpf) != 11 or cpf == cpf[0] * 11:
            return False
            
        # Primeiro dígito
        soma = sum(int(cpf[i]) * (10 - i) for i in range(9))
        resto = soma % 11
        digito1 = 0 if resto < 2 else 11 - resto
        
        # Segundo dígito
        soma = sum(int(cpf[i]) * (11 - i) for i in range(10))
        resto = soma % 11
        digito2 = 0 if resto < 2 else 11 - resto
        
        return cpf[9:11] == f"{digito1}{digito2}"
        
    def extrair_valor_numerico(self, texto):
        """Extrai valor numérico de texto formatado como moeda"""
        try:
            if not texto:
                return 0.0
            
            # Remove "R$", espaços e texto entre parênteses
            import re
            valor_limpo = re.sub(r'R\$|\s|\([^)]*\)', '', texto)
            
            # Substitui vírgula por ponto
            valor_limpo = valor_limpo.replace(',', '.')
            
            # Converte para float
            return float(valor_limpo) if valor_limpo else 0.0
            
        except (ValueError, AttributeError):
            return 0.0

    def coletar_dados(self):
        """Coleta dados dos campos do formulário"""
        
        # Processar insalubridade
        insalubridade_valor = self.insalubridade_ctrl.GetStringSelection()
        if insalubridade_valor == "Nenhum":
            insalubridade_float = 0.0
        else:
            # Mapear os graus para percentuais
            graus_insalubridade = {
                "Mínimo": 10.0,
                "Médio": 20.0,
                "Máximo": 40.0
            }
            insalubridade_float = graus_insalubridade.get(insalubridade_valor, 0.0)
        
        # Processar periculosidade
        periculosidade_valor = self.periculosidade_ctrl.GetStringSelection()
        periculosidade_float = 30.0 if periculosidade_valor == "Sim" else 0.0
        
        # Processar pensão alimentícia (remover formatação monetária)
        pensao_valor = self.pensao_ctrl.GetValue()
        if pensao_valor:
            # Remover formatação: "R$ 100,00" -> "100.00"
            pensao_limpo = pensao_valor.replace('R$ ', '').replace('.', '').replace(',', '.')
            try:
                pensao_float = float(pensao_limpo)
            except ValueError:
                pensao_float = 0.0
        else:
            pensao_float = 0.0
        
        return {
            'nome': self.nome_ctrl.GetValue(),
            'cpf': self.cpf_ctrl.GetValue(),
            'nascimento': self.nascimento_ctrl.GetValue(),
            'sexo': self.sexo_ctrl.GetStringSelection(),
            'estado_civil': self.estado_civil_ctrl.GetStringSelection(),
            'endereco': self.endereco_ctrl.GetValue(),
            'numero': self.numero_ctrl.GetValue(),
            'complemento': self.complemento_ctrl.GetValue(),
            'bairro': self.bairro_ctrl.GetValue(),
            'cidade': self.cidade_ctrl.GetValue(),
            'estado': self.estado_ctrl.GetStringSelection(),
            'cep': self.cep_ctrl.GetValue(),
            'telefone': self.telefone_ctrl.GetValue(),
            'email': self.email_ctrl.GetValue(),
            'cargo': self.cargo_ctrl.GetValue(),
            'funcao': self.funcao_ctrl.GetValue().upper(),
            'setor': self.setor_ctrl.GetValue(),
            'salario': self.salario_ctrl.GetValue(),
            'data_admissao': self.data_admissao_ctrl.GetValue(),
            'data_rescisao': self.data_rescisao_ctrl.GetValue(),
            'ativo': self.status_ctrl.GetStringSelection() == "Ativo",
            'rg': self.rg_ctrl.GetValue(),
            'orgao_expedidor': self.orgao_expedidor_ctrl.GetValue(),
            'nacionalidade': self.nacionalidade_ctrl.GetValue(),
            'profissao': self.profissao_ctrl.GetValue(),
            'nit': self.nit_ctrl.GetValue(),
            'login': self.login_ctrl.GetValue(),
            'senha': self.senha_ctrl.GetValue(),
            'tempo_empresa': self.tempo_empresa_ctrl.GetValue(),
            'nivel_acesso': self.nivel_acesso_ctrl.GetStringSelection(),
            # Novos campos RH - corrigir conversões com 2 casas decimais
            'dependentes': int(str(self.dependentes_ctrl.GetValue())) if str(self.dependentes_ctrl.GetValue()).isdigit() else 0,
            'salario_familia': self.salario_familia_ctrl.GetStringSelection() == "Sim",
            'salario_familia_valor': f"{self.extrair_valor_numerico(self.salario_familia_valor_ctrl.GetValue()):.2f}",
            'vt_passagens': int(str(self.vt_ctrl.GetValue())) if str(self.vt_ctrl.GetValue()).isdigit() else 0,
            'vt_valor': f"{self.extrair_valor_numerico(self.vt_valor_ctrl.GetValue()):.2f}",
            'va': self.va_ctrl.GetStringSelection() == "Sim",
            'va_valor': f"{self.extrair_valor_numerico(self.va_valor_ctrl.GetValue()):.2f}",
            'insalubridade': f"{insalubridade_float:.2f}",
            'periculosidade': f"{periculosidade_float:.2f}",
            'pensao_alimenticia': f"{pensao_float:.2f}"
        }
        
    def limpar_campos(self):
        """Limpa todos os campos do formulário"""
        # Campos pessoais
        self.nome_ctrl.SetValue("")
        self.cpf_ctrl.SetValue("")
        self.nascimento_ctrl.SetValue("")
        self.sexo_ctrl.SetSelection(-1)
        self.estado_civil_ctrl.SetSelection(-1)
        self.nacionalidade_ctrl.SetValue("")
        self.profissao_ctrl.SetValue("")
        self.endereco_ctrl.SetValue("")
        self.numero_ctrl.SetValue("")
        self.complemento_ctrl.SetValue("")
        self.bairro_ctrl.SetValue("")
        self.cidade_ctrl.SetValue("")
        self.estado_ctrl.SetSelection(-1)
        self.cep_ctrl.SetValue("")
        self.telefone_ctrl.SetValue("")
        self.email_ctrl.SetValue("")
        self.rg_ctrl.SetValue("")
        self.orgao_expedidor_ctrl.SetValue("")
        self.nascimento_ctrl.SetValue("")
        self.idade_ctrl.SetValue("")
        self.sexo_ctrl.SetSelection(-1)
        self.estado_civil_ctrl.SetSelection(-1)
        self.telefone_ctrl.SetValue("")
        self.email_ctrl.SetValue("")
        self.cep_ctrl.SetValue("")
        self.endereco_ctrl.SetValue("")
        self.numero_ctrl.SetValue("")
        self.complemento_ctrl.SetValue("")
        self.bairro_ctrl.SetValue("")
        self.cidade_ctrl.SetValue("")
        self.estado_ctrl.SetSelection(-1)
        
        # Campos funcionais
        self.codigo_ctrl.SetValue("")
        self.login_ctrl.SetValue("")
        self.senha_ctrl.SetValue("123456")
        self.setor_ctrl.SetSelection(-1)
        self.cargo_ctrl.SetSelection(-1)
        if hasattr(self, 'funcao_ctrl'):
            self.funcao_ctrl.SetValue("")
        self.status_ctrl.SetSelection(0)  # Padrão: Ativo
        self.data_admissao_ctrl.SetValue("")
        self.data_rescisao_ctrl.SetValue("")
        self.tempo_empresa_ctrl.SetValue("")
        self.salario_ctrl.SetValue("")
        self.nivel_acesso_ctrl.SetValue("")
        self.nit_ctrl.SetValue("")
        self.dependentes_ctrl.SetValue(0)
        self.salario_familia_ctrl.SetValue("Não")
        self.salario_familia_valor_ctrl.SetValue("R$ 0,00")
        self.vt_ctrl.SetValue(0)
        self.vt_valor_ctrl.SetValue("R$ 0,00")
        self.va_ctrl.SetValue("Não")
        self.va_valor_ctrl.SetValue("R$ 0,00")
        self.insalubridade_ctrl.SetValue("Nenhum")
        self.periculosidade_ctrl.SetValue("Não")
        self.pensao_ctrl.SetValue("")
        
        # Limpar imagem do setor
        self.setor_image.SetBitmap(wx.Bitmap(150, 150))
        
    def carregar_dados_colaborador(self, colaborador):
        """Carrega os dados do colaborador nos campos do formulário"""
        # Verificar se é um objeto Colaborador ou um dicionário
        if hasattr(colaborador, '__dict__'):
            # É um objeto Colaborador, converter para dicionário
            dados = colaborador.to_dict()
        else:
            # É um dicionário
            dados = colaborador
            
        # Carregar dados pessoais
        self.nome_ctrl.SetValue(dados.get('nome', ''))
        self.cpf_ctrl.SetValue(dados.get('cpf', ''))
        self.nascimento_ctrl.SetValue(dados.get('nascimento', ''))
        
        # Carregar sexo primeiro e disparar evento para atualizar opções do estado civil
        sexo = dados.get('sexo', 'Masculino')
        if sexo in ['Masculino', 'Feminino']:
            self.sexo_ctrl.SetValue(sexo)
            # Disparar manualmente o evento para popular o estado civil
            self.on_sexo_changed(None)
        
        # Depois carregar o estado civil com o valor exato do JSON
        estado_civil = dados.get('estado_civil', '')
        if estado_civil:
            self.estado_civil_ctrl.SetValue(estado_civil)
        
        self.endereco_ctrl.SetValue(dados.get('endereco', ''))
        self.numero_ctrl.SetValue(dados.get('numero', ''))
        self.complemento_ctrl.SetValue(dados.get('complemento', ''))
        self.bairro_ctrl.SetValue(dados.get('bairro', ''))
        self.cidade_ctrl.SetValue(dados.get('cidade', ''))
        self.estado_ctrl.SetValue(dados.get('estado', ''))
        self.cep_ctrl.SetValue(dados.get('cep', ''))
        self.telefone_ctrl.SetValue(dados.get('telefone', ''))
        self.email_ctrl.SetValue(dados.get('email', ''))
        self.rg_ctrl.SetValue(dados.get('rg', ''))
        self.orgao_expedidor_ctrl.SetValue(dados.get('orgao_expedidor', ''))
        self.nacionalidade_ctrl.SetValue(dados.get('nacionalidade', 'Brasileira'))
        self.profissao_ctrl.SetValue(dados.get('profissao', ''))
        self.idade_ctrl.SetValue(dados.get('idade', ''))
        
        # Carregar dados funcionais
        self.codigo_ctrl.SetValue(dados.get('codigo', ''))
        self.cargo_ctrl.SetValue(dados.get('cargo', ''))
        if hasattr(self, 'funcao_ctrl'):
            self.funcao_ctrl.SetValue(dados.get('funcao', ''))
        self.setor_ctrl.SetValue(dados.get('setor', ''))
        # Corrigir carregamento de imagem do setor
        # Carregar imagem do setor baseada no nome do setor
        setor = dados.get('setor', '')
        if setor:
            self.carregar_imagem_setor(setor)
        else:
            # Usar bitmap padrão quando não há setor definido
            self.setor_image.SetBitmap(wx.Bitmap(150, 150))
        self.salario_ctrl.SetValue(dados.get('salario', ''))
        self.nivel_acesso_ctrl.SetValue(dados.get('nivel_acesso', ''))
        self.data_admissao_ctrl.SetValue(dados.get('data_admissao', ''))
        self.data_rescisao_ctrl.SetValue(dados.get('data_rescisao', ''))
        self.nit_ctrl.SetValue(dados.get('nit', ''))
        self.login_ctrl.SetValue(dados.get('login', ''))
        self.senha_ctrl.SetValue(dados.get('senha', ''))
        
        # Status
        if dados.get('ativo', True):
            self.status_ctrl.SetSelection(0)  # Ativo
        else:
            self.status_ctrl.SetSelection(1)  # Inativo
            
        # Recalcular tempo de empresa após carregar as datas
        self.calcular_tempo_empresa()
            
        # Carregar novos campos RH
        self.dependentes_ctrl.SetValue(dados.get('dependentes', 0))
        self.salario_familia_ctrl.SetValue("Sim" if dados.get('salario_familia', False) else "Não")
        self.salario_familia_valor_ctrl.SetValue(str(dados.get('salario_familia_valor', '0.00')))
        self.vt_ctrl.SetValue(str(dados.get('vt_passagens', 0)))
        self.vt_valor_ctrl.SetValue(str(dados.get('vt_valor', '0.00')))
        self.va_ctrl.SetValue("Sim" if dados.get('va', False) else "Não")
        self.va_valor_ctrl.SetValue(str(dados.get('va_valor', '0.00')))
        
        # Corrigir carregamento de insalubridade
        insalubridade_val = dados.get('insalubridade', 0.00)
        if isinstance(insalubridade_val, (int, float)):
            if insalubridade_val == 0.00:
                self.insalubridade_ctrl.SetValue('Nenhum')
            elif insalubridade_val == 10.00:
                self.insalubridade_ctrl.SetValue('Mínimo')
            elif insalubridade_val == 20.00:
                self.insalubridade_ctrl.SetValue('Médio')
            elif insalubridade_val == 40.00:
                self.insalubridade_ctrl.SetValue('Máximo')
            else:
                self.insalubridade_ctrl.SetValue('Nenhum')
        else:
            self.insalubridade_ctrl.SetValue(str(insalubridade_val))

        # Corrigir carregamento de periculosidade
        periculosidade_val = dados.get('periculosidade', 0.00)
        if isinstance(periculosidade_val, (int, float)):
            self.periculosidade_ctrl.SetValue("Sim" if periculosidade_val > 0 else "Não")
        else:
            self.periculosidade_ctrl.SetValue(str(periculosidade_val))

        # Corrigir carregamento de pensão alimentícia (aceitar string e float)
        pensao_val = dados.get('pensao_alimenticia', 0.00)
        try:
            pensao_float = float(str(pensao_val).replace(',', '.'))
        except (ValueError, TypeError):
            pensao_float = 0.00
        if pensao_float > 0:
            self.pensao_ctrl.SetValue(f"R$ {pensao_float:.2f}".replace('.', ','))
        else:
            self.pensao_ctrl.SetValue('')
        
        # Recalcular valores automáticos após carregar
        self.calcular_salario_familia()
        self.calcular_vt()
        self.calcular_va()
        self.calcular_adicional_insalubridade()
        self.calcular_adicional_periculosidade()
        
    def carregar_colaboradores(self):
        """Carrega todos os colaboradores"""
        colaboradores = Colaborador.carregar_todos()
        self.atualizar_grid(colaboradores)
        
    def atualizar_grid(self, colaboradores=None):
        """Atualiza o grid com os colaboradores"""
        if colaboradores is None:
            colaboradores = Colaborador.carregar_todos()
            
        # Limpar grid
        if self.grid.GetNumberRows() > 0:
            self.grid.DeleteRows(0, self.grid.GetNumberRows())
            
        # Adicionar colaboradores
        for colaborador in colaboradores:
            self.grid.AppendRows(1)
            row = self.grid.GetNumberRows() - 1
            
            # Usar código em vez de id
            self.grid.SetCellValue(row, 0, str(colaborador.get('codigo', '')))
            self.grid.SetCellValue(row, 1, colaborador.get('nome', ''))
            self.grid.SetCellValue(row, 2, colaborador.get('cpf', ''))
            self.grid.SetCellValue(row, 3, colaborador.get('setor', ''))
            self.grid.SetCellValue(row, 4, colaborador.get('cargo', ''))
            
            # Converter campo ativo (boolean) para status (texto)
            ativo = colaborador.get('ativo', True)
            status_texto = "Ativo" if ativo else "Inativo"
            self.grid.SetCellValue(row, 5, status_texto)
            
        self.grid.AutoSizeColumns()
        
    def on_abrir_pasta_colaborador(self, event):
        """Abre a pasta do colaborador selecionado"""
        if not self.colaborador_atual:
            wx.MessageBox("Selecione um colaborador.", "Aviso", wx.OK | wx.ICON_WARNING)
            return
        
        # junta nome e matrícula
        nome_completo = f"{self.colaborador_atual.nome} - {self.colaborador_atual.codigo}"

        pasta = Colaborador.criar_pasta_colaborador(nome_completo)
        try:
            os.startfile(pasta)
        except Exception as e:
            wx.MessageBox(f"Erro ao abrir pasta: {e}", "Erro", wx.OK | wx.ICON_ERROR)
    
    def on_abrir_pasta_colaborador_cadastro(self, event):
        """Abre a pasta do colaborador em cadastro"""
        try:
            if not self.nome_ctrl.GetValue().strip():
                wx.MessageBox("Digite o nome do aluno primeiro.", "Aviso", wx.OK | wx.ICON_WARNING)
                return
            
            nome_colaborador = self.nome_ctrl.GetValue().strip()
            codigo_colaborador = self.codigo_ctrl.GetValue().strip()

            # junta nome e matrícula
            nome_completo = f"{nome_colaborador} - {codigo_colaborador}"

            pasta_colaborador = Colaborador.criar_pasta_colaborador(nome_completo)
            
            if os.path.exists(pasta_colaborador):
                subprocess.Popen(f'explorer "{pasta_colaborador}"')
            else:
                wx.MessageBox("Pasta do colaborador não encontrada.", "Erro", wx.OK | wx.ICON_ERROR)
        except Exception as e:
            wx.MessageBox(f"Erro ao abrir pasta: {e}", "Erro", wx.OK | wx.ICON_ERROR)