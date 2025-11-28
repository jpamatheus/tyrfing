import wx
import wx.grid
import wx.lib.masked as masked
import json
import os
from datetime import datetime
import urllib.request
import urllib.error
from models.colaborador import Colaborador

class ConfiguracaoPanel(wx.Panel):
    def on_aplicar_regras_anuais(self, event):
        """Aplica os valores do preenchimento automático na linha selecionada e atualiza campos relacionados."""
        try:
            grid = getattr(self, 'regras_anuais_grid', None)
            if not grid:
                wx.MessageBox('A tabela de Regras Anuais não está disponível.', 'Erro', wx.OK | wx.ICON_ERROR)
                return

            ano = self.txt_auto_ano.GetValue().strip() if hasattr(self, 'txt_auto_ano') else ''
            sm = self.txt_auto_sm.GetValue().strip() if hasattr(self, 'txt_auto_sm') else ''
            salario_familia = self.txt_auto_salario_familia.GetValue().strip() if hasattr(self, 'txt_auto_salario_familia') else ''
            limite_salario_familia = self.txt_auto_limite_salario_familia.GetValue().strip() if hasattr(self, 'txt_auto_limite_salario_familia') else ''
            vale_transporte = self.txt_auto_vale_transporte.GetValue().strip() if hasattr(self, 'txt_auto_vale_transporte') else ''
            vale_alimentacao = self.txt_auto_vale_alimentacao.GetValue().strip() if hasattr(self, 'txt_auto_vale_alimentacao') else ''
            fgts_pct = self.txt_auto_fgts.GetValue().strip() if hasattr(self, 'txt_auto_fgts') else ''
            inss_faixas = self.coletar_inss_faixas_from_controls()
            irrf_faixas = self.coletar_irrf_faixas_from_controls()

            if not any([ano, sm, salario_familia, limite_salario_familia, vale_transporte, vale_alimentacao]):
                wx.MessageBox("Preencha pelo menos um dos campos para aplicar.", "Campos vazios", wx.OK | wx.ICON_WARNING)
                return

            selected_rows = grid.GetSelectedRows()
            if selected_rows:
                row = selected_rows[0]
            else:
                if grid.GetNumberRows() == 0:
                    grid.AppendRows(1)
                row = 0

            if ano:
                grid.SetCellValue(row, 0, ano)
            if sm:
                grid.SetCellValue(row, 1, sm)
            if salario_familia:
                grid.SetCellValue(row, 2, salario_familia)
            if limite_salario_familia:
                grid.SetCellValue(row, 3, limite_salario_familia)
            if vale_transporte:
                grid.SetCellValue(row, 4, vale_transporte)
            if vale_alimentacao:
                grid.SetCellValue(row, 5, vale_alimentacao)

            # Extras: FGTS (%) e faixas INSS/IRRF
            fgts_pct = self.txt_auto_fgts.GetValue().strip() if hasattr(self, 'txt_auto_fgts') else ''
            extras = {}

            if fgts_pct:
                if not self.validar_percentual(fgts_pct, 0, 20):
                    wx.MessageBox("FGTS (%) inválido. Informe um percentual entre 0 e 20.", "Erro", wx.OK | wx.ICON_ERROR)
                    return
                extras['fgts_aliquota'] = fgts_pct

            inss_faixas = self.coletar_inss_faixas_from_controls()
            if inss_faixas:
                if not self.validar_inss_faixas_minmax(inss_faixas):
                    wx.MessageBox("Faixas de INSS inválidas (verifique mínimos, máximos e ordem crescente).", "Erro", wx.OK | wx.ICON_ERROR)
                    return
                extras['inss_faixas'] = inss_faixas

            irrf_faixas = self.coletar_irrf_faixas_from_controls()
            if irrf_faixas:
                if not self.validar_irrf_faixas_minmax(irrf_faixas):
                    wx.MessageBox("Faixas de IRRF inválidas (verifique mínimos, máximos, redutores e ordem).", "Erro", wx.OK | wx.ICON_ERROR)
                    return
                extras['irrf_faixas'] = irrf_faixas

            if ano and extras:
                self.regras_anuais_extras[ano] = extras
                # NOVO: também grava nos campos da linha selecionada
                try:
                    grid.SetCellValue(row, 6, extras.get('fgts_aliquota', ''))
                    if 'inss_faixas' in extras:
                        grid.SetCellValue(row, 7, json.dumps(extras['inss_faixas'], ensure_ascii=False))
                    if 'irrf_faixas' in extras:
                        grid.SetCellValue(row, 8, json.dumps(extras['irrf_faixas'], ensure_ascii=False))
                except Exception:
                    pass

            # Propaga para outros campos (Salário Mínimo e Benefícios Básicos)
            if sm and hasattr(self, 'txt_salario_minimo'):
                valor_limpo = ''.join(c for c in sm if c.isdigit() or c in '.,').replace(',', '.')
                try:
                    if valor_limpo:
                        sm_formatado = f"{float(valor_limpo):.2f}".replace('.', ',')
                        self.txt_salario_minimo.SetValue(sm_formatado)
                    else:
                        self.txt_salario_minimo.SetValue(sm)
                except Exception:
                    self.txt_salario_minimo.SetValue(sm)
                if hasattr(self, 'contratos'):
                    self.atualizar_valores_contratos()

            if salario_familia and hasattr(self, 'txt_salario_familia'):
                self.txt_salario_familia.SetValue(salario_familia)
            if vale_transporte and hasattr(self, 'txt_vale_transporte'):
                self.txt_vale_transporte.SetValue(vale_transporte)
            if vale_alimentacao and hasattr(self, 'txt_vale_alimentacao'):
                self.txt_vale_alimentacao.SetValue(vale_alimentacao)

            wx.MessageBox("Regras aplicadas com sucesso.", "Sucesso", wx.OK | wx.ICON_INFORMATION)

        except Exception as e:
            wx.MessageBox(f"Erro ao aplicar regras: {str(e)}", "Erro", wx.OK | wx.ICON_ERROR)

    def __init__(self, parent):
        super().__init__(parent)
        self.contratos = {}
        self.txt_carga_horaria_manha = {}
        self.txt_carga_horaria_tarde = {}
        # Mapa de extras das regras anuais (por ano)
        self.regras_anuais_extras = {}
        self.init_ui()
        self.carregar_lideres()
        self.carregar_configuracoes()

    def init_ui(self):
        # Layout principal
        main_sizer = wx.BoxSizer(wx.VERTICAL)
        
        # Título
        title = wx.StaticText(self, label="Configurações do Sistema")
        title_font = title.GetFont()
        title_font.PointSize += 4
        title_font = title_font.Bold()
        title.SetFont(title_font)
        main_sizer.Add(title, 0, wx.ALL|wx.CENTER, 10)
        
        # Notebook para abas
        self.notebook = wx.Notebook(self)
        
        # Aba 1: Informações Gerais
        self.aba_geral = wx.Panel(self.notebook)
        self.create_aba_geral()
        self.notebook.AddPage(self.aba_geral, "Informações Gerais")
        
        # Aba 2: Carga Horária e Contratos
        self.aba_trabalho = wx.Panel(self.notebook)
        self.create_aba_trabalho()
        self.notebook.AddPage(self.aba_trabalho, "Carga Horária e Contratos")
        
        # Aba 3: Configurações RH
        self.aba_rh = wx.Panel(self.notebook)
        self.create_aba_rh()
        self.notebook.AddPage(self.aba_rh, "Configurações RH")
        
        main_sizer.Add(self.notebook, 1, wx.EXPAND|wx.ALL, 10)
        
        # Botões
        btn_sizer = wx.BoxSizer(wx.HORIZONTAL)
        
        self.btn_salvar = wx.Button(self, label="Salvar")
        self.btn_cancelar = wx.Button(self, label="Cancelar")
        self.btn_restaurar = wx.Button(self, label="Restaurar Padrão")
        self.btn_abrir_pasta = wx.Button(self, label="Abrir Pasta")
        
        btn_sizer.Add(self.btn_salvar, 0, wx.ALL, 5)
        btn_sizer.Add(self.btn_cancelar, 0, wx.ALL, 5)
        btn_sizer.Add(self.btn_restaurar, 0, wx.ALL, 5)
        btn_sizer.Add(self.btn_abrir_pasta, 0, wx.ALL, 5)
        
        main_sizer.Add(btn_sizer, 0, wx.CENTER|wx.ALL, 10)
        
        self.SetSizer(main_sizer)
        
        # Bind events
        self.btn_salvar.Bind(wx.EVT_BUTTON, self.on_salvar)
        self.btn_cancelar.Bind(wx.EVT_BUTTON, self.on_cancelar)
        self.btn_restaurar.Bind(wx.EVT_BUTTON, self.on_restaurar_padrao)
        self.btn_abrir_pasta.Bind(wx.EVT_BUTTON, self.on_abrir_pasta_instituicao)

    def carregar_lideres(self):
        """Carrega a lista de colaboradores para o campo de líder"""
        try:
            colaboradores = Colaborador.carregar_todos()
            lideres = []
            
            for colaborador in colaboradores:
                # Verificar se o colaborador tem cargo 'Líder'
                if colaborador.get('cargo', '').lower() == 'líder':
                    nome = colaborador.get('nome', 'Sem nome')
                    lideres.append(nome)
            
            # Atualizar o choice de líderes se existir
            if hasattr(self, 'choice_lider'):
                self.choice_lider.Clear()
                if lideres:
                    self.choice_lider.AppendItems(lideres)
                else:
                    # Se não houver colaboradores com cargo 'Líder', adicionar uma opção informativa
                    self.choice_lider.Append("Nenhum colaborador com cargo 'Líder' encontrado")
                    
        except Exception as e:
            print(f"Erro ao carregar líderes: {e}")

    def create_aba_geral(self):
        """Cria a aba de informações gerais"""
        sizer = wx.BoxSizer(wx.VERTICAL)
        
        # Informações da Instituição
        inst_box = wx.StaticBox(self.aba_geral, label="Informações da Instituição")
        inst_sizer = wx.StaticBoxSizer(inst_box, wx.VERTICAL)
        
        # Grid para organizar os campos
        grid_sizer = wx.FlexGridSizer(6, 2, 10, 10)
        grid_sizer.AddGrowableCol(1)
        
        # Nome da Instituição
        grid_sizer.Add(wx.StaticText(self.aba_geral, label="Nome da Instituição:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.txt_nome_instituicao = wx.TextCtrl(self.aba_geral, size=(300, -1))
        grid_sizer.Add(self.txt_nome_instituicao, 1, wx.EXPAND)
        
        # CNPJ
        grid_sizer.Add(wx.StaticText(self.aba_geral, label="CNPJ:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.txt_cnpj = masked.TextCtrl(self.aba_geral, mask="##.###.###/####-##", size=(200, -1))
        grid_sizer.Add(self.txt_cnpj, 0, wx.EXPAND)
        
        # Telefone
        grid_sizer.Add(wx.StaticText(self.aba_geral, label="Telefone:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.txt_telefone = masked.TextCtrl(self.aba_geral, mask="(##) # ####-####", size=(200, -1))
        grid_sizer.Add(self.txt_telefone, 0, wx.EXPAND)
        
        # Email
        grid_sizer.Add(wx.StaticText(self.aba_geral, label="Email:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.txt_email = wx.TextCtrl(self.aba_geral, size=(300, -1))
        grid_sizer.Add(self.txt_email, 1, wx.EXPAND)
        
        # Líder/Diretor
        grid_sizer.Add(wx.StaticText(self.aba_geral, label="Líder/Diretor:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.choice_lider = wx.Choice(self.aba_geral, size=(300, -1))
        grid_sizer.Add(self.choice_lider, 1, wx.EXPAND)
        
        inst_sizer.Add(grid_sizer, 0, wx.ALL|wx.EXPAND, 10)
        
        # Endereço
        end_box = wx.StaticBox(self.aba_geral, label="Endereço")
        end_sizer = wx.StaticBoxSizer(end_box, wx.VERTICAL)
        
        # Grid para endereço
        end_grid_sizer = wx.FlexGridSizer(4, 4, 10, 10)
        end_grid_sizer.AddGrowableCol(1)
        end_grid_sizer.AddGrowableCol(3)
        
        # CEP
        end_grid_sizer.Add(wx.StaticText(self.aba_geral, label="CEP:"), 0, wx.ALIGN_CENTER_VERTICAL)
        cep_sizer = wx.BoxSizer(wx.HORIZONTAL)
        self.txt_cep = masked.TextCtrl(self.aba_geral, mask="#####-###", size=(100, -1))
        self.btn_buscar_cep = wx.Button(self.aba_geral, label="Buscar", size=(60, -1))
        cep_sizer.Add(self.txt_cep, 0, wx.RIGHT, 5)
        cep_sizer.Add(self.btn_buscar_cep, 0)
        end_grid_sizer.Add(cep_sizer, 0)
        
        # Cidade
        end_grid_sizer.Add(wx.StaticText(self.aba_geral, label="Cidade:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.txt_cidade = wx.TextCtrl(self.aba_geral, size=(200, -1))
        end_grid_sizer.Add(self.txt_cidade, 1, wx.EXPAND)
        
        # Logradouro
        end_grid_sizer.Add(wx.StaticText(self.aba_geral, label="Logradouro:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.txt_logradouro = wx.TextCtrl(self.aba_geral, size=(300, -1))
        end_grid_sizer.Add(self.txt_logradouro, 1, wx.EXPAND)
        
        # Número
        end_grid_sizer.Add(wx.StaticText(self.aba_geral, label="Número:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.txt_numero = wx.TextCtrl(self.aba_geral, size=(100, -1))
        end_grid_sizer.Add(self.txt_numero, 0)
            
            # Adiciona o grid ao sizer da seção de endereço
        end_sizer.Add(end_grid_sizer, 0, wx.ALL | wx.EXPAND, 10)
        
        # Linha de Endereço Formatado + Botão
        linha_endereco_fmt = wx.BoxSizer(wx.HORIZONTAL)
        linha_endereco_fmt.Add(wx.StaticText(self.aba_geral, label="Endereço Formatado:"), 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 5)
        self.txt_endereco_formatado = wx.TextCtrl(self.aba_geral, size=(500, -1), style=wx.TE_READONLY)
        btn_gerar_endereco = wx.Button(self.aba_geral, label="Gerar Endereço")
        linha_endereco_fmt.Add(self.txt_endereco_formatado, 1, wx.ALL | wx.EXPAND, 5)
        linha_endereco_fmt.Add(btn_gerar_endereco, 0, wx.ALL, 5)
        end_sizer.Add(linha_endereco_fmt, 0, wx.ALL | wx.EXPAND, 5)
        
        # Bind do botão
        btn_gerar_endereco.Bind(wx.EVT_BUTTON, self.on_gerar_endereco_formatado)
        
        # Complemento
        end_grid_sizer.Add(wx.StaticText(self.aba_geral, label="Complemento:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.txt_complemento = wx.TextCtrl(self.aba_geral, size=(150, -1))
        end_grid_sizer.Add(self.txt_complemento, 0)
        
        # Bairro
        end_grid_sizer.Add(wx.StaticText(self.aba_geral, label="Bairro:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.txt_bairro = wx.TextCtrl(self.aba_geral, size=(200, -1))
        end_grid_sizer.Add(self.txt_bairro, 1, wx.EXPAND)
        
        # UF
        end_grid_sizer.Add(wx.StaticText(self.aba_geral, label="UF:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.txt_uf = wx.TextCtrl(self.aba_geral, size=(50, -1))
        end_grid_sizer.Add(self.txt_uf, 0)
        
        end_sizer.Add(end_grid_sizer, 0, wx.ALL|wx.EXPAND, 10)
        
        # Adicionar ao sizer principal
        sizer.Add(inst_sizer, 0, wx.ALL|wx.EXPAND, 10)
        sizer.Add(end_sizer, 0, wx.ALL|wx.EXPAND, 10)
        
        self.aba_geral.SetSizer(sizer)
        
        # Bind events
        self.btn_buscar_cep.Bind(wx.EVT_BUTTON, self.on_buscar_cep)
        self.txt_cep.Bind(wx.EVT_KILL_FOCUS, self.on_cep_kill_focus)

    def create_aba_trabalho(self):
        """Cria a aba de carga horária e contratos"""
        # ScrolledWindow principal para toda a aba
        scroll_window = wx.ScrolledWindow(self.aba_trabalho)
        scroll_window.SetScrollRate(5, 5)
        main_sizer = wx.BoxSizer(wx.VERTICAL)
        
        # Carga Horária Semanal
        ch_box = wx.StaticBox(scroll_window, label="Carga Horária Semanal")
        ch_sizer = wx.StaticBoxSizer(ch_box, wx.VERTICAL)
        
        # Grid para os dias da semana com dois blocos
        dias_sizer = wx.FlexGridSizer(8, 3, 5, 10)  # 8 linhas (1 cabeçalho + 7 dias), 3 colunas
        dias_sizer.AddGrowableCol(1)
        dias_sizer.AddGrowableCol(2)
        
        # Cabeçalho
        dias_sizer.Add(wx.StaticText(scroll_window, label="Dia da Semana"), 0, wx.ALIGN_CENTER_VERTICAL)
        dias_sizer.Add(wx.StaticText(scroll_window, label="Manhã"), 0, wx.ALIGN_CENTER)
        dias_sizer.Add(wx.StaticText(scroll_window, label="Tarde"), 0, wx.ALIGN_CENTER)
        
        dias_semana = ['Segunda-feira', 'Terça-feira', 'Quarta-feira', 'Quinta-feira', 'Sexta-feira', 'Sábado', 'Domingo']
        
        for dia in dias_semana:
            dias_sizer.Add(wx.StaticText(scroll_window, label=f"{dia}:"), 0, wx.ALIGN_CENTER_VERTICAL)
            
            # Campo para manhã
            txt_carga_manha = wx.TextCtrl(scroll_window, size=(100, -1), value="00:00")
            txt_carga_manha.Bind(wx.EVT_KILL_FOCUS, lambda event, d=dia, p='manha': self.on_carga_horaria_kill_focus(event, d, p))
            self.txt_carga_horaria_manha[dia] = txt_carga_manha
            dias_sizer.Add(txt_carga_manha, 0)
            
            # Campo para tarde
            txt_carga_tarde = wx.TextCtrl(scroll_window, size=(100, -1), value="00:00")
            txt_carga_tarde.Bind(wx.EVT_KILL_FOCUS, lambda event, d=dia, p='tarde': self.on_carga_horaria_kill_focus(event, d, p))
            self.txt_carga_horaria_tarde[dia] = txt_carga_tarde
            dias_sizer.Add(txt_carga_tarde, 0)
        
        ch_sizer.Add(dias_sizer, 0, wx.ALL, 10)
        main_sizer.Add(ch_sizer, 0, wx.EXPAND|wx.ALL, 10)
        
        # Salário Mínimo
        salario_box = wx.StaticBoxSizer(wx.HORIZONTAL, scroll_window, "Salário Mínimo")
        salario_sizer = wx.BoxSizer(wx.HORIZONTAL)
        salario_sizer.Add(wx.StaticText(scroll_window, label="Valor (R$):"), 0, wx.ALIGN_CENTER_VERTICAL|wx.RIGHT, 10)
        self.txt_salario_minimo = wx.TextCtrl(scroll_window, size=(120, -1), value="1412,00")
        self.txt_salario_minimo.Bind(wx.EVT_TEXT, self.on_salario_minimo_changed)
        self.txt_salario_minimo.Bind(wx.EVT_KILL_FOCUS, self.on_salario_minimo_kill_focus)
        salario_sizer.Add(self.txt_salario_minimo, 0)
        salario_box.Add(salario_sizer, 1, wx.EXPAND|wx.ALL, 10)
        main_sizer.Add(salario_box, 0, wx.EXPAND|wx.ALL, 10)
        
        # Seção: Contratos por Cor
        contratos_box = wx.StaticBoxSizer(wx.VERTICAL, scroll_window, "Contratos por Cor")
        
        # Cores dos contratos
        cores = ['Azul', 'Verde', 'Amarelo', 'Vermelho', 'Violeta', 'Cinza', 'Preto', 'Branco']
        self.contratos = {}
        
        for cor in cores:
            # Container para cada contrato
            contrato_box = wx.StaticBoxSizer(wx.VERTICAL, scroll_window, f"Contrato {cor}")
            contrato_grid = wx.FlexGridSizer(3, 6, 5, 10)
            
            # Linha 1: Percentual e Valor
            contrato_grid.Add(wx.StaticText(scroll_window, label="Percentual:"), 0, wx.ALIGN_CENTER_VERTICAL)
            percentual_ctrl = wx.TextCtrl(scroll_window, size=(80, -1), value="100")
            percentual_ctrl.Bind(wx.EVT_TEXT, lambda evt, c=cor.lower(): self.on_percentual_contrato_changed(evt, c))
            contrato_grid.Add(percentual_ctrl, 0)
            
            contrato_grid.Add(wx.StaticText(scroll_window, label="Valor (R$):"), 0, wx.ALIGN_CENTER_VERTICAL)
            valor_ctrl = wx.TextCtrl(scroll_window, size=(100, -1), value="R$ 1.412,00", style=wx.TE_READONLY)
            contrato_grid.Add(valor_ctrl, 0)
            
            contrato_grid.Add(wx.StaticText(scroll_window, label=""), 0)  # Espaço
            contrato_grid.Add(wx.StaticText(scroll_window, label=""), 0)  # Espaço
            
            # Linha 2: Matérias e Aulas
            contrato_grid.Add(wx.StaticText(scroll_window, label="Matéria 1:"), 0, wx.ALIGN_CENTER_VERTICAL)
            materia1_ctrl = wx.TextCtrl(scroll_window, size=(120, -1))
            contrato_grid.Add(materia1_ctrl, 0)
            
            contrato_grid.Add(wx.StaticText(scroll_window, label="Aulas 1:"), 0, wx.ALIGN_CENTER_VERTICAL)
            aulas1_ctrl = wx.SpinCtrl(scroll_window, size=(60, -1), min=0, max=100, initial=0)
            contrato_grid.Add(aulas1_ctrl, 0)
            
            contrato_grid.Add(wx.StaticText(scroll_window, label="Matéria 2:"), 0, wx.ALIGN_CENTER_VERTICAL)
            materia2_ctrl = wx.TextCtrl(scroll_window, size=(120, -1))
            contrato_grid.Add(materia2_ctrl, 0)
            
            # Linha 3: Mais matérias e aulas
            contrato_grid.Add(wx.StaticText(scroll_window, label="Aulas 2:"), 0, wx.ALIGN_CENTER_VERTICAL)
            aulas2_ctrl = wx.SpinCtrl(scroll_window, size=(60, -1), min=0, max=100, initial=0)
            contrato_grid.Add(aulas2_ctrl, 0)
            
            contrato_grid.Add(wx.StaticText(scroll_window, label="Matéria 3:"), 0, wx.ALIGN_CENTER_VERTICAL)
            materia3_ctrl = wx.TextCtrl(scroll_window, size=(120, -1))
            contrato_grid.Add(materia3_ctrl, 0)
            
            contrato_grid.Add(wx.StaticText(scroll_window, label="Aulas 3:"), 0, wx.ALIGN_CENTER_VERTICAL)
            aulas3_ctrl = wx.SpinCtrl(scroll_window, size=(60, -1), min=0, max=100, initial=0)
            contrato_grid.Add(aulas3_ctrl, 0)
            
            contrato_box.Add(contrato_grid, 1, wx.EXPAND|wx.ALL, 5)
            contratos_box.Add(contrato_box, 0, wx.EXPAND|wx.ALL, 5)
            
            # Armazenar referências dos controles
            self.contratos[cor.lower()] = {
                'percentual': percentual_ctrl,
                'valor': valor_ctrl,
                'materia1': materia1_ctrl,
                'aulas1': aulas1_ctrl,
                'materia2': materia2_ctrl,
                'aulas2': aulas2_ctrl,
                'materia3': materia3_ctrl,
                'aulas3': aulas3_ctrl
            }
        
        main_sizer.Add(contratos_box, 1, wx.EXPAND|wx.ALL, 10)
        
        # Configurar o ScrolledWindow
        scroll_window.SetSizer(main_sizer)
        scroll_window.FitInside()
        
        # Sizer para a aba principal
        aba_sizer = wx.BoxSizer(wx.VERTICAL)
        aba_sizer.Add(scroll_window, 1, wx.EXPAND)
        self.aba_trabalho.SetSizer(aba_sizer)

    def create_aba_rh(self):
        """Cria a aba de configurações de RH"""
        sizer = wx.BoxSizer(wx.VERTICAL)
        
        # Scroll panel para comportar todos os controles
        scroll = wx.ScrolledWindow(self.aba_rh)
        scroll.SetScrollRate(5, 5)
        scroll_sizer = wx.BoxSizer(wx.VERTICAL)

        # Benefícios Básicos
        beneficios_box = wx.StaticBox(scroll, label="Benefícios Básicos")
        beneficios_sizer = wx.StaticBoxSizer(beneficios_box, wx.VERTICAL)
        
        beneficios_grid = wx.FlexGridSizer(3, 2, 10, 10)
        beneficios_grid.AddGrowableCol(1)
        
        beneficios_grid.Add(wx.StaticText(scroll, label="Salário Família (R$):"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.txt_salario_familia = wx.TextCtrl(scroll, size=(150, -1), value="56.47")
        beneficios_grid.Add(self.txt_salario_familia, 0)
        
        beneficios_grid.Add(wx.StaticText(scroll, label="Vale Transporte (R$):"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.txt_vale_transporte = wx.TextCtrl(scroll, size=(150, -1), value="4.50")
        beneficios_grid.Add(self.txt_vale_transporte, 0)
        
        beneficios_grid.Add(wx.StaticText(scroll, label="Vale Alimentação (R$):"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.txt_vale_alimentacao = wx.TextCtrl(scroll, size=(150, -1), value="25.00")
        beneficios_grid.Add(self.txt_vale_alimentacao, 0)
        
        beneficios_sizer.Add(beneficios_grid, 0, wx.ALL|wx.EXPAND, 10)
        scroll_sizer.Add(beneficios_sizer, 0, wx.ALL|wx.EXPAND, 10)

        # Adicional de Insalubridade (simplificado)
        insalubridade_box = wx.StaticBox(scroll, label="Adicional de Insalubridade")
        insalubridade_sizer = wx.StaticBoxSizer(insalubridade_box, wx.VERTICAL)

        insal_grid = wx.FlexGridSizer(3, 2, 8, 10)
        insal_grid.AddGrowableCol(1)

        insal_grid.Add(wx.StaticText(scroll, label="Leve (%):"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.txt_insal_leve = wx.TextCtrl(scroll, size=(100, -1), value="10.00")
        insal_grid.Add(self.txt_insal_leve, 0)

        insal_grid.Add(wx.StaticText(scroll, label="Médio (%):"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.txt_insal_medio = wx.TextCtrl(scroll, size=(100, -1), value="20.00")
        insal_grid.Add(self.txt_insal_medio, 0)

        insal_grid.Add(wx.StaticText(scroll, label="Grave (%):"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.txt_insal_grave = wx.TextCtrl(scroll, size=(100, -1), value="40.00")
        insal_grid.Add(self.txt_insal_grave, 0)

        insalubridade_sizer.Add(insal_grid, 0, wx.ALL|wx.EXPAND, 10)
        scroll_sizer.Add(insalubridade_sizer, 0, wx.ALL|wx.EXPAND, 10)

        # Adicional de Periculosidade (simplificado)
        periculosidade_box = wx.StaticBox(scroll, label="Adicional de Periculosidade")
        periculosidade_sizer = wx.StaticBoxSizer(periculosidade_box, wx.VERTICAL)

        peri_grid = wx.FlexGridSizer(3, 2, 8, 10)
        peri_grid.AddGrowableCol(1)

        peri_grid.Add(wx.StaticText(scroll, label="Leve (%):"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.txt_peric_leve = wx.TextCtrl(scroll, size=(100, -1), value="10.00")
        peri_grid.Add(self.txt_peric_leve, 0)

        peri_grid.Add(wx.StaticText(scroll, label="Médio (%):"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.txt_peric_medio = wx.TextCtrl(scroll, size=(100, -1), value="20.00")
        peri_grid.Add(self.txt_peric_medio, 0)

        peri_grid.Add(wx.StaticText(scroll, label="Grave (%):"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.txt_peric_grave = wx.TextCtrl(scroll, size=(100, -1), value="30.00")
        peri_grid.Add(self.txt_peric_grave, 0)

        periculosidade_sizer.Add(peri_grid, 0, wx.ALL|wx.EXPAND, 10)
        scroll_sizer.Add(periculosidade_sizer, 0, wx.ALL|wx.EXPAND, 10)

        # Adicional Noturno (simplificado)
        noturno_box = wx.StaticBox(scroll, label="Adicional Noturno")
        noturno_sizer = wx.StaticBoxSizer(noturno_box, wx.VERTICAL)

        not_grid = wx.FlexGridSizer(1, 2, 8, 10)
        not_grid.AddGrowableCol(1)

        not_grid.Add(wx.StaticText(scroll, label="Percentual (%):"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.txt_noturno_percentual = wx.TextCtrl(scroll, size=(100, -1), value="20.00")
        not_grid.Add(self.txt_noturno_percentual, 0)

        noturno_sizer.Add(not_grid, 0, wx.ALL|wx.EXPAND, 10)
        scroll_sizer.Add(noturno_sizer, 0, wx.ALL|wx.EXPAND, 10)

        # Configurações de Férias (simplificado)
        ferias_box = wx.StaticBox(scroll, label="Configurações de Férias")
        ferias_sizer = wx.StaticBoxSizer(ferias_box, wx.VERTICAL)

        fer_grid = wx.FlexGridSizer(1, 2, 8, 10)
        fer_grid.AddGrowableCol(1)

        fer_grid.Add(wx.StaticText(scroll, label="Adicional de Férias (%):"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.txt_ferias_percentual = wx.TextCtrl(scroll, size=(100, -1), value="33.33")
        fer_grid.Add(self.txt_ferias_percentual, 0)

        ferias_sizer.Add(fer_grid, 0, wx.ALL|wx.EXPAND, 10)
        scroll_sizer.Add(ferias_sizer, 0, wx.ALL|wx.EXPAND, 10)

        # Salário por Cargo (Percentuais)
        salario_cargo_box = wx.StaticBox(scroll, label="Salário por Cargo (Percentuais)")
        salario_cargo_sizer = wx.StaticBoxSizer(salario_cargo_box, wx.VERTICAL)

        grid_pct = wx.FlexGridSizer(4, 2, 8, 10)
        grid_pct.AddGrowableCol(1)

        grid_pct.Add(wx.StaticText(scroll, label="Líder (% do SM):"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.txt_pct_lider = wx.TextCtrl(scroll, size=(120, -1), value="350.00")
        grid_pct.Add(self.txt_pct_lider, 0)

        grid_pct.Add(wx.StaticText(scroll, label="Diretor (% do SM):"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.txt_pct_diretor = wx.TextCtrl(scroll, size=(120, -1), value="300.00")
        grid_pct.Add(self.txt_pct_diretor, 0)

        grid_pct.Add(wx.StaticText(scroll, label="Assistente de Diretoria (% do SM):"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.txt_pct_assistente = wx.TextCtrl(scroll, size=(120, -1), value="150.00")
        grid_pct.Add(self.txt_pct_assistente, 0)

        grid_pct.Add(wx.StaticText(scroll, label="Colaborador (% do SM):"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.txt_pct_colaborador = wx.TextCtrl(scroll, size=(120, -1), value="100.00")
        grid_pct.Add(self.txt_pct_colaborador, 0)

        salario_cargo_sizer.Add(grid_pct, 0, wx.ALL | wx.EXPAND, 10)
        scroll_sizer.Add(salario_cargo_sizer, 0, wx.ALL | wx.EXPAND, 10)

        # Preenchimento Automático (Regras Anuais) — AGORA ACIMA
        auto_box = wx.StaticBox(scroll, label="Preenchimento Automático (Regras Anuais)")
        auto_sizer = wx.StaticBoxSizer(auto_box, wx.VERTICAL)

        auto_grid = wx.FlexGridSizer(8, 2, 8, 10)
        auto_grid.AddGrowableCol(1)

        auto_grid.Add(wx.StaticText(scroll, label="Ano:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.txt_auto_ano = wx.TextCtrl(scroll, size=(120, -1))
        auto_grid.Add(self.txt_auto_ano, 0)

        auto_grid.Add(wx.StaticText(scroll, label="Salário Mínimo:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.txt_auto_sm = wx.TextCtrl(scroll, size=(120, -1))
        auto_grid.Add(self.txt_auto_sm, 0)

        auto_grid.Add(wx.StaticText(scroll, label="Salário Família (R$):"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.txt_auto_salario_familia = wx.TextCtrl(scroll, size=(120, -1))
        auto_grid.Add(self.txt_auto_salario_familia, 0)

        auto_grid.Add(wx.StaticText(scroll, label="Limite Salário Família (R$):"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.txt_auto_limite_salario_familia = wx.TextCtrl(scroll, size=(120, -1))
        auto_grid.Add(self.txt_auto_limite_salario_familia, 0)

        auto_grid.Add(wx.StaticText(scroll, label="Vale Transporte (R$):"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.txt_auto_vale_transporte = wx.TextCtrl(scroll, size=(120, -1))
        auto_grid.Add(self.txt_auto_vale_transporte, 0)

        auto_grid.Add(wx.StaticText(scroll, label="Vale Alimentação (R$):"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.txt_auto_vale_alimentacao = wx.TextCtrl(scroll, size=(120, -1))
        auto_grid.Add(self.txt_auto_vale_alimentacao, 0)

        auto_grid.Add(wx.StaticText(scroll, label="FGTS (%):"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.txt_auto_fgts = wx.TextCtrl(scroll, size=(120, -1), value="8,00")
        auto_grid.Add(self.txt_auto_fgts, 0)

        auto_sizer.Add(auto_grid, 0, wx.ALL | wx.EXPAND, 10)

        # INSS (faixas): 7,5% / 9% / 12% / 14% com Mínimo/Máximo
        inss_box = wx.StaticBox(scroll, label="INSS (Faixas)")
        inss_sizer = wx.StaticBoxSizer(inss_box, wx.VERTICAL)
        inss_grid = wx.FlexGridSizer(4, 3, 6, 8)
        inss_grid.AddGrowableCol(1)
        inss_grid.AddGrowableCol(2)

        inss_grid.Add(wx.StaticText(scroll, label="7,5% -"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.txt_inss_75_min = wx.TextCtrl(scroll, size=(120, -1))
        inss_grid.Add(self.txt_inss_75_min, 0)
        self.txt_inss_75_max = wx.TextCtrl(scroll, size=(120, -1))
        inss_grid.Add(self.txt_inss_75_max, 0)

        inss_grid.Add(wx.StaticText(scroll, label="9% -"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.txt_inss_9_min = wx.TextCtrl(scroll, size=(120, -1))
        inss_grid.Add(self.txt_inss_9_min, 0)
        self.txt_inss_9_max = wx.TextCtrl(scroll, size=(120, -1))
        inss_grid.Add(self.txt_inss_9_max, 0)

        inss_grid.Add(wx.StaticText(scroll, label="12% -"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.txt_inss_12_min = wx.TextCtrl(scroll, size=(120, -1))
        inss_grid.Add(self.txt_inss_12_min, 0)
        self.txt_inss_12_max = wx.TextCtrl(scroll, size=(120, -1))
        inss_grid.Add(self.txt_inss_12_max, 0)

        inss_grid.Add(wx.StaticText(scroll, label="14% -"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.txt_inss_14_min = wx.TextCtrl(scroll, size=(120, -1))
        inss_grid.Add(self.txt_inss_14_min, 0)
        self.txt_inss_14_max = wx.TextCtrl(scroll, size=(120, -1))
        inss_grid.Add(self.txt_inss_14_max, 0)

        inss_sizer.Add(inss_grid, 0, wx.ALL | wx.EXPAND, 8)
        auto_sizer.Add(inss_sizer, 0, wx.ALL | wx.EXPAND, 5)

        # IRRF (faixas): 0% / 7,5% / 15% / 22,5% / 27,5% com Mínimo/Máximo/Redutor
        irrf_box = wx.StaticBox(scroll, label="IRRF (Faixas)")
        irrf_sizer = wx.StaticBoxSizer(irrf_box, wx.VERTICAL)
        irrf_grid = wx.FlexGridSizer(5, 4, 6, 8)
        irrf_grid.AddGrowableCol(1)
        irrf_grid.AddGrowableCol(2)
        irrf_grid.AddGrowableCol(3)

        irrf_grid.Add(wx.StaticText(scroll, label="0% -"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.txt_irrf_0_min = wx.TextCtrl(scroll, size=(100, -1))
        irrf_grid.Add(self.txt_irrf_0_min, 0)
        self.txt_irrf_0_max = wx.TextCtrl(scroll, size=(100, -1))
        irrf_grid.Add(self.txt_irrf_0_max, 0)
        self.txt_irrf_0_redutor = wx.TextCtrl(scroll, size=(100, -1), value="0,00")
        irrf_grid.Add(self.txt_irrf_0_redutor, 0)

        irrf_grid.Add(wx.StaticText(scroll, label="7,5% -"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.txt_irrf_75_min = wx.TextCtrl(scroll, size=(100, -1))
        irrf_grid.Add(self.txt_irrf_75_min, 0)
        self.txt_irrf_75_max = wx.TextCtrl(scroll, size=(100, -1))
        irrf_grid.Add(self.txt_irrf_75_max, 0)
        self.txt_irrf_75_redutor = wx.TextCtrl(scroll, size=(100, -1))
        irrf_grid.Add(self.txt_irrf_75_redutor, 0)

        irrf_grid.Add(wx.StaticText(scroll, label="15% -"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.txt_irrf_15_min = wx.TextCtrl(scroll, size=(100, -1))
        irrf_grid.Add(self.txt_irrf_15_min, 0)
        self.txt_irrf_15_max = wx.TextCtrl(scroll, size=(100, -1))
        irrf_grid.Add(self.txt_irrf_15_max, 0)
        self.txt_irrf_15_redutor = wx.TextCtrl(scroll, size=(100, -1))
        irrf_grid.Add(self.txt_irrf_15_redutor, 0)

        irrf_grid.Add(wx.StaticText(scroll, label="22,5% -"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.txt_irrf_225_min = wx.TextCtrl(scroll, size=(100, -1))
        irrf_grid.Add(self.txt_irrf_225_min, 0)
        self.txt_irrf_225_max = wx.TextCtrl(scroll, size=(100, -1))
        irrf_grid.Add(self.txt_irrf_225_max, 0)
        self.txt_irrf_225_redutor = wx.TextCtrl(scroll, size=(100, -1))
        irrf_grid.Add(self.txt_irrf_225_redutor, 0)

        irrf_grid.Add(wx.StaticText(scroll, label="27,5% -"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.txt_irrf_275_min = wx.TextCtrl(scroll, size=(100, -1))
        irrf_grid.Add(self.txt_irrf_275_min, 0)
        self.txt_irrf_275_max = wx.TextCtrl(scroll, size=(100, -1))
        irrf_grid.Add(self.txt_irrf_275_max, 0)
        self.txt_irrf_275_redutor = wx.TextCtrl(scroll, size=(100, -1))
        irrf_grid.Add(self.txt_irrf_275_redutor, 0)

        irrf_sizer.Add(irrf_grid, 0, wx.ALL | wx.EXPAND, 8)
        auto_sizer.Add(irrf_sizer, 0, wx.ALL | wx.EXPAND, 5)

        self.btn_auto_aplicar = wx.Button(scroll, label="Aplicar na linha selecionada")
        self.btn_auto_aplicar.Bind(wx.EVT_BUTTON, self.on_aplicar_regras_anuais)
        auto_sizer.Add(self.btn_auto_aplicar, 0, wx.ALL | wx.CENTER, 5)

        scroll_sizer.Add(auto_sizer, 0, wx.ALL | wx.EXPAND, 10)

        regras_box = wx.StaticBox(scroll, label="Regras Anuais (por ano)")
        regras_sizer = wx.StaticBoxSizer(regras_box, wx.VERTICAL)

        self.regras_anuais_grid = wx.grid.Grid(scroll)
        self.regras_anuais_grid.CreateGrid(1, 9)
        self.regras_anuais_grid.SetColLabelValue(0, "Ano")
        self.regras_anuais_grid.SetColLabelValue(1, "Salário Mínimo")
        self.regras_anuais_grid.SetColLabelValue(2, "Salário Família (R$)")
        self.regras_anuais_grid.SetColLabelValue(3, "Limite Salário Família (R$)")
        self.regras_anuais_grid.SetColLabelValue(4, "Vale Transporte (R$)")
        self.regras_anuais_grid.SetColLabelValue(5, "Vale Alimentação (R$)")
        # NOVO: extras do JSON
        self.regras_anuais_grid.SetColLabelValue(6, "FGTS (%)")
        self.regras_anuais_grid.SetColLabelValue(7, "INSS Faixas (JSON)")
        self.regras_anuais_grid.SetColLabelValue(8, "IRRF Faixas (JSON)")
        regras_sizer.Add(self.regras_anuais_grid, 1, wx.ALL | wx.EXPAND, 5)

        # BOTÕES: Adicionar/Remover/Salvar
        btn_regras_sizer = wx.BoxSizer(wx.HORIZONTAL)

        self.btn_regras_adicionar = wx.Button(scroll, label="Adicionar Ano")
        self.btn_regras_adicionar.Bind(wx.EVT_BUTTON, self.on_adicionar_regra_anual)
        btn_regras_sizer.Add(self.btn_regras_adicionar, 0, wx.ALL, 5)

        self.btn_regras_remover = wx.Button(scroll, label="Remover Selecionado")
        self.btn_regras_remover.Bind(wx.EVT_BUTTON, self.on_remover_regra_anual)
        btn_regras_sizer.Add(self.btn_regras_remover, 0, wx.ALL, 5)

        self.btn_regras_salvar = wx.Button(scroll, label="Salvar Regras Anuais")
        self.btn_regras_salvar.Bind(wx.EVT_BUTTON, self.on_salvar_regras_anuais)
        btn_regras_sizer.Add(self.btn_regras_salvar, 0, wx.ALL, 5)

        regras_sizer.Add(btn_regras_sizer, 0, wx.ALL | wx.CENTER, 5)

        try:
            from datetime import datetime
            ano_atual = str(datetime.now().year)
            self.regras_anuais_grid.SetCellValue(0, 0, ano_atual)
        except Exception:
            pass

        scroll_sizer.Add(regras_sizer, 0, wx.ALL | wx.EXPAND, 10)

        # Finalização do layout
        scroll.SetSizer(scroll_sizer)
        scroll.FitInside()
        aba_sizer = wx.BoxSizer(wx.VERTICAL)
        aba_sizer.Add(scroll, 1, wx.EXPAND)
        self.aba_rh.SetSizer(aba_sizer)

    # Métodos de validação
    def validar_horario(self, horario):
        """Valida formato de horário HH:MM"""
        if not horario or not horario.strip():
            return True  # Campo vazio é válido
            
        try:
            partes = horario.split(':')
            if len(partes) != 2:
                return False
            horas = int(partes[0])
            minutos = int(partes[1])
            return 0 <= horas <= 23 and 0 <= minutos <= 59
        except (ValueError, AttributeError):
            return False

    # Métodos de eventos dos grids
    def on_noturno_grid_changed(self, event):
        """Valida alterações no grid de adicional noturno"""
        row = event.GetRow()
        col = event.GetCol()
        
        if col == 1 or col == 2:  # Colunas de horário
            valor = self.noturno_grid.GetCellValue(row, col)
            if not self.validar_horario(valor):
                wx.MessageBox("Formato de horário inválido. Use HH:MM", "Valor Inválido", wx.OK | wx.ICON_WARNING)
                self.noturno_grid.SetCellValue(row, col, "22:00" if col == 1 else "05:00")
        elif col == 3:  # Coluna de percentual
            valor = self.noturno_grid.GetCellValue(row, col)
            try:
                percentual = float(valor.replace(',', '.'))
                if percentual < 0 or percentual > 200:
                    wx.MessageBox("O percentual deve estar entre 0% e 200%", "Valor Inválido", wx.OK | wx.ICON_WARNING)
                    self.noturno_grid.SetCellValue(row, col, "20.0")
                else:
                    # Formatar com 2 casas decimais
                    self.noturno_grid.SetCellValue(row, col, f"{percentual:.2f}")
            except ValueError:
                wx.MessageBox("Digite um valor numérico válido", "Valor Inválido", wx.OK | wx.ICON_WARNING)
                self.noturno_grid.SetCellValue(row, col, "20.0")
        
        event.Skip()
    
    def on_adicionar_noturno(self, event):
        """Adiciona uma nova linha ao grid de adicional noturno"""
        if self.noturno_grid.GetNumberRows() < 10:  # Limite de 10 períodos
            self.noturno_grid.AppendRows(1)
            nova_linha = self.noturno_grid.GetNumberRows() - 1
            self.noturno_grid.SetCellValue(nova_linha, 0, f"Período {nova_linha + 1}")
            self.noturno_grid.SetCellValue(nova_linha, 1, "22:00")
            self.noturno_grid.SetCellValue(nova_linha, 2, "05:00")
            self.noturno_grid.SetCellValue(nova_linha, 3, "20.00")
            self.noturno_grid.SetCellEditor(nova_linha, 3, wx.grid.GridCellFloatEditor(precision=2))
        else:
            wx.MessageBox("Máximo de 10 períodos noturnos permitidos", "Limite Atingido", wx.OK | wx.ICON_INFORMATION)
    
    def on_remover_noturno(self, event):
        """Remove a linha selecionada do grid de adicional noturno"""
        linha_selecionada = self.noturno_grid.GetGridCursorRow()
        if linha_selecionada >= 0:
            dlg = wx.MessageDialog(self, "Deseja remover este período noturno?", "Confirmar Remoção", wx.YES_NO | wx.ICON_QUESTION)
            if dlg.ShowModal() == wx.ID_YES:
                self.noturno_grid.DeleteRows(linha_selecionada, 1)
            dlg.Destroy()
        elif self.noturno_grid.GetNumberRows() <= 1:
            wx.MessageBox("Deve haver pelo menos um período noturno", "Não é Possível Remover", wx.OK | wx.ICON_INFORMATION)
    
    def on_limpar_grid_noturno(self, event):
        """Limpa todos os dados do grid de adicional noturno"""
        dlg = wx.MessageDialog(self, "Deseja limpar todos os períodos noturnos?", "Confirmar Limpeza", wx.YES_NO | wx.ICON_QUESTION)
        if dlg.ShowModal() == wx.ID_YES:
            # Limpar todas as células
            for row in range(self.noturno_grid.GetNumberRows()):
                for col in range(self.noturno_grid.GetNumberCols()):
                    self.noturno_grid.SetCellValue(row, col, "")
            
            # Restaurar valores padrão na primeira linha
            if self.noturno_grid.GetNumberRows() > 0:
                self.noturno_grid.SetCellValue(0, 0, "Noturno 1")
                self.noturno_grid.SetCellValue(0, 1, "22:00")
                self.noturno_grid.SetCellValue(0, 2, "05:00")
                self.noturno_grid.SetCellValue(0, 3, "20.00")
        dlg.Destroy()
    
    def on_ferias_grid_changed(self, event):
        """Valida alterações no grid de férias"""
        row = event.GetRow()
        col = event.GetCol()
        
        if col == 1:  # Coluna de dias
            valor = self.ferias_grid.GetCellValue(row, col)
            try:
                dias = int(valor)
                if dias < 0 or dias > 365:
                    wx.MessageBox("Os dias devem estar entre 0 e 365", "Valor Inválido", wx.OK | wx.ICON_WARNING)
                    self.ferias_grid.SetCellValue(row, col, "30")
            except ValueError:
                wx.MessageBox("Digite um número válido de dias", "Valor Inválido", wx.OK | wx.ICON_WARNING)
                self.ferias_grid.SetCellValue(row, col, "30")
        elif col == 2:  # Coluna de adicional
            valor = self.ferias_grid.GetCellValue(row, col)
            try:
                adicional = float(valor.replace(',', '.'))
                if adicional < 0 or adicional > 100:
                    wx.MessageBox("O adicional deve estar entre 0% e 100%", "Valor Inválido", wx.OK | wx.ICON_WARNING)
                    self.ferias_grid.SetCellValue(row, col, "33.33")
                else:
                    # Formatar com 2 casas decimais
                    self.ferias_grid.SetCellValue(row, col, f"{adicional:.2f}")
            except ValueError:
                wx.MessageBox("Digite um valor numérico válido", "Valor Inválido", wx.OK | wx.ICON_WARNING)
                self.ferias_grid.SetCellValue(row, col, "33.33")
        
        event.Skip()
    
    def on_adicionar_ferias(self, event):
        """Adiciona uma nova linha ao grid de férias"""
        if self.ferias_grid.GetNumberRows() < 10:  # Limite de 10 tipos
            self.ferias_grid.AppendRows(1)
            nova_linha = self.ferias_grid.GetNumberRows() - 1
            self.ferias_grid.SetCellValue(nova_linha, 0, f"Tipo {nova_linha + 1}")
            self.ferias_grid.SetCellValue(nova_linha, 1, "30")
            self.ferias_grid.SetCellValue(nova_linha, 2, "33.33")
            self.ferias_grid.SetCellValue(nova_linha, 3, "")
            # Configurar editores
            self.ferias_grid.SetCellEditor(nova_linha, 1, wx.grid.GridCellNumberEditor(0, 365))
            self.ferias_grid.SetCellEditor(nova_linha, 2, wx.grid.GridCellFloatEditor(precision=2))
        else:
            wx.MessageBox("Máximo de 10 tipos de férias permitidos", "Limite Atingido", wx.OK | wx.ICON_INFORMATION)
    
    def on_remover_ferias(self, event):
        """Remove a linha selecionada do grid de férias"""
        linha_selecionada = self.ferias_grid.GetGridCursorRow()
        if linha_selecionada >= 0:
            dlg = wx.MessageDialog(self, "Deseja remover este tipo de férias?", "Confirmar Remoção", wx.YES_NO | wx.ICON_QUESTION)
            if dlg.ShowModal() == wx.ID_YES:
                self.ferias_grid.DeleteRows(linha_selecionada, 1)
            dlg.Destroy()
        elif self.ferias_grid.GetNumberRows() <= 1:
            wx.MessageBox("Deve haver pelo menos um tipo de férias", "Não é Possível Remover", wx.OK | wx.ICON_INFORMATION)
    
    def on_limpar_grid_ferias(self, event):
        """Limpa todos os dados do grid de férias"""
        dlg = wx.MessageDialog(self, "Deseja limpar todos os tipos de férias?", "Confirmar Limpeza", wx.YES_NO | wx.ICON_QUESTION)
        if dlg.ShowModal() == wx.ID_YES:
            # Limpar todas as células
            for row in range(self.ferias_grid.GetNumberRows()):
                for col in range(self.ferias_grid.GetNumberCols()):
                    self.ferias_grid.SetCellValue(row, col, "")
            
            # Restaurar valores padrão na primeira linha
            if self.ferias_grid.GetNumberRows() > 0:
                self.ferias_grid.SetCellValue(0, 0, "Normais")
                self.ferias_grid.SetCellValue(0, 1, "30")
                self.ferias_grid.SetCellValue(0, 2, "33.33")
                self.ferias_grid.SetCellValue(0, 3, "Férias regulares de 30 dias")
        dlg.Destroy()

    # Métodos para coleta e carregamento de dados dos grids
    def obter_dados_noturno_grid(self):
        """Coleta dados do grid de adicional noturno"""
        dados = {}
        for i in range(self.noturno_grid.GetNumberRows()):
            periodo = self.noturno_grid.GetCellValue(i, 0)
            if periodo:  # Só adicionar se tiver nome do período
                dados[periodo] = {
                    'inicio': self.noturno_grid.GetCellValue(i, 1),
                    'fim': self.noturno_grid.GetCellValue(i, 2),
                    'percentual': self.noturno_grid.GetCellValue(i, 3)
                }
        return dados
    
    def carregar_dados_noturno_grid(self, dados_noturno):
        """Carrega dados salvos no grid de adicional noturno"""
        if not dados_noturno:
            return
        
        # Ajustar número de linhas
        linhas_necessarias = len(dados_noturno)
        linhas_atuais = self.noturno_grid.GetNumberRows()
        
        if linhas_necessarias > linhas_atuais:
            self.noturno_grid.AppendRows(linhas_necessarias - linhas_atuais)
        elif linhas_necessarias < linhas_atuais:
            self.noturno_grid.DeleteRows(linhas_necessarias, linhas_atuais - linhas_necessarias)
        
        # Preencher com dados salvos
        for i, (periodo, dados) in enumerate(dados_noturno.items()):
            if i < self.noturno_grid.GetNumberRows():
                self.noturno_grid.SetCellValue(i, 0, periodo)
                self.noturno_grid.SetCellValue(i, 1, dados.get('inicio', '22:00'))
                self.noturno_grid.SetCellValue(i, 2, dados.get('fim', '05:00'))
                self.noturno_grid.SetCellValue(i, 3, str(dados.get('percentual', '20.00')))
                # Configurar editores para a linha
                self.noturno_grid.SetCellEditor(i, 3, wx.grid.GridCellFloatEditor(precision=2))
    
    def obter_dados_ferias_grid(self):
        """Coleta dados do grid de férias"""
        dados = {}
        for i in range(self.ferias_grid.GetNumberRows()):
            tipo = self.ferias_grid.GetCellValue(i, 0)
            if tipo:  # Só adicionar se tiver nome do tipo
                dados[tipo] = {
                    'dias': self.ferias_grid.GetCellValue(i, 1),
                    'adicional': self.ferias_grid.GetCellValue(i, 2),
                    'descricao': self.ferias_grid.GetCellValue(i, 3)
                }
        return dados
    
    def carregar_dados_ferias_grid(self, dados_ferias):
        """Carrega dados salvos no grid de férias"""
        if not dados_ferias:
            return
        
        # Ajustar número de linhas
        linhas_necessarias = len(dados_ferias)
        linhas_atuais = self.ferias_grid.GetNumberRows()
        
        if linhas_necessarias > linhas_atuais:
            self.ferias_grid.AppendRows(linhas_necessarias - linhas_atuais)
        elif linhas_necessarias < linhas_atuais:
            self.ferias_grid.DeleteRows(linhas_necessarias, linhas_atuais - linhas_necessarias)
        
        # Preencher com dados salvos
        for i, (tipo, dados) in enumerate(dados_ferias.items()):
            if i < self.ferias_grid.GetNumberRows():
                self.ferias_grid.SetCellValue(i, 0, tipo)
                self.ferias_grid.SetCellValue(i, 1, str(dados.get('dias', 30)))
                self.ferias_grid.SetCellValue(i, 2, str(dados.get('adicional', '33.33')))
                self.ferias_grid.SetCellValue(i, 3, str(dados.get('descricao', '')))
                # Configurar editores para a linha
                self.ferias_grid.SetCellEditor(i, 1, wx.grid.GridCellNumberEditor(0, 365))
                self.ferias_grid.SetCellEditor(i, 2, wx.grid.GridCellFloatEditor(precision=2))

    # Continuar com os outros métodos necessários...
    def on_carga_horaria_kill_focus(self, event, dia, periodo):
        """Valida o formato da carga horária quando o campo perde o foco"""
        ctrl = event.GetEventObject()
        valor = ctrl.GetValue()
        
        if valor and not self.validar_horario(valor):
            wx.MessageBox(
                f"Formato de horário inválido para {dia} - {periodo}.\nUse o formato HH:MM (ex: 08:00)",
                "Erro de Validação",
                wx.OK | wx.ICON_WARNING
            )
            ctrl.SetFocus()
            return
        
        event.Skip()

    def on_salario_minimo_changed(self, event):
        """Valida o valor do salário mínimo quando alterado e atualiza todos os contratos"""
        ctrl = event.GetEventObject()
        valor = ctrl.GetValue()
        
        # Permitir edição em tempo real sem validação imediata
        if not valor:  # Campo vazio é permitido durante edição
            event.Skip()
            return
            
        # Remover caracteres não numéricos exceto vírgula e ponto
        valor_limpo = ''.join(c for c in valor if c.isdigit() or c in '.,').replace(',', '.')
        
        # Só validar se o usuário parou de digitar (pode usar timer ou validar no kill_focus)
        try:
            if valor_limpo and '.' in valor_limpo or ',' in valor:
                float_valor = float(valor_limpo)
                if float_valor < 0:
                    wx.MessageBox("O salário mínimo deve ser um valor positivo.", "Valor Inválido", wx.OK | wx.ICON_WARNING)
                    ctrl.SetValue("1412,00")
                    return
                
                # Atualizar todos os valores dos contratos apenas se o valor for válido
                if hasattr(self, 'contratos'):
                    self.atualizar_valores_contratos()
        except ValueError:
            # Não mostrar erro durante a digitação, apenas no final
            pass
        
        event.Skip()

    def on_salario_minimo_kill_focus(self, event):
        """Valida e formata o salário mínimo quando o campo perde o foco"""
        ctrl = event.GetEventObject()
        valor = ctrl.GetValue()
        
        if not valor:
            ctrl.SetValue("1412,00")
            return
            
        # Remover caracteres não numéricos exceto vírgula e ponto
        valor_limpo = ''.join(c for c in valor if c.isdigit() or c in '.,').replace(',', '.')
        
        try:
            if valor_limpo:
                float_valor = float(valor_limpo)
                if float_valor < 0:
                    wx.MessageBox("O salário mínimo deve ser um valor positivo.", "Valor Inválido", wx.OK | wx.ICON_WARNING)
                    ctrl.SetValue("1412,00")
                    return
                
                # Formatar com 2 casas decimais no padrão brasileiro
                valor_formatado = f"{float_valor:.2f}".replace('.', ',')
                ctrl.SetValue(valor_formatado)
                
                # Atualizar todos os valores dos contratos
                if hasattr(self, 'contratos'):
                    self.atualizar_valores_contratos()
            else:
                ctrl.SetValue("1412,00")
        except ValueError:
            wx.MessageBox("Digite um valor numérico válido.", "Valor Inválido", wx.OK | wx.ICON_WARNING)
            ctrl.SetValue("1412,00")
        
        event.Skip()

    def on_percentual_contrato_changed(self, event, cor):
        """Calcula automaticamente o valor quando o percentual é alterado"""
        try:
            percentual_text = self.contratos[cor]['percentual'].GetValue()
            salario_text = self.txt_salario_minimo.GetValue().replace(',', '.')
            
            if percentual_text and salario_text:
                # Limpar caracteres não numéricos do percentual
                percentual_limpo = ''.join(c for c in percentual_text if c.isdigit() or c in '.,').replace(',', '.')
                
                if percentual_limpo:
                    percentual = float(percentual_limpo)
                    salario = float(salario_text)
                    valor = (salario * percentual) / 100
                    
                    # Formatar o valor em reais no padrão brasileiro
                    valor_formatado = f"R$ {valor:,.2f}".replace(',', 'X').replace('.', ',').replace('X', '.')
                    self.contratos[cor]['valor'].SetValue(valor_formatado)
        except ValueError:
            pass  # Ignora erros de conversão

    def atualizar_valores_contratos(self):
        """Atualiza todos os valores dos contratos baseado no salário mínimo atual"""
        try:
            salario_text = self.txt_salario_minimo.GetValue().replace(',', '.')
            
            if salario_text:
                salario = float(salario_text)
                
                # Atualizar todos os contratos
                for cor in self.contratos:
                    percentual_text = self.contratos[cor]['percentual'].GetValue()
                    if percentual_text:
                        # Limpar caracteres não numéricos do percentual
                        percentual_limpo = ''.join(c for c in percentual_text if c.isdigit() or c in '.,').replace(',', '.')
                        
                        if percentual_limpo:
                            percentual = float(percentual_limpo)
                            valor = (salario * percentual) / 100
                            
                            # Formatar o valor em reais no padrão brasileiro
                            valor_formatado = f"R$ {valor:,.2f}".replace(',', 'X').replace('.', ',').replace('X', '.')
                            self.contratos[cor]['valor'].SetValue(valor_formatado)
        except ValueError:
            pass  # Ignora erros de conversão

    def on_abrir_pasta(self, event):
        """Abre a pasta do sistema no explorador de arquivos"""
        try:
            import subprocess
            import sys
            
            # Obter o diretório atual do sistema
            pasta_sistema = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
            
            # Abrir no explorador do Windows
            if sys.platform == "win32":
                os.startfile(pasta_sistema)
            elif sys.platform == "darwin":  # macOS
                subprocess.run(["open", pasta_sistema])
            else:  # Linux
                subprocess.run(["xdg-open", pasta_sistema])
                
        except Exception as e:
            wx.MessageBox(f"Erro ao abrir pasta: {str(e)}", "Erro", wx.OK | wx.ICON_ERROR)

    def on_insalubridade_grid_changed(self, event):
        """Valida alterações no grid de insalubridade"""
        row = event.GetRow()
        col = event.GetCol()
        
        if col == 1:  # Coluna de percentual
            valor = self.insalubridade_grid.GetCellValue(row, col)
            try:
                if valor:
                    percentual = float(valor.replace('%', '').replace(',', '.'))
                    if not self.validar_percentual(percentual):
                        wx.MessageBox("Percentual deve estar entre 0% e 100%", "Valor Inválido", wx.OK | wx.ICON_WARNING)
                        self.insalubridade_grid.SetCellValue(row, col, "")
                        return
                    # Formatar com 2 casas decimais
                    self.insalubridade_grid.SetCellValue(row, col, f"{percentual:.2f}%")
            except ValueError:
                wx.MessageBox("Digite um valor numérico válido", "Erro", wx.OK | wx.ICON_WARNING)
                self.insalubridade_grid.SetCellValue(row, col, "")
        
        event.Skip()

    def on_adicionar_insalubridade(self, event):
        """Adiciona nova linha no grid de insalubridade"""
        if self.insalubridade_grid.GetNumberRows() >= 10:
            wx.MessageBox("Máximo de 10 níveis de insalubridade permitidos", "Limite Atingido", wx.OK | wx.ICON_WARNING)
            return
        
        self.insalubridade_grid.AppendRows(1)
        nova_linha = self.insalubridade_grid.GetNumberRows() - 1
        self.insalubridade_grid.SetCellValue(nova_linha, 0, f"Nível {nova_linha + 1}")
        self.insalubridade_grid.SetCellValue(nova_linha, 1, "0.00%")

    def on_remover_insalubridade(self, event):
        """Remove linha selecionada do grid de insalubridade"""
        selected_rows = self.insalubridade_grid.GetSelectedRows()
        if selected_rows:
            for row in sorted(selected_rows, reverse=True):
                self.insalubridade_grid.DeleteRows(row, 1)
        else:
            wx.MessageBox("Selecione uma linha para remover", "Nenhuma Seleção", wx.OK | wx.ICON_WARNING)

    def on_limpar_grid_insalubridade(self, event):
        """Limpa todos os dados do grid de insalubridade"""
        if wx.MessageBox("Deseja limpar todos os dados de insalubridade?", "Confirmar", wx.YES_NO | wx.ICON_QUESTION) == wx.YES:
            if self.insalubridade_grid.GetNumberRows() > 0:
                self.insalubridade_grid.DeleteRows(0, self.insalubridade_grid.GetNumberRows())

    def on_periculosidade_grid_changed(self, event):
        """Valida alterações no grid de periculosidade"""
        row = event.GetRow()
        col = event.GetCol()
        
        if col == 1:  # Coluna de percentual
            valor = self.periculosidade_grid.GetCellValue(row, col)
            try:
                if valor:
                    percentual = float(valor.replace('%', '').replace(',', '.'))
                    if not self.validar_percentual(percentual):
                        wx.MessageBox("Percentual deve estar entre 0% e 100%", "Valor Inválido", wx.OK | wx.ICON_WARNING)
                        self.periculosidade_grid.SetCellValue(row, col, "")
                        return
                    # Formatar com 2 casas decimais
                    self.periculosidade_grid.SetCellValue(row, col, f"{percentual:.2f}%")
            except ValueError:
                wx.MessageBox("Digite um valor numérico válido", "Erro", wx.OK | wx.ICON_WARNING)
                self.periculosidade_grid.SetCellValue(row, col, "")
        
        event.Skip()

    def on_adicionar_periculosidade(self, event):
        """Adiciona nova linha no grid de periculosidade"""
        if self.periculosidade_grid.GetNumberRows() >= 10:
            wx.MessageBox("Máximo de 10 níveis de periculosidade permitidos", "Limite Atingido", wx.OK | wx.ICON_WARNING)
            return
        
        self.periculosidade_grid.AppendRows(1)
        nova_linha = self.periculosidade_grid.GetNumberRows() - 1
        self.periculosidade_grid.SetCellValue(nova_linha, 0, f"Nível {nova_linha + 1}")
        self.periculosidade_grid.SetCellValue(nova_linha, 1, "0.00%")

    def on_remover_periculosidade(self, event):
        """Remove linha selecionada do grid de periculosidade"""
        selected_rows = self.periculosidade_grid.GetSelectedRows()
        if selected_rows:
            for row in sorted(selected_rows, reverse=True):
                self.periculosidade_grid.DeleteRows(row, 1)
        else:
            wx.MessageBox("Selecione uma linha para remover", "Nenhuma Seleção", wx.OK | wx.ICON_WARNING)

    def on_limpar_grid_periculosidade(self, event):
        """Limpa todos os dados do grid de periculosidade"""
        if wx.MessageBox("Deseja limpar todos os dados de periculosidade?", "Confirmar", wx.YES_NO | wx.ICON_QUESTION) == wx.YES:
            if self.periculosidade_grid.GetNumberRows() > 0:
                self.periculosidade_grid.DeleteRows(0, self.periculosidade_grid.GetNumberRows())

    def on_cargo_grid_changed(self, event):
        """Valida alterações no grid de salário por cargo"""
        row = event.GetRow()
        col = event.GetCol()
        
        if col == 1:  # Coluna de percentual
            valor = self.cargo_grid.GetCellValue(row, col)
            try:
                if valor:
                    percentual = float(valor.replace('%', '').replace(',', '.'))
                    if percentual < 0 or percentual > 1000:  # Permitir até 1000% do salário mínimo
                        wx.MessageBox("Percentual deve estar entre 0% e 1000%", "Valor Inválido", wx.OK | wx.ICON_WARNING)
                        self.cargo_grid.SetCellValue(row, col, "")
                        return
                    # Formatar com 2 casas decimais
                    self.cargo_grid.SetCellValue(row, col, f"{percentual:.2f}%")
            except ValueError:
                wx.MessageBox("Digite um valor numérico válido", "Erro", wx.OK | wx.ICON_WARNING)
                self.cargo_grid.SetCellValue(row, col, "")
        
        event.Skip()

    def on_adicionar_cargo(self, event):
        """Adiciona nova linha no grid de salário por cargo"""
        if self.cargo_grid.GetNumberRows() >= 20:
            wx.MessageBox("Máximo de 20 cargos permitidos", "Limite Atingido", wx.OK | wx.ICON_WARNING)
            return
        
        self.cargo_grid.AppendRows(1)
        nova_linha = self.cargo_grid.GetNumberRows() - 1
        self.cargo_grid.SetCellValue(nova_linha, 0, "")
        self.cargo_grid.SetCellValue(nova_linha, 1, "100.00%")

    def on_remover_cargo(self, event):
        """Remove linha selecionada do grid de salário por cargo"""
        selected_rows = self.cargo_grid.GetSelectedRows()
        if selected_rows:
            for row in sorted(selected_rows, reverse=True):
                self.cargo_grid.DeleteRows(row, 1)
        else:
            wx.MessageBox("Selecione uma linha para remover", "Nenhuma Seleção", wx.OK | wx.ICON_WARNING)

    def on_limpar_grid_cargo(self, event):
        """Limpa todos os dados do grid de salário por cargo"""
        if wx.MessageBox("Deseja limpar todos os dados de salário por cargo?", "Confirmar", wx.YES_NO | wx.ICON_QUESTION) == wx.YES:
            if self.cargo_grid.GetNumberRows() > 0:
                self.cargo_grid.DeleteRows(0, self.cargo_grid.GetNumberRows())

    def on_salvar(self, event):
        """Salva as configurações atuais"""
        try:
            # Coleta dados de todas as abas
            dados_gerais = self.coletar_dados_gerais()
            dados_trabalho = self.coletar_dados_trabalho()
            dados_rh = self.coletar_dados_rh()
            
            # Monta o dicionário completo de configurações (estrutura flat para compatibilidade)
            configuracoes = {
                # Dados gerais
                'nome_instituicao': dados_gerais.get('nome_instituicao', ''),
                'cnpj': dados_gerais.get('cnpj', ''),
                'telefone': dados_gerais.get('telefone', ''),
                'email': dados_gerais.get('email', ''),
                'cep': dados_gerais.get('cep', ''),
                'logradouro': dados_gerais.get('logradouro', ''),
                'numero': dados_gerais.get('numero', ''),
                'complemento': dados_gerais.get('complemento', ''),
                'bairro': dados_gerais.get('bairro', ''),
                'cidade': dados_gerais.get('cidade', ''),
                'uf': dados_gerais.get('uf', ''),
                'lider_selecionado': dados_gerais.get('lider_selecionado', ''),
                'endereco': getattr(self, 'txt_endereco_formatado', wx.TextCtrl).GetValue() if hasattr(self, 'txt_endereco_formatado') else '',
                
                # Dados de trabalho
                'salario_minimo': dados_trabalho.get('salario_minimo', ''),
                'carga_horaria_manha': dados_trabalho.get('carga_horaria_manha', {}),
                'carga_horaria_tarde': dados_trabalho.get('carga_horaria_tarde', {}),
                'contratos': dados_trabalho.get('contratos', {}),
                
                # Dados RH
                **dados_rh
            }
            
            # Salva no arquivo JSON
            config_path = os.path.join('data', 'configuracoes.json')
            with open(config_path, 'w', encoding='utf-8') as f:
                json.dump(configuracoes, f, indent=4, ensure_ascii=False)

            # NOVO: salvar regras anuais em arquivo dedicado
            try:
                regras = []
                if hasattr(self, 'regras_anuais_grid'):
                    for row in range(self.regras_anuais_grid.GetNumberRows()):
                        if any(self.regras_anuais_grid.GetCellValue(row, col).strip() for col in range(self.regras_anuais_grid.GetNumberCols())):
                            # Pega FGTS como string e INSS/IRRF como JSON nas colunas 6–8
                            fgts_str = self.regras_anuais_grid.GetCellValue(row, 6).strip()
                            inss_json = self.regras_anuais_grid.GetCellValue(row, 7).strip()
                            irrf_json = self.regras_anuais_grid.GetCellValue(row, 8).strip()

                            # Converte INSS/IRRF das colunas (texto) para listas estruturadas
                            try:
                                inss_faixas = json.loads(inss_json) if inss_json else []
                            except Exception:
                                inss_faixas = []
                            try:
                                irrf_faixas = json.loads(irrf_json) if irrf_json else []
                            except Exception:
                                irrf_faixas = []

                            regras.append({
                                'ano': self.regras_anuais_grid.GetCellValue(row, 0).strip(),
                                'salario_minimo': self.regras_anuais_grid.GetCellValue(row, 1).strip(),
                                'salario_familia_valor': self.regras_anuais_grid.GetCellValue(row, 2).strip(),
                                'salario_familia_limite': self.regras_anuais_grid.GetCellValue(row, 3).strip(),
                                'vale_transporte': self.regras_anuais_grid.GetCellValue(row, 4).strip(),
                                'vale_alimentacao': self.regras_anuais_grid.GetCellValue(row, 5).strip(),
                                'fgts_aliquota': fgts_str,
                                'inss_faixas': inss_faixas,
                                'irrf_faixas': irrf_faixas,
                            })
                regras_path = os.path.join('data', 'rh_regras_anuais.json')
                with open(regras_path, 'w', encoding='utf-8') as f:
                    json.dump(regras, f, indent=4, ensure_ascii=False)
            except Exception as e:
                wx.MessageBox(f'Erro ao salvar regras anuais: {str(e)}', 'Erro', wx.OK | wx.ICON_ERROR)
            wx.MessageBox('Configurações salvas com sucesso!', 'Sucesso', wx.OK | wx.ICON_INFORMATION)
            
        except Exception as e:
            wx.MessageBox(f'Erro ao salvar configurações: {str(e)}', 'Erro', wx.OK | wx.ICON_ERROR)

    def on_cancelar(self, event):
        """Cancela as alterações e recarrega as configurações"""
        if wx.MessageBox("Deseja descartar todas as alterações?", "Confirmar", wx.YES_NO | wx.ICON_QUESTION) == wx.YES:
            self.carregar_configuracoes()
            wx.MessageBox("Alterações descartadas", "Cancelado", wx.OK | wx.ICON_INFORMATION)
            
    def on_restaurar_padrao(self, event):
        """Restaura as configurações para os valores padrão"""
        try:
            # Confirma a ação com o usuário
            dlg = wx.MessageDialog(self, 
                                 'Tem certeza que deseja restaurar todas as configurações para os valores padrão?\n\nEsta ação não pode ser desfeita.',
                                 'Confirmar Restauração',
                                 wx.YES_NO | wx.ICON_QUESTION)
            
            if dlg.ShowModal() == wx.ID_YES:
                # Define configurações padrão
                configuracoes_padrao = {
                    # Configurações Gerais
                    'nome_instituicao': '',
                    'cnpj': '',
                    'endereco': '',
                    'numero': '',
                    'complemento': '',
                    'bairro': '',
                    'cidade': '',
                    'uf': '',
                    'cep': '',
                    'telefone': '',
                    'email': '',
                    'site': '',
                    
                    # Configurações de Trabalho
                    'salario_minimo': 1320.00,
                    'carga_horaria_semanal': 44,
                    'horas_diarias': 8,
                    'dias_semana': 5,
                    
                    # Configurações RH
                    'salario_familia': 59.82,
                    'vale_transporte': 220.00,
                    'vale_alimentacao': 500.00,
                    'adicional_noturno': [],
                    'ferias': [],
                    'insalubridade': [],
                    'periculosidade': [],
                    'salario_por_cargo': []
                }
                
                # Salva as configurações padrão
                config_path = os.path.join('data', 'configuracoes.json')
                with open(config_path, 'w', encoding='utf-8') as f:
                    json.dump(configuracoes_padrao, f, indent=4, ensure_ascii=False)
                
                # Recarrega a interface com os valores padrão
                self.carregar_configuracoes()
                
                wx.MessageBox('Configurações restauradas para os valores padrão com sucesso!', 
                            'Sucesso', wx.OK | wx.ICON_INFORMATION)
            
            dlg.Destroy()
            
        except Exception as e:
            wx.MessageBox(f'Erro ao restaurar configurações padrão: {str(e)}', 
                        'Erro', wx.OK | wx.ICON_ERROR)

    def coletar_dados_gerais(self):
        """Coleta dados da aba de informações gerais"""
        return {
            'nome_instituicao': self.txt_nome_instituicao.GetValue(),
            'cnpj': self.txt_cnpj.GetValue(),
            'telefone': self.txt_telefone.GetValue(),
            'email': self.txt_email.GetValue(),
            'cep': self.txt_cep.GetValue(),
            'logradouro': self.txt_logradouro.GetValue(),
            'numero': self.txt_numero.GetValue(),
            'complemento': self.txt_complemento.GetValue(),
            'bairro': self.txt_bairro.GetValue(),
            'cidade': self.txt_cidade.GetValue(),
            'uf': self.txt_uf.GetValue(),
            'lider_selecionado': self.choice_lider.GetStringSelection()
        }

    def coletar_dados_trabalho(self):
        """Coleta dados da aba de carga horária e contratos"""
        dados = {
            'salario_minimo': self.txt_salario_minimo.GetValue(),
            'carga_horaria_manha': {},
            'carga_horaria_tarde': {},
            'contratos': {}
        }
        
        # Coletar carga horária manhã e tarde
        dias_semana = ['Segunda-feira', 'Terça-feira', 'Quarta-feira', 'Quinta-feira', 'Sexta-feira', 'Sábado', 'Domingo']
        for dia in dias_semana:
            if dia in self.txt_carga_horaria_manha:
                dados['carga_horaria_manha'][dia] = self.txt_carga_horaria_manha[dia].GetValue()
            if dia in self.txt_carga_horaria_tarde:
                dados['carga_horaria_tarde'][dia] = self.txt_carga_horaria_tarde[dia].GetValue()
        
        # Coletar contratos
        for cor, controles in self.contratos.items():
            dados['contratos'][cor] = {
                'percentual': controles['percentual'].GetValue(),
                'valor': controles['valor'].GetValue(),
                'materia1': controles['materia1'].GetValue(),
                'aulas1': controles['aulas1'].GetValue(),
                'materia2': controles['materia2'].GetValue(),
                'aulas2': controles['aulas2'].GetValue(),
                'materia3': controles['materia3'].GetValue(),
                'aulas3': controles['aulas3'].GetValue()
            }
        
        return dados

    def coletar_dados_rh(self):
        """Coleta dados da aba de configurações RH (versão simplificada)"""
        return {
            'salario_familia': self.txt_salario_familia.GetValue(),
            'vale_transporte': self.txt_vale_transporte.GetValue(),
            'vale_alimentacao': self.txt_vale_alimentacao.GetValue(),

            # Simplificados
            'insalubridade': {
                'leve': self.txt_insal_leve.GetValue() if hasattr(self, 'txt_insal_leve') else '',
                'medio': self.txt_insal_medio.GetValue() if hasattr(self, 'txt_insal_medio') else '',
                'grave': self.txt_insal_grave.GetValue() if hasattr(self, 'txt_insal_grave') else '',
            },
            'periculosidade': {
                'leve': self.txt_peric_leve.GetValue() if hasattr(self, 'txt_peric_leve') else '',
                'medio': self.txt_peric_medio.GetValue() if hasattr(self, 'txt_peric_medio') else '',
                'grave': self.txt_peric_grave.GetValue() if hasattr(self, 'txt_peric_grave') else '',
            },
            'adicional_noturno': {
                'percentual': self.txt_noturno_percentual.GetValue() if hasattr(self, 'txt_noturno_percentual') else '',
            },
            'ferias': {
                'percentual': self.txt_ferias_percentual.GetValue() if hasattr(self, 'txt_ferias_percentual') else '',
            },

            # Mantém os percentuais por cargo e evita erro se a tabela não existir
            'salario_por_cargo': self.obter_dados_grid(self.cargo_grid) if hasattr(self, 'cargo_grid') else [],
            'salario_por_cargo_percentuais': {
                'Líder': self.txt_pct_lider.GetValue() if hasattr(self, 'txt_pct_lider') else '',
                'Diretor': self.txt_pct_diretor.GetValue() if hasattr(self, 'txt_pct_diretor') else '',
                'Assistente de Diretoria': self.txt_pct_assistente.GetValue() if hasattr(self, 'txt_pct_assistente') else '',
                'Colaborador': self.txt_pct_colaborador.GetValue() if hasattr(self, 'txt_pct_colaborador') else ''
            }
        }

    def obter_dados_grid(self, grid):
        """Obtém dados de um grid genérico"""
        dados = []
        for row in range(grid.GetNumberRows()):
            linha = {}
            for col in range(grid.GetNumberCols()):
                coluna_nome = grid.GetColLabelValue(col).lower().replace(' ', '_')
                linha[coluna_nome] = grid.GetCellValue(row, col)
            dados.append(linha)
        return dados

    def obter_id_lider_selecionado(self):
        """Obtém o ID do líder selecionado"""
        try:
            nome_selecionado = self.choice_lider.GetStringSelection()
            if nome_selecionado:
                colaboradores = Colaborador.carregar_todos()
                for colaborador in colaboradores:
                    if colaborador.get('nome') == nome_selecionado:
                        return colaborador.get('id')
            return None
        except Exception:
            return None

    def carregar_configuracoes(self):
        """Carrega configurações do arquivo JSON"""
        try:
            config_path = os.path.join('data', 'configuracoes.json')
            if os.path.exists(config_path):
                with open(config_path, 'r', encoding='utf-8') as f:
                    configuracoes = json.load(f)
                
                # Mapear dados para informações gerais (estrutura atual do JSON)
                dados_gerais = {
                    'nome_instituicao': configuracoes.get('nome_instituicao', ''),
                    'cnpj': configuracoes.get('cnpj', ''),
                    'telefone': configuracoes.get('telefone', ''),
                    'email': configuracoes.get('email', ''),
                    'cep': configuracoes.get('cep', ''),
                    'logradouro': configuracoes.get('logradouro', ''),
                    'numero': configuracoes.get('numero', ''),
                    'complemento': configuracoes.get('complemento', ''),
                    'bairro': configuracoes.get('bairro', ''),
                    'cidade': configuracoes.get('cidade', ''),
                    'uf': configuracoes.get('uf', '')
                }
                
                # Carregar dados gerais
                if dados_gerais:
                    self.carregar_dados_gerais(dados_gerais)
                
                # Carregar dados de trabalho
                dados_trabalho = {}
                if 'salario_minimo' in configuracoes:
                    dados_trabalho['salario_minimo'] = configuracoes['salario_minimo']
                if 'contratos' in configuracoes:
                    dados_trabalho['contratos'] = configuracoes['contratos']
                
                # Mapear carga horária corretamente
                if 'carga_horaria_manha' in configuracoes and 'carga_horaria_tarde' in configuracoes:
                    dados_trabalho['carga_horaria_manha'] = configuracoes['carga_horaria_manha']
                    dados_trabalho['carga_horaria_tarde'] = configuracoes['carga_horaria_tarde']
                
                if dados_trabalho:
                    self.carregar_dados_trabalho(dados_trabalho)
                
                # Carregar dados RH
                dados_rh = {}
                campos_rh = ['salario_familia', 'vale_transporte', 'vale_alimentacao', 
                           'insalubridade', 'periculosidade', 'adicional_noturno', 
                           'ferias', 'salario_por_cargo']
                
                for campo in campos_rh:
                    if campo in configuracoes:
                        dados_rh[campo] = configuracoes[campo]
                
                if dados_rh:
                    self.carregar_dados_rh(dados_rh)
                
                # Carregar líder selecionado
                if 'lider_selecionado' in configuracoes and hasattr(self, 'choice_lider'):
                    nome_lider = configuracoes['lider_selecionado']
                    if nome_lider in self.choice_lider.GetItems():
                        self.choice_lider.SetStringSelection(nome_lider)

                # NOVO: carregar regras anuais do arquivo dedicado
                try:
                    regras_path = os.path.join('data', 'rh_regras_anuais.json')
                    if os.path.exists(regras_path) and hasattr(self, 'regras_anuais_grid'):
                        with open(regras_path, 'r', encoding='utf-8') as f:
                            regras = json.load(f)
                        # Limpar grid e preencher
                        if self.regras_anuais_grid.GetNumberRows() > 0:
                            self.regras_anuais_grid.DeleteRows(0, self.regras_anuais_grid.GetNumberRows())
                        for item in regras:
                            self.regras_anuais_grid.AppendRows(1)
                            row = self.regras_anuais_grid.GetNumberRows() - 1
                            self.regras_anuais_grid.SetCellValue(row, 0, str(item.get('ano', '')))
                            self.regras_anuais_grid.SetCellValue(row, 1, str(item.get('salario_minimo', '')))
                            self.regras_anuais_grid.SetCellValue(row, 2, str(item.get('salario_familia_valor', '')))
                            self.regras_anuais_grid.SetCellValue(row, 3, str(item.get('salario_familia_limite', '')))
                            self.regras_anuais_grid.SetCellValue(row, 4, str(item.get('vale_transporte', '')))
                            self.regras_anuais_grid.SetCellValue(row, 5, str(item.get('vale_alimentacao', '')))
                            # NOVO: preencher extras diretamente nas colunas do grid
                            self.regras_anuais_grid.SetCellValue(row, 6, str(item.get('fgts_aliquota', '')))
                            self.regras_anuais_grid.SetCellValue(row, 7, json.dumps(item.get('inss_faixas', []), ensure_ascii=False))
                            self.regras_anuais_grid.SetCellValue(row, 8, json.dumps(item.get('irrf_faixas', []), ensure_ascii=False))
                            # Preservar extras em memória para edição posterior
                            ano_key = str(item.get('ano', '')).strip()
                            extras = {}
                            if 'fgts_aliquota' in item:
                                extras['fgts_aliquota'] = item['fgts_aliquota']
                            if 'inss_faixas' in item:
                                extras['inss_faixas'] = item['inss_faixas']
                            if 'irrf_faixas' in item:
                                extras['irrf_faixas'] = item['irrf_faixas']
                            if ano_key and extras:
                                self.regras_anuais_extras[ano_key] = extras
                except Exception as e:
                    print(f"Erro ao carregar regras anuais: {e}")
                    
        except Exception as e:
            print(f"Erro ao carregar configurações: {e}")

    def carregar_dados_gerais(self, dados):
        """Carrega dados na aba de informações gerais"""
        if hasattr(self, 'txt_nome_instituicao'):
            self.txt_nome_instituicao.SetValue(dados.get('nome_instituicao', ''))
        if hasattr(self, 'txt_cnpj'):
            self.txt_cnpj.SetValue(dados.get('cnpj', ''))
        if hasattr(self, 'txt_telefone'):
            self.txt_telefone.SetValue(dados.get('telefone', ''))
        if hasattr(self, 'txt_email'):
            self.txt_email.SetValue(dados.get('email', ''))
        if hasattr(self, 'txt_cep'):
            self.txt_cep.SetValue(dados.get('cep', ''))
        if hasattr(self, 'txt_logradouro'):
            self.txt_logradouro.SetValue(dados.get('logradouro', ''))
        if hasattr(self, 'txt_numero'):
            self.txt_numero.SetValue(str(dados.get('numero', '')))
        if hasattr(self, 'txt_complemento'):
            self.txt_complemento.SetValue(str(dados.get('complemento', '')))
        if hasattr(self, 'txt_bairro'):
            self.txt_bairro.SetValue(str(dados.get('bairro', '')))
        if hasattr(self, 'txt_cidade'):
            self.txt_cidade.SetValue(dados.get('cidade', ''))
        if hasattr(self, 'txt_uf'):
            self.txt_uf.SetValue(dados.get('uf', ''))
        if hasattr(self, 'txt_endereco_formatado'):
            self.txt_endereco_formatado.SetValue(dados.get('endereco', ''))

    def carregar_dados_trabalho(self, dados):
        """Carrega dados na aba de trabalho"""
        # Carregar salário mínimo
        if 'salario_minimo' in dados and hasattr(self, 'txt_salario_minimo'):
            self.txt_salario_minimo.SetValue(dados['salario_minimo'])
        
        # Carregar carga horária manhã
        if 'carga_horaria_manha' in dados:
            carga_manha = dados['carga_horaria_manha']
            dias_semana = ['Segunda-feira', 'Terça-feira', 'Quarta-feira', 'Quinta-feira', 'Sexta-feira', 'Sábado', 'Domingo']
            
            for dia in dias_semana:
                if dia in carga_manha and dia in self.txt_carga_horaria_manha:
                    self.txt_carga_horaria_manha[dia].SetValue(carga_manha[dia])
        
        # Carregar carga horária tarde
        if 'carga_horaria_tarde' in dados:
            carga_tarde = dados['carga_horaria_tarde']
            dias_semana = ['Segunda-feira', 'Terça-feira', 'Quarta-feira', 'Quinta-feira', 'Sexta-feira', 'Sábado', 'Domingo']
            
            for dia in dias_semana:
                if dia in carga_tarde and dia in self.txt_carga_horaria_tarde:
                    self.txt_carga_horaria_tarde[dia].SetValue(carga_tarde[dia])
        
        # Carregar contratos
        if 'contratos' in dados and hasattr(self, 'contratos'):
            contratos = dados['contratos']
            cores = ['azul', 'verde', 'amarelo', 'vermelho', 'violeta', 'cinza', 'preto', 'branco']
            
            for cor in cores:
                if cor in contratos and cor in self.contratos:
                    contrato_data = contratos[cor]
                    controles = self.contratos[cor]
                    
                    # Carregar percentual
                    if 'percentual' in controles:
                        controles['percentual'].SetValue(contrato_data.get('percentual', ''))
                    
                    # Carregar valor
                    if 'valor' in controles:
                        controles['valor'].SetValue(contrato_data.get('valor', ''))
                    
                    # Carregar matérias e aulas
                    for i in range(1, 4):
                        materia_key = f'materia{i}'
                        aulas_key = f'aulas{i}'
                        
                        if materia_key in controles:
                            controles[materia_key].SetValue(contrato_data.get(materia_key, ''))
                        
                        if aulas_key in controles:
                            controles[aulas_key].SetValue(str(contrato_data.get(aulas_key, 0)))

    def carregar_dados_rh(self, dados):
        """Carrega dados na aba de RH (compatível com formato simplificado)"""
        # Benefícios básicos
        if hasattr(self, 'txt_salario_familia'):
            self.txt_salario_familia.SetValue(str(dados.get('salario_familia', '56.47')))
        if hasattr(self, 'txt_vale_transporte'):
            self.txt_vale_transporte.SetValue(str(dados.get('vale_transporte', '4.50')))
        if hasattr(self, 'txt_vale_alimentacao'):
            self.txt_vale_alimentacao.SetValue(str(dados.get('vale_alimentacao', '25.00')))

        # Insalubridade (simplificado)
        if 'insalubridade' in dados and isinstance(dados['insalubridade'], dict):
            mapa = dados['insalubridade']
            if hasattr(self, 'txt_insal_leve'):
                self.txt_insal_leve.SetValue(str(mapa.get('leve', '')))
            if hasattr(self, 'txt_insal_medio'):
                self.txt_insal_medio.SetValue(str(mapa.get('medio', '')))
            if hasattr(self, 'txt_insal_grave'):
                self.txt_insal_grave.SetValue(str(mapa.get('grave', '')))
        # Fallback para formato antigo em lista
        elif 'insalubridade' in dados and isinstance(dados['insalubridade'], list):
            for item in dados['insalubridade']:
                grau = item.get('grau', '').lower()
                val = item.get('percentual_(%)', '')
                if 'mínimo' in grau or 'leve' in grau:
                    if hasattr(self, 'txt_insal_leve'):
                        self.txt_insal_leve.SetValue(str(val))
                elif 'médio' in grau:
                    if hasattr(self, 'txt_insal_medio'):
                        self.txt_insal_medio.SetValue(str(val))
                elif 'máximo' in grau or 'grave' in grau:
                    if hasattr(self, 'txt_insal_grave'):
                        self.txt_insal_grave.SetValue(str(val))

        # Periculosidade (simplificado)
        if 'periculosidade' in dados and isinstance(dados['periculosidade'], dict):
            mapa = dados['periculosidade']
            if hasattr(self, 'txt_peric_leve'):
                self.txt_peric_leve.SetValue(str(mapa.get('leve', '')))
            if hasattr(self, 'txt_peric_medio'):
                self.txt_peric_medio.SetValue(str(mapa.get('medio', '')))
            if hasattr(self, 'txt_peric_grave'):
                self.txt_peric_grave.SetValue(str(mapa.get('grave', '')))
        elif 'periculosidade' in dados and isinstance(dados['periculosidade'], list):
            # Fallback: qualquer atividade com percentual pode ser mapeada (pega primeiro, segundo, terceiro)
            lista = dados['periculosidade']
            if len(lista) > 0 and hasattr(self, 'txt_peric_leve'):
                self.txt_peric_leve.SetValue(str(lista[0].get('percentual_(%)', '')))
            if len(lista) > 1 and hasattr(self, 'txt_peric_medio'):
                self.txt_peric_medio.SetValue(str(lista[1].get('percentual_(%)', '')))
            if len(lista) > 2 and hasattr(self, 'txt_peric_grave'):
                self.txt_peric_grave.SetValue(str(lista[2].get('percentual_(%)', '')))

        # Adicional Noturno (simplificado)
        if 'adicional_noturno' in dados and isinstance(dados['adicional_noturno'], dict):
            if hasattr(self, 'txt_noturno_percentual'):
                self.txt_noturno_percentual.SetValue(str(dados['adicional_noturno'].get('percentual', '')))
        elif 'adicional_noturno' in dados and isinstance(dados['adicional_noturno'], list):
            # Fallback: pega o primeiro percentual se existir
            if hasattr(self, 'txt_noturno_percentual') and len(dados['adicional_noturno']) > 0:
                self.txt_noturno_percentual.SetValue(str(dados['adicional_noturno'][0].get('percentual_(%)', '')))

        # Férias (simplificado)
        if 'ferias' in dados and isinstance(dados['ferias'], dict):
            if hasattr(self, 'txt_ferias_percentual'):
                self.txt_ferias_percentual.SetValue(str(dados['ferias'].get('percentual', '')))
        elif 'ferias' in dados and isinstance(dados['ferias'], list):
            # Fallback: pega o primeiro percentual se existir
            if hasattr(self, 'txt_ferias_percentual') and len(dados['ferias']) > 0:
                self.txt_ferias_percentual.SetValue(str(dados['ferias'][0].get('adicional_(%)', '')))

        # Mantém salário por cargo (grid e percentuais)
        if 'salario_por_cargo' in dados and hasattr(self, 'cargo_grid'):
            self.carregar_dados_cargo_grid(dados['salario_por_cargo'])
        if 'salario_por_cargo_percentuais' in dados:
            mapa = dados['salario_por_cargo_percentuais']
            if hasattr(self, 'txt_pct_lider') and 'Líder' in mapa:
                self.txt_pct_lider.SetValue(str(mapa.get('Líder', '')))
            if hasattr(self, 'txt_pct_diretor') and 'Diretor' in mapa:
                self.txt_pct_diretor.SetValue(str(mapa.get('Diretor', '')))
            if hasattr(self, 'txt_pct_assistente') and 'Assistente de Diretoria' in mapa:
                self.txt_pct_assistente.SetValue(str(mapa.get('Assistente de Diretoria', '')))
            if hasattr(self, 'txt_pct_colaborador') and 'Colaborador' in mapa:
                self.txt_pct_colaborador.SetValue(str(mapa.get('Colaborador', '')))

    def carregar_dados_insalubridade_grid(self, dados_insalubridade):
        """Carrega dados no grid de insalubridade"""
        if not hasattr(self, 'insalubridade_grid'):
            return
            
        # Limpar grid atual
        if self.insalubridade_grid.GetNumberRows() > 0:
            self.insalubridade_grid.DeleteRows(0, self.insalubridade_grid.GetNumberRows())
        
        # Adicionar linhas com dados do JSON
        for item in dados_insalubridade:
            self.insalubridade_grid.AppendRows(1)
            row = self.insalubridade_grid.GetNumberRows() - 1
            self.insalubridade_grid.SetCellValue(row, 0, item.get('grau', ''))
            self.insalubridade_grid.SetCellValue(row, 1, item.get('percentual_(%)', ''))
            self.insalubridade_grid.SetCellValue(row, 2, item.get('descrição', ''))
            # Configurar editor para percentual
            self.insalubridade_grid.SetCellEditor(row, 1, wx.grid.GridCellFloatEditor(precision=2))
    
    def carregar_dados_periculosidade_grid(self, dados_periculosidade):
        """Carrega dados no grid de periculosidade"""
        if not hasattr(self, 'periculosidade_grid'):
            return
            
        # Limpar grid atual
        if self.periculosidade_grid.GetNumberRows() > 0:
            self.periculosidade_grid.DeleteRows(0, self.periculosidade_grid.GetNumberRows())
        
        # Adicionar linhas com dados do JSON
        for item in dados_periculosidade:
            self.periculosidade_grid.AppendRows(1)
            row = self.periculosidade_grid.GetNumberRows() - 1
            self.periculosidade_grid.SetCellValue(row, 0, item.get('atividade', ''))
            self.periculosidade_grid.SetCellValue(row, 1, item.get('percentual_(%)', ''))
            self.periculosidade_grid.SetCellValue(row, 2, item.get('descrição', ''))
            # Configurar editor para percentual
            self.periculosidade_grid.SetCellEditor(row, 1, wx.grid.GridCellFloatEditor(precision=2))
    
    def carregar_dados_cargo_grid(self, dados_cargo):
        """Carrega dados no grid de salário por cargo"""
        if not hasattr(self, 'cargo_grid'):
            return
            
        # Limpar grid atual
        if self.cargo_grid.GetNumberRows() > 0:
            self.cargo_grid.DeleteRows(0, self.cargo_grid.GetNumberRows())
        
        # Adicionar linhas com dados do JSON
        for item in dados_cargo:
            self.cargo_grid.AppendRows(1)
            row = self.cargo_grid.GetNumberRows() - 1
            self.cargo_grid.SetCellValue(row, 0, item.get('cargo', ''))
            self.cargo_grid.SetCellValue(row, 1, item.get('percentual_do_sm_(%)', ''))
            self.cargo_grid.SetCellValue(row, 2, item.get('descrição', ''))
            # Configurar editor para percentual
            self.cargo_grid.SetCellEditor(row, 1, wx.grid.GridCellFloatEditor(precision=2))

    def carregar_dados_grid(self, grid, dados):
        """Carrega dados em um grid genérico"""
        # Limpar grid atual
        if grid.GetNumberRows() > 0:
            grid.DeleteRows(0, grid.GetNumberRows())
        
        # Adicionar dados
        for item in dados:
            grid.AppendRows(1)
            row = grid.GetNumberRows() - 1
            for col in range(grid.GetNumberCols()):
                coluna_nome = grid.GetColLabelValue(col).lower().replace(' ', '_')
                if coluna_nome in item:
                    grid.SetCellValue(row, col, str(item[coluna_nome]))

    def validar_percentual(self, valor, min_val=0, max_val=100):
        """Valida percentual dentro do range especificado"""
        try:
            percentual = float(valor.replace(',', '.'))
            return min_val <= percentual <= max_val
        except:
            return False

    def coletar_inss_faixas_from_controls(self):
        """Coleta faixas de INSS dos controles (min/max) para 7,5% / 9% / 12% / 14%."""
        def val(ctrl): 
            s = (ctrl.GetValue() or '').strip().replace('.', '').replace(',', '.')
            return s if s else None
        faixas = []

        pairs = [
            ('7.5', self.txt_inss_75_min, self.txt_inss_75_max),
            ('9.0', self.txt_inss_9_min, self.txt_inss_9_max),
            ('12.0', self.txt_inss_12_min, self.txt_inss_12_max),
            ('14.0', self.txt_inss_14_min, self.txt_inss_14_max),
        ]
        for aliq, cmin, cmax in pairs:
            vmin, vmax = val(cmin), val(cmax)
            if vmin or vmax:
                faixas.append({'aliquota': aliq, 'min': vmin or '0', 'max': vmax or vmin or '0'})
        return faixas

    def validar_inss_faixas_minmax(self, faixas):
        """Valida faixas INSS: min<max, ordem crescente por max, alíquotas dentro 0–30%."""
        try:
            if not faixas:
                return False
            last_max = -1.0
            for f in faixas:
                aliq = float(str(f.get('aliquota', '0')).replace(',', '.'))
                minv = float(str(f.get('min', '0')).replace(',', '.'))
                maxv = float(str(f.get('max', '0')).replace(',', '.'))
                if aliq < 0 or aliq > 30 or minv < 0 or maxv <= minv:
                    return False
                if maxv <= last_max:
                    return False
                last_max = maxv
            return True
        except Exception:
            return False

    def coletar_irrf_faixas_from_controls(self):
        """Coleta faixas de IRRF dos controles (min/max/redutor) para 0/7,5/15/22,5/27,5%."""
        def val(ctrl): 
            s = (ctrl.GetValue() or '').strip().replace('.', '').replace(',', '.')
            return s if s else None
        faixas = []
        rows = [
            ('0.0',  self.txt_irrf_0_min,   self.txt_irrf_0_max,   self.txt_irrf_0_redutor),
            ('7.5',  self.txt_irrf_75_min,  self.txt_irrf_75_max,  self.txt_irrf_75_redutor),
            ('15.0', self.txt_irrf_15_min,  self.txt_irrf_15_max,  self.txt_irrf_15_redutor),
            ('22.5', self.txt_irrf_225_min, self.txt_irrf_225_max, self.txt_irrf_225_redutor),
            ('27.5', self.txt_irrf_275_min, self.txt_irrf_275_max, self.txt_irrf_275_redutor),
        ]
        for aliq, cmin, cmax, cred in rows:
            vmin, vmax, vred = val(cmin), val(cmax), val(cred)
            if vmin or vmax or vred:
                faixas.append({
                    'aliquota': aliq,
                    'min': vmin or '0',
                    'max': vmax or vmin or '0',
                    'redutor': vred or '0'
                })
        return faixas

    def validar_irrf_faixas_minmax(self, faixas):
        """Valida faixas IRRF: min<max, ordem crescente por max, redutor >=0, alíquotas 0–40%."""
        try:
            if not faixas:
                return False
            last_max = -1.0
            for f in faixas:
                aliq = float(str(f.get('aliquota', '0')).replace(',', '.'))
                minv = float(str(f.get('min', '0')).replace(',', '.'))
                maxv = float(str(f.get('max', '0')).replace(',', '.'))
                red = float(str(f.get('redutor', '0')).replace(',', '.'))
                if aliq < 0 or aliq > 40 or minv < 0 or maxv <= minv or red < 0:
                    return False
                if maxv <= last_max:
                    return False
                last_max = maxv
            return True
        except Exception:
            return False

    # Novos utilitários para INSS por faixas
    def parse_inss_faixas_text(self, texto):
        """Converte 'limite:aliquota; limite:aliquota; ...' em [{'limite': str, 'aliquota': str}, ...]"""
        faixas = []
        for parte in (texto or '').split(';'):
            parte = parte.strip()
            if not parte:
                continue
            if ':' not in parte:
                return None
            lim_str, aliq_str = [p.strip() for p in parte.split(':', 1)]
            # Armazena como string para JSON; valida depois
            faixas.append({'limite': lim_str, 'aliquota': aliq_str})
        return faixas

    def validar_inss_faixas(self, faixas):
        """Valida limites crescentes (>0) e alíquotas entre 0–30%; mínimo 1 faixa."""
        try:
            if not faixas or not isinstance(faixas, list):
                return False
            last_lim = None
            for f in faixas:
                lim = float(str(f.get('limite', '0')).replace(',', '.'))
                aliq = float(str(f.get('aliquota', '0')).replace(',', '.'))
                if lim <= 0 or aliq < 0 or aliq > 30:
                    return False
                if last_lim is not None and lim <= last_lim:
                    return False
                last_lim = lim
            return True
        except Exception:
            return False

    def on_cep_kill_focus(self, event):
        """Busca automaticamente o endereço quando o CEP perde o foco"""
        cep = self.txt_cep.GetValue().replace("-", "").replace(".", "")
        if len(cep) == 8 and cep.isdigit():
            self.buscar_endereco_por_cep(cep)
        event.Skip()

    def on_buscar_cep(self, event):
        """Busca o endereço pelo CEP"""
        cep = self.txt_cep.GetValue().replace("-", "").replace(".", "")
        if len(cep) != 8 or not cep.isdigit():
            wx.MessageBox("CEP deve conter exatamente 8 dígitos.", "CEP Inválido", wx.OK | wx.ICON_WARNING)
            return
        
        self.buscar_endereco_por_cep(cep)

    def buscar_endereco_por_cep(self, cep):
        """Busca o endereço na API do ViaCEP"""
        try:
            url = f"https://viacep.com.br/ws/{cep}/json/"
            with urllib.request.urlopen(url, timeout=5) as response:
                data = json.loads(response.read().decode('utf-8'))
                
                if 'erro' not in data:
                    self.txt_logradouro.SetValue(data.get('logradouro', ''))
                    self.txt_bairro.SetValue(data.get('bairro', ''))
                    self.txt_cidade.SetValue(data.get('localidade', ''))
                    self.txt_uf.SetValue(data.get('uf', ''))
                else:
                    wx.MessageBox("CEP não encontrado!", "Erro", wx.OK | wx.ICON_WARNING)
        except urllib.error.URLError:
            wx.MessageBox("Erro de conexão. Verifique sua internet.", "Erro de Conexão", wx.OK | wx.ICON_ERROR)
        except json.JSONDecodeError:
            wx.MessageBox("Erro ao processar resposta da API.", "Erro", wx.OK | wx.ICON_ERROR)
        except Exception as e:
            wx.MessageBox(f"Erro inesperado: {str(e)}", "Erro", wx.OK | wx.ICON_ERROR)

    def on_abrir_pasta_instituicao(self, event):
        """Abre a pasta da instituição selecionada"""
        pasta = "C:\\Users\\Administrador\\Huargos\\Grupo\\Apoio\\Huargos"
        try:
            os.startfile(pasta)
        except Exception as e:
            wx.MessageBox(f"Erro ao abrir pasta: {e}", "Erro", wx.OK | wx.ICON_ERROR)
            
    def on_salvar_regras_anuais(self, event):
        try:
            if not hasattr(self, 'regras_anuais_grid'):
                wx.MessageBox('A tabela de Regras Anuais não está disponível.', 'Erro', wx.OK | wx.ICON_ERROR)
                return

            grid = self.regras_anuais_grid

            novas = []
            for row in range(grid.GetNumberRows()):
                if any(grid.GetCellValue(row, col).strip() for col in range(grid.GetNumberCols())):
                    # Lê os extras direto das colunas novas
                    fgts_str = grid.GetCellValue(row, 6).strip()
                    inss_json = grid.GetCellValue(row, 7).strip()
                    irrf_json = grid.GetCellValue(row, 8).strip()
                    inss_faixas = []
                    irrf_faixas = []
                    try:
                        if inss_json:
                            inss_faixas = json.loads(inss_json)
                    except Exception:
                        inss_faixas = []
                    try:
                        if irrf_json:
                            irrf_faixas = json.loads(irrf_json)
                    except Exception:
                        irrf_faixas = []

                    item = {
                        'ano': grid.GetCellValue(row, 0).strip(),
                        'salario_minimo': grid.GetCellValue(row, 1).strip(),
                        'salario_familia_valor': grid.GetCellValue(row, 2).strip(),
                        'salario_familia_limite': grid.GetCellValue(row, 3).strip(),
                        'vale_transporte': grid.GetCellValue(row, 4).strip(),
                        'vale_alimentacao': grid.GetCellValue(row, 5).strip(),
                        'fgts_aliquota': fgts_str,
                        'inss_faixas': inss_faixas,
                        'irrf_faixas': irrf_faixas,
                    }

                    # Valida FGTS; se inválido, tenta extras_map; senão, default 8,00
                    if fgts_str and self.validar_percentual(fgts_str, 0, 20):
                        item['fgts_aliquota'] = fgts_str
                    else:
                        extras_map = getattr(self, 'regras_anuais_extras', {}) or {}
                        ano_key = str(item.get('ano', '')).strip()
                        fgts_extra = (extras_map.get(ano_key, {}) or {}).get('fgts_aliquota', '8,00')
                        item['fgts_aliquota'] = fgts_extra if self.validar_percentual(fgts_extra, 0, 20) else '8,00'

                    # Valida INSS faixas; se inválido, tenta extras_map; senão vazio
                    if inss_faixas and self.validar_inss_faixas_minmax(inss_faixas):
                        item['inss_faixas'] = inss_faixas
                    else:
                        extras_map = getattr(self, 'regras_anuais_extras', {}) or {}
                        ano_key = str(item.get('ano', '')).strip()
                        inss_extra = (extras_map.get(ano_key, {}) or {}).get('inss_faixas', [])
                        item['inss_faixas'] = inss_extra if self.validar_inss_faixas_minmax(inss_extra) else []

                    # Valida IRRF faixas; se inválido, tenta extras_map; senão vazio
                    if irrf_faixas and self.validar_irrf_faixas_minmax(irrf_faixas):
                        item['irrf_faixas'] = irrf_faixas
                    else:
                        extras_map = getattr(self, 'regras_anuais_extras', {}) or {}
                        ano_key = str(item.get('ano', '')).strip()
                        irrf_extra = (extras_map.get(ano_key, {}) or {}).get('irrf_faixas', [])
                        item['irrf_faixas'] = irrf_extra if self.validar_irrf_faixas_minmax(irrf_extra) else []

                    novas.append(item)

            # Mescla extras (já vieram do grid); mantém compatibilidade com existentes
            regras_path = os.path.join('data', 'rh_regras_anuais.json')
            existentes = []
            if os.path.exists(regras_path):
                try:
                    with open(regras_path, 'r', encoding='utf-8') as f:
                        existentes = json.load(f) or []
                except Exception:
                    existentes = []

            # Mesclar por ano
            by_year = {}
            for item in existentes:
                ano_key = str(item.get('ano', '')).strip()
                if ano_key:
                    by_year[ano_key] = item
            for item in novas:
                ano_key = str(item.get('ano', '')).strip()
                if ano_key:
                    by_year[ano_key] = item

            merged = list(by_year.values())
            def ano_key_func(x):
                try:
                    return int(str(x.get('ano', '0')).strip())
                except Exception:
                    return str(x.get('ano', ''))
            merged.sort(key=ano_key_func)

            with open(regras_path, 'w', encoding='utf-8') as f:
                json.dump(merged, f, indent=4, ensure_ascii=False)

            wx.MessageBox('Regras Anuais salvas com sucesso.', 'Sucesso', wx.OK | wx.ICON_INFORMATION)

            # Após salvar, adiciona automaticamente uma nova linha para facilitar novas entradas
            last_row = grid.GetNumberRows() - 1
            if last_row >= 0 and any(grid.GetCellValue(last_row, col).strip() for col in range(grid.GetNumberCols())):
                self.on_adicionar_regra_anual(None)

        except Exception as e:
            wx.MessageBox(f'Erro ao salvar regras anuais: {str(e)}', 'Erro', wx.OK | wx.ICON_ERROR)

    def on_adicionar_regra_anual(self, event):
        grid = self.regras_anuais_grid
        grid.AppendRows(1)
        new_row = grid.GetNumberRows() - 1

        next_year = ""
        prev_year_int = None
        if new_row > 0:
            try:
                last_year = int(grid.GetCellValue(new_row - 1, 0).strip())
                prev_year_int = last_year
                next_year = str(last_year + 1)
            except Exception:
                next_year = ""
        if next_year:
            grid.SetCellValue(new_row, 0, next_year)

            # NOVO: criar extras para o novo ano e preencher colunas do grid
            if not hasattr(self, 'regras_anuais_extras') or self.regras_anuais_extras is None:
                self.regras_anuais_extras = {}
            extras_map = self.regras_anuais_extras
            ano_key = next_year.strip()
            extras_novo = {}

            # Copiar do ano anterior, se existir
            if prev_year_int is not None:
                prev_key = str(prev_year_int).strip()
                prev_extras = extras_map.get(prev_key)
                if prev_extras:
                    try:
                        extras_novo = json.loads(json.dumps(prev_extras, ensure_ascii=False))
                    except Exception:
                        extras_novo = dict(prev_extras)

            # Se não houver anterior, montar com valores dos controles (validados)
            if not extras_novo:
                fgts_pct = self.txt_auto_fgts.GetValue().strip() if hasattr(self, 'txt_auto_fgts') else '8,00'
                extras_novo['fgts_aliquota'] = fgts_pct if self.validar_percentual(fgts_pct, 0, 20) else '8,00'
                inss_faixas = self.coletar_inss_faixas_from_controls()
                extras_novo['inss_faixas'] = inss_faixas if self.validar_inss_faixas_minmax(inss_faixas) else []
                irrf_faixas = self.coletar_irrf_faixas_from_controls()
                extras_novo['irrf_faixas'] = irrf_faixas if self.validar_irrf_faixas_minmax(irrf_faixas) else []

            extras_map[ano_key] = extras_novo

            # Preencher colunas 6–8 com os extras
            grid.SetCellValue(new_row, 6, str(extras_novo.get('fgts_aliquota', '')))
            grid.SetCellValue(new_row, 7, json.dumps(extras_novo.get('inss_faixas', []), ensure_ascii=False))
            grid.SetCellValue(new_row, 8, json.dumps(extras_novo.get('irrf_faixas', []), ensure_ascii=False))

        grid.MakeCellVisible(new_row, 0)
        grid.SetGridCursor(new_row, 0)

    def on_remover_regra_anual(self, event):
        grid = self.regras_anuais_grid
        rows = grid.GetSelectedRows()
        if not rows:
            rows = [grid.GetGridCursorRow()]

        rows = sorted(set(rows), reverse=True)
        if grid.GetNumberRows() <= 1:
            wx.MessageBox('A tabela deve ter pelo menos uma linha.', 'Aviso', wx.OK | wx.ICON_INFORMATION)
            return

        for row in rows:
            if grid.GetNumberRows() > 1:
                grid.DeleteRows(row, 1)
                        
    def on_gerar_endereco_formatado(self, event):
        logradouro = (self.txt_logradouro.GetValue() or "").strip()
        numero = (self.txt_numero.GetValue() or "").strip()
        complemento = (self.txt_complemento.GetValue() or "").strip() if hasattr(self, 'txt_complemento') else ""
        cep = (self.txt_cep.GetValue() or "").strip()
        bairro = (self.txt_bairro.GetValue() or "").strip() if hasattr(self, 'txt_bairro') else ""
        cidade = (self.txt_cidade.GetValue() or "").strip()
        uf = (self.txt_uf.GetValue() or "").strip() if hasattr(self, 'txt_uf') else ""
        
        partes = []
        if logradouro:
            partes.append(logradouro)
        if numero:
            partes.append(numero)
        if complemento:
            partes.append(complemento)
        if cep:
            partes.append(f"CEP {cep}")
        if bairro:
            partes.append(bairro)
        cidade_uf = ""
        if cidade and uf:
            cidade_uf = f"{cidade}/{uf}"
        elif cidade:
            cidade_uf = cidade
        elif uf:
            cidade_uf = uf
        if cidade_uf:
            partes.append(cidade_uf)
        
        endereco_formatado = ", ".join(partes)
        self.txt_endereco_formatado.SetValue(endereco_formatado)