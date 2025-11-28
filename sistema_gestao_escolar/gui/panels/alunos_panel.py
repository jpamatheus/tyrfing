import wx
import wx.grid
import wx.lib.masked as masked
import json
import os
import uuid
from datetime import datetime, timedelta
import requests
from models.aluno import Aluno
from models.contrato_aluno import ContratoAluno
from config.settings import ESTADOS_BRASILEIROS

class AlunosPanel(wx.Panel):
    def __init__(self, parent):
        super().__init__(parent)
        self.parent = parent
        self.aluno_selecionado = None
        self.contrato_selecionado = None
        self.init_ui()
        self.configurar_botoes_inicial()
        self.carregar_alunos()
        self.carregar_turmas()  # Carregar turmas disponíveis
        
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
        
        # Aba contratual
        self.contratual_panel = self.create_contratual_tab()
        self.notebook.AddPage(self.contratual_panel, "Contratual")
        
        # Aba boletim
        self.boletim_panel = self.create_boletim_tab()
        self.notebook.AddPage(self.boletim_panel, "Boletim Escolar")
        
        main_sizer.Add(self.notebook, 1, wx.ALL|wx.EXPAND, 5)
        
        # Bind eventos
        self.bind_events()
        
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
        
        # Grid de alunos
        self.alunos_grid = wx.grid.Grid(panel)
        self.alunos_grid.CreateGrid(0, 5)  # 5 colunas para alunos
        self.alunos_grid.SetColLabelValue(0, "Matrícula")
        self.alunos_grid.SetColLabelValue(1, "Nome")
        self.alunos_grid.SetColLabelValue(2, "CPF")
        self.alunos_grid.SetColLabelValue(3, "Telefone")
        self.alunos_grid.SetColLabelValue(4, "Status")
        
        # Ajustar largura das colunas
        self.alunos_grid.SetColSize(0, 100)
        self.alunos_grid.SetColSize(1, 200)
        self.alunos_grid.SetColSize(2, 120)
        self.alunos_grid.SetColSize(3, 120)
        self.alunos_grid.SetColSize(4, 80)
        
        sizer.Add(self.alunos_grid, 1, wx.ALL|wx.EXPAND, 10)
        
        # Bind eventos
        btn_buscar.Bind(wx.EVT_BUTTON, self.on_buscar)
        self.search_ctrl.Bind(wx.EVT_TEXT_ENTER, self.on_buscar)
        self.alunos_grid.Bind(wx.grid.EVT_GRID_SELECT_CELL, self.on_grid_select)
        
        panel.SetSizer(sizer)
        return panel
        
    def create_cadastro_tab(self):
        """Cria a aba de cadastro"""
        panel = wx.Panel(self.notebook)
        main_sizer = wx.BoxSizer(wx.VERTICAL)
        
        # Notebook interno para dados pessoais e outros
        cadastro_notebook = wx.Notebook(panel)
        
        # Aba dados pessoais
        pessoal_panel = self.create_pessoal_tab(cadastro_notebook)
        cadastro_notebook.AddPage(pessoal_panel, "Dados Pessoais")
        
        main_sizer.Add(cadastro_notebook, 1, wx.ALL|wx.EXPAND, 5)
        
        panel.SetSizer(main_sizer)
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
        
        # Grid de campos - 11 linhas para acomodar todos os campos
        grid_sizer = wx.FlexGridSizer(11, 4, 10, 10)
        grid_sizer.AddGrowableCol(1)
        grid_sizer.AddGrowableCol(3)
        
        # Matrícula
        grid_sizer.Add(wx.StaticText(panel, label="Matrícula:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.matricula_ctrl = wx.TextCtrl(panel, size=(120, -1), style=wx.TE_READONLY)
        self.matricula_ctrl.SetBackgroundColour(wx.Colour(240, 240, 240))
        grid_sizer.Add(self.matricula_ctrl, 0)
        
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
        
        # Nacionalidade
        grid_sizer.Add(wx.StaticText(panel, label="Nacionalidade:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.nacionalidade_ctrl = wx.TextCtrl(panel, size=(150, -1))
        grid_sizer.Add(self.nacionalidade_ctrl, 0)
        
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
        self.estado_civil_ctrl = wx.ComboBox(panel, style=wx.CB_READONLY, size=(150, -1))
        # Inicializar com opções padrão (será atualizado quando o sexo for selecionado)
        opcoes_iniciais = ["solteiro(a)", "casado(a)", "divorciado(a)", "viúvo(a)", "união estável"]
        self.estado_civil_ctrl.AppendItems(opcoes_iniciais)
        grid_sizer.Add(self.estado_civil_ctrl, 0)
        
        # Telefone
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
        self.estado_ctrl = wx.ComboBox(panel, choices=ESTADOS_BRASILEIROS, style=wx.CB_READONLY, size=(120, -1))
        grid_sizer.Add(self.estado_ctrl, 0)
        
        # Status
        grid_sizer.Add(wx.StaticText(panel, label="Status:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.status_ctrl = wx.ComboBox(panel, choices=["Ativo", "Inativo"], style=wx.CB_READONLY, size=(100, -1))
        self.status_ctrl.SetSelection(0)  # Ativo por padrão
        grid_sizer.Add(self.status_ctrl, 0)
        
        # Aura
        grid_sizer.Add(wx.StaticText(panel, label="Aura:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.aura_ctrl = wx.TextCtrl(panel, size=(100, -1))
        grid_sizer.Add(self.aura_ctrl, 0)
        
        # Título
        grid_sizer.Add(wx.StaticText(panel, label="Título:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.titulo_ctrl = wx.TextCtrl(panel, size=(150, -1))
        grid_sizer.Add(self.titulo_ctrl, 0)
        btn_sizer = wx.BoxSizer(wx.HORIZONTAL)
        btn_pasta = wx.Button(panel, label="Abrir Pasta")
        btn_pasta.Bind(wx.EVT_BUTTON, self.on_abrir_pasta_aluno)
        btn_sizer.Add(btn_pasta, 0, wx.ALL, 5)

        sizer.Add(grid_sizer, 1, wx.ALL|wx.EXPAND, 10)
        
        # Bind eventos
        self.nome_ctrl.Bind(wx.EVT_TEXT, self.on_nome_text_changed)  # Novo evento para gerar matrícula
        self.nome_ctrl.Bind(wx.EVT_KILL_FOCUS, self.on_nome_kill_focus)
        self.matricula_ctrl.Bind(wx.EVT_TEXT, self.on_matricula_changed)  # Novo evento para sincronizar matrícula
        self.nascimento_ctrl.Bind(wx.EVT_KILL_FOCUS, self.on_nascimento_kill_focus)
        self.sexo_ctrl.Bind(wx.EVT_COMBOBOX, self.on_sexo_changed)
        btn_buscar_cep.Bind(wx.EVT_BUTTON, self.on_buscar_cep)
        
        panel.SetSizer(sizer)
        return panel
        
    def create_contratual_tab(self):
        """Cria a aba contratual"""
        panel = wx.Panel(self.notebook)
        main_sizer = wx.BoxSizer(wx.VERTICAL)
        
        # Título
        title = wx.StaticText(panel, label="Gestão de Contratos")
        title_font = title.GetFont()
        title_font.SetPointSize(12)
        title_font.SetWeight(wx.FONTWEIGHT_BOLD)
        title.SetFont(title_font)
        main_sizer.Add(title, 0, wx.ALL|wx.CENTER, 10)
        
        # ScrolledWindow para acomodar todo o conteúdo
        scroll = wx.ScrolledWindow(panel)
        scroll.SetScrollRate(5, 5)
        scroll_sizer = wx.BoxSizer(wx.VERTICAL)
        
       # Seção 2: Dados do Contrato
        dados_box = wx.StaticBoxSizer(wx.VERTICAL, scroll, "Dados do Contrato")
        
        # Grid para campos do contrato - Layout 4 colunas
        grid_sizer = wx.FlexGridSizer(4, 4, 5, 10)
        grid_sizer.AddGrowableCol(1)
        grid_sizer.AddGrowableCol(3)
        
        # Linha 1: Matrícula e Tipo Contrato
        grid_sizer.Add(wx.StaticText(scroll, label="Matrícula:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.contrato_matricula_ctrl = wx.TextCtrl(scroll, style=wx.TE_READONLY, size=(120, -1))
        grid_sizer.Add(self.contrato_matricula_ctrl, 0)
        
        grid_sizer.Add(wx.StaticText(scroll, label="Tipo Contrato:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.contrato_tipo_ctrl = wx.Choice(scroll, choices=["Azul", "Verde", "Amarelo", "Vermelho", "Violeta", "Cinza", "Preto", "Branco"], size=(120, -1))
        grid_sizer.Add(self.contrato_tipo_ctrl, 0)
        
        # Linha 2: Mensalidade e Desconto
        grid_sizer.Add(wx.StaticText(scroll, label="Mensalidade:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.mensalidade_ctrl = wx.TextCtrl(scroll, style=wx.TE_READONLY, size=(120, -1))
        grid_sizer.Add(self.mensalidade_ctrl, 0)
        
        grid_sizer.Add(wx.StaticText(scroll, label="Desconto (R$):"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.desconto_ctrl = wx.TextCtrl(scroll, size=(120, -1))
        self.desconto_ctrl.Bind(wx.EVT_KILL_FOCUS, self.on_desconto_kill_focus)
        grid_sizer.Add(self.desconto_ctrl, 0)
        
        # Linha 3: Valor Final e 1º Vencimento
        grid_sizer.Add(wx.StaticText(scroll, label="Valor Final:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.valor_final_ctrl = wx.TextCtrl(scroll, size=(120, -1), style=wx.TE_READONLY)
        grid_sizer.Add(self.valor_final_ctrl, 0)
        
        grid_sizer.Add(wx.StaticText(scroll, label="1º Vencimento:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.primeiro_vencimento_ctrl = masked.TextCtrl(scroll, mask="##/##/####", size=(120, -1))
        grid_sizer.Add(self.primeiro_vencimento_ctrl, 0)
        
        # Linha 4: Turma
        grid_sizer.Add(wx.StaticText(scroll, label="Turma:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.turma_ctrl = wx.ComboBox(scroll, size=(200, -1), style=wx.CB_READONLY)
        self.turma_ctrl.Bind(wx.EVT_COMBOBOX, self.on_turma_selected)
        grid_sizer.Add(self.turma_ctrl, 1, wx.EXPAND)
        
        # Espaços vazios para completar a grade
        grid_sizer.Add(wx.StaticText(scroll, label=""), 0)
        grid_sizer.Add(wx.StaticText(scroll, label=""), 0)
        
        dados_box.Add(grid_sizer, 0, wx.ALL|wx.EXPAND, 10)
        scroll_sizer.Add(dados_box, 0, wx.ALL|wx.EXPAND, 5)
        
        # Seção 3: Vencimentos e Pagamentos Mensais
        vencimentos_box = wx.StaticBoxSizer(wx.VERTICAL, scroll, "Vencimentos e Pagamentos Mensais")
        
        # Grid para os 12 meses - 6 linhas x 8 colunas (mês + vencimento + pagamento + status para 2 meses por linha)
        meses_grid = wx.FlexGridSizer(7, 8, 1, 2)  # 7 linhas (1 cabeçalho + 6 dados)
        meses_grid.AddGrowableCol(1)
        meses_grid.AddGrowableCol(2)
        meses_grid.AddGrowableCol(5)
        meses_grid.AddGrowableCol(6)
        
        # Cabeçalhos
        meses_grid.Add(wx.StaticText(scroll, label="Mês"), 0, wx.ALIGN_CENTER)
        meses_grid.Add(wx.StaticText(scroll, label="Vencimento"), 0, wx.ALIGN_CENTER)
        meses_grid.Add(wx.StaticText(scroll, label="Pagamento"), 0, wx.ALIGN_CENTER)
        meses_grid.Add(wx.StaticText(scroll, label="Status"), 0, wx.ALIGN_CENTER)
        meses_grid.Add(wx.StaticText(scroll, label="Mês"), 0, wx.ALIGN_CENTER)
        meses_grid.Add(wx.StaticText(scroll, label="Vencimento"), 0, wx.ALIGN_CENTER)
        meses_grid.Add(wx.StaticText(scroll, label="Pagamento"), 0, wx.ALIGN_CENTER)
        meses_grid.Add(wx.StaticText(scroll, label="Status"), 0, wx.ALIGN_CENTER)
        
        # Criar controles para os 12 meses
        meses = ['1º', '2º', '3º', '4º', '5º', '6º',
                '7º', '8º', '9º', '10º', '11º', '12º']
        
        self.vencimentos_ctrls = {}
        self.pagamentos_ctrls = {}
        self.status_pagamento_ctrls = {}
        
        # Adicionar meses em pares (2 meses por linha)
        for i in range(0, len(meses), 2):
            # Primeiro mês da linha
            mes1 = meses[i]
            meses_grid.Add(wx.StaticText(scroll, label=f"{mes1}:"), 0, wx.ALIGN_CENTER_VERTICAL)
            
            # Data de vencimento (somente leitura)
            vencimento_ctrl1 = wx.TextCtrl(scroll, style=wx.TE_READONLY, size=(60, -1))
            self.vencimentos_ctrls[mes1.lower()] = vencimento_ctrl1
            meses_grid.Add(vencimento_ctrl1, 0, wx.EXPAND)
            
            # Data de pagamento (editável com máscara)
            pagamento_ctrl1 = masked.TextCtrl(scroll, mask="##/##/####", size=(60, -1))
            pagamento_ctrl1.Bind(wx.EVT_KILL_FOCUS, lambda evt, mes=mes1.lower(): self.on_pagamento_changed(evt, mes))
            self.pagamentos_ctrls[mes1.lower()] = pagamento_ctrl1
            meses_grid.Add(pagamento_ctrl1, 0, wx.EXPAND)
            
            # Status (somente leitura - será automatizado)
            status_ctrl1 = wx.TextCtrl(scroll, style=wx.TE_READONLY, size=(60, -1))
            status_ctrl1.SetValue("Pendente")
            self.status_pagamento_ctrls[mes1.lower()] = status_ctrl1
            meses_grid.Add(status_ctrl1, 0, wx.EXPAND)
            
            # Segundo mês da linha (se existir)
            if i + 1 < len(meses):
                mes2 = meses[i + 1]
                meses_grid.Add(wx.StaticText(scroll, label=f"{mes2}:"), 0, wx.ALIGN_CENTER_VERTICAL)
                
                # Data de vencimento (somente leitura)
                vencimento_ctrl2 = wx.TextCtrl(scroll, style=wx.TE_READONLY, size=(60, -1))
                self.vencimentos_ctrls[mes2.lower()] = vencimento_ctrl2
                meses_grid.Add(vencimento_ctrl2, 0, wx.EXPAND)
                
                # Data de pagamento (editável com máscara)
                pagamento_ctrl2 = masked.TextCtrl(scroll, mask="##/##/####", size=(60, -1))
                pagamento_ctrl2.Bind(wx.EVT_KILL_FOCUS, lambda evt, mes=mes2.lower(): self.on_pagamento_changed(evt, mes))
                self.pagamentos_ctrls[mes2.lower()] = pagamento_ctrl2
                meses_grid.Add(pagamento_ctrl2, 0, wx.EXPAND)
                
                # Status (somente leitura - será automatizado)
                status_ctrl2 = wx.TextCtrl(scroll, style=wx.TE_READONLY, size=(60, -1))
                status_ctrl2.SetValue("Pendente")
                self.status_pagamento_ctrls[mes2.lower()] = status_ctrl2
                meses_grid.Add(status_ctrl2, 0, wx.EXPAND)
            else:
                # Preencher espaços vazios se for ímpar
                for _ in range(4):
                    meses_grid.Add(wx.StaticText(scroll, label=""), 0)
        
        vencimentos_box.Add(meses_grid, 0, wx.ALL|wx.EXPAND, 10)
        scroll_sizer.Add(vencimentos_box, 0, wx.ALL|wx.EXPAND, 5)
        
        # Seção 4: Botões de ação
        btn_box = wx.StaticBoxSizer(wx.HORIZONTAL, scroll, "Ações")
        
        self.btn_novo_contrato = wx.Button(scroll, label="Novo Contrato")
        self.btn_salvar_contrato = wx.Button(scroll, label="Salvar Alterações")
        self.btn_editar_contrato = wx.Button(scroll, label="Editar Contrato")
        self.btn_limpar_contrato = wx.Button(scroll, label="Limpar")
        self.btn_excluir_contrato = wx.Button(scroll, label="Excluir Contrato")
        
        btn_box.Add(self.btn_novo_contrato, 0, wx.ALL, 5)
        btn_box.Add(self.btn_salvar_contrato, 0, wx.ALL, 5)
        btn_box.Add(self.btn_editar_contrato, 0, wx.ALL, 5)
        btn_box.Add(self.btn_limpar_contrato, 0, wx.ALL, 5)
        btn_box.Add(self.btn_excluir_contrato, 0, wx.ALL, 5)
        
        scroll_sizer.Add(btn_box, 0, wx.ALL|wx.CENTER, 5)
        
        # Seção 5: Lista de contratos existentes
        lista_box = wx.StaticBoxSizer(wx.VERTICAL, scroll, "Contratos Cadastrados")
        
        self.contratos_grid = wx.grid.Grid(scroll)
        self.contratos_grid.CreateGrid(0, 8)  # 8 colunas para contratos
        self.contratos_grid.SetMinSize((800, 300))  # Definir tamanho mínimo (largura, altura)
        self.contratos_grid.SetColLabelValue(0, "Matrícula")
        self.contratos_grid.SetColLabelValue(1, "Contrato")
        self.contratos_grid.SetColLabelValue(2, "Turma")
        self.contratos_grid.SetColLabelValue(3, "Mensalidade")
        self.contratos_grid.SetColLabelValue(4, "Desconto")
        self.contratos_grid.SetColLabelValue(5, "Valor Final")
        self.contratos_grid.SetColLabelValue(6, "1º Vencimento")
        self.contratos_grid.SetColLabelValue(7, "Status")
        
        # Ajustar largura das colunas
        self.contratos_grid.SetColSize(0, 80)
        self.contratos_grid.SetColSize(1, 80)
        self.contratos_grid.SetColSize(2, 100)
        self.contratos_grid.SetColSize(3, 100)
        self.contratos_grid.SetColSize(4, 80)
        self.contratos_grid.SetColSize(5, 100)
        self.contratos_grid.SetColSize(6, 100)
        self.contratos_grid.SetColSize(7, 80)
        
        lista_box.Add(self.contratos_grid, 1, wx.ALL|wx.EXPAND, 5)
        scroll_sizer.Add(lista_box, 2, wx.ALL|wx.EXPAND, 5)  # Aumentar proporção de 1 para 2
        
        # Configurar scroll
        scroll.SetSizer(scroll_sizer)
        scroll.SetScrollbars(20, 20, 50, 50)  # Configurar scrollbars
        scroll.FitInside()  # Ajustar o tamanho virtual
        main_sizer.Add(scroll, 1, wx.EXPAND)
        
        panel.SetSizer(main_sizer)
        return panel

    def limpar_filtro_contratos(self):
        """Remove o filtro e mostra todos os contratos"""
        self.atualizar_grid_contratos()

    def on_desconto_kill_focus(self, event):
        """Aplica máscara monetária ao campo desconto"""
        self.aplicar_mascara_monetaria(self.desconto_ctrl)
        # Recalcular valor final após mudança no desconto
        self.calcular_valor_final_contrato()
        event.Skip()

    def on_valor_final_kill_focus(self, event):
        """Aplica máscara monetária ao campo valor final"""
        self.aplicar_mascara_monetaria(self.valor_final_ctrl)
        event.Skip()
    
    def create_boletim_tab(self):
        panel = wx.Panel(self.notebook)
        sizer = wx.BoxSizer(wx.VERTICAL)
        
        # Título
        titulo = wx.StaticText(panel, label="Boletim Escolar")
        titulo_font = titulo.GetFont()
        titulo_font.SetPointSize(12)
        titulo_font.SetWeight(wx.FONTWEIGHT_BOLD)
        titulo.SetFont(titulo_font)
        sizer.Add(titulo, 0, wx.ALL|wx.CENTER, 10)
        
        # Informações do contrato selecionado
        info_contrato_box = wx.StaticBoxSizer(wx.HORIZONTAL, panel, "Contrato Selecionado")
        self.info_contrato_label = wx.StaticText(panel, label="Nenhum contrato selecionado")
        info_contrato_box.Add(self.info_contrato_label, 1, wx.ALL|wx.EXPAND, 5)
        sizer.Add(info_contrato_box, 0, wx.EXPAND|wx.ALL, 10)
        
        # Grid de notas dinâmico
        self.notas_box = wx.StaticBoxSizer(wx.VERTICAL, panel, "Notas por Matéria")
        
        # Placeholder para quando não há contrato selecionado
        self.placeholder_label = wx.StaticText(panel, label="Selecione um contrato na aba Contratual para visualizar as matérias")
        self.notas_box.Add(self.placeholder_label, 1, wx.ALL|wx.CENTER, 20)
        
        # Container para o grid de notas (será criado dinamicamente)
        self.notas_panel = wx.Panel(panel)
        self.notas_box.Add(self.notas_panel, 1, wx.ALL|wx.EXPAND, 5)
        self.notas_panel.Hide()  # Inicialmente oculto
        
        sizer.Add(self.notas_box, 1, wx.EXPAND|wx.ALL, 10)
        
        # Seção de médias e situação
        resultado_box = wx.StaticBoxSizer(wx.HORIZONTAL, panel, "Resultado Final")
        
        resultado_sizer = wx.FlexGridSizer(rows=2, cols=2, hgap=10, vgap=10)
        
        resultado_sizer.Add(wx.StaticText(panel, label="Média Geral:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.media_geral_ctrl = wx.TextCtrl(panel, style=wx.TE_READONLY)
        resultado_sizer.Add(self.media_geral_ctrl, 1, wx.EXPAND)
        
        resultado_sizer.Add(wx.StaticText(panel, label="Situação:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.situacao_ctrl = wx.TextCtrl(panel, style=wx.TE_READONLY)
        resultado_sizer.Add(self.situacao_ctrl, 1, wx.EXPAND)
        
        resultado_box.Add(resultado_sizer, 1, wx.ALL|wx.EXPAND, 10)
        
        # Botões
        btn_sizer = wx.BoxSizer(wx.HORIZONTAL)
        self.btn_calcular_medias = wx.Button(panel, label="Calcular Médias")
        self.btn_salvar_boletim = wx.Button(panel, label="Salvar Boletim")
        self.btn_imprimir_boletim = wx.Button(panel, label="Imprimir Boletim")
        
        btn_sizer.Add(self.btn_calcular_medias, 0, wx.ALL, 5)
        btn_sizer.Add(self.btn_salvar_boletim, 0, wx.ALL, 5)
        btn_sizer.Add(self.btn_imprimir_boletim, 0, wx.ALL, 5)
        
        # Binds
        self.btn_calcular_medias.Bind(wx.EVT_BUTTON, self.on_calcular_medias)
        self.btn_salvar_boletim.Bind(wx.EVT_BUTTON, self.on_salvar_boletim)
        self.btn_imprimir_boletim.Bind(wx.EVT_BUTTON, self.on_imprimir_boletim)
        
        # Adicionar ao sizer principal
        sizer.Add(resultado_box, 0, wx.EXPAND|wx.ALL, 10)
        sizer.Add(btn_sizer, 0, wx.CENTER|wx.ALL, 10)
        
        panel.SetSizer(sizer)
        
        # Inicializar variáveis
        self.notas_ctrls = {}
        self.contrato_atual = None
        
        return panel
        
    def bind_events(self):
        """Vincula eventos aos controles"""
        # Botões principais
        self.btn_novo.Bind(wx.EVT_BUTTON, self.on_novo)
        self.btn_editar.Bind(wx.EVT_BUTTON, self.on_editar)
        self.btn_excluir.Bind(wx.EVT_BUTTON, self.on_excluir)
        self.btn_salvar.Bind(wx.EVT_BUTTON, self.on_salvar)
        self.btn_cancelar.Bind(wx.EVT_BUTTON, self.on_cancelar)
        
        # Grid de alunos
        self.alunos_grid.Bind(wx.grid.EVT_GRID_SELECT_CELL, self.on_grid_select)
        
        # Busca
        self.search_ctrl.Bind(wx.EVT_TEXT, self.on_buscar)
        
        # Eventos da aba contratual
        self.contrato_tipo_ctrl.Bind(wx.EVT_CHOICE, self.on_contrato_selected)
        self.mensalidade_ctrl.Bind(wx.EVT_TEXT, self.on_calcular_valor_final)
        self.desconto_ctrl.Bind(wx.EVT_TEXT, self.on_calcular_valor_final)
        
        # Evento para o primeiro vencimento - perda de foco
        self.primeiro_vencimento_ctrl.Bind(wx.EVT_KILL_FOCUS, self.on_primeiro_vencimento_kill_focus)
        
        self.btn_novo_contrato.Bind(wx.EVT_BUTTON, self.on_novo_contrato)
        self.btn_salvar_contrato.Bind(wx.EVT_BUTTON, self.on_salvar_contrato)
        self.btn_editar_contrato.Bind(wx.EVT_BUTTON, self.on_editar_contrato)
        self.btn_limpar_contrato.Bind(wx.EVT_BUTTON, self.on_limpar_contrato)
        self.btn_excluir_contrato.Bind(wx.EVT_BUTTON, self.on_excluir_contrato)
        
        # Eventos do boletim
        self.btn_calcular_medias.Bind(wx.EVT_BUTTON, self.on_calcular_medias)
        self.btn_salvar_boletim.Bind(wx.EVT_BUTTON, self.on_salvar_boletim)
        self.btn_imprimir_boletim.Bind(wx.EVT_BUTTON, self.on_imprimir_boletim)
        
    def on_editar(self, event):
        """Inicia edição do aluno selecionado"""
        selected_row = self.alunos_grid.GetGridCursorRow()
        if selected_row >= 0 and selected_row < self.alunos_grid.GetNumberRows():
            matricula = self.alunos_grid.GetCellValue(selected_row, 0)
            if matricula:
                aluno_data = Aluno.buscar_por_matricula(matricula)
                
                if aluno_data:
                    self.modo_edicao = True
                    self.aluno_atual = aluno_data
                    self.carregar_dados_aluno(aluno_data)
                    
                    self.btn_novo.Enable(False)
                    self.btn_editar.Enable(False)
                    self.btn_excluir.Enable(False)
                    self.btn_salvar.Enable(True)
                    self.btn_cancelar.Enable(True)
                    
                    self.notebook.SetSelection(1)  # Mostra aba de cadastro
                    self.nome_ctrl.SetFocus()
                else:
                    wx.MessageBox("Aluno não encontrado!", "Erro", wx.OK | wx.ICON_ERROR)
            else:
                wx.MessageBox("Matrícula inválida!", "Erro", wx.OK | wx.ICON_ERROR)
        else:
            wx.MessageBox("Selecione um aluno para editar!", "Aviso", wx.OK | wx.ICON_WARNING)
            
    def on_excluir(self, event):
        """Exclui o aluno selecionado"""
        selected_row = self.alunos_grid.GetGridCursorRow()
        if selected_row >= 0 and selected_row < self.alunos_grid.GetNumberRows():
            matricula = self.alunos_grid.GetCellValue(selected_row, 0)
            nome = self.alunos_grid.GetCellValue(selected_row, 1)
            
            dlg = wx.MessageDialog(self, f"Deseja realmente excluir o aluno {nome}?", 
                                 "Confirmar Exclusão", wx.YES_NO | wx.ICON_QUESTION)
            
            if dlg.ShowModal() == wx.ID_YES:
                alunos = Aluno.carregar_todos()
                aluno_encontrado = None
                for aluno in alunos:
                    if aluno.matricula == matricula:
                        aluno_encontrado = aluno
                        break
                
                if aluno_encontrado and aluno_encontrado.excluir():
                    wx.MessageBox("Aluno excluído com sucesso!", "Sucesso", wx.OK | wx.ICON_INFORMATION)
                    self.carregar_alunos()
                    self.configurar_botoes_inicial()
                else:
                    wx.MessageBox("Erro ao excluir aluno!", "Erro", wx.OK | wx.ICON_ERROR)
            
            dlg.Destroy()
        else:
            wx.MessageBox("Selecione um aluno para excluir!", "Aviso", wx.OK | wx.ICON_WARNING)
            
    def on_salvar(self, event):
        """Salva o aluno"""
        if not self.validar_campos():
            return
        
        dados = self.coletar_dados()
        
        try:
            if self.modo_edicao and self.aluno_atual:
                # Atualizar aluno existente
                for key, value in dados.items():
                    setattr(self.aluno_atual, key, value)
                
                if self.aluno_atual.salvar():
                    wx.MessageBox("Aluno atualizado com sucesso!", "Sucesso", wx.OK | wx.ICON_INFORMATION)
                    self.carregar_alunos()
                    self.configurar_botoes_inicial()
                    self.limpar_campos()
                else:
                    wx.MessageBox("Erro ao atualizar aluno!", "Erro", wx.OK | wx.ICON_ERROR)
            else:
                # Criar novo aluno
                dados['matricula'] = self.gerar_matricula()
                aluno = Aluno.from_dict(dados)
                if aluno.salvar():
                    wx.MessageBox("Aluno cadastrado com sucesso!", "Sucesso", wx.OK | wx.ICON_INFORMATION)
                    self.carregar_alunos()
                    self.configurar_botoes_inicial()
                    self.limpar_campos()
                else:
                    wx.MessageBox("Erro ao cadastrar aluno!", "Erro", wx.OK | wx.ICON_ERROR)
        except Exception as e:
            wx.MessageBox(f"Erro ao salvar: {str(e)}", "Erro", wx.OK | wx.ICON_ERROR)
            
    def on_cancelar(self, event):
        """Cancela a operação atual"""
        self.configurar_botoes_inicial()
        self.limpar_campos()
        
    def on_buscar(self, event):
        """Busca alunos pelo texto digitado"""
        texto_busca = self.busca_ctrl.GetValue().strip().lower()
        
        if not texto_busca:
            self.carregar_alunos()
            return
        
        try:
            alunos = Aluno.carregar_todos()
            alunos_filtrados = []
            
            for aluno in alunos:
                if (texto_busca in aluno.nome.lower() or 
                    texto_busca in aluno.matricula.lower() or
                    texto_busca in (aluno.cpf or '').lower()):
                    alunos_filtrados.append(aluno)
            
            self.atualizar_grid(alunos_filtrados)
            
        except Exception as e:
            wx.MessageBox(f"Erro na busca: {e}", "Erro", wx.OK | wx.ICON_ERROR)
            
    def validar_campos(self):
        """Valida os campos obrigatórios"""
        if not self.nome_ctrl.GetValue().strip():
            wx.MessageBox("Nome é obrigatório!", "Erro", wx.OK | wx.ICON_ERROR)
            self.nome_ctrl.SetFocus()
            return False
        
        cpf = self.cpf_ctrl.GetValue().replace(".", "").replace("-", "")
        if not cpf or len(cpf) != 11:
            wx.MessageBox("CPF deve ter 11 dígitos!", "Erro", wx.OK | wx.ICON_ERROR)
            self.cpf_ctrl.SetFocus()
            return False
        
        if not self.validar_cpf(cpf):
            wx.MessageBox("CPF inválido!", "Erro", wx.OK | wx.ICON_ERROR)
            self.cpf_ctrl.SetFocus()
            return False
        
        return True
        
    def validar_cpf(self, cpf):
        """Valida CPF"""
        if len(cpf) != 11 or cpf == cpf[0] * 11:
            return False
        
        # Calcular primeiro dígito
        soma = sum(int(cpf[i]) * (10 - i) for i in range(9))
        resto = soma % 11
        digito1 = 0 if resto < 2 else 11 - resto
        
        # Calcular segundo dígito
        soma = sum(int(cpf[i]) * (11 - i) for i in range(10))
        resto = soma % 11
        digito2 = 0 if resto < 2 else 11 - resto
        
        return cpf[9] == str(digito1) and cpf[10] == str(digito2)
        
    def coletar_dados(self):
        """Coleta dados dos campos"""
        return {
            'nome': self.nome_ctrl.GetValue(),
            'cpf': self.cpf_ctrl.GetValue(),
            'rg': self.rg_ctrl.GetValue(),
            'orgao_expedidor': self.orgao_expedidor_ctrl.GetValue(),
            'nacionalidade': self.nacionalidade_ctrl.GetValue(),
            'aura': self.aura_ctrl.GetValue(),
            'titulo': self.titulo_ctrl.GetValue(),
            'nascimento': self.nascimento_ctrl.GetValue(),
            'idade': self.idade_ctrl.GetValue(),
            'sexo': self.sexo_ctrl.GetStringSelection(),
            'estado_civil': self.estado_civil_ctrl.GetStringSelection(),
            'telefone': self.telefone_ctrl.GetValue(),
            'email': self.email_ctrl.GetValue(),
            'cep': self.cep_ctrl.GetValue(),
            'endereco': self.endereco_ctrl.GetValue(),
            'numero': self.numero_ctrl.GetValue(),
            'complemento': self.complemento_ctrl.GetValue(),
            'bairro': self.bairro_ctrl.GetValue(),
            'cidade': self.cidade_ctrl.GetValue(),
            'estado': self.estado_ctrl.GetStringSelection(),
            'status': self.status_ctrl.GetStringSelection()
        }
        
    def gerar_matricula(self):
        """Gera matrícula única sequencial"""
        alunos = Aluno.carregar_todos()
        if alunos:
            # Extrair números das matrículas existentes (formato MAH0001)
            numeros_matriculas = []
            for aluno in alunos:
                if aluno.matricula and aluno.matricula.startswith('MAH'):
                    try:
                        numero = int(aluno.matricula[3:])  # Remove 'MAH' e converte para int
                        numeros_matriculas.append(numero)
                    except ValueError:
                        continue
            
            if numeros_matriculas:
                maior_numero = max(numeros_matriculas)
                novo_numero = maior_numero + 1
            else:
                novo_numero = 1
        else:
            novo_numero = 1
        
        return f"MAH{novo_numero:04d}"
        
    def configurar_botoes_inicial(self):
        """Configura estado inicial dos botões"""
        self.btn_novo.Enable(True)
        self.btn_editar.Enable(False)
        self.btn_excluir.Enable(False)
        self.btn_salvar.Enable(False)
        self.btn_cancelar.Enable(False)
        self.notebook.SetSelection(0)  # Mostra aba de consulta

    def atualizar_grid_contratos(self, matricula_filtro=None):
        """Atualiza a lista de contratos cadastrados, opcionalmente filtrada por matrícula"""
        if not hasattr(self, 'contratos_grid'):
            return
            
        # Limpar grid
        if self.contratos_grid.GetNumberRows() > 0:
            self.contratos_grid.DeleteRows(0, self.contratos_grid.GetNumberRows())
        
        try:
            # Carregar contratos do arquivo JSON
            contratos_file = 'data/contratos.json'
            if os.path.exists(contratos_file):
                with open(contratos_file, 'r', encoding='utf-8') as f:
                    contratos = json.load(f)
                
                # Filtrar contratos por matrícula se especificado
                if matricula_filtro:
                    contratos = [c for c in contratos if c.get('matricula', '') == matricula_filtro]
                
                # Adicionar linhas ao grid
                for i, contrato in enumerate(contratos):
                    self.contratos_grid.AppendRows(1)
                    self.contratos_grid.SetCellValue(i, 0, contrato.get('matricula', ''))
                    self.contratos_grid.SetCellValue(i, 1, contrato.get('contrato', ''))
                    self.contratos_grid.SetCellValue(i, 2, contrato.get('turma', ''))
                    self.contratos_grid.SetCellValue(i, 3, contrato.get('mensalidade', ''))
                    self.contratos_grid.SetCellValue(i, 4, contrato.get('desconto', ''))
                    self.contratos_grid.SetCellValue(i, 5, contrato.get('valor_final', ''))
                    self.contratos_grid.SetCellValue(i, 6, contrato.get('primeiro_vencimento', ''))
                    self.contratos_grid.SetCellValue(i, 7, "Ativo")
                    
        except Exception as e:
            wx.MessageBox(f"Erro ao carregar contratos: {e}", "Erro", wx.OK | wx.ICON_ERROR)

    def atualizar_grid(self, alunos=None):
        """Atualiza o grid com a lista de alunos"""
        try:
            if alunos is None:
                alunos = Aluno.carregar_todos()
                
            print(f"Atualizando grid com {len(alunos)} alunos")
            
            # Verificar se o grid existe
            if not hasattr(self, 'alunos_grid') or not self.alunos_grid:
                print("Erro: Grid de alunos não foi inicializado")
                return
            
            # Limpar grid
            if self.alunos_grid.GetNumberRows() > 0:
                self.alunos_grid.DeleteRows(0, self.alunos_grid.GetNumberRows())
            
            # Adicionar alunos
            for i, aluno in enumerate(alunos):
                try:
                    print(f"Adicionando aluno {i}: {aluno.nome}")
                    self.alunos_grid.AppendRows(1)
                    self.alunos_grid.SetCellValue(i, 0, aluno.matricula or "")
                    self.alunos_grid.SetCellValue(i, 1, aluno.nome or "")
                    self.alunos_grid.SetCellValue(i, 2, aluno.cpf or "")
                    self.alunos_grid.SetCellValue(i, 3, aluno.telefone or "")
                    # Usar status do aluno diretamente
                    status = getattr(aluno, 'status', 'Ativo')
                    self.alunos_grid.SetCellValue(i, 4, status)
                    
                    # Tornar células somente leitura
                    for col in range(5):
                        self.alunos_grid.SetReadOnly(i, col)
                        
                except Exception as e:
                    print(f"Erro ao adicionar aluno {i} ({aluno.nome}): {e}")
                    continue
                    
            print(f"Grid atualizado com {self.alunos_grid.GetNumberRows()} itens")
            self.alunos_grid.AutoSizeColumns()
                
        except Exception as e:
            wx.MessageBox(f"Erro ao atualizar lista de alunos: {e}", "Erro", wx.OK | wx.ICON_ERROR)
            
    def carregar_turmas(self):
        """Carrega as turmas disponíveis no ComboBox"""
        try:
            with open('data/turmas.json', 'r', encoding='utf-8') as f:
                turmas = json.load(f)
            
            # Limpar o ComboBox
            self.turma_ctrl.Clear()
            
            # Adicionar turmas com informação de vagas
            for turma in turmas:
                vagas_disponiveis = turma['max_alunos'] - len(turma.get('alunos', []))
                if vagas_disponiveis > 0:
                    texto_turma = f"{turma['nome']} ({vagas_disponiveis} vagas)"
                else:
                    texto_turma = f"{turma['nome']} (LOTADA)"
                
                self.turma_ctrl.Append(texto_turma, turma)
                
        except FileNotFoundError:
            wx.MessageBox("Arquivo de turmas não encontrado!", "Erro", wx.OK | wx.ICON_ERROR)
        except json.JSONDecodeError:
            wx.MessageBox("Erro ao ler arquivo de turmas!", "Erro", wx.OK | wx.ICON_ERROR)
    
    def on_turma_selected(self, event):
        """Evento quando uma turma é selecionada"""
        selection = self.turma_ctrl.GetSelection()
        if selection != wx.NOT_FOUND:
            turma_data = self.turma_ctrl.GetClientData(selection)
            
            # Verificar se a turma tem vagas
            vagas_disponiveis = turma_data['max_alunos'] - len(turma_data.get('alunos', []))
            
            if vagas_disponiveis <= 0:
                wx.MessageBox(
                    f"A turma {turma_data['nome']} está lotada!\n"
                    f"Máximo de alunos: {turma_data['max_alunos']}\n"
                    f"Alunos cadastrados: {len(turma_data.get('alunos', []))}\n\n"
                    "Não é possível cadastrar mais alunos nesta turma.",
                    "Turma Lotada",
                    wx.OK | wx.ICON_WARNING
                )
                # Limpar seleção
                self.turma_ctrl.SetSelection(wx.NOT_FOUND)
        
        event.Skip()
    
    def verificar_vaga_turma(self, nome_turma):
        """Verifica se uma turma específica tem vagas disponíveis"""
        try:
            with open('data/turmas.json', 'r', encoding='utf-8') as f:
                turmas = json.load(f)
            
            for turma in turmas:
                if turma['nome'] == nome_turma:
                    vagas_disponiveis = turma['max_alunos'] - len(turma.get('alunos', []))
                    return vagas_disponiveis > 0, vagas_disponiveis
            
            return False, 0
            
        except (FileNotFoundError, json.JSONDecodeError):
            return False, 0
    
    
    def carregar_dados_contrato(self, contrato):
        """Carrega dados do contrato nos campos"""
        try:
            self.contrato_matricula_ctrl.SetValue(contrato.get('matricula', ''))
            
            # Definir tipo de contrato
            tipo_contrato = contrato.get('contrato', '')
            choices = self.contrato_tipo_ctrl.GetStrings()
            if tipo_contrato in choices:
                self.contrato_tipo_ctrl.SetSelection(choices.index(tipo_contrato))
            
            self.mensalidade_ctrl.SetValue(str(contrato.get('mensalidade', '')))
            self.desconto_ctrl.SetValue(str(contrato.get('desconto', '0')))
            self.valor_final_ctrl.SetValue(str(contrato.get('valor_final', '')))
            self.primeiro_vencimento_ctrl.SetValue(contrato.get('primeiro_vencimento', ''))
            self.turma_ctrl.SetValue(contrato.get('turma', ''))
            
            # Sincronizar status do contrato com status do aluno
            status_contrato = contrato.get('status', 'Ativo')
            if status_contrato == 'Ativo':
                self.status_ctrl.SetSelection(0)
            else:
                self.status_ctrl.SetSelection(1)
            
        except Exception as e:
            wx.MessageBox(f"Erro ao carregar dados do contrato: {e}", "Erro", wx.OK | wx.ICON_ERROR)
    
    def carregar_boletim_contrato(self, boletim_data):
        """Carrega dados do boletim - compatível com sistema de controles dinâmicos"""
        try:
            # Se não há dados do boletim, não há nada para carregar
            if not boletim_data:
                return
                
            # Se há controles de notas criados dinamicamente, atualizar com os dados
            if hasattr(self, 'notas_ctrls') and self.notas_ctrls:
                for materia, dados_materia in boletim_data.items():
                    if materia in self.notas_ctrls:
                        controles = self.notas_ctrls[materia]
                        if 'nota' in controles:
                            controles['nota'].SetValue(str(dados_materia.get('nota', '')))
                        if 'presenca' in controles:
                            controles['presenca'].SetValue(str(dados_materia.get('presencas', '')))
                        if 'situacao' in controles:
                            controles['situacao'].SetValue(dados_materia.get('situacao', ''))
                            
        except Exception as e:
            wx.MessageBox(f"Erro ao carregar boletim: {e}", "Erro", wx.OK | wx.ICON_ERROR)
    
    def on_excluir_contrato(self, event):
        """Exclui o contrato selecionado"""
        try:
            if not self.contrato_atual_id:
                wx.MessageBox("Selecione um contrato para excluir.", "Aviso", wx.OK | wx.ICON_WARNING)
                return
            
            dlg = wx.MessageDialog(self, "Tem certeza que deseja excluir este contrato?", "Confirmar Exclusão", wx.YES_NO | wx.ICON_QUESTION)
            
            if dlg.ShowModal() == wx.ID_YES:
                contratos_file = 'data/contratos.json'
                contratos = []
                
                if os.path.exists(contratos_file):
                    with open(contratos_file, 'r', encoding='utf-8') as f:
                        contratos = json.load(f)
                
                # Marcar contrato como inativo ao invés de excluir
                for contrato in contratos:
                    if contrato.get('id') == self.contrato_atual_id:
                        contrato['ativo'] = False
                        break
                
                # Salvar alterações
                with open(contratos_file, 'w', encoding='utf-8') as f:
                    json.dump(contratos, f, indent=2, ensure_ascii=False)
                
                # Recarregar contratos do aluno
                if self.aluno_atual:
                    # self.carregar_contratos_aluno(self.aluno_atual.matricula) - Método removido
                    
                    # Limpar campos
                    self.limpar_campos_contrato()
                    self.contrato_atual_id = None
                    
                    wx.MessageBox("Contrato excluído com sucesso!", "Sucesso", wx.OK | wx.ICON_INFORMATION)
            
            dlg.Destroy()
            
        except Exception as e:
            wx.MessageBox(f"Erro ao excluir contrato: {e}", "Erro", wx.OK | wx.ICON_ERROR)
    
    def on_grid_select(self, event):
        """Evento de seleção no grid"""
        try:
            row = event.GetRow()
            if row >= 0:
                matricula = self.alunos_grid.GetCellValue(row, 0)
                
                # Carregar dados do aluno
                alunos = Aluno.carregar_todos()
                aluno_selecionado = None
                for aluno in alunos:
                    if aluno.matricula == matricula:
                        aluno_selecionado = aluno
                        break
                
                if aluno_selecionado:
                    self.aluno_selecionado = aluno_selecionado
                    self.carregar_dados_aluno(aluno_selecionado)
                    # self.carregar_contratos_aluno(matricula) - Método removido
                    
                    # Filtrar contratos cadastrados por matrícula do aluno selecionado
                    self.atualizar_grid_contratos(matricula)
                    
                    # Habilitar botões de edição e exclusão
                    self.btn_editar.Enable(True)
                    self.btn_excluir.Enable(True)
                    
        except Exception as e:
            wx.MessageBox(f"Erro ao selecionar aluno: {e}", "Erro", wx.OK | wx.ICON_ERROR)
        
        event.Skip()
            
    # Adicionar métodos restantes necessários para o funcionamento completo
    def carregar_alunos(self):
        """Carrega todos os alunos na grid de consulta"""
        try:
            alunos = Aluno.carregar_todos()
            
            if not alunos:
                if hasattr(self, 'alunos_list'):
                    self.alunos_list.DeleteAllItems()
                return
            
            self.atualizar_grid(alunos)
            
        except Exception as e:
            wx.MessageBox(f"Erro ao carregar lista de alunos: {e}", "Erro", wx.OK | wx.ICON_ERROR)
        
    def carregar_dados_aluno(self, aluno):
        """Carrega os dados do aluno selecionado nos campos"""
        try:
            self.aluno_atual = aluno
            
            # Dados pessoais
            self.matricula_ctrl.SetValue(aluno.matricula or '')
            self.contrato_matricula_ctrl.SetValue(aluno.matricula or '')
            self.nome_ctrl.SetValue(aluno.nome or '')
            self.cpf_ctrl.SetValue(aluno.cpf or '')
            self.rg_ctrl.SetValue(aluno.rg or '')
            self.orgao_expedidor_ctrl.SetValue(aluno.orgao_expedidor or '')
            self.aura_ctrl.SetValue(aluno.aura or '')
            self.titulo_ctrl.SetValue(aluno.titulo or '')
            self.nascimento_ctrl.SetValue(aluno.nascimento or '')
            
            # Calcular e definir idade
            if hasattr(aluno, 'idade'):
                self.idade_ctrl.SetValue(str(aluno.idade) or '')
            else:
                idade_calculada = aluno.calcular_idade()
                self.idade_ctrl.SetValue(str(idade_calculada) if idade_calculada else '')
            
            # ComboBoxes - seguir padrão do colaboradores_panel
            sexo = aluno.sexo or ''
            if sexo in ['Masculino', 'Feminino']:
                self.sexo_ctrl.SetValue(sexo)
                # Disparar manualmente o evento para popular o estado civil
                self.on_sexo_changed(None)
                
            estado_civil = aluno.estado_civil or ''
            if estado_civil:
                self.estado_civil_ctrl.SetValue(estado_civil)
            
            # Status
            if hasattr(aluno, 'status') and aluno.status:
                self.status_ctrl.SetValue(aluno.status)
            
            # Endereço
            self.endereco_ctrl.SetValue(aluno.endereco or '')
            self.numero_ctrl.SetValue(aluno.numero or '')
            self.complemento_ctrl.SetValue(aluno.complemento or '')
            self.bairro_ctrl.SetValue(aluno.bairro or '')
            self.cidade_ctrl.SetValue(aluno.cidade or '')
            self.cep_ctrl.SetValue(aluno.cep or '')
            
            # Estado
            estado = aluno.estado or ''
            if estado:
                self.estado_ctrl.SetValue(estado)
            
            # Contato
            self.telefone_ctrl.SetValue(aluno.telefone or '')
            self.email_ctrl.SetValue(aluno.email or '')
            
            # Nacionalidade
            self.nacionalidade_ctrl.SetValue(aluno.nacionalidade or '')
            
            # Carregar contratos e boletim
            # self.carregar_contratos_aluno(aluno.matricula) - Método removido
            self.carregar_boletim_contrato(aluno.boletim if hasattr(aluno, 'boletim') else {})
            
        except Exception as e:
            wx.MessageBox(f"Erro ao carregar dados do aluno: {e}", "Erro", wx.OK | wx.ICON_ERROR)
        
    def limpar_campos_contrato(self):
        """Limpa campos do contrato"""
        # Limpar a matrícula ao gerar novo contrato
        self.contrato_matricula_ctrl.SetValue("")  # Descomentado para limpar matrícula
        # Também limpar o campo de matrícula da aba Cadastro para evitar sincronização
        self.matricula_ctrl.SetValue("")
        self.contrato_tipo_ctrl.SetSelection(-1)
        self.mensalidade_ctrl.SetValue("")
        self.desconto_ctrl.SetValue("")
        self.valor_final_ctrl.SetValue("R$ 0,00")
        self.primeiro_vencimento_ctrl.SetValue("")
        self.turma_ctrl.SetSelection(wx.NOT_FOUND)
        
        # Limpar campos de vencimentos, pagamentos e status
        meses = ['1º', '2º', '3º', '4º', '5º', '6º', '7º', '8º', '9º', '10º', '11º', '12º']
        for mes in meses:
            mes_key = mes.lower()
            if mes_key in self.vencimentos_ctrls:
                self.vencimentos_ctrls[mes_key].SetValue("")
            if mes_key in self.pagamentos_ctrls:
                self.pagamentos_ctrls[mes_key].SetValue("")
            if mes_key in self.status_pagamento_ctrls:
                self.status_pagamento_ctrls[mes_key].SetValue("Pendente")
        
        self.contrato_atual_id = None
        
    def on_novo(self, event):
        """Inicia cadastro de novo aluno"""
        self.modo_edicao = False
        self.aluno_atual = None
        self.limpar_campos()
        
        self.btn_novo.Enable(False)
        self.btn_editar.Enable(False)
        self.btn_excluir.Enable(False)
        self.btn_salvar.Enable(True)
        self.btn_cancelar.Enable(True)
        
        self.notebook.SetSelection(1)  # Mostra aba de cadastro
        self.nome_ctrl.SetFocus()
        
    def on_contrato_selected(self, event):
        """Evento quando um contrato é selecionado"""
        try:
            contrato_selecionado = self.contrato_tipo_ctrl.GetStringSelection()
            if not contrato_selecionado:
                return
            
            # Carregar configurações
            with open('data/configuracoes.json', 'r', encoding='utf-8') as f:
                config = json.load(f)
            
            # Encontrar o contrato nas configurações
            contrato_info = None
            for cor, dados in config['contratos'].items():
                if contrato_selecionado.lower() == cor.lower():
                    contrato_info = dados
                    break
            
            if contrato_info:
                # Atualizar mensalidade
                self.mensalidade_ctrl.SetValue(contrato_info['valor'])
                
                # Calcular valor final com desconto
                self.calcular_valor_final_contrato()
                
                # Atualizar boletim com as matérias do contrato
                self.atualizar_boletim_por_contrato(contrato_selecionado, contrato_info)
                
        except Exception as e:
            wx.MessageBox(f"Erro ao carregar contrato: {e}", "Erro", wx.OK | wx.ICON_ERROR)
            
    def atualizar_boletim_por_contrato(self, contrato_nome, contrato_info):
        """Atualiza o boletim para mostrar apenas as matérias do contrato selecionado"""
        try:
            # Atualizar informação do contrato
            self.info_contrato_label.SetLabel(f"Contrato: {contrato_nome.title()} - {contrato_info['valor']}")
            
            # Coletar matérias e aulas do contrato
            materias_contrato = []
            for i in range(1, 4):  # materia1, materia2, materia3
                materia = contrato_info.get(f'materia{i}', '').strip()
                aulas = contrato_info.get(f'aulas{i}', 0)
                if materia and aulas > 0:
                    materias_contrato.append((materia, aulas))
            
            if not materias_contrato:
                # Se não há matérias, mostrar placeholder
                self.placeholder_label.SetLabel("Este contrato não possui matérias definidas")
                self.placeholder_label.Show()
                self.notas_panel.Hide()
                self.notas_box.Layout()
                return
            
            # Ocultar placeholder e mostrar grid
            self.placeholder_label.Hide()
            self.notas_panel.Show()
            
            # Limpar grid anterior
            self.notas_panel.DestroyChildren()
            
            # Criar novo grid
            notas_sizer = wx.BoxSizer(wx.VERTICAL)
            self.notas_grid = wx.FlexGridSizer(rows=0, cols=4, hgap=5, vgap=5)
            self.notas_grid.AddGrowableCol(0)
            
            # Cabeçalhos atualizados
            headers = ["Matéria (Aulas)", "Nota", "Presenças", "Situação"]
            for header in headers:
                label = wx.StaticText(self.notas_panel, label=header)
                label.SetFont(label.GetFont().Bold())
                self.notas_grid.Add(label, 0, wx.ALIGN_CENTER)
            
            # Resetar controles de notas
            self.notas_ctrls = {}
            self.aulas_por_materia = {}
            
            # Criar campos para cada matéria do contrato
            for materia, aulas in materias_contrato:
                # Nome da matéria com quantidade de aulas e cor branca
                materia_texto = f"{materia} ({aulas} aulas)"
                materia_label = wx.StaticText(self.notas_panel, label=materia_texto)
                materia_label.SetForegroundColour(wx.Colour(255, 255, 255))  # Cor branca
                self.notas_grid.Add(materia_label, 0, wx.ALIGN_CENTER_VERTICAL)
                
                # Armazenar quantidade de aulas para cálculos
                self.aulas_por_materia[materia] = aulas
                
                self.notas_ctrls[materia] = []
                
                # Campo Nota
                nota_ctrl = wx.TextCtrl(self.notas_panel, size=(80, -1))
                nota_ctrl.Bind(wx.EVT_TEXT, self.on_nota_changed)
                self.notas_ctrls[materia].append(nota_ctrl)
                self.notas_grid.Add(nota_ctrl, 0, wx.EXPAND)
                
                # Campo Presenças
                presenca_ctrl = wx.TextCtrl(self.notas_panel, size=(80, -1))
                presenca_ctrl.Bind(wx.EVT_TEXT, self.on_presenca_changed)
                self.notas_ctrls[materia].append(presenca_ctrl)
                self.notas_grid.Add(presenca_ctrl, 0, wx.EXPAND)
                
                # Campo Situação (somente leitura)
                situacao_ctrl = wx.TextCtrl(self.notas_panel, size=(100, -1), style=wx.TE_READONLY)
                self.notas_ctrls[materia].append(situacao_ctrl)
                self.notas_grid.Add(situacao_ctrl, 0, wx.EXPAND)
            
            notas_sizer.Add(self.notas_grid, 1, wx.ALL|wx.EXPAND, 5)
            self.notas_panel.SetSizer(notas_sizer)
            
            # Atualizar layout
            self.notas_box.Layout()
            self.contrato_atual = contrato_nome
            
        except Exception as e:
            wx.MessageBox(f"Erro ao atualizar boletim: {e}", "Erro", wx.OK | wx.ICON_ERROR)
            
    def on_nota_changed(self, event):
        """Evento quando uma nota é alterada"""
        ctrl = event.GetEventObject()
        for materia, ctrls in self.notas_ctrls.items():
            if ctrl == ctrls[0]:  # Campo de nota
                self.calcular_situacao_materia(materia)
                break
        
        # Calcular situação geral
        self.calcular_situacao_geral()
        event.Skip()
        
    def on_presenca_changed(self, event):
        """Evento quando presença é alterada"""
        ctrl = event.GetEventObject()
        for materia, ctrls in self.notas_ctrls.items():
            if ctrl == ctrls[1]:  # Campo de presença
                self.calcular_situacao_materia(materia)
                break
        
        # Calcular situação geral
        self.calcular_situacao_geral()
        event.Skip()
        
    def calcular_situacao_materia(self, materia):
        """Calcula a situação de uma matéria baseada em nota e presença"""
        try:
            ctrls = self.notas_ctrls[materia]
            
            # Obter nota
            try:
                nota = float(ctrls[0].GetValue() or 0)
            except ValueError:
                nota = 0
            
            # Obter presença
            try:
                presenca = int(ctrls[1].GetValue() or 0)
            except ValueError:
                presenca = 0
            
            # Obter quantidade de aulas da matéria
            total_aulas = self.aulas_por_materia.get(materia, 0)
            
            # Calcular situação
            aprovado_nota = nota >= 7.0
            aprovado_presenca = presenca >= (total_aulas / 2) if total_aulas > 0 else True
            
            if aprovado_nota and aprovado_presenca:
                situacao = "Aprovado"
                cor = wx.Colour(0, 128, 0)  # Verde
            else:
                situacao = "Reprovado"
                cor = wx.Colour(255, 0, 0)  # Vermelho
            
            # Atualizar campo de situação
            ctrls[2].SetValue(situacao)
            ctrls[2].SetForegroundColour(cor)
            
        except Exception as e:
            print(f"Erro ao calcular situação da matéria {materia}: {e}")
            
    def calcular_situacao_geral(self):
        """Calcula a situação geral do aluno"""
        try:
            situacoes = []
            notas = []
            
            for materia, ctrls in self.notas_ctrls.items():
                situacao = ctrls[2].GetValue()
                if situacao:
                    situacoes.append(situacao)
                
                try:
                    nota = float(ctrls[0].GetValue() or 0)
                    notas.append(nota)
                except ValueError:
                    continue
            
            if situacoes:
                # Se alguma matéria está reprovada, situação geral é reprovado
                if "Reprovado" in situacoes:
                    situacao_geral = "Reprovado"
                    cor = wx.Colour(255, 0, 0)  # Vermelho
                else:
                    situacao_geral = "Aprovado"
                    cor = wx.Colour(0, 128, 0)  # Verde
                
                self.situacao_ctrl.SetValue(situacao_geral)
                self.situacao_ctrl.SetForegroundColour(cor)
            
            # Calcular média geral
            if notas:
                media_geral = sum(notas) / len(notas)
                self.media_geral_ctrl.SetValue(f"{media_geral:.1f}")
            else:
                self.media_geral_ctrl.SetValue("")
                
        except Exception as e:
            print(f"Erro ao calcular situação geral: {e}")
            
    def on_calcular_medias(self, event):
        """Calcula todas as médias"""
        for materia in self.notas_ctrls.keys():
            self.calcular_situacao_materia(materia)
        self.calcular_situacao_geral()
            
    def on_calcular_media(self, event):
        """Calcular média do boletim"""
        try:
            mensalidade_str = self.mensalidade_ctrl.GetValue().replace(',', '.')
            desconto_str = self.desconto_ctrl.GetValue().replace(',', '.')
            
            mensalidade = float(mensalidade_str) if mensalidade_str else 0.0
            desconto = float(desconto_str) if desconto_str else 0.0
            
            valor_final = mensalidade - desconto
            
            # Garantir que o valor final não seja negativo
            if valor_final < 0:
                valor_final = 0.0
            
            self.valor_final_ctrl.SetValue(f"{valor_final:.2f}")
            
        except ValueError:
            # Se houver erro na conversão, limpar o campo valor final
            self.valor_final_ctrl.SetValue("0.00")
    
    def on_salvar_boletim(self, event):
        """Salva as alterações do contrato em data/contratos.json"""
        if not self.validar_campos_contrato():
            return
            
        try:
            # Coletar dados do contrato
            contrato_data = {
                'matricula': self.contrato_matricula_ctrl.GetValue(),
                'contrato': self.contrato_tipo_ctrl.GetStringSelection(),
                'turma': self.turma_ctrl.GetValue() if hasattr(self, 'turma_ctrl') else "",
                'mensalidade': self.mensalidade_ctrl.GetValue(),
                'desconto': self.desconto_ctrl.GetValue(),
                'valor_final': self.valor_final_ctrl.GetValue(),
                'primeiro_vencimento': self.primeiro_vencimento_ctrl.GetValue(),
                'data_criacao': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'id': str(uuid.uuid4())
            }
            
            # Coletar dados de vencimentos e pagamentos
            vencimentos_data = {}
            pagamentos_data = {}
            status_pagamentos_data = {}
            
            meses = ['1º', '2º', '3º', '4º', '5º', '6º', '7º', '8º', '9º', '10º', '11º', '12º']
            for mes in meses:
                mes_key = mes.lower()
                if mes_key in self.vencimentos_ctrls:
                    vencimentos_data[mes] = self.vencimentos_ctrls[mes_key].GetValue()
                if mes_key in self.pagamentos_ctrls:
                    pagamentos_data[mes] = self.pagamentos_ctrls[mes_key].GetValue()
                if mes_key in self.status_pagamento_ctrls:
                    status_pagamentos_data[mes] = self.status_pagamento_ctrls[mes_key].GetValue()
            
            contrato_data['vencimentos'] = vencimentos_data
            contrato_data['pagamentos'] = pagamentos_data
            contrato_data['status_pagamentos'] = status_pagamentos_data
            
            # Coletar dados do boletim se existirem
            if hasattr(self, 'notas_ctrls') and self.notas_ctrls:
                boletim_data = {}
                for materia, controles in self.notas_ctrls.items():
                    if len(controles) >= 3:  # nota, presença, situação
                        boletim_data[materia] = {
                            'nota': controles[0].GetValue(),  # Campo de nota
                            'presencas': controles[1].GetValue(),  # Campo de presenças
                            'situacao': controles[2].GetValue()  # Campo de situação
                        }
                contrato_data['boletim'] = boletim_data
                
                # Adicionar informações gerais do boletim se existirem
                if hasattr(self, 'media_geral_ctrl'):
                    contrato_data['media_geral'] = getattr(self.media_geral_ctrl, 'GetValue', lambda: '')() 
                if hasattr(self, 'situacao_geral_ctrl'):
                    contrato_data['situacao_geral'] = getattr(self.situacao_geral_ctrl, 'GetValue', lambda: '')()            
            
            # Carregar contratos existentes
            contratos_file = 'data/contratos.json'
            if os.path.exists(contratos_file):
                with open(contratos_file, 'r', encoding='utf-8') as f:
                    contratos = json.load(f)
            else:
                contratos = []
            
            # Se estiver editando, atualizar contrato existente
            if hasattr(self, 'contrato_atual_id') and self.contrato_atual_id:
                for i, contrato in enumerate(contratos):
                    if contrato.get('id') == self.contrato_atual_id:
                        contratos[i] = contrato_data
                        break
            else:
                # Se for novo contrato, adicionar à lista
                contratos.append(contrato_data)
            
            with open(contratos_file, 'w', encoding='utf-8') as f:
                json.dump(contratos, f, indent=2, ensure_ascii=False)
            
            # Atualizar quantidade de alunos na turma se uma turma foi especificada
            turma_nome = contrato_data.get('turma', '').strip()
            matricula = contrato_data['matricula']
            
            # Se estiver editando um contrato existente, verificar se houve mudança de turma
            if hasattr(self, 'contrato_atual_id') and self.contrato_atual_id:
                # Buscar o contrato anterior para verificar se havia uma turma diferente
                contrato_anterior = None
                for contrato in contratos:
                    if contrato.get('id') == self.contrato_atual_id:
                        contrato_anterior = contrato
                        break
                
                if contrato_anterior:
                    turma_anterior = contrato_anterior.get('turma', '').strip()
                    if turma_anterior and turma_anterior != turma_nome:
                        # Remover aluno da turma anterior
                        self.remover_aluno_da_turma(turma_anterior, matricula)
            
            if turma_nome:
                self.atualizar_quantidade_alunos_turma(turma_nome, matricula)
            
            wx.MessageBox("Contrato salvo com sucesso!", "Sucesso", wx.OK | wx.ICON_INFORMATION)
            
            # Limpar campos após salvar
            self.limpar_campos_contrato()
            
            # Recarregar contratos se necessário
            if hasattr(self, 'aluno_atual') and self.aluno_atual:
                self.atualizar_grid_contratos(self.aluno_atual.matricula)
            
        except Exception as e:
            wx.MessageBox(f"Erro ao salvar contrato: {e}", "Erro", wx.OK | wx.ICON_ERROR)
        
    def on_imprimir_boletim(self, event):
        """Imprime o boletim"""
        wx.MessageBox("Funcionalidade de impressão será implementada!", "Info", wx.OK | wx.ICON_INFORMATION)
    
    def limpar_campos(self):
        """Limpa todos os campos"""
        # Campos pessoais
        self.nome_ctrl.SetValue("")
        self.cpf_ctrl.SetValue("")
        self.rg_ctrl.SetValue("")
        self.orgao_expedidor_ctrl.SetValue("")
        self.nacionalidade_ctrl.SetValue("")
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
        self.status_ctrl.SetSelection(0)
        self.aura_ctrl.SetValue("")  # Corrigido: usar SetValue para TextCtrl
        self.titulo_ctrl.SetValue("")
        self.nacionalidade_ctrl.SetValue("")
        
        # Campos contratuais
        self.limpar_campos_contrato()

    def aplicar_mascara_monetaria(self, ctrl):
        """Aplica máscara monetária"""
        valor = ctrl.GetValue().replace('R$ ', '').replace('.', '').replace(',', '.')
        try:
            valor_float = float(valor)
            valor_formatado = f"R$ {valor_float:,.2f}".replace(',', 'X').replace('.', ',').replace('X', '.')
            ctrl.SetValue(valor_formatado)
        except ValueError:
            pass
        
    def calcular_valor_final_contrato(self):
        """Calcula o valor final do contrato (mensalidade - desconto)"""
        try:
            # Obter valores dos campos
            mensalidade_str = self.mensalidade_ctrl.GetValue().replace("R$ ", "").strip()
            desconto_str = self.desconto_ctrl.GetValue().replace("R$ ", "").strip()
            
            # Converter mensalidade
            if mensalidade_str:
                # Substitui vírgula por ponto para conversão
                mensalidade_str = mensalidade_str.replace(",", ".")
                mensalidade = float(mensalidade_str)
            else:
                mensalidade = 0.0
                
            # Converter desconto
            if desconto_str:
                # Substitui vírgula por ponto para conversão
                desconto_str = desconto_str.replace(",", ".")
                desconto = float(desconto_str)
            else:
                desconto = 0.0
            
            # Calcular valor final
            valor_final = max(0, mensalidade - desconto)
            
            # Formatar no padrão brasileiro com R$ e vírgula
            valor_formatado = f"R$ {valor_final:.2f}".replace(".", ",")
            self.valor_final_ctrl.SetValue(valor_formatado)
            
        except ValueError as e:
            print(f"Erro na conversão: {e}")
            self.valor_final_ctrl.SetValue("R$ 0,00")
    
    def on_calcular_valor_final(self, event):
        """Evento quando mensalidade ou desconto são alterados"""
        self.calcular_valor_final_contrato()
        event.Skip()

    def on_pagamento_changed(self, event, mes):
        """Evento chamado quando uma data de pagamento é alterada"""
        self.atualizar_status_pagamento(mes)
        event.Skip()
    
    def atualizar_status_pagamento(self, mes):
        """Atualiza o status de pagamento baseado nas datas"""
        try:
            data_vencimento_str = self.vencimentos_ctrls[mes].GetValue().strip()
            data_pagamento_str = self.pagamentos_ctrls[mes].GetValue().strip()
            
            # Se não há data de vencimento, manter pendente
            if not data_vencimento_str or data_vencimento_str == "":
                self.status_pagamento_ctrls[mes].SetValue("Pendente")
                self.status_pagamento_ctrls[mes].SetBackgroundColour(wx.Colour(255, 165, 0))  # Laranja
                return
            
            # Se há data de pagamento preenchida, status é "Pago"
            if data_pagamento_str and data_pagamento_str != "  /  /    " and len(data_pagamento_str) == 10:
                try:
                    # Validar se a data de pagamento é válida
                    datetime.strptime(data_pagamento_str, "%d/%m/%Y")
                    self.status_pagamento_ctrls[mes].SetValue("Pago")
                    self.status_pagamento_ctrls[mes].SetBackgroundColour(wx.Colour(0, 255, 0))  # Verde
                    return
                except ValueError:
                    pass  # Data inválida, continuar com lógica normal
            
            # Se não há data de pagamento, verificar se está atrasado
            try:
                data_vencimento = datetime.strptime(data_vencimento_str, "%d/%m/%Y")
                data_atual = datetime.now()
                
                if data_vencimento.date() < data_atual.date():
                    self.status_pagamento_ctrls[mes].SetValue("Atrasado")
                    self.status_pagamento_ctrls[mes].SetBackgroundColour(wx.Colour(255, 0, 0))  # Vermelho
                else:
                    self.status_pagamento_ctrls[mes].SetValue("Pendente")
                    self.status_pagamento_ctrls[mes].SetBackgroundColour(wx.Colour(255, 165, 0))  # Laranja
            except ValueError:
                self.status_pagamento_ctrls[mes].SetValue("Pendente")
                self.status_pagamento_ctrls[mes].SetBackgroundColour(wx.Colour(255, 165, 0))  # Laranja
                
            # Atualizar a exibição do controle
            self.status_pagamento_ctrls[mes].Refresh()
                
        except Exception as e:
            print(f"Erro ao atualizar status do mês {mes}: {e}")
    
    def atualizar_todos_status_pagamentos(self):
        """Atualiza o status de todos os meses"""
        meses = ['1º', '2º', '3º', '4º', '5º', '6º', '7º', '8º', '9º', '10º', '11º', '12º']
        for mes in meses:
            mes_key = mes.lower()
            if mes_key in self.status_pagamento_ctrls:
                self.atualizar_status_pagamento(mes_key)
    
    def on_novo_contrato(self, event):
        """Limpa os campos para criar um novo contrato"""
        self.limpar_campos_contrato()
    
    def atualizar_quantidade_alunos_turma(self, turma_nome_completo, matricula_aluno):
        """Atualiza a quantidade de alunos na turma especificada"""
        try:
            # Extrair apenas o nome da turma (remover informações de vagas)
            turma_nome = turma_nome_completo.split(' (')[0].strip()
            
            # Carregar turmas existentes
            turmas_file = 'data/turmas.json'
            if not os.path.exists(turmas_file):
                return
                
            with open(turmas_file, 'r', encoding='utf-8') as f:
                turmas = json.load(f)
            
            # Encontrar a turma correspondente
            turma_encontrada = None
            for turma in turmas:
                if turma.get('nome') == turma_nome or turma.get('id_turma') == turma_nome:
                    turma_encontrada = turma
                    break
            
            if turma_encontrada:
                # Verificar se o aluno já está na lista
                if 'alunos' not in turma_encontrada:
                    turma_encontrada['alunos'] = []
                
                if matricula_aluno not in turma_encontrada['alunos']:
                    # Verificar se há vagas disponíveis
                    max_alunos = turma_encontrada.get('max_alunos', 0)
                    alunos_atuais = len(turma_encontrada['alunos'])
                    
                    if alunos_atuais < max_alunos:
                        turma_encontrada['alunos'].append(matricula_aluno)
                        
                        # Salvar as alterações
                        with open(turmas_file, 'w', encoding='utf-8') as f:
                            json.dump(turmas, f, indent=2, ensure_ascii=False)
                        
                        print(f"Aluno {matricula_aluno} adicionado à turma {turma_nome}")
                    else:
                        wx.MessageBox(f"A turma {turma_nome} já está com o número máximo de alunos ({max_alunos})!", 
                                    "Aviso", wx.OK | wx.ICON_WARNING)
                else:
                    print(f"Aluno {matricula_aluno} já está na turma {turma_nome}")
            else:
                print(f"Turma {turma_nome} não encontrada")
                
        except Exception as e:
            print(f"Erro ao atualizar quantidade de alunos na turma: {e}")

    def remover_aluno_da_turma(self, turma_nome_completo, matricula_aluno):
        """Remove um aluno da turma especificada"""
        try:
            # Extrair apenas o nome da turma (remover informações de vagas)
            turma_nome = turma_nome_completo.split(' (')[0].strip()
            
            # Carregar turmas existentes
            turmas_file = 'data/turmas.json'
            if not os.path.exists(turmas_file):
                return
                
            with open(turmas_file, 'r', encoding='utf-8') as f:
                turmas = json.load(f)
            
            # Encontrar a turma correspondente
            for turma in turmas:
                if turma.get('nome') == turma_nome or turma.get('id_turma') == turma_nome:
                    if 'alunos' in turma and matricula_aluno in turma['alunos']:
                        turma['alunos'].remove(matricula_aluno)
                        
                        # Salvar as alterações
                        with open(turmas_file, 'w', encoding='utf-8') as f:
                            json.dump(turmas, f, indent=2, ensure_ascii=False)
                        
                        print(f"Aluno {matricula_aluno} removido da turma {turma_nome}")
                    break
                    
        except Exception as e:
            print(f"Erro ao remover aluno da turma: {e}")

    def on_salvar_contrato(self, event):
        """Salva as alterações do contrato em data/contratos.json"""
        if not self.validar_campos_contrato():
            return
            
        try:
            # Coletar dados do contrato
            contrato_data = {
                'matricula': self.contrato_matricula_ctrl.GetValue(),
                'contrato': self.contrato_tipo_ctrl.GetStringSelection(),
                'turma': self.turma_ctrl.GetValue() if hasattr(self, 'turma_ctrl') else "",
                'mensalidade': self.mensalidade_ctrl.GetValue(),
                'desconto': self.desconto_ctrl.GetValue(),
                'valor_final': self.valor_final_ctrl.GetValue(),
                'primeiro_vencimento': self.primeiro_vencimento_ctrl.GetValue(),
                'data_criacao': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'id': str(uuid.uuid4())
            }
            
            # Coletar dados de vencimentos e pagamentos
            vencimentos_data = {}
            pagamentos_data = {}
            status_pagamentos_data = {}
            
            meses = ['1º', '2º', '3º', '4º', '5º', '6º', '7º', '8º', '9º', '10º', '11º', '12º']
            for mes in meses:
                mes_key = mes.lower()
                if mes_key in self.vencimentos_ctrls:
                    vencimentos_data[mes] = self.vencimentos_ctrls[mes_key].GetValue()
                if mes_key in self.pagamentos_ctrls:
                    pagamentos_data[mes] = self.pagamentos_ctrls[mes_key].GetValue()
                if mes_key in self.status_pagamento_ctrls:
                    status_pagamentos_data[mes] = self.status_pagamento_ctrls[mes_key].GetValue()
            
            contrato_data['vencimentos'] = vencimentos_data
            contrato_data['pagamentos'] = pagamentos_data
            contrato_data['status_pagamentos'] = status_pagamentos_data
            
            # Coletar dados do boletim se existirem
            if hasattr(self, 'notas_ctrls') and self.notas_ctrls:
                boletim_data = {}
                for materia, controles in self.notas_ctrls.items():
                    if len(controles) >= 3:  # nota, presença, situação
                        boletim_data[materia] = {
                            'nota': controles[0].GetValue(),  # Campo de nota
                            'presencas': controles[1].GetValue(),  # Campo de presenças
                            'situacao': controles[2].GetValue()  # Campo de situação
                        }
                contrato_data['boletim'] = boletim_data
                
                # Adicionar informações gerais do boletim se existirem
                if hasattr(self, 'media_geral_ctrl'):
                    contrato_data['media_geral'] = getattr(self.media_geral_ctrl, 'GetValue', lambda: '')() 
                if hasattr(self, 'situacao_geral_ctrl'):
                    contrato_data['situacao_geral'] = getattr(self.situacao_geral_ctrl, 'GetValue', lambda: '')()            
            
            # Carregar contratos existentes
            contratos_file = 'data/contratos.json'
            if os.path.exists(contratos_file):
                with open(contratos_file, 'r', encoding='utf-8') as f:
                    contratos = json.load(f)
            else:
                contratos = []
            
            # Se estiver editando, atualizar contrato existente
            if hasattr(self, 'contrato_atual_id') and self.contrato_atual_id:
                for i, contrato in enumerate(contratos):
                    if contrato.get('id') == self.contrato_atual_id:
                        contratos[i] = contrato_data
                        break
            else:
                # Se for novo contrato, adicionar à lista
                contratos.append(contrato_data)
            
            with open(contratos_file, 'w', encoding='utf-8') as f:
                json.dump(contratos, f, indent=2, ensure_ascii=False)
            
            # Atualizar grid de contratos mantendo o filtro pela matrícula atual
            matricula_atual = self.contrato_matricula_ctrl.GetValue()
            self.atualizar_grid_contratos(matricula_atual)
            
            # Atualizar quantidade de alunos na turma
            turma_selecionada = self.turma_ctrl.GetValue() if hasattr(self, 'turma_ctrl') else ""
            if turma_selecionada:
                self.atualizar_quantidade_alunos_turma(turma_selecionada, matricula_atual)
            
            wx.MessageBox("Contrato salvo com sucesso! Todos os dados de vencimentos, pagamentos e boletim foram incluídos.", "Sucesso", wx.OK | wx.ICON_INFORMATION)
            self.limpar_campos_contrato()
            
        except Exception as e:
            wx.MessageBox(f"Erro ao salvar contrato: {e}", "Erro", wx.OK | wx.ICON_ERROR)
    
    def on_editar_contrato(self, event):
        """Edita o contrato selecionado na lista"""
        if not hasattr(self, 'aluno_atual') or not self.aluno_atual:
            wx.MessageBox("Selecione um aluno primeiro!", "Aviso", wx.OK | wx.ICON_WARNING)
            return
        
        selected_row = self.contratos_grid.GetGridCursorRow()
        if selected_row == -1 or selected_row >= self.contratos_grid.GetNumberRows():
            wx.MessageBox("Selecione um contrato para editar!", "Aviso", wx.OK | wx.ICON_WARNING)
            return
        
        # Carregar dados do contrato selecionado nos campos
        try:
            matricula = self.contratos_grid.GetCellValue(selected_row, 0)
            contrato_nome = self.contratos_grid.GetCellValue(selected_row, 1)
            
            # Carregar dados completos do arquivo JSON
            contratos_file = 'data/contratos.json'
            if os.path.exists(contratos_file):
                with open(contratos_file, 'r', encoding='utf-8') as f:
                    contratos = json.load(f)
                
                # Encontrar o contrato específico
                contrato_completo = None
                for contrato in contratos:
                    if (contrato.get('matricula') == matricula and 
                        contrato.get('contrato', '').lower() == contrato_nome.lower()):
                        contrato_completo = contrato
                        break
                
                if contrato_completo:
                    # Preencher campos básicos do contrato
                    self.contrato_matricula_ctrl.SetValue(contrato_completo.get('matricula', ''))
                    
                    # Selecionar contrato no choice
                    contrato_tipo = contrato_completo.get('contrato', '')
                    for i in range(self.contrato_tipo_ctrl.GetCount()):
                        if self.contrato_tipo_ctrl.GetString(i).lower() == contrato_tipo.lower():
                            self.contrato_tipo_ctrl.SetSelection(i)
                            break
                    
                    self.mensalidade_ctrl.SetValue(contrato_completo.get('mensalidade', ''))
                    self.desconto_ctrl.SetValue(contrato_completo.get('desconto', ''))
                    self.valor_final_ctrl.SetValue(contrato_completo.get('valor_final', ''))
                    self.primeiro_vencimento_ctrl.SetValue(contrato_completo.get('primeiro_vencimento', ''))
                    
                    if hasattr(self, 'turma_ctrl'):
                        self.turma_ctrl.SetValue(contrato_completo.get('turma', ''))
                    
                    # Carregar dados de vencimentos e pagamentos
                    vencimentos_data = contrato_completo.get('vencimentos', {})
                    pagamentos_data = contrato_completo.get('pagamentos', {})
                    status_pagamentos_data = contrato_completo.get('status_pagamentos', {})
                    
                    meses = ['1º', '2º', '3º', '4º', '5º', '6º', '7º', '8º', '9º', '10º', '11º', '12º']
                    for mes in meses:
                        mes_key = mes.lower()
                        if mes_key in self.vencimentos_ctrls and mes in vencimentos_data:
                            self.vencimentos_ctrls[mes_key].SetValue(vencimentos_data[mes])
                        if mes_key in self.pagamentos_ctrls and mes in pagamentos_data:
                            self.pagamentos_ctrls[mes_key].SetValue(pagamentos_data[mes])
                        if mes_key in self.status_pagamento_ctrls and mes in status_pagamentos_data:
                            self.status_pagamento_ctrls[mes_key].SetValue(status_pagamentos_data[mes])
                    
                    # Carregar dados do boletim se existirem
                    boletim_data = contrato_completo.get('boletim', {})
                    if boletim_data and hasattr(self, 'notas_ctrls') and self.notas_ctrls:
                        for materia, dados_materia in boletim_data.items():
                            if materia in self.notas_ctrls and len(self.notas_ctrls[materia]) >= 3:
                                controles = self.notas_ctrls[materia]
                                controles[0].SetValue(str(dados_materia.get('nota', '')))  # Nota
                                controles[1].SetValue(str(dados_materia.get('presencas', '')))  # Presenças
                                controles[2].SetValue(dados_materia.get('situacao', ''))  # Situação
                    
                    # Definir ID do contrato atual para edição
                    self.contrato_atual_id = contrato_completo.get('id', '')
                    
                    # Atualizar boletim se há dados de contrato
                    if contrato_tipo:
                        # Buscar informações reais do contrato nas configurações
                        try:
                            with open('data/configuracoes.json', 'r', encoding='utf-8') as f:
                                config = json.load(f)
                            
                            contrato_info = config.get('contratos', {}).get(contrato_tipo.lower(), {})
                            if contrato_info:
                                self.atualizar_boletim_por_contrato(contrato_tipo, contrato_info)
                                
                                # Carregar dados do boletim se existirem após criar os controles
                                boletim_data = contrato_completo.get('boletim', {})
                                if boletim_data and hasattr(self, 'notas_ctrls') and self.notas_ctrls:
                                    for materia, dados_materia in boletim_data.items():
                                        if materia in self.notas_ctrls and len(self.notas_ctrls[materia]) >= 3:
                                            controles = self.notas_ctrls[materia]
                                            controles[0].SetValue(str(dados_materia.get('nota', '')))  # Nota
                                            controles[1].SetValue(str(dados_materia.get('presencas', '')))  # Presenças
                                            controles[2].SetValue(dados_materia.get('situacao', ''))  # Situação
                        except Exception as e:
                            print(f"Erro ao carregar configurações do contrato: {e}")
                    
                    wx.MessageBox("Dados do contrato carregados com sucesso!", "Sucesso", wx.OK | wx.ICON_INFORMATION)
                else:
                    # Fallback para dados básicos do grid se não encontrar no JSON
                    turma = self.contratos_grid.GetCellValue(selected_row, 2)
                    mensalidade = self.contratos_grid.GetCellValue(selected_row, 3)
                    desconto = self.contratos_grid.GetCellValue(selected_row, 4)
                    valor_final = self.contratos_grid.GetCellValue(selected_row, 5)
                    primeiro_vencimento = self.contratos_grid.GetCellValue(selected_row, 6)
                    
                    # Preencher campos básicos
                    self.contrato_matricula_ctrl.SetValue(matricula)
                    
                    # Selecionar contrato no choice
                    for i in range(self.contrato_tipo_ctrl.GetCount()):
                        if self.contrato_tipo_ctrl.GetString(i).lower() == contrato_nome.lower():
                            self.contrato_tipo_ctrl.SetSelection(i)
                            break
                    
                    self.mensalidade_ctrl.SetValue(mensalidade)
                    self.desconto_ctrl.SetValue(desconto)
                    self.valor_final_ctrl.SetValue(valor_final)
                    self.primeiro_vencimento_ctrl.SetValue(primeiro_vencimento)
                    
                    wx.MessageBox("Dados básicos carregados. Dados completos não encontrados no arquivo.", "Aviso", wx.OK | wx.ICON_WARNING)
            else:
                wx.MessageBox("Arquivo de contratos não encontrado!", "Erro", wx.OK | wx.ICON_ERROR)
                
        except Exception as e:
            wx.MessageBox(f"Erro ao carregar dados do contrato: {e}", "Erro", wx.OK | wx.ICON_ERROR)
    
    def on_limpar_contrato(self, event):
        """Limpa os campos do contrato"""
        self.limpar_campos_contrato()
    
    def validar_campos_contrato(self):
        """Valida os campos do contrato"""
        if not self.contrato_tipo_ctrl.GetStringSelection():
            wx.MessageBox("Selecione um tipo de contrato!", "Erro", wx.OK | wx.ICON_ERROR)
            return False
        
        if not self.contrato_matricula_ctrl.GetValue():
            wx.MessageBox("Matrícula é obrigatória!", "Erro", wx.OK | wx.ICON_ERROR)
            return False
        
        if not self.primeiro_vencimento_ctrl.GetValue():
            wx.MessageBox("Informe a data do primeiro vencimento!", "Erro", wx.OK | wx.ICON_ERROR)
            return False
        
        return True
            
    def on_primeiro_vencimento_kill_focus(self, event):
        """Evento chamado quando o campo primeiro vencimento perde o foco"""
        data_vencimento = self.primeiro_vencimento_ctrl.GetValue()
        
        # Só gerar vencimentos se a data estiver completamente preenchida
        if data_vencimento and len(data_vencimento.strip()) == 10 and data_vencimento.count('/') == 2:
            # Verificar se não é apenas a máscara vazia
            if data_vencimento.strip() != "  /  /    ":
                self.gerar_vencimentos_mensais(data_vencimento)
        else:
            # Limpar vencimentos se a data não estiver válida
            self.gerar_vencimentos_mensais("")
        
        event.Skip()
            
    def gerar_vencimentos_mensais(self, data_primeiro_vencimento):
        """Gera as datas de vencimento para os 12 meses"""
        try:
            meses = ['1º', '2º', '3º', '4º', '5º', '6º', '7º', '8º', '9º', '10º', '11º', '12º']
            
            if not data_primeiro_vencimento or data_primeiro_vencimento.strip() == "" or data_primeiro_vencimento.strip() == "  /  /    ":
                # Limpar todos os campos se não há data válida
                for mes in meses:
                    mes_key = mes.lower()
                    if mes_key in self.vencimentos_ctrls:
                        self.vencimentos_ctrls[mes_key].SetValue("")
                        self.status_pagamento_ctrls[mes_key].SetValue("Pendente")
                return
            
            # Converter string para datetime se necessário
            if isinstance(data_primeiro_vencimento, str):
                data_base = datetime.strptime(data_primeiro_vencimento, "%d/%m/%Y")
            else:
                data_base = data_primeiro_vencimento
            
            # Gerar vencimentos para 12 meses
            for i, mes in enumerate(meses):
                mes_key = mes.lower()
                
                # Calcular o mês e ano
                mes_calc = data_base.month + i
                ano = data_base.year
                
                # Ajustar ano se o mês passar de 12
                while mes_calc > 12:
                    mes_calc -= 12
                    ano += 1
                
                # Criar a data de vencimento
                try:
                    # Tentar criar a data com o dia original
                    data_vencimento = datetime(ano, mes_calc, data_base.day)
                except ValueError:
                    # Se o dia não existir no mês (ex: 31 em fevereiro), usar o último dia do mês
                    if mes_calc == 2:  # Fevereiro
                        if ano % 4 == 0 and (ano % 100 != 0 or ano % 400 == 0):  # Ano bissexto
                            data_vencimento = datetime(ano, mes_calc, 29)
                        else:
                            data_vencimento = datetime(ano, mes_calc, 28)
                    elif mes_calc in [4, 6, 9, 11]:  # Meses com 30 dias
                        data_vencimento = datetime(ano, mes_calc, 30)
                    else:  # Outros meses com 31 dias
                        data_vencimento = datetime(ano, mes_calc, 31)
                
                # Atualizar o campo de vencimento
                if mes_key in self.vencimentos_ctrls:
                    if i == 0:
                        # Primeiro mês é "1º Vencimento"
                        self.vencimentos_ctrls[mes_key].SetValue(data_vencimento.strftime("%d/%m/%Y"))
                    else:
                        self.vencimentos_ctrls[mes_key].SetValue(data_vencimento.strftime("%d/%m/%Y"))
            
            # Atualizar todos os status após gerar os vencimentos
            self.atualizar_todos_status_pagamentos()
                    
        except Exception as e:
            wx.MessageBox(f"Erro ao gerar vencimentos: {str(e)}", "Erro", wx.OK | wx.ICON_ERROR)
            # Limpar campos em caso de erro
            meses = ['1º', '2º', '3º', '4º', '5º', '6º', '7º', '8º', '9º', '10º', '11º', '12º']
            for mes in meses:
                mes_key = mes.lower()
                if mes_key in self.vencimentos_ctrls:
                    self.vencimentos_ctrls[mes_key].SetValue("")
                    self.status_pagamento_ctrls[mes_key].SetValue("Pendente")
    
    def on_nome_kill_focus(self, event):
        """Formatar nome quando sair do campo"""
        nome = self.nome_ctrl.GetValue().strip()
        if nome:
            self.nome_ctrl.SetValue(nome.title())
        event.Skip()
    
    def on_nome_text_changed(self, event):
        """Gera matrícula automaticamente quando o nome começar a ser digitado"""
        nome = self.nome_ctrl.GetValue().strip()
        if nome and not self.matricula_ctrl.GetValue():
            # Só gera matrícula se o campo estiver vazio (novo aluno)
            nova_matricula = self.gerar_matricula()
            self.matricula_ctrl.SetValue(nova_matricula)
            # Sincronizar automaticamente com a aba contratual
            self.contrato_matricula_ctrl.SetValue(nova_matricula)
        event.Skip()
    
    def on_matricula_changed(self, event):
        """Sincroniza a matrícula entre as abas Cadastro e Contratual"""
        matricula = self.matricula_ctrl.GetValue()
        # Atualizar o campo da aba contratual automaticamente
        self.contrato_matricula_ctrl.SetValue(matricula)
        event.Skip()
        
    def on_nascimento_kill_focus(self, event):
        """Evento quando o campo nascimento perde o foco"""
        self.calcular_idade()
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
        cep = self.cep_ctrl.GetValue().replace("-", "")
        if len(cep) == 8:
            try:
                response = requests.get(f"https://viacep.com.br/ws/{cep}/json/")
                if response.status_code == 200:
                    data = response.json()
                    if "erro" not in data:
                        self.endereco_ctrl.SetValue(data.get("logradouro", ""))
                        self.bairro_ctrl.SetValue(data.get("bairro", ""))
                        self.cidade_ctrl.SetValue(data.get("localidade", ""))
                        
                        # Mapeamento de siglas para nomes completos dos estados
                        mapa_estados = {
                            'AC': 'Acre', 'AL': 'Alagoas', 'AP': 'Amapá', 'AM': 'Amazonas',
                            'BA': 'Bahia', 'CE': 'Ceará', 'DF': 'Distrito Federal', 'ES': 'Espírito Santo',
                            'GO': 'Goiás', 'MA': 'Maranhão', 'MT': 'Mato Grosso', 'MS': 'Mato Grosso do Sul',
                            'MG': 'Minas Gerais', 'PA': 'Pará', 'PB': 'Paraíba', 'PR': 'Paraná',
                            'PE': 'Pernambuco', 'PI': 'Piauí', 'RJ': 'Rio de Janeiro', 'RN': 'Rio Grande do Norte',
                            'RS': 'Rio Grande do Sul', 'RO': 'Rondônia', 'RR': 'Roraima', 'SC': 'Santa Catarina',
                            'SP': 'São Paulo', 'SE': 'Sergipe', 'TO': 'Tocantins'
                        }
                        
                        # Definir estado
                        uf = data.get("uf", "")
                        nome_estado = mapa_estados.get(uf, "")
                        if nome_estado:
                            self.estado_ctrl.SetStringSelection(nome_estado)
                    else:
                        wx.MessageBox("CEP não encontrado!", "Erro", wx.OK | wx.ICON_ERROR)
                else:
                    wx.MessageBox("Erro ao consultar CEP!", "Erro", wx.OK | wx.ICON_ERROR)
            except Exception as e:
                wx.MessageBox(f"Erro na consulta: {str(e)}", "Erro", wx.OK | wx.ICON_ERROR)
        else:
            wx.MessageBox("CEP deve ter 8 dígitos!", "Erro", wx.OK | wx.ICON_ERROR)
            
    def calcular_idade(self):
        """Calcula a idade baseada na data de nascimento"""
        nascimento = self.nascimento_ctrl.GetValue()
        if len(nascimento) == 10:
            try:
                data_nasc = datetime.strptime(nascimento, "%d/%m/%Y")
                hoje = datetime.now()
                idade = hoje.year - data_nasc.year - ((hoje.month, hoje.day) < (data_nasc.month, data_nasc.day))
                self.idade_ctrl.SetValue(str(idade))
            except ValueError:
                self.idade_ctrl.SetValue("")
    
    def on_abrir_pasta_aluno(self, event):
        """Abre a pasta do aluno selecionado"""
        if not self.aluno_atual:
            wx.MessageBox("Selecione um aluno.", "Aviso", wx.OK | wx.ICON_WARNING)
            return
        
        # junta nome e matrícula
        nome_completo = f"{self.aluno_atual.nome} - {self.aluno_atual.matricula}"

        pasta = Aluno.criar_pasta_aluno(nome_completo)
        try:
            os.startfile(pasta)
        except Exception as e:
            wx.MessageBox(f"Erro ao abrir pasta: {e}", "Erro", wx.OK | wx.ICON_ERROR)
    
    def on_abrir_pasta_aluno_cadastro(self, event):
        """Abre a pasta do aluno em cadastro"""
        try:
            if not self.nome_ctrl.GetValue().strip():
                wx.MessageBox("Digite o nome do aluno primeiro.", "Aviso", wx.OK | wx.ICON_WARNING)
                return
            
            nome_aluno = self.nome_ctrl.GetValue().strip()
            matricula_aluno = self.matricula_ctrl.GetValue().strip()

            # junta nome e matrícula
            nome_completo = f"{nome_aluno} - {matricula_aluno}"

            pasta_aluno = Aluno.criar_pasta_aluno(nome_completo)
            
            if os.path.exists(pasta_aluno):
                subprocess.Popen(f'explorer "{pasta_aluno}"')
            else:
                wx.MessageBox("Pasta do aluno não encontrada.", "Erro", wx.OK | wx.ICON_ERROR)
        except Exception as e:
            wx.MessageBox(f"Erro ao abrir pasta: {e}", "Erro", wx.OK | wx.ICON_ERROR)