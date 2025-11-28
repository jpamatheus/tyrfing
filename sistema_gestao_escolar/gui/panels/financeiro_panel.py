import wx
from decimal import Decimal
import json
import os

class AjusteContrachequeDialog(wx.Dialog):
    """Diálogo simples para editar campos do contracheque."""
    def __init__(self, parent, calculos):
        super().__init__(parent, title="Ajustar Valores do Contracheque", size=(500, 600))

        # Sizer principal do diálogo
        main_sizer = wx.BoxSizer(wx.VERTICAL)

        # Painel interno para o formulário
        panel = wx.Panel(self)
        form_sizer = wx.BoxSizer(wx.VERTICAL)

        # Campos editáveis
        campos = [
            ('salario_base', 'Salário Base'),
            ('valor_horas_extras', 'Horas Extras (Valor)'),
            ('insalubridade', 'Insalubridade (R$)'),
            ('periculosidade', 'Periculosidade (R$)'),
            ('salario_familia_valor', 'Salário Família (R$)'),
            ('vt_valor', 'Vale Transporte (R$)'),
            ('va_valor', 'Vale Alimentação (R$)'),
            ('desconto_inss', 'Desconto INSS (R$)'),
            ('desconto_irrf', 'Desconto IRRF (R$)'),
            ('pensao_alimenticia', 'Pensão Alimentícia (R$)'),
            ('desconto_ausencias', 'Desconto Atrasos/Faltas (R$)'),
        ]
        self.inputs = {}
        grid = wx.FlexGridSizer(rows=len(campos), cols=2, hgap=8, vgap=6)
        for key, label in campos:
            grid.Add(wx.StaticText(panel, label=label + ":"), 0, wx.ALIGN_CENTER_VERTICAL)
            val = calculos.get(key, Decimal('0'))
            txt = wx.TextCtrl(panel, value=f"{val:.2f}".replace('.', ','))
            self.inputs[key] = txt
            grid.Add(txt, 1, wx.EXPAND)
        grid.AddGrowableCol(1, 1)
        form_sizer.Add(grid, 1, wx.ALL | wx.EXPAND, 10)

        # Atribuir sizer ao painel do formulário
        panel.SetSizer(form_sizer)

        # Botões do diálogo (criados com o diálogo como pai)
        btns = self.CreateSeparatedButtonSizer(wx.OK | wx.CANCEL)

        # Montar sizer principal: painel + botões
        main_sizer.Add(panel, 1, wx.ALL | wx.EXPAND, 10)
        main_sizer.Add(btns, 0, wx.ALL | wx.EXPAND, 10)

        # Atribuir sizer ao diálogo
        self.SetSizer(main_sizer)

    def get_overrides(self):
        overrides = {}
        for key, ctrl in self.inputs.items():
            txt = ctrl.GetValue().strip()
            # Troca apenas a vírgula decimal por ponto (não remove '.')
            txt = txt.replace(',', '.')
            try:
                overrides[key] = Decimal(txt)
            except Exception:
                overrides[key] = None
        return overrides

class CadastrarFeriasDialog(wx.Dialog):
    def __init__(self, parent, colaborador):
        super().__init__(parent, title="Cadastrar Férias", size=(420, 300))
        panel = wx.Panel(self)
        sizer = wx.BoxSizer(wx.VERTICAL)

        grid = wx.FlexGridSizer(rows=3, cols=2, hgap=8, vgap=8)
        grid.AddGrowableCol(1)

        grid.Add(wx.StaticText(panel, label="Início (dd/mm/aaaa):"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.txt_inicio = wx.TextCtrl(panel, value="")
        grid.Add(self.txt_inicio, 1, wx.EXPAND)

        grid.Add(wx.StaticText(panel, label="Aquisição (mm/aaaa - mm/aaaa):"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.txt_aquisicao = wx.TextCtrl(panel, value="")
        grid.Add(self.txt_aquisicao, 1, wx.EXPAND)

        self.lbl_fim = wx.StaticText(panel, label="Fim: - (auto)")
        sizer.Add(grid, 0, wx.ALL | wx.EXPAND, 12)
        sizer.Add(self.lbl_fim, 0, wx.ALL, 12)

        btns = self.CreateSeparatedButtonSizer(wx.OK | wx.CANCEL)
        self.Bind(wx.EVT_TEXT, self.on_inicio_changed, self.txt_inicio)

        panel.SetSizer(sizer)
        main = wx.BoxSizer(wx.VERTICAL)
        main.Add(panel, 1, wx.ALL | wx.EXPAND, 10)
        main.Add(btns, 0, wx.ALL | wx.EXPAND, 10)
        self.SetSizer(main)

    def on_inicio_changed(self, event):
        from datetime import datetime, timedelta
        s = self.txt_inicio.GetValue().strip()
        try:
            dt = datetime.strptime(s, "%d/%m/%Y")
            fim = dt + timedelta(days=29)  # fecha em 30 dias corridos
            self.lbl_fim.SetLabel(f"Fim: {fim.strftime('%d/%m/%Y')} (auto)")
        except Exception:
            self.lbl_fim.SetLabel("Fim: - (auto)")

    def get_values(self):
        """Retorna (inicio_str, aquisicao_inicio_str, aquisicao_fim_str)"""
        inicio = self.txt_inicio.GetValue().strip()
        aq = self.txt_aquisicao.GetValue().strip()
        # Aceita formatos 'mm/aaaa - mm/aaaa' ou apenas 'mm/aaaa'
        aquisicao_inicio, aquisicao_fim = "", ""
        if "-" in aq:
            parts = [p.strip() for p in aq.split("-")]
            if len(parts) >= 2:
                aquisicao_inicio, aquisicao_fim = parts[0], parts[1]
        elif aq:
            aquisicao_inicio = aq
        return inicio, aquisicao_inicio, aquisicao_fim

class FinanceiroPanel(wx.Panel):
    def _get_logger(self):
        import os, logging
        logger = logging.getLogger("FinanceiroPanel")
        if not logger.handlers:
            logger.setLevel(logging.DEBUG)
            os.makedirs(os.path.join('data', 'logs'), exist_ok=True)
            fh = logging.FileHandler(os.path.join('data', 'logs', 'financeiro_panel.log'), encoding='utf-8')
            fmt = logging.Formatter('%(asctime)s [%(levelname)s] %(message)s')
            fh.setFormatter(fmt)
            logger.addHandler(fh)
        return logger

    def gerar_relatorio_diagnostico(self):
        import os, json
        rel = []
        rel.append("=== Diagnóstico FinanceiroPanel ===")
        try:
            rel.append(f"Controles: hist_notebook={hasattr(self, 'hist_notebook')}, "
                       f"list_historico={hasattr(self, 'list_historico')}, "
                       f"list_ferias={hasattr(self, 'list_ferias')}")
            rel.append(f"Colaboradores carregados: {len(self.colaboradores)}")
        except Exception:
            rel.append("Falha ao inspecionar controles/colaboradores.")

        try:
            rel.append(f"Percentual de férias: {self._get_ferias_percentual()}")
        except Exception as e:
            rel.append(f"Erro percentual férias: {e}")

        rel.append(f"configuracoes.json existe: {os.path.exists('data/configuracoes.json')}")
        rel.append(f"ferias.json existe: {os.path.exists(os.path.join('data','ferias.json'))}")
        rel.append(f"historico_pagamentos.json existe: {os.path.exists(os.path.join('data','historico_pagamentos.json'))}")

        try:
            with open(os.path.join('data','ferias.json'), 'r', encoding='utf-8') as f:
                ferias = json.load(f)
            rel.append(f"Registros de férias: {sum(len(v) for v in ferias.values())}")
        except Exception:
            rel.append("Não foi possível ler ferias.json")

        try:
            with open(os.path.join('data','historico_pagamentos.json'), 'r', encoding='utf-8') as f:
                hist = json.load(f)
            rel.append(f"Anos no histórico: {', '.join(sorted(hist.keys()))}")
        except Exception:
            rel.append("Não foi possível ler historico_pagamentos.json")

        path = os.path.join('data', 'logs', 'financeiro_diagnostico.txt')
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'w', encoding='utf-8') as out:
            out.write("\n".join(rel))

        if hasattr(self, 'logger'):
            self.logger.info(f"Relatório diagnóstico gerado em {path}")

    def _get_logger(self):
        import os, logging
        logger = logging.getLogger("FinanceiroPanel")
        if not logger.handlers:
            logger.setLevel(logging.DEBUG)
            os.makedirs(os.path.join('data', 'logs'), exist_ok=True)
            fh = logging.FileHandler(os.path.join('data', 'logs', 'financeiro_panel.log'), encoding='utf-8')
            fmt = logging.Formatter('%(asctime)s [%(levelname)s] %(message)s')
            fh.setFormatter(fmt)
            logger.addHandler(fh)
        return logger

    def __init__(self, parent, colaborador_data=None):
        super().__init__(parent)
        self.colaborador_data = colaborador_data or {}
        self.colaboradores = self._carregar_colaboradores()
        self.calculos_atual = None
        self.tabelas = self._carregar_tabelas_inss_irrf()

        # Logger
        self.logger = self._get_logger()
        self.logger.debug("Inicializando FinanceiroPanel (__init__)")

        # UI raiz
        self.SetBackgroundColour(wx.Colour(60, 60, 60))
        sizer = wx.BoxSizer(wx.VERTICAL)
        self.logger.debug("UI: sizer principal criado")

        titulo = wx.StaticText(self, label="Módulo Financeiro")
        titulo.SetFont(wx.Font(12, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_BOLD))
        titulo.SetForegroundColour(wx.Colour(255, 255, 255))
        sizer.Add(titulo, 0, wx.ALL, 10)

        # Linha de seleção (colaborador/mês/ano/tipo)
        linha_sel = wx.BoxSizer(wx.HORIZONTAL)

        lbl_colab = wx.StaticText(self, label="Colaborador:")
        lbl_colab.SetForegroundColour(wx.Colour(220, 220, 220))
        linha_sel.Add(lbl_colab, 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 5)

        self.cmb_colab = wx.ComboBox(self, style=wx.CB_READONLY)
        self._popular_colaboradores()
        linha_sel.Add(self.cmb_colab, 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 5)

        lbl_mes = wx.StaticText(self, label="Mês:")
        lbl_mes.SetForegroundColour(wx.Colour(220, 220, 220))
        linha_sel.Add(lbl_mes, 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 5)

        from datetime import datetime
        mes_atual = datetime.now().month
        ano_atual = datetime.now().year

        self.spin_mes = wx.SpinCtrl(self, min=1, max=12, initial=mes_atual, size=(60, -1))
        linha_sel.Add(self.spin_mes, 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 5)

        lbl_ano = wx.StaticText(self, label="Ano:")
        lbl_ano.SetForegroundColour(wx.Colour(220, 220, 220))
        linha_sel.Add(lbl_ano, 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 5)

        self.spin_ano = wx.SpinCtrl(self, min=2000, max=2100, initial=ano_atual, size=(80, -1))
        linha_sel.Add(self.spin_ano, 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 5)

        # Tipo do contracheque: Mensal ou 13º
        lbl_tipo = wx.StaticText(self, label="Tipo:")
        lbl_tipo.SetForegroundColour(wx.Colour(220, 220, 220))
        linha_sel.Add(lbl_tipo, 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 5)

        self.choice_tipo = wx.Choice(self, choices=["Mensal", "13º"])
        self.choice_tipo.SetSelection(0)
        linha_sel.Add(self.choice_tipo, 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 5)

        # Parcela do 13º (mostrada apenas quando Tipo = 13º)
        self.lbl_parcela = wx.StaticText(self, label="Parcela:")
        self.lbl_parcela.SetForegroundColour(wx.Colour(220, 220, 220))
        linha_sel.Add(self.lbl_parcela, 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 5)

        self.choice_parcela = wx.Choice(self, choices=["1ª Parcela (Novembro)", "2ª Parcela (Dezembro)"])
        self.choice_parcela.SetSelection(0)
        linha_sel.Add(self.choice_parcela, 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 5)

        # Oculta por padrão os controles de parcela
        self.lbl_parcela.Hide()
        self.choice_parcela.Hide()

        # Bind do evento após criar os controles de parcela
        self.choice_tipo.Bind(wx.EVT_CHOICE, self.on_tipo_changed)
        sizer.Add(linha_sel, 0, wx.ALL, 5)

        # Botões
        linha_btns = wx.BoxSizer(wx.HORIZONTAL)
        self.btn_calcular = wx.Button(self, label="Calcular")
        self.btn_calcular.Bind(wx.EVT_BUTTON, self.on_calcular)
        linha_btns.Add(self.btn_calcular, 0, wx.ALL, 5)

        self.btn_ajustar = wx.Button(self, label="Ajustar Valores")
        self.btn_ajustar.Bind(wx.EVT_BUTTON, self.on_ajustar_contracheque)
        linha_btns.Add(self.btn_ajustar, 0, wx.ALL, 5)

        self.btn_exportar = wx.Button(self, label="Exportar PDF")
        self.btn_exportar.Bind(wx.EVT_BUTTON, self.on_exportar_contracheque_pdf)
        linha_btns.Add(self.btn_exportar, 0, wx.ALL, 5)

        # Botão para cadastrar férias
        self.btn_cadastrar_ferias = wx.Button(self, label="Cadastrar Férias")
        self.btn_cadastrar_ferias.Bind(wx.EVT_BUTTON, self.on_cadastrar_ferias)
        linha_btns.Add(self.btn_cadastrar_ferias, 0, wx.ALL, 5)

        sizer.Add(linha_btns, 0, wx.ALL, 5)

        # Resumo dos cálculos (painel à esquerda)
        content_sizer = wx.BoxSizer(wx.HORIZONTAL)

        self.resumo_panel = wx.Panel(self)
        self.resumo_panel.SetBackgroundColour(wx.Colour(60, 60, 60))
        resumo_box = wx.StaticBox(self.resumo_panel, label="Resumo")
        resumo_sizer = wx.StaticBoxSizer(resumo_box, wx.VERTICAL)

        self.lbl_resumo = wx.StaticText(self.resumo_panel, label="Selecione um colaborador e período, depois clique em Calcular.")
        self.lbl_resumo.SetForegroundColour(wx.Colour(200, 200, 200))
        resumo_sizer.Add(self.lbl_resumo, 0, wx.ALL, 8)

        self.resumo_panel.SetSizer(resumo_sizer)
        self.resumo_panel.SetMinSize((360, -1))
        content_sizer.Add(self.resumo_panel, 0, wx.EXPAND | wx.ALL, 5)

        # Notebook de histórico à direita
        self.hist_notebook = wx.Notebook(self)
        content_sizer.Add(self.hist_notebook, 1, wx.EXPAND | wx.ALL, 5)
        self.logger.debug("UI: notebook criado")

        # Aba Histórico
        hist_panel = wx.Panel(self.hist_notebook)
        hist_panel_sizer = wx.BoxSizer(wx.VERTICAL)

        filtros_sizer = wx.BoxSizer(wx.HORIZONTAL)
        filtros_sizer.Add(wx.StaticText(hist_panel, label="Setor:"), 0, wx.ALIGN_CENTER_VERTICAL | wx.ALL, 5)
        setores = sorted({c.get('setor', '') or '' for c in self.colaboradores})
        self.filtro_setor = wx.Choice(hist_panel, choices=["Todos"] + [s for s in setores if s])
        self.filtro_setor.SetSelection(0)
        self.filtro_setor.Bind(wx.EVT_CHOICE, self.on_atualizar_historico)
        filtros_sizer.Add(self.filtro_setor, 0, wx.ALL, 5)

        filtros_sizer.Add(wx.StaticText(hist_panel, label="Cargo:"), 0, wx.ALIGN_CENTER_VERTICAL | wx.ALL, 5)
        cargos = sorted({c.get('cargo', '') or '' for c in self.colaboradores})
        self.filtro_cargo = wx.Choice(hist_panel, choices=["Todos"] + [c for c in cargos if c])
        self.filtro_cargo.SetSelection(0)
        self.filtro_cargo.Bind(wx.EVT_CHOICE, self.on_atualizar_historico)
        filtros_sizer.Add(self.filtro_cargo, 0, wx.ALL, 5)

        filtros_sizer.Add(wx.StaticText(hist_panel, label="Buscar colaborador:"), 0, wx.ALIGN_CENTER_VERTICAL | wx.ALL, 5)
        self.search_colab = wx.SearchCtrl(hist_panel, style=wx.TE_PROCESS_ENTER)
        self.search_colab.Bind(wx.EVT_TEXT, self.on_atualizar_historico)
        filtros_sizer.Add(self.search_colab, 1, wx.EXPAND | wx.ALL, 5)

        hist_panel_sizer.Add(filtros_sizer, 0, wx.EXPAND | wx.ALL, 5)

        hist_box = wx.StaticBox(hist_panel, label="Histórico do Período")
        hist_sizer = wx.StaticBoxSizer(hist_box, wx.VERTICAL)

        self.list_historico = wx.ListCtrl(hist_panel, style=wx.LC_REPORT | wx.BORDER_SUNKEN)
        self.list_historico.InsertColumn(0, "Código", width=90)
        self.list_historico.InsertColumn(1, "Nome", width=200)
        self.list_historico.InsertColumn(2, "Bruto (R$)", width=110)
        self.list_historico.InsertColumn(3, "Descontos (R$)", width=130)
        self.list_historico.InsertColumn(4, "Líquido (R$)", width=110)
        self.list_historico.InsertColumn(5, "Overrides", width=100)
        self.list_historico.InsertColumn(6, "Arquivo", width=90)

        self.list_historico_imglist = wx.ImageList(16, 16)
        icon_ok = wx.ArtProvider.GetBitmap(wx.ART_NORMAL_FILE, wx.ART_OTHER, (16, 16))
        icon_missing = wx.ArtProvider.GetBitmap(wx.ART_MISSING_IMAGE, wx.ART_OTHER, (16, 16))
        self.icon_pdf_ok = self.list_historico_imglist.Add(icon_ok)
        self.icon_pdf_missing = self.list_historico_imglist.Add(icon_missing)
        self.list_historico.AssignImageList(self.list_historico_imglist, wx.IMAGE_LIST_SMALL)

        self.list_historico.Bind(wx.EVT_LIST_ITEM_ACTIVATED, self.on_editar_historico_item)

        hist_sizer.Add(self.list_historico, 1, wx.EXPAND | wx.ALL, 5)

        hist_btns = wx.BoxSizer(wx.HORIZONTAL)
        self.btn_abrir_pdf = wx.Button(hist_panel, label="Abrir PDF Selecionado")
        self.btn_abrir_pdf.Bind(wx.EVT_BUTTON, self.on_abrir_pdf)
        hist_btns.Add(self.btn_abrir_pdf, 0, wx.ALL, 5)

        self.btn_gerar_todos = wx.Button(hist_panel, label="Gerar Todos PDFs")
        self.btn_gerar_todos.Bind(wx.EVT_BUTTON, self.on_gerar_todos_contracheques)
        hist_btns.Add(self.btn_gerar_todos, 0, wx.ALL, 5)

        self.btn_atualizar_hist = wx.Button(hist_panel, label="Atualizar Histórico")
        self.btn_atualizar_hist.Bind(wx.EVT_BUTTON, self.on_atualizar_historico)
        hist_btns.Add(self.btn_atualizar_hist, 0, wx.ALL, 5)

        hist_sizer.Add(hist_btns, 0, wx.ALL, 5)
        hist_panel_sizer.Add(hist_sizer, 1, wx.EXPAND | wx.ALL, 5)

        hist_panel.SetSizer(hist_panel_sizer)
        self.hist_notebook.AddPage(hist_panel, "Histórico")
        self.logger.debug("UI: aba Histórico adicionada")

        # Aba Férias
        ferias_panel = wx.Panel(self.hist_notebook)
        ferias_panel_sizer = wx.BoxSizer(wx.VERTICAL)

        filtros_ferias = wx.BoxSizer(wx.HORIZONTAL)
        filtros_ferias.Add(wx.StaticText(ferias_panel, label="Buscar nome:"), 0, wx.ALIGN_CENTER_VERTICAL | wx.ALL, 5)
        self.ferias_search_nome = wx.SearchCtrl(ferias_panel, style=wx.TE_PROCESS_ENTER)
        self.ferias_search_nome.Bind(wx.EVT_TEXT, self.on_atualizar_ferias)
        filtros_ferias.Add(self.ferias_search_nome, 1, wx.EXPAND | wx.ALL, 5)

        filtros_ferias.Add(wx.StaticText(ferias_panel, label="Código:"), 0, wx.ALIGN_CENTER_VERTICAL | wx.ALL, 5)
        self.ferias_search_codigo = wx.SearchCtrl(ferias_panel, style=wx.TE_PROCESS_ENTER)
        self.ferias_search_codigo.Bind(wx.EVT_TEXT, self.on_atualizar_ferias)
        filtros_ferias.Add(self.ferias_search_codigo, 0, wx.EXPAND | wx.ALL, 5)

        filtros_ferias.Add(wx.StaticText(ferias_panel, label="Ano de início:"), 0, wx.ALIGN_CENTER_VERTICAL | wx.ALL, 5)
        self.ferias_ano_choice = wx.Choice(ferias_panel, choices=["Todos"])
        self.ferias_ano_choice.Bind(wx.EVT_CHOICE, self.on_atualizar_ferias)
        filtros_ferias.Add(self.ferias_ano_choice, 0, wx.ALL, 5)

        ferias_panel_sizer.Add(filtros_ferias, 0, wx.EXPAND | wx.ALL, 5)

        self.list_ferias = wx.ListCtrl(ferias_panel, style=wx.LC_REPORT | wx.BORDER_SUNKEN)
        self.list_ferias.InsertColumn(0, "Código", width=90)
        self.list_ferias.InsertColumn(1, "Nome", width=200)
        self.list_ferias.InsertColumn(2, "Início", width=100)
        self.list_ferias.InsertColumn(3, "Fim", width=100)
        self.list_ferias.InsertColumn(4, "Aquisição", width=160)

        ferias_panel_sizer.Add(self.list_ferias, 1, wx.EXPAND | wx.ALL, 5)
        ferias_panel.SetSizer(ferias_panel_sizer)

        self.hist_notebook.AddPage(ferias_panel, "Férias")
        self.logger.debug("UI: aba Férias adicionada")

        # Pré-carregamento da aba Férias
        try:
            self.atualizar_anos_ferias()
            self.atualizar_lista_ferias()
            self.logger.debug("UI: férias inicializadas")
        except Exception as e:
            self.logger.exception("Erro ao atualizar aba Férias no primeiro carregamento")

        # Atualizar histórico ao trocar mês/ano
        self.spin_mes.Bind(wx.EVT_SPINCTRL, self.on_atualizar_historico)
        self.spin_ano.Bind(wx.EVT_SPINCTRL, self.on_atualizar_historico)

        # Primeiro carregamento do histórico
        self._hist_items = []  # (codigo, ano, mes)
        self.atualizar_lista_historico()
        self.logger.debug("UI: histórico inicial atualizado")

        # Finalização
        sizer.Add(content_sizer, 1, wx.EXPAND | wx.ALL, 5)
        self.SetSizer(sizer)
        self.Layout()
        self.logger.debug("UI: SetSizer/Layout finalizados")

        # Relatório diagnóstico
        try:
            self.gerar_relatorio_diagnostico()
            self.logger.info("Diagnóstico gerado")
        except Exception:
            self.logger.exception("Erro ao gerar relatório diagnóstico")

    def _get_ferias_percentual(self):
        import json
        try:
            with open('data/configuracoes.json', 'r', encoding='utf-8') as f:
                cfg = json.load(f)
            pct_str = str(cfg.get('ferias', {}).get('percentual', '33.33')).replace(',', '.')
            val = (Decimal(pct_str) / Decimal('100')).quantize(Decimal('0.0001'))
            if hasattr(self, 'logger'):
                self.logger.debug(f"Percentual de férias lido: {val}")
            return val
        except Exception as e:
            if hasattr(self, 'logger'):
                self.logger.exception("Erro ao ler percentual de férias, usando default")
            return (Decimal('33.33') / Decimal('100')).quantize(Decimal('0.0001'))
        
    def on_atualizar_ferias(self, event):
        # Atualiza a lista da aba Férias conforme filtros
        self.atualizar_lista_ferias()

    def atualizar_anos_ferias(self):
        # Preenche o filtro de anos com base nas férias cadastradas
        try:
            ferias = self.carregar_ferias()
        except Exception:
            ferias = {}
        anos = set()
        from datetime import datetime
        for regs in ferias.values():
            for reg in regs:
                inicio = reg.get('inicio', '')
                try:
                    dt = datetime.strptime(inicio, "%d/%m/%Y")
                    anos.add(dt.year)
                except Exception:
                    continue
        anos_list = sorted(anos)
        try:
            self.ferias_ano_choice.Clear()
            self.ferias_ano_choice.Append("Todos")
            for a in anos_list:
                self.ferias_ano_choice.Append(str(a))
            self.ferias_ano_choice.SetSelection(0)
        except Exception:
            pass

    def atualizar_lista_ferias(self):
        # Lista todas as férias cadastradas aplicando filtros de nome, código e ano de início
        try:
            if hasattr(self, 'logger'):
                self.logger.debug("Atualizando lista de férias (sem reconstruir UI)")
            self.list_ferias.DeleteAllItems()
        except Exception:
            return

        try:
            ferias = self.carregar_ferias()
        except Exception:
            if hasattr(self, 'logger'):
                self.logger.exception("Erro ao carregar ferias.json")
            ferias = {}

        nome_query = (self.ferias_search_nome.GetValue().strip().lower()
                      if hasattr(self, 'ferias_search_nome') else "")
        codigo_query = (self.ferias_search_codigo.GetValue().strip()
                        if hasattr(self, 'ferias_search_codigo') else "")
        ano_sel = (self.ferias_ano_choice.GetStringSelection()
                   if hasattr(self, 'ferias_ano_choice') else "Todos")

        # Índice de colaboradores por código
        colabs_por_codigo = {}
        for c in self.colaboradores:
            codigo = c.get('codigo') or c.get('matricula') or c.get('id')
            if codigo:
                colabs_por_codigo[str(codigo)] = c

        from datetime import datetime

        for codigo, regs in ferias.items():
            codigo_str = str(codigo)
            if codigo_query and codigo_query not in codigo_str:
                continue

            colab = colabs_por_codigo.get(codigo_str)
            nome = colab.get('nome', '') if colab else ''
            if nome_query and nome_query not in nome.lower():
                continue

            for reg in regs:
                inicio = reg.get('inicio', '') or ''
                ano_inicio = None
                try:
                    dt = datetime.strptime(inicio, "%d/%m/%Y")
                    ano_inicio = dt.year
                except Exception:
                    ano_inicio = None

                if ano_sel != "Todos":
                    try:
                        if ano_inicio != int(ano_sel):
                            continue
                    except Exception:
                        continue

                idx = self.list_ferias.InsertItem(self.list_ferias.GetItemCount(), codigo_str)
                self.list_ferias.SetItem(idx, 1, nome or "(desconhecido)")
                self.list_ferias.SetItem(idx, 2, inicio)
                self.list_ferias.SetItem(idx, 3, reg.get('fim', '') or '')
                aq_ini = reg.get('aquisicao_inicio', '') or ''
                aq_fim = reg.get('aquisicao_fim', '') or ''
                self.list_ferias.SetItem(idx, 4, f"{aq_ini} - {aq_fim}".strip(" -"))

        if hasattr(self, 'logger'):
            self.logger.debug(f"Lista de férias atualizada: {self.list_ferias.GetItemCount()} itens")

    def ferias_path(self):
        import os
        return os.path.join('data', 'ferias.json')

    def carregar_ferias(self):
        import os, json
        path = self.ferias_path()
        if not os.path.exists(path):
            return {}
        try:
            with open(path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception:
            return {}

    def salvar_ferias(self, ferias):
        import os, json
        path = self.ferias_path()
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(ferias, f, indent=2, ensure_ascii=False)

    def registrar_ferias(self, codigo, inicio_str, aquisicao_inicio, aquisicao_fim):
        from datetime import datetime, timedelta
        # Calcula fim automaticamente (início + 29 dias → 30 dias corridos)
        dt = datetime.strptime(inicio_str, "%d/%m/%Y")
        fim_str = (dt + timedelta(days=29)).strftime("%d/%m/%Y")
        ferias = self.carregar_ferias()
        ferias.setdefault(str(codigo), [])
        ferias[str(codigo)].append({
            'inicio': inicio_str,
            'fim': fim_str,
            'aquisicao_inicio': aquisicao_inicio,
            'aquisicao_fim': aquisicao_fim
        })
        self.salvar_ferias(ferias)

    def obter_ferias_para_mes(self, codigo, ano, mes):
        """Retorna o registro de férias cujo mês/ano de início coincide com (ano, mes)."""
        from datetime import datetime
        ferias = self.carregar_ferias()
        for reg in ferias.get(str(codigo), []):
            try:
                dt = datetime.strptime(reg.get('inicio', ''), "%d/%m/%Y")
                if dt.year == int(ano) and dt.month == int(mes):
                    return reg
            except Exception:
                continue
        return None

    def _get_ferias_percentual(self):
        import json
        try:
            with open('data/configuracoes.json', 'r', encoding='utf-8') as f:
                cfg = json.load(f)
            pct_str = str(cfg.get('ferias', {}).get('percentual', '33.33')).replace(',', '.')
            return (Decimal(pct_str) / Decimal('100')).quantize(Decimal('0.0001'))
        except Exception:
            return (Decimal('33.33') / Decimal('100')).quantize(Decimal('0.0001'))

    def calcular_decimo_terceiro(self, colaborador, ano, parcela):
        """Calcula o 13º salário proporcional, com parcelamento (1ª/2ª parcela).

        Regra aplicada:
        - Total do 13º = salário base * (meses trabalhados no ano / 12)
        - 1ª parcela: 50% do total, sem INSS/IRRF
        - 2ª parcela: restante (50%), com INSS e IRRF calculados sobre o total do 13º
        """
        from datetime import datetime

        # Usa o salário base do ano de referência (salário mínimo do ano + % do cargo)
        try:
            salario_minimo_ano = Decimal('0.00')
            # Tenta obter do rh_regras_anuais.json
            if os.path.exists('data/rh_regras_anuais.json'):
                with open('data/rh_regras_anuais.json', 'r', encoding='utf-8') as f:
                    lista = json.load(f)
                for item in lista:
                    if str(item.get('ano')) == str(ano):
                        salario_minimo_ano = self._parse_decimal(item.get('salario_minimo', '0'))
                        break
            # Fallback para configuracoes.json caso não exista no rh_regras_anuais
            if salario_minimo_ano == Decimal('0.00'):
                with open('data/configuracoes.json', 'r', encoding='utf-8') as f:
                    cfg = json.load(f)
                salario_minimo_ano = self._parse_decimal(cfg.get('salario_minimo', '0'))
        except Exception:
            # Último fallback
            salario_minimo_ano = self._parse_decimal('1412,00')

        cargo_sel = (colaborador.get('cargo') or '').strip()
        percentual_cargo = None
        # Primeiro tenta mapa direto de percentuais por cargo
        try:
            with open('data/configuracoes.json', 'r', encoding='utf-8') as f:
                configuracoes = json.load(f)
            mapa = configuracoes.get('salario_por_cargo_percentuais', {})
            if mapa:
                pct = mapa.get(cargo_sel)
                if pct is not None and str(pct).strip():
                    percentual_cargo = Decimal(str(pct).replace(',', '.'))
        except Exception:
            pass
        # Depois tenta lista de objetos com campo "Percentual do SM (%)"
        if percentual_cargo is None:
            try:
                salario_por_cargo = configuracoes.get('salario_por_cargo', [])
                for item in salario_por_cargo:
                    if isinstance(item, dict) and (item.get('cargo') == cargo_sel or item.get('Cargo') == cargo_sel):
                        pct_str = item.get('percentual_do_sm_(%)', item.get('Percentual do SM (%)', ''))
                        if pct_str:
                            percentual_cargo = Decimal(str(pct_str).replace('%', '').replace(',', '.'))
                            break
            except Exception:
                pass
        # Padrões de segurança
        if percentual_cargo is None:
            percentuais_padrao = {
                'Diretor': Decimal('300.00'),
                'Líder': Decimal('350.00'),
                'Assistente de Diretoria': Decimal('150.00'),
                'Colaborador': Decimal('100.00')
            }
            percentual_cargo = percentuais_padrao.get(cargo_sel, Decimal('100.00'))

        # Salário base do ano de referência
        salario_base = (salario_minimo_ano * percentual_cargo / Decimal('100')).quantize(Decimal('0.01'))

        meses_trabalhados = 12
        data_adm_str = colaborador.get('data_admissao', '')
        if data_adm_str and len(data_adm_str) == 10:
            try:
                adm_dt = datetime.strptime(data_adm_str, "%d/%m/%Y")
                if adm_dt.year == ano:
                    meses_trabalhados = max(0, 12 - adm_dt.month + 1)
            except Exception:
                pass

        decimo_total = (salario_base * Decimal(meses_trabalhados) / Decimal(12)).quantize(Decimal('0.01'))
        primeira_parcela_valor = (decimo_total / Decimal(2)).quantize(Decimal('0.01'))
        dependentes = int(colaborador.get('dependentes', 0) or 0)

        # Usa INSS/IRRF/FGTS do ano, se existir em rh_regras_anuais.json
        faixas_inss_minmax = []
        faixas_irrf = []
        fgts_aliq = Decimal('0.08')
        ded_dep = self.tabelas['irrf']['deducao_dependente'] if hasattr(self, 'tabelas') else Decimal('189.59')
        try:
            if os.path.exists('data/rh_regras_anuais.json'):
                with open('data/rh_regras_anuais.json', 'r', encoding='utf-8') as f:
                    lista = json.load(f)
                for item in lista:
                    if str(item.get('ano')) == str(ano):
                        faixas_inss_minmax = item.get('inss_faixas', []) or []
                        faixas_irrf = item.get('irrf_faixas', []) or []
                        fgts_aliq = Decimal(str(item.get('fgts_aliquota', '8.0')).replace(',', '.')) / Decimal('100')
                        break
        except Exception:
            pass

        if faixas_inss_minmax:
            desconto_inss_total = self.calcular_inss_com_faixas_minmax(decimo_total, faixas_inss_minmax)
        else:
            desconto_inss_total = self.calcular_inss(decimo_total)

        if faixas_irrf:
            desconto_irrf_total = self.calcular_irrf_com_faixas_minmax(decimo_total - desconto_inss_total, dependentes, faixas_irrf, ded_dep)
        else:
            desconto_irrf_total = self.calcular_irrf(decimo_total - desconto_inss_total, dependentes)

        if parcela == 1:
            salario_bruto = primeira_parcela_valor
            desconto_inss = Decimal('0.00')
            desconto_irrf = Decimal('0.00')
            total_descontos = Decimal('0.00')
            salario_liquido = salario_bruto
            mes_pagamento = 11
        else:
            segunda_parcela_bruto = (decimo_total - primeira_parcela_valor).quantize(Decimal('0.01'))
            salario_bruto = segunda_parcela_bruto
            desconto_inss = desconto_inss_total
            desconto_irrf = desconto_irrf_total
            total_descontos = (desconto_inss + desconto_irrf).quantize(Decimal('0.01'))
            salario_liquido = (salario_bruto - total_descontos).quantize(Decimal('0.01'))
            mes_pagamento = 12

        fgts_valor = (decimo_total * fgts_aliq).quantize(Decimal('0.01'))
        base_previdencia = decimo_total
        base_ir = (decimo_total - desconto_inss_total).quantize(Decimal('0.01'))

        calculos = {
            'tipo': '13º',
            'parcela': parcela,
            'nome': colaborador.get('nome'),
            'codigo': colaborador.get('codigo'),
            'cargo': colaborador.get('cargo'),
            'setor': colaborador.get('setor'),
            'ano': ano,
            'mes': mes_pagamento,  # novembro ou dezembro
            'competencia_label': f"13º - {'1ª Parcela' if parcela == 1 else '2ª Parcela'}",
            # Identificação
            'cpf': colaborador.get('cpf', ''),
            'nit': colaborador.get('nit', ''),
            'rg': colaborador.get('rg', ''),
            'orgao_expedidor': colaborador.get('orgao_expedidor', ''),
            'carga_horaria_mes': '—',
            # Valores
            'decimo_total': decimo_total,
            'salario_bruto': salario_bruto,
            'desconto_inss': desconto_inss,
            'desconto_irrf': desconto_irrf,
            'total_descontos': total_descontos,
            'salario_liquido': salario_liquido,
            'base_previdencia': base_previdencia,
            'base_ir': base_ir,
            'fgts_valor': fgts_valor,
            # Informação complementar para tabela
            'meses_trabalhados_ano': meses_trabalhados,
            # Percentuais para informação
            'pct_insalubridade': Decimal('0.00'),
            'pct_periculosidade': Decimal('0.00'),
        }
        return calculos

    # Utilitários internos
    def _carregar_colaboradores(self):
        import json, os
        caminho = os.path.join('data', 'colaboradores.json')
        try:
            with open(caminho, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            wx.MessageBox(f"Erro ao carregar colaboradores: {e}", "Erro", wx.OK | wx.ICON_ERROR)
            return []

    def _is_colaborador_ativo(self, colaborador):
        ativo = colaborador.get('ativo', None)
        status = colaborador.get('status', None)
        if isinstance(ativo, bool):
            return ativo
        if isinstance(status, str):
            return status.strip().lower() == 'ativo'
        return True

    def _popular_colaboradores(self):
        # Exibe "NOME (CODIGO)" no combo
        nomes = [f"{c['nome']} ({c.get('codigo','')})" for c in self.colaboradores]
        self.cmb_colab.Set(nomes)
        # Seleciona automático o usuário logado se existir
        nome_logado = self.colaborador_data.get('nome')
        if nome_logado:
            for i, c in enumerate(self.colaboradores):
                if c['nome'] == nome_logado:
                    self.cmb_colab.SetSelection(i)
                    break

    def _parse_decimal(self, valor):
        # Aceita formatos como "R$ 4.554,00" ou "550.00"
        if isinstance(valor, (int, float, Decimal)):
            return Decimal(str(valor)).quantize(Decimal('0.01'))
        s = str(valor).strip()
        s = s.replace('R$', '').replace(' ', '').replace('.', '').replace(',', '.')
        try:
            return Decimal(s).quantize(Decimal('0.01'))
        except Exception:
            return Decimal('0.00')

    def _get_colaborador_selecionado(self):
        idx = self.cmb_colab.GetSelection()
        if idx < 0 or idx >= len(self.colaboradores):
            return None
        return self.colaboradores[idx]

    def _get_periodo(self):
        mes = int(self.spin_mes.GetValue())
        ano = int(self.spin_ano.GetValue())
        return ano, mes

    # Cálculo
    def calcular_salario_colaborador(self, colaborador, ano, mes):
        from models.ponto_eletronico import PontoEletronico
        ponto = PontoEletronico()
        dados_ponto = ponto.calcular_horas_mes(colaborador.get('codigo'), ano, mes)

        horas_esperadas = dados_ponto.get('horas_esperadas', Decimal('0'))
        total_horas = dados_ponto.get('total_horas', Decimal('0'))
        extras = dados_ponto.get('extras_mes', Decimal('0'))
        deficit = dados_ponto.get('deficit_mes', Decimal('0'))
        dias_uteis = dados_ponto.get('dias_uteis_mes', 0)

        # Carregar regras anuais do ano selecionado
        regras = {}
        try:
            if os.path.exists('data/rh_regras_anuais.json'):
                with open('data/rh_regras_anuais.json', 'r', encoding='utf-8') as f:
                    lista = json.load(f)
                for item in lista:
                    if str(item.get('ano')) == str(ano):
                        regras = item
                        break
        except Exception:
            regras = {}

        # NOVO: calcular salário base pelo salário mínimo do ano e percentual do cargo
        try:
            salario_minimo_ano = self._parse_decimal(regras.get('salario_minimo', '0'))
            if salario_minimo_ano == Decimal('0.00'):
                with open('data/configuracoes.json', 'r', encoding='utf-8') as f:
                    cfg = json.load(f)
                salario_minimo_ano = self._parse_decimal(cfg.get('salario_minimo', '0'))
        except Exception:
            salario_minimo_ano = self._parse_decimal('1412,00')

        cargo_sel = (colaborador.get('cargo') or '').strip()
        percentual_cargo = None
        try:
            with open('data/configuracoes.json', 'r', encoding='utf-8') as f:
                configuracoes = json.load(f)
            mapa = configuracoes.get('salario_por_cargo_percentuais', {})
            if mapa:
                pct = mapa.get(cargo_sel)
                if pct is not None and str(pct).strip():
                    percentual_cargo = Decimal(str(pct).replace(',', '.'))
        except Exception:
            pass

        if percentual_cargo is None:
            try:
                salario_por_cargo = configuracoes.get('salario_por_cargo', [])
                for item in salario_por_cargo:
                    if isinstance(item, dict) and (item.get('cargo') == cargo_sel or item.get('Cargo') == cargo_sel):
                        pct_str = item.get('percentual_do_sm_(%)', item.get('Percentual do SM (%)', ''))
                        if pct_str:
                            percentual_cargo = Decimal(str(pct_str).replace('%', '').replace(',', '.'))
                            break
            except Exception:
                pass

        if percentual_cargo is None:
            percentuais_padrao = {
                'Diretor': Decimal('300.00'),
                'Líder': Decimal('350.00'),
                'Assistente de Diretoria': Decimal('150.00'),
                'Colaborador': Decimal('100.00')
            }
            percentual_cargo = percentuais_padrao.get(cargo_sel, Decimal('100.00'))

        salario_base = (salario_minimo_ano * percentual_cargo / Decimal('100')).quantize(Decimal('0.01'))

        # Recalcular valor-hora e valores derivados
        valor_hora = (salario_base / horas_esperadas) if horas_esperadas > 0 else (salario_base / Decimal('220'))
        valor_hora = valor_hora.quantize(Decimal('0.01'))

        # Proventos adicionais com base nas regras anuais
        dependentes = int(colaborador.get('dependentes', 0) or 0)
        salario_familia_valor = Decimal('0.00')
        try:
            limite_sf = Decimal(str(regras.get('salario_familia_limite', '1754.18')).replace(',', '.'))
            valor_dep_sf = Decimal(str(regras.get('salario_familia_valor', '62.04')).replace(',', '.'))
            if colaborador.get('salario_familia') and salario_base <= limite_sf and dependentes > 0:
                salario_familia_valor = (valor_dep_sf * Decimal(dependentes)).quantize(Decimal('0.01'))
        except Exception:
            salario_familia_valor = Decimal('0.00')

        # VT baseado nas regras anuais: passagens * valor_passagem * dias - desconto 6% do salário
        dias_uteis = dados_ponto.get('dias_uteis_mes', 22) or 22
        try:
            valor_passagem = Decimal(str(regras.get('vale_transporte', '4.60')).replace(',', '.'))
        except Exception:
            valor_passagem = Decimal('4.60')
        passagens = int(colaborador.get('vt_passagens', 0) or 0)
        valor_total_vt = (Decimal(passagens) * valor_passagem * Decimal(dias_uteis)).quantize(Decimal('0.01'))
        desconto_max_vt = (salario_base * Decimal('0.06')).quantize(Decimal('0.01'))
        vt_valor = (valor_total_vt - min(valor_total_vt, desconto_max_vt)).quantize(Decimal('0.01'))

        # VA baseado nas regras anuais: valor_diario * dias_uteis (se colaborador tem VA)
        try:
            valor_diario_va = Decimal(str(regras.get('vale_alimentacao', '25.00')).replace(',', '.'))
            va_valor = (valor_diario_va * Decimal(dias_uteis)).quantize(Decimal('0.01')) if colaborador.get('va') else Decimal('0.00')

            valor_horas_extras = (valor_hora * (extras if isinstance(extras, Decimal) else Decimal(str(extras)))).quantize(Decimal('0.01'))
            desconto_ausencias = (valor_hora * (deficit if isinstance(deficit, Decimal) else Decimal(str(deficit)))).quantize(Decimal('0.01'))

            # Calcular insalubridade e periculosidade como percentuais do salário base
            pct_insal = (self._parse_decimal(colaborador.get('insalubridade', '0')) / Decimal('100'))
            pct_peric = (self._parse_decimal(colaborador.get('periculosidade', '0')) / Decimal('100'))
            insalubridade = (salario_base * pct_insal).quantize(Decimal('0.01'))
            periculosidade = (salario_base * pct_peric).quantize(Decimal('0.01'))

            carga_horaria_mes = total_horas

            remuneracao_incidente = (salario_base + valor_horas_extras + insalubridade + periculosidade).quantize(Decimal('0.01'))
        except Exception:
            valor_diario_va = Decimal('25.00')
            va_valor = (valor_diario_va * Decimal(dias_uteis)).quantize(Decimal('0.01')) if colaborador.get('va') else Decimal('0.00')

        # Insalubridade / Periculosidade como antes
        insalubridade = self._parse_decimal(colaborador.get('insalubridade', '0'))/10000 * salario_base
        periculosidade = self._parse_decimal(colaborador.get('periculosidade', '0'))/10000 * salario_base

        # Adicional de férias (1/3) deve ser lançado no mês anterior ao início das férias
        adicional_ferias_terco = Decimal('0.00')
        # Busca férias que começam no mês seguinte ao do contracheque atual
        proximo_mes = int(mes) + 1
        proximo_ano = int(ano)
        if proximo_mes > 12:
            proximo_mes = 1
            proximo_ano += 1

        ferias_reg = self.obter_ferias_para_mes(colaborador.get('codigo'), proximo_ano, proximo_mes)
        if ferias_reg:
            pct_ferias = self._get_ferias_percentual()  # default 33,33%
            adicional_ferias_terco = (salario_base * pct_ferias).quantize(Decimal('0.01'))

        # NOVO: Salário Férias (100%) pago no mês anterior ao início das férias; integra a base de INSS/IRRF/FGTS sem ser reduzido por faltas
        salario_ferias_valor = Decimal('0.00')
        if ferias_reg:
            salario_ferias_valor = salario_base.quantize(Decimal('0.01'))

        # Base de remuneração para exibição/bruto (não subtrai faltas aqui)
        remuneracao_incidente = (salario_base + valor_horas_extras + insalubridade + periculosidade + adicional_ferias_terco).quantize(Decimal('0.01'))

        # Base de contribuição: remuneração incidente menos atrasos/faltas (mínimo zero)
        # Inclui o Salário Férias na base (não reduzido por desconto_ausencias)
        base_contribuicao = (remuneracao_incidente - desconto_ausencias + salario_ferias_valor).quantize(Decimal('0.01'))
        if base_contribuicao < Decimal('0.00'):
            base_contribuicao = Decimal('0.00')

        # INSS por faixas (min/max) do ano, se disponível; senão, padrão
        faixas_inss_minmax = regras.get('inss_faixas', []) or []
        if faixas_inss_minmax:
            desconto_inss = self.calcular_inss_com_faixas_minmax(
                base_contribuicao, faixas_inss_minmax
            )
        else:
            desconto_inss = self.calcular_inss(base_contribuicao)

        dependentes = int(colaborador.get('dependentes', 0) or 0)
        # IRRF por faixas (min/max/redutor) se disponível
        faixas_irrf = regras.get('irrf_faixas', []) or []
        ded_dep = self.tabelas['irrf']['deducao_dependente'] if hasattr(self, 'tabelas') else Decimal('189.59')
        if faixas_irrf:
            desconto_irrf = self.calcular_irrf_com_faixas_minmax(
                base_contribuicao - desconto_inss, dependentes, faixas_irrf, ded_dep
            )
        else:
            desconto_irrf = self.calcular_irrf(base_contribuicao - desconto_inss, dependentes)

        # Descontos
        pensao_alimenticia = self._parse_decimal(colaborador.get('pensao_alimenticia', '0'))/100

        # Salário Férias já definido anteriormente e incluído na base de INSS/IRRF/FGTS
        salario_bruto = (remuneracao_incidente + salario_familia_valor + va_valor + salario_ferias_valor).quantize(Decimal('0.01'))
        descontos = (desconto_inss + desconto_irrf + pensao_alimenticia + desconto_ausencias + vt_valor).quantize(Decimal('0.01'))
        salario_liquido = (salario_bruto - descontos).quantize(Decimal('0.01'))

        calculos = {
            'nome': colaborador.get('nome'),
            'codigo': colaborador.get('codigo'),
            'cargo': colaborador.get('cargo'),
            'setor': colaborador.get('setor'),
            'ano': ano,
            'mes': mes,
            'salario_base': salario_base,
            'valor_horas_extras': valor_horas_extras,
            'insalubridade': insalubridade,
            'periculosidade': periculosidade,
            # NOVO: adicional de férias
            'adicional_ferias_terco': adicional_ferias_terco,
            # NOVO: salário férias (100%)
            'salario_ferias_valor': salario_ferias_valor,
            'salario_familia_valor': salario_familia_valor,
            'vt_valor': vt_valor,
            'va_valor': va_valor,
            'desconto_inss': desconto_inss,
            'desconto_irrf': desconto_irrf,
            'pensao_alimenticia': pensao_alimenticia,
            'desconto_ausencias': desconto_ausencias,
            'salario_bruto': salario_bruto,
            'total_descontos': descontos,
            'salario_liquido': salario_liquido,
            'horas_esperadas': horas_esperadas,
            'total_horas': total_horas,
            'extras_mes': extras,
            'deficit_mes': deficit,
            'dias_uteis_mes': dias_uteis,
            # Campos novos para o PDF:
            'cpf': colaborador.get('cpf', ''),
            'nit': colaborador.get('nit', ''),
            'rg': colaborador.get('rg', ''),
            'orgao_expedidor': colaborador.get('orgao_expedidor', ''),
            'carga_horaria_mes': carga_horaria_mes,
            'base_previdencia': base_contribuicao,
            'base_ir': (base_contribuicao - desconto_inss - Decimal(dependentes) * ded_dep).quantize(Decimal('0.01')),
            'fgts_valor': (base_contribuicao * (Decimal(str(regras.get('fgts_aliquota', '8.0')).replace(',', '.')) / Decimal('100'))).quantize(Decimal('0.01')),
            'pct_insalubridade': (self._parse_decimal(colaborador.get('insalubridade', '0'))/100),
            'pct_periculosidade': (self._parse_decimal(colaborador.get('periculosidade', '0'))/100),
            'dependentes': dependentes,
            # Informações de férias para o PDF (apontam para as férias que iniciam no mês seguinte)
            'ferias_inicio': ferias_reg.get('inicio') if ferias_reg else '',
            'ferias_fim': ferias_reg.get('fim') if ferias_reg else '',
            'ferias_aquisicao_inicio': ferias_reg.get('aquisicao_inicio') if ferias_reg else '',
            'ferias_aquisicao_fim': ferias_reg.get('aquisicao_fim') if ferias_reg else '',
        }

        # Aplicar overrides caso existam
        overrides = self.obter_overrides(colaborador.get('codigo'), ano, mes)
        if overrides:
            for k, v in overrides.items():
                if v is not None and k in calculos:
                    calculos[k] = self._parse_decimal(v) if isinstance(v, str) else v

            # Recalcular bruto/descontos/líquido após overrides
            salario_bruto = (calculos['salario_base'] + calculos['valor_horas_extras'] +
                             calculos['insalubridade'] + calculos['periculosidade'] +
                             calculos['salario_familia_valor'] + calculos['va_valor'] +
                             calculos.get('adicional_ferias_terco', Decimal('0.00')) +
                             calculos.get('salario_ferias_valor', Decimal('0.00'))).quantize(Decimal('0.01'))
            descontos = (calculos['desconto_inss'] + calculos['desconto_irrf'] +
                         calculos['pensao_alimenticia'] + calculos['desconto_ausencias'] +
                         calculos['vt_valor']).quantize(Decimal('0.01'))
            calculos['salario_bruto'] = salario_bruto
            calculos['total_descontos'] = descontos
            calculos['salario_liquido'] = (salario_bruto - descontos).quantize(Decimal('0.01'))

        return calculos

    # Eventos
    def on_tipo_changed(self, event):
        """Mostra/oculta a escolha de parcela conforme o tipo (Mensal vs 13º)."""
        is_decimo = self.choice_tipo.GetStringSelection() == "13º"
        self.lbl_parcela.Show(is_decimo)
        self.choice_parcela.Show(is_decimo)
        self.Layout()
        # Atualiza o histórico conforme o tipo selecionado
        self.atualizar_lista_historico()

    def on_calcular(self, event):
        colaborador = self._get_colaborador_selecionado()
        if not colaborador:
            wx.MessageBox("Selecione um colaborador.", "Atenção", wx.OK | wx.ICON_WARNING)
            return
        ano, mes = self._get_periodo()

        # Decide entre cálculo mensal e 13º
        is_decimo = self.choice_tipo.GetStringSelection() == "13º"
        if is_decimo:
            parcela_str = self.choice_parcela.GetStringSelection()
            parcela = 1 if "1ª" in parcela_str else 2
            calculos = self.calcular_decimo_terceiro(colaborador, ano, parcela)
        else:
            calculos = self.calcular_salario_colaborador(colaborador, ano, mes)

        self.calculos_atual = calculos

        if is_decimo:
            resumo = (
                f"13º Salário - {calculos['competencia_label']}\n"
                f"Colaborador: {calculos['nome']} ({calculos['codigo']})\n"
                f"Meses trabalhados (ano): {calculos['meses_trabalhados_ano']}\n\n"
                f"13º Total: R$ {calculos['decimo_total']:.2f}\n"
                f"Bruto (parcela): R$ {calculos['salario_bruto']:.2f}\n"
                f"INSS (parcela): R$ {calculos['desconto_inss']:.2f}\n"
                f"IRRF (parcela): R$ {calculos['desconto_irrf']:.2f}\n"
                f"Total Descontos (parcela): R$ {calculos['total_descontos']:.2f}\n"
                f"Total Líquido (parcela): R$ {calculos['salario_liquido']:.2f}\n"
            )
        else:
            resumo = (
                f"Colaborador: {calculos['nome']} ({calculos['codigo']})\n"
                f"Período: {calculos['mes']:02d}/{calculos['ano']}\n"
                f"Dias úteis: {calculos['dias_uteis_mes']}\n"
                f"Dias de ponto esperadas: {calculos['horas_esperadas']}\n"
                f"Horas trabalhadas: {calculos['total_horas']:.2f}h, Extras: {calculos['extras_mes']:.2f}h, Déficit: {calculos['deficit_mes']:.2f}h\n\n"
                f"Salário Base: R$ {calculos['salario_base']:.2f}\n"
                f"Salário Férias: R$ {calculos['salario_ferias_valor']:.2f}\n"
                f"Horas Extras: R$ {calculos['valor_horas_extras']:.2f}\n"
                f"Vale Alimentação: R$ {calculos['va_valor']:.2f} | Vale Transporte: R$ {calculos['vt_valor']:.2f}\n"
                f"Desconto INSS: R$ {calculos['desconto_inss']:.2f} | Desconto IRRF: R$ {calculos['desconto_irrf']:.2f}\n"
                f"Pensão Alimentícia: R$ {calculos['pensao_alimenticia']:.2f}\n"
                f"Atrasos/Faltas: R$ {calculos['desconto_ausencias']:.2f}\n\n"
                f"Salário Bruto: R$ {calculos['salario_bruto']:.2f}\n"
                f"Total Descontos: R$ {calculos['total_descontos']:.2f}\n"
                f"Salário Líquido: R$ {calculos['salario_liquido']:.2f}\n"
            )
        self.lbl_resumo.SetLabel(resumo)
        self.lbl_resumo.Wrap(340)
        if hasattr(self, 'resumo_panel'):
            self.resumo_panel.Layout()
        self.Layout()

    def on_ajustar_contracheque(self, event):
        if not self.calculos_atual:
            wx.MessageBox("Calcule primeiro para ajustar valores.", "Atenção", wx.OK | wx.ICON_INFORMATION)
            return
        dlg = AjusteContrachequeDialog(self, self.calculos_atual)
        if dlg.ShowModal() == wx.ID_OK:
            overrides = dlg.get_overrides()
            self.salvar_contracheque_no_historico(
                self.calculos_atual['codigo'],
                self.calculos_atual['ano'],
                self.calculos_atual['mes'],
                overrides
            )
            # Recalcular com overrides aplicados
            colaborador = self._get_colaborador_selecionado()
            ano, mes = self._get_periodo()
            self.calculos_atual = self.calcular_salario_colaborador(colaborador, ano, mes)
            self.on_calcular(None)
            # Atualiza histórico após ajuste
            self.atualizar_lista_historico()
        dlg.Destroy()

    def on_cadastrar_ferias(self, event):
        colab = self._get_colaborador_selecionado()
        if not colab:
            wx.MessageBox("Selecione um colaborador para cadastrar férias.", "Atenção", wx.OK | wx.ICON_WARNING)
            return
        dlg = CadastrarFeriasDialog(self, colab)
        if dlg.ShowModal() == wx.ID_OK:
            inicio_str, aq_ini, aq_fim = dlg.get_values()
            if not inicio_str:
                wx.MessageBox("Informe a data de início das férias.", "Atenção", wx.OK | wx.ICON_WARNING)
            else:
                try:
                    self.registrar_ferias(colab.get('codigo'), inicio_str, aq_ini, aq_fim)
                    wx.MessageBox("Férias cadastradas com sucesso.", "Sucesso", wx.OK | wx.ICON_INFORMATION)
                    # Recalcula e atualiza também a aba de Férias
                    try:
                        self.atualizar_anos_ferias()
                        self.atualizar_lista_ferias()
                    except Exception:
                        pass
                    # Opcional: recalcular se o mês selecionado coincidir
                    self.on_calcular(None)
                except Exception as e:
                    wx.MessageBox(f"Erro ao cadastrar férias: {e}", "Erro", wx.OK | wx.ICON_ERROR)
        dlg.Destroy()

    def on_exportar_contracheque_pdf(self, event):
        if not self.calculos_atual:
            wx.MessageBox("Calcule primeiro para exportar o contracheque.", "Atenção", wx.OK | wx.ICON_INFORMATION)
            return
        try:
            self.gerar_contracheque_pdf(self.calculos_atual)
            # Salvar overrides atuais no histórico para o mês, mesmo que não tenha ajustes
            self.salvar_contracheque_no_historico(
                self.calculos_atual['codigo'],
                self.calculos_atual['ano'],
                self.calculos_atual['mes'],
                {}  # sem novos overrides
            )
            # Atualiza histórico após exportar
            self.atualizar_lista_historico()
            wx.MessageBox("Contracheque exportado com sucesso.", "Sucesso", wx.OK | wx.ICON_INFORMATION)
        except Exception as e:
            wx.MessageBox(f"Erro ao gerar PDF: {e}", "Erro", wx.OK | wx.ICON_ERROR)

    # PDF
    def gerar_contracheque_pdf(self, calculos):
        try:
            from reportlab.lib.pagesizes import A4
            from reportlab.pdfgen import canvas as pdfcanvas
            from reportlab.lib.colors import black, HexColor
            from reportlab.lib.units import mm
            from reportlab.lib.utils import ImageReader
        except Exception:
            raise RuntimeError("Biblioteca reportlab não encontrada. Instale com: pip install reportlab")

        import os
        pasta = os.path.join('data', 'contracheques')
        os.makedirs(pasta, exist_ok=True)
        # Nome do arquivo: adiciona sufixo para 13º para evitar colisão
        if calculos.get('tipo') == '13º':
            parcela = calculos.get('parcela', 1)
            nome_arquivo = f"Contracheque_{calculos['codigo']}_{calculos['ano']}_{calculos['mes']:02d}_13P{parcela}.pdf"
        else:
            nome_arquivo = f"Contracheque_{calculos['codigo']}_{calculos['ano']}_{calculos['mes']:02d}.pdf"
        caminho_pdf = os.path.join(pasta, nome_arquivo)

        page_width, page_height = A4
        left_margin = 15 * mm
        right_margin = 15 * mm
        top_margin = 15 * mm
        bottom_margin = 15 * mm
        usable_width = page_width - left_margin - right_margin

        def fmt_currency(v):
            try:
                val = float(v)
                return f"R$ {val:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
            except Exception:
                return f"R$ {v}"

        # Mensagens por mês
        mensagens_mes = {
            1: "Janeiro Branco e Roxo - Comece o ano cuidando da mente e do corpo. Falar é o primeiro passo para cuidar de si.",
            2: "Fevereiro Roxo e Laranja - Lúpus, Alzheimer, Fibromialgia e Leucemia: Quem ama, cuida. A conscientização é o melhor remédio contra o preconceito e o esquecimento.",
            3: "Março Azul-Marinho - Câncer Colorretal: A prevenção salva vidas. Faça seus exames e incentive quem você ama a fazer o mesmo.",
            4: "Abril Azul e Verde - Autismo e Saúde do Cérebro: Respeito e compreensão constroem um mundo mais inclusivo e saudável.",
            5: "Maio Amarelo - Segurança no Trânsito: No trânsito, o cuidado salva vidas. Seja a mudança que o trânsito precisa.",
            6: "Junho Vermelho e Laranja - Doação de Sangue e Prevenção do Câncer de Mama: Doar sangue é doar vida. Prevenir é um ato de amor próprio.",
            7: "Julho Amarelo e Verde - Hepatites Virais e Câncer de Cabeça e Pescoço: Vacinar, prevenir e cuidar: três passos simples para viver com mais saúde.",
            8: "Agosto Dourado e Lilás - Aleitamento Materno e Combate à Violência contra a Mulher: Amamentar é um ato de amor. Respeitar e proteger mulheres também.",
            9: "Setembro Amarelo e Vermelho - Prevenção do Suicídio e Saúde do Coração: Ouvir pode salvar uma vida. Cuidar do coração é cuidar de quem você ama.",
            10: "Outubro Rosa e Laranja - Câncer de Mama e Câncer de Pele: A detecção precoce é a melhor proteção. Cuide-se, inspire outras pessoas a fazer o mesmo.",
            11: "Novembro Azul e Dourado - Câncer de Próstata e Câncer Infantojuvenil: Prevenir é um gesto de coragem. Valorize a saúde em todas as idades.",
            12: "Dezembro Vermelho e Laranja - AIDS e Câncer de Pele: Amor e proteção andam juntos: previna-se e cuide da sua pele.",
        }
        mensagem = mensagens_mes.get(calculos.get('mes', 0), "")

        # Percentuais efetivos de INSS e IRRF (para a coluna "Informação")
        base_prev = calculos.get('base_previdencia', Decimal('0'))
        inss_val = calculos.get('desconto_inss', Decimal('0'))
        pct_inss = (inss_val / base_prev * Decimal('100')).quantize(Decimal('0.01')) if base_prev else Decimal('0.00')

        base_ir = calculos.get('base_ir', Decimal('0'))
        irrf_val = calculos.get('desconto_irrf', Decimal('0'))
        pct_irrf = (irrf_val / base_ir * Decimal('100')).quantize(Decimal('0.01')) if base_ir else Decimal('0.00')

        # Preparar linhas 5 colunas (com regras de visibilidade e informações)
        if calculos.get('tipo') == '13º':
            competencia = calculos.get('competencia_label', f"13º / {calculos.get('ano', 0)}")

            proventos = [
                ("13º Salário", f"{calculos.get('meses_trabalhados_ano', 12)}/12", calculos.get('salario_bruto', 0)),
            ]

            descontos = []
            # INSS sempre aparece (com percentual efetivo), mesmo que 0% na 1ª parcela
            descontos.append(("INSS sobre 13º", f"{pct_inss}%", calculos.get('desconto_inss', 0)))
            # IRRF só aparece se houver desconto (>0)
            if irrf_val > 0:
                descontos.append(("IRRF sobre 13º", f"{pct_irrf}%", calculos.get('desconto_irrf', 0)))
        else:
            competencia = f"{calculos.get('mes', 0):02d}/{calculos.get('ano', 0)}"

            proventos = []
            proventos.append(("Salário Base", "Mensal", calculos.get('salario_base', 0)))
            
            # NOVO: Salário Férias (exibe apenas se > 0) — 100%
            if calculos.get('salario_ferias_valor', Decimal('0')) > 0:
                proventos.append(("Salário Férias", "100%", calculos.get('salario_ferias_valor', 0)))

            # NOVO: Adicional 1/3 Férias (exibe apenas se > 0)
            if calculos.get('adicional_ferias_terco', Decimal('0')) > 0:
                aq_ini = calculos.get('ferias_aquisicao_inicio', '')
                aq_fim = calculos.get('ferias_aquisicao_fim', '')
                info_label = f"{aq_ini} - {aq_fim}"
                proventos.append(("Adicional 1/3 Férias", info_label, calculos.get('adicional_ferias_terco', 0)))

            descontos = []
            
            # Horas Extras: só se houver valor
            if calculos.get('valor_horas_extras', Decimal('0')) > 0:
                proventos.append(("Horas Extras", f"{calculos.get('extras_mes', 0)} h", calculos.get('valor_horas_extras', 0)))

            # Insalubridade: só se houver valor (>0), informação com percentual
            if calculos.get('insalubridade', Decimal('0')) > 0:
                pct_insal_info = (calculos.get('pct_insalubridade', Decimal('0')) * Decimal('100')).quantize(Decimal('0.01'))
                proventos.append(("Insalubridade", f"{pct_insal_info}%", calculos.get('insalubridade', 0)))

            # Periculosidade: só se houver valor (>0), informação com percentual
            if calculos.get('periculosidade', Decimal('0')) > 0:
                pct_peric_info = (calculos.get('pct_periculosidade', Decimal('0')) * Decimal('100')).quantize(Decimal('0.01'))
                proventos.append(("Periculosidade", f"{pct_peric_info}%", calculos.get('periculosidade', 0)))

            # Salário Família: só se valor > 0, informação com dependentes
            if calculos.get('salario_familia_valor', Decimal('0')) > 0:
                dep = calculos.get('dependentes', 0)
                proventos.append(("Salário Família", f"{dep} dependente(s)", calculos.get('salario_familia_valor', 0)))

            # Vale Alimentação: só se valor > 0, informação com dias
            if calculos.get('va_valor', Decimal('0')) > 0:
                proventos.append(("Vale Alimentação", f"{calculos.get('dias_uteis_mes', 0)} dias", calculos.get('va_valor', 0)))

            # Vale Transporte: só se valor > 0
            if calculos.get('vt_valor', Decimal('0')) > 0:
                proventos.append(("Vale Transporte", "—", calculos.get('vt_valor', 0)))

            descontos = []
            # INSS sempre aparece, com percentual efetivo
            descontos.append(("INSS", f"{pct_inss}%", calculos.get('desconto_inss', 0)))
            # IRRF só aparece se houver desconto (>0), com percentual efetivo
            if irrf_val > 0:
                descontos.append(("IRRF", f"{pct_irrf}%", calculos.get('desconto_irrf', 0)))
            # Pensão Alimentícia: só se valor > 0
            if calculos.get('pensao_alimenticia', Decimal('0')) > 0:
                descontos.append(("Pensão Alimentícia", "—", calculos.get('pensao_alimenticia', 0)))
            # Atrasos/Faltas: só se valor > 0, informação com horas
            if calculos.get('desconto_ausencias', Decimal('0')) > 0:
                descontos.append(("Atrasos/Faltas", f"{calculos.get('deficit_mes', 0)} h", calculos.get('desconto_ausencias', 0)))

        # Unificar em linhas 5 colunas com colunas opostas em branco
        linhas = []
        for desc, info, valor in proventos:
            linhas.append((desc, info, competencia, valor, None))  # Descontos em branco
        for desc, info, valor in descontos:
            linhas.append((desc, info, competencia, None, valor))  # Vantagens em branco

        canv = pdfcanvas.Canvas(caminho_pdf, pagesize=A4)
        canv.setFillColor(black)
        canv.setStrokeColor(HexColor("#333333"))

        # Cabeçalho com imagem CC.png (mais acima, integrada ao cabeçalho)
        images_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "assets", "images")
        candidatos = ["Huargos-fundo.png", "Huargos-fundo.jpg", "Huargos-fundo1.jpg"]
        fundo = None
        for nome in candidatos:
            p = os.path.join(images_dir, nome)
            if os.path.exists(p):
                fundo = p
                break
        if fundo:
            canv.drawImage(fundo, 0, 0, width=page_width, height=page_height, preserveAspectRatio=False, mask='auto')

        logo_path = os.path.join('assets', 'images', 'CC.png')
        header_top = page_height - (6 * mm)  # aproxima do topo da página
        if os.path.exists(logo_path):
            try:
                img = ImageReader(logo_path)
                logo_w = 100 * mm  # maior que antes
                logo_h = 42 * mm
                x_logo = (page_width - logo_w)/4 - (12 * mm)  # centralizada
                y_logo = header_top - logo_h + (6 * mm)        # topo da logo ~6mm da borda superior
                canv.drawImage(img, x_logo, y_logo, width=logo_w, height=logo_h, preserveAspectRatio=True, mask='auto')
                title_y = y_logo - (5 * mm)        # título logo abaixo da imagem
            except Exception:
                title_y = header_top - (12 * mm)
        else:
            title_y = header_top - (12 * mm)

        # Título
        canv.setFont("Helvetica-Bold", 16)
        titulo = "CONTRACHEQUE - 13º" if calculos.get('tipo') == '13º' else "CONTRACHEQUE"
        canv.drawCentredString(page_width / 2, title_y, titulo)

        # Dados principais do colaborador (abaixo do título, com margem maior para evitar sobreposição)
        canv.setFont("Helvetica-Bold", 10)
        y_info = title_y - (14 * mm)
        canv.drawString(left_margin, y_info, f"Matrícula: {calculos.get('codigo', '')}               •               Competência: {competencia}")
        y_info -= 6 * mm
        canv.setFont("Helvetica", 10)
        canv.drawString(left_margin, y_info, f"Nome: {calculos.get('nome', '')}")
        y_info -= 6 * mm
        canv.drawString(left_margin, y_info, f"Setor: {calculos.get('setor', '')}               •               Cargo: {calculos.get('cargo', '')}")
        y_info -= 6 * mm
        canv.drawString(left_margin, y_info, f"CPF: {calculos.get('cpf', '')}               •               NIT: {calculos.get('nit', '')}")
        y_info -= 6 * mm
        canv.drawString(left_margin, y_info, f"RG: {calculos.get('rg', '')}               •               Órgão Emissor: {calculos.get('orgao_expedidor', '')}")    
        y_info -= 6 * mm
        canv.drawString(left_margin, y_info, f"Carga horária/mês: {calculos.get('carga_horaria_mes', 0)} h")

        # Separador
        canv.line(left_margin, y_info - 8 * mm, left_margin + usable_width, y_info - 8 * mm)

        # Tabela 5 colunas
        table_y = y_info - 14 * mm
        col_widths = [
            usable_width * 0.28,  # Descrição
            usable_width * 0.18,  # Informação
            usable_width * 0.14,  # Competência
            usable_width * 0.20,  # Vantagens
            usable_width * 0.20,  # Descontos
        ]
        col_x = [
            left_margin,
            left_margin + col_widths[0],
            left_margin + col_widths[0] + col_widths[1],
            left_margin + col_widths[0] + col_widths[1] + col_widths[2],
            left_margin + col_widths[0] + col_widths[1] + col_widths[2] + col_widths[3],
        ]
        row_h = 7 * mm

        # Cabeçalhos
        canv.setFont("Helvetica-Bold", 10)
        headers = ["Descrição", "Informação", "Competência", "Vantagens (R$)", "Descontos (R$)"]
        for i, h in enumerate(headers):
            canv.drawString(col_x[i] + 2 * mm, table_y + row_h, h)
        # Linha cabeçalho
        canv.line(left_margin, table_y + row_h - 2 * mm, left_margin + usable_width, table_y + row_h - 2 * mm)

        # Conteúdo
        canv.setFont("Helvetica", 9)
        y_row = table_y
        for desc, info, comp, vant, desc_val in linhas:
            # Checar overflow e quebrar página se necessário
            if y_row - row_h < bottom_margin + 45 * mm:
                # Renderizar totais antes de quebrar (para evitar perder contexto)
                break
            # Descrição
            canv.drawString(col_x[0] + 2 * mm, y_row, desc)
            # Informação
            canv.drawString(col_x[1] + 2 * mm, y_row, info)
            # Competência
            canv.drawString(col_x[2] + 2 * mm, y_row, comp)
            # Vantagens: somente se houver valor; caso contrário, coluna em branco
            if vant is not None:
                canv.drawRightString(col_x[3] + col_widths[3] - 2 * mm, y_row, fmt_currency(vant))
            # Descontos: somente se houver valor; caso contrário, coluna em branco
            if desc_val is not None:
                canv.drawRightString(col_x[4] + col_widths[4] - 2 * mm, y_row, fmt_currency(desc_val))
            # Linhas verticais leves
            canv.setLineWidth(0.6)
            for i in range(1, 5):
                canv.line(col_x[i], y_row - 2 * mm, col_x[i], y_row + row_h - 2 * mm)
            # Próxima linha
            y_row -= row_h

        # Moldura externa da tabela
        table_bottom = y_row + row_h - 2 * mm
        canv.roundRect(left_margin, table_bottom, usable_width, (table_y + row_h) - table_bottom, 4, stroke=1, fill=0)

        # Totais
        totals_y = table_bottom - 10 * mm
        canv.setFont("Helvetica-Bold", 11)
        canv.drawString(left_margin, totals_y, "Totais")
        canv.line(left_margin, totals_y - 2 * mm, left_margin + 25 * mm, totals_y - 2 * mm)
        totals_y -= 6 * mm
        canv.setFont("Helvetica", 10)
        canv.drawString(left_margin, totals_y, "Total Bruto")
        canv.drawRightString(left_margin + usable_width, totals_y, fmt_currency(calculos.get('salario_bruto', 0)))
        totals_y -= 5 * mm
        canv.drawString(left_margin, totals_y, "Total Descontos")
        canv.drawRightString(left_margin + usable_width, totals_y, fmt_currency(calculos.get('total_descontos', 0)))
        totals_y -= 5 * mm
        canv.setFont("Helvetica-Bold", 11)
        canv.drawString(left_margin, totals_y, "Total Líquido")
        canv.drawRightString(left_margin + usable_width, totals_y, fmt_currency(calculos.get('salario_liquido', 0)))

        # Bases e FGTS
        bases_y = totals_y - 10 * mm
        canv.setFont("Helvetica-Bold", 10)
        canv.drawString(left_margin, bases_y, "Bases e Encargos")
        canv.line(left_margin, bases_y - 2 * mm, left_margin + 40 * mm, bases_y - 2 * mm)
        bases_y -= 6 * mm
        canv.setFont("Helvetica", 10)
        canv.drawString(left_margin, bases_y, "Base IR")
        canv.drawRightString(left_margin + usable_width, bases_y, fmt_currency(calculos.get('base_ir', 0)))
        bases_y -= 5 * mm
        canv.drawString(left_margin, bases_y, "Base Previdência")
        canv.drawRightString(left_margin + usable_width, bases_y, fmt_currency(calculos.get('base_previdencia', 0)))
        bases_y -= 5 * mm
        canv.drawString(left_margin, bases_y, "FGTS (8%)")
        canv.drawRightString(left_margin + usable_width, bases_y, fmt_currency(calculos.get('fgts_valor', 0)))

        # Mensagem do mês (com quebra de linha respeitando margens)
        def draw_wrapped_text(canv, text, x, y, max_width, font_name, font_size, leading):
            words = str(text).split()
            line = ""
            canv.setFont(font_name, font_size)
            for w in words:
                candidate = (line + " " + w).strip()
                if canv.stringWidth(candidate, font_name, font_size) <= max_width:
                    line = candidate
                else:
                    if line:
                        canv.drawString(x, y, line)
                        y -= leading
                    line = w
            if line:
                canv.drawString(x, y, line)
            return y

        canv.setFont("Helvetica", 9)
        msg_y = bottom_margin + 20 * mm
        msg_text = f"{mensagem}"
        draw_wrapped_text(canv, msg_text, left_margin, msg_y, usable_width, "Helvetica", 9, 4.8 * mm)

        # Rodapé
        canv.setFont("Helvetica", 8)
        canv.drawRightString(left_margin + usable_width, bottom_margin - 2 * mm, f"Gerado por Tyrfing • {competencia}")
        canv.showPage()
        canv.save()
    # Histórico de ajustes
    def historico_path(self):
        import os
        return os.path.join('data', 'historico_pagamentos.json')

    def carregar_historico_pagamentos(self):
        import json, os
        caminho = self.historico_path()
        if not os.path.exists(caminho):
            return {}
        try:
            with open(caminho, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception:
            return {}

    def salvar_historico_pagamentos(self, historico):
        import json, os
        caminho = self.historico_path()
        os.makedirs(os.path.dirname(caminho), exist_ok=True)
        with open(caminho, 'w', encoding='utf-8') as f:
            json.dump(historico, f, indent=2, ensure_ascii=False)

    def salvar_contracheque_no_historico(self, codigo, ano, mes, overrides):
        historico = self.carregar_historico_pagamentos()
        str_ano = str(ano)
        str_mes = f"{mes:02d}"
        historico.setdefault(str_ano, {})
        historico[str_ano].setdefault(str_mes, {})
        hist_mes = historico[str_ano][str_mes]
        # salva apenas overrides não nulos
        limpos = {k: (str(v) if isinstance(v, Decimal) else v) for k, v in overrides.items() if v is not None}
        hist_mes[codigo] = {'overrides': limpos}
        self.salvar_historico_pagamentos(historico)

    def obter_overrides(self, codigo, ano, mes):
        historico = self.carregar_historico_pagamentos()
        str_ano = str(ano)
        str_mes = f"{mes:02d}"
        try:
            return historico[str_ano][str_mes][codigo].get('overrides', {})
        except Exception:
            return {}

    def _carregar_tabelas_inss_irrf(self):
        import json, os
        caminho = os.path.join('data', 'configuracoes.json')
        default_inss = {
            'faixas': [
                {'limite': Decimal('1412.00'), 'aliquota': Decimal('7.5')},
                {'limite': Decimal('2666.68'), 'aliquota': Decimal('9.0')},
                {'limite': Decimal('4000.03'), 'aliquota': Decimal('12.0')},
                {'limite': Decimal('7786.02'), 'aliquota': Decimal('14.0')},
            ]
        }
        default_irrf = {
            'faixas': [
                {'limite': Decimal('2112.00'), 'aliquota': Decimal('0.0'), 'deducao': Decimal('0.00')},
                {'limite': Decimal('2826.65'), 'aliquota': Decimal('7.5'), 'deducao': Decimal('158.40')},
                {'limite': Decimal('3751.05'), 'aliquota': Decimal('15.0'), 'deducao': Decimal('370.40')},
                {'limite': Decimal('4664.68'), 'aliquota': Decimal('22.5'), 'deducao': Decimal('651.73')},
                {'limite': Decimal('999999999'), 'aliquota': Decimal('27.5'), 'deducao': Decimal('884.96')},
            ],
            'deducao_dependente': Decimal('189.59')
        }
        try:
            with open(caminho, 'r', encoding='utf-8') as f:
                cfg = json.load(f)
            inss_cfg = cfg.get('inss', None)
            irrf_cfg = cfg.get('irrf', None)

            def to_decimal(x):
                return Decimal(str(x)) if not isinstance(x, Decimal) else x

            if inss_cfg and isinstance(inss_cfg, dict) and 'faixas' in inss_cfg:
                for faixa in inss_cfg['faixas']:
                    faixa['limite'] = to_decimal(faixa['limite'])
                    faixa['aliquota'] = to_decimal(faixa['aliquota'])
                inss = inss_cfg
            else:
                inss = default_inss

            if irrf_cfg and isinstance(irrf_cfg, dict) and 'faixas' in irrf_cfg:
                for faixa in irrf_cfg['faixas']:
                    faixa['limite'] = to_decimal(faixa['limite'])
                    faixa['aliquota'] = to_decimal(faixa['aliquota'])
                    faixa['deducao'] = to_decimal(faixa.get('deducao', '0'))
                irrf_cfg['deducao_dependente'] = to_decimal(irrf_cfg.get('deducao_dependente', default_irrf['deducao_dependente']))
                irrf = irrf_cfg
            else:
                irrf = default_irrf

            return {'inss': inss, 'irrf': irrf}
        except Exception:
            # Se der erro ao ler config, usa padrão
            return {'inss': default_inss, 'irrf': default_irrf}

    def calcular_inss(self, base):
        # Cálculo progressivo por faixas até o teto
        if base <= 0:
            return Decimal('0.00')
        faixas = self.tabelas['inss']['faixas']
        contribuicao = Decimal('0.00')
        acumulado = Decimal('0.00')
        for faixa in faixas:
            limite = faixa['limite']
            aliquota = faixa['aliquota'] / Decimal('100')
            if base > limite:
                parcela = limite - acumulado
            else:
                parcela = max(Decimal('0.00'), base - acumulado)
            contribuicao += (parcela * aliquota)
            if base <= limite:
                break
            acumulado = limite
        return contribuicao.quantize(Decimal('0.01'))

    # Novo: cálculo de INSS com faixas fornecidas
    def calcular_inss_com_faixas(self, base, faixas):
        if base <= 0 or not faixas:
            return Decimal('0.00')
        contribuicao = Decimal('0.00')
        acumulado = Decimal('0.00')
        for faixa in faixas:
            limite = Decimal(str(faixa['limite']))
            aliquota = Decimal(str(faixa['aliquota'])) / Decimal('100')
            if base > limite:
                parcela = limite - acumulado
            else:
                parcela = max(Decimal('0.00'), base - acumulado)
            contribuicao += (parcela * aliquota)
            if base <= limite:
                break
            acumulado = limite
        return contribuicao.quantize(Decimal('0.01'))

    # Novo: INSS por faixas com min/max (progressivo)
    def calcular_inss_com_faixas_minmax(self, base, faixas):
        if base <= 0 or not faixas:
            return Decimal('0.00')
        # Ordena por max crescente
        faixas_ord = sorted(faixas, key=lambda f: Decimal(str(f['max']).replace(',', '.')))
        contribuicao = Decimal('0.00')
        prev_max = Decimal('0.00')
        for f in faixas_ord:
            aliq = Decimal(str(f['aliquota']).replace(',', '.')) / Decimal('100')
            faixa_max = Decimal(str(f['max']).replace(',', '.'))
            # parcela incidente nesta faixa = min(base, faixa_max) - prev_max
            incidente = min(base, faixa_max) - prev_max
            if incidente > 0:
                contribuicao += (incidente * aliq)
            if base <= faixa_max:
                break
            prev_max = faixa_max
        return contribuicao.quantize(Decimal('0.01'))

    # Novo: IRRF por faixas com min/max/redutor (não progressivo, com dedução por dependentes)
    def calcular_irrf_com_faixas_minmax(self, base_pos_inss, dependentes, faixas, deducao_dependente):
        base = base_pos_inss - (Decimal(dependentes) * deducao_dependente)
        if base <= 0:
            return Decimal('0.00')
        # Seleciona a faixa onde base está entre [min, max]
        faixa_sel = None
        for f in faixas:
            minv = Decimal(str(f['min']).replace(',', '.'))
            maxv = Decimal(str(f['max']).replace(',', '.'))
            if base >= minv and base <= maxv:
                faixa_sel = f
                break
        if not faixa_sel:
            # Se não achar, usa a última (maior) faixa
            faixa_sel = sorted(faixas, key=lambda x: Decimal(str(x['max']).replace(',', '.')))[-1]
        aliq = Decimal(str(faixa_sel['aliquota']).replace(',', '.')) / Decimal('100')
        red = Decimal(str(faixa_sel.get('redutor', '0')).replace(',', '.'))
        imposto = (base * aliq) - red
        return max(Decimal('0.00'), imposto.quantize(Decimal('0.01')))

    def calcular_irrf(self, base_pos_inss, dependentes=0):
        # Base IRRF: remuneração incidente - INSS - dedução por dependentes
        faixas = self.tabelas['irrf']['faixas']
        ded_dep = self.tabelas['irrf']['deducao_dependente']
        base = base_pos_inss - (Decimal(dependentes) * ded_dep)
        if base <= 0:
            return Decimal('0.00')
        imposto = Decimal('0.00')
        for faixa in faixas:
            limite = faixa['limite']
            aliquota = faixa['aliquota'] / Decimal('100')
            deducao = faixa.get('deducao', Decimal('0.00'))
            if base <= limite:
                imposto = (base * aliquota) - deducao
                break
        return max(Decimal('0.00'), imposto.quantize(Decimal('0.01')))

    def on_atualizar_historico(self, event):
        # Atualiza a lista de histórico quando mês/ano mudam ou quando solicitado
        self.atualizar_lista_historico()

    def atualizar_lista_historico(self):
        # Lista os contracheques do período selecionado usando o histórico, aplica filtros e recalcula totais
        import os
        self.list_historico.DeleteAllItems()
        self._hist_items = []
        historico = self.carregar_historico_pagamentos()
        ano, mes_spin = self._get_periodo()
        str_ano = str(ano)

        # Ajusta o mês conforme tipo selecionado
        is_decimo = self.choice_tipo.GetStringSelection() == "13º"
        if is_decimo:
            parcela_str = self.choice_parcela.GetStringSelection()
            parcela = 1 if "1ª" in parcela_str else 2
            str_mes = "11" if parcela == 1 else "12"
        else:
            str_mes = f"{mes_spin:02d}"

        hist_mes = historico.get(str_ano, {}).get(str_mes, {})

        # Filtros atuais
        setor_sel = self.filtro_setor.GetStringSelection() if hasattr(self, 'filtro_setor') else "Todos"
        cargo_sel = self.filtro_cargo.GetStringSelection() if hasattr(self, 'filtro_cargo') else "Todos"
        busca = self.search_colab.GetValue().strip().lower() if hasattr(self, 'search_colab') else ""

        # Índice rápido de colaboradores por código
        colabs_por_codigo = {}
        for c in self.colaboradores:
            codigo = c.get('codigo') or c.get('matricula') or c.get('id')
            if codigo:
                colabs_por_codigo[str(codigo)] = c

        for codigo, dados in hist_mes.items():
            codigo_str = str(codigo)
            colab = colabs_por_codigo.get(codigo_str)

            # Aplicar filtros (se houver colaborador)
            if colab:
                if setor_sel != "Todos" and (colab.get('setor') or "") != setor_sel:
                    continue
                if cargo_sel != "Todos" and (colab.get('cargo') or "") != cargo_sel:
                    continue
                nome_ok = True
                if busca:
                    nome_ok = busca in (colab.get('nome', '').lower())
                if not nome_ok:
                    continue

                # Calcula conforme tipo selecionado
                if is_decimo:
                    calculos = self.calcular_decimo_terceiro(colab, ano, 1 if str_mes == "11" else 2)
                else:
                    calculos = self.calcular_salario_colaborador(colab, ano, int(str_mes))

                idx = self.list_historico.InsertItem(self.list_historico.GetItemCount(), codigo_str)

                # Ícone de arquivo
                pasta = os.path.join('data', 'contracheques')
                if is_decimo:
                    parcela_num = 1 if str_mes == "11" else 2
                    nome_arquivo = f"Contracheque_{codigo_str}_{ano}_{int(str_mes):02d}_13P{parcela_num}.pdf"
                else:
                    nome_arquivo = f"Contracheque_{codigo_str}_{ano}_{int(str_mes):02d}.pdf"
                caminho_pdf = os.path.join(pasta, nome_arquivo)
                existe_pdf = os.path.exists(caminho_pdf)
                self.list_historico.SetItemImage(idx, self.icon_pdf_ok if existe_pdf else self.icon_pdf_missing)

                self.list_historico.SetItem(idx, 1, calculos.get('nome', colab.get('nome', '')))
                self.list_historico.SetItem(idx, 2, f"{calculos.get('salario_bruto', Decimal('0.00')):.2f}")
                self.list_historico.SetItem(idx, 3, f"{calculos.get('total_descontos', Decimal('0.00')):.2f}")
                self.list_historico.SetItem(idx, 4, f"{calculos.get('salario_liquido', Decimal('0.00')):.2f}")
                self.list_historico.SetItem(idx, 5, "Sim" if dados.get('overrides') else "Não")
                self.list_historico.SetItem(idx, 6, "Sim" if existe_pdf else "Não")
                self._hist_items.append((codigo_str, ano, int(str_mes)))
            else:
                idx = self.list_historico.InsertItem(self.list_historico.GetItemCount(), codigo_str)
                self.list_historico.SetItemImage(idx, self.icon_pdf_missing)
                self.list_historico.SetItem(idx, 1, "(desconhecido)")
                self.list_historico.SetItem(idx, 5, "Sim" if dados.get('overrides') else "Não")
                self.list_historico.SetItem(idx, 6, "Não")
                self._hist_items.append((codigo_str, ano, int(str_mes)))

    def on_abrir_pdf(self, event):
        # Abre o PDF do item selecionado no histórico
        sel = self.list_historico.GetFirstSelected()
        if sel == -1:
            wx.MessageBox("Selecione uma linha do histórico.", "Atenção", wx.OK | wx.ICON_INFORMATION)
            return
        codigo, ano, mes = self._hist_items[sel]
        import os
        pasta = os.path.join('data', 'contracheques')

        # Usa nome conforme tipo selecionado
        is_decimo = self.choice_tipo.GetStringSelection() == "13º"
        if is_decimo:
            parcela_str = self.choice_parcela.GetStringSelection()
            parcela = 1 if "1ª" in parcela_str else 2
            nome_arquivo = f"Contracheque_{codigo}_{ano}_{mes:02d}_13P{parcela}.pdf"
        else:
            nome_arquivo = f"Contracheque_{codigo}_{ano}_{mes:02d}.pdf"

        caminho_pdf = os.path.join(pasta, nome_arquivo)
        if os.path.exists(caminho_pdf):
            os.startfile(caminho_pdf)
        else:
            wx.MessageBox("PDF não encontrado para o item selecionado.", "Informação", wx.OK | wx.ICON_INFORMATION)

    def on_editar_historico_item(self, event):
        # Duplo clique: reabrir contracheque do histórico para editar overrides
        sel = event.GetIndex()
        if sel < 0 or sel >= len(self._hist_items):
            return
        codigo, ano, mes = self._hist_items[sel]

        # Encontrar colaborador pelo código
        colab = None
        for c in self.colaboradores:
            codigo_c = c.get('codigo') or c.get('matricula') or c.get('id')
            if str(codigo_c) == str(codigo):
                colab = c
                break

        if not colab:
            wx.MessageBox("Colaborador não encontrado no cadastro.", "Atenção", wx.OK | wx.ICON_WARNING)
            return

        # Recalcular e abrir diálogo de ajustes conforme tipo selecionado
        is_decimo = self.choice_tipo.GetStringSelection() == "13º"
        if is_decimo:
            parcela_str = self.choice_parcela.GetStringSelection()
            parcela = 1 if "1ª" in parcela_str else 2
            calculos = self.calcular_decimo_terceiro(colab, ano, parcela)
        else:
            calculos = self.calcular_salario_colaborador(colab, ano, mes)

        dlg = AjusteContrachequeDialog(self, calculos)
        if dlg.ShowModal() == wx.ID_OK:
            overrides = dlg.get_overrides()
            self.salvar_contracheque_no_historico(codigo, ano, mes, overrides)
            # Atualiza histórico visual
            self.atualizar_lista_historico()
        dlg.Destroy()

    def on_gerar_todos_contracheques(self, event):
        try:
            ano, mes = self._get_periodo()
            is_decimo = self.choice_tipo.GetStringSelection() == "13º"
            parcela = None
            if is_decimo:
                parcela_str = self.choice_parcela.GetStringSelection()
                parcela = 1 if "1ª" in parcela_str else 2

            erros = []
            for colab in self.colaboradores:
                # Gerar apenas para colaboradores ativos
                if not self._is_colaborador_ativo(colab):
                    continue
                try:
                    # Calcula conforme o tipo selecionado
                    if is_decimo:
                        calculos = self.calcular_decimo_terceiro(colab, ano, parcela)
                    else:
                        calculos = self.calcular_salario_colaborador(colab, ano, mes)

                    self.gerar_contracheque_pdf(calculos)
                    self.salvar_contracheque_no_historico(
                        calculos['codigo'], calculos['ano'], calculos['mes'], {}
                    )
                except Exception as e:
                    erros.append(f"{colab.get('nome', '')}: {e}")
            # Atualiza histórico ao final
            self.atualizar_lista_historico()
            # Feedback
            if erros:
                wx.MessageBox("Alguns PDFs não foram gerados:\n" + "\n".join(erros), "Aviso", wx.OK | wx.ICON_WARNING)
            else:
                wx.MessageBox("Todos os contracheques foram gerados e salvos no histórico.", "Sucesso", wx.OK | wx.ICON_INFORMATION)
        except Exception as e:
            wx.MessageBox(f"Erro ao gerar contracheques em massa: {e}", "Erro", wx.OK | wx.ICON_ERROR)