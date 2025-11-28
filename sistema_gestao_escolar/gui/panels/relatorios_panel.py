import wx
import wx.grid
import wx.adv
import json
import os
from datetime import datetime, timedelta
import pandas as pd
from models.colaborador import Colaborador
from models.aluno import Aluno
from models.contrato_aluno import ContratoAluno
from models.ponto_eletronico import PontoEletronico
import matplotlib.pyplot as plt
from matplotlib.backends.backend_wxagg import FigureCanvasWxAgg as FigureCanvas
from matplotlib.figure import Figure
import seaborn as sns
from config.settings import SETORES, CARGOS

class RelatoriosPanel(wx.Panel):
    def __init__(self, parent):
        super().__init__(parent)
        self.init_ui()
        
    def init_ui(self):
        # Notebook para organizar os relatórios
        notebook = wx.Notebook(self)
        
        # Abas dos relatórios
        self.create_colaboradores_tab(notebook)
        self.create_alunos_tab(notebook)
        self.create_financeiro_tab(notebook)
        self.create_ponto_tab(notebook)
        self.create_dashboard_tab(notebook)
        
        # Layout principal
        sizer = wx.BoxSizer(wx.VERTICAL)
        sizer.Add(notebook, 1, wx.EXPAND | wx.ALL, 5)
        self.SetSizer(sizer)
        
    def create_colaboradores_tab(self, notebook):
        """Aba de relatórios de colaboradores"""
        panel = wx.Panel(notebook)
        notebook.AddPage(panel, "Colaboradores")
        
        # Controles de filtro
        filter_box = wx.StaticBox(panel, label="Filtros")
        filter_sizer = wx.StaticBoxSizer(filter_box, wx.VERTICAL)
        
        # Filtros em linha
        filter_line1 = wx.BoxSizer(wx.HORIZONTAL)
        
        # Filtro por setor
        filter_line1.Add(wx.StaticText(panel, label="Setor:"), 0, wx.ALIGN_CENTER_VERTICAL | wx.ALL, 5)
        setores_choices = ["Todos"] + SETORES
        self.setor_choice = wx.Choice(panel, choices=setores_choices)
        self.setor_choice.SetSelection(0)
        filter_line1.Add(self.setor_choice, 0, wx.ALL, 5)
        
        # Filtro por cargo
        filter_line1.Add(wx.StaticText(panel, label="Cargo:"), 0, wx.ALIGN_CENTER_VERTICAL | wx.ALL, 5)
        cargos_choices = ["Todos"] + CARGOS
        self.cargo_choice = wx.Choice(panel, choices=cargos_choices)
        self.cargo_choice.SetSelection(0)
        filter_line1.Add(self.cargo_choice, 0, wx.ALL, 5)
        
        # Filtro por status
        filter_line1.Add(wx.StaticText(panel, label="Status:"), 0, wx.ALIGN_CENTER_VERTICAL | wx.ALL, 5)
        self.status_choice = wx.Choice(panel, choices=["Todos", "Ativo", "Inativo"])
        self.status_choice.SetSelection(0)
        filter_line1.Add(self.status_choice, 0, wx.ALL, 5)
        
        filter_sizer.Add(filter_line1, 0, wx.EXPAND | wx.ALL, 5)
        
        # Botões de relatório
        btn_sizer = wx.BoxSizer(wx.HORIZONTAL)
        
        self.btn_lista_colaboradores = wx.Button(panel, label="Lista de Colaboradores")
        self.btn_lista_colaboradores.Bind(wx.EVT_BUTTON, self.on_relatorio_lista_colaboradores)
        btn_sizer.Add(self.btn_lista_colaboradores, 0, wx.ALL, 5)
        
        self.btn_aniversariantes = wx.Button(panel, label="Aniversariantes do Mês")
        self.btn_aniversariantes.Bind(wx.EVT_BUTTON, self.on_relatorio_aniversariantes_colaboradores)
        btn_sizer.Add(self.btn_aniversariantes, 0, wx.ALL, 5)
        
        self.btn_folha_pagamento = wx.Button(panel, label="Folha de Pagamento")
        self.btn_folha_pagamento.Bind(wx.EVT_BUTTON, self.on_relatorio_folha_pagamento)
        btn_sizer.Add(self.btn_folha_pagamento, 0, wx.ALL, 5)
        
        self.btn_beneficios = wx.Button(panel, label="Relatório de Benefícios")
        self.btn_beneficios.Bind(wx.EVT_BUTTON, self.on_relatorio_beneficios)
        btn_sizer.Add(self.btn_beneficios, 0, wx.ALL, 5)
        
        filter_sizer.Add(btn_sizer, 0, wx.EXPAND | wx.ALL, 5)
        
        # Grid para exibir resultados
        self.grid_colaboradores = wx.grid.Grid(panel)
        self.grid_colaboradores.CreateGrid(0, 10)
        self.grid_colaboradores.SetColLabelValue(0, "Código")
        self.grid_colaboradores.SetColLabelValue(1, "Nome")
        self.grid_colaboradores.SetColLabelValue(2, "CPF")
        self.grid_colaboradores.SetColLabelValue(3, "Cargo")
        self.grid_colaboradores.SetColLabelValue(4, "Setor")
        self.grid_colaboradores.SetColLabelValue(5, "Salário")
        self.grid_colaboradores.SetColLabelValue(6, "Data Admissão")
        self.grid_colaboradores.SetColLabelValue(7, "Tempo Empresa")
        self.grid_colaboradores.SetColLabelValue(8, "Status")
        self.grid_colaboradores.SetColLabelValue(9, "Benefícios")
        
        # Botões de exportação
        export_sizer = wx.BoxSizer(wx.HORIZONTAL)
        
        self.btn_export_excel = wx.Button(panel, label="Exportar Excel")
        self.btn_export_excel.Bind(wx.EVT_BUTTON, self.on_export_excel_colaboradores)
        export_sizer.Add(self.btn_export_excel, 0, wx.ALL, 5)
        
        self.btn_export_pdf = wx.Button(panel, label="Exportar PDF")
        self.btn_export_pdf.Bind(wx.EVT_BUTTON, self.on_export_pdf_colaboradores)
        export_sizer.Add(self.btn_export_pdf, 0, wx.ALL, 5)
        
        self.btn_print = wx.Button(panel, label="Imprimir")
        self.btn_print.Bind(wx.EVT_BUTTON, self.on_print_colaboradores)
        export_sizer.Add(self.btn_print, 0, wx.ALL, 5)
        
        # Layout da aba
        sizer = wx.BoxSizer(wx.VERTICAL)
        sizer.Add(filter_sizer, 0, wx.EXPAND | wx.ALL, 5)
        sizer.Add(self.grid_colaboradores, 1, wx.EXPAND | wx.ALL, 5)
        sizer.Add(export_sizer, 0, wx.EXPAND | wx.ALL, 5)
        panel.SetSizer(sizer)
        
    def create_alunos_tab(self, notebook):
        """Aba de relatórios de alunos"""
        panel = wx.Panel(notebook)
        notebook.AddPage(panel, "Alunos")
        
        # Controles de filtro
        filter_box = wx.StaticBox(panel, label="Filtros")
        filter_sizer = wx.StaticBoxSizer(filter_box, wx.VERTICAL)
        
        # Filtros em linha
        filter_line1 = wx.BoxSizer(wx.HORIZONTAL)
        
        # Filtro por turma - buscar turmas criadas dinamicamente
        filter_line1.Add(wx.StaticText(panel, label="Turma:"), 0, wx.ALIGN_CENTER_VERTICAL | wx.ALL, 5)
        turmas_disponiveis = self.carregar_turmas_disponiveis()
        self.turma_choice = wx.Choice(panel, choices=["Todas"] + turmas_disponiveis)
        self.turma_choice.SetSelection(0)
        filter_line1.Add(self.turma_choice, 0, wx.ALL, 5)
        
        # Filtro por status - apenas Ativo e Inativo
        filter_line1.Add(wx.StaticText(panel, label="Status:"), 0, wx.ALIGN_CENTER_VERTICAL | wx.ALL, 5)
        self.status_aluno_choice = wx.Choice(panel, choices=["Todos", "Ativo", "Inativo"])
        self.status_aluno_choice.SetSelection(0)
        filter_line1.Add(self.status_aluno_choice, 0, wx.ALL, 5)
        
        filter_sizer.Add(filter_line1, 0, wx.EXPAND | wx.ALL, 5)
        
        # Botões de relatório
        btn_sizer = wx.BoxSizer(wx.HORIZONTAL)
        
        self.btn_lista_alunos = wx.Button(panel, label="Lista de Alunos")
        self.btn_lista_alunos.Bind(wx.EVT_BUTTON, self.on_relatorio_lista_alunos)
        btn_sizer.Add(self.btn_lista_alunos, 0, wx.ALL, 5)
        
        self.btn_aniversariantes_alunos = wx.Button(panel, label="Aniversariantes do Mês")
        self.btn_aniversariantes_alunos.Bind(wx.EVT_BUTTON, self.on_relatorio_aniversariantes_alunos)
        btn_sizer.Add(self.btn_aniversariantes_alunos, 0, wx.ALL, 5)
        
        self.btn_frequencia = wx.Button(panel, label="Relatório de Frequência")
        self.btn_frequencia.Bind(wx.EVT_BUTTON, self.on_relatorio_frequencia)
        btn_sizer.Add(self.btn_frequencia, 0, wx.ALL, 5)
        
        self.btn_inadimplencia = wx.Button(panel, label="Inadimplência")
        self.btn_inadimplencia.Bind(wx.EVT_BUTTON, self.on_relatorio_inadimplencia)
        btn_sizer.Add(self.btn_inadimplencia, 0, wx.ALL, 5)
        
        filter_sizer.Add(btn_sizer, 0, wx.EXPAND | wx.ALL, 5)
        
        # Grid para exibir resultados - removido Responsável e Mensalidade
        self.grid_alunos = wx.grid.Grid(panel)
        self.grid_alunos.CreateGrid(0, 6)
        self.grid_alunos.SetColLabelValue(0, "Matrícula")
        self.grid_alunos.SetColLabelValue(1, "Nome")
        self.grid_alunos.SetColLabelValue(2, "CPF")
        self.grid_alunos.SetColLabelValue(3, "Turma")
        self.grid_alunos.SetColLabelValue(4, "Data Nascimento")
        self.grid_alunos.SetColLabelValue(5, "Status")
        
        # Botões de exportação
        export_sizer = wx.BoxSizer(wx.HORIZONTAL)
        
        self.btn_export_excel_alunos = wx.Button(panel, label="Exportar Excel")
        self.btn_export_excel_alunos.Bind(wx.EVT_BUTTON, self.on_export_excel_alunos)
        export_sizer.Add(self.btn_export_excel_alunos, 0, wx.ALL, 5)
        
        self.btn_export_pdf_alunos = wx.Button(panel, label="Exportar PDF")
        self.btn_export_pdf_alunos.Bind(wx.EVT_BUTTON, self.on_export_pdf_alunos)
        export_sizer.Add(self.btn_export_pdf_alunos, 0, wx.ALL, 5)
        
        # Layout da aba
        sizer = wx.BoxSizer(wx.VERTICAL)
        sizer.Add(filter_sizer, 0, wx.EXPAND | wx.ALL, 5)
        sizer.Add(self.grid_alunos, 1, wx.EXPAND | wx.ALL, 5)
        sizer.Add(export_sizer, 0, wx.EXPAND | wx.ALL, 5)
        panel.SetSizer(sizer)
        
    def create_financeiro_tab(self, notebook):
        """Aba de relatórios financeiros"""
        panel = wx.Panel(notebook)
        notebook.AddPage(panel, "Financeiro")
        
        # Controles de período
        period_box = wx.StaticBox(panel, label="Período")
        period_sizer = wx.StaticBoxSizer(period_box, wx.HORIZONTAL)
        
        period_sizer.Add(wx.StaticText(panel, label="De:"), 0, wx.ALIGN_CENTER_VERTICAL | wx.ALL, 5)
        self.data_inicio = wx.adv.DatePickerCtrl(panel)
        period_sizer.Add(self.data_inicio, 0, wx.ALL, 5)
        
        period_sizer.Add(wx.StaticText(panel, label="Até:"), 0, wx.ALIGN_CENTER_VERTICAL | wx.ALL, 5)
        self.data_fim = wx.adv.DatePickerCtrl(panel)
        period_sizer.Add(self.data_fim, 0, wx.ALL, 5)
        
        # Botões de relatório financeiro
        btn_sizer = wx.BoxSizer(wx.HORIZONTAL)
        
        self.btn_receitas = wx.Button(panel, label="Receitas")
        self.btn_receitas.Bind(wx.EVT_BUTTON, self.on_relatorio_receitas)
        btn_sizer.Add(self.btn_receitas, 0, wx.ALL, 5)
        
        self.btn_despesas = wx.Button(panel, label="Despesas")
        self.btn_despesas.Bind(wx.EVT_BUTTON, self.on_relatorio_despesas)
        btn_sizer.Add(self.btn_despesas, 0, wx.ALL, 5)
        
        self.btn_fluxo_caixa = wx.Button(panel, label="Fluxo de Caixa")
        self.btn_fluxo_caixa.Bind(wx.EVT_BUTTON, self.on_relatorio_fluxo_caixa)
        btn_sizer.Add(self.btn_fluxo_caixa, 0, wx.ALL, 5)
        
        self.btn_inadimplentes = wx.Button(panel, label="Inadimplentes")
        self.btn_inadimplentes.Bind(wx.EVT_BUTTON, self.on_relatorio_inadimplentes)
        btn_sizer.Add(self.btn_inadimplentes, 0, wx.ALL, 5)
        
        # Grid para resultados financeiros
        self.grid_financeiro = wx.grid.Grid(panel)
        self.grid_financeiro.CreateGrid(0, 8)
        self.grid_financeiro.SetColLabelValue(0, "Data")
        self.grid_financeiro.SetColLabelValue(1, "Tipo")
        self.grid_financeiro.SetColLabelValue(2, "Descrição")
        self.grid_financeiro.SetColLabelValue(3, "Categoria")
        self.grid_financeiro.SetColLabelValue(4, "Valor")
        self.grid_financeiro.SetColLabelValue(5, "Status")
        self.grid_financeiro.SetColLabelValue(6, "Responsável")
        self.grid_financeiro.SetColLabelValue(7, "Observações")
        
        # Painel de resumo financeiro
        resumo_box = wx.StaticBox(panel, label="Resumo Financeiro")
        resumo_sizer = wx.StaticBoxSizer(resumo_box, wx.HORIZONTAL)
        
        self.lbl_total_receitas = wx.StaticText(panel, label="Total Receitas: R$ 0,00")
        resumo_sizer.Add(self.lbl_total_receitas, 0, wx.ALL, 10)
        
        self.lbl_total_despesas = wx.StaticText(panel, label="Total Despesas: R$ 0,00")
        resumo_sizer.Add(self.lbl_total_despesas, 0, wx.ALL, 10)
        
        self.lbl_saldo = wx.StaticText(panel, label="Saldo: R$ 0,00")
        resumo_sizer.Add(self.lbl_saldo, 0, wx.ALL, 10)
        
        # Layout da aba
        sizer = wx.BoxSizer(wx.VERTICAL)
        sizer.Add(period_sizer, 0, wx.EXPAND | wx.ALL, 5)
        sizer.Add(btn_sizer, 0, wx.EXPAND | wx.ALL, 5)
        sizer.Add(self.grid_financeiro, 1, wx.EXPAND | wx.ALL, 5)
        sizer.Add(resumo_sizer, 0, wx.EXPAND | wx.ALL, 5)
        panel.SetSizer(sizer)
        
    def create_ponto_tab(self, notebook):
        """Aba de relatórios de ponto eletrônico"""
        panel = wx.Panel(notebook)
        notebook.AddPage(panel, "Ponto Eletrônico")
        
        # Controles de filtro
        filter_box = wx.StaticBox(panel, label="Filtros")
        filter_sizer = wx.StaticBoxSizer(filter_box, wx.VERTICAL)
        
        # Linha 1 - Colaborador e período
        filter_line1 = wx.BoxSizer(wx.HORIZONTAL)
        
        filter_line1.Add(wx.StaticText(panel, label="Colaborador:"), 0, wx.ALIGN_CENTER_VERTICAL | wx.ALL, 5)
        self.colaborador_choice = wx.Choice(panel, choices=["Todos"])
        self.colaborador_choice.SetSelection(0)
        filter_line1.Add(self.colaborador_choice, 1, wx.ALL, 5)
        
        filter_line1.Add(wx.StaticText(panel, label="Mês/Ano:"), 0, wx.ALIGN_CENTER_VERTICAL | wx.ALL, 5)
        self.mes_ano_ctrl = wx.TextCtrl(panel, value=datetime.now().strftime("%m/%Y"))
        filter_line1.Add(self.mes_ano_ctrl, 0, wx.ALL, 5)
        
        filter_sizer.Add(filter_line1, 0, wx.EXPAND | wx.ALL, 5)
        
        # Botões de relatório
        btn_sizer = wx.BoxSizer(wx.HORIZONTAL)
        
        self.btn_espelho_ponto = wx.Button(panel, label="Espelho de Ponto")
        self.btn_espelho_ponto.Bind(wx.EVT_BUTTON, self.on_relatorio_espelho_ponto)
        btn_sizer.Add(self.btn_espelho_ponto, 0, wx.ALL, 5)
        
        self.btn_horas_extras = wx.Button(panel, label="Horas Extras")
        self.btn_horas_extras.Bind(wx.EVT_BUTTON, self.on_relatorio_horas_extras)
        btn_sizer.Add(self.btn_horas_extras, 0, wx.ALL, 5)
        
        self.btn_faltas = wx.Button(panel, label="Faltas e Atrasos")
        self.btn_faltas.Bind(wx.EVT_BUTTON, self.on_relatorio_faltas)
        btn_sizer.Add(self.btn_faltas, 0, wx.ALL, 5)
        
        self.btn_banco_horas = wx.Button(panel, label="Banco de Horas")
        self.btn_banco_horas.Bind(wx.EVT_BUTTON, self.on_relatorio_banco_horas)
        btn_sizer.Add(self.btn_banco_horas, 0, wx.ALL, 5)
        
        filter_sizer.Add(btn_sizer, 0, wx.EXPAND | wx.ALL, 5)
        
        # Grid para ponto eletrônico
        self.grid_ponto = wx.grid.Grid(panel)
        self.grid_ponto.CreateGrid(0, 10)
        self.grid_ponto.SetColLabelValue(0, "Data")
        self.grid_ponto.SetColLabelValue(1, "Colaborador")
        self.grid_ponto.SetColLabelValue(2, "Entrada")
        self.grid_ponto.SetColLabelValue(3, "Saída Almoço")
        self.grid_ponto.SetColLabelValue(4, "Volta Almoço")
        self.grid_ponto.SetColLabelValue(5, "Saída")
        self.grid_ponto.SetColLabelValue(6, "Horas Trabalhadas")
        self.grid_ponto.SetColLabelValue(7, "Horas Extras")
        self.grid_ponto.SetColLabelValue(8, "Atrasos")
        self.grid_ponto.SetColLabelValue(9, "Observações")
        
        # Layout da aba
        sizer = wx.BoxSizer(wx.VERTICAL)
        sizer.Add(filter_sizer, 0, wx.EXPAND | wx.ALL, 5)
        sizer.Add(self.grid_ponto, 1, wx.EXPAND | wx.ALL, 5)
        panel.SetSizer(sizer)
        
    def create_dashboard_tab(self, notebook):
        """Aba de dashboard com gráficos"""
        panel = wx.Panel(notebook)
        notebook.AddPage(panel, "Dashboard")
        
        # Criar figura matplotlib
        self.figure = Figure(figsize=(12, 8))
        self.canvas = FigureCanvas(panel, -1, self.figure)
        
        # Botões para diferentes gráficos
        btn_sizer = wx.BoxSizer(wx.HORIZONTAL)
        
        self.btn_grafico_colaboradores = wx.Button(panel, label="Colaboradores por Setor")
        self.btn_grafico_colaboradores.Bind(wx.EVT_BUTTON, self.on_grafico_colaboradores_setor)
        btn_sizer.Add(self.btn_grafico_colaboradores, 0, wx.ALL, 5)
        
        self.btn_grafico_alunos = wx.Button(panel, label="Alunos por Turma")
        self.btn_grafico_alunos.Bind(wx.EVT_BUTTON, self.on_grafico_alunos_turma)
        btn_sizer.Add(self.btn_grafico_alunos, 0, wx.ALL, 5)
        
        self.btn_grafico_financeiro = wx.Button(panel, label="Evolução Financeira")
        self.btn_grafico_financeiro.Bind(wx.EVT_BUTTON, self.on_grafico_financeiro)
        btn_sizer.Add(self.btn_grafico_financeiro, 0, wx.ALL, 5)
        
        self.btn_grafico_frequencia = wx.Button(panel, label="Frequência Mensal")
        self.btn_grafico_frequencia.Bind(wx.EVT_BUTTON, self.on_grafico_frequencia)
        btn_sizer.Add(self.btn_grafico_frequencia, 0, wx.ALL, 5)
        
        # Layout da aba
        sizer = wx.BoxSizer(wx.VERTICAL)
        sizer.Add(btn_sizer, 0, wx.EXPAND | wx.ALL, 5)
        sizer.Add(self.canvas, 1, wx.EXPAND | wx.ALL, 5)
        panel.SetSizer(sizer)
        
        # Carregar gráfico inicial
        self.on_grafico_colaboradores_setor(None)
        
    # Métodos de relatórios de colaboradores
    def on_relatorio_lista_colaboradores(self, event):
        """Gerar lista de colaboradores"""
        try:
            colaboradores = self.carregar_colaboradores()
            colaboradores_filtrados = self.aplicar_filtros_colaboradores(colaboradores)
            self.popular_grid_colaboradores(colaboradores_filtrados)
        except Exception as e:
            wx.MessageBox(f"Erro ao gerar relatório: {e}", "Erro", wx.OK | wx.ICON_ERROR)
            
    def on_relatorio_aniversariantes_colaboradores(self, event):
        """Gerar relatório de aniversariantes do mês"""
        try:
            colaboradores = self.carregar_colaboradores()
            colaboradores_filtrados = self.aplicar_filtros_colaboradores(colaboradores)
            mes_atual = datetime.now().month
            aniversariantes = [c for c in colaboradores_filtrados if datetime.strptime(c.get('data_nascimento', '01/01/1900'), '%d/%m/%Y').month == mes_atual]
            self.popular_grid_colaboradores(aniversariantes)
        except Exception as e:
            wx.MessageBox(f"Erro ao gerar relatório: {e}", "Erro", wx.OK | wx.ICON_ERROR)
            
    def on_relatorio_folha_pagamento(self, event):
        """Gerar relatório de folha de pagamento"""
        try:
            colaboradores = self.carregar_colaboradores()
            colaboradores_filtrados = self.aplicar_filtros_colaboradores(colaboradores)
            # Filtrar apenas colaboradores ativos (se não houver filtro de status específico)
            if self.status_choice.GetStringSelection() == "Todos":
                ativos = [c for c in colaboradores_filtrados if c.get('ativo', True)]
            else:
                ativos = colaboradores_filtrados
            self.popular_grid_colaboradores(ativos)
            
            # Calcular totais
            total_salarios = sum(float(c.get('salario', '0').replace('R$', '').replace('.', '').replace(',', '.')) for c in ativos)
            total_beneficios = sum(float(c.get('valor_total_beneficios', '0').replace('R$', '').replace('.', '').replace(',', '.')) for c in ativos)
            
            wx.MessageBox(f"Total Salários: R$ {total_salarios:,.2f}\nTotal Benefícios: R$ {total_beneficios:,.2f}\nTotal Geral: R$ {total_salarios + total_beneficios:,.2f}", 
                         "Resumo Folha de Pagamento", wx.OK | wx.ICON_INFORMATION)
        except Exception as e:
            wx.MessageBox(f"Erro ao gerar relatório: {e}", "Erro", wx.OK | wx.ICON_ERROR)
            
    def on_relatorio_beneficios(self, event):
        """Gerar relatório de benefícios"""
        try:
            colaboradores = self.carregar_colaboradores()
            colaboradores_filtrados = self.aplicar_filtros_colaboradores(colaboradores)
            # Filtrar colaboradores com benefícios
            com_beneficios = [c for c in colaboradores_filtrados if float(c.get('valor_total_beneficios', '0').replace('R$', '').replace('.', '').replace(',', '.')) > 0]
            self.popular_grid_colaboradores(com_beneficios)
        except Exception as e:
            wx.MessageBox(f"Erro ao gerar relatório: {e}", "Erro", wx.OK | wx.ICON_ERROR)
            
    # Métodos de relatórios de alunos
    def on_relatorio_lista_alunos(self, event):
        """Gerar lista de alunos com filtros aplicados"""
        try:
            alunos = self.carregar_alunos()
            alunos_filtrados = self.aplicar_filtros_alunos(alunos)
            self.popular_grid_alunos(alunos_filtrados)
        except Exception as e:
            wx.MessageBox(f"Erro ao gerar relatório: {e}", "Erro", wx.OK | wx.ICON_ERROR)
            
    def on_relatorio_aniversariantes_alunos(self, event):
        """Gerar relatório de aniversariantes do mês"""
        try:
            alunos = self.carregar_alunos()
            mes_atual = datetime.now().month
            aniversariantes = []
            
            for aluno in alunos:
                data_nasc = aluno.get('data_nascimento', '')
                if data_nasc:
                    try:
                        # Tentar diferentes formatos de data
                        if '/' in data_nasc:
                            data_obj = datetime.strptime(data_nasc, '%d/%m/%Y')
                        elif '-' in data_nasc:
                            data_obj = datetime.strptime(data_nasc, '%Y-%m-%d')
                        else:
                            continue
                        
                        if data_obj.month == mes_atual:
                            aniversariantes.append(aluno)
                    except ValueError:
                        continue
            
            # Aplicar filtros aos aniversariantes
            aniversariantes_filtrados = self.aplicar_filtros_alunos(aniversariantes)
            self.popular_grid_alunos(aniversariantes_filtrados)
        except Exception as e:
            wx.MessageBox(f"Erro ao gerar relatório: {e}", "Erro", wx.OK | wx.ICON_ERROR)
            
    def on_relatorio_frequencia(self, event):
        """Gerar relatório completo de alunos com análise de frequência"""
        try:
            # Diálogo de configuração do relatório
            dialog = wx.Dialog(self, title="Relatório de Alunos", size=(500, 520))
            panel = wx.Panel(dialog)
            
            # Layout principal
            main_sizer = wx.BoxSizer(wx.VERTICAL)
            
            # Título
            title = wx.StaticText(panel, label="Configurações do Relatório de Alunos")
            title_font = title.GetFont()
            title_font.SetWeight(wx.FONTWEIGHT_BOLD)
            title.SetFont(title_font)
            main_sizer.Add(title, 0, wx.ALL|wx.CENTER, 10)
            
            # Filtros
            filters_box = wx.StaticBox(panel, label="Filtros")
            filters_sizer = wx.StaticBoxSizer(filters_box, wx.VERTICAL)
            
            # Filtro por turma
            turma_sizer = wx.BoxSizer(wx.HORIZONTAL)
            turma_sizer.Add(wx.StaticText(panel, label="Turma:"), 0, wx.ALIGN_CENTER_VERTICAL|wx.ALL, 5)
            turmas_disponiveis = self.carregar_turmas_disponiveis()
            turma_choice = wx.Choice(panel, choices=["Todas"] + turmas_disponiveis)
            turma_choice.SetSelection(0)
            turma_sizer.Add(turma_choice, 1, wx.EXPAND|wx.ALL, 5)
            filters_sizer.Add(turma_sizer, 0, wx.EXPAND|wx.ALL, 5)
            
            # Filtro por status
            status_sizer = wx.BoxSizer(wx.HORIZONTAL)
            status_sizer.Add(wx.StaticText(panel, label="Status:"), 0, wx.ALIGN_CENTER_VERTICAL|wx.ALL, 5)
            status_choice = wx.Choice(panel, choices=["Todos", "Ativo", "Inativo"])
            status_choice.SetSelection(0)
            status_sizer.Add(status_choice, 1, wx.EXPAND|wx.ALL, 5)
            filters_sizer.Add(status_sizer, 0, wx.EXPAND|wx.ALL, 5)
            
            # Período para análise de frequência
            periodo_sizer = wx.FlexGridSizer(2, 4, 5, 5)
            periodo_sizer.Add(wx.StaticText(panel, label="Período:"), 0, wx.ALIGN_CENTER_VERTICAL)
            
            mes_inicial = wx.Choice(panel, choices=[f"{i:02d}" for i in range(1, 13)])
            mes_inicial.SetSelection(0)
            periodo_sizer.Add(mes_inicial, 0, wx.EXPAND)
            
            ano_inicial = wx.Choice(panel, choices=[str(i) for i in range(2013, datetime.now().year + 1)])
            ano_inicial.SetSelection(ano_inicial.GetCount() - 1)
            periodo_sizer.Add(ano_inicial, 0, wx.EXPAND)
            
            periodo_sizer.Add(wx.StaticText(panel, label="até"), 0, wx.ALIGN_CENTER_VERTICAL)
            
            mes_final = wx.Choice(panel, choices=[f"{i:02d}" for i in range(1, 13)])
            mes_final.SetSelection(datetime.now().month - 1)
            periodo_sizer.Add(mes_final, 0, wx.EXPAND)
            
            ano_final = wx.Choice(panel, choices=[str(i) for i in range(2013, datetime.now().year + 1)])
            ano_final.SetSelection(ano_final.GetCount() - 1)
            periodo_sizer.Add(ano_final, 0, wx.EXPAND)
            
            filters_sizer.Add(periodo_sizer, 0, wx.EXPAND|wx.ALL, 5)
            main_sizer.Add(filters_sizer, 0, wx.EXPAND|wx.ALL, 10)
            
            # Opções do relatório
            options_box = wx.StaticBox(panel, label="Opções do Relatório")
            options_sizer = wx.StaticBoxSizer(options_box, wx.VERTICAL)
            
            incluir_frequencia = wx.CheckBox(panel, label="Incluir análise de frequência")
            incluir_frequencia.SetValue(True)
            options_sizer.Add(incluir_frequencia, 0, wx.ALL, 5)
            
            incluir_desempenho = wx.CheckBox(panel, label="Incluir análise de desempenho")
            incluir_desempenho.SetValue(True)
            options_sizer.Add(incluir_desempenho, 0, wx.ALL, 5)
            
            incluir_estatisticas = wx.CheckBox(panel, label="Incluir estatísticas por turma")
            incluir_estatisticas.SetValue(True)
            options_sizer.Add(incluir_estatisticas, 0, wx.ALL, 5)
            
            incluir_graficos = wx.CheckBox(panel, label="Incluir gráficos")
            incluir_graficos.SetValue(True)
            options_sizer.Add(incluir_graficos, 0, wx.ALL, 5)
            
            detalhado_por_aluno = wx.CheckBox(panel, label="Relatório detalhado por aluno")
            detalhado_por_aluno.SetValue(False)
            options_sizer.Add(detalhado_por_aluno, 0, wx.ALL, 5)
            
            main_sizer.Add(options_sizer, 0, wx.EXPAND|wx.ALL, 10)
            
            # Botões
            btn_sizer = wx.BoxSizer(wx.HORIZONTAL)
            btn_ok = wx.Button(panel, wx.ID_OK, "Gerar Relatório")
            btn_cancel = wx.Button(panel, wx.ID_CANCEL, "Cancelar")
            btn_sizer.Add(btn_ok, 0, wx.ALL, 5)
            btn_sizer.Add(btn_cancel, 0, wx.ALL, 5)
            main_sizer.Add(btn_sizer, 0, wx.CENTER|wx.ALL, 10)
            
            panel.SetSizer(main_sizer)
            
            if dialog.ShowModal() == wx.ID_OK:
                # Obter valores selecionados
                turma_selecionada = turma_choice.GetStringSelection()
                status_selecionado = status_choice.GetStringSelection()
                
                mes_ini = int(mes_inicial.GetStringSelection())
                ano_ini = int(ano_inicial.GetStringSelection())
                mes_fim = int(mes_final.GetStringSelection())
                ano_fim = int(ano_final.GetStringSelection())
                
                # Carregar dados
                alunos = self.carregar_alunos()
                contratos = []
                arquivo_contratos = os.path.join("data", "contratos.json")
                if os.path.exists(arquivo_contratos):
                    with open(arquivo_contratos, 'r', encoding='utf-8') as f:
                        contratos = json.load(f)
                
                # Aplicar filtros
                alunos_filtrados = []
                for aluno in alunos:
                    # Filtro por status
                    if status_selecionado != "Todos":
                        aluno_ativo = aluno.get('ativo', True)
                        if status_selecionado == "Ativo" and not aluno_ativo:
                            continue
                        if status_selecionado == "Inativo" and aluno_ativo:
                            continue
                    
                    # Filtro por turma
                    if turma_selecionada != "Todas":
                        turma_aluno = self.buscar_turma_aluno(aluno.get('matricula', ''))
                        if turma_aluno != turma_selecionada:
                            continue
                    
                    alunos_filtrados.append(aluno)
                
                # Análise de dados
                total_alunos = len(alunos_filtrados)
                alunos_ativos = len([a for a in alunos_filtrados if a.get('ativo', True)])
                alunos_inativos = total_alunos - alunos_ativos
                
                # Estatísticas por turma
                estatisticas_turmas = {}
                for aluno in alunos_filtrados:
                    turma = self.buscar_turma_aluno(aluno.get('matricula', ''))
                    if turma not in estatisticas_turmas:
                        estatisticas_turmas[turma] = {
                            'total': 0,
                            'ativos': 0,
                            'inativos': 0,
                            'idades': [],
                            'generos': {'M': 0, 'F': 0}
                        }
                    
                    estatisticas_turmas[turma]['total'] += 1
                    if aluno.get('ativo', True):
                        estatisticas_turmas[turma]['ativos'] += 1
                    else:
                        estatisticas_turmas[turma]['inativos'] += 1
                    
                    # Calcular idade
                    data_nasc = aluno.get('data_nascimento', '')
                    if data_nasc:
                        try:
                            if '/' in data_nasc:
                                nasc_obj = datetime.strptime(data_nasc, '%d/%m/%Y')
                            else:
                                nasc_obj = datetime.strptime(data_nasc, '%Y-%m-%d')
                            idade = datetime.now().year - nasc_obj.year
                            estatisticas_turmas[turma]['idades'].append(idade)
                        except ValueError:
                            pass
                    
                    # Gênero
                    genero = aluno.get('genero', '').upper()
                    if genero in ['M', 'F']:
                        estatisticas_turmas[turma]['generos'][genero] += 1
                
                # Análise de frequência (simulada baseada em contratos)
                frequencia_dados = {}
                for aluno in alunos_filtrados:
                    matricula = aluno.get('matricula', '')
                    contrato_aluno = next((c for c in contratos if c.get('matricula') == matricula), None)
                    
                    if contrato_aluno:
                        # Simular frequência baseada em pagamentos em dia
                        pagamentos = contrato_aluno.get('pagamentos', {})
                        total_parcelas = len(contrato_aluno.get('vencimentos', {}))
                        parcelas_pagas = len([p for p in pagamentos.values() if p])
                        
                        if total_parcelas > 0:
                            frequencia_percent = (parcelas_pagas / total_parcelas) * 100
                        else:
                            frequencia_percent = 100  # Assume 100% se não há dados
                        
                        frequencia_dados[matricula] = {
                            'nome': aluno.get('nome', ''),
                            'turma': self.buscar_turma_aluno(matricula),
                            'frequencia': frequencia_percent,
                            'status_financeiro': 'Em dia' if frequencia_percent >= 80 else 'Irregular'
                        }
                
                # Criar janela de resultado
                result_frame = wx.Frame(self, title="Relatório de Alunos", size=(1000, 700))
                result_panel = wx.Panel(result_frame)
                
                if incluir_graficos.GetValue():
                    # Criar notebook para abas
                    notebook = wx.Notebook(result_panel)
                    
                    # Aba Resumo
                    resumo_panel = wx.Panel(notebook)
                    resumo_text = wx.TextCtrl(resumo_panel, style=wx.TE_MULTILINE | wx.TE_READONLY)
                    
                    # Aba Detalhado
                    detalhado_panel = wx.Panel(notebook)
                    detalhado_text = wx.TextCtrl(detalhado_panel, style=wx.TE_MULTILINE | wx.TE_READONLY)
                    
                    # Aba Gráficos
                    graficos_panel = wx.Panel(notebook)
                    
                    notebook.AddPage(resumo_panel, "Resumo")
                    notebook.AddPage(detalhado_panel, "Detalhado")
                    notebook.AddPage(graficos_panel, "Gráficos")
                    
                    # Layout das abas
                    resumo_sizer = wx.BoxSizer(wx.VERTICAL)
                    resumo_sizer.Add(resumo_text, 1, wx.EXPAND | wx.ALL, 5)
                    resumo_panel.SetSizer(resumo_sizer)
                    
                    detalhado_sizer = wx.BoxSizer(wx.VERTICAL)
                    detalhado_sizer.Add(detalhado_text, 1, wx.EXPAND | wx.ALL, 5)
                    detalhado_panel.SetSizer(detalhado_sizer)
                    
                    # Layout principal
                    main_result_sizer = wx.BoxSizer(wx.VERTICAL)
                    main_result_sizer.Add(notebook, 1, wx.EXPAND | wx.ALL, 5)
                else:
                    # Apenas texto sem gráficos
                    resumo_text = wx.TextCtrl(result_panel, style=wx.TE_MULTILINE | wx.TE_READONLY)
                    detalhado_text = resumo_text  # Usar o mesmo controle
                    
                    main_result_sizer = wx.BoxSizer(wx.VERTICAL)
                    main_result_sizer.Add(resumo_text, 1, wx.EXPAND | wx.ALL, 5)
                
                # Gerar conteúdo do relatório
                periodo_str = f"{mes_ini:02d}/{ano_ini} a {mes_fim:02d}/{ano_fim}"
                
                # Relatório Resumo
                relatorio_resumo = f"""RELATÓRIO DE ALUNOS - RESUMO
{'='*60}

Período: {periodo_str}
Filtros Aplicados:
- Turma: {turma_selecionada}
- Status: {status_selecionado}

ESTATÍSTICAS GERAIS
{'-'*30}
Total de Alunos: {total_alunos}
Alunos Ativos: {alunos_ativos}
Alunos Inativos: {alunos_inativos}
Percentual de Ativos: {(alunos_ativos/total_alunos*100) if total_alunos > 0 else 0:.1f}%

"""
                
                if incluir_estatisticas.GetValue():
                    relatorio_resumo += "ESTATÍSTICAS POR TURMA\n" + "-"*30 + "\n"
                    for turma, stats in estatisticas_turmas.items():
                        idade_media = sum(stats['idades']) / len(stats['idades']) if stats['idades'] else 0
                        relatorio_resumo += f"\nTurma: {turma}\n"
                        relatorio_resumo += f"  Total: {stats['total']} alunos\n"
                        relatorio_resumo += f"  Ativos: {stats['ativos']} | Inativos: {stats['inativos']}\n"
                        relatorio_resumo += f"  Idade Média: {idade_media:.1f} anos\n"
                        relatorio_resumo += f"  Gênero: {stats['generos']['M']} M | {stats['generos']['F']} F\n"
                
                if incluir_frequencia.GetValue():
                    # Análise de frequência
                    frequencias = [f['frequencia'] for f in frequencia_dados.values()]
                    if frequencias:
                        freq_media = sum(frequencias) / len(frequencias)
                        freq_alta = len([f for f in frequencias if f >= 90])
                        freq_media_range = len([f for f in frequencias if 70 <= f < 90])
                        freq_baixa = len([f for f in frequencias if f < 70])
                        
                        relatorio_resumo += f"\nANÁLISE DE FREQUÊNCIA\n{'-'*30}\n"
                        relatorio_resumo += f"Frequência Média: {freq_media:.1f}%\n"
                        relatorio_resumo += f"Frequência Alta (≥90%): {freq_alta} alunos\n"
                        relatorio_resumo += f"Frequência Média (70-89%): {freq_media_range} alunos\n"
                        relatorio_resumo += f"Frequência Baixa (<70%): {freq_baixa} alunos\n"
                
                resumo_text.SetValue(relatorio_resumo)
                
                # Relatório Detalhado
                if detalhado_por_aluno.GetValue():
                    relatorio_detalhado = f"""RELATÓRIO DE ALUNOS - DETALHADO
{'='*60}

Período: {periodo_str}

DETALHES POR ALUNO
{'-'*30}
"""
                    
                    for aluno in alunos_filtrados:
                        matricula = aluno.get('matricula', '')
                        nome = aluno.get('nome', '')
                        turma = self.buscar_turma_aluno(matricula)
                        status = "Ativo" if aluno.get('ativo', True) else "Inativo"
                        
                        relatorio_detalhado += f"\nMatrícula: {matricula}\n"
                        relatorio_detalhado += f"Nome: {nome}\n"
                        relatorio_detalhado += f"Turma: {turma}\n"
                        relatorio_detalhado += f"Status: {status}\n"
                        
                        if incluir_frequencia.GetValue() and matricula in frequencia_dados:
                            freq_data = frequencia_dados[matricula]
                            relatorio_detalhado += f"Frequência: {freq_data['frequencia']:.1f}%\n"
                            relatorio_detalhado += f"Status Financeiro: {freq_data['status_financeiro']}\n"
                        
                        relatorio_detalhado += "-" * 40 + "\n"
                    
                    detalhado_text.SetValue(relatorio_detalhado)
                else:
                    detalhado_text.SetValue(relatorio_resumo + "\n\nPara ver detalhes por aluno, marque a opção 'Relatório detalhado por aluno'.")
                
                # Gráficos
                if incluir_graficos.GetValue():
                    try:
                        fig = Figure(figsize=(12, 8))
                        
                        # Gráfico 1: Distribuição por Status
                        ax1 = fig.add_subplot(2, 2, 1)
                        status_labels = ['Ativos', 'Inativos']
                        status_values = [alunos_ativos, alunos_inativos]
                        ax1.pie(status_values, labels=status_labels, autopct='%1.1f%%', startangle=90)
                        ax1.set_title('Distribuição por Status')
                        
                        # Gráfico 2: Alunos por Turma
                        ax2 = fig.add_subplot(2, 2, 2)
                        turmas = list(estatisticas_turmas.keys())
                        totais_turma = [estatisticas_turmas[t]['total'] for t in turmas]
                        if turmas:
                            ax2.bar(turmas, totais_turma)
                            ax2.set_title('Alunos por Turma')
                            ax2.set_xlabel('Turma')
                            ax2.set_ylabel('Número de Alunos')
                            plt.setp(ax2.get_xticklabels(), rotation=45)
                        
                        # Gráfico 3: Distribuição de Frequência
                        if incluir_frequencia.GetValue() and frequencias:
                            ax3 = fig.add_subplot(2, 2, 3)
                            ax3.hist(frequencias, bins=10, edgecolor='black', alpha=0.7)
                            ax3.set_title('Distribuição de Frequência')
                            ax3.set_xlabel('Frequência (%)')
                            ax3.set_ylabel('Número de Alunos')
                        
                        # Gráfico 4: Distribuição por Gênero
                        ax4 = fig.add_subplot(2, 2, 4)
                        total_m = sum(stats['generos']['M'] for stats in estatisticas_turmas.values())
                        total_f = sum(stats['generos']['F'] for stats in estatisticas_turmas.values())
                        if total_m + total_f > 0:
                            genero_labels = ['Masculino', 'Feminino']
                            genero_values = [total_m, total_f]
                            ax4.pie(genero_values, labels=genero_labels, autopct='%1.1f%%', startangle=90)
                            ax4.set_title('Distribuição por Gênero')
                        
                        plt.tight_layout()
                        
                        # Adicionar gráfico ao painel
                        canvas = FigureCanvas(graficos_panel, -1, fig)
                        graficos_sizer = wx.BoxSizer(wx.VERTICAL)
                        graficos_sizer.Add(canvas, 1, wx.EXPAND)
                        graficos_panel.SetSizer(graficos_sizer)
                        
                    except Exception as e:
                        print(f"Erro ao gerar gráficos: {e}")
                
                # Botão de exportação
                export_btn = wx.Button(result_panel, label="Exportar para TXT")
                
                def on_export(event):
                    with wx.FileDialog(self, "Salvar relatório",
                                     wildcard="Arquivos de texto (*.txt)|*.txt",
                                     style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT) as fileDialog:
                        if fileDialog.ShowModal() == wx.ID_CANCEL:
                            return
                        
                        pathname = fileDialog.GetPath()
                        try:
                            with open(pathname, 'w', encoding='utf-8') as file:
                                file.write(resumo_text.GetValue())
                                if detalhado_por_aluno.GetValue():
                                    file.write("\n\n" + detalhado_text.GetValue())
                            wx.MessageBox(f"Relatório exportado para: {pathname}", "Sucesso", wx.OK | wx.ICON_INFORMATION)
                        except Exception as e:
                            wx.MessageBox(f"Erro ao exportar: {str(e)}", "Erro", wx.OK | wx.ICON_ERROR)
                
                export_btn.Bind(wx.EVT_BUTTON, on_export)
                main_result_sizer.Add(export_btn, 0, wx.CENTER | wx.ALL, 5)
                
                result_panel.SetSizer(main_result_sizer)
                result_frame.Show()
                
            dialog.Destroy()
            
        except Exception as e:
            wx.MessageBox(f"Erro ao gerar relatório: {str(e)}", "Erro", wx.OK | wx.ICON_ERROR)
        
    def on_relatorio_inadimplencia(self, event):
        """Gerar relatório de inadimplência"""
        try:
            # Carregar contratos
            arquivo_contratos = os.path.join('data', 'contratos.json')
            with open(arquivo_contratos, 'r', encoding='utf-8') as f:
                contratos = json.load(f)
            
            # Carregar alunos para obter nomes
            alunos = self.carregar_alunos()
            alunos_dict = {aluno.get('matricula', ''): aluno.get('nome', '') for aluno in alunos}
            
            # Analisar inadimplência
            inadimplentes = []
            data_atual = datetime.now()
            
            for contrato in contratos:
                matricula = contrato.get('matricula', '')
                nome_aluno = alunos_dict.get(matricula, 'Nome não encontrado')
                turma = contrato.get('turma', '')
                valor_final = contrato.get('valor_final', 'R$ 0,00')
                
                vencimentos = contrato.get('vencimentos', {})
                pagamentos = contrato.get('pagamentos', {})
                status_pagamentos = contrato.get('status_pagamentos', {})
                
                parcelas_atrasadas = []
                total_devido = 0
                
                # Verificar cada parcela
                for parcela, data_venc in vencimentos.items():
                    status = status_pagamentos.get(parcela, '')
                    data_pag = pagamentos.get(parcela, '  /  /    ')
                    
                    if status == 'Atrasado' or (data_pag.strip() == '/  /' or data_pag.strip() == '  /  /    '):
                        try:
                            # Verificar se realmente está vencida
                            data_vencimento = datetime.strptime(data_venc, '%d/%m/%Y')
                            if data_vencimento < data_atual:
                                dias_atraso = (data_atual - data_vencimento).days
                                
                                # Calcular valor da parcela (remover formatação)
                                valor_str = valor_final.replace('R$ ', '').replace(',', '.')
                                try:
                                    valor_parcela = float(valor_str)
                                except:
                                    valor_parcela = 0.0
                                
                                parcelas_atrasadas.append({
                                    'parcela': parcela,
                                    'vencimento': data_venc,
                                    'dias_atraso': dias_atraso,
                                    'valor': valor_parcela
                                })
                                total_devido += valor_parcela
                        except ValueError:
                            # Data inválida, pular
                            continue
                
                # Se há parcelas atrasadas, adicionar à lista
                if parcelas_atrasadas:
                    inadimplentes.append({
                        'matricula': matricula,
                        'nome': nome_aluno,
                        'turma': turma,
                        'parcelas_atrasadas': parcelas_atrasadas,
                        'total_devido': total_devido,
                        'qtd_parcelas': len(parcelas_atrasadas)
                    })
            
            # Ordenar por maior valor devido
            inadimplentes.sort(key=lambda x: x['total_devido'], reverse=True)
            
            # Gerar relatório
            relatorio = "RELATÓRIO DE INADIMPLÊNCIA\n"
            relatorio += f"Data: {data_atual.strftime('%d/%m/%Y %H:%M')}\n\n"
            relatorio += "=" * 100 + "\n\n"
            
            if not inadimplentes:
                relatorio += "Nenhum aluno inadimplente encontrado.\n"
            else:
                # Resumo geral
                total_inadimplentes = len(inadimplentes)
                valor_total_devido = sum(item['total_devido'] for item in inadimplentes)
                total_parcelas_atrasadas = sum(item['qtd_parcelas'] for item in inadimplentes)
                
                relatorio += "RESUMO GERAL:\n"
                relatorio += f"Total de alunos inadimplentes: {total_inadimplentes}\n"
                relatorio += f"Total de parcelas em atraso: {total_parcelas_atrasadas}\n"
                relatorio += f"Valor total devido: R$ {valor_total_devido:.2f}\n\n"
                relatorio += "=" * 100 + "\n\n"
                
                # Detalhamento por aluno
                relatorio += "DETALHAMENTO POR ALUNO:\n\n"
                
                for i, aluno in enumerate(inadimplentes, 1):
                    relatorio += f"{i}. MATRÍCULA: {aluno['matricula']} - {aluno['nome']}\n"
                    relatorio += f"   Turma: {aluno['turma']}\n"
                    relatorio += f"   Total devido: R$ {aluno['total_devido']:.2f}\n"
                    relatorio += f"   Parcelas em atraso: {aluno['qtd_parcelas']}\n\n"
                    
                    relatorio += f"   {'PARCELA':<8} {'VENCIMENTO':<12} {'DIAS ATRASO':<12} {'VALOR':<10}\n"
                    relatorio += f"   {'-'*8} {'-'*12} {'-'*12} {'-'*10}\n"
                    
                    for parcela_info in aluno['parcelas_atrasadas']:
                        relatorio += f"   {parcela_info['parcela']:<8} "
                        relatorio += f"{parcela_info['vencimento']:<12} "
                        relatorio += f"{parcela_info['dias_atraso']:<12} "
                        relatorio += f"R$ {parcela_info['valor']:.2f}\n"
                    
                    relatorio += "\n" + "-" * 80 + "\n\n"
                
                # Ranking dos maiores devedores
                relatorio += "TOP 10 MAIORES DEVEDORES:\n\n"
                for i, aluno in enumerate(inadimplentes[:10], 1):
                    relatorio += f"{i:2d}. {aluno['matricula']} - {aluno['nome']:<30} "
                    relatorio += f"R$ {aluno['total_devido']:>8.2f} ({aluno['qtd_parcelas']} parcelas)\n"
            
            # Exibir relatório
            dialog = wx.Dialog(self, title="Relatório de Inadimplência", size=(900, 600))
            text_ctrl = wx.TextCtrl(dialog, style=wx.TE_MULTILINE | wx.TE_READONLY)
            text_ctrl.SetValue(relatorio)
            
            # Usar fonte monoespaçada
            font = wx.Font(10, wx.FONTFAMILY_TELETYPE, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_NORMAL)
            text_ctrl.SetFont(font)
            
            # Botões
            btn_sizer = wx.BoxSizer(wx.HORIZONTAL)
            btn_exportar = wx.Button(dialog, wx.ID_ANY, "Exportar")
            btn_fechar = wx.Button(dialog, wx.ID_OK, "Fechar")
            btn_sizer.Add(btn_exportar, 0, wx.ALL, 5)
            btn_sizer.Add(btn_fechar, 0, wx.ALL, 5)
            
            # Layout
            sizer = wx.BoxSizer(wx.VERTICAL)
            sizer.Add(text_ctrl, 1, wx.EXPAND | wx.ALL, 10)
            sizer.Add(btn_sizer, 0, wx.ALIGN_CENTER | wx.ALL, 10)
            
            dialog.SetSizer(sizer)
            
            # Evento do botão exportar
            def on_exportar(event):
                wildcard = "Arquivos de texto (*.txt)|*.txt"
                dlg = wx.FileDialog(dialog, "Salvar relatório", 
                                  defaultFile=f"inadimplencia_{data_atual.strftime('%Y%m%d')}.txt",
                                  wildcard=wildcard, style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT)
                
                if dlg.ShowModal() == wx.ID_OK:
                    try:
                        with open(dlg.GetPath(), 'w', encoding='utf-8') as f:
                            f.write(relatorio)
                        wx.MessageBox("Relatório exportado com sucesso!", "Sucesso", wx.OK | wx.ICON_INFORMATION)
                    except Exception as e:
                        wx.MessageBox(f"Erro ao exportar: {str(e)}", "Erro", wx.OK | wx.ICON_ERROR)
                dlg.Destroy()
            
            btn_exportar.Bind(wx.EVT_BUTTON, on_exportar)
            
            dialog.ShowModal()
            dialog.Destroy()
            
        except Exception as e:
            wx.MessageBox(f"Erro ao gerar relatório de inadimplência: {str(e)}", "Erro", wx.OK | wx.ICON_ERROR)
        
    # Métodos de relatórios financeiros
    def on_relatorio_receitas(self, event):
            """Gerar relatório de receitas"""
            try:
                # Diálogo para seleção de período
                dialog = wx.Dialog(self, title="Relatório de Receitas", size=(400, 300))
                panel = wx.Panel(dialog)
                
                # Layout principal
                main_sizer = wx.BoxSizer(wx.VERTICAL)
                
                # Título
                title = wx.StaticText(panel, label="Selecione o período para o relatório:")
                title_font = title.GetFont()
                title_font.SetWeight(wx.FONTWEIGHT_BOLD)
                title.SetFont(title_font)
                main_sizer.Add(title, 0, wx.ALL|wx.CENTER, 10)
                
                # Seleção de período
                period_sizer = wx.FlexGridSizer(2, 4, 10, 10)
                
                # Mês inicial
                period_sizer.Add(wx.StaticText(panel, label="Mês inicial:"), 0, wx.ALIGN_CENTER_VERTICAL)
                mes_inicial = wx.Choice(panel, choices=[f"{i:02d}" for i in range(1, 13)])
                mes_inicial.SetSelection(0)
                period_sizer.Add(mes_inicial, 0, wx.EXPAND)
                
                # Ano inicial
                period_sizer.Add(wx.StaticText(panel, label="Ano inicial:"), 0, wx.ALIGN_CENTER_VERTICAL)
                ano_atual = datetime.now().year
                anos = [str(ano) for ano in range(2013, ano_atual + 1)]
                ano_inicial = wx.Choice(panel, choices=anos)
                ano_inicial.SetSelection(len(anos) - 1)
                period_sizer.Add(ano_inicial, 0, wx.EXPAND)
                
                # Mês final
                period_sizer.Add(wx.StaticText(panel, label="Mês final:"), 0, wx.ALIGN_CENTER_VERTICAL)
                mes_final = wx.Choice(panel, choices=[f"{i:02d}" for i in range(1, 13)])
                mes_final.SetSelection(datetime.now().month - 1)
                period_sizer.Add(mes_final, 0, wx.EXPAND)
                
                # Ano final
                period_sizer.Add(wx.StaticText(panel, label="Ano final:"), 0, wx.ALIGN_CENTER_VERTICAL)
                ano_final = wx.Choice(panel, choices=anos)
                ano_final.SetSelection(len(anos) - 1)
                period_sizer.Add(ano_final, 0, wx.EXPAND)
                
                main_sizer.Add(period_sizer, 0, wx.ALL|wx.CENTER, 10)
                
                # Opções de relatório
                options_box = wx.StaticBoxSizer(wx.VERTICAL, panel, "Opções do Relatório")
                
                detalhado_cb = wx.CheckBox(panel, label="Relatório detalhado por aluno")
                detalhado_cb.SetValue(True)
                options_box.Add(detalhado_cb, 0, wx.ALL, 5)
                
                grafico_cb = wx.CheckBox(panel, label="Incluir gráfico de receitas")
                grafico_cb.SetValue(True)
                options_box.Add(grafico_cb, 0, wx.ALL, 5)
                
                main_sizer.Add(options_box, 0, wx.ALL|wx.EXPAND, 10)
                
                # Botões
                btn_sizer = wx.BoxSizer(wx.HORIZONTAL)
                btn_gerar = wx.Button(panel, wx.ID_OK, "Gerar Relatório")
                btn_cancelar = wx.Button(panel, wx.ID_CANCEL, "Cancelar")
                btn_sizer.Add(btn_gerar, 0, wx.ALL, 5)
                btn_sizer.Add(btn_cancelar, 0, wx.ALL, 5)
                main_sizer.Add(btn_sizer, 0, wx.ALL|wx.CENTER, 10)
                
                panel.SetSizer(main_sizer)
                
                if dialog.ShowModal() == wx.ID_OK:
                    # Obter valores selecionados
                    mes_ini = int(mes_inicial.GetStringSelection())
                    ano_ini = int(ano_inicial.GetStringSelection())
                    mes_fim = int(mes_final.GetStringSelection())
                    ano_fim = int(ano_final.GetStringSelection())
                    
                    incluir_detalhado = detalhado_cb.GetValue()
                    incluir_grafico = grafico_cb.GetValue()
                    
                    # Carregar dados
                    arquivo_contratos = os.path.join('data', 'contratos.json')
                    if not os.path.exists(arquivo_contratos):
                        wx.MessageBox("Arquivo de contratos não encontrado!", "Erro", wx.OK | wx.ICON_ERROR)
                        return
                    
                    with open(arquivo_contratos, 'r', encoding='utf-8') as f:
                        contratos = json.load(f)
                    
                    # Carregar alunos para obter nomes
                    alunos = self.carregar_alunos()
                    alunos_dict = {aluno.get('matricula', ''): aluno.get('nome', '') for aluno in alunos if isinstance(aluno, dict)}
                    
                    # Processar receitas
                    receitas_periodo = []
                    receitas_por_mes = {}
                    total_receitas = 0
                    
                    for contrato in contratos:
                        if not isinstance(contrato, dict):
                            continue
                        matricula = contrato.get('matricula', '')
                        nome_aluno = alunos_dict.get(matricula, f'Matrícula {matricula}')
                        
                        # Processar pagamentos da estrutura atual
                        pagamentos_data = contrato.get('pagamentos', {})
                        status_pagamentos_data = contrato.get('status_pagamentos', {})
                        valor_final_str = contrato.get('valor_final', 'R$ 0,00')
                        
                        # Converter valor final para float
                        try:
                            valor_final = float(valor_final_str.replace('R$', '').replace(',', '.').strip())
                        except:
                            valor_final = 0.0
                        
                        # Iterar sobre os pagamentos
                        for parcela, data_pagamento in pagamentos_data.items():
                            if isinstance(data_pagamento, str) and data_pagamento.strip() and data_pagamento != '  /  /    ':
                                status = status_pagamentos_data.get(parcela, '')
                                if status.lower() == 'pago':
                                    try:
                                        # Converter data de dd/mm/yyyy para yyyy-mm-dd
                                        data_pag = datetime.strptime(data_pagamento, '%d/%m/%Y')
                                        
                                        # Verificar se está no período selecionado
                                        if ((data_pag.year > ano_ini or (data_pag.year == ano_ini and data_pag.month >= mes_ini)) and
                                            (data_pag.year < ano_fim or (data_pag.year == ano_fim and data_pag.month <= mes_fim))):
                                            
                                            total_receitas += valor_final
                                            
                                            # Agrupar por mês
                                            mes_ano = f"{data_pag.year}-{data_pag.month:02d}"
                                            if mes_ano not in receitas_por_mes:
                                                receitas_por_mes[mes_ano] = 0
                                            receitas_por_mes[mes_ano] += valor_final
                                            
                                            receitas_periodo.append({
                                                'matricula': matricula,
                                                'nome': nome_aluno,
                                                'data_pagamento': data_pagamento,
                                                'valor': valor_final,
                                                'parcela': parcela,
                                                'turma': contrato.get('turma', '')
                                            })
                                    except ValueError:
                                        continue
                    
                    # Gerar relatório
                    relatorio_frame = wx.Frame(self, title=f"Relatório de Receitas - {mes_ini:02d}/{ano_ini} a {mes_fim:02d}/{ano_fim}", size=(900, 700))
                    panel_relatorio = wx.Panel(relatorio_frame)
                    
                    # Notebook para organizar o relatório
                    notebook = wx.Notebook(panel_relatorio)
                    
                    # Aba Resumo
                    resumo_panel = wx.Panel(notebook)
                    resumo_text = wx.TextCtrl(resumo_panel, style=wx.TE_MULTILINE | wx.TE_READONLY)
                    resumo_text.SetFont(wx.Font(10, wx.FONTFAMILY_TELETYPE, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_NORMAL))
                    
                    # Conteúdo do resumo
                    resumo_content = f"""RELATÓRIO DE RECEITAS
    Período: {mes_ini:02d}/{ano_ini} a {mes_fim:02d}/{ano_fim}
    Data de Geração: {datetime.now().strftime('%d/%m/%Y %H:%M')}

    {'='*60}
    RESUMO GERAL
    {'='*60}

    Total de Receitas: R$ {total_receitas:,.2f}
    Quantidade de Pagamentos: {len(receitas_periodo)}
    Média por Pagamento: R$ {(total_receitas/len(receitas_periodo) if receitas_periodo else 0):,.2f}

    {'='*60}
    RECEITAS POR MÊS
    {'='*60}
    """
                    
                    # Receitas por mês ordenadas
                    for mes_ano in sorted(receitas_por_mes.keys()):
                        ano, mes = mes_ano.split('-')
                        nome_mes = ['', 'Janeiro', 'Fevereiro', 'Março', 'Abril', 'Maio', 'Junho',
                                'Julho', 'Agosto', 'Setembro', 'Outubro', 'Novembro', 'Dezembro'][int(mes)]
                        resumo_content += f"\n{nome_mes}/{ano}: R$ {receitas_por_mes[mes_ano]:,.2f}"
                    
                    resumo_text.SetValue(resumo_content)
                    
                    resumo_sizer = wx.BoxSizer(wx.VERTICAL)
                    resumo_sizer.Add(resumo_text, 1, wx.EXPAND | wx.ALL, 5)
                    resumo_panel.SetSizer(resumo_sizer)
                    notebook.AddPage(resumo_panel, "Resumo")
                    
                    # Aba Detalhado (se selecionado)
                    if incluir_detalhado and receitas_periodo:
                        detalhado_panel = wx.Panel(notebook)
                        detalhado_text = wx.TextCtrl(detalhado_panel, style=wx.TE_MULTILINE | wx.TE_READONLY)
                        detalhado_text.SetFont(wx.Font(9, wx.FONTFAMILY_TELETYPE, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_NORMAL))
                        
                        detalhado_content = f"""RELATÓRIO DETALHADO DE RECEITAS
    {'='*80}

    {"Data":<12} {"Matrícula":<10} {"Nome":<25} {"Turma":<10} {"Parcela":<8} {"Valor":<12}
    {'-'*80}
    """
                        
                        # Ordenar por data
                        receitas_ordenadas = sorted(receitas_periodo, key=lambda x: x['data_pagamento'])
                        
                        for receita in receitas_ordenadas:
                            data_formatada = datetime.strptime(receita['data_pagamento'], '%d/%m/%Y').strftime('%d/%m/%Y')
                            detalhado_content += f"{data_formatada:<12} {receita['matricula']:<10} {receita['nome'][:24]:<25} {receita['turma']:<10} {receita['parcela']:<8} R$ {receita['valor']:>8.2f}\n"
                        
                        detalhado_text.SetValue(detalhado_content)
                        
                        detalhado_sizer = wx.BoxSizer(wx.VERTICAL)
                        detalhado_sizer.Add(detalhado_text, 1, wx.EXPAND | wx.ALL, 5)
                        detalhado_panel.SetSizer(detalhado_sizer)
                        notebook.AddPage(detalhado_panel, "Detalhado")
                    
                    # Aba Gráfico (se selecionado)
                    if incluir_grafico and receitas_por_mes:
                        grafico_panel = wx.Panel(notebook)
                        
                        # Criar gráfico
                        fig = Figure(figsize=(10, 6))
                        ax = fig.add_subplot(111)
                        
                        meses = list(sorted(receitas_por_mes.keys()))
                        valores = [receitas_por_mes[mes] for mes in meses]
                        
                        # Formatear labels dos meses
                        labels_meses = []
                        for mes_ano in meses:
                            ano, mes = mes_ano.split('-')
                            nome_mes = ['', 'Jan', 'Fev', 'Mar', 'Abr', 'Mai', 'Jun',
                                    'Jul', 'Ago', 'Set', 'Out', 'Nov', 'Dez'][int(mes)]
                            labels_meses.append(f"{nome_mes}/{ano}")
                        
                        ax.bar(labels_meses, valores, color='#2E8B57')
                        ax.set_title('Receitas por Mês', fontsize=14, fontweight='bold')
                        ax.set_xlabel('Período')
                        ax.set_ylabel('Valor (R$)')
                        ax.tick_params(axis='x', rotation=45)
                        
                        # Formatear valores no eixo Y
                        ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, p: f'R$ {x:,.0f}'))
                        
                        fig.tight_layout()
                        
                        canvas = FigureCanvas(grafico_panel, -1, fig)
                        grafico_sizer = wx.BoxSizer(wx.VERTICAL)
                        grafico_sizer.Add(canvas, 1, wx.EXPAND)
                        grafico_panel.SetSizer(grafico_sizer)
                        notebook.AddPage(grafico_panel, "Gráfico")
                    
                    # Botões de ação
                    btn_panel = wx.Panel(panel_relatorio)
                    btn_sizer = wx.BoxSizer(wx.HORIZONTAL)
                    
                    btn_exportar = wx.Button(btn_panel, label="Exportar TXT")
                    btn_fechar = wx.Button(btn_panel, label="Fechar")
                    
                    btn_sizer.Add(btn_exportar, 0, wx.ALL, 5)
                    btn_sizer.Add(btn_fechar, 0, wx.ALL, 5)
                    btn_panel.SetSizer(btn_sizer)
                    
                    # Layout principal do relatório
                    main_relatorio_sizer = wx.BoxSizer(wx.VERTICAL)
                    main_relatorio_sizer.Add(notebook, 1, wx.EXPAND | wx.ALL, 5)
                    main_relatorio_sizer.Add(btn_panel, 0, wx.ALIGN_RIGHT | wx.ALL, 5)
                    panel_relatorio.SetSizer(main_relatorio_sizer)
                    
                    # Eventos dos botões
                    def on_exportar(evt):
                        with wx.FileDialog(relatorio_frame, "Salvar relatório",
                                        wildcard="Arquivos de texto (*.txt)|*.txt",
                                        style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT) as fileDialog:
                            if fileDialog.ShowModal() == wx.ID_CANCEL:
                                return
                            
                            pathname = fileDialog.GetPath()
                            try:
                                with open(pathname, 'w', encoding='utf-8') as file:
                                    file.write(resumo_content)
                                    if incluir_detalhado:
                                        file.write("\n\n" + detalhado_content)
                                wx.MessageBox(f"Relatório exportado com sucesso!\n{pathname}", "Sucesso", wx.OK | wx.ICON_INFORMATION)
                            except Exception as e:
                                wx.MessageBox(f"Erro ao exportar relatório: {str(e)}", "Erro", wx.OK | wx.ICON_ERROR)
                    
                    def on_fechar(evt):
                        relatorio_frame.Close()
                    
                    btn_exportar.Bind(wx.EVT_BUTTON, on_exportar)
                    btn_fechar.Bind(wx.EVT_BUTTON, on_fechar)
                    
                    relatorio_frame.Show()
                    
                    if not receitas_periodo:
                        wx.MessageBox("Nenhuma receita encontrada no período selecionado.", "Informação", wx.OK | wx.ICON_INFORMATION)
                
            except Exception as e:
                wx.MessageBox(f"Erro ao gerar relatório de receitas: {str(e)}", "Erro", wx.OK | wx.ICON_ERROR)
            finally:
                if 'dialog' in locals():
                    dialog.Destroy()
        
    def on_relatorio_despesas(self, event):
        """Gerar relatório de despesas"""
        try:
            # Diálogo para seleção de período
            dialog = wx.Dialog(self, title="Relatório de Despesas", size=(400, 350))
            panel = wx.Panel(dialog)
            
            # Layout principal
            main_sizer = wx.BoxSizer(wx.VERTICAL)
            
            # Título
            title = wx.StaticText(panel, label="Selecione o período para o relatório:")
            title_font = title.GetFont()
            title_font.SetWeight(wx.FONTWEIGHT_BOLD)
            title.SetFont(title_font)
            main_sizer.Add(title, 0, wx.ALL|wx.CENTER, 10)
            
            # Seleção de período
            period_sizer = wx.FlexGridSizer(2, 4, 10, 10)
            
            # Mês inicial
            period_sizer.Add(wx.StaticText(panel, label="Mês inicial:"), 0, wx.ALIGN_CENTER_VERTICAL)
            mes_inicial = wx.Choice(panel, choices=[f"{i:02d}" for i in range(1, 13)])
            mes_inicial.SetSelection(0)
            period_sizer.Add(mes_inicial, 0, wx.EXPAND)
            
            # Ano inicial
            period_sizer.Add(wx.StaticText(panel, label="Ano inicial:"), 0, wx.ALIGN_CENTER_VERTICAL)
            ano_atual = datetime.now().year
            anos = [str(ano) for ano in range(2013, ano_atual + 1)]
            ano_inicial = wx.Choice(panel, choices=anos)
            ano_inicial.SetSelection(len(anos) - 1)
            period_sizer.Add(ano_inicial, 0, wx.EXPAND)
            
            # Mês final
            period_sizer.Add(wx.StaticText(panel, label="Mês final:"), 0, wx.ALIGN_CENTER_VERTICAL)
            mes_final = wx.Choice(panel, choices=[f"{i:02d}" for i in range(1, 13)])
            mes_final.SetSelection(datetime.now().month - 1)
            period_sizer.Add(mes_final, 0, wx.EXPAND)
            
            # Ano final
            period_sizer.Add(wx.StaticText(panel, label="Ano final:"), 0, wx.ALIGN_CENTER_VERTICAL)
            ano_final = wx.Choice(panel, choices=anos)
            ano_final.SetSelection(len(anos) - 1)
            period_sizer.Add(ano_final, 0, wx.EXPAND)
            
            main_sizer.Add(period_sizer, 0, wx.ALL|wx.CENTER, 10)
            
            # Opções de relatório
            options_box = wx.StaticBoxSizer(wx.VERTICAL, panel, "Opções do Relatório")
            
            detalhado_cb = wx.CheckBox(panel, label="Relatório detalhado por colaborador")
            detalhado_cb.SetValue(True)
            options_box.Add(detalhado_cb, 0, wx.ALL, 5)
            
            setor_cb = wx.CheckBox(panel, label="Agrupar por setor")
            setor_cb.SetValue(True)
            options_box.Add(setor_cb, 0, wx.ALL, 5)
            
            grafico_cb = wx.CheckBox(panel, label="Incluir gráfico de despesas")
            grafico_cb.SetValue(True)
            options_box.Add(grafico_cb, 0, wx.ALL, 5)
            
            main_sizer.Add(options_box, 0, wx.ALL|wx.EXPAND, 10)
            
            # Botões
            btn_sizer = wx.BoxSizer(wx.HORIZONTAL)
            btn_gerar = wx.Button(panel, wx.ID_OK, "Gerar Relatório")
            btn_cancelar = wx.Button(panel, wx.ID_CANCEL, "Cancelar")
            btn_sizer.Add(btn_gerar, 0, wx.ALL, 5)
            btn_sizer.Add(btn_cancelar, 0, wx.ALL, 5)
            main_sizer.Add(btn_sizer, 0, wx.ALL|wx.CENTER, 10)
            
            panel.SetSizer(main_sizer)
            
            if dialog.ShowModal() == wx.ID_OK:
                # Obter valores selecionados
                mes_ini = int(mes_inicial.GetStringSelection())
                ano_ini = int(ano_inicial.GetStringSelection())
                mes_fim = int(mes_final.GetStringSelection())
                ano_fim = int(ano_final.GetStringSelection())
                
                incluir_detalhado = detalhado_cb.GetValue()
                agrupar_setor = setor_cb.GetValue()
                incluir_grafico = grafico_cb.GetValue()
                
                # Carregar dados de colaboradores
                colaboradores = self.carregar_colaboradores()
                
                if not colaboradores:
                    wx.MessageBox("Nenhum colaborador encontrado!", "Erro", wx.OK | wx.ICON_ERROR)
                    return
                
                # Calcular despesas por período
                despesas_periodo = []
                despesas_por_mes = {}
                despesas_por_setor = {}
                total_despesas = 0
                
                # Calcular despesas mensais para cada colaborador
                data_inicio = datetime(ano_ini, mes_ini, 1)
                if mes_fim == 12:
                    data_fim = datetime(ano_fim + 1, 1, 1) - timedelta(days=1)
                else:
                    data_fim = datetime(ano_fim, mes_fim + 1, 1) - timedelta(days=1)
                
                # Iterar por cada mês do período
                current_date = data_inicio
                while current_date <= data_fim:
                    mes_ano = f"{current_date.year}-{current_date.month:02d}"
                    despesas_por_mes[mes_ano] = 0
                    
                    for colaborador in colaboradores:
                        if not colaborador.get('ativo', True):
                            continue
                            
                        # Verificar se o colaborador estava ativo no período
                        data_admissao_str = colaborador.get('data_admissao', '')
                        if data_admissao_str:
                            try:
                                data_admissao = datetime.strptime(data_admissao_str, '%d/%m/%Y')
                                if data_admissao > current_date:
                                    continue
                            except ValueError:
                                pass
                        
                        # Calcular salário base
                        salario_str = colaborador.get('salario', 'R$ 0,00')
                        salario_base = float(salario_str.replace('R$ ', '').replace('.', '').replace(',', '.'))
                        
                        # Calcular benefícios
                        va_valor = float(colaborador.get('va_valor', 0))
                        vt_valor = float(colaborador.get('vt_valor', 0))
                        insalubridade = float(colaborador.get('insalubridade', 0))
                        periculosidade = float(colaborador.get('periculosidade', 0))
                        salario_familia_valor = float(colaborador.get('salario_familia_valor', 0))
                        
                        # Total de despesas do colaborador
                        total_colaborador = (salario_base + va_valor + vt_valor + 
                                           insalubridade + periculosidade + salario_familia_valor)
                        
                        # Calcular encargos (aproximadamente 80% do salário base)
                        encargos = salario_base * 0.8
                        total_colaborador += encargos
                        
                        despesas_por_mes[mes_ano] += total_colaborador
                        total_despesas += total_colaborador
                        
                        # Agrupar por setor
                        setor = colaborador.get('setor', 'Não informado')
                        if setor not in despesas_por_setor:
                            despesas_por_setor[setor] = 0
                        despesas_por_setor[setor] += total_colaborador
                        
                        # Adicionar ao detalhado
                        despesas_periodo.append({
                            'nome': colaborador.get('nome', ''),
                            'cargo': colaborador.get('cargo', ''),
                            'setor': setor,
                            'salario_base': salario_base,
                            'beneficios': va_valor + vt_valor + insalubridade + periculosidade + salario_familia_valor,
                            'encargos': encargos,
                            'total': total_colaborador,
                            'mes_ano': mes_ano
                        })
                    
                    # Próximo mês
                    if current_date.month == 12:
                        current_date = current_date.replace(year=current_date.year + 1, month=1)
                    else:
                        current_date = current_date.replace(month=current_date.month + 1)
                
                # Gerar relatório
                relatorio_frame = wx.Frame(self, title=f"Relatório de Despesas - {mes_ini:02d}/{ano_ini} a {mes_fim:02d}/{ano_fim}", size=(1000, 700))
                panel_relatorio = wx.Panel(relatorio_frame)
                
                # Notebook para organizar o relatório
                notebook = wx.Notebook(panel_relatorio)
                
                # Aba Resumo
                resumo_panel = wx.Panel(notebook)
                resumo_text = wx.TextCtrl(resumo_panel, style=wx.TE_MULTILINE | wx.TE_READONLY)
                resumo_text.SetFont(wx.Font(10, wx.FONTFAMILY_TELETYPE, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_NORMAL))
                
                # Conteúdo do resumo
                meses_periodo = len([m for m in despesas_por_mes.keys() if despesas_por_mes[m] > 0])
                media_mensal = total_despesas / meses_periodo if meses_periodo > 0 else 0
                
                resumo_content = f"""RELATÓRIO DE DESPESAS
Período: {mes_ini:02d}/{ano_ini} a {mes_fim:02d}/{ano_fim}
Data de Geração: {datetime.now().strftime('%d/%m/%Y %H:%M')}

{'='*60}
RESUMO GERAL
{'='*60}

Total de Despesas: R$ {total_despesas:,.2f}
Quantidade de Colaboradores: {len(set(d['nome'] for d in despesas_periodo))}
Média Mensal: R$ {media_mensal:,.2f}
Período Analisado: {meses_periodo} mês(es)

{'='*60}
DESPESAS POR MÊS
{'='*60}
"""
                
                # Despesas por mês ordenadas
                for mes_ano in sorted(despesas_por_mes.keys()):
                    if despesas_por_mes[mes_ano] > 0:
                        ano, mes = mes_ano.split('-')
                        nome_mes = ['', 'Janeiro', 'Fevereiro', 'Março', 'Abril', 'Maio', 'Junho',
                                   'Julho', 'Agosto', 'Setembro', 'Outubro', 'Novembro', 'Dezembro'][int(mes)]
                        resumo_content += f"\n{nome_mes}/{ano}: R$ {despesas_por_mes[mes_ano]:,.2f}"
                
                # Despesas por setor
                if agrupar_setor and despesas_por_setor:
                    resumo_content += f"\n\n{'='*60}\nDESPESAS POR SETOR\n{'='*60}\n"
                    for setor in sorted(despesas_por_setor.keys()):
                        percentual = (despesas_por_setor[setor] / total_despesas) * 100
                        resumo_content += f"\n{setor}: R$ {despesas_por_setor[setor]:,.2f} ({percentual:.1f}%)"
                
                resumo_text.SetValue(resumo_content)
                
                resumo_sizer = wx.BoxSizer(wx.VERTICAL)
                resumo_sizer.Add(resumo_text, 1, wx.EXPAND | wx.ALL, 5)
                resumo_panel.SetSizer(resumo_sizer)
                notebook.AddPage(resumo_panel, "Resumo")
                
                # Aba Detalhado (se selecionado)
                if incluir_detalhado and despesas_periodo:
                    detalhado_panel = wx.Panel(notebook)
                    detalhado_text = wx.TextCtrl(detalhado_panel, style=wx.TE_MULTILINE | wx.TE_READONLY)
                    detalhado_text.SetFont(wx.Font(9, wx.FONTFAMILY_TELETYPE, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_NORMAL))
                    
                    detalhado_content = f"""RELATÓRIO DETALHADO DE DESPESAS
{'='*100}

{"Nome":<30} {"Cargo":<15} {"Setor":<12} {"Salário":<12} {"Benefícios":<12} {"Encargos":<12} {"Total":<12}
{'-'*100}
"""
                    
                    # Agrupar por colaborador para evitar repetições
                    colaboradores_unicos = {}
                    for despesa in despesas_periodo:
                        nome = despesa['nome']
                        if nome not in colaboradores_unicos:
                            colaboradores_unicos[nome] = despesa
                        else:
                            # Somar valores se houver múltiplos registros
                            colaboradores_unicos[nome]['total'] += despesa['total']
                    
                    # Ordenar por total decrescente
                    colaboradores_ordenados = sorted(colaboradores_unicos.values(), 
                                                   key=lambda x: x['total'], reverse=True)
                    
                    for despesa in colaboradores_ordenados:
                        detalhado_content += f"{despesa['nome'][:29]:<30} {despesa['cargo'][:14]:<15} {despesa['setor'][:11]:<12} R$ {despesa['salario_base']:>8.2f} R$ {despesa['beneficios']:>8.2f} R$ {despesa['encargos']:>8.2f} R$ {despesa['total']:>8.2f}\n"
                    
                    detalhado_text.SetValue(detalhado_content)
                    
                    detalhado_sizer = wx.BoxSizer(wx.VERTICAL)
                    detalhado_sizer.Add(detalhado_text, 1, wx.EXPAND | wx.ALL, 5)
                    detalhado_panel.SetSizer(detalhado_sizer)
                    notebook.AddPage(detalhado_panel, "Detalhado")
                
                # Aba Gráfico (se selecionado)
                if incluir_grafico and despesas_por_mes:
                    grafico_panel = wx.Panel(notebook)
                    
                    # Criar gráfico
                    fig = Figure(figsize=(12, 8))
                    
                    # Gráfico de despesas por mês
                    ax1 = fig.add_subplot(211)
                    meses_com_dados = [(k, v) for k, v in sorted(despesas_por_mes.items()) if v > 0]
                    
                    if meses_com_dados:
                        meses = [item[0] for item in meses_com_dados]
                        valores = [item[1] for item in meses_com_dados]
                        
                        # Formatear labels dos meses
                        labels_meses = []
                        for mes_ano in meses:
                            ano, mes = mes_ano.split('-')
                            nome_mes = ['', 'Jan', 'Fev', 'Mar', 'Abr', 'Mai', 'Jun',
                                       'Jul', 'Ago', 'Set', 'Out', 'Nov', 'Dez'][int(mes)]
                            labels_meses.append(f"{nome_mes}/{ano}")
                        
                        ax1.bar(labels_meses, valores, color='#DC143C')
                        ax1.set_title('Despesas por Mês', fontsize=12, fontweight='bold')
                        ax1.set_ylabel('Valor (R$)')
                        ax1.tick_params(axis='x', rotation=45)
                        ax1.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, p: f'R$ {x:,.0f}'))
                    
                    # Gráfico de despesas por setor (se disponível)
                    if agrupar_setor and despesas_por_setor:
                        ax2 = fig.add_subplot(212)
                        setores = list(despesas_por_setor.keys())
                        valores_setor = list(despesas_por_setor.values())
                        
                        colors = plt.cm.Set3(range(len(setores)))
                        wedges, texts, autotexts = ax2.pie(valores_setor, labels=setores, autopct='%1.1f%%',
                                                          colors=colors, startangle=90)
                        ax2.set_title('Distribuição de Despesas por Setor', fontsize=12, fontweight='bold')
                    
                    fig.tight_layout()
                    
                    canvas = FigureCanvas(grafico_panel, -1, fig)
                    grafico_sizer = wx.BoxSizer(wx.VERTICAL)
                    grafico_sizer.Add(canvas, 1, wx.EXPAND)
                    grafico_panel.SetSizer(grafico_sizer)
                    notebook.AddPage(grafico_panel, "Gráficos")
                
                # Botões de ação
                btn_panel = wx.Panel(panel_relatorio)
                btn_sizer = wx.BoxSizer(wx.HORIZONTAL)
                
                btn_exportar = wx.Button(btn_panel, label="Exportar TXT")
                btn_fechar = wx.Button(btn_panel, label="Fechar")
                
                btn_sizer.Add(btn_exportar, 0, wx.ALL, 5)
                btn_sizer.Add(btn_fechar, 0, wx.ALL, 5)
                btn_panel.SetSizer(btn_sizer)
                
                # Layout principal do relatório
                main_relatorio_sizer = wx.BoxSizer(wx.VERTICAL)
                main_relatorio_sizer.Add(notebook, 1, wx.EXPAND | wx.ALL, 5)
                main_relatorio_sizer.Add(btn_panel, 0, wx.ALIGN_RIGHT | wx.ALL, 5)
                panel_relatorio.SetSizer(main_relatorio_sizer)
                
                # Eventos dos botões
                def on_exportar(evt):
                    with wx.FileDialog(relatorio_frame, "Salvar relatório",
                                     wildcard="Arquivos de texto (*.txt)|*.txt",
                                     style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT) as fileDialog:
                        if fileDialog.ShowModal() == wx.ID_CANCEL:
                            return
                        
                        pathname = fileDialog.GetPath()
                        try:
                            with open(pathname, 'w', encoding='utf-8') as file:
                                file.write(resumo_content)
                                if incluir_detalhado:
                                    file.write("\n\n" + detalhado_content)
                            wx.MessageBox(f"Relatório exportado com sucesso!\n{pathname}", "Sucesso", wx.OK | wx.ICON_INFORMATION)
                        except Exception as e:
                            wx.MessageBox(f"Erro ao exportar relatório: {str(e)}", "Erro", wx.OK | wx.ICON_ERROR)
                
                def on_fechar(evt):
                    relatorio_frame.Close()
                
                btn_exportar.Bind(wx.EVT_BUTTON, on_exportar)
                btn_fechar.Bind(wx.EVT_BUTTON, on_fechar)
                
                relatorio_frame.Show()
                
                if total_despesas == 0:
                    wx.MessageBox("Nenhuma despesa encontrada no período selecionado.", "Informação", wx.OK | wx.ICON_INFORMATION)
            
        except Exception as e:
            wx.MessageBox(f"Erro ao gerar relatório de despesas: {str(e)}", "Erro", wx.OK | wx.ICON_ERROR)
        finally:
            if 'dialog' in locals():
                dialog.Destroy()
        
    def on_relatorio_fluxo_caixa(self, event):
        """Gerar relatório de fluxo de caixa"""
        try:
            # Criar diálogo de configuração
            dialog = wx.Dialog(self, title="Relatório de Fluxo de Caixa", size=(400, 350))
            panel = wx.Panel(dialog)
            
            # Layout principal
            main_sizer = wx.BoxSizer(wx.VERTICAL)
            
            # Período
            periodo_box = wx.StaticBox(panel, label="Período")
            periodo_sizer = wx.StaticBoxSizer(periodo_box, wx.VERTICAL)
            
            # Data inicial
            inicial_sizer = wx.BoxSizer(wx.HORIZONTAL)
            inicial_sizer.Add(wx.StaticText(panel, label="Mês inicial:"), 0, wx.ALL | wx.CENTER, 5)
            mes_inicial_choice = wx.Choice(panel, choices=[f"{i:02d}" for i in range(1, 13)])
            mes_inicial_choice.SetSelection(0)
            inicial_sizer.Add(mes_inicial_choice, 0, wx.ALL, 5)
            
            inicial_sizer.Add(wx.StaticText(panel, label="Ano:"), 0, wx.ALL | wx.CENTER, 5)
            ano_inicial_choice = wx.Choice(panel, choices=[str(i) for i in range(2013, datetime.now().year + 1)])
            ano_inicial_choice.SetSelection(ano_inicial_choice.GetCount() - 1)
            inicial_sizer.Add(ano_inicial_choice, 0, wx.ALL, 5)
            
            periodo_sizer.Add(inicial_sizer, 0, wx.ALL, 5)
            
            # Data final
            final_sizer = wx.BoxSizer(wx.HORIZONTAL)
            final_sizer.Add(wx.StaticText(panel, label="Mês final:"), 0, wx.ALL | wx.CENTER, 5)
            mes_final_choice = wx.Choice(panel, choices=[f"{i:02d}" for i in range(1, 13)])
            mes_final_choice.SetSelection(datetime.now().month - 1)
            final_sizer.Add(mes_final_choice, 0, wx.ALL, 5)
            
            final_sizer.Add(wx.StaticText(panel, label="Ano:"), 0, wx.ALL | wx.CENTER, 5)
            ano_final_choice = wx.Choice(panel, choices=[str(i) for i in range(2013, datetime.now().year + 1)])
            ano_final_choice.SetSelection(ano_final_choice.GetCount() - 1)
            final_sizer.Add(ano_final_choice, 0, wx.ALL, 5)
            
            periodo_sizer.Add(final_sizer, 0, wx.ALL, 5)
            main_sizer.Add(periodo_sizer, 0, wx.ALL | wx.EXPAND, 10)
            
            # Opções
            opcoes_box = wx.StaticBox(panel, label="Opções")
            opcoes_sizer = wx.StaticBoxSizer(opcoes_box, wx.VERTICAL)
            
            detalhado_cb = wx.CheckBox(panel, label="Relatório detalhado por mês")
            detalhado_cb.SetValue(True)
            opcoes_sizer.Add(detalhado_cb, 0, wx.ALL, 5)
            
            grafico_cb = wx.CheckBox(panel, label="Incluir gráfico")
            grafico_cb.SetValue(True)
            opcoes_sizer.Add(grafico_cb, 0, wx.ALL, 5)
            
            projecao_cb = wx.CheckBox(panel, label="Incluir projeção")
            opcoes_sizer.Add(projecao_cb, 0, wx.ALL, 5)
            
            main_sizer.Add(opcoes_sizer, 0, wx.ALL | wx.EXPAND, 10)
            
            # Botões
            btn_sizer = wx.BoxSizer(wx.HORIZONTAL)
            btn_gerar = wx.Button(panel, wx.ID_OK, "Gerar Relatório")
            btn_cancelar = wx.Button(panel, wx.ID_CANCEL, "Cancelar")
            btn_sizer.Add(btn_gerar, 0, wx.ALL, 5)
            btn_sizer.Add(btn_cancelar, 0, wx.ALL, 5)
            main_sizer.Add(btn_sizer, 0, wx.ALL | wx.CENTER, 10)
            
            panel.SetSizer(main_sizer)
            
            if dialog.ShowModal() == wx.ID_OK:
                # Obter valores selecionados
                mes_ini = int(mes_inicial_choice.GetStringSelection())
                ano_ini = int(ano_inicial_choice.GetStringSelection())
                mes_fim = int(mes_final_choice.GetStringSelection())
                ano_fim = int(ano_final_choice.GetStringSelection())
                
                incluir_detalhado = detalhado_cb.GetValue()
                incluir_grafico = grafico_cb.GetValue()
                incluir_projecao = projecao_cb.GetValue()
                
                # Carregar dados
                contratos = []
                colaboradores = []
                
                # Carregar contratos
                arquivo_contratos = os.path.join("data", "contratos.json")
                if os.path.exists(arquivo_contratos):
                    with open(arquivo_contratos, 'r', encoding='utf-8') as f:
                        contratos = json.load(f)
                
                # Carregar colaboradores
                arquivo_colaboradores = os.path.join("data", "colaboradores.json")
                if os.path.exists(arquivo_colaboradores):
                    with open(arquivo_colaboradores, 'r', encoding='utf-8') as f:
                        colaboradores = json.load(f)
                
                # Calcular fluxo de caixa
                fluxo_mensal = {}
                receitas_total = 0
                despesas_total = 0
                
                # Carregar alunos para obter nomes
                alunos = self.carregar_alunos()
                alunos_dict = {aluno.get('matricula', ''): aluno.get('nome', '') for aluno in alunos if isinstance(aluno, dict)}
                
                # Processar cada mês no período
                data_atual = datetime(ano_ini, mes_ini, 1)
                data_fim = datetime(ano_fim, mes_fim, 1)
                
                while data_atual <= data_fim:
                    mes_key = f"{data_atual.year}-{data_atual.month:02d}"
                    
                    # Calcular receitas do mês (usando lógica do on_relatorio_receitas)
                    receitas_mes = 0
                    for contrato in contratos:
                        if not isinstance(contrato, dict):
                            continue
                        
                        # Processar pagamentos da estrutura atual
                        pagamentos_data = contrato.get('pagamentos', {})
                        status_pagamentos_data = contrato.get('status_pagamentos', {})
                        valor_final_str = contrato.get('valor_final', 'R$ 0,00')
                        
                        # Converter valor final para float
                        try:
                            valor_final = float(valor_final_str.replace('R$', '').replace(',', '.').strip())
                        except:
                            valor_final = 0.0
                        
                        # Iterar sobre os pagamentos
                        for parcela, data_pagamento in pagamentos_data.items():
                            if isinstance(data_pagamento, str) and data_pagamento.strip() and data_pagamento != '  /  /    ':
                                status = status_pagamentos_data.get(parcela, '')
                                if status.lower() == 'pago':
                                    try:
                                        # Converter data de dd/mm/yyyy
                                        data_pag = datetime.strptime(data_pagamento, '%d/%m/%Y')
                                        
                                        # Verificar se é do mês atual
                                        if data_pag.year == data_atual.year and data_pag.month == data_atual.month:
                                            receitas_mes += valor_final
                                    except ValueError:
                                        continue
                    
                    # Calcular despesas do mês (usando lógica do on_relatorio_despesas)
                    despesas_mes = 0
                    for colaborador in colaboradores:
                        if not isinstance(colaborador, dict) or not colaborador.get('ativo', True):
                            continue
                            
                        # Verificar se o colaborador estava ativo no mês
                        data_admissao_str = colaborador.get('data_admissao', '')
                        if data_admissao_str:
                            try:
                                data_admissao = datetime.strptime(data_admissao_str, '%d/%m/%Y')
                                if data_admissao > data_atual:
                                    continue
                            except ValueError:
                                pass
                        
                        # Calcular salário base
                        salario_str = colaborador.get('salario', 'R$ 0,00')
                        salario_base = float(salario_str.replace('R$ ', '').replace('.', '').replace(',', '.'))
                        
                        # Calcular benefícios
                        va_valor = float(colaborador.get('va_valor', 0))
                        vt_valor = float(colaborador.get('vt_valor', 0))
                        insalubridade = float(colaborador.get('insalubridade', 0))
                        periculosidade = float(colaborador.get('periculosidade', 0))
                        salario_familia_valor = float(colaborador.get('salario_familia_valor', 0))
                        
                        # Total de despesas do colaborador
                        total_colaborador = (salario_base + va_valor + vt_valor + 
                                           insalubridade + periculosidade + salario_familia_valor)
                        
                        # Calcular encargos (aproximadamente 80% do salário base)
                        encargos = salario_base * 0.8
                        total_colaborador += encargos
                        
                        despesas_mes += total_colaborador
                    
                    # Armazenar dados do mês
                    saldo_mes = receitas_mes - despesas_mes
                    fluxo_mensal[mes_key] = {
                        'receitas': receitas_mes,
                        'despesas': despesas_mes,
                        'saldo': saldo_mes
                    }
                    
                    receitas_total += receitas_mes
                    despesas_total += despesas_mes
                    
                    # Próximo mês
                    if data_atual.month == 12:
                        data_atual = datetime(data_atual.year + 1, 1, 1)
                    else:
                        data_atual = datetime(data_atual.year, data_atual.month + 1, 1)
                
                saldo_total = receitas_total - despesas_total
                
                # Criar janela de resultado
                result_frame = wx.Frame(self, title="Relatório de Fluxo de Caixa", size=(800, 600))
                result_panel = wx.Panel(result_frame)
                
                if incluir_grafico:
                    # Criar notebook para abas
                    notebook = wx.Notebook(result_panel)
                    
                    # Aba Resumo
                    resumo_panel = wx.Panel(notebook)
                    resumo_text = wx.TextCtrl(resumo_panel, style=wx.TE_MULTILINE | wx.TE_READONLY)
                    
                    # Aba Detalhado
                    detalhado_panel = wx.Panel(notebook)
                    detalhado_text = wx.TextCtrl(detalhado_panel, style=wx.TE_MULTILINE | wx.TE_READONLY)
                    
                    # Aba Gráfico
                    grafico_panel = wx.Panel(notebook)
                    
                    notebook.AddPage(resumo_panel, "Resumo")
                    notebook.AddPage(detalhado_panel, "Detalhado")
                    notebook.AddPage(grafico_panel, "Gráfico")
                else:
                    # Apenas texto
                    resumo_text = wx.TextCtrl(result_panel, style=wx.TE_MULTILINE | wx.TE_READONLY)
                
                # Gerar conteúdo do resumo
                resumo_content = f"""RELATÓRIO DE FLUXO DE CAIXA
{'=' * 50}

Período: {mes_ini:02d}/{ano_ini} a {mes_fim:02d}/{ano_fim}
Data de geração: {datetime.now().strftime('%d/%m/%Y %H:%M')}

RESUMO GERAL
{'-' * 30}
Total de Receitas: R$ {receitas_total:,.2f}
Total de Despesas: R$ {despesas_total:,.2f}
Saldo Final: R$ {saldo_total:,.2f}

Situação: {'POSITIVO' if saldo_total >= 0 else 'NEGATIVO'}
"""
                
                if incluir_projecao and len(fluxo_mensal) > 0:
                    # Calcular projeção baseada na média
                    valores_saldo = [dados['saldo'] for dados in fluxo_mensal.values()]
                    media_saldo = sum(valores_saldo) / len(valores_saldo)
                    
                    resumo_content += f"\nPROJEÇÃO\n{'-' * 30}\n"
                    resumo_content += f"Saldo médio mensal: R$ {media_saldo:,.2f}\n"
                    resumo_content += f"Projeção próximos 3 meses: R$ {media_saldo * 3:,.2f}\n"
                    resumo_content += f"Projeção próximos 6 meses: R$ {media_saldo * 6:,.2f}\n"
                
                resumo_text.SetValue(resumo_content)
                
                # Gerar conteúdo detalhado
                if incluir_detalhado:
                    detalhado_content = f"""RELATÓRIO DETALHADO DE FLUXO DE CAIXA
{'=' * 60}

Período: {mes_ini:02d}/{ano_ini} a {mes_fim:02d}/{ano_fim}

DETALHAMENTO POR MÊS
{'-' * 40}
"""
                    
                    for mes_key in sorted(fluxo_mensal.keys()):
                        dados = fluxo_mensal[mes_key]
                        ano, mes = mes_key.split('-')
                        
                        detalhado_content += f"\n{mes}/{ano}:\n"
                        detalhado_content += f"  Receitas: R$ {dados['receitas']:,.2f}\n"
                        detalhado_content += f"  Despesas: R$ {dados['despesas']:,.2f}\n"
                        detalhado_content += f"  Saldo: R$ {dados['saldo']:,.2f}\n"
                    
                    if incluir_grafico:
                        detalhado_text.SetValue(detalhado_content)
                
                # Criar gráfico
                if incluir_grafico:
                    fig = Figure(figsize=(10, 6))
                    ax = fig.add_subplot(111)
                    
                    meses = list(fluxo_mensal.keys())
                    receitas = [fluxo_mensal[mes]['receitas'] for mes in meses]
                    despesas = [fluxo_mensal[mes]['despesas'] for mes in meses]
                    saldos = [fluxo_mensal[mes]['saldo'] for mes in meses]
                    
                    x = range(len(meses))
                    
                    ax.bar([i - 0.2 for i in x], receitas, 0.4, label='Receitas', color='green', alpha=0.7)
                    ax.bar([i + 0.2 for i in x], despesas, 0.4, label='Despesas', color='red', alpha=0.7)
                    ax.plot(x, saldos, 'o-', label='Saldo', color='blue', linewidth=2)
                    
                    ax.set_xlabel('Mês/Ano')
                    ax.set_ylabel('Valor (R$)')
                    ax.set_title('Fluxo de Caixa por Mês')
                    ax.set_xticks(x)
                    ax.set_xticklabels([mes.replace('-', '/') for mes in meses], rotation=45)
                    ax.legend()
                    ax.grid(True, alpha=0.3)
                    
                    # Adicionar linha zero
                    ax.axhline(y=0, color='black', linestyle='--', alpha=0.5)
                    
                    fig.tight_layout()
                    
                    canvas = FigureCanvas(grafico_panel, -1, fig)
                    grafico_sizer = wx.BoxSizer(wx.VERTICAL)
                    grafico_sizer.Add(canvas, 1, wx.EXPAND)
                    grafico_panel.SetSizer(grafico_sizer)
                
                # Layout da janela de resultado
                if incluir_grafico:
                    result_sizer = wx.BoxSizer(wx.VERTICAL)
                    result_sizer.Add(notebook, 1, wx.EXPAND | wx.ALL, 5)
                    
                    # Sizers para as abas de texto
                    resumo_sizer = wx.BoxSizer(wx.VERTICAL)
                    resumo_sizer.Add(resumo_text, 1, wx.EXPAND | wx.ALL, 5)
                    resumo_panel.SetSizer(resumo_sizer)
                    
                    if incluir_detalhado:
                        detalhado_sizer = wx.BoxSizer(wx.VERTICAL)
                        detalhado_sizer.Add(detalhado_text, 1, wx.EXPAND | wx.ALL, 5)
                        detalhado_panel.SetSizer(detalhado_sizer)
                else:
                    result_sizer = wx.BoxSizer(wx.VERTICAL)
                    result_sizer.Add(resumo_text, 1, wx.EXPAND | wx.ALL, 5)
                
                # Botões de ação
                btn_sizer = wx.BoxSizer(wx.HORIZONTAL)
                btn_exportar = wx.Button(result_panel, label="Exportar TXT")
                btn_fechar = wx.Button(result_panel, label="Fechar")
                
                def on_exportar(evt):
                    with wx.FileDialog(result_frame, "Salvar relatório",
                                     wildcard="Arquivos de texto (*.txt)|*.txt",
                                     style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT) as fileDialog:
                        if fileDialog.ShowModal() == wx.ID_CANCEL:
                            return
                        
                        pathname = fileDialog.GetPath()
                        try:
                            with open(pathname, 'w', encoding='utf-8') as file:
                                file.write(resumo_content)
                                if incluir_detalhado:
                                    file.write("\n\n" + detalhado_content)
                            wx.MessageBox(f"Relatório exportado para {pathname}", "Sucesso", wx.OK | wx.ICON_INFORMATION)
                        except Exception as e:
                            wx.MessageBox(f"Erro ao exportar: {str(e)}", "Erro", wx.OK | wx.ICON_ERROR)
                
                def on_fechar(evt):
                    result_frame.Close()
                
                btn_exportar.Bind(wx.EVT_BUTTON, on_exportar)
                btn_fechar.Bind(wx.EVT_BUTTON, on_fechar)
                
                btn_sizer.Add(btn_exportar, 0, wx.ALL, 5)
                btn_sizer.Add(btn_fechar, 0, wx.ALL, 5)
                
                result_sizer.Add(btn_sizer, 0, wx.ALL | wx.CENTER, 5)
                result_panel.SetSizer(result_sizer)
                
                result_frame.Show()
                
        except Exception as e:
            wx.MessageBox(f"Erro ao gerar relatório: {str(e)}", "Erro", wx.OK | wx.ICON_ERROR)
        finally:
            if 'dialog' in locals():
                dialog.Destroy()
        
    def on_relatorio_inadimplentes(self, event):
        """Gerar relatório de inadimplentes"""
        try:
            # Criar diálogo de configuração
            dialog = wx.Dialog(self, title="Relatório de Inadimplentes", size=(450, 460))
            panel = wx.Panel(dialog)
            
            # Layout principal
            main_sizer = wx.BoxSizer(wx.VERTICAL)
            
            # Filtros de inadimplência
            filtros_box = wx.StaticBox(panel, label="Filtros de Inadimplência")
            filtros_sizer = wx.StaticBoxSizer(filtros_box, wx.VERTICAL)
            
            # Dias de atraso mínimo
            dias_sizer = wx.BoxSizer(wx.HORIZONTAL)
            dias_sizer.Add(wx.StaticText(panel, label="Dias de atraso mínimo:"), 0, wx.ALL | wx.CENTER, 5)
            dias_spin = wx.SpinCtrl(panel, value="1", min=1, max=365)
            dias_spin.SetValue(30)  # Padrão 30 dias
            dias_sizer.Add(dias_spin, 0, wx.ALL, 5)
            filtros_sizer.Add(dias_sizer, 0, wx.ALL, 5)
            
            # Valor mínimo em atraso
            valor_sizer = wx.BoxSizer(wx.HORIZONTAL)
            valor_sizer.Add(wx.StaticText(panel, label="Valor mínimo em atraso (R$):"), 0, wx.ALL | wx.CENTER, 5)
            valor_text = wx.TextCtrl(panel, value="0.00")
            valor_sizer.Add(valor_text, 0, wx.ALL, 5)
            filtros_sizer.Add(valor_sizer, 0, wx.ALL, 5)
            
            main_sizer.Add(filtros_sizer, 0, wx.ALL | wx.EXPAND, 10)
            
            # Opções de ordenação
            ordem_box = wx.StaticBox(panel, label="Ordenação")
            ordem_sizer = wx.StaticBoxSizer(ordem_box, wx.VERTICAL)
            
            ordem_choice = wx.Choice(panel, choices=[
                "Nome do aluno (A-Z)",
                "Nome do aluno (Z-A)",
                "Valor devido (maior primeiro)",
                "Valor devido (menor primeiro)",
                "Dias de atraso (maior primeiro)",
                "Dias de atraso (menor primeiro)"
            ])
            ordem_choice.SetSelection(2)  # Padrão: maior valor primeiro
            ordem_sizer.Add(ordem_choice, 0, wx.ALL | wx.EXPAND, 5)
            
            main_sizer.Add(ordem_sizer, 0, wx.ALL | wx.EXPAND, 10)
            
            # Opções do relatório
            opcoes_box = wx.StaticBox(panel, label="Opções do Relatório")
            opcoes_sizer = wx.StaticBoxSizer(opcoes_box, wx.VERTICAL)
            
            incluir_contato_cb = wx.CheckBox(panel, label="Incluir informações de contato")
            incluir_contato_cb.SetValue(True)
            opcoes_sizer.Add(incluir_contato_cb, 0, wx.ALL, 5)
            
            incluir_historico_cb = wx.CheckBox(panel, label="Incluir histórico de pagamentos")
            opcoes_sizer.Add(incluir_historico_cb, 0, wx.ALL, 5)
            
            incluir_grafico_cb = wx.CheckBox(panel, label="Incluir gráfico de inadimplência")
            incluir_grafico_cb.SetValue(True)
            opcoes_sizer.Add(incluir_grafico_cb, 0, wx.ALL, 5)
            
            main_sizer.Add(opcoes_sizer, 0, wx.ALL | wx.EXPAND, 10)
            
            # Botões
            btn_sizer = wx.BoxSizer(wx.HORIZONTAL)
            btn_gerar = wx.Button(panel, wx.ID_OK, "Gerar Relatório")
            btn_cancelar = wx.Button(panel, wx.ID_CANCEL, "Cancelar")
            btn_sizer.Add(btn_gerar, 0, wx.ALL, 5)
            btn_sizer.Add(btn_cancelar, 0, wx.ALL, 5)
            main_sizer.Add(btn_sizer, 0, wx.ALL | wx.CENTER, 10)
            
            panel.SetSizer(main_sizer)
            
            if dialog.ShowModal() == wx.ID_OK:
                # Obter valores dos filtros
                dias_minimo = dias_spin.GetValue()
                try:
                    valor_minimo = float(valor_text.GetValue().replace(',', '.'))
                except:
                    valor_minimo = 0.0
                
                ordem_selecionada = ordem_choice.GetSelection()
                incluir_contato = incluir_contato_cb.GetValue()
                incluir_historico = incluir_historico_cb.GetValue()
                incluir_grafico = incluir_grafico_cb.GetValue()
                
                # Carregar dados
                contratos = []
                alunos = []
                
                # Carregar contratos
                arquivo_contratos = os.path.join("data", "contratos.json")
                if os.path.exists(arquivo_contratos):
                    with open(arquivo_contratos, 'r', encoding='utf-8') as f:
                        contratos = json.load(f)
                
                # Carregar alunos
                arquivo_alunos = os.path.join("data", "alunos.json")
                if os.path.exists(arquivo_alunos):
                    with open(arquivo_alunos, 'r', encoding='utf-8') as f:
                        alunos = json.load(f)
                
                # Criar dicionário de alunos para busca rápida
                alunos_dict = {aluno['matricula']: aluno for aluno in alunos}
                
                # Analisar inadimplência
                inadimplentes = []
                data_atual = datetime.now()
                
                for contrato in contratos:
                    matricula = contrato.get('matricula', '')
                    aluno = alunos_dict.get(matricula, {})
                    
                    if not aluno:
                        continue
                    
                    parcelas_atrasadas = []
                    valor_total_devido = 0
                    dias_atraso_max = 0
                    
                    for parcela in contrato.get('parcelas', []):
                        if not parcela.get('pago', False):
                            data_vencimento = parcela.get('data_vencimento', '')
                            if data_vencimento:
                                try:
                                    data_venc = datetime.strptime(data_vencimento, '%Y-%m-%d')
                                    dias_atraso = (data_atual - data_venc).days
                                    
                                    if dias_atraso >= dias_minimo:
                                        valor_parcela = float(parcela.get('valor', 0))
                                        parcelas_atrasadas.append({
                                            'numero': parcela.get('numero', 0),
                                            'valor': valor_parcela,
                                            'data_vencimento': data_vencimento,
                                            'dias_atraso': dias_atraso
                                        })
                                        valor_total_devido += valor_parcela
                                        dias_atraso_max = max(dias_atraso_max, dias_atraso)
                                except:
                                    continue
                    
                    # Verificar se atende aos critérios
                    if parcelas_atrasadas and valor_total_devido >= valor_minimo:
                        # Calcular histórico de pagamentos se solicitado
                        historico_pagamentos = []
                        if incluir_historico:
                            for parcela in contrato.get('parcelas', []):
                                if parcela.get('pago', False):
                                    historico_pagamentos.append({
                                        'numero': parcela.get('numero', 0),
                                        'valor': float(parcela.get('valor', 0)),
                                        'data_pagamento': parcela.get('data_pagamento', ''),
                                        'data_vencimento': parcela.get('data_vencimento', '')
                                    })
                        
                        inadimplente = {
                            'matricula': matricula,
                            'nome': aluno.get('nome', ''),
                            'email': aluno.get('email', ''),
                            'telefone': aluno.get('telefone', ''),
                            'endereco': aluno.get('endereco', ''),
                            'turma': contrato.get('turma', ''),
                            'parcelas_atrasadas': parcelas_atrasadas,
                            'valor_total_devido': valor_total_devido,
                            'dias_atraso_max': dias_atraso_max,
                            'quantidade_parcelas_atrasadas': len(parcelas_atrasadas),
                            'historico_pagamentos': historico_pagamentos
                        }
                        inadimplentes.append(inadimplente)
                
                # Ordenar resultados
                if ordem_selecionada == 0:  # Nome A-Z
                    inadimplentes.sort(key=lambda x: x['nome'])
                elif ordem_selecionada == 1:  # Nome Z-A
                    inadimplentes.sort(key=lambda x: x['nome'], reverse=True)
                elif ordem_selecionada == 2:  # Valor maior primeiro
                    inadimplentes.sort(key=lambda x: x['valor_total_devido'], reverse=True)
                elif ordem_selecionada == 3:  # Valor menor primeiro
                    inadimplentes.sort(key=lambda x: x['valor_total_devido'])
                elif ordem_selecionada == 4:  # Dias atraso maior primeiro
                    inadimplentes.sort(key=lambda x: x['dias_atraso_max'], reverse=True)
                elif ordem_selecionada == 5:  # Dias atraso menor primeiro
                    inadimplentes.sort(key=lambda x: x['dias_atraso_max'])
                
                # Criar janela de resultado
                result_frame = wx.Frame(self, title="Relatório de Inadimplentes", size=(900, 700))
                result_panel = wx.Panel(result_frame)
                
                if incluir_grafico:
                    # Criar notebook para abas
                    notebook = wx.Notebook(result_panel)
                    
                    # Aba Lista
                    lista_panel = wx.Panel(notebook)
                    lista_text = wx.TextCtrl(lista_panel, style=wx.TE_MULTILINE | wx.TE_READONLY)
                    
                    # Aba Estatísticas
                    stats_panel = wx.Panel(notebook)
                    stats_text = wx.TextCtrl(stats_panel, style=wx.TE_MULTILINE | wx.TE_READONLY)
                    
                    # Aba Gráfico
                    grafico_panel = wx.Panel(notebook)
                    
                    notebook.AddPage(lista_panel, "Lista de Inadimplentes")
                    notebook.AddPage(stats_panel, "Estatísticas")
                    notebook.AddPage(grafico_panel, "Gráficos")
                else:
                    # Apenas texto
                    lista_text = wx.TextCtrl(result_panel, style=wx.TE_MULTILINE | wx.TE_READONLY)
                
                # Gerar conteúdo da lista
                lista_content = f"""RELATÓRIO DE INADIMPLENTES
{'=' * 50}

Filtros aplicados:
- Dias de atraso mínimo: {dias_minimo}
- Valor mínimo em atraso: R$ {valor_minimo:,.2f}

Data de geração: {datetime.now().strftime('%d/%m/%Y %H:%M')}

RESUMO
{'-' * 30}
Total de inadimplentes: {len(inadimplentes)}
Valor total em atraso: R$ {sum(i['valor_total_devido'] for i in inadimplentes):,.2f}

LISTA DE INADIMPLENTES
{'-' * 50}
"""
                
                for i, inadimplente in enumerate(inadimplentes, 1):
                    lista_content += f"\n{i}. {inadimplente['nome']} (Matrícula: {inadimplente['matricula']})\n"
                    lista_content += f"   Turma: {inadimplente['turma']}\n"
                    
                    if incluir_contato:
                        lista_content += f"   Email: {inadimplente['email']}\n"
                        lista_content += f"   Telefone: {inadimplente['telefone']}\n"
                        lista_content += f"   Endereço: {inadimplente['endereco']}\n"
                    
                    lista_content += f"   Valor devido: R$ {inadimplente['valor_total_devido']:,.2f}\n"
                    lista_content += f"   Parcelas em atraso: {inadimplente['quantidade_parcelas_atrasadas']}\n"
                    lista_content += f"   Maior atraso: {inadimplente['dias_atraso_max']} dias\n"
                    
                    lista_content += f"   Parcelas atrasadas:\n"
                    for parcela in inadimplente['parcelas_atrasadas']:
                        lista_content += f"     - Parcela {parcela['numero']}: R$ {parcela['valor']:,.2f} "
                        lista_content += f"(Venc: {datetime.strptime(parcela['data_vencimento'], '%Y-%m-%d').strftime('%d/%m/%Y')}, "
                        lista_content += f"{parcela['dias_atraso']} dias de atraso)\n"
                    
                    if incluir_historico and inadimplente['historico_pagamentos']:
                        lista_content += f"   Histórico de pagamentos:\n"
                        for pag in inadimplente['historico_pagamentos']:
                            data_pag = datetime.strptime(pag['data_pagamento'], '%Y-%m-%d').strftime('%d/%m/%Y')
                            lista_content += f"     - Parcela {pag['numero']}: R$ {pag['valor']:,.2f} (Pago em {data_pag})\n"
                    
                    lista_content += "\n"
                
                lista_text.SetValue(lista_content)
                
                # Gerar estatísticas
                if incluir_grafico:
                    if inadimplentes:
                        valores_devido = [i['valor_total_devido'] for i in inadimplentes]
                        dias_atraso = [i['dias_atraso_max'] for i in inadimplentes]
                        
                        stats_content = f"""ESTATÍSTICAS DE INADIMPLÊNCIA
{'=' * 50}

ESTATÍSTICAS GERAIS
{'-' * 30}
Total de inadimplentes: {len(inadimplentes)}
Valor total devido: R$ {sum(valores_devido):,.2f}
Valor médio por inadimplente: R$ {sum(valores_devido)/len(valores_devido):,.2f}
Valor mínimo devido: R$ {min(valores_devido):,.2f}
Valor máximo devido: R$ {max(valores_devido):,.2f}

DIAS DE ATRASO
{'-' * 30}
Maior atraso: {max(dias_atraso)} dias
Menor atraso: {min(dias_atraso)} dias
Atraso médio: {sum(dias_atraso)/len(dias_atraso):.1f} dias

RANKING DOS MAIORES DEVEDORES
{'-' * 40}
"""
                        
                        # Top 10 maiores devedores
                        top_devedores = sorted(inadimplentes, key=lambda x: x['valor_total_devido'], reverse=True)[:10]
                        for i, devedor in enumerate(top_devedores, 1):
                            stats_content += f"{i:2d}. {devedor['nome']:<30} R$ {devedor['valor_total_devido']:>10,.2f}\n"
                        
                        # Distribuição por faixas de valor
                        stats_content += f"\nDISTRIBUIÇÃO POR FAIXAS DE VALOR\n{'-' * 40}\n"
                        faixas = {
                            'Até R$ 100': len([v for v in valores_devido if v <= 100]),
                            'R$ 101 a R$ 500': len([v for v in valores_devido if 100 < v <= 500]),
                            'R$ 501 a R$ 1.000': len([v for v in valores_devido if 500 < v <= 1000]),
                            'R$ 1.001 a R$ 2.000': len([v for v in valores_devido if 1000 < v <= 2000]),
                            'Acima de R$ 2.000': len([v for v in valores_devido if v > 2000])
                        }
                        
                        for faixa, quantidade in faixas.items():
                            percentual = (quantidade / len(valores_devido)) * 100 if valores_devido else 0
                            stats_content += f"{faixa:<20}: {quantidade:3d} ({percentual:5.1f}%)\n"
                    else:
                        stats_content = "Nenhum inadimplente encontrado com os critérios especificados."
                    
                    stats_text.SetValue(stats_content)
                    
                    # Criar gráficos
                    if inadimplentes:
                        fig = Figure(figsize=(12, 8))
                        
                        # Gráfico 1: Distribuição por valor devido
                        ax1 = fig.add_subplot(221)
                        valores_devido = [i['valor_total_devido'] for i in inadimplentes]
                        ax1.hist(valores_devido, bins=10, alpha=0.7, color='red')
                        ax1.set_xlabel('Valor Devido (R$)')
                        ax1.set_ylabel('Quantidade')
                        ax1.set_title('Distribuição por Valor Devido')
                        ax1.grid(True, alpha=0.3)
                        
                        # Gráfico 2: Distribuição por dias de atraso
                        ax2 = fig.add_subplot(222)
                        dias_atraso = [i['dias_atraso_max'] for i in inadimplentes]
                        ax2.hist(dias_atraso, bins=10, alpha=0.7, color='orange')
                        ax2.set_xlabel('Dias de Atraso')
                        ax2.set_ylabel('Quantidade')
                        ax2.set_title('Distribuição por Dias de Atraso')
                        ax2.grid(True, alpha=0.3)
                        
                        # Gráfico 3: Top 10 maiores devedores
                        ax3 = fig.add_subplot(223)
                        top_10 = sorted(inadimplentes, key=lambda x: x['valor_total_devido'], reverse=True)[:10]
                        nomes = [i['nome'][:15] + '...' if len(i['nome']) > 15 else i['nome'] for i in top_10]
                        valores = [i['valor_total_devido'] for i in top_10]
                        
                        ax3.barh(range(len(nomes)), valores, color='darkred', alpha=0.7)
                        ax3.set_yticks(range(len(nomes)))
                        ax3.set_yticklabels(nomes)
                        ax3.set_xlabel('Valor Devido (R$)')
                        ax3.set_title('Top 10 Maiores Devedores')
                        ax3.grid(True, alpha=0.3)
                        
                        # Gráfico 4: Relação valor x dias de atraso
                        ax4 = fig.add_subplot(224)
                        valores_scatter = [i['valor_total_devido'] for i in inadimplentes]
                        dias_scatter = [i['dias_atraso_max'] for i in inadimplentes]
                        ax4.scatter(dias_scatter, valores_scatter, alpha=0.6, color='purple')
                        ax4.set_xlabel('Dias de Atraso')
                        ax4.set_ylabel('Valor Devido (R$)')
                        ax4.set_title('Relação: Valor x Dias de Atraso')
                        ax4.grid(True, alpha=0.3)
                        
                        fig.tight_layout()
                        
                        canvas = FigureCanvas(grafico_panel, -1, fig)
                        grafico_sizer = wx.BoxSizer(wx.VERTICAL)
                        grafico_sizer.Add(canvas, 1, wx.EXPAND)
                        grafico_panel.SetSizer(grafico_sizer)
                
                # Layout da janela de resultado
                if incluir_grafico:
                    result_sizer = wx.BoxSizer(wx.VERTICAL)
                    result_sizer.Add(notebook, 1, wx.EXPAND | wx.ALL, 5)
                    
                    # Sizers para as abas de texto
                    lista_sizer = wx.BoxSizer(wx.VERTICAL)
                    lista_sizer.Add(lista_text, 1, wx.EXPAND | wx.ALL, 5)
                    lista_panel.SetSizer(lista_sizer)
                    
                    stats_sizer = wx.BoxSizer(wx.VERTICAL)
                    stats_sizer.Add(stats_text, 1, wx.EXPAND | wx.ALL, 5)
                    stats_panel.SetSizer(stats_sizer)
                else:
                    result_sizer = wx.BoxSizer(wx.VERTICAL)
                    result_sizer.Add(lista_text, 1, wx.EXPAND | wx.ALL, 5)
                
                # Botões de ação
                btn_sizer = wx.BoxSizer(wx.HORIZONTAL)
                btn_exportar = wx.Button(result_panel, label="Exportar TXT")
                btn_contato = wx.Button(result_panel, label="Exportar Contatos")
                btn_fechar = wx.Button(result_panel, label="Fechar")
                
                def on_exportar(evt):
                    with wx.FileDialog(result_frame, "Salvar relatório",
                                     wildcard="Arquivos de texto (*.txt)|*.txt",
                                     style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT) as fileDialog:
                        if fileDialog.ShowModal() == wx.ID_CANCEL:
                            return
                        
                        pathname = fileDialog.GetPath()
                        try:
                            with open(pathname, 'w', encoding='utf-8') as file:
                                file.write(lista_content)
                                if incluir_grafico:
                                    file.write("\n\n" + stats_content)
                            wx.MessageBox(f"Relatório exportado para {pathname}", "Sucesso", wx.OK | wx.ICON_INFORMATION)
                        except Exception as e:
                            wx.MessageBox(f"Erro ao exportar: {str(e)}", "Erro", wx.OK | wx.ICON_ERROR)
                
                def on_exportar_contatos(evt):
                    if not inadimplentes:
                        wx.MessageBox("Nenhum inadimplente para exportar", "Aviso", wx.OK | wx.ICON_WARNING)
                        return
                    
                    with wx.FileDialog(result_frame, "Salvar lista de contatos",
                                     wildcard="Arquivos CSV (*.csv)|*.csv",
                                     style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT) as fileDialog:
                        if fileDialog.ShowModal() == wx.ID_CANCEL:
                            return
                        
                        pathname = fileDialog.GetPath()
                        try:
                            with open(pathname, 'w', encoding='utf-8', newline='') as file:
                                import csv
                                writer = csv.writer(file)
                                writer.writerow(['Nome', 'Matrícula', 'Email', 'Telefone', 'Valor Devido', 'Dias Atraso'])
                                
                                for inadimplente in inadimplentes:
                                    writer.writerow([
                                        inadimplente['nome'],
                                        inadimplente['matricula'],
                                        inadimplente['email'],
                                        inadimplente['telefone'],
                                        f"R$ {inadimplente['valor_total_devido']:.2f}",
                                        inadimplente['dias_atraso_max']
                                    ])
                            
                            wx.MessageBox(f"Lista de contatos exportada para {pathname}", "Sucesso", wx.OK | wx.ICON_INFORMATION)
                        except Exception as e:
                            wx.MessageBox(f"Erro ao exportar contatos: {str(e)}", "Erro", wx.OK | wx.ICON_ERROR)
                
                def on_fechar(evt):
                    result_frame.Close()
                
                btn_exportar.Bind(wx.EVT_BUTTON, on_exportar)
                btn_contato.Bind(wx.EVT_BUTTON, on_exportar_contatos)
                btn_fechar.Bind(wx.EVT_BUTTON, on_fechar)
                
                btn_sizer.Add(btn_exportar, 0, wx.ALL, 5)
                btn_sizer.Add(btn_contato, 0, wx.ALL, 5)
                btn_sizer.Add(btn_fechar, 0, wx.ALL, 5)
                
                result_sizer.Add(btn_sizer, 0, wx.ALL | wx.CENTER, 5)
                result_panel.SetSizer(result_sizer)
                
                result_frame.Show()
                
        except Exception as e:
            wx.MessageBox(f"Erro ao gerar relatório: {str(e)}", "Erro", wx.OK | wx.ICON_ERROR)
        finally:
            if 'dialog' in locals():
                dialog.Destroy()
        
    # Métodos de relatórios de ponto
    def on_relatorio_espelho_ponto(self, event):
        """Gerar espelho de ponto"""
        try:
            dialog = wx.Dialog(self, title="Espelho de Ponto", size=(700, 500))
            panel = wx.Panel(dialog)
            sizer = wx.BoxSizer(wx.VERTICAL)
            
            # Seleção de colaborador
            sizer.Add(wx.StaticText(panel, label="Colaborador:"), 0, wx.ALL, 5)
            colaborador_choice = wx.Choice(panel)
            colaboradores = self.carregar_colaboradores()
            nomes_colaboradores = [f"{c.get('codigo', '')} - {c.get('nome', '')}" for c in colaboradores]
            colaborador_choice.SetItems(nomes_colaboradores)
            if nomes_colaboradores:
                colaborador_choice.SetSelection(0)
            sizer.Add(colaborador_choice, 0, wx.EXPAND | wx.ALL, 5)
            
            # Período - Mês
            sizer.Add(wx.StaticText(panel, label="Mês:"), 0, wx.ALL, 5)
            mes_choice = wx.Choice(panel)
            meses = ["01 - Janeiro", "02 - Fevereiro", "03 - Março", "04 - Abril", 
                    "05 - Maio", "06 - Junho", "07 - Julho", "08 - Agosto",
                    "09 - Setembro", "10 - Outubro", "11 - Novembro", "12 - Dezembro"]
            mes_choice.SetItems(meses)
            mes_choice.SetSelection(datetime.now().month - 1)  # Mês atual
            sizer.Add(mes_choice, 0, wx.EXPAND | wx.ALL, 5)
            
            # Período - Ano
            sizer.Add(wx.StaticText(panel, label="Ano:"), 0, wx.ALL, 5)
            ano_choice = wx.Choice(panel)
            ano_atual = datetime.now().year
            anos = [str(ano) for ano in range(2013, ano_atual + 1)]
            ano_choice.SetItems(anos)
            ano_choice.SetSelection(len(anos) - 1)  # Ano atual
            sizer.Add(ano_choice, 0, wx.EXPAND | wx.ALL, 5)
            
            # Botões
            btn_sizer = wx.BoxSizer(wx.HORIZONTAL)
            btn_ok = wx.Button(panel, wx.ID_OK, "Gerar")
            btn_cancel = wx.Button(panel, wx.ID_CANCEL, "Cancelar")
            btn_sizer.Add(btn_ok, 0, wx.ALL, 5)
            btn_sizer.Add(btn_cancel, 0, wx.ALL, 5)
            sizer.Add(btn_sizer, 0, wx.ALIGN_CENTER | wx.ALL, 10)
            
            panel.SetSizer(sizer)
            dialog.SetSizer(wx.BoxSizer(wx.VERTICAL))
            dialog.GetSizer().Add(panel, 1, wx.EXPAND | wx.ALL, 10)
            
            if dialog.ShowModal() == wx.ID_OK:
                colaborador_sel = colaborador_choice.GetStringSelection()
                mes_sel = mes_choice.GetStringSelection()
                ano_sel = ano_choice.GetStringSelection()
                
                # Extrair código do colaborador
                codigo_colaborador = colaborador_sel.split(' - ')[0] if ' - ' in colaborador_sel else ''
                
                # Extrair número do mês (primeiros 2 caracteres)
                mes_numero = mes_sel[:2]
                
                # Formar o padrão de data para filtro (yyyy-mm)
                padrao_data = f"{ano_sel}-{mes_numero}"
                
                # Carregar registros de ponto
                arquivo_ponto = os.path.join('data', 'ponto_eletronico.json')
                with open(arquivo_ponto, 'r', encoding='utf-8') as f:
                    registros_ponto = json.load(f)
                
                # Filtrar por colaborador e período
                registros_filtrados = []
                for registro in registros_ponto:
                    data_registro = registro.get('data', '')
                    colaborador_id = registro.get('colaborador_id', '')
                    
                    # Verificar se é o colaborador correto e se a data corresponde ao mês/ano
                    if (colaborador_id == codigo_colaborador and 
                        data_registro.startswith(padrao_data)):
                        registros_filtrados.append(registro)
                
                # Gerar espelho de ponto
                mes_nome = mes_sel.split(' - ')[1]  # Nome do mês
                relatorio = f"ESPELHO DE PONTO - {mes_nome}/{ano_sel}\n"
                relatorio += f"Colaborador: {colaborador_sel}\n"
                relatorio += f"Data: {datetime.now().strftime('%d/%m/%Y %H:%M')}\n\n"
                relatorio += "=" * 80 + "\n\n"
                
                if not registros_filtrados:
                    relatorio += "Nenhum registro de ponto encontrado para o período selecionado.\n"
                else:
                    relatorio += f"{'DATA':<12} {'ENTRADA':<10} {'SAÍDA INT':<10} {'RET INT':<10} {'SAÍDA':<10} {'HORAS':<8}\n"
                    relatorio += "-" * 70 + "\n"
                    
                    total_horas = 0
                    for registro in sorted(registros_filtrados, key=lambda x: x.get('data', '')):
                        data = registro.get('data', '')
                        entrada = registro.get('entrada', '')
                        saida_int = registro.get('saida_intervalo', '')
                        ret_int = registro.get('retorno_intervalo', '')
                        saida = registro.get('saida', '')
                        
                        # Calcular horas trabalhadas
                        try:
                            if entrada and saida:
                                # Se tem intervalo, calcular separadamente
                                if saida_int and ret_int:
                                    # Período manhã + tarde
                                    h_manha = 4  # Aproximação: 08:00 às 12:00
                                    h_tarde = 5   # Aproximação: 13:00 às 18:00
                                    horas_dia = h_manha + h_tarde
                                else:
                                    # Período contínuo (aproximação)
                                    horas_dia = 8
                            else:
                                horas_dia = 0
                        except:
                            horas_dia = 0
                        
                        total_horas += horas_dia
                        
                        # Formatar data para exibição (dd/mm)
                        try:
                            data_obj = datetime.strptime(data, '%Y-%m-%d')
                            data_formatada = data_obj.strftime('%d/%m')
                        except:
                            data_formatada = data
                        
                        # Tratar valores None
                        entrada_str = entrada if entrada else '--:--'
                        saida_int_str = saida_int if saida_int else '--:--'
                        ret_int_str = ret_int if ret_int else '--:--'
                        saida_str = saida if saida else '--:--'
                        
                        relatorio += f"{data_formatada:<12} {entrada_str:<10} {saida_int_str:<10} {ret_int_str:<10} {saida_str:<10} {horas_dia:<8}h\n"
                    
                    relatorio += "\n" + "-" * 70 + "\n"
                    relatorio += f"TOTAL DE HORAS: {total_horas}h\n"
                    relatorio += f"REGISTROS ENCONTRADOS: {len(registros_filtrados)}\n"
                
                # Exibir relatório
                dialog_relatorio = wx.Dialog(self, title="Espelho de Ponto", size=(700, 500))
                text_ctrl = wx.TextCtrl(dialog_relatorio, style=wx.TE_MULTILINE | wx.TE_READONLY)
                text_ctrl.SetValue(relatorio)
                
                # Usar fonte monoespaçada
                font = wx.Font(10, wx.FONTFAMILY_TELETYPE, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_NORMAL)
                text_ctrl.SetFont(font)
                
                sizer_rel = wx.BoxSizer(wx.VERTICAL)
                sizer_rel.Add(text_ctrl, 1, wx.EXPAND | wx.ALL, 10)
                
                btn_fechar = wx.Button(dialog_relatorio, wx.ID_OK, "Fechar")
                sizer_rel.Add(btn_fechar, 0, wx.ALIGN_CENTER | wx.ALL, 10)
                
                dialog_relatorio.SetSizer(sizer_rel)
                dialog_relatorio.ShowModal()
                dialog_relatorio.Destroy()
                
        except Exception as e:
            wx.MessageBox(f"Erro ao gerar espelho de ponto: {str(e)}", "Erro", wx.OK | wx.ICON_ERROR)
        finally:
            if 'dialog' in locals():
                dialog.Destroy()

    def on_relatorio_horas_extras(self, event):
        """Gerar relatório de horas extras"""
        try:
            # Criar diálogo de configuração
            dialog = wx.Dialog(self, title="Relatório de Horas Extras", size=(450, 520))
            panel = wx.Panel(dialog)
            
            # Layout principal
            main_sizer = wx.BoxSizer(wx.VERTICAL)
            
            # Período
            periodo_box = wx.StaticBox(panel, label="Período")
            periodo_sizer = wx.StaticBoxSizer(periodo_box, wx.VERTICAL)
            
            # Data inicial
            inicial_sizer = wx.BoxSizer(wx.HORIZONTAL)
            inicial_sizer.Add(wx.StaticText(panel, label="Mês inicial:"), 0, wx.ALL | wx.CENTER, 5)
            mes_inicial_choice = wx.Choice(panel, choices=[f"{i:02d}" for i in range(1, 13)])
            mes_inicial_choice.SetSelection(datetime.now().month - 1)
            inicial_sizer.Add(mes_inicial_choice, 0, wx.ALL, 5)
            
            inicial_sizer.Add(wx.StaticText(panel, label="Ano:"), 0, wx.ALL | wx.CENTER, 5)
            ano_inicial_choice = wx.Choice(panel, choices=[str(i) for i in range(2013, datetime.now().year + 1)])
            ano_inicial_choice.SetSelection(ano_inicial_choice.GetCount() - 1)
            inicial_sizer.Add(ano_inicial_choice, 0, wx.ALL, 5)
            
            periodo_sizer.Add(inicial_sizer, 0, wx.ALL, 5)
            
            # Data final
            final_sizer = wx.BoxSizer(wx.HORIZONTAL)
            final_sizer.Add(wx.StaticText(panel, label="Mês final:"), 0, wx.ALL | wx.CENTER, 5)
            mes_final_choice = wx.Choice(panel, choices=[f"{i:02d}" for i in range(1, 13)])
            mes_final_choice.SetSelection(datetime.now().month - 1)
            final_sizer.Add(mes_final_choice, 0, wx.ALL, 5)
            
            final_sizer.Add(wx.StaticText(panel, label="Ano:"), 0, wx.ALL | wx.CENTER, 5)
            ano_final_choice = wx.Choice(panel, choices=[str(i) for i in range(2013, datetime.now().year + 1)])
            ano_final_choice.SetSelection(ano_final_choice.GetCount() - 1)
            final_sizer.Add(ano_final_choice, 0, wx.ALL, 5)
            
            periodo_sizer.Add(final_sizer, 0, wx.ALL, 5)
            main_sizer.Add(periodo_sizer, 0, wx.ALL | wx.EXPAND, 10)
            
            # Filtros
            filtros_box = wx.StaticBox(panel, label="Filtros")
            filtros_sizer = wx.StaticBoxSizer(filtros_box, wx.VERTICAL)
            
            # Colaborador específico
            colaborador_sizer = wx.BoxSizer(wx.HORIZONTAL)
            colaborador_sizer.Add(wx.StaticText(panel, label="Colaborador:"), 0, wx.ALL | wx.CENTER, 5)
            
            # Carregar lista de colaboradores
            colaboradores_nomes = ["Todos"]
            try:
                arquivo_colaboradores = os.path.join("data", "colaboradores.json")
                if os.path.exists(arquivo_colaboradores):
                    with open(arquivo_colaboradores, 'r', encoding='utf-8') as f:
                        colaboradores_data = json.load(f)
                        colaboradores_nomes.extend([f"{col['nome']} ({col['codigo']})" for col in colaboradores_data])
            except:
                pass
            
            colaborador_choice = wx.Choice(panel, choices=colaboradores_nomes)
            colaborador_choice.SetSelection(0)
            colaborador_sizer.Add(colaborador_choice, 1, wx.ALL | wx.EXPAND, 5)
            filtros_sizer.Add(colaborador_sizer, 0, wx.ALL | wx.EXPAND, 5)
            
            # Jornada de trabalho padrão
            jornada_sizer = wx.BoxSizer(wx.HORIZONTAL)
            jornada_sizer.Add(wx.StaticText(panel, label="Jornada padrão (horas):"), 0, wx.ALL | wx.CENTER, 5)
            jornada_spin = wx.SpinCtrl(panel, value="8", min=1, max=12)
            jornada_spin.SetValue(8)
            jornada_sizer.Add(jornada_spin, 0, wx.ALL, 5)
            filtros_sizer.Add(jornada_sizer, 0, wx.ALL, 5)
            
            # Horas extras mínimas
            minimo_sizer = wx.BoxSizer(wx.HORIZONTAL)
            minimo_sizer.Add(wx.StaticText(panel, label="Horas extras mínimas:"), 0, wx.ALL | wx.CENTER, 5)
            minimo_text = wx.TextCtrl(panel, value="0.5")
            minimo_sizer.Add(minimo_text, 0, wx.ALL, 5)
            filtros_sizer.Add(minimo_sizer, 0, wx.ALL, 5)
            
            main_sizer.Add(filtros_sizer, 0, wx.ALL | wx.EXPAND, 10)
            
            # Opções do relatório
            opcoes_box = wx.StaticBox(panel, label="Opções do Relatório")
            opcoes_sizer = wx.StaticBoxSizer(opcoes_box, wx.VERTICAL)
            
            detalhado_cb = wx.CheckBox(panel, label="Relatório detalhado por dia")
            detalhado_cb.SetValue(True)
            opcoes_sizer.Add(detalhado_cb, 0, wx.ALL, 5)
            
            resumo_cb = wx.CheckBox(panel, label="Incluir resumo por colaborador")
            resumo_cb.SetValue(True)
            opcoes_sizer.Add(resumo_cb, 0, wx.ALL, 5)
            
            grafico_cb = wx.CheckBox(panel, label="Incluir gráficos")
            grafico_cb.SetValue(True)
            opcoes_sizer.Add(grafico_cb, 0, wx.ALL, 5)
            
            main_sizer.Add(opcoes_sizer, 0, wx.ALL | wx.EXPAND, 10)
            
            # Botões
            btn_sizer = wx.BoxSizer(wx.HORIZONTAL)
            btn_gerar = wx.Button(panel, wx.ID_OK, "Gerar Relatório")
            btn_cancelar = wx.Button(panel, wx.ID_CANCEL, "Cancelar")
            btn_sizer.Add(btn_gerar, 0, wx.ALL, 5)
            btn_sizer.Add(btn_cancelar, 0, wx.ALL, 5)
            main_sizer.Add(btn_sizer, 0, wx.ALL | wx.CENTER, 10)
            
            panel.SetSizer(main_sizer)
            
            if dialog.ShowModal() == wx.ID_OK:
                # Obter valores selecionados
                mes_ini = int(mes_inicial_choice.GetStringSelection())
                ano_ini = int(ano_inicial_choice.GetStringSelection())
                mes_fim = int(mes_final_choice.GetStringSelection())
                ano_fim = int(ano_final_choice.GetStringSelection())
                
                colaborador_selecionado = colaborador_choice.GetSelection()
                jornada_padrao = jornada_spin.GetValue()
                try:
                    horas_minimas = float(minimo_text.GetValue().replace(',', '.'))
                except:
                    horas_minimas = 0.5
                
                incluir_detalhado = detalhado_cb.GetValue()
                incluir_resumo = resumo_cb.GetValue()
                incluir_grafico = grafico_cb.GetValue()
                
                # Carregar dados
                pontos = []
                colaboradores = []
                
                # Carregar pontos eletrônicos
                arquivo_ponto = os.path.join("data", "ponto_eletronico.json")
                if os.path.exists(arquivo_ponto):
                    with open(arquivo_ponto, 'r', encoding='utf-8') as f:
                        pontos = json.load(f)
                
                # Carregar colaboradores
                arquivo_colaboradores = os.path.join("data", "colaboradores.json")
                if os.path.exists(arquivo_colaboradores):
                    with open(arquivo_colaboradores, 'r', encoding='utf-8') as f:
                        colaboradores = json.load(f)
                
                # Criar dicionário de colaboradores
                colaboradores_dict = {col['codigo']: col for col in colaboradores}
                
                # Filtrar colaborador específico se selecionado
                colaboradores_filtrados = colaboradores
                if colaborador_selecionado > 0:
                    matricula_selecionada = colaboradores_nomes[colaborador_selecionado].split('(')[1].split(')')[0]
                    colaboradores_filtrados = [col for col in colaboradores if col['codigo'] == matricula_selecionada]
                
                # Analisar horas extras
                horas_extras_data = []
                resumo_colaboradores = {}
                
                # Processar cada mês no período
                data_atual = datetime(ano_ini, mes_ini, 1)
                data_fim = datetime(ano_fim, mes_fim, 1)
                
                while data_atual <= data_fim:
                    # Processar cada colaborador
                    for colaborador in colaboradores_filtrados:
                        matricula = colaborador['codigo']
                        nome = colaborador['nome']
                        
                        if matricula not in resumo_colaboradores:
                            resumo_colaboradores[matricula] = {
                                'nome': nome,
                                'total_horas_extras': 0,
                                'dias_com_extras': 0,
                                'maior_extra_dia': 0,
                                'detalhes_mensais': {}
                            }
                        
                        # Processar cada dia do mês
                        dias_no_mes = 31 if data_atual.month in [1,3,5,7,8,10,12] else 30 if data_atual.month != 2 else 29 if data_atual.year % 4 == 0 else 28
                        
                        horas_extras_mes = 0
                        dias_extras_mes = 0
                        
                        for dia in range(1, dias_no_mes + 1):
                            data_str = f"{data_atual.year}-{data_atual.month:02d}-{dia:02d}"
                            
                            # Buscar registros de ponto para este dia
                            registros_dia = []
                            for ponto in pontos:
                                if (ponto.get('colaborador_id') == matricula and 
                                    ponto.get('data') == data_str):
                                    registros_dia.append(ponto)
                            
                            if len(registros_dia) >= 2:  # Pelo menos entrada e saída
                                # Ordenar por horário
                                registros_dia.sort(key=lambda x: x.get('hora', '00:00'))
                                
                                # Calcular horas trabalhadas
                                horas_trabalhadas = 0
                                entrada = None
                                
                                for i, registro in enumerate(registros_dia):
                                    hora_str = registro.get('hora', '00:00')
                                    try:
                                        hora = datetime.strptime(hora_str, '%H:%M').time()
                                        
                                        if i % 2 == 0:  # Entrada
                                            entrada = hora
                                        else:  # Saída
                                            if entrada:
                                                # Calcular diferença
                                                entrada_dt = datetime.combine(datetime.today(), entrada)
                                                saida_dt = datetime.combine(datetime.today(), hora)
                                                
                                                if saida_dt < entrada_dt:  # Passou da meia-noite
                                                    saida_dt += timedelta(days=1)
                                                
                                                diff = saida_dt - entrada_dt
                                                horas_trabalhadas += diff.total_seconds() / 3600
                                                entrada = None
                                    except:
                                        continue
                                
                                # Calcular horas extras
                                if horas_trabalhadas > jornada_padrao:
                                    horas_extras_dia = horas_trabalhadas - jornada_padrao
                                    
                                    if horas_extras_dia >= horas_minimas:
                                        # Registrar horas extras
                                        horas_extras_data.append({
                                            'codigo': matricula,
                                            'nome': nome,
                                            'data': data_str,
                                            'horas_trabalhadas': horas_trabalhadas,
                                            'horas_extras': horas_extras_dia,
                                            'registros': [r.get('hora', '') for r in registros_dia]
                                        })
                                        
                                        # Atualizar resumo
                                        resumo_colaboradores[matricula]['total_horas_extras'] += horas_extras_dia
                                        resumo_colaboradores[matricula]['dias_com_extras'] += 1
                                        resumo_colaboradores[matricula]['maior_extra_dia'] = max(
                                            resumo_colaboradores[matricula]['maior_extra_dia'], 
                                            horas_extras_dia
                                        )
                                        
                                        horas_extras_mes += horas_extras_dia
                                        dias_extras_mes += 1
                        
                        # Armazenar dados mensais
                        mes_key = f"{data_atual.year}-{data_atual.month:02d}"
                        resumo_colaboradores[matricula]['detalhes_mensais'][mes_key] = {
                            'horas_extras': horas_extras_mes,
                            'dias_com_extras': dias_extras_mes
                        }
                    
                    # Próximo mês
                    if data_atual.month == 12:
                        data_atual = datetime(data_atual.year + 1, 1, 1)
                    else:
                        data_atual = datetime(data_atual.year, data_atual.month + 1, 1)
                
                # Criar janela de resultado
                result_frame = wx.Frame(self, title="Relatório de Horas Extras", size=(900, 700))
                result_panel = wx.Panel(result_frame)
                
                if incluir_grafico:
                    # Criar notebook para abas
                    notebook = wx.Notebook(result_panel)
                    
                    # Aba Resumo
                    resumo_panel = wx.Panel(notebook)
                    resumo_text = wx.TextCtrl(resumo_panel, style=wx.TE_MULTILINE | wx.TE_READONLY)
                    
                    # Aba Detalhado
                    detalhado_panel = wx.Panel(notebook)
                    detalhado_text = wx.TextCtrl(detalhado_panel, style=wx.TE_MULTILINE | wx.TE_READONLY)
                    
                    # Aba Gráficos
                    grafico_panel = wx.Panel(notebook)
                    
                    notebook.AddPage(resumo_panel, "Resumo")
                    notebook.AddPage(detalhado_panel, "Detalhado")
                    notebook.AddPage(grafico_panel, "Gráficos")
                else:
                    # Apenas texto
                    resumo_text = wx.TextCtrl(result_panel, style=wx.TE_MULTILINE | wx.TE_READONLY)
                
                # Gerar conteúdo do resumo
                total_horas_extras = sum(item['horas_extras'] for item in horas_extras_data)
                total_dias_extras = len(horas_extras_data)
                colaboradores_com_extras = len([col for col in resumo_colaboradores.values() if col['total_horas_extras'] > 0])
                
                resumo_content = f"""RELATÓRIO DE HORAS EXTRAS
{'=' * 50}

Período: {mes_ini:02d}/{ano_ini} a {mes_fim:02d}/{ano_fim}
Jornada padrão: {jornada_padrao} horas
Horas extras mínimas: {horas_minimas} horas
Data de geração: {datetime.now().strftime('%d/%m/%Y %H:%M')}

RESUMO GERAL
{'-' * 30}
Total de horas extras: {total_horas_extras:.2f} horas
Total de dias com horas extras: {total_dias_extras}
Colaboradores com horas extras: {colaboradores_com_extras}
Média de horas extras por dia: {total_horas_extras/total_dias_extras if total_dias_extras > 0 else 0:.2f} horas
"""
                
                if incluir_resumo:
                    resumo_content += f"\nRESUMO POR COLABORADOR\n{'-' * 40}\n"
                    
                    # Ordenar por total de horas extras
                    colaboradores_ordenados = sorted(
                        [(mat, dados) for mat, dados in resumo_colaboradores.items() if dados['total_horas_extras'] > 0],
                        key=lambda x: x[1]['total_horas_extras'],
                        reverse=True
                    )
                    
                    for matricula, dados in colaboradores_ordenados:
                        resumo_content += f"\n{dados['nome']} (Matrícula: {matricula}):\n"
                        resumo_content += f"  Total de horas extras: {dados['total_horas_extras']:.2f} horas\n"
                        resumo_content += f"  Dias com horas extras: {dados['dias_com_extras']}\n"
                        resumo_content += f"  Maior extra em um dia: {dados['maior_extra_dia']:.2f} horas\n"
                        resumo_content += f"  Média por dia com extras: {dados['total_horas_extras']/dados['dias_com_extras'] if dados['dias_com_extras'] > 0 else 0:.2f} horas\n"
                        
                        # Detalhamento mensal
                        if dados['detalhes_mensais']:
                            resumo_content += f"  Detalhamento mensal:\n"
                            for mes, detalhes in sorted(dados['detalhes_mensais'].items()):
                                if detalhes['horas_extras'] > 0:
                                    ano, mes_num = mes.split('-')
                                    resumo_content += f"    {mes_num}/{ano}: {detalhes['horas_extras']:.2f}h ({detalhes['dias_com_extras']} dias)\n"
                
                resumo_text.SetValue(resumo_content)
                
                # Gerar conteúdo detalhado
                if incluir_detalhado:
                    detalhado_content = f"""RELATÓRIO DETALHADO DE HORAS EXTRAS
{'=' * 60}

Período: {mes_ini:02d}/{ano_ini} a {mes_fim:02d}/{ano_fim}

DETALHAMENTO POR DIA
{'-' * 40}
"""
                    
                    # Ordenar por data
                    horas_extras_ordenadas = sorted(horas_extras_data, key=lambda x: x['data'])
                    
                    for item in horas_extras_ordenadas:
                        data_formatada = datetime.strptime(item['data'], '%Y-%m-%d').strftime('%d/%m/%Y')
                        detalhado_content += f"\n{data_formatada} - {item['nome']} (Matrícula: {item['codigo']}):\n"
                        detalhado_content += f"  Horas trabalhadas: {item['horas_trabalhadas']:.2f}h\n"
                        detalhado_content += f"  Horas extras: {item['horas_extras']:.2f}h\n"
                        detalhado_content += f"  Registros de ponto: {', '.join(item['registros'])}\n"
                    
                    if incluir_grafico:
                        detalhado_text.SetValue(detalhado_content)
                
                # Criar gráficos
                if incluir_grafico and horas_extras_data:
                    fig = Figure(figsize=(12, 8))
                    
                    # Gráfico 1: Horas extras por colaborador
                    ax1 = fig.add_subplot(221)
                    colaboradores_nomes_graf = []
                    horas_por_colaborador = []
                    
                    for matricula, dados in colaboradores_ordenados[:10]:  # Top 10
                        colaboradores_nomes_graf.append(dados['nome'][:15] + '...' if len(dados['nome']) > 15 else dados['nome'])
                        horas_por_colaborador.append(dados['total_horas_extras'])
                    
                    if colaboradores_nomes_graf:
                        ax1.barh(range(len(colaboradores_nomes_graf)), horas_por_colaborador, color='orange', alpha=0.7)
                        ax1.set_yticks(range(len(colaboradores_nomes_graf)))
                        ax1.set_yticklabels(colaboradores_nomes_graf)
                        ax1.set_xlabel('Horas Extras')
                        ax1.set_title('Top 10 - Horas Extras por Colaborador')
                        ax1.grid(True, alpha=0.3)
                    
                    # Gráfico 2: Distribuição de horas extras por dia
                    ax2 = fig.add_subplot(222)
                    horas_por_dia = [item['horas_extras'] for item in horas_extras_data]
                    ax2.hist(horas_por_dia, bins=15, alpha=0.7, color='green')
                    ax2.set_xlabel('Horas Extras por Dia')
                    ax2.set_ylabel('Frequência')
                    ax2.set_title('Distribuição de Horas Extras por Dia')
                    ax2.grid(True, alpha=0.3)
                    
                    # Gráfico 3: Horas extras por mês
                    ax3 = fig.add_subplot(223)
                    horas_por_mes = {}
                    for item in horas_extras_data:
                        mes_key = item['data'][:7]  # YYYY-MM
                        horas_por_mes[mes_key] = horas_por_mes.get(mes_key, 0) + item['horas_extras']
                    
                    if horas_por_mes:
                        meses = sorted(horas_por_mes.keys())
                        valores = [horas_por_mes[mes] for mes in meses]
                        
                        ax3.bar(range(len(meses)), valores, color='red', alpha=0.7)
                        ax3.set_xticks(range(len(meses)))
                        ax3.set_xticklabels([mes.replace('-', '/') for mes in meses], rotation=45)
                        ax3.set_xlabel('Mês')
                        ax3.set_ylabel('Horas Extras')
                        ax3.set_title('Horas Extras por Mês')
                        ax3.grid(True, alpha=0.3)
                    
                    # Gráfico 4: Dias da semana com mais horas extras
                    ax4 = fig.add_subplot(224)
                    dias_semana = ['Segunda', 'Terça', 'Quarta', 'Quinta', 'Sexta', 'Sábado', 'Domingo']
                    horas_por_dia_semana = [0] * 7
                    
                    for item in horas_extras_data:
                        data_obj = datetime.strptime(item['data'], '%Y-%m-%d')
                        dia_semana = data_obj.weekday()  # 0 = segunda
                        horas_por_dia_semana[dia_semana] += item['horas_extras']
                    
                    ax4.bar(dias_semana, horas_por_dia_semana, color='purple', alpha=0.7)
                    ax4.set_xlabel('Dia da Semana')
                    ax4.set_ylabel('Total de Horas Extras')
                    ax4.set_title('Horas Extras por Dia da Semana')
                    ax4.tick_params(axis='x', rotation=45)
                    ax4.grid(True, alpha=0.3)
                    
                    fig.tight_layout()
                    
                    canvas = FigureCanvas(grafico_panel, -1, fig)
                    grafico_sizer = wx.BoxSizer(wx.VERTICAL)
                    grafico_sizer.Add(canvas, 1, wx.EXPAND)
                    grafico_panel.SetSizer(grafico_sizer)
                
                # Layout da janela de resultado
                if incluir_grafico:
                    result_sizer = wx.BoxSizer(wx.VERTICAL)
                    result_sizer.Add(notebook, 1, wx.EXPAND | wx.ALL, 5)
                    
                    # Sizers para as abas de texto
                    resumo_sizer = wx.BoxSizer(wx.VERTICAL)
                    resumo_sizer.Add(resumo_text, 1, wx.EXPAND | wx.ALL, 5)
                    resumo_panel.SetSizer(resumo_sizer)
                    
                    if incluir_detalhado:
                        detalhado_sizer = wx.BoxSizer(wx.VERTICAL)
                        detalhado_sizer.Add(detalhado_text, 1, wx.EXPAND | wx.ALL, 5)
                        detalhado_panel.SetSizer(detalhado_sizer)
                else:
                    result_sizer = wx.BoxSizer(wx.VERTICAL)
                    result_sizer.Add(resumo_text, 1, wx.EXPAND | wx.ALL, 5)
                
                # Botões de ação
                btn_sizer = wx.BoxSizer(wx.HORIZONTAL)
                btn_exportar = wx.Button(result_panel, label="Exportar TXT")
                btn_fechar = wx.Button(result_panel, label="Fechar")
                
                def on_exportar(evt):
                    with wx.FileDialog(result_frame, "Salvar relatório",
                                     wildcard="Arquivos de texto (*.txt)|*.txt",
                                     style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT) as fileDialog:
                        if fileDialog.ShowModal() == wx.ID_CANCEL:
                            return
                        
                        pathname = fileDialog.GetPath()
                        try:
                            with open(pathname, 'w', encoding='utf-8') as file:
                                file.write(resumo_content)
                                if incluir_detalhado:
                                    file.write("\n\n" + detalhado_content)
                            wx.MessageBox(f"Relatório exportado para {pathname}", "Sucesso", wx.OK | wx.ICON_INFORMATION)
                        except Exception as e:
                            wx.MessageBox(f"Erro ao exportar: {str(e)}", "Erro", wx.OK | wx.ICON_ERROR)
                
                def on_fechar(evt):
                    result_frame.Close()
                
                btn_exportar.Bind(wx.EVT_BUTTON, on_exportar)
                btn_fechar.Bind(wx.EVT_BUTTON, on_fechar)
                
                btn_sizer.Add(btn_exportar, 0, wx.ALL, 5)
                btn_sizer.Add(btn_fechar, 0, wx.ALL, 5)
                
                result_sizer.Add(btn_sizer, 0, wx.ALL | wx.CENTER, 5)
                result_panel.SetSizer(result_sizer)
                
                result_frame.Show()
                
        except Exception as e:
            wx.MessageBox(f"Erro ao gerar relatório: {str(e)}", "Erro", wx.OK | wx.ICON_ERROR)
        finally:
            if 'dialog' in locals():
                dialog.Destroy()
        
    def on_relatorio_faltas(self, event):
        """Gerar relatório de faltas e atrasos"""
        try:
            # Diálogo de configuração do relatório
            dialog = wx.Dialog(self, title="Configurar Relatório de Faltas", size=(500, 650))
            panel = wx.Panel(dialog)
            sizer = wx.BoxSizer(wx.VERTICAL)
            
            # Período
            periodo_box = wx.StaticBox(panel, label="Período")
            periodo_sizer = wx.StaticBoxSizer(periodo_box, wx.VERTICAL)
            
            # Data inicial
            inicial_sizer = wx.BoxSizer(wx.HORIZONTAL)
            inicial_sizer.Add(wx.StaticText(panel, label="De:"), 0, wx.ALL | wx.CENTER, 5)
            
            mes_inicial = wx.Choice(panel, choices=[f"{i:02d}" for i in range(1, 13)])
            mes_inicial.SetSelection(0)
            inicial_sizer.Add(mes_inicial, 0, wx.ALL, 5)
            
            ano_inicial = wx.Choice(panel, choices=[str(i) for i in range(2013, datetime.now().year + 1)])
            ano_inicial.SetSelection(0)
            inicial_sizer.Add(ano_inicial, 0, wx.ALL, 5)
            
            periodo_sizer.Add(inicial_sizer, 0, wx.ALL, 5)
            
            # Data final
            final_sizer = wx.BoxSizer(wx.HORIZONTAL)
            final_sizer.Add(wx.StaticText(panel, label="Até:"), 0, wx.ALL | wx.CENTER, 5)
            
            mes_final = wx.Choice(panel, choices=[f"{i:02d}" for i in range(1, 13)])
            mes_final.SetSelection(datetime.now().month - 1)
            final_sizer.Add(mes_final, 0, wx.ALL, 5)
            
            ano_final = wx.Choice(panel, choices=[str(i) for i in range(2013, datetime.now().year + 1)])
            ano_final.SetSelection(len(ano_final.GetItems()) - 1)
            final_sizer.Add(ano_final, 0, wx.ALL, 5)
            
            periodo_sizer.Add(final_sizer, 0, wx.ALL, 5)
            sizer.Add(periodo_sizer, 0, wx.ALL | wx.EXPAND, 10)
            
            # Filtro por colaborador
            colaborador_box = wx.StaticBox(panel, label="Colaborador")
            colaborador_sizer = wx.StaticBoxSizer(colaborador_box, wx.VERTICAL)
            
            colaboradores = self.carregar_colaboradores()
            nomes_colaboradores = ["Todos"] + [f"{col['nome']} ({col['codigo']})" for col in colaboradores]
            colaborador_choice = wx.Choice(panel, choices=nomes_colaboradores)
            colaborador_choice.SetSelection(0)
            colaborador_sizer.Add(colaborador_choice, 0, wx.ALL | wx.EXPAND, 5)
            
            sizer.Add(colaborador_sizer, 0, wx.ALL | wx.EXPAND, 10)
            
            # Critérios de falta
            criterios_box = wx.StaticBox(panel, label="Critérios")
            criterios_sizer = wx.StaticBoxSizer(criterios_box, wx.VERTICAL)
            
            # Tolerância de atraso
            tolerancia_sizer = wx.BoxSizer(wx.HORIZONTAL)
            tolerancia_sizer.Add(wx.StaticText(panel, label="Tolerância atraso (min):"), 0, wx.ALL | wx.CENTER, 5)
            tolerancia_ctrl = wx.SpinCtrl(panel, value="15", min=0, max=60)
            tolerancia_sizer.Add(tolerancia_ctrl, 0, wx.ALL, 5)
            criterios_sizer.Add(tolerancia_sizer, 0, wx.ALL, 5)
            
            # Horas mínimas para considerar presença
            horas_min_sizer = wx.BoxSizer(wx.HORIZONTAL)
            horas_min_sizer.Add(wx.StaticText(panel, label="Horas mín. presença:"), 0, wx.ALL | wx.CENTER, 5)
            horas_min_ctrl = wx.SpinCtrl(panel, value="4", min=1, max=12)
            horas_min_sizer.Add(horas_min_ctrl, 0, wx.ALL, 5)
            criterios_sizer.Add(horas_min_sizer, 0, wx.ALL, 5)
            
            sizer.Add(criterios_sizer, 0, wx.ALL | wx.EXPAND, 10)
            
            # Opções do relatório
            opcoes_box = wx.StaticBox(panel, label="Opções do Relatório")
            opcoes_sizer = wx.StaticBoxSizer(opcoes_box, wx.VERTICAL)
            
            incluir_atrasos_check = wx.CheckBox(panel, label="Incluir atrasos")
            incluir_atrasos_check.SetValue(True)
            opcoes_sizer.Add(incluir_atrasos_check, 0, wx.ALL, 5)
            
            incluir_saidas_check = wx.CheckBox(panel, label="Incluir saídas antecipadas")
            incluir_saidas_check.SetValue(True)
            opcoes_sizer.Add(incluir_saidas_check, 0, wx.ALL, 5)
            
            incluir_justificativas_check = wx.CheckBox(panel, label="Mostrar justificativas")
            incluir_justificativas_check.SetValue(False)
            opcoes_sizer.Add(incluir_justificativas_check, 0, wx.ALL, 5)
            
            incluir_grafico_check = wx.CheckBox(panel, label="Incluir gráficos")
            incluir_grafico_check.SetValue(True)
            opcoes_sizer.Add(incluir_grafico_check, 0, wx.ALL, 5)
            
            sizer.Add(opcoes_sizer, 0, wx.ALL | wx.EXPAND, 10)
            
            # Botões
            btn_sizer = wx.BoxSizer(wx.HORIZONTAL)
            btn_ok = wx.Button(panel, wx.ID_OK, "Gerar Relatório")
            btn_cancel = wx.Button(panel, wx.ID_CANCEL, "Cancelar")
            btn_sizer.Add(btn_ok, 0, wx.ALL, 5)
            btn_sizer.Add(btn_cancel, 0, wx.ALL, 5)
            sizer.Add(btn_sizer, 0, wx.ALL | wx.CENTER, 10)
            
            panel.SetSizer(sizer)
            
            if dialog.ShowModal() == wx.ID_OK:
                # Obter valores do diálogo
                data_inicial = datetime(int(ano_inicial.GetStringSelection()), 
                                      int(mes_inicial.GetStringSelection()), 1)
                data_final = datetime(int(ano_final.GetStringSelection()), 
                                    int(mes_final.GetStringSelection()), 1)
                
                # Último dia do mês final
                if data_final.month == 12:
                    data_final = data_final.replace(year=data_final.year + 1, month=1) - timedelta(days=1)
                else:
                    data_final = data_final.replace(month=data_final.month + 1) - timedelta(days=1)
                
                colaborador_selecionado = colaborador_choice.GetSelection()
                tolerancia_atraso = tolerancia_ctrl.GetValue()
                horas_minimas = horas_min_ctrl.GetValue()
                incluir_atrasos = incluir_atrasos_check.GetValue()
                incluir_saidas = incluir_saidas_check.GetValue()
                incluir_justificativas = incluir_justificativas_check.GetValue()
                incluir_grafico = incluir_grafico_check.GetValue()
                
                # Carregar dados
                ponto_file = os.path.join('data', 'ponto_eletronico.json')
                if not os.path.exists(ponto_file):
                    wx.MessageBox("Arquivo de ponto eletrônico não encontrado!", "Erro", wx.OK | wx.ICON_ERROR)
                    return
                
                with open(ponto_file, 'r', encoding='utf-8') as f:
                    registros_ponto = json.load(f)
                
                # Filtrar colaboradores
                if colaborador_selecionado == 0:  # Todos
                    colaboradores_filtrados = colaboradores
                else:
                    matricula_selecionada = colaboradores[colaborador_selecionado - 1]['codigo']
                    colaboradores_filtrados = [col for col in colaboradores if col['codigo'] == matricula_selecionada]
                
                # Analisar faltas e ocorrências
                relatorio_faltas = {}
                
                for colaborador in colaboradores_filtrados:
                    matricula = colaborador['codigo']
                    nome = colaborador['nome']
                    
                    # Filtrar registros do colaborador no período
                    registros_colaborador = []
                    for registro in registros_ponto:
                        if (registro['colaborador_id'] == matricula and 
                            data_inicial <= datetime.strptime(registro['data'], '%Y-%m-%d') <= data_final):
                            registros_colaborador.append(registro)
                    
                    # Criar dicionário de registros por data
                    registros_por_data = {}
                    for registro in registros_colaborador:
                        registros_por_data[registro['data']] = registro
                    
                    # Analisar cada dia útil do período
                    ocorrencias = []
                    dias_uteis = 0
                    dias_trabalhados = 0
                    total_atrasos = 0
                    total_saidas_antecipadas = 0
                    total_faltas = 0
                    
                    data_atual = data_inicial
                    while data_atual <= data_final:
                        # Considerar apenas dias úteis (segunda a sexta)
                        if data_atual.weekday() < 5:
                            dias_uteis += 1
                            data_str = data_atual.strftime('%Y-%m-%d')
                            
                            if data_str in registros_por_data:
                                registro = registros_por_data[data_str]
                                
                                # Verificar se tem entrada e saída
                                if 'entrada' in registro and 'saida' in registro:
                                    try:
                                        entrada = datetime.strptime(f"{data_str} {registro['entrada']}", '%Y-%m-%d %H:%M')
                                        saida = datetime.strptime(f"{data_str} {registro['saida']}", '%Y-%m-%d %H:%M')
                                        
                                        # Considerar passagem de meia-noite
                                        if saida < entrada:
                                            saida += timedelta(days=1)
                                        
                                        # Calcular horas trabalhadas
                                        horas_trabalhadas = (saida - entrada).total_seconds() / 3600
                                        if horas_trabalhadas > 6:  # Desconta intervalo
                                            horas_trabalhadas -= 1
                                        
                                        # Verificar se atingiu horas mínimas
                                        if horas_trabalhadas >= horas_minimas:
                                            dias_trabalhados += 1
                                            
                                            # Verificar atraso (assumindo entrada às 8:00)
                                            horario_entrada_padrao = entrada.replace(hour=8, minute=0, second=0)
                                            if incluir_atrasos and entrada > horario_entrada_padrao + timedelta(minutes=tolerancia_atraso):
                                                atraso_minutos = int((entrada - horario_entrada_padrao).total_seconds() / 60)
                                                ocorrencias.append({
                                                    'data': data_str,
                                                    'tipo': 'Atraso',
                                                    'descricao': f'Atraso de {atraso_minutos} minutos',
                                                    'entrada': registro['entrada'],
                                                    'saida': registro['saida'],
                                                    'horas': f'{horas_trabalhadas:.2f}'
                                                })
                                                total_atrasos += 1
                                            
                                            # Verificar saída antecipada (assumindo saída às 17:00)
                                            horario_saida_padrao = saida.replace(hour=17, minute=0, second=0)
                                            if incluir_saidas and saida < horario_saida_padrao - timedelta(minutes=tolerancia_atraso):
                                                antecipacao_minutos = int((horario_saida_padrao - saida).total_seconds() / 60)
                                                ocorrencias.append({
                                                    'data': data_str,
                                                    'tipo': 'Saída Antecipada',
                                                    'descricao': f'Saída {antecipacao_minutos} min antes',
                                                    'entrada': registro['entrada'],
                                                    'saida': registro['saida'],
                                                    'horas': f'{horas_trabalhadas:.2f}'
                                                })
                                                total_saidas_antecipadas += 1
                                        else:
                                            # Jornada incompleta
                                            ocorrencias.append({
                                                'data': data_str,
                                                'tipo': 'Jornada Incompleta',
                                                'descricao': f'Apenas {horas_trabalhadas:.2f}h trabalhadas',
                                                'entrada': registro['entrada'],
                                                'saida': registro['saida'],
                                                'horas': f'{horas_trabalhadas:.2f}'
                                            })
                                    except:
                                        # Erro no registro
                                        ocorrencias.append({
                                            'data': data_str,
                                            'tipo': 'Registro Inválido',
                                            'descricao': 'Horários inválidos',
                                            'entrada': registro.get('entrada', ''),
                                            'saida': registro.get('saida', ''),
                                            'horas': '0.00'
                                        })
                                else:
                                    # Registro incompleto
                                    ocorrencias.append({
                                        'data': data_str,
                                        'tipo': 'Registro Incompleto',
                                        'descricao': 'Falta entrada ou saída',
                                        'entrada': registro.get('entrada', ''),
                                        'saida': registro.get('saida', ''),
                                        'horas': '0.00'
                                    })
                            else:
                                # Falta completa
                                ocorrencias.append({
                                    'data': data_str,
                                    'tipo': 'Falta',
                                    'descricao': 'Ausência total',
                                    'entrada': '',
                                    'saida': '',
                                    'horas': '0.00'
                                })
                                total_faltas += 1
                        
                        data_atual += timedelta(days=1)
                    
                    # Calcular estatísticas
                    percentual_presenca = (dias_trabalhados / dias_uteis * 100) if dias_uteis > 0 else 0
                    percentual_faltas = (total_faltas / dias_uteis * 100) if dias_uteis > 0 else 0
                    
                    relatorio_faltas[matricula] = {
                        'nome': nome,
                        'codigo': matricula,
                        'dias_uteis': dias_uteis,
                        'dias_trabalhados': dias_trabalhados,
                        'total_faltas': total_faltas,
                        'total_atrasos': total_atrasos,
                        'total_saidas_antecipadas': total_saidas_antecipadas,
                        'percentual_presenca': percentual_presenca,
                        'percentual_faltas': percentual_faltas,
                        'ocorrencias': ocorrencias
                    }
                
                # Criar janela de relatório
                relatorio_frame = wx.Frame(self, title="Relatório de Faltas", size=(1200, 700))
                notebook = wx.Notebook(relatorio_frame)
                
                # Aba Resumo
                resumo_panel = wx.Panel(notebook)
                resumo_sizer = wx.BoxSizer(wx.VERTICAL)
                
                # Título
                titulo = wx.StaticText(resumo_panel, label="RELATÓRIO DE FALTAS E OCORRÊNCIAS")
                titulo_font = titulo.GetFont()
                titulo_font.PointSize += 4
                titulo_font = titulo_font.Bold()
                titulo.SetFont(titulo_font)
                resumo_sizer.Add(titulo, 0, wx.ALL | wx.CENTER, 10)
                
                # Período
                periodo_text = f"Período: {data_inicial.strftime('%d/%m/%Y')} a {data_final.strftime('%d/%m/%Y')}"
                resumo_sizer.Add(wx.StaticText(resumo_panel, label=periodo_text), 0, wx.ALL | wx.CENTER, 5)
                
                # Grid de resumo
                resumo_grid = wx.grid.Grid(resumo_panel)
                resumo_grid.CreateGrid(len(relatorio_faltas), 7)
                
                # Cabeçalhos
                resumo_grid.SetColLabelValue(0, "Matrícula")
                resumo_grid.SetColLabelValue(1, "Nome")
                resumo_grid.SetColLabelValue(2, "Dias Úteis")
                resumo_grid.SetColLabelValue(3, "Dias Trabalhados")
                resumo_grid.SetColLabelValue(4, "Faltas")
                resumo_grid.SetColLabelValue(5, "Atrasos")
                resumo_grid.SetColLabelValue(6, "% Presença")
                
                # Dados
                row = 0
                total_dias_uteis = 0
                total_dias_trabalhados = 0
                total_faltas_geral = 0
                total_atrasos_geral = 0
                
                for matricula, dados in relatorio_faltas.items():
                    resumo_grid.SetCellValue(row, 0, matricula)
                    resumo_grid.SetCellValue(row, 1, dados['nome'])
                    resumo_grid.SetCellValue(row, 2, str(dados['dias_uteis']))
                    resumo_grid.SetCellValue(row, 3, str(dados['dias_trabalhados']))
                    resumo_grid.SetCellValue(row, 4, str(dados['total_faltas']))
                    resumo_grid.SetCellValue(row, 5, str(dados['total_atrasos']))
                    resumo_grid.SetCellValue(row, 6, f"{dados['percentual_presenca']:.1f}%")
                    
                    # Colorir baseado na performance
                    if dados['percentual_presenca'] >= 95:
                        resumo_grid.SetCellTextColour(row, 6, wx.Colour(0, 128, 0))
                    elif dados['percentual_presenca'] >= 85:
                        resumo_grid.SetCellTextColour(row, 6, wx.Colour(255, 165, 0))
                    else:
                        resumo_grid.SetCellTextColour(row, 6, wx.Colour(255, 0, 0))
                    
                    # Colorir faltas
                    if dados['total_faltas'] > 0:
                        resumo_grid.SetCellTextColour(row, 4, wx.Colour(255, 0, 0))
                    
                    # Colorir atrasos
                    if dados['total_atrasos'] > 3:
                        resumo_grid.SetCellTextColour(row, 5, wx.Colour(255, 165, 0))
                    elif dados['total_atrasos'] > 0:
                        resumo_grid.SetCellTextColour(row, 5, wx.Colour(255, 165, 0))
                    
                    total_dias_uteis += dados['dias_uteis']
                    total_dias_trabalhados += dados['dias_trabalhados']
                    total_faltas_geral += dados['total_faltas']
                    total_atrasos_geral += dados['total_atrasos']
                    
                    row += 1
                
                resumo_grid.AutoSizeColumns()
                resumo_sizer.Add(resumo_grid, 1, wx.ALL | wx.EXPAND, 10)
                
                # Estatísticas gerais
                if len(relatorio_faltas) > 0:
                    media_presenca = (total_dias_trabalhados / total_dias_uteis * 100) if total_dias_uteis > 0 else 0
                    stats_text = f"Estatísticas Gerais: {len(relatorio_faltas)} colaboradores | "
                    stats_text += f"Média de Presença: {media_presenca:.1f}% | "
                    stats_text += f"Total de Faltas: {total_faltas_geral} | Total de Atrasos: {total_atrasos_geral}"
                    resumo_sizer.Add(wx.StaticText(resumo_panel, label=stats_text), 0, wx.ALL | wx.CENTER, 10)
                
                resumo_panel.SetSizer(resumo_sizer)
                notebook.AddPage(resumo_panel, "Resumo")
                
                # Aba Detalhado
                detalhado_panel = wx.Panel(notebook)
                detalhado_sizer = wx.BoxSizer(wx.VERTICAL)
                
                # Escolha do colaborador para detalhamento
                if len(relatorio_faltas) > 1:
                    colabs_choice = wx.Choice(detalhado_panel, 
                                            choices=[f"{dados['nome']} ({matricula})" 
                                                    for matricula, dados in relatorio_faltas.items()])
                    colabs_choice.SetSelection(0)
                    detalhado_sizer.Add(wx.StaticText(detalhado_panel, label="Colaborador:"), 0, wx.ALL, 5)
                    detalhado_sizer.Add(colabs_choice, 0, wx.ALL | wx.EXPAND, 5)
                
                # Grid detalhado
                detalhado_grid = wx.grid.Grid(detalhado_panel)
                
                # Usar dados do primeiro colaborador como exemplo
                primeiro_colaborador = list(relatorio_faltas.values())[0]
                ocorrencias = primeiro_colaborador['ocorrencias']
                
                detalhado_grid.CreateGrid(len(ocorrencias), 6)
                detalhado_grid.SetColLabelValue(0, "Data")
                detalhado_grid.SetColLabelValue(1, "Tipo")
                detalhado_grid.SetColLabelValue(2, "Descrição")
                detalhado_grid.SetColLabelValue(3, "Entrada")
                detalhado_grid.SetColLabelValue(4, "Saída")
                detalhado_grid.SetColLabelValue(5, "Horas")
                
                row = 0
                for ocorrencia in ocorrencias:
                    detalhado_grid.SetCellValue(row, 0, datetime.strptime(ocorrencia['data'], '%Y-%m-%d').strftime('%d/%m/%Y'))
                    detalhado_grid.SetCellValue(row, 1, ocorrencia['tipo'])
                    detalhado_grid.SetCellValue(row, 2, ocorrencia['descricao'])
                    detalhado_grid.SetCellValue(row, 3, ocorrencia['entrada'])
                    detalhado_grid.SetCellValue(row, 4, ocorrencia['saida'])
                    detalhado_grid.SetCellValue(row, 5, ocorrencia['horas'])
                    
                    # Colorir por tipo
                    if ocorrencia['tipo'] == 'Falta':
                        detalhado_grid.SetCellTextColour(row, 1, wx.Colour(255, 0, 0))
                    elif ocorrencia['tipo'] == 'Atraso':
                        detalhado_grid.SetCellTextColour(row, 1, wx.Colour(255, 165, 0))
                    elif ocorrencia['tipo'] == 'Saída Antecipada':
                        detalhado_grid.SetCellTextColour(row, 1, wx.Colour(255, 165, 0))
                    elif 'Incompleta' in ocorrencia['tipo'] or 'Inválido' in ocorrencia['tipo']:
                        detalhado_grid.SetCellTextColour(row, 1, wx.Colour(128, 128, 128))
                    
                    row += 1
                
                detalhado_grid.AutoSizeColumns()
                detalhado_sizer.Add(detalhado_grid, 1, wx.ALL | wx.EXPAND, 10)
                
                detalhado_panel.SetSizer(detalhado_sizer)
                notebook.AddPage(detalhado_panel, "Detalhado")
                
                # Aba Gráficos (se solicitado)
                if incluir_grafico:
                    grafico_panel = wx.Panel(notebook)
                    grafico_sizer = wx.BoxSizer(wx.VERTICAL)
                    
                    # Criar figura matplotlib
                    fig = Figure(figsize=(12, 8))
                    
                    # Gráfico 1: Percentual de presença por colaborador
                    ax1 = fig.add_subplot(2, 2, 1)
                    nomes = [dados['nome'][:15] for dados in relatorio_faltas.values()]
                    presencas = [dados['percentual_presenca'] for dados in relatorio_faltas.values()]
                    cores = ['green' if p >= 95 else 'orange' if p >= 85 else 'red' for p in presencas]
                    
                    ax1.bar(range(len(nomes)), presencas, color=cores, alpha=0.7)
                    ax1.set_title('Percentual de Presença por Colaborador')
                    ax1.set_xlabel('Colaboradores')
                    ax1.set_ylabel('Presença (%)')
                    ax1.set_xticks(range(len(nomes)))
                    ax1.set_xticklabels(nomes, rotation=45, ha='right')
                    ax1.set_ylim(0, 100)
                    ax1.axhline(y=95, color='green', linestyle='--', alpha=0.5, label='Meta 95%')
                    ax1.axhline(y=85, color='orange', linestyle='--', alpha=0.5, label='Alerta 85%')
                    ax1.legend()
                    ax1.grid(True, alpha=0.3)
                    
                    # Gráfico 2: Distribuição de tipos de ocorrências
                    ax2 = fig.add_subplot(2, 2, 2)
                    tipos_count = {}
                    for dados in relatorio_faltas.values():
                        for ocorrencia in dados['ocorrencias']:
                            tipo = ocorrencia['tipo']
                            tipos_count[tipo] = tipos_count.get(tipo, 0) + 1
                    
                    if tipos_count:
                        ax2.pie(tipos_count.values(), labels=tipos_count.keys(), autopct='%1.1f%%')
                        ax2.set_title('Distribuição de Tipos de Ocorrências')
                    
                    # Gráfico 3: Faltas vs Atrasos
                    ax3 = fig.add_subplot(2, 2, 3)
                    faltas = [dados['total_faltas'] for dados in relatorio_faltas.values()]
                    atrasos = [dados['total_atrasos'] for dados in relatorio_faltas.values()]
                    
                    ax3.scatter(faltas, atrasos, alpha=0.6, s=100)
                    ax3.set_title('Faltas vs Atrasos por Colaborador')
                    ax3.set_xlabel('Total de Faltas')
                    ax3.set_ylabel('Total de Atrasos')
                    ax3.grid(True, alpha=0.3)
                    
                    # Adicionar nomes dos pontos
                    for i, nome in enumerate(nomes):
                        ax3.annotate(nome[:10], (faltas[i], atrasos[i]), xytext=(5, 5), 
                                   textcoords='offset points', fontsize=8)
                    
                    # Gráfico 4: Ranking de colaboradores
                    ax4 = fig.add_subplot(2, 2, 4)
                    colaboradores_ordenados = sorted(relatorio_faltas.items(), 
                                                   key=lambda x: x[1]['percentual_presenca'], reverse=True)
                    
                    nomes_rank = [dados['nome'][:15] for _, dados in colaboradores_ordenados]
                    presencas_rank = [dados['percentual_presenca'] for _, dados in colaboradores_ordenados]
                    
                    ax4.barh(range(len(nomes_rank)), presencas_rank, alpha=0.7)
                    ax4.set_title('Ranking de Presença')
                    ax4.set_xlabel('Presença (%)')
                    ax4.set_yticks(range(len(nomes_rank)))
                    ax4.set_yticklabels(nomes_rank)
                    ax4.set_xlim(0, 100)
                    ax4.grid(True, alpha=0.3)
                    
                    plt.tight_layout()
                    
                    # Canvas para wxPython
                    canvas = FigureCanvas(grafico_panel, -1, fig)
                    grafico_sizer.Add(canvas, 1, wx.ALL | wx.EXPAND, 5)
                    
                    grafico_panel.SetSizer(grafico_sizer)
                    notebook.AddPage(grafico_panel, "Gráficos")
                
                # Botões de ação
                btn_panel = wx.Panel(relatorio_frame)
                btn_sizer = wx.BoxSizer(wx.HORIZONTAL)
                
                def on_exportar_txt(event):
                    with wx.FileDialog(relatorio_frame, "Salvar relatório",
                                     wildcard="Arquivos de texto (*.txt)|*.txt",
                                     style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT) as fileDialog:
                        
                        if fileDialog.ShowModal() == wx.ID_CANCEL:
                            return
                        
                        pathname = fileDialog.GetPath()
                        try:
                            with open(pathname, 'w', encoding='utf-8') as file:
                                file.write("RELATÓRIO DE FALTAS E OCORRÊNCIAS\n")
                                file.write("=" * 50 + "\n\n")
                                file.write(f"Período: {data_inicial.strftime('%d/%m/%Y')} a {data_final.strftime('%d/%m/%Y')}\n")
                                file.write(f"Tolerância de atraso: {tolerancia_atraso} minutos\n")
                                file.write(f"Horas mínimas para presença: {horas_minimas} horas\n\n")
                                
                                file.write("RESUMO POR COLABORADOR\n")
                                file.write("-" * 30 + "\n")
                                
                                for matricula, dados in relatorio_faltas.items():
                                    file.write(f"Matrícula: {matricula}\n")
                                    file.write(f"Nome: {dados['nome']}\n")
                                    file.write(f"Dias úteis no período: {dados['dias_uteis']}\n")
                                    file.write(f"Dias trabalhados: {dados['dias_trabalhados']}\n")
                                    file.write(f"Total de faltas: {dados['total_faltas']}\n")
                                    file.write(f"Total de atrasos: {dados['total_atrasos']}\n")
                                    file.write(f"Percentual de presença: {dados['percentual_presenca']:.1f}%\n")
                                    
                                    if dados['ocorrencias']:
                                        file.write("\nOcorrências:\n")
                                        for ocorrencia in dados['ocorrencias']:
                                            data_ocorrencia = datetime.strptime(ocorrencia['data'], '%Y-%m-%d').strftime('%d/%m/%Y')
                                            file.write(f"  {data_ocorrencia} - {ocorrencia['tipo']}: {ocorrencia['descricao']}\n")
                                    
                                    file.write("\n" + "-" * 30 + "\n")
                                
                                # Estatísticas gerais
                                if len(relatorio_faltas) > 0:
                                    media_presenca = (total_dias_trabalhados / total_dias_uteis * 100) if total_dias_uteis > 0 else 0
                                    file.write(f"\nESTATÍSTICAS GERAIS\n")
                                    file.write(f"Total de colaboradores: {len(relatorio_faltas)}\n")
                                    file.write(f"Média geral de presença: {media_presenca:.1f}%\n")
                                    file.write(f"Total geral de faltas: {total_faltas_geral}\n")
                                    file.write(f"Total geral de atrasos: {total_atrasos_geral}\n")
                                
                            wx.MessageBox("Relatório exportado com sucesso!", "Sucesso", wx.OK | wx.ICON_INFORMATION)
                        except Exception as e:
                            wx.MessageBox(f"Erro ao exportar: {str(e)}", "Erro", wx.OK | wx.ICON_ERROR)
                
                def on_exportar_csv(event):
                    with wx.FileDialog(relatorio_frame, "Salvar lista de ocorrências",
                                     wildcard="Arquivos CSV (*.csv)|*.csv",
                                     style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT) as fileDialog:
                        
                        if fileDialog.ShowModal() == wx.ID_CANCEL:
                            return
                        
                        pathname = fileDialog.GetPath()
                        try:
                            with open(pathname, 'w', encoding='utf-8', newline='') as file:
                                import csv
                                writer = csv.writer(file)
                                
                                # Cabeçalho
                                writer.writerow(['Matrícula', 'Nome', 'Data', 'Tipo', 'Descrição', 'Entrada', 'Saída', 'Horas'])
                                
                                # Dados
                                for matricula, dados in relatorio_faltas.items():
                                    for ocorrencia in dados['ocorrencias']:
                                        data_formatada = datetime.strptime(ocorrencia['data'], '%Y-%m-%d').strftime('%d/%m/%Y')
                                        writer.writerow([
                                            matricula,
                                            dados['nome'],
                                            data_formatada,
                                            ocorrencia['tipo'],
                                            ocorrencia['descricao'],
                                            ocorrencia['entrada'],
                                            ocorrencia['saida'],
                                            ocorrencia['horas']
                                        ])
                                
                            wx.MessageBox("Lista de ocorrências exportada com sucesso!", "Sucesso", wx.OK | wx.ICON_INFORMATION)
                        except Exception as e:
                            wx.MessageBox(f"Erro ao exportar: {str(e)}", "Erro", wx.OK | wx.ICON_ERROR)
                
                btn_exportar_txt = wx.Button(btn_panel, label="Exportar TXT")
                btn_exportar_txt.Bind(wx.EVT_BUTTON, on_exportar_txt)
                btn_sizer.Add(btn_exportar_txt, 0, wx.ALL, 5)
                
                btn_exportar_csv = wx.Button(btn_panel, label="Exportar CSV")
                btn_exportar_csv.Bind(wx.EVT_BUTTON, on_exportar_csv)
                btn_sizer.Add(btn_exportar_csv, 0, wx.ALL, 5)
                
                btn_fechar = wx.Button(btn_panel, wx.ID_CLOSE, "Fechar")
                btn_fechar.Bind(wx.EVT_BUTTON, lambda evt: relatorio_frame.Close())
                btn_sizer.Add(btn_fechar, 0, wx.ALL, 5)
                
                btn_panel.SetSizer(btn_sizer)
                
                # Layout principal
                main_sizer = wx.BoxSizer(wx.VERTICAL)
                main_sizer.Add(notebook, 1, wx.ALL | wx.EXPAND, 5)
                main_sizer.Add(btn_panel, 0, wx.ALL | wx.CENTER, 5)
                
                relatorio_frame.SetSizer(main_sizer)
                relatorio_frame.Show()
                
            dialog.Destroy()
            
        except Exception as e:
            wx.MessageBox(f"Erro ao gerar relatório: {str(e)}", "Erro", wx.OK | wx.ICON_ERROR)
        
    def on_relatorio_banco_horas(self, event):
        """Gerar relatório de banco de horas"""
        try:
            # Diálogo de configuração do relatório
            dialog = wx.Dialog(self, title="Configurar Relatório de Banco de Horas", size=(500, 600))
            panel = wx.Panel(dialog)
            sizer = wx.BoxSizer(wx.VERTICAL)
            
            # Período
            periodo_box = wx.StaticBox(panel, label="Período")
            periodo_sizer = wx.StaticBoxSizer(periodo_box, wx.VERTICAL)
            
            # Data inicial
            inicial_sizer = wx.BoxSizer(wx.HORIZONTAL)
            inicial_sizer.Add(wx.StaticText(panel, label="De:"), 0, wx.ALL | wx.CENTER, 5)
            
            mes_inicial = wx.Choice(panel, choices=[f"{i:02d}" for i in range(1, 13)])
            mes_inicial.SetSelection(0)
            inicial_sizer.Add(mes_inicial, 0, wx.ALL, 5)
            
            ano_inicial = wx.Choice(panel, choices=[str(i) for i in range(2013, datetime.now().year + 1)])
            ano_inicial.SetSelection(0)
            inicial_sizer.Add(ano_inicial, 0, wx.ALL, 5)
            
            periodo_sizer.Add(inicial_sizer, 0, wx.ALL, 5)
            
            # Data final
            final_sizer = wx.BoxSizer(wx.HORIZONTAL)
            final_sizer.Add(wx.StaticText(panel, label="Até:"), 0, wx.ALL | wx.CENTER, 5)
            
            mes_final = wx.Choice(panel, choices=[f"{i:02d}" for i in range(1, 13)])
            mes_final.SetSelection(datetime.now().month - 1)
            final_sizer.Add(mes_final, 0, wx.ALL, 5)
            
            ano_final = wx.Choice(panel, choices=[str(i) for i in range(2013, datetime.now().year + 1)])
            ano_final.SetSelection(len(ano_final.GetItems()) - 1)
            final_sizer.Add(ano_final, 0, wx.ALL, 5)
            
            periodo_sizer.Add(final_sizer, 0, wx.ALL, 5)
            sizer.Add(periodo_sizer, 0, wx.ALL | wx.EXPAND, 10)
            
            # Filtro por colaborador
            colaborador_box = wx.StaticBox(panel, label="Colaborador")
            colaborador_sizer = wx.StaticBoxSizer(colaborador_box, wx.VERTICAL)
            
            colaboradores = self.carregar_colaboradores()
            nomes_colaboradores = ["Todos"] + [f"{col['nome']} ({col['codigo']})" for col in colaboradores]
            colaborador_choice = wx.Choice(panel, choices=nomes_colaboradores)
            colaborador_choice.SetSelection(0)
            colaborador_sizer.Add(colaborador_choice, 0, wx.ALL | wx.EXPAND, 5)
            
            sizer.Add(colaborador_sizer, 0, wx.ALL | wx.EXPAND, 10)
            
            # Configurações
            config_box = wx.StaticBox(panel, label="Configurações")
            config_sizer = wx.StaticBoxSizer(config_box, wx.VERTICAL)
            
            # Jornada de trabalho
            jornada_sizer = wx.BoxSizer(wx.HORIZONTAL)
            jornada_sizer.Add(wx.StaticText(panel, label="Jornada diária (horas):"), 0, wx.ALL | wx.CENTER, 5)
            jornada_ctrl = wx.SpinCtrl(panel, value="8", min=1, max=12)
            jornada_sizer.Add(jornada_ctrl, 0, wx.ALL, 5)
            config_sizer.Add(jornada_sizer, 0, wx.ALL, 5)
            
            sizer.Add(config_sizer, 0, wx.ALL | wx.EXPAND, 10)
            
            # Opções do relatório
            opcoes_box = wx.StaticBox(panel, label="Opções do Relatório")
            opcoes_sizer = wx.StaticBoxSizer(opcoes_box, wx.VERTICAL)
            
            detalhado_check = wx.CheckBox(panel, label="Relatório detalhado por mês")
            detalhado_check.SetValue(True)
            opcoes_sizer.Add(detalhado_check, 0, wx.ALL, 5)
            
            grafico_check = wx.CheckBox(panel, label="Incluir gráficos")
            grafico_check.SetValue(True)
            opcoes_sizer.Add(grafico_check, 0, wx.ALL, 5)
            
            historico_check = wx.CheckBox(panel, label="Mostrar histórico de compensações")
            historico_check.SetValue(False)
            opcoes_sizer.Add(historico_check, 0, wx.ALL, 5)
            
            sizer.Add(opcoes_sizer, 0, wx.ALL | wx.EXPAND, 10)
            
            # Botões
            btn_sizer = wx.BoxSizer(wx.HORIZONTAL)
            btn_ok = wx.Button(panel, wx.ID_OK, "Gerar Relatório")
            btn_cancel = wx.Button(panel, wx.ID_CANCEL, "Cancelar")
            btn_sizer.Add(btn_ok, 0, wx.ALL, 5)
            btn_sizer.Add(btn_cancel, 0, wx.ALL, 5)
            sizer.Add(btn_sizer, 0, wx.ALL | wx.CENTER, 10)
            
            panel.SetSizer(sizer)
            
            if dialog.ShowModal() == wx.ID_OK:
                # Obter valores do diálogo
                data_inicial = datetime(int(ano_inicial.GetStringSelection()), 
                                      int(mes_inicial.GetStringSelection()), 1)
                data_final = datetime(int(ano_final.GetStringSelection()), 
                                    int(mes_final.GetStringSelection()), 1)
                
                # Último dia do mês final
                if data_final.month == 12:
                    data_final = data_final.replace(year=data_final.year + 1, month=1) - timedelta(days=1)
                else:
                    data_final = data_final.replace(month=data_final.month + 1) - timedelta(days=1)
                
                colaborador_selecionado = colaborador_choice.GetSelection()
                jornada_diaria = jornada_ctrl.GetValue()
                incluir_detalhado = detalhado_check.GetValue()
                incluir_grafico = grafico_check.GetValue()
                mostrar_historico = historico_check.GetValue()
                
                # Carregar dados
                ponto_file = os.path.join('data', 'ponto_eletronico.json')
                if not os.path.exists(ponto_file):
                    wx.MessageBox("Arquivo de ponto eletrônico não encontrado!", "Erro", wx.OK | wx.ICON_ERROR)
                    return
                
                with open(ponto_file, 'r', encoding='utf-8') as f:
                    registros_ponto = json.load(f)
                
                # Filtrar colaboradores
                if colaborador_selecionado == 0:  # Todos
                    colaboradores_filtrados = colaboradores
                else:
                    matricula_selecionada = colaboradores[colaborador_selecionado - 1]['codigo']
                    colaboradores_filtrados = [col for col in colaboradores if col['codigo'] == matricula_selecionada]
                
                # Calcular banco de horas
                banco_horas_data = {}
                
                for colaborador in colaboradores_filtrados:
                    matricula = colaborador['codigo']
                    nome = colaborador['nome']
                    
                    # Filtrar registros do colaborador no período
                    registros_colaborador = []
                    for registro in registros_ponto:
                        if (registro['colaborador_id'] == matricula and 
                            data_inicial <= datetime.strptime(registro['data'], '%Y-%m-%d') <= data_final):
                            registros_colaborador.append(registro)
                    
                    # Calcular horas por mês
                    horas_por_mes = {}
                    data_atual = data_inicial
                    
                    while data_atual <= data_final:
                        mes_key = data_atual.strftime('%Y-%m')
                        horas_por_mes[mes_key] = {
                            'trabalhadas': 0,
                            'esperadas': 0,
                            'dias_uteis': 0,
                            'saldo': 0
                        }
                        
                        # Contar dias úteis do mês (seg-sex)
                        primeiro_dia = data_atual.replace(day=1)
                        if data_atual.month == 12:
                            ultimo_dia = data_atual.replace(year=data_atual.year + 1, month=1, day=1) - timedelta(days=1)
                        else:
                            ultimo_dia = data_atual.replace(month=data_atual.month + 1, day=1) - timedelta(days=1)
                        
                        dia_atual = primeiro_dia
                        while dia_atual <= ultimo_dia:
                            if dia_atual.weekday() < 5:  # Segunda a sexta
                                horas_por_mes[mes_key]['dias_uteis'] += 1
                            dia_atual += timedelta(days=1)
                        
                        horas_por_mes[mes_key]['esperadas'] = horas_por_mes[mes_key]['dias_uteis'] * jornada_diaria
                        
                        # Próximo mês
                        if data_atual.month == 12:
                            data_atual = data_atual.replace(year=data_atual.year + 1, month=1)
                        else:
                            data_atual = data_atual.replace(month=data_atual.month + 1)
                    
                    # Calcular horas trabalhadas por dia
                    for registro in registros_colaborador:
                        data_registro = datetime.strptime(registro['data'], '%Y-%m-%d')
                        mes_key = data_registro.strftime('%Y-%m')
                        
                        if mes_key in horas_por_mes:
                            # Calcular horas do dia
                            horas_dia = 0
                            if 'entrada' in registro and 'saida' in registro:
                                try:
                                    entrada = datetime.strptime(f"{registro['data']} {registro['entrada']}", '%Y-%m-%d %H:%M')
                                    saida = datetime.strptime(f"{registro['data']} {registro['saida']}", '%Y-%m-%d %H:%M')
                                    
                                    # Considerar passagem de meia-noite
                                    if saida < entrada:
                                        saida += timedelta(days=1)
                                    
                                    # Descontar intervalo (1 hora)
                                    horas_trabalhadas = (saida - entrada).total_seconds() / 3600
                                    if horas_trabalhadas > 6:  # Se trabalhou mais de 6h, desconta intervalo
                                        horas_trabalhadas -= 1
                                    
                                    horas_dia = max(0, horas_trabalhadas)
                                except:
                                    horas_dia = 0
                            
                            horas_por_mes[mes_key]['trabalhadas'] += horas_dia
                    
                    # Calcular saldo mensal e acumulado
                    saldo_acumulado = 0
                    for mes_key in sorted(horas_por_mes.keys()):
                        saldo_mensal = horas_por_mes[mes_key]['trabalhadas'] - horas_por_mes[mes_key]['esperadas']
                        horas_por_mes[mes_key]['saldo'] = saldo_mensal
                        saldo_acumulado += saldo_mensal
                    
                    banco_horas_data[matricula] = {
                        'nome': nome,
                        'codigo': matricula,
                        'saldo_total': saldo_acumulado,
                        'horas_por_mes': horas_por_mes
                    }
                
                # Criar janela de relatório
                relatorio_frame = wx.Frame(self, title="Relatório de Banco de Horas", size=(1000, 700))
                notebook = wx.Notebook(relatorio_frame)
                
                # Aba Resumo
                resumo_panel = wx.Panel(notebook)
                resumo_sizer = wx.BoxSizer(wx.VERTICAL)
                
                # Título
                titulo = wx.StaticText(resumo_panel, label="RELATÓRIO DE BANCO DE HORAS")
                titulo_font = titulo.GetFont()
                titulo_font.PointSize += 4
                titulo_font = titulo_font.Bold()
                titulo.SetFont(titulo_font)
                resumo_sizer.Add(titulo, 0, wx.ALL | wx.CENTER, 10)
                
                # Período
                periodo_text = f"Período: {data_inicial.strftime('%m/%Y')} a {data_final.strftime('%m/%Y')}"
                resumo_sizer.Add(wx.StaticText(resumo_panel, label=periodo_text), 0, wx.ALL | wx.CENTER, 5)
                
                # Grid de resumo
                resumo_grid = wx.grid.Grid(resumo_panel)
                resumo_grid.CreateGrid(len(banco_horas_data), 4)
                
                # Cabeçalhos
                resumo_grid.SetColLabelValue(0, "Matrícula")
                resumo_grid.SetColLabelValue(1, "Nome")
                resumo_grid.SetColLabelValue(2, "Saldo (Horas)")
                resumo_grid.SetColLabelValue(3, "Status")
                
                # Dados
                row = 0
                total_credito = 0
                total_debito = 0
                
                for matricula, dados in banco_horas_data.items():
                    resumo_grid.SetCellValue(row, 0, matricula)
                    resumo_grid.SetCellValue(row, 1, dados['nome'])
                    
                    saldo = dados['saldo_total']
                    resumo_grid.SetCellValue(row, 2, f"{saldo:.2f}")
                    
                    if saldo > 0:
                        resumo_grid.SetCellValue(row, 3, "Crédito")
                        resumo_grid.SetCellTextColour(row, 2, wx.Colour(0, 128, 0))
                        resumo_grid.SetCellTextColour(row, 3, wx.Colour(0, 128, 0))
                        total_credito += saldo
                    elif saldo < 0:
                        resumo_grid.SetCellValue(row, 3, "Débito")
                        resumo_grid.SetCellTextColour(row, 2, wx.Colour(255, 0, 0))
                        resumo_grid.SetCellTextColour(row, 3, wx.Colour(255, 0, 0))
                        total_debito += abs(saldo)
                    else:
                        resumo_grid.SetCellValue(row, 3, "Zerado")
                    
                    row += 1
                
                resumo_grid.AutoSizeColumns()
                resumo_sizer.Add(resumo_grid, 1, wx.ALL | wx.EXPAND, 10)
                
                # Totais
                totais_text = f"Total em Crédito: {total_credito:.2f}h | Total em Débito: {total_debito:.2f}h"
                resumo_sizer.Add(wx.StaticText(resumo_panel, label=totais_text), 0, wx.ALL | wx.CENTER, 10)
                
                resumo_panel.SetSizer(resumo_sizer)
                notebook.AddPage(resumo_panel, "Resumo")
                
                # Aba Detalhado (se solicitado)
                if incluir_detalhado:
                    detalhado_panel = wx.Panel(notebook)
                    detalhado_sizer = wx.BoxSizer(wx.VERTICAL)
                    
                    # Escolha do colaborador para detalhamento
                    if len(banco_horas_data) > 1:
                        colabs_choice = wx.Choice(detalhado_panel, 
                                                choices=[f"{dados['nome']} ({matricula})" 
                                                        for matricula, dados in banco_horas_data.items()])
                        colabs_choice.SetSelection(0)
                        detalhado_sizer.Add(wx.StaticText(detalhado_panel, label="Colaborador:"), 0, wx.ALL, 5)
                        detalhado_sizer.Add(colabs_choice, 0, wx.ALL | wx.EXPAND, 5)
                        
                        def on_colaborador_change(event):
                            # Atualizar grid detalhado
                            pass
                        
                        colabs_choice.Bind(wx.EVT_CHOICE, on_colaborador_change)
                    
                    # Grid detalhado
                    detalhado_grid = wx.grid.Grid(detalhado_panel)
                    
                    # Usar dados do primeiro colaborador como exemplo
                    primeiro_colaborador = list(banco_horas_data.values())[0]
                    meses = sorted(primeiro_colaborador['horas_por_mes'].keys())
                    
                    detalhado_grid.CreateGrid(len(meses), 6)
                    detalhado_grid.SetColLabelValue(0, "Mês/Ano")
                    detalhado_grid.SetColLabelValue(1, "Dias Úteis")
                    detalhado_grid.SetColLabelValue(2, "Horas Esperadas")
                    detalhado_grid.SetColLabelValue(3, "Horas Trabalhadas")
                    detalhado_grid.SetColLabelValue(4, "Saldo Mensal")
                    detalhado_grid.SetColLabelValue(5, "Saldo Acumulado")
                    
                    row = 0
                    saldo_acum = 0
                    for mes in meses:
                        dados_mes = primeiro_colaborador['horas_por_mes'][mes]
                        
                        detalhado_grid.SetCellValue(row, 0, datetime.strptime(mes, '%Y-%m').strftime('%m/%Y'))
                        detalhado_grid.SetCellValue(row, 1, str(dados_mes['dias_uteis']))
                        detalhado_grid.SetCellValue(row, 2, f"{dados_mes['esperadas']:.2f}")
                        detalhado_grid.SetCellValue(row, 3, f"{dados_mes['trabalhadas']:.2f}")
                        detalhado_grid.SetCellValue(row, 4, f"{dados_mes['saldo']:.2f}")
                        
                        saldo_acum += dados_mes['saldo']
                        detalhado_grid.SetCellValue(row, 5, f"{saldo_acum:.2f}")
                        
                        # Colorir saldo
                        if dados_mes['saldo'] > 0:
                            detalhado_grid.SetCellTextColour(row, 4, wx.Colour(0, 128, 0))
                        elif dados_mes['saldo'] < 0:
                            detalhado_grid.SetCellTextColour(row, 4, wx.Colour(255, 0, 0))
                        
                        if saldo_acum > 0:
                            detalhado_grid.SetCellTextColour(row, 5, wx.Colour(0, 128, 0))
                        elif saldo_acum < 0:
                            detalhado_grid.SetCellTextColour(row, 5, wx.Colour(255, 0, 0))
                        
                        row += 1
                    
                    detalhado_grid.AutoSizeColumns()
                    detalhado_sizer.Add(detalhado_grid, 1, wx.ALL | wx.EXPAND, 10)
                    
                    detalhado_panel.SetSizer(detalhado_sizer)
                    notebook.AddPage(detalhado_panel, "Detalhado")
                
                # Aba Gráficos (se solicitado)
                if incluir_grafico:
                    grafico_panel = wx.Panel(notebook)
                    grafico_sizer = wx.BoxSizer(wx.VERTICAL)
                    
                    # Criar figura matplotlib
                    fig = Figure(figsize=(12, 8))
                    
                    # Gráfico 1: Saldo por colaborador
                    ax1 = fig.add_subplot(2, 2, 1)
                    nomes = [dados['nome'][:15] for dados in banco_horas_data.values()]
                    saldos = [dados['saldo_total'] for dados in banco_horas_data.values()]
                    cores = ['green' if s >= 0 else 'red' for s in saldos]
                    
                    ax1.bar(range(len(nomes)), saldos, color=cores, alpha=0.7)
                    ax1.set_title('Saldo de Banco de Horas por Colaborador')
                    ax1.set_xlabel('Colaboradores')
                    ax1.set_ylabel('Horas')
                    ax1.set_xticks(range(len(nomes)))
                    ax1.set_xticklabels(nomes, rotation=45, ha='right')
                    ax1.axhline(y=0, color='black', linestyle='-', alpha=0.3)
                    ax1.grid(True, alpha=0.3)
                    
                    # Gráfico 2: Evolução do saldo (primeiro colaborador)
                    if banco_horas_data:
                        ax2 = fig.add_subplot(2, 2, 2)
                        primeiro_colaborador = list(banco_horas_data.values())[0]
                        meses = sorted(primeiro_colaborador['horas_por_mes'].keys())
                        
                        saldo_acum = 0
                        saldos_acum = []
                        meses_labels = []
                        
                        for mes in meses:
                            saldo_acum += primeiro_colaborador['horas_por_mes'][mes]['saldo']
                            saldos_acum.append(saldo_acum)
                            meses_labels.append(datetime.strptime(mes, '%Y-%m').strftime('%m/%y'))
                        
                        ax2.plot(meses_labels, saldos_acum, marker='o', linewidth=2)
                        ax2.set_title(f'Evolução do Saldo - {primeiro_colaborador["nome"]}')
                        ax2.set_xlabel('Mês/Ano')
                        ax2.set_ylabel('Saldo Acumulado (Horas)')
                        ax2.axhline(y=0, color='red', linestyle='--', alpha=0.5)
                        ax2.grid(True, alpha=0.3)
                        ax2.tick_params(axis='x', rotation=45)
                    
                    # Gráfico 3: Distribuição de saldos
                    ax3 = fig.add_subplot(2, 2, 3)
                    creditos = [s for s in saldos if s > 0]
                    debitos = [abs(s) for s in saldos if s < 0]
                    zerados = [s for s in saldos if s == 0]
                    
                    categorias = ['Crédito', 'Débito', 'Zerado']
                    valores = [len(creditos), len(debitos), len(zerados)]
                    cores_pizza = ['green', 'red', 'gray']
                    
                    ax3.pie(valores, labels=categorias, colors=cores_pizza, autopct='%1.1f%%')
                    ax3.set_title('Distribuição de Situações')
                    
                    # Gráfico 4: Horas médias por mês
                    ax4 = fig.add_subplot(2, 2, 4)
                    if banco_horas_data:
                        meses_todos = set()
                        for dados in banco_horas_data.values():
                            meses_todos.update(dados['horas_por_mes'].keys())
                        
                        meses_ordenados = sorted(meses_todos)
                        horas_medias = []
                        
                        for mes in meses_ordenados:
                            total_horas = 0
                            count = 0
                            for dados in banco_horas_data.values():
                                if mes in dados['horas_por_mes']:
                                    total_horas += dados['horas_por_mes'][mes]['trabalhadas']
                                    count += 1
                            
                            if count > 0:
                                horas_medias.append(total_horas / count)
                            else:
                                horas_medias.append(0)
                        
                        meses_labels = [datetime.strptime(mes, '%Y-%m').strftime('%m/%y') for mes in meses_ordenados]
                        
                        ax4.bar(meses_labels, horas_medias, alpha=0.7, color='blue')
                        ax4.set_title('Média de Horas Trabalhadas por Mês')
                        ax4.set_xlabel('Mês/Ano')
                        ax4.set_ylabel('Horas')
                        ax4.tick_params(axis='x', rotation=45)
                        ax4.grid(True, alpha=0.3)
                    
                    plt.tight_layout()
                    
                    # Canvas para wxPython
                    canvas = FigureCanvas(grafico_panel, -1, fig)
                    grafico_sizer.Add(canvas, 1, wx.ALL | wx.EXPAND, 5)
                    
                    grafico_panel.SetSizer(grafico_sizer)
                    notebook.AddPage(grafico_panel, "Gráficos")
                
                # Botões de ação
                btn_panel = wx.Panel(relatorio_frame)
                btn_sizer = wx.BoxSizer(wx.HORIZONTAL)
                
                def on_exportar_txt(event):
                    with wx.FileDialog(relatorio_frame, "Salvar relatório",
                                     wildcard="Arquivos de texto (*.txt)|*.txt",
                                     style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT) as fileDialog:
                        
                        if fileDialog.ShowModal() == wx.ID_CANCEL:
                            return
                        
                        pathname = fileDialog.GetPath()
                        try:
                            with open(pathname, 'w', encoding='utf-8') as file:
                                file.write("RELATÓRIO DE BANCO DE HORAS\n")
                                file.write("=" * 50 + "\n\n")
                                file.write(f"Período: {data_inicial.strftime('%m/%Y')} a {data_final.strftime('%m/%Y')}\n")
                                file.write(f"Jornada diária: {jornada_diaria} horas\n\n")
                                
                                file.write("RESUMO POR COLABORADOR\n")
                                file.write("-" * 30 + "\n")
                                
                                for matricula, dados in banco_horas_data.items():
                                    file.write(f"Matrícula: {matricula}\n")
                                    file.write(f"Nome: {dados['nome']}\n")
                                    file.write(f"Saldo Total: {dados['saldo_total']:.2f} horas\n")
                                    
                                    if dados['saldo_total'] > 0:
                                        file.write("Status: CRÉDITO\n")
                                    elif dados['saldo_total'] < 0:
                                        file.write("Status: DÉBITO\n")
                                    else:
                                        file.write("Status: ZERADO\n")
                                    
                                    if incluir_detalhado:
                                        file.write("\nDetalhamento Mensal:\n")
                                        for mes in sorted(dados['horas_por_mes'].keys()):
                                            dados_mes = dados['horas_por_mes'][mes]
                                            mes_nome = datetime.strptime(mes, '%Y-%m').strftime('%m/%Y')
                                            file.write(f"  {mes_nome}: {dados_mes['trabalhadas']:.2f}h trabalhadas, ")
                                            file.write(f"{dados_mes['esperadas']:.2f}h esperadas, ")
                                            file.write(f"saldo: {dados_mes['saldo']:.2f}h\n")
                                    
                                    file.write("\n" + "-" * 30 + "\n")
                                
                                file.write(f"\nTOTAIS GERAIS\n")
                                file.write(f"Total em Crédito: {total_credito:.2f} horas\n")
                                file.write(f"Total em Débito: {total_debito:.2f} horas\n")
                                
                            wx.MessageBox("Relatório exportado com sucesso!", "Sucesso", wx.OK | wx.ICON_INFORMATION)
                        except Exception as e:
                            wx.MessageBox(f"Erro ao exportar: {str(e)}", "Erro", wx.OK | wx.ICON_ERROR)
                
                btn_exportar = wx.Button(btn_panel, label="Exportar TXT")
                btn_exportar.Bind(wx.EVT_BUTTON, on_exportar_txt)
                btn_sizer.Add(btn_exportar, 0, wx.ALL, 5)
                
                btn_fechar = wx.Button(btn_panel, wx.ID_CLOSE, "Fechar")
                btn_fechar.Bind(wx.EVT_BUTTON, lambda evt: relatorio_frame.Close())
                btn_sizer.Add(btn_fechar, 0, wx.ALL, 5)
                
                btn_panel.SetSizer(btn_sizer)
                
                # Layout principal
                main_sizer = wx.BoxSizer(wx.VERTICAL)
                main_sizer.Add(notebook, 1, wx.ALL | wx.EXPAND, 5)
                main_sizer.Add(btn_panel, 0, wx.ALL | wx.CENTER, 5)
                
                relatorio_frame.SetSizer(main_sizer)
                relatorio_frame.Show()
                
            dialog.Destroy()
            
        except Exception as e:
            wx.MessageBox(f"Erro ao gerar relatório: {str(e)}", "Erro", wx.OK | wx.ICON_ERROR)
        
    # Métodos de gráficos
    def on_grafico_colaboradores_setor(self, event):
        """Gráfico de colaboradores por setor"""
        try:
            colaboradores = self.carregar_colaboradores()
            setores = {}
            for c in colaboradores:
                setor = c.get('setor', 'Não informado')
                setores[setor] = setores.get(setor, 0) + 1
                
            self.figure.clear()
            ax = self.figure.add_subplot(111)
            ax.pie(setores.values(), labels=setores.keys(), autopct='%1.1f%%')
            ax.set_title('Colaboradores por Setor')
            self.canvas.draw()
        except Exception as e:
            wx.MessageBox(f"Erro ao gerar gráfico: {e}", "Erro", wx.OK | wx.ICON_ERROR)
            
    def on_grafico_alunos_turma(self, event):
        """Gráfico de alunos por turma"""
        try:
            alunos = self.carregar_alunos()
            turmas = {}
            for a in alunos:
                turma = a.get('turma', 'Não informado')
                turmas[turma] = turmas.get(turma, 0) + 1
                
            self.figure.clear()
            ax = self.figure.add_subplot(111)
            ax.bar(turmas.keys(), turmas.values())
            ax.set_title('Alunos por Turma')
            ax.set_xlabel('Turma')
            ax.set_ylabel('Quantidade de Alunos')
            plt.setp(ax.get_xticklabels(), rotation=45)
            self.canvas.draw()
        except Exception as e:
            wx.MessageBox(f"Erro ao gerar gráfico: {e}", "Erro", wx.OK | wx.ICON_ERROR)
            
    def on_grafico_financeiro(self, event):
        """Gráfico de evolução financeira"""
        wx.MessageBox("Funcionalidade em desenvolvimento", "Informação", wx.OK | wx.ICON_INFORMATION)
        
    def on_grafico_frequencia(self, event):
        """Gráfico de frequência mensal"""
        wx.MessageBox("Funcionalidade em desenvolvimento", "Informação", wx.OK | wx.ICON_INFORMATION)
        
    # Métodos de exportação
    def on_export_excel_colaboradores(self, event):
        """Exportar dados de colaboradores para Excel"""
        try:
            colaboradores = self.carregar_colaboradores()
            if not colaboradores:
                wx.MessageBox("Nenhum dado para exportar", "Aviso", wx.OK | wx.ICON_WARNING)
                return
                
            # Criar DataFrame
            df = pd.DataFrame(colaboradores)
            
            # Salvar arquivo
            with wx.FileDialog(self, "Salvar arquivo Excel",
                             wildcard="Arquivos Excel (*.xlsx)|*.xlsx",
                             style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT) as fileDialog:
                
                if fileDialog.ShowModal() == wx.ID_CANCEL:
                    return
                    
                pathname = fileDialog.GetPath()
                df.to_excel(pathname, index=False)
                wx.MessageBox(f"Arquivo salvo em: {pathname}", "Sucesso", wx.OK | wx.ICON_INFORMATION)
                
        except Exception as e:
            wx.MessageBox(f"Erro ao exportar: {e}", "Erro", wx.OK | wx.ICON_ERROR)
            
    def on_export_pdf_colaboradores(self, event):
        """Exportar dados de colaboradores para PDF"""
        wx.MessageBox("Funcionalidade em desenvolvimento", "Informação", wx.OK | wx.ICON_INFORMATION)
        
    def on_print_colaboradores(self, event):
        """Imprimir relatório de colaboradores"""
        wx.MessageBox("Funcionalidade em desenvolvimento", "Informação", wx.OK | wx.ICON_INFORMATION)
        
    def on_export_excel_alunos(self, event):
        """Exportar dados de alunos para Excel"""
        try:
            alunos = self.carregar_alunos()
            if not alunos:
                wx.MessageBox("Nenhum dado para exportar", "Aviso", wx.OK | wx.ICON_WARNING)
                return
                
            # Criar DataFrame
            df = pd.DataFrame(alunos)
            
            # Salvar arquivo
            with wx.FileDialog(self, "Salvar arquivo Excel",
                             wildcard="Arquivos Excel (*.xlsx)|*.xlsx",
                             style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT) as fileDialog:
                
                if fileDialog.ShowModal() == wx.ID_CANCEL:
                    return
                    
                pathname = fileDialog.GetPath()
                df.to_excel(pathname, index=False)
                wx.MessageBox(f"Arquivo salvo em: {pathname}", "Sucesso", wx.OK | wx.ICON_INFORMATION)
                
        except Exception as e:
            wx.MessageBox(f"Erro ao exportar: {e}", "Erro", wx.OK | wx.ICON_ERROR)
            
    def on_export_pdf_alunos(self, event):
        """Exportar dados de alunos para PDF"""
        wx.MessageBox("Funcionalidade em desenvolvimento", "Informação", wx.OK | wx.ICON_INFORMATION)
        
    # Métodos auxiliares
    def carregar_colaboradores(self):
        """Carregar dados de colaboradores"""
        try:
            arquivo_colaboradores = os.path.join('data', 'colaboradores.json')
            if os.path.exists(arquivo_colaboradores):
                with open(arquivo_colaboradores, 'r', encoding='utf-8') as f:
                    return json.load(f)
            return []
        except Exception as e:
            print(f"Erro ao carregar colaboradores: {e}")
            return []
    
    def aplicar_filtros_colaboradores(self, colaboradores):
        """Aplicar filtros selecionados aos colaboradores"""
        colaboradores_filtrados = colaboradores.copy()
        
        # Filtro por setor
        setor_selecionado = self.setor_choice.GetStringSelection()
        if setor_selecionado != "Todos":
            colaboradores_filtrados = [c for c in colaboradores_filtrados if c.get('setor', '') == setor_selecionado]
        
        # Filtro por cargo
        cargo_selecionado = self.cargo_choice.GetStringSelection()
        if cargo_selecionado != "Todos":
            colaboradores_filtrados = [c for c in colaboradores_filtrados if c.get('cargo', '') == cargo_selecionado]
        
        # Filtro por status
        status_selecionado = self.status_choice.GetStringSelection()
        if status_selecionado == "Ativo":
            colaboradores_filtrados = [c for c in colaboradores_filtrados if c.get('ativo', True) == True]
        elif status_selecionado == "Inativo":
            colaboradores_filtrados = [c for c in colaboradores_filtrados if c.get('ativo', True) == False]
        
        return colaboradores_filtrados
            
    def carregar_alunos(self):
        """Carregar dados de alunos"""
        try:
            arquivo_alunos = os.path.join('data', 'alunos.json')
            if os.path.exists(arquivo_alunos):
                with open(arquivo_alunos, 'r', encoding='utf-8') as f:
                    return json.load(f)
            return []
        except Exception as e:
            print(f"Erro ao carregar alunos: {e}")
            return []
            
    def carregar_turmas_disponiveis(self):
        """Carregar lista de turmas disponíveis do arquivo turmas.json"""
        try:
            arquivo_turmas = os.path.join('data', 'turmas.json')
            if os.path.exists(arquivo_turmas):
                with open(arquivo_turmas, 'r', encoding='utf-8') as f:
                    turmas_data = json.load(f)
                    return [turma.get('nome', turma.get('id_turma', '')) for turma in turmas_data]
            return []
        except Exception as e:
            print(f"Erro ao carregar turmas: {e}")
            return []
    
    def buscar_turmas_aluno(self, matricula):
        """Buscar todas as turmas do aluno através da verificação cruzada com turmas.json"""
        try:
            arquivo_turmas = os.path.join('data', 'turmas.json')
            turmas_aluno = []
            
            if os.path.exists(arquivo_turmas):
                with open(arquivo_turmas, 'r', encoding='utf-8') as f:
                    turmas_data = json.load(f)
                    
                # Procurar em todas as turmas onde o aluno está matriculado
                for turma in turmas_data:
                    alunos_turma = turma.get('alunos', [])
                    if matricula in alunos_turma:
                        nome_turma = turma.get('nome', turma.get('id_turma', ''))
                        turmas_aluno.append(nome_turma)
                        
            return turmas_aluno if turmas_aluno else ["Sem Turma"]
        except Exception as e:
            print(f"Erro ao buscar turmas do aluno: {e}")
            return ["Erro"]
    
    def buscar_turma_aluno(self, matricula):
        """Buscar turma do aluno (mantido para compatibilidade) - retorna primeira turma"""
        turmas = self.buscar_turmas_aluno(matricula)
        return turmas[0] if turmas else "Sem Turma"
            
    def aplicar_filtros_alunos(self, alunos):
        """Aplicar filtros selecionados aos alunos"""
        alunos_filtrados = alunos.copy()
        
        # Filtro por turma (considerando múltiplas turmas)
        turma_selecionada = self.turma_choice.GetStringSelection()
        if turma_selecionada != "Todas":
            alunos_filtrados = [a for a in alunos_filtrados 
                              if turma_selecionada in self.buscar_turmas_aluno(a.get('codigo', ''))]
        
        # Filtro por status (usando campo correto)
        status_selecionado = self.status_aluno_choice.GetStringSelection()
        if status_selecionado != "Todos":
            alunos_filtrados = [a for a in alunos_filtrados 
                              if a.get('status', 'Inativo') == status_selecionado]
        
        return alunos_filtrados
            
    def popular_grid_colaboradores(self, colaboradores):
        """Popular grid com dados de colaboradores"""
        # Limpar grid
        if self.grid_colaboradores.GetNumberRows() > 0:
            self.grid_colaboradores.DeleteRows(0, self.grid_colaboradores.GetNumberRows())
            
        # Adicionar linhas
        for colaborador in colaboradores:
            self.grid_colaboradores.AppendRows(1)
            row = self.grid_colaboradores.GetNumberRows() - 1
            
            self.grid_colaboradores.SetCellValue(row, 0, str(colaborador.get('codigo', '')))
            self.grid_colaboradores.SetCellValue(row, 1, colaborador.get('nome', ''))
            self.grid_colaboradores.SetCellValue(row, 2, colaborador.get('cpf', ''))
            self.grid_colaboradores.SetCellValue(row, 3, colaborador.get('cargo', ''))
            self.grid_colaboradores.SetCellValue(row, 4, colaborador.get('setor', ''))
            self.grid_colaboradores.SetCellValue(row, 5, colaborador.get('salario', ''))
            self.grid_colaboradores.SetCellValue(row, 6, colaborador.get('data_admissao', ''))
            self.grid_colaboradores.SetCellValue(row, 7, colaborador.get('tempo_empresa', ''))
            self.grid_colaboradores.SetCellValue(row, 8, "Ativo" if colaborador.get('ativo', True) else "Inativo")
            self.grid_colaboradores.SetCellValue(row, 9, colaborador.get('valor_total_beneficios', 'R$ 0,00'))
            
        self.grid_colaboradores.AutoSizeColumns()
        
    def popular_grid_alunos(self, alunos):
        """Popular grid com dados de alunos"""
        # Limpar grid
        if self.grid_alunos.GetNumberRows() > 0:
            self.grid_alunos.DeleteRows(0, self.grid_alunos.GetNumberRows())
            
        # Adicionar linhas
        for aluno in alunos:
            self.grid_alunos.AppendRows(1)
            row = self.grid_alunos.GetNumberRows() - 1
            
            # Buscar todas as turmas através da verificação cruzada
            turmas_aluno = self.buscar_turmas_aluno(aluno.get('codigo', ''))
            turmas_texto = ", ".join(turmas_aluno)  # Juntar múltiplas turmas com vírgula
            
            self.grid_alunos.SetCellValue(row, 0, str(aluno.get('codigo', '')))
            self.grid_alunos.SetCellValue(row, 1, aluno.get('nome', ''))
            self.grid_alunos.SetCellValue(row, 2, aluno.get('cpf', ''))
            self.grid_alunos.SetCellValue(row, 3, turmas_texto)  # Múltiplas turmas separadas por vírgula
            self.grid_alunos.SetCellValue(row, 4, aluno.get('nascimento', ''))  # Campo correto
            self.grid_alunos.SetCellValue(row, 5, aluno.get('status', 'Inativo'))  # Campo status correto
            
        self.grid_alunos.AutoSizeColumns()
