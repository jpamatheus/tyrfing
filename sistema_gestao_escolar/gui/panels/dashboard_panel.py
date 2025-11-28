import wx
from models.aluno import Aluno
from models.colaborador import Colaborador
from datetime import datetime

class DashboardPanel(wx.Panel):
    def __init__(self, parent):
        super().__init__(parent)
        self.init_ui()
        self.atualizar_estatisticas()
        self.carregar_aniversariantes()
        self.carregar_audiencias_hoje()
    
    def init_ui(self):
        main_sizer = wx.BoxSizer(wx.VERTICAL)
        
        # Título
        title = wx.StaticText(self, label="Dashboard - Visão Geral")
        font = title.GetFont()
        font.SetPointSize(16)
        font.SetWeight(wx.FONTWEIGHT_BOLD)
        title.SetFont(font)
        main_sizer.Add(title, 0, wx.ALL | wx.CENTER, 20)
        
        # Estatísticas
        stats_sizer = wx.BoxSizer(wx.HORIZONTAL)
        
        # Card Alunos
        alunos_panel = self.create_stat_card("Alunos", "0", "Total de alunos cadastrados")
        stats_sizer.Add(alunos_panel, 1, wx.ALL | wx.EXPAND, 10)
        
        # Card Colaboradores
        colaboradores_panel = self.create_stat_card("Colaboradores", "0", "Total de funcionários")
        stats_sizer.Add(colaboradores_panel, 1, wx.ALL | wx.EXPAND, 10)
        
        # Card Ativos
        ativos_panel = self.create_stat_card("Ativos", "0", "Registros ativos")
        stats_sizer.Add(ativos_panel, 1, wx.ALL | wx.EXPAND, 10)
        
        main_sizer.Add(stats_sizer, 0, wx.EXPAND | wx.ALL, 20)
        
        # Ações Rápidas
        actions_title = wx.StaticText(self, label="Ações Rápidas")
        font = actions_title.GetFont()
        font.SetPointSize(14)
        font.SetWeight(wx.FONTWEIGHT_BOLD)
        actions_title.SetFont(font)
        main_sizer.Add(actions_title, 0, wx.ALL, 20)
        
        # Botões de ação
        actions_sizer = wx.BoxSizer(wx.HORIZONTAL)
        
        self.btn_novo_aluno = wx.Button(self, label="+ Novo Aluno", size=(150, 40))
        self.btn_novo_colaborador = wx.Button(self, label="+ Novo Colaborador", size=(150, 40))
        self.btn_relatorios = wx.Button(self, label="📊 Relatórios", size=(150, 40))
        
        self.btn_novo_aluno.Bind(wx.EVT_BUTTON, self.on_novo_aluno)
        self.btn_novo_colaborador.Bind(wx.EVT_BUTTON, self.on_novo_colaborador)
        self.btn_relatorios.Bind(wx.EVT_BUTTON, self.on_relatorios)
        
        actions_sizer.Add(self.btn_novo_aluno, 0, wx.ALL, 10)
        actions_sizer.Add(self.btn_novo_colaborador, 0, wx.ALL, 10)
        actions_sizer.Add(self.btn_relatorios, 0, wx.ALL, 10)
        
        main_sizer.Add(actions_sizer, 0, wx.ALL | wx.CENTER, 20)
        
        # Aniversariantes do Mês
        mes_atual = datetime.now().strftime('%B')
        meses_pt = {
            'January': 'Janeiro', 'February': 'Fevereiro', 'March': 'Março',
            'April': 'Abril', 'May': 'Maio', 'June': 'Junho',
            'July': 'Julho', 'August': 'Agosto', 'September': 'Setembro',
            'October': 'Outubro', 'November': 'Novembro', 'December': 'Dezembro'
        }
        mes_pt = meses_pt.get(mes_atual, mes_atual)
        
        recent_title = wx.StaticText(self, label=f"Aniversariantes de {mes_pt}")
        font = recent_title.GetFont()
        font.SetPointSize(14)
        font.SetWeight(wx.FONTWEIGHT_BOLD)
        recent_title.SetFont(font)
        # Removido: título geral acima das listas
        # main_sizer.Add(recent_title, 0, wx.ALL, 20)
        
        # Criar um sizer horizontal para colocar aniversariantes e audiências lado a lado
        listas_sizer = wx.BoxSizer(wx.HORIZONTAL)

        # Coluna esquerda: título centralizado + lista de aniversariantes
        left_col = wx.BoxSizer(wx.VERTICAL)
        left_col.Add(recent_title, 0, wx.ALL | wx.CENTER, 5)
        self.list_aniversariantes = wx.ListCtrl(self, style=wx.LC_REPORT | wx.LC_SINGLE_SEL)
        self.list_aniversariantes.AppendColumn("Nome", width=250)
        self.list_aniversariantes.AppendColumn("Data Nascimento", width=150)
        left_col.Add(self.list_aniversariantes, 1, wx.EXPAND | wx.ALL, 10)
        listas_sizer.Add(left_col, 1, wx.EXPAND | wx.ALL, 10)

        # Coluna direita: título “Audiências do dia” centralizado + lista de audiências
        aud_title = wx.StaticText(self, label="Audiências do dia")
        aud_font = aud_title.GetFont()
        aud_font.SetPointSize(14)
        aud_font.SetWeight(wx.FONTWEIGHT_BOLD)
        aud_title.SetFont(aud_font)
        right_col = wx.BoxSizer(wx.VERTICAL)
        right_col.Add(aud_title, 0, wx.ALL | wx.CENTER, 5)
        self.list_audiencias_hoje = wx.ListCtrl(self, style=wx.LC_REPORT | wx.LC_SINGLE_SEL)
        self.list_audiencias_hoje.AppendColumn("Processo", width=180)
        self.list_audiencias_hoje.AppendColumn("Data/Hora", width=140)
        self.list_audiencias_hoje.AppendColumn("Status", width=120)
        right_col.Add(self.list_audiencias_hoje, 1, wx.EXPAND | wx.ALL, 10)
        # Duplo clique abre o processo correspondente
        self.list_audiencias_hoje.Bind(wx.EVT_LIST_ITEM_ACTIVATED, self.on_audiencia_hoje_activated)
        listas_sizer.Add(right_col, 1, wx.EXPAND | wx.ALL, 10)

        # Substitui o add anterior pela nova disposição lado a lado
        main_sizer.Add(listas_sizer, 1, wx.EXPAND | wx.ALL, 20)
        
        self.SetSizer(main_sizer)
    
    def create_stat_card(self, titulo, valor, descricao):
        """Cria um card de estatística"""
        panel = wx.Panel(self)
        panel.SetBackgroundColour(wx.Colour(240, 240, 240))
        
        sizer = wx.BoxSizer(wx.VERTICAL)
        
        # Título
        title_text = wx.StaticText(panel, label=titulo)
        font = title_text.GetFont()
        font.SetPointSize(12)
        font.SetWeight(wx.FONTWEIGHT_BOLD)
        title_text.SetFont(font)
        sizer.Add(title_text, 0, wx.ALL | wx.CENTER, 10)
        
        # Valor
        value_text = wx.StaticText(panel, label=valor)
        font = value_text.GetFont()
        font.SetPointSize(24)
        font.SetWeight(wx.FONTWEIGHT_BOLD)
        value_text.SetFont(font)
        value_text.SetForegroundColour(wx.Colour(46, 134, 171))
        sizer.Add(value_text, 0, wx.ALL | wx.CENTER, 5)
        
        # Descrição
        desc_text = wx.StaticText(panel, label=descricao)
        font = desc_text.GetFont()
        font.SetPointSize(9)
        desc_text.SetFont(font)
        desc_text.SetForegroundColour(wx.Colour(100, 100, 100))
        sizer.Add(desc_text, 0, wx.ALL | wx.CENTER, 10)
        
        panel.SetSizer(sizer)
        
        # Armazenar referência para atualização
        if titulo == "Alunos":
            self.alunos_value = value_text
        elif titulo == "Colaboradores":
            self.colaboradores_value = value_text
        elif titulo == "Ativos":
            self.ativos_value = value_text
        
        return panel
    
    def atualizar_estatisticas(self):
        """Atualiza as estatísticas do dashboard"""
        try:
            # Contar alunos
            total_alunos = Aluno.contar_total()
            alunos_ativos = Aluno.contar_ativos()
            
            # Contar colaboradores
            total_colaboradores = Colaborador.contar_total()
            colaboradores_ativos = Colaborador.contar_ativos()
            
            # Atualizar valores
            self.alunos_value.SetLabel(str(total_alunos))
            self.colaboradores_value.SetLabel(str(total_colaboradores))
            self.ativos_value.SetLabel(str(alunos_ativos + colaboradores_ativos))
            
        except Exception as e:
            print(f"Erro ao atualizar estatísticas: {e}")
    
    def on_novo_aluno(self, event):
        """Abre módulo de alunos para novo cadastro"""
        parent = self.GetParent()
        while parent and not hasattr(parent, 'show_alunos'):
            parent = parent.GetParent()
        
        if parent and hasattr(parent, 'show_alunos'):
            parent.show_alunos()
            # Simular clique no botão novo
            if hasattr(parent, 'current_panel') and hasattr(parent.current_panel, 'on_novo'):
                parent.current_panel.on_novo(None)
    
    def on_novo_colaborador(self, event):
        """Abre módulo de colaboradores para novo cadastro"""
        parent = self.GetParent()
        while parent and not hasattr(parent, 'show_colaboradores'):
            parent = parent.GetParent()
        
        if parent and hasattr(parent, 'show_colaboradores'):
            parent.show_colaboradores()
            # Simular clique no botão novo
            if hasattr(parent, 'current_panel') and hasattr(parent.current_panel, 'on_novo'):
                parent.current_panel.on_novo(None)
    
    def on_relatorios(self, event):
        """Abre módulo de relatórios"""
        wx.MessageBox("Módulo de Relatórios em desenvolvimento!", "Informação", wx.OK | wx.ICON_INFORMATION)

    def carregar_aniversariantes(self):
        """Carrega os aniversariantes do mês atual"""
        try:
            self.list_aniversariantes.DeleteAllItems()
            mes_atual = datetime.now().month
            aniversariantes = []
            
            # Buscar colaboradores aniversariantes
            colaboradores = Colaborador.carregar_todos()
            for colab_data in colaboradores:
                if colab_data.get('nascimento'):
                    try:
                        nascimento = datetime.strptime(colab_data['nascimento'], '%d/%m/%Y')
                        if nascimento.month == mes_atual:
                            aniversariantes.append({
                                'nome': colab_data.get('nome', ''),
                                'tipo': 'Colaborador',
                                'nascimento': colab_data['nascimento'],
                                'idade': colab_data.get('idade', ''),
                                'cargo_curso': colab_data.get('cargo', ''),
                                'dia': nascimento.day
                            })
                    except ValueError:
                        continue
            
            # Buscar alunos aniversariantes
            alunos = Aluno.carregar_todos()
            for aluno in alunos:
                if aluno.nascimento:
                    try:
                        nascimento = datetime.strptime(aluno.nascimento, '%d/%m/%Y')
                        if nascimento.month == mes_atual:
                            aniversariantes.append({
                                'nome': aluno.nome or '',
                                'tipo': 'Aluno',
                                'nascimento': aluno.nascimento,
                                'idade': aluno.idade or '',
                                'cargo_curso': aluno.curso or '',
                                'dia': nascimento.day
                            })
                    except ValueError:
                        continue
            
            # Ordenar por dia do aniversário
            aniversariantes.sort(key=lambda x: x['dia'])
            
            # Adicionar à lista
            for i, aniversariante in enumerate(aniversariantes):
                index = self.list_aniversariantes.InsertItem(i, aniversariante['nome'])
                self.list_aniversariantes.SetItem(index, 1, aniversariante['nascimento'])
                
                # Colorir linha baseado no tipo
                if aniversariante['tipo'] == 'Colaborador':
                    self.list_aniversariantes.SetItemTextColour(index, wx.Colour(46, 134, 171))
                else:
                    self.list_aniversariantes.SetItemTextColour(index, wx.Colour(34, 139, 34))
            
            # Mostrar mensagem se não houver aniversariantes
            if not aniversariantes:
                index = self.list_aniversariantes.InsertItem(0, "Nenhum aniversariante este mês")
                self.list_aniversariantes.SetItem(index, 1, "")
                self.list_aniversariantes.SetItemTextColour(index, wx.Colour(128, 128, 128))
                
        except Exception as e:
            print(f"Erro ao carregar aniversariantes: {e}")

    def carregar_audiencias_hoje(self):
        """Carrega audiências agendadas para o dia atual a partir de processos.json"""
        try:
            import os, json
            data_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "data")
            processos_json = os.path.join(data_dir, "processos.json")

            self.list_audiencias_hoje.DeleteAllItems()
            hoje = datetime.now().strftime("%d/%m/%Y")
            if not os.path.exists(processos_json):
                return

            with open(processos_json, "r", encoding="utf-8") as f:
                processos = json.load(f)

            auds_do_dia = []
            for p in processos:
                numero = p.get("numero", "")
                for aud in p.get("audiencias", []) or []:
                    data_hora = aud.get("data_hora") or ""
                    if data_hora[:10] == hoje:
                        auds_do_dia.append({
                            "processo": numero,
                            "data_hora": data_hora,
                            "status": aud.get("status", "Agendada")
                        })

            for i, a in enumerate(auds_do_dia):
                idx = self.list_audiencias_hoje.InsertItem(i, a["processo"])
                self.list_audiencias_hoje.SetItem(idx, 1, a["data_hora"])
                self.list_audiencias_hoje.SetItem(idx, 2, a["status"])

            if not auds_do_dia:
                idx = self.list_audiencias_hoje.InsertItem(0, "Nenhuma audiência hoje")
                self.list_audiencias_hoje.SetItem(idx, 1, "")
                self.list_audiencias_hoje.SetItem(idx, 2, "")
        except Exception as e:
            print(f"Erro ao carregar audiências do dia: {e}")

    def on_audiencia_hoje_activated(self, event):
        idx = event.GetIndex()
        if idx < 0:
            return
        numero = self.list_audiencias_hoje.GetItemText(idx, 0).strip()
        if not numero or numero == "Nenhuma audiência hoje":
            return

        # Encontrar janela principal com método show_processos
        parent = self.GetParent()
        while parent and not hasattr(parent, 'show_processos'):
            parent = parent.GetParent()
        if not parent or not hasattr(parent, 'show_processos'):
            wx.MessageBox("Não foi possível abrir o módulo de processos.", "Erro", wx.OK | wx.ICON_ERROR)
            return

        # Abrir painel de Processos
        parent.show_processos()

        # Abrir o processo pelo número (como se fosse pela lista)
        if hasattr(parent, 'current_panel') and hasattr(parent.current_panel, 'abrir_processo_por_numero'):
            parent.current_panel.abrir_processo_por_numero(numero)
        else:
            wx.MessageBox("Painel de processos não está disponível.", "Erro", wx.OK | wx.ICON_ERROR)