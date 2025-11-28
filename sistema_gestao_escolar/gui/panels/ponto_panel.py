import wx
import wx.grid
from datetime import datetime, date, timedelta
import json
import os
from models.ponto_eletronico import PontoEletronico, RegistroPonto

class PontoPanel(wx.Panel):
    def __init__(self, parent, usuario_logado=None):
        super().__init__(parent)
        self.usuario_logado = usuario_logado
        self.ponto_eletronico = PontoEletronico()
        self.colaboradores = self.carregar_colaboradores()
        self.init_ui()
        self.atualizar_status()
        
        # Timer para atualizar o relógio
        self.timer = wx.Timer(self)
        self.Bind(wx.EVT_TIMER, self.atualizar_relogio)
        self.timer.Start(1000)  # Atualiza a cada segundo
    
    def carregar_colaboradores(self):
        """Carrega lista de colaboradores"""
        try:
            with open('data/colaboradores.json', 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception:
            return []
    
    def init_ui(self):
        main_sizer = wx.BoxSizer(wx.VERTICAL)
        
        # Título
        title = wx.StaticText(self, label="Ponto Eletrônico")
        title_font = wx.Font(16, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_BOLD)
        title.SetFont(title_font)
        main_sizer.Add(title, 0, wx.ALL | wx.CENTER, 10)
        
        # Relógio digital
        self.relogio_label = wx.StaticText(self, label="")
        relogio_font = wx.Font(24, wx.FONTFAMILY_TELETYPE, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_BOLD)
        self.relogio_label.SetFont(relogio_font)
        self.relogio_label.SetForegroundColour(wx.Colour(0, 100, 0))
        main_sizer.Add(self.relogio_label, 0, wx.ALL | wx.CENTER, 10)
        
        # Data atual
        self.data_label = wx.StaticText(self, label="")
        data_font = wx.Font(12, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_NORMAL)
        self.data_label.SetFont(data_font)
        main_sizer.Add(self.data_label, 0, wx.ALL | wx.CENTER, 5)
        
        # Seleção de colaborador (se admin)
        if self.usuario_logado and self.usuario_logado.get('tipo') == 'admin':
            colaborador_sizer = wx.BoxSizer(wx.HORIZONTAL)
            colaborador_sizer.Add(wx.StaticText(self, label="Colaborador:"), 0, wx.ALL | wx.CENTER, 5)
            
            nomes = [f"{col['codigo']} - {col['nome']}" for col in self.colaboradores if col.get('ativo', True)]
            self.choice_colaborador = wx.Choice(self, choices=nomes)
            
            # Selecionar colaborador logado se não for admin
            if self.usuario_logado:
                for i, col in enumerate(self.colaboradores):
                    if col['codigo'] == self.usuario_logado.get('codigo'):
                        self.choice_colaborador.SetSelection(i)
                        break
            
            colaborador_sizer.Add(self.choice_colaborador, 1, wx.ALL | wx.EXPAND, 5)
            main_sizer.Add(colaborador_sizer, 0, wx.ALL | wx.EXPAND, 10)
        else:
            # Para usuários normais, usar o colaborador logado
            self.colaborador_atual = self.usuario_logado
        
        # Status atual do ponto
        status_box = wx.StaticBoxSizer(wx.VERTICAL, self, "Status do Ponto Hoje")
        
        self.status_entrada = wx.StaticText(self, label="Entrada: --:--")
        self.status_saida_intervalo = wx.StaticText(self, label="Saída Intervalo: --:--")
        self.status_retorno_intervalo = wx.StaticText(self, label="Retorno Intervalo: --:--")
        self.status_saida = wx.StaticText(self, label="Saída: --:--")
        
        status_box.Add(self.status_entrada, 0, wx.ALL, 5)
        status_box.Add(self.status_saida_intervalo, 0, wx.ALL, 5)
        status_box.Add(self.status_retorno_intervalo, 0, wx.ALL, 5)
        status_box.Add(self.status_saida, 0, wx.ALL, 5)
        
        main_sizer.Add(status_box, 0, wx.ALL | wx.EXPAND, 10)
        
        # Botões de registro
        botoes_sizer = wx.BoxSizer(wx.HORIZONTAL)
        
        self.btn_entrada = wx.Button(self, label="Registrar Entrada")
        self.btn_entrada.Bind(wx.EVT_BUTTON, lambda evt: self.registrar_ponto('entrada'))
        botoes_sizer.Add(self.btn_entrada, 1, wx.ALL, 5)
        
        self.btn_saida_intervalo = wx.Button(self, label="Saída Intervalo")
        self.btn_saida_intervalo.Bind(wx.EVT_BUTTON, lambda evt: self.registrar_ponto('saida_intervalo'))
        botoes_sizer.Add(self.btn_saida_intervalo, 1, wx.ALL, 5)
        
        self.btn_retorno_intervalo = wx.Button(self, label="Retorno Intervalo")
        self.btn_retorno_intervalo.Bind(wx.EVT_BUTTON, lambda evt: self.registrar_ponto('retorno_intervalo'))
        botoes_sizer.Add(self.btn_retorno_intervalo, 1, wx.ALL, 5)
        
        self.btn_saida = wx.Button(self, label="Registrar Saída")
        self.btn_saida.Bind(wx.EVT_BUTTON, lambda evt: self.registrar_ponto('saida'))
        botoes_sizer.Add(self.btn_saida, 1, wx.ALL, 5)
        
        main_sizer.Add(botoes_sizer, 0, wx.ALL | wx.EXPAND, 10)
        
        # Histórico do mês
        historico_box = wx.StaticBoxSizer(wx.VERTICAL, self, "Histórico do Mês")
        
        # Grid para mostrar registros
        self.grid_historico = wx.grid.Grid(self)
        self.grid_historico.CreateGrid(0, 7)
        
        # Tornar o grid somente leitura
        self.grid_historico.EnableEditing(False)
        
        colunas = ['Data', 'Entrada', 'Saída Intervalo', 'Retorno Intervalo', 'Saída', 'Horas Trabalhadas', 'Horas Extras']
        for i, coluna in enumerate(colunas):
            self.grid_historico.SetColLabelValue(i, coluna)
        
        self.grid_historico.SetColSize(0, 100)
        for i in range(1, 7):
            self.grid_historico.SetColSize(i, 120)
        
        historico_box.Add(self.grid_historico, 1, wx.ALL | wx.EXPAND, 5)
        
        # Resumo do mês
        resumo_sizer = wx.BoxSizer(wx.HORIZONTAL)
        
        self.label_total_horas = wx.StaticText(self, label="Total Horas: 0:00")
        self.label_total_extras = wx.StaticText(self, label="Horas Extras: 0:00")
        self.label_dias_trabalhados = wx.StaticText(self, label="Dias Trabalhados: 0")
        
        resumo_sizer.Add(self.label_total_horas, 1, wx.ALL, 5)
        resumo_sizer.Add(self.label_total_extras, 1, wx.ALL, 5)
        resumo_sizer.Add(self.label_dias_trabalhados, 1, wx.ALL, 5)
        
        historico_box.Add(resumo_sizer, 0, wx.ALL | wx.EXPAND, 5)
        
        main_sizer.Add(historico_box, 1, wx.ALL | wx.EXPAND, 10)
        
        self.SetSizer(main_sizer)
        
        # Bind eventos
        if hasattr(self, 'choice_colaborador'):
            self.choice_colaborador.Bind(wx.EVT_CHOICE, self.on_colaborador_changed)
    
    def atualizar_relogio(self, event):
        """Atualiza o relógio digital"""
        agora = datetime.now()
        self.relogio_label.SetLabel(agora.strftime('%H:%M:%S'))
        self.data_label.SetLabel(agora.strftime('%A, %d de %B de %Y'))
    
    def obter_colaborador_selecionado(self):
        """Obtém o colaborador atualmente selecionado"""
        if hasattr(self, 'choice_colaborador'):
            sel = self.choice_colaborador.GetSelection()
            if sel >= 0:
                return self.colaboradores[sel]
        elif hasattr(self, 'colaborador_atual'):
            return self.colaborador_atual
        return None
    
    def registrar_ponto(self, tipo_registro):
        """Registra um ponto no sistema"""
        colaborador = self.obter_colaborador_selecionado()
        if not colaborador:
            wx.MessageBox("Selecione um colaborador", "Aviso", wx.OK | wx.ICON_WARNING)
            return
        
        try:
            # Confirmar registro
            tipos_texto = {
                'entrada': 'Entrada',
                'saida_intervalo': 'Saída para Intervalo',
                'retorno_intervalo': 'Retorno do Intervalo',
                'saida': 'Saída'
            }
            
            horario_atual = datetime.now().strftime('%H:%M')
            mensagem = f"Confirmar {tipos_texto[tipo_registro]} às {horario_atual}?"
            
            dlg = wx.MessageDialog(self, mensagem, "Confirmar Registro", wx.YES_NO | wx.ICON_QUESTION)
            if dlg.ShowModal() != wx.ID_YES:
                dlg.Destroy()
                return
            dlg.Destroy()
            
            # Registrar ponto
            sucesso = self.ponto_eletronico.registrar_ponto(colaborador['codigo'], tipo_registro)
            
            if sucesso:
                wx.MessageBox(f"{tipos_texto[tipo_registro]} registrada com sucesso às {horario_atual}!", 
                            "Sucesso", wx.OK | wx.ICON_INFORMATION)
                self.atualizar_status()
                self.atualizar_historico()
            else:
                wx.MessageBox("Erro ao registrar ponto. Tente novamente.", 
                            "Erro", wx.OK | wx.ICON_ERROR)
                
        except Exception as e:
            wx.MessageBox(f"Erro ao registrar ponto: {str(e)}", "Erro", wx.OK | wx.ICON_ERROR)
    
    def atualizar_status(self):
        """Atualiza o status atual do ponto"""
        colaborador = self.obter_colaborador_selecionado()
        if not colaborador:
            return
        
        hoje = date.today()
        registro = self.ponto_eletronico.obter_registro_dia(colaborador['codigo'], hoje)
        
        if registro:
            self.status_entrada.SetLabel(f"Entrada: {registro.entrada.strftime('%H:%M') if registro.entrada else '--:--'}")
            self.status_saida_intervalo.SetLabel(f"Saída Intervalo: {registro.saida_intervalo.strftime('%H:%M') if registro.saida_intervalo else '--:--'}")
            self.status_retorno_intervalo.SetLabel(f"Retorno Intervalo: {registro.retorno_intervalo.strftime('%H:%M') if registro.retorno_intervalo else '--:--'}")
            self.status_saida.SetLabel(f"Saída: {registro.saida.strftime('%H:%M') if registro.saida else '--:--'}")
        else:
            self.status_entrada.SetLabel("Entrada: --:--")
            self.status_saida_intervalo.SetLabel("Saída Intervalo: --:--")
            self.status_retorno_intervalo.SetLabel("Retorno Intervalo: --:--")
            self.status_saida.SetLabel("Saída: --:--")
        
        # Atualizar estado dos botões
        proximo = self.ponto_eletronico.proximo_registro_esperado(colaborador['codigo'])
        
        self.btn_entrada.Enable(proximo == 'entrada')
        self.btn_saida_intervalo.Enable(proximo == 'saida_intervalo')
        self.btn_retorno_intervalo.Enable(proximo == 'retorno_intervalo')
        self.btn_saida.Enable(proximo == 'saida')
    
    def atualizar_historico(self):
        """Atualiza o histórico do mês"""
        colaborador = self.obter_colaborador_selecionado()
        if not colaborador:
            return
        
        hoje = date.today()
        dados_mes = self.ponto_eletronico.calcular_horas_mes(colaborador['codigo'], hoje.year, hoje.month)
        
        # Limpar grid
        if self.grid_historico.GetNumberRows() > 0:
            self.grid_historico.DeleteRows(0, self.grid_historico.GetNumberRows())
        
        # Adicionar registros
        for registro in dados_mes['registros']:
            self.grid_historico.AppendRows(1)
            row = self.grid_historico.GetNumberRows() - 1
            
            self.grid_historico.SetCellValue(row, 0, registro.data.strftime('%d/%m/%Y'))
            self.grid_historico.SetCellValue(row, 1, registro.entrada.strftime('%H:%M') if registro.entrada else '')
            self.grid_historico.SetCellValue(row, 2, registro.saida_intervalo.strftime('%H:%M') if registro.saida_intervalo else '')
            self.grid_historico.SetCellValue(row, 3, registro.retorno_intervalo.strftime('%H:%M') if registro.retorno_intervalo else '')
            self.grid_historico.SetCellValue(row, 4, registro.saida.strftime('%H:%M') if registro.saida else '')
            
            if registro.esta_completo():
                horas = registro.calcular_horas_trabalhadas()
                extras = registro.calcular_horas_extras()
                self.grid_historico.SetCellValue(row, 5, f"{int(horas)}:{int((horas % 1) * 60):02d}")
                self.grid_historico.SetCellValue(row, 6, f"{int(extras)}:{int((extras % 1) * 60):02d}")
            else:
                self.grid_historico.SetCellValue(row, 5, "--:--")
                self.grid_historico.SetCellValue(row, 6, "--:--")
        
        # Atualizar resumo
        total_horas = dados_mes['total_horas']
        total_extras = dados_mes['total_extras']
        dias_trabalhados = dados_mes['dias_trabalhados']
        
        self.label_total_horas.SetLabel(f"Total Horas: {int(total_horas)}:{int((total_horas % 1) * 60):02d}")
        self.label_total_extras.SetLabel(f"Horas Extras: {int(total_extras)}:{int((total_extras % 1) * 60):02d}")
        self.label_dias_trabalhados.SetLabel(f"Dias Trabalhados: {dias_trabalhados}")
        
        self.grid_historico.AutoSizeColumns()
    
    def on_colaborador_changed(self, event):
        """Evento quando colaborador é alterado"""
        self.atualizar_status()
        self.atualizar_historico()