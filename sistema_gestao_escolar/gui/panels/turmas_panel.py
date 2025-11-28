import wx
import wx.grid
import wx.lib.masked as masked
import os
import subprocess
from datetime import datetime
from models.turma import Turma
from models.colaborador import Colaborador
from models.aluno import Aluno

# Importações do ReportLab para geração de PDF
try:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.enums import TA_CENTER
    from reportlab.lib import colors
    from reportlab.lib.units import cm
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
except ImportError:
    # Se reportlab não estiver instalado, as importações falharão silenciosamente
    pass

class TurmasPanel(wx.Panel):
    def __init__(self, parent):
        super().__init__(parent)
        self.turma_atual = None
        self.init_ui()
    
    def init_ui(self):
        """Inicializa a interface do usuário"""
        main_sizer = wx.BoxSizer(wx.VERTICAL)
        
        # Criar notebook para as abas
        self.notebook = wx.Notebook(self)
        
        # Criar abas
        self.aba_consulta = self.create_aba_consulta()
        self.aba_cadastro = self.create_aba_cadastro()
        
        # Adicionar abas ao notebook
        self.notebook.AddPage(self.aba_consulta, "Consulta")
        self.notebook.AddPage(self.aba_cadastro, "Cadastro")
        
        main_sizer.Add(self.notebook, 1, wx.EXPAND | wx.ALL, 5)
        self.SetSizer(main_sizer)
        
        # Carregar dados iniciais após criar a interface
        wx.CallAfter(self.carregar_dados_iniciais)
    
    def create_aba_consulta(self):
        """Cria a aba de consulta de turmas"""
        panel = wx.Panel(self.notebook)
        sizer = wx.BoxSizer(wx.VERTICAL)
        
        # Barra de pesquisa
        search_sizer = wx.BoxSizer(wx.HORIZONTAL)
        search_sizer.Add(wx.StaticText(panel, label="Buscar:"), 0, wx.ALIGN_CENTER_VERTICAL | wx.ALL, 5)
        
        self.txt_busca = wx.TextCtrl(panel, size=(300, -1))
        self.txt_busca.Bind(wx.EVT_TEXT, self.on_buscar_turma)
        search_sizer.Add(self.txt_busca, 0, wx.ALL, 5)
        
        btn_atualizar = wx.Button(panel, label="Atualizar")
        btn_atualizar.Bind(wx.EVT_BUTTON, self.on_atualizar_consulta)
        search_sizer.Add(btn_atualizar, 0, wx.ALL, 5)
        
        sizer.Add(search_sizer, 0, wx.EXPAND | wx.ALL, 5)
        
        # Grid de turmas
        self.grid_turmas = wx.grid.Grid(panel)
        self.grid_turmas.CreateGrid(0, 8)
        
        # Configurar colunas
        
        colunas = ["ID", "Contrato", "Nome", "Mestre", "Alunos", "Máx. Alunos", "Horário", "Data Criação"]
        for i, coluna in enumerate(colunas):
            self.grid_turmas.SetColLabelValue(i, coluna)
        
        # Ajustar larguras das colunas para ocupar todo o espaço
        self.grid_turmas.SetColSize(0, 100)  # ID
        self.grid_turmas.SetColSize(1, 120)  # Contrato
        self.grid_turmas.SetColSize(2, 200)  # Nome
        self.grid_turmas.SetColSize(3, 150)  # Mestre
        self.grid_turmas.SetColSize(4, 80)   # Alunos
        self.grid_turmas.SetColSize(5, 100)  # Máx. Alunos
        self.grid_turmas.SetColSize(6, 120)  # Horário
        self.grid_turmas.SetColSize(7, 140)  # Data Criação
        
        # Permitir redimensionamento automático das colunas
        self.grid_turmas.AutoSizeColumns()
        self.grid_turmas.EnableDragColSize(True)
        self.grid_turmas.Bind(wx.grid.EVT_GRID_SELECT_CELL, self.on_selecionar_turma)
        sizer.Add(self.grid_turmas, 1, wx.EXPAND | wx.ALL, 5)
        
        # Botões de ação
        btn_sizer = wx.BoxSizer(wx.HORIZONTAL)
        
        btn_editar = wx.Button(panel, label="Editar")
        btn_editar.Bind(wx.EVT_BUTTON, self.on_editar_turma)
        btn_sizer.Add(btn_editar, 0, wx.ALL, 5)
        
        btn_excluir = wx.Button(panel, label="Excluir")
        btn_excluir.Bind(wx.EVT_BUTTON, self.on_excluir_turma)
        btn_sizer.Add(btn_excluir, 0, wx.ALL, 5)
        
        btn_pasta = wx.Button(panel, label="Abrir Pasta")
        btn_pasta.Bind(wx.EVT_BUTTON, self.on_abrir_pasta_turma)
        btn_sizer.Add(btn_pasta, 0, wx.ALL, 5)
        
        btn_frequencia = wx.Button(panel, label="Imprimir Frequência")
        btn_frequencia.Bind(wx.EVT_BUTTON, self.on_imprimir_frequencia)
        btn_sizer.Add(btn_frequencia, 0, wx.ALL, 5)
        
        btn_nova_turma = wx.Button(panel, label="Nova Turma")
        btn_nova_turma.Bind(wx.EVT_BUTTON, self.on_nova_turma)
        btn_sizer.Add(btn_nova_turma, 0, wx.ALL, 5)
        
        sizer.Add(btn_sizer, 0, wx.ALIGN_CENTER | wx.ALL, 5)
        
        panel.SetSizer(sizer)
        return panel
    
    def create_aba_cadastro(self):
        """Cria a aba de cadastro de turmas"""
        panel = wx.Panel(self.notebook)
        main_sizer = wx.BoxSizer(wx.VERTICAL)
        
        # Scroll panel para acomodar todos os campos
        scroll = wx.ScrolledWindow(panel)
        scroll.SetScrollRate(5, 5)
        scroll_sizer = wx.BoxSizer(wx.VERTICAL)
        
        # Seção 1: Informações Básicas
        info_box = wx.StaticBox(scroll, label="Informações Básicas")
        info_sizer = wx.StaticBoxSizer(info_box, wx.VERTICAL)
        
        # Grid para organizar campos
        grid_sizer = wx.FlexGridSizer(4, 4, 5, 10)
        grid_sizer.AddGrowableCol(1)
        grid_sizer.AddGrowableCol(3)
        
        # ID da Turma (somente leitura)
        grid_sizer.Add(wx.StaticText(scroll, label="ID da Turma:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.txt_id_turma = wx.TextCtrl(scroll, style=wx.TE_READONLY, size=(120, -1))
        self.txt_id_turma.SetBackgroundColour(wx.Colour(240, 240, 240))
        grid_sizer.Add(self.txt_id_turma, 0, wx.EXPAND)
        
        # Contrato Relacionado
        grid_sizer.Add(wx.StaticText(scroll, label="Contrato:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.choice_contrato = wx.Choice(scroll, choices=list(Turma.get_siglas_contratos().keys()))
        self.choice_contrato.Bind(wx.EVT_CHOICE, self.on_contrato_changed)
        grid_sizer.Add(self.choice_contrato, 0, wx.EXPAND)
        
        # Mestre
        grid_sizer.Add(wx.StaticText(scroll, label="Mestre:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.choice_mestre = wx.Choice(scroll)
        grid_sizer.Add(self.choice_mestre, 0, wx.EXPAND)
        
        # Número máximo de alunos
        grid_sizer.Add(wx.StaticText(scroll, label="Máx. Alunos:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.spin_max_alunos = wx.SpinCtrl(scroll, min=1, max=100, initial=30)
        grid_sizer.Add(self.spin_max_alunos, 0, wx.EXPAND)
        
        # Tempo de Aula
        grid_sizer.Add(wx.StaticText(scroll, label="Tempo de Aula:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.txt_tempo_aula = masked.TextCtrl(scroll, mask="##:##", defaultValue="01:30")
        self.txt_tempo_aula.Bind(wx.EVT_TEXT, self.on_tempo_aula_changed)
        grid_sizer.Add(self.txt_tempo_aula, 0, wx.EXPAND)
        
        # Horário de Início
        grid_sizer.Add(wx.StaticText(scroll, label="Horário Início:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.txt_horario_inicio = masked.TextCtrl(scroll, mask="##:##", defaultValue="08:00")
        self.txt_horario_inicio.Bind(wx.EVT_TEXT, self.on_horario_inicio_changed)
        grid_sizer.Add(self.txt_horario_inicio, 0, wx.EXPAND)
        
        # Horário de Término (calculado automaticamente)
        grid_sizer.Add(wx.StaticText(scroll, label="Horário Término:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.txt_horario_termino = wx.TextCtrl(scroll, style=wx.TE_READONLY)
        self.txt_horario_termino.SetBackgroundColour(wx.Colour(240, 240, 240))
        grid_sizer.Add(self.txt_horario_termino, 0, wx.EXPAND)
        
        info_sizer.Add(grid_sizer, 0, wx.EXPAND | wx.ALL, 10)
        scroll_sizer.Add(info_sizer, 0, wx.EXPAND | wx.ALL, 5)
        
        # Seção 2: Alunos da Turma
        alunos_box = wx.StaticBox(scroll, label="Alunos da Turma")
        alunos_sizer = wx.StaticBoxSizer(alunos_box, wx.VERTICAL)
        
        # Grid de alunos da turma
        self.grid_alunos_turma = wx.grid.Grid(scroll)
        self.grid_alunos_turma.CreateGrid(0, 5)  # 0 linhas, 5 colunas
        self.grid_alunos_turma.SetColLabelValue(0, "Matrícula")
        self.grid_alunos_turma.SetColLabelValue(1, "Nome")
        self.grid_alunos_turma.SetColLabelValue(2, "CPF")
        self.grid_alunos_turma.SetColLabelValue(3, "Telefone")
        self.grid_alunos_turma.SetColLabelValue(4, "E-mail")
        
        # Configurar larguras das colunas
        self.grid_alunos_turma.SetColSize(0, 80)
        self.grid_alunos_turma.SetColSize(1, 200)
        self.grid_alunos_turma.SetColSize(2, 120)
        self.grid_alunos_turma.SetColSize(3, 120)
        self.grid_alunos_turma.SetColSize(4, 200)
        
        # Tornar o grid somente leitura
        self.grid_alunos_turma.EnableEditing(False)
        
        alunos_sizer.Add(self.grid_alunos_turma, 1, wx.EXPAND | wx.ALL, 5)
        
        scroll_sizer.Add(alunos_sizer, 1, wx.EXPAND | wx.ALL, 5)
        
        # Botões de ação
        btn_sizer = wx.BoxSizer(wx.HORIZONTAL)
        
        btn_salvar = wx.Button(scroll, label="Salvar")
        btn_salvar.Bind(wx.EVT_BUTTON, self.on_salvar_turma)
        btn_sizer.Add(btn_salvar, 0, wx.ALL, 5)
        
        btn_cancelar = wx.Button(scroll, label="Cancelar")
        btn_cancelar.Bind(wx.EVT_BUTTON, self.on_cancelar_cadastro)
        btn_sizer.Add(btn_cancelar, 0, wx.ALL, 5)
        
        btn_pasta_turma = wx.Button(scroll, label="Abrir Pasta")
        btn_pasta_turma.Bind(wx.EVT_BUTTON, self.on_abrir_pasta_turma_cadastro)
        btn_sizer.Add(btn_pasta_turma, 0, wx.ALL, 5)
        
        btn_imprimir = wx.Button(scroll, label="Imprimir Frequência")
        btn_imprimir.Bind(wx.EVT_BUTTON, self.on_imprimir_frequencia_cadastro)
        btn_sizer.Add(btn_imprimir, 0, wx.ALL, 5)
        
        scroll_sizer.Add(btn_sizer, 0, wx.ALIGN_CENTER | wx.ALL, 10)
        
        scroll.SetSizer(scroll_sizer)
        main_sizer.Add(scroll, 1, wx.EXPAND)
        
        panel.SetSizer(main_sizer)
        return panel
    
    def carregar_dados_iniciais(self):
        """Carrega dados iniciais necessários"""
        self.carregar_mestres()
        self.atualizar_grid_turmas()
        self.calcular_horario_termino()
    
    def calcular_horario_termino(self):
        """Calcula automaticamente o horário de término baseado no início e tempo de aula"""
        try:
            horario_inicio = self.time_horario_inicio.GetValue()
            tempo_aula = self.txt_tempo_aula.GetValue()
            
            if horario_inicio and tempo_aula:
                # Converter tempo de aula de HH:MM para minutos
                if ':' in tempo_aula:
                    horas, minutos = map(int, tempo_aula.split(':'))
                    tempo_aula_minutos = horas * 60 + minutos
                else:
                    tempo_aula_minutos = 90  # valor padrão
                
                # Converter horário de início para minutos
                hora, minuto = map(int, horario_inicio.split(':'))
                minutos_inicio = hora * 60 + minuto
                
                # Adicionar tempo de aula em minutos
                minutos_termino = minutos_inicio + tempo_aula_minutos
                
                # Converter de volta para formato HH:MM
                hora_termino = minutos_termino // 60
                minuto_termino = minutos_termino % 60
                
                # Ajustar se passar de 24 horas
                if hora_termino >= 24:
                    hora_termino = hora_termino % 24
                
                horario_termino = f"{hora_termino:02d}:{minuto_termino:02d}"
                self.time_horario_termino.SetValue(horario_termino)
                
        except Exception as e:
            print(f"Erro ao calcular horário de término: {e}")
    
    def carregar_mestres(self):
        """Carrega colaboradores para seleção de mestre"""
        try:
            self.choice_mestre.Clear()
            self.choice_mestre.Append("")  # Opção vazia
            
            colaboradores = Colaborador.carregar_todos()
            print(f"Debug: Encontrados {len(colaboradores)} colaboradores")  # Debug
            
            for colaborador in colaboradores:
                nome = colaborador.get('nome', '')
                print(f"Debug: Processando colaborador: {nome}")  # Debug
                if nome:
                    self.choice_mestre.Append(nome)
                    
            print(f"Debug: Total de itens na combobox: {self.choice_mestre.GetCount()}")  # Debug
            
        except Exception as e:
            print(f"Debug: Erro ao carregar mestres: {e}")  # Debug
            wx.MessageBox(f"Erro ao carregar mestres: {e}", "Erro", wx.OK | wx.ICON_ERROR)
    
    def atualizar_grid_turmas(self, filtro=""):
        """Atualiza o grid de turmas"""
        try:
            # Limpar grid
            if self.grid_turmas.GetNumberRows() > 0:
                self.grid_turmas.DeleteRows(0, self.grid_turmas.GetNumberRows())
            
            turmas = Turma.carregar_todas()
            for turma in turmas:
                nome = turma.get('nome', '').lower()
                id_turma = turma.get('id_turma', '').lower()
                
                if filtro.lower() in nome or filtro.lower() in id_turma or not filtro:
                    self.grid_turmas.AppendRows(1)
                    row = self.grid_turmas.GetNumberRows() - 1
                    
                    self.grid_turmas.SetCellValue(row, 0, turma.get('id_turma', ''))
                    self.grid_turmas.SetCellValue(row, 1, turma.get('contrato', ''))
                    self.grid_turmas.SetCellValue(row, 2, turma.get('nome', ''))
                    self.grid_turmas.SetCellValue(row, 3, turma.get('mestre', ''))
                    self.grid_turmas.SetCellValue(row, 4, str(len(turma.get('alunos', []))))
                    self.grid_turmas.SetCellValue(row, 5, str(turma.get('max_alunos', 30)))
                    horario = f"{turma.get('horario_inicio', '')} - {turma.get('horario_termino', '')}"
                    self.grid_turmas.SetCellValue(row, 6, horario)
                    self.grid_turmas.SetCellValue(row, 7, turma.get('data_criacao', '')[:10])
            
            self.grid_turmas.AutoSize()
        except Exception as e:
            wx.MessageBox(f"Erro ao atualizar turmas: {e}", "Erro", wx.OK | wx.ICON_ERROR)
    
    # Métodos de evento
    def on_contrato_changed(self, event):
        """Evento quando o contrato é alterado - gera novo ID"""
        contrato_selecionado = self.choice_contrato.GetStringSelection()
        if contrato_selecionado:
            novo_id = Turma.gerar_id_turma(contrato_selecionado)
            self.txt_id_turma.SetValue(novo_id)
    
    def on_tempo_aula_changed(self, event):
        """Evento quando o tempo de aula é alterado"""
        # Calcular e atualizar horário de término automaticamente
        horario_inicio = self.txt_horario_inicio.GetValue()
        tempo_aula = self.txt_tempo_aula.GetValue()
        
        if horario_inicio and tempo_aula:
            horario_termino = Turma.calcular_horario_termino(horario_inicio, tempo_aula)
            # Atualizar campo de horário de término se existir
            if hasattr(self, 'txt_horario_termino'):
                self.txt_horario_termino.SetValue(horario_termino)
    
    def on_horario_inicio_changed(self, event):
        """Evento quando o horário de início é alterado"""
        # Calcular e atualizar horário de término automaticamente
        horario_inicio = self.txt_horario_inicio.GetValue()
        tempo_aula = self.txt_tempo_aula.GetValue()
        
        if horario_inicio and tempo_aula:
            horario_termino = Turma.calcular_horario_termino(horario_inicio, tempo_aula)
            # Atualizar campo de horário de término se existir
            if hasattr(self, 'txt_horario_termino'):
                self.txt_horario_termino.SetValue(horario_termino)
    
    def carregar_alunos_turma(self):
        """Carrega alunos da turma baseado nos contratos"""
        # Limpar grid atual
        if self.grid_alunos_turma.GetNumberRows() > 0:
            self.grid_alunos_turma.DeleteRows(0, self.grid_alunos_turma.GetNumberRows())
        
        if not hasattr(self, 'turma_atual') or not self.turma_atual:
            return
            
        try:
            import json
            
            # Carregar contratos para obter alunos da turma
            contratos_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), 'data', 'contratos.json')
            if not os.path.exists(contratos_path):
                wx.MessageBox("Arquivo de contratos não encontrado.", "Erro", wx.OK | wx.ICON_ERROR)
                return
                
            with open(contratos_path, 'r', encoding='utf-8') as f:
                contratos = json.load(f)
            
            # Filtrar contratos pela turma atual
            turma_id = str(self.turma_atual.id_turma)
            contratos_turma = []
            
            for contrato in contratos:
                turma_contrato = contrato.get('turma', '')
                # Extrair apenas o ID da turma (parte antes do espaço e parênteses)
                if ' (' in turma_contrato:
                    id_turma_contrato = turma_contrato.split(' (')[0]
                else:
                    id_turma_contrato = turma_contrato
                
                if id_turma_contrato == turma_id:
                    contratos_turma.append(contrato)
            
            # Carregar dados dos alunos
            alunos_data = Aluno.carregar_todos()
            alunos_dict = {aluno.matricula: aluno for aluno in alunos_data}
            
            # Adicionar alunos ao grid
            for contrato in contratos_turma:
                matricula = contrato.get('matricula', '')
                if matricula in alunos_dict:
                    aluno = alunos_dict[matricula]
                    
                    # Adicionar linha ao grid
                    self.grid_alunos_turma.AppendRows(1)
                    row = self.grid_alunos_turma.GetNumberRows() - 1
                    
                    self.grid_alunos_turma.SetCellValue(row, 0, aluno.matricula or '')
                    self.grid_alunos_turma.SetCellValue(row, 1, aluno.nome or '')
                    self.grid_alunos_turma.SetCellValue(row, 2, aluno.cpf or '')
                    self.grid_alunos_turma.SetCellValue(row, 3, aluno.telefone or '')
            
            # Ajustar tamanho das colunas
            self.grid_alunos_turma.AutoSizeColumns()
            
        except Exception as e:
            wx.MessageBox(f"Erro ao carregar alunos da turma: {e}", "Erro", wx.OK | wx.ICON_ERROR)
    
    def on_remover_aluno(self, event):
        """Remove aluno selecionado da turma"""
        selected = self.list_alunos_turma.GetFirstSelected()
        if selected == -1:
            wx.MessageBox("Selecione um aluno para remover.", "Aviso", wx.OK | wx.ICON_WARNING)
            return
        
        self.list_alunos_turma.DeleteItem(selected)
    
    def on_salvar_turma(self, event):
        """Salva os dados da turma"""
        try:
            # Coletar dados do formulário
            dados_turma = {
                'contrato': self.choice_contrato.GetStringSelection(),
                'nome': self.txt_id_turma.GetValue().strip(),
                'mestre': self.choice_mestre.GetStringSelection(),
                'max_alunos': self.spin_max_alunos.GetValue(),
                'tempo_aula': self.txt_tempo_aula.GetValue().strip(),
                'horario_inicio': self.txt_horario_inicio.GetValue().strip(),
                'horario_termino': self.txt_horario_termino.GetValue().strip(),
                'alunos': []
            }
            
            # Coletar matrículas dos alunos do grid
            for row in range(self.grid_alunos_turma.GetNumberRows()):
                matricula = self.grid_alunos_turma.GetCellValue(row, 0)
                if matricula:
                    dados_turma['alunos'].append(matricula)
            
            # Validações
            if not dados_turma['contrato']:
                wx.MessageBox("O campo Contrato é obrigatório!", "Erro", wx.OK | wx.ICON_ERROR)
                return
                
            if not dados_turma['nome']:
                wx.MessageBox("O campo Nome é obrigatório!", "Erro", wx.OK | wx.ICON_ERROR)
                return
            
            # Salvar turma
            if hasattr(self, 'turma_atual') and self.turma_atual:
                # Editando turma existente
                dados_turma['id'] = self.turma_atual.id_turma
                
                # Atualizar os dados da turma atual
                self.turma_atual.contrato = dados_turma['contrato']
                self.turma_atual.nome = dados_turma['nome']
                self.turma_atual.mestre = dados_turma['mestre']
                self.turma_atual.max_alunos = dados_turma['max_alunos']
                self.turma_atual.tempo_aula = dados_turma['tempo_aula']
                self.turma_atual.horario_inicio = dados_turma['horario_inicio']
                self.turma_atual.horario_termino = dados_turma['horario_termino']
                self.turma_atual.alunos = dados_turma['alunos']
                
                # Salvar a turma atualizada
                if self.turma_atual.salvar():
                    wx.MessageBox("Turma atualizada com sucesso!", "Sucesso", wx.OK | wx.ICON_INFORMATION)
                    # Atualizar grid e voltar para aba de consulta
                    self.atualizar_grid_turmas()
                    self.notebook.SetSelection(0)
                else:
                    wx.MessageBox("Erro ao atualizar turma!", "Erro", wx.OK | wx.ICON_ERROR)
                    return
            else:
                # Nova turma - criar objeto Turma e salvar
                nova_turma = Turma(
                    id_turma=Turma.gerar_id_turma(dados_turma['contrato']),
                    contrato=dados_turma['contrato'],
                    nome=dados_turma['nome'],
                    mestre=dados_turma['mestre'],
                    max_alunos=dados_turma['max_alunos'],
                    tempo_aula=dados_turma['tempo_aula'],
                    horario_inicio=dados_turma['horario_inicio'],
                    horario_termino=dados_turma['horario_termino'],
                    alunos=dados_turma['alunos']
                )
                
                if nova_turma.salvar():
                    wx.MessageBox("Turma salva com sucesso!", "Sucesso", wx.OK | wx.ICON_INFORMATION)
                    # Atualizar grid e voltar para aba de consulta
                    self.atualizar_grid_turmas()
                    self.notebook.SetSelection(0)
                else:
                    wx.MessageBox("Erro ao salvar turma!", "Erro", wx.OK | wx.ICON_ERROR)
                    return
            
            # Atualizar grid e limpar formulário
            self.atualizar_grid_turmas()
            self.limpar_formulario()
            
        except Exception as e:
            wx.MessageBox(f"Erro ao salvar turma: {e}", "Erro", wx.OK | wx.ICON_ERROR)
    
    def on_cancelar_cadastro(self, event):
        """Cancela o cadastro atual"""
        self.limpar_formulario()
    
    def on_nova_turma(self, event):
        """Prepara formulário para nova turma"""
        self.limpar_formulario()
        # Mudar para aba de cadastro
        self.notebook.SetSelection(1)
    
    def limpar_formulario(self):
        """Limpa todos os campos do formulário"""
        self.choice_mestre.SetSelection(0)
        self.txt_horario_inicio.SetValue("08:00")
        self.txt_horario_termino.SetValue("09:30")
        self.spin_max_alunos.SetValue(10)
        
        # Limpar grid de alunos se existir
        if hasattr(self, 'grid_alunos_turma') and self.grid_alunos_turma.GetNumberRows() > 0:
            self.grid_alunos_turma.DeleteRows(0, self.grid_alunos_turma.GetNumberRows())
        
        self.turma_atual = None
        self.turma_atual = None
        self.turma_atual = None
        self.turma_atual = None
    
    def on_buscar_turma(self, event):
        """Busca turmas por filtro"""
        filtro = self.txt_busca.GetValue()
        self.atualizar_grid_turmas(filtro)
    
    def on_atualizar_consulta(self, event):
        """Atualiza a consulta de turmas"""
        self.atualizar_grid_turmas()
    
    def on_selecionar_turma(self, event):
        """Evento quando uma turma é selecionada no grid"""
        row = event.GetRow()
        if row >= 0:
            id_turma = self.grid_turmas.GetCellValue(row, 0)
            self.turma_atual = Turma.buscar_por_id(id_turma)
    
    def on_editar_turma(self, event):
        """Edita a turma selecionada"""
        if not self.turma_atual:
            wx.MessageBox("Selecione uma turma para editar.", "Aviso", wx.OK | wx.ICON_WARNING)
            return
        
        # Preencher formulário com dados da turma
        self.txt_id_turma.SetValue(self.turma_atual.id_turma)
        
        # Selecionar contrato
        contratos = list(Turma.get_siglas_contratos().keys())
        if self.turma_atual.contrato in contratos:
            self.choice_contrato.SetSelection(contratos.index(self.turma_atual.contrato))
        
        # Selecionar mestre
        mestre_index = self.choice_mestre.FindString(self.turma_atual.mestre)
        if mestre_index != wx.NOT_FOUND:
            self.choice_mestre.SetSelection(mestre_index)
        
        self.spin_max_alunos.SetValue(self.turma_atual.max_alunos)
        self.txt_tempo_aula.SetValue(self.turma_atual.tempo_aula)
        self.txt_horario_inicio.SetValue(self.turma_atual.horario_inicio)
        self.txt_horario_termino.SetValue(self.turma_atual.horario_termino)
        
        # Carregar alunos da turma
        self.carregar_alunos_turma()
        
        # Mudar para aba de cadastro
        self.notebook.SetSelection(1)
    
    def carregar_alunos_turma(self):
        """Carrega alunos da turma baseado nos contratos"""
        # Limpar grid atual
        if self.grid_alunos_turma.GetNumberRows() > 0:
            self.grid_alunos_turma.DeleteRows(0, self.grid_alunos_turma.GetNumberRows())
        
        if not hasattr(self, 'turma_atual') or not self.turma_atual:
            return
            
        try:
            import json
            
            # Carregar contratos para obter alunos da turma
            contratos_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), 'data', 'contratos.json')
            if not os.path.exists(contratos_path):
                wx.MessageBox("Arquivo de contratos não encontrado.", "Erro", wx.OK | wx.ICON_ERROR)
                return
                
            with open(contratos_path, 'r', encoding='utf-8') as f:
                contratos = json.load(f)
            
            # Filtrar contratos pela turma atual
            turma_id = str(self.turma_atual.id_turma)
            contratos_turma = []
            
            for contrato in contratos:
                turma_contrato = contrato.get('turma', '')
                # Extrair apenas o ID da turma (parte antes do espaço e parênteses)
                if ' (' in turma_contrato:
                    id_turma_contrato = turma_contrato.split(' (')[0]
                else:
                    id_turma_contrato = turma_contrato
                
                if id_turma_contrato == turma_id:
                    contratos_turma.append(contrato)
            
            # Carregar dados dos alunos
            alunos_data = Aluno.carregar_todos()
            alunos_dict = {aluno.matricula: aluno for aluno in alunos_data}
            
            # Adicionar alunos ao grid
            for contrato in contratos_turma:
                matricula = contrato.get('matricula', '')
                if matricula in alunos_dict:
                    aluno = alunos_dict[matricula]
                    
                    # Adicionar linha ao grid
                    self.grid_alunos_turma.AppendRows(1)
                    row = self.grid_alunos_turma.GetNumberRows() - 1
                    
                    self.grid_alunos_turma.SetCellValue(row, 0, aluno.matricula or '')
                    self.grid_alunos_turma.SetCellValue(row, 1, aluno.nome or '')
                    self.grid_alunos_turma.SetCellValue(row, 2, aluno.cpf or '')
                    self.grid_alunos_turma.SetCellValue(row, 3, aluno.telefone or '')
            
            # Ajustar tamanho das colunas
            self.grid_alunos_turma.AutoSizeColumns()
            
        except Exception as e:
            wx.MessageBox(f"Erro ao carregar alunos da turma: {e}", "Erro", wx.OK | wx.ICON_ERROR)
    
    def on_excluir_turma(self, event):
        """Exclui a turma selecionada"""
        if not self.turma_atual:
            wx.MessageBox("Selecione uma turma para excluir.", "Aviso", wx.OK | wx.ICON_WARNING)
            return
        
        dlg = wx.MessageDialog(self, f"Deseja realmente excluir a turma '{self.turma_atual.nome}'?", 
                              "Confirmar Exclusão", wx.YES_NO | wx.ICON_QUESTION)
        
        if dlg.ShowModal() == wx.ID_YES:
            if Turma.excluir(self.turma_atual.id_turma):
                wx.MessageBox("Turma excluída com sucesso!", "Sucesso", wx.OK | wx.ICON_INFORMATION)
                self.atualizar_grid_turmas()
                self.turma_atual = None
            else:
                wx.MessageBox("Erro ao excluir turma.", "Erro", wx.OK | wx.ICON_ERROR)
        
        dlg.Destroy()
    
    def on_abrir_pasta_turma(self, event):
        """Abre a pasta da turma selecionada"""
        if not self.turma_atual:
            wx.MessageBox("Selecione uma turma.", "Aviso", wx.OK | wx.ICON_WARNING)
            return
        
        pasta = Turma.criar_pasta_turma(self.turma_atual.nome)
        try:
            os.startfile(pasta)
        except Exception as e:
            wx.MessageBox(f"Erro ao abrir pasta: {e}", "Erro", wx.OK | wx.ICON_ERROR)
    
    def on_abrir_pasta_turma_cadastro(self, event):
        """Abre a pasta da turma em cadastro"""
        try:
            if not self.txt_id_turma.GetValue().strip():
                wx.MessageBox("Digite o ID da turma primeiro.", "Aviso", wx.OK | wx.ICON_WARNING)
                return
            
            id_turma = self.txt_id_turma.GetValue().strip()
            pasta_turma = Turma.criar_pasta_turma(id_turma)
            
            if os.path.exists(pasta_turma):
                subprocess.Popen(f'explorer "{pasta_turma}"')
            else:
                wx.MessageBox("Pasta da turma não encontrada.", "Erro", wx.OK | wx.ICON_ERROR)
        except Exception as e:
            wx.MessageBox(f"Erro ao abrir pasta: {e}", "Erro", wx.OK | wx.ICON_ERROR)
    
    def on_imprimir_frequencia(self, event):
        """Imprime frequência da turma selecionada"""
        if not self.turma_atual:
            wx.MessageBox("Selecione uma turma.", "Aviso", wx.OK | wx.ICON_WARNING)
            return
        
        self.gerar_frequencia(self.turma_atual)
    
    def on_imprimir_frequencia_cadastro(self, event):
        """Imprime frequência da turma em cadastro"""
        try:
            if not self.txt_id_turma.GetValue().strip():
                wx.MessageBox("Digite o ID da turma primeiro.", "Aviso", wx.OK | wx.ICON_WARNING)
                return
            
            # Criar turma temporária para gerar frequência
            alunos = []
            for row in range(self.grid_alunos_turma.GetNumberRows()):
                matricula = self.grid_alunos_turma.GetCellValue(row, 0)
                if matricula.strip():  # Só adicionar se tiver matrícula
                    alunos.append(matricula)
            
            turma_temp = Turma(
                id_turma=self.txt_id_turma.GetValue().strip(),
                contrato=self.choice_contrato.GetStringSelection(),
                nome=self.txt_id_turma.GetValue().strip(),  # Usar ID como nome
                mestre=self.choice_mestre.GetStringSelection(),
                max_alunos=self.spin_max_alunos.GetValue(),
                tempo_aula=self.txt_tempo_aula.GetValue(),
                horario_inicio=self.txt_horario_inicio.GetValue(),
                horario_termino=self.txt_horario_termino.GetValue(),
                alunos=alunos
            )
            
            self.gerar_frequencia(turma_temp)
        except Exception as e:
            wx.MessageBox(f"Erro ao imprimir frequência: {e}", "Erro", wx.OK | wx.ICON_ERROR)
    
    def gerar_frequencia(self, turma):
        """Gera arquivo de frequência em PDF para a turma no formato horizontal"""
        try:
            import json
            from reportlab.lib.pagesizes import landscape, A4
            
            # Criar pasta da turma se não existir
            pasta_turma = Turma.criar_pasta_turma(turma.nome)
            arquivo_frequencia = os.path.join(pasta_turma, f"Frequencia_{turma.id_turma}.pdf")
            
            # Carregar contratos para obter alunos da turma
            contratos_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), 'data', 'contratos.json')
            if not os.path.exists(contratos_path):
                wx.MessageBox("Arquivo de contratos não encontrado.", "Erro", wx.OK | wx.ICON_ERROR)
                return
                
            with open(contratos_path, 'r', encoding='utf-8') as f:
                contratos = json.load(f)
            
            # Filtrar contratos pela turma atual
            turma_id = str(turma.id_turma)
            contratos_turma = []
            
            for contrato in contratos:
                turma_contrato = contrato.get('turma', '')
                # Extrair apenas o ID da turma (parte antes do espaço e parênteses)
                if ' (' in turma_contrato:
                    id_turma_contrato = turma_contrato.split(' (')[0]
                else:
                    id_turma_contrato = turma_contrato
                
                if id_turma_contrato == turma_id:
                    contratos_turma.append(contrato)
            
            # Carregar dados dos alunos
            alunos_data = Aluno.carregar_todos()
            alunos_dict = {aluno.matricula: aluno for aluno in alunos_data}
            
            # Criar lista de alunos da turma
            alunos_turma = []
            for contrato in contratos_turma:
                matricula = contrato.get('matricula', '')
                if matricula in alunos_dict:
                    alunos_turma.append(alunos_dict[matricula])
            
            # Criar documento PDF em formato paisagem (horizontal)
            doc = SimpleDocTemplate(arquivo_frequencia, pagesize=landscape(A4),
                                  rightMargin=1*cm, leftMargin=1*cm,
                                  topMargin=1*cm, bottomMargin=2*cm)
            
            # Estilos
            styles = getSampleStyleSheet()
            title_style = ParagraphStyle(
                'CustomTitle',
                parent=styles['Heading1'],
                fontSize=14,
                spaceAfter=10,
                alignment=TA_CENTER,
                textColor=colors.black
            )
            
            info_style = ParagraphStyle(
                'InfoStyle',
                parent=styles['Normal'],
                fontSize=10,
                spaceAfter=10
            )
            
            # Elementos do documento
            elements = []
            
            # Cabeçalho com informações da turma
            info_turma = f"""<b>Turma:</b> {turma.id_turma} &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;
            <b>Professor:</b> {turma.mestre} &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;
            <b>Horário de Início:</b> {turma.horario_inicio} &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;
            <b>Horário de Término:</b> {turma.horario_termino}"""
            
            elements.append(Paragraph(info_turma, info_style))
            elements.append(Spacer(1, 15))
            
            # Tabela de frequência com 12 meses
            if alunos_turma:
                # Cabeçalho da tabela
                cabecalho = ['Nome']
                
                # Adicionar colunas numeradas de 1 a 48
                for i in range(1, 49):
                    cabecalho.append(str(i))
                
                # Criar dados da tabela
                dados_tabela = []
                
                # Adicionar linha do cabeçalho
                dados_tabela.append(cabecalho)
                
                # Adicionar dados dos alunos
                for aluno in alunos_turma:
                    linha = [aluno.nome]  # Usar aluno.nome em vez de aluno['nome']
                    # Adicionar 48 células vazias (12 meses × 4 subdivisões)
                    linha.extend([''] * 48)
                    dados_tabela.append(linha)
                
                # Configurar a tabela
                largura_nome = 4 * cm
                largura_celula = 0.4 * cm  # Células menores para acomodar mais colunas
                
                # Calcular larguras das colunas
                col_widths = [largura_nome] + [largura_celula] * 48
                
                # Criar a tabela
                tabela = Table(dados_tabela, colWidths=col_widths)
                
                # Estilo da tabela
                estilo_tabela = TableStyle([
                    # Cabeçalho
                    ('BACKGROUND', (0, 0), (-1, 0), colors.lightgrey),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.black),
                    ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                    ('FONTSIZE', (0, 0), (-1, 0), 8),
                    ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                    
                    # Corpo da tabela
                    ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
                    ('FONTSIZE', (0, 1), (-1, -1), 7),
                    ('GRID', (0, 0), (-1, -1), 1, colors.black),
                    ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                    
                    # Coluna de nomes
                    ('ALIGN', (0, 1), (0, -1), 'LEFT'),
                    ('LEFTPADDING', (0, 1), (0, -1), 6),
                ])
                
                tabela.setStyle(estilo_tabela)
                elements.append(tabela)
                elements.append(Spacer(1, 20))
            else:
                elements.append(Paragraph("Nenhum aluno encontrado para esta turma.", info_style))
            
            # Campo para assinatura do mestre
            assinatura_style = ParagraphStyle(
                'AssinaturaStyle',
                parent=styles['Normal'],
                fontSize=10,
                alignment=TA_CENTER,
                spaceAfter=5
            )
            
            # Buscar dados do colaborador mestre
            colaborador_mestre = None
            colaboradores = Colaborador.carregar_todos()
            for colab_data in colaboradores:
                if colab_data.get('nome', '') == turma.mestre:
                    colaborador_mestre = colab_data
                    break
            
            # Usar dados do colaborador ou valores padrão
            cargo_mestre = colaborador_mestre.get('cargo', 'DIRETOR GERAL/LÍDER') if colaborador_mestre else 'DIRETOR GERAL/LÍDER'
            codigo_mestre = colaborador_mestre.get('codigo', 'MCH-2') if colaborador_mestre else 'MCH-2'
            
            elements.append(Spacer(1, 30))
            elements.append(Paragraph("_" * 60, assinatura_style))
            elements.append(Paragraph(f"<b>{turma.mestre}</b>", assinatura_style))
            elements.append(Paragraph(f"<b>{cargo_mestre}</b>", assinatura_style))
            elements.append(Paragraph(f"<b>{codigo_mestre}</b>", assinatura_style))
            
            # Gerar PDF
            doc.build(elements)
            
            # Abrir arquivo
            os.startfile(arquivo_frequencia)
            
            wx.MessageBox(f"Frequência em PDF gerada com sucesso!\nArquivo: {arquivo_frequencia}", 
                         "Sucesso", wx.OK | wx.ICON_INFORMATION)
        
        except ImportError:
            wx.MessageBox("Biblioteca reportlab não encontrada. Instale com: pip install reportlab", 
                         "Erro", wx.OK | wx.ICON_ERROR)
        except Exception as e:
            wx.MessageBox(f"Erro ao gerar frequência: {e}", "Erro", wx.OK | wx.ICON_ERROR)