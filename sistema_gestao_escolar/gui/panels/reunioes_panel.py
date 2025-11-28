import wx
import os
import json
from datetime import datetime
from typing import List, Dict, Any, Optional

try:
    import wx.adv as wxadv
except ImportError:
    wxadv = None

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "data")
ASSETS_IMAGES_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "assets", "images")
LOGO_CC_IMG = os.path.join(ASSETS_IMAGES_DIR, "CC.png")
ATAS_PAUTAS_DIR = r"C:\Users\Administrador\Huargos\Grupo\Apoio\Jurídico\Atas e Pautas"
HUARGOS_FUNDO_IMG = os.path.join(ASSETS_IMAGES_DIR, "Huargos-fundo.jpg")
REUNIOES_JSON = os.path.join(DATA_DIR, "reunioes.json")

def draw_background_reuniao(c: canvas.Canvas):
    """Desenha o fundo Huargos cobrindo a página inteira."""
    page_w, page_h = A4
    img_path = HUARGOS_FUNDO_IMG
    if not os.path.isfile(img_path):
        alt = os.path.join(ASSETS_IMAGES_DIR, "Huargos-fundo.png")
        img_path = alt if os.path.isfile(alt) else ""
    if img_path:
        try:
            c.drawImage(img_path, 0, 0, width=page_w, height=page_h, preserveAspectRatio=False, mask='auto')
        except Exception:
            pass


ENDERECO_INSTITUICAO = "Endereço completo da instituição (ex.: Rua Exemplo, 123 - Bairro - Belém/PA - CEP 66000-000)"
CONTATO_INSTITUICAO = "Telefone: (91) 99999-9999 | Email: exemplo@instituicao.org"

def ensure_storage():
    if not os.path.exists(DATA_DIR):
        os.makedirs(DATA_DIR, exist_ok=True)
    if not os.path.exists(REUNIOES_JSON):
        with open(REUNIOES_JSON, "w", encoding="utf-8") as f:
            json.dump([], f, ensure_ascii=False, indent=2)
    if not os.path.exists(ATAS_PAUTAS_DIR):
        os.makedirs(ATAS_PAUTAS_DIR, exist_ok=True)

def load_json(path: str) -> Any:
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return []

def save_json(path: str, data: Any) -> None:
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def carregar_colaboradores_ativos() -> List[Dict[str, Any]]:
    colabs = load_json(os.path.join(DATA_DIR, "colaboradores.json"))
    ativos: List[Dict[str, Any]] = []
    for c in colabs:
        # Considera ativo se campo booleano 'ativo' for True ou status textual 'Ativo'
        ativo = c.get("ativo", None)
        status = c.get("status", None)
        if (isinstance(ativo, bool) and ativo) or (isinstance(status, str) and status == "Ativo"):
            ativos.append(c)
    return ativos

def extrair_codigo_colaborador(c: Dict[str, Any]) -> str:
    return c.get("codigo") or c.get("matricula") or c.get("id") or ""

def gerar_numero_protocolo(ano: int) -> str:
    # Formato ###.####, sequencial reinicia por ano
    reunioes = load_json(REUNIOES_JSON)
    seqs = []
    for r in reunioes:
        num = r.get("protocolo", "")
        try:
            parte_seq, parte_ano = num.split(".")
            if int(parte_ano) == ano:
                seqs.append(int(parte_seq))
        except Exception:
            continue
    proximo = (max(seqs) + 1) if seqs else 1
    return f"{proximo:03d}.{ano}"

MESES_PT = {
    1: "janeiro", 2: "fevereiro", 3: "março", 4: "abril", 5: "maio", 6: "junho",
    7: "julho", 8: "agosto", 9: "setembro", 10: "outubro", 11: "novembro", 12: "dezembro",
}

def data_extenso(dt: datetime) -> str:
    return f"{dt.day:02d} de {MESES_PT.get(dt.month, '')} de {dt.year}"

def draw_wrapped_text(c: canvas.Canvas, text: str, x: float, y: float, max_width: float, line_height: float, bottom_margin: float, start_y: float, font_name: str, font_size: int) -> float:
    """Desenha 'text' em múltiplas linhas, respeitando 'max_width' (margem direita) e
    fazendo quebra de página quando 'y' cruza 'bottom_margin'. Retorna o novo 'y'."""
    words = text.split()
    if not words:
        return y

    line = ""
    for w in words:
        test_line = (line + " " + w).strip()
        if c.stringWidth(test_line, font_name, font_size) <= max_width:
            line = test_line
        else:
            c.drawString(x, y, line)
            y -= line_height
            if y < bottom_margin:
                # Aplica fundo em nova página (sem rodapé/cabeçalho)
                c.showPage()
                draw_background_reuniao(c)
                y = start_y
                c.setFont(font_name, font_size)
            line = w

    if line:
        c.drawString(x, y, line)
        y -= line_height
        if y < bottom_margin:
            # Aplica fundo em nova página (sem rodapé/cabeçalho)
            c.showPage()
            draw_background_reuniao(c)
            y = start_y
            c.setFont(font_name, font_size)

    return y

def draw_wrapped_text_justified(c: canvas.Canvas, text: str, x: float, y: float, max_width: float, line_height: float, bottom_margin: float, start_y: float, font_name: str, font_size: int) -> float:
    """
    Faz word-wrap e desenha linhas justificadas (exceto a última linha do parágrafo),
    respeitando 'max_width' e realizando quebra de página quando 'y' cruza 'bottom_margin'.
    Retorna o novo 'y'.
    """
    c.setFont(font_name, font_size)
    words = text.split()
    if not words:
        return y

    lines = []
    line = ""
    for w in words:
        test_line = (line + " " + w).strip()
        if c.stringWidth(test_line, font_name, font_size) <= max_width:
            line = test_line
        else:
            lines.append(line)
            line = w
    if line:
        lines.append(line)

    space_w = c.stringWidth(" ", font_name, font_size)

    for i, ln in enumerate(lines):
        is_last = (i == len(lines) - 1)
        if not is_last:
            words_in_ln = ln.split(" ")
            if len(words_in_ln) > 1:
                line_width = sum(c.stringWidth(w, font_name, font_size) for w in words_in_ln) + space_w * (len(words_in_ln) - 1)
                extra_space = max_width - line_width
                extra_per_space = extra_space / (len(words_in_ln) - 1) if (len(words_in_ln) - 1) > 0 else 0.0

                cx = x
                for j, w in enumerate(words_in_ln):
                    c.drawString(cx, y, w)
                    if j < len(words_in_ln) - 1:
                        cx += c.stringWidth(w, font_name, font_size) + space_w + extra_per_space
                    else:
                        cx += c.stringWidth(w, font_name, font_size)
            else:
                c.drawString(x, y, ln)
        else:
            c.drawString(x, y, ln)

        y -= line_height
        if y < bottom_margin:
            # Aplica fundo em nova página (sem rodapé/cabeçalho)
            c.showPage()
            draw_background_reuniao(c)
            y = start_y
            c.setFont(font_name, font_size)

    return y

def draw_header(c: canvas.Canvas):
    try:
        c.drawImage(LOGO_CC_IMG, 10*mm, A4[1]-40*mm, width=80*mm, height=40*mm, preserveAspectRatio=True, mask='auto')
    except Exception:
        pass

def obter_config_instituicao() -> Dict[str, str]:
    """Carrega dados da instituição do arquivo de configurações."""
    cfg_path = os.path.join(DATA_DIR, "configuracoes.json")
    cfg: Dict[str, Any] = {}
    try:
        with open(cfg_path, "r", encoding="utf-8") as f:
            cfg = json.load(f)
    except Exception:
        cfg = {}
    # Monta o endereço formatado se não existir
    endereco = cfg.get("endereco", "") or ""
    if not endereco:
        logradouro = (cfg.get("logradouro", "") or "").strip()
        numero = (cfg.get("numero", "") or "").strip()
        complemento = (cfg.get("complemento", "") or "").strip()
        cep = (cfg.get("cep", "") or "").strip()
        bairro = (cfg.get("bairro", "") or "").strip()
        cidade = (cfg.get("cidade", "") or "").strip()
        uf = (cfg.get("uf", "") or "").strip()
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
        endereco = ", ".join(partes) if partes else ENDERECO_INSTITUICAO
    return {
        "nome": cfg.get("nome_instituicao", "Huargos"),
        "telefone": cfg.get("telefone", ""),
        "email": cfg.get("email", ""),
        "endereco": endereco,
    }

def draw_footer(c: canvas.Canvas):
    info = obter_config_instituicao()
    c.setFont("Helvetica", 10)
    c.drawString(40*mm, 15*mm, f"{info['nome']} - {info['endereco']}")
    c.drawString(55*mm, 10*mm, f"Telefone: {info['telefone']} | Email: {info['email']}")

class ReunioesPanel(wx.Panel):
    def __init__(self, parent, colaborador_data: Optional[Dict[str, Any]] = None):
        super().__init__(parent)
        ensure_storage()
        self.colaborador_data = colaborador_data or {}
        self.usuario_nome = self.colaborador_data.get("nome") or "Usuário"
        self.usuario_codigo = self.colaborador_data.get("codigo") or self.colaborador_data.get("matricula") or ""

        main_sizer = wx.BoxSizer(wx.VERTICAL)
        self.notebook = wx.Notebook(self)
        self.pesquisa_tab = wx.Panel(self.notebook)
        self.cadastro_tab = wx.Panel(self.notebook)

        self.notebook.AddPage(self.pesquisa_tab, "Pesquisa")
        self.notebook.AddPage(self.cadastro_tab, "Cadastro")
        main_sizer.Add(self.notebook, 1, wx.EXPAND | wx.ALL, 5)
        self.SetSizer(main_sizer)

        self._build_pesquisa_ui()
        self._build_cadastro_ui()
        # Executa uma pesquisa inicial para listar tudo
        try:
            self._on_pesquisar(None)
        except Exception:
            pass
    
    def _on_editar_selecionada(self, event):
        # Carrega a reunião selecionada na aba de Cadastro
        idx = self.lst_resultados.GetSelection()
        if idx == wx.NOT_FOUND:
            return
        if not hasattr(self, "_ultimos_resultados") or not self._ultimos_resultados:
            return

        r = self._ultimos_resultados[idx]

        # Protocolo
        self.txt_protocolo.SetValue(r.get("protocolo", ""))

        # Tipo
        tipo = r.get("tipo", "")
        try:
            choices = [self.choice_tipo.GetString(i) for i in range(self.choice_tipo.GetCount())]
            if tipo in choices:
                self.choice_tipo.SetSelection(choices.index(tipo))
        except Exception:
            pass

        # Data da reunião
        data_str = r.get("data_reuniao", "")
        if wxadv and isinstance(self.date_reuniao, wxadv.DatePickerCtrl):
            try:
                d = datetime.strptime(data_str, "%d/%m/%Y")
                dt = wx.DateTime()
                # Meses em wx.DateTime são baseados em 0
                dt.Set(d.day, d.month - 1, d.year)
                self.date_reuniao.SetValue(dt)
            except Exception:
                pass
        else:
            self.date_reuniao.SetValue(data_str)

        # Assunto
        self.txt_assunto.SetValue(r.get("assunto", ""))

        # Participantes: desmarca todos e marca os que batem com os códigos salvos
        try:
            for i in range(self.chk_participantes.GetCount()):
                self.chk_participantes.Check(i, False)
            saved_codes = set([p.get("codigo", "") for p in r.get("participantes", [])])
            for i in range(len(self._colabs_ativos)):
                c = self._colabs_ativos[i]
                code = extrair_codigo_colaborador(c)
                self.chk_participantes.Check(i, code in saved_codes)
        except Exception:
            pass

        # Pauta
        self.lst_pauta.Clear()
        for item in r.get("pauta", []):
            self.lst_pauta.Append(item)

        # Ata
        self.txt_ata.SetValue(r.get("ata", ""))

        # Alterna para a aba de Cadastro
        try:
            self.notebook.SetSelection(1)
        except Exception:
            try:
                nb = self.cadastro_tab.GetParent()
                for i in range(nb.GetPageCount()):
                    if nb.GetPage(i) is self.cadastro_tab:
                        nb.SetSelection(i)
                        break
            except Exception:
                pass

    # Aba de Pesquisa
    def _build_pesquisa_ui(self):
        panel = self.pesquisa_tab
        sizer = wx.BoxSizer(wx.VERTICAL)

        filtros_line = wx.BoxSizer(wx.HORIZONTAL)
        self.txt_pesq_protocolo = wx.TextCtrl(panel, size=(120, -1))
        self.txt_pesq_assunto = wx.TextCtrl(panel, size=(200, -1))
        self.choice_pesq_tipo = wx.Choice(panel, choices=["Todos", "Ordinária", "Extraordinária"])
        self.choice_pesq_tipo.SetSelection(0)
        if wxadv:
            self.date_pesq = wxadv.DatePickerCtrl(panel, style=wxadv.DP_DROPDOWN | wxadv.DP_SHOWCENTURY)
        else:
            self.date_pesq = wx.TextCtrl(panel, value="", size=(120, -1))

        filtros_line.Add(wx.StaticText(panel, label="Protocolo:"), 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 5)
        filtros_line.Add(self.txt_pesq_protocolo, 0, wx.ALL, 5)
        filtros_line.Add(wx.StaticText(panel, label="Assunto:"), 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 5)
        filtros_line.Add(self.txt_pesq_assunto, 0, wx.ALL, 5)
        filtros_line.Add(wx.StaticText(panel, label="Tipo:"), 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 5)
        filtros_line.Add(self.choice_pesq_tipo, 0, wx.ALL, 5)
        filtros_line.Add(wx.StaticText(panel, label="Data:"), 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 5)
        filtros_line.Add(self.date_pesq, 0, wx.ALL, 5)
        # Adiciona checkbox ao lado da data
        self.chk_filtrar_data = wx.CheckBox(panel, label="Filtrar por Data")
        self.chk_filtrar_data.SetValue(False)
        filtros_line.Add(self.chk_filtrar_data, 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 5)
        btn_pesquisar = wx.Button(panel, label="Pesquisar")
        btn_nova_reuniao_pesq = wx.Button(panel, label="Nova Reunião")

        sizer.Add(filtros_line, 0, wx.EXPAND | wx.ALL, 5)

        botoes_line = wx.BoxSizer(wx.HORIZONTAL)
        botoes_line.Add(btn_pesquisar, 0, wx.ALL, 5)
        botoes_line.Add(btn_nova_reuniao_pesq, 0, wx.ALL, 5)
        sizer.Add(botoes_line, 0, wx.ALL, 0)

        self.lst_resultados = wx.ListBox(panel, size=(700, 200))
        sizer.Add(self.lst_resultados, 1, wx.ALL | wx.EXPAND, 5)

        actions_line = wx.BoxSizer(wx.HORIZONTAL)
        self.btn_abrir_pauta = wx.Button(panel, label="Abrir Pauta PDF")
        self.btn_abrir_ata = wx.Button(panel, label="Abrir Ata PDF")
        self.btn_abrir_pasta = wx.Button(self.pesquisa_tab, label="Abrir Pasta")
        actions_line.Add(self.btn_abrir_pauta, 0, wx.ALL, 5)
        actions_line.Add(self.btn_abrir_ata, 0, wx.ALL, 5)
        actions_line.Add(self.btn_abrir_pasta, 0, wx.ALL, 5)

        sizer.Add(actions_line, 0, wx.ALL, 5)

        panel.SetSizer(sizer)

        btn_pesquisar.Bind(wx.EVT_BUTTON, self._on_pesquisar)
        btn_nova_reuniao_pesq.Bind(wx.EVT_BUTTON, self._abrir_nova_reuniao)
        self.btn_abrir_pauta.Bind(wx.EVT_BUTTON, lambda e: self._abrir_doc("Pauta.pdf"))
        self.btn_abrir_ata.Bind(wx.EVT_BUTTON, lambda e: self._abrir_doc("Ata.pdf"))
        # Corrige o typo: _abrir_pasta_resultado -> _abrir_pasta_resultado
        self.btn_abrir_pasta.Bind(wx.EVT_BUTTON, self._abrir_pasta_resultado)
        # Novo: duplo clique para editar reunião selecionada
        self.lst_resultados.Bind(wx.EVT_LISTBOX_DCLICK, self._on_editar_selecionada)

    def _on_pesquisar(self, event):
        protocolo = self.txt_pesq_protocolo.GetValue().strip()
        assunto = self.txt_pesq_assunto.GetValue().strip().lower()
        tipo = self.choice_pesq_tipo.GetStringSelection()
        dt = None
        # Só filtra por data se o checkbox estiver marcado
        if wxadv and isinstance(self.date_pesq, wxadv.DatePickerCtrl):
            if self.chk_filtrar_data.GetValue():
                wxdt = self.date_pesq.GetValue()
                try:
                    dt = datetime(wxdt.GetYear(), wxdt.GetMonth()+1, wxdt.GetDay())
                except Exception:
                    dt = None
        else:
            val = self.date_pesq.GetValue().strip()
            if val:
                try:
                    dt = datetime.strptime(val, "%d/%m/%Y")
                except Exception:
                    dt = None

        reunioes = load_json(REUNIOES_JSON)
        def match(r: Dict[str, Any]) -> bool:
            if protocolo and r.get("protocolo") != protocolo:
                return False
            if assunto and assunto not in (r.get("assunto", "").lower()):
                return False
            if tipo and tipo != "Todos" and r.get("tipo") != tipo:
                return False
            if dt:
                try:
                    dr = datetime.strptime(r.get("data_reuniao"), "%d/%m/%Y")
                    if dr.date() != dt.date():
                        return False
                except Exception:
                    return False
            return True

        filtrados = [r for r in reunioes if match(r)]
        self.lst_resultados.Clear()
        for r in filtrados:
            self.lst_resultados.Append(f"{r.get('protocolo')} - {r.get('tipo')} - {r.get('assunto')} - {r.get('data_reuniao')}")
        # Guarda em memória para ações
        self._ultimos_resultados = filtrados

    def _abrir_doc(self, nome_arquivo: str):
        idx = self.lst_resultados.GetSelection()
        if idx == wx.NOT_FOUND:
            wx.MessageBox("Selecione um item da lista.", "Aviso", wx.OK | wx.ICON_INFORMATION)
            return
        r = self._ultimos_resultados[idx]
        pasta = r.get("pasta") or os.path.join(ATAS_PAUTAS_DIR, r.get("protocolo"))
        path = os.path.join(pasta, nome_arquivo)
        if os.path.exists(path):
            os.startfile(path)
        else:
            wx.MessageBox(f"Documento não encontrado: {path}", "Aviso", wx.OK | wx.ICON_WARNING)

    def _abrir_pasta_resultado(self, event):
        idx = self.lst_resultados.GetSelection()
        if idx == wx.NOT_FOUND:
            wx.MessageBox("Selecione um item da lista.", "Aviso", wx.OK | wx.ICON_INFORMATION)
            return
        r = self._ultimos_resultados[idx]
        pasta = r.get("pasta") or os.path.join(ATAS_PAUTAS_DIR, r.get("protocolo"))
        if os.path.exists(pasta):
            os.startfile(pasta)
        else:
            wx.MessageBox(f"Pasta não encontrada: {pasta}", "Aviso", wx.OK | wx.ICON_WARNING)

    # Aba de Cadastro
    def _build_cadastro_ui(self):
        panel = self.cadastro_tab
        sizer = wx.BoxSizer(wx.VERTICAL)

        # Linha 1: Protocolo (gerado), Tipo, Data
        linha1 = wx.BoxSizer(wx.HORIZONTAL)
        self.txt_protocolo = wx.TextCtrl(panel, value="", size=(120, -1), style=wx.TE_READONLY)
        self.choice_tipo = wx.Choice(panel, choices=["Ordinária", "Extraordinária"])
        self.choice_tipo.SetSelection(0)
        if wxadv:
            self.date_reuniao = wxadv.DatePickerCtrl(panel, style=wxadv.DP_DROPDOWN | wxadv.DP_SHOWCENTURY)
        else:
            self.date_reuniao = wx.TextCtrl(panel, value="", size=(120, -1))
        btn_gerar_protocolo = wx.Button(panel, label="Gerar Protocolo")
        # Botão Nova Reunião
        btn_nova_reuniao = wx.Button(panel, label="Nova Reunião")

        linha1.Add(wx.StaticText(panel, label="Protocolo:"), 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 5)
        linha1.Add(self.txt_protocolo, 0, wx.ALL, 5)
        linha1.Add(wx.StaticText(panel, label="Tipo:"), 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 5)
        linha1.Add(self.choice_tipo, 0, wx.ALL, 5)
        linha1.Add(wx.StaticText(panel, label="Data da Reunião:"), 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 5)
        linha1.Add(self.date_reuniao, 0, wx.ALL, 5)
        linha1.Add(btn_gerar_protocolo, 0, wx.ALL, 5)
        linha1.Add(btn_nova_reuniao, 0, wx.ALL, 5)
        sizer.Add(linha1, 0, wx.EXPAND | wx.ALL, 5)

        # Linha 2: Assunto
        linha2 = wx.BoxSizer(wx.HORIZONTAL)
        self.txt_assunto = wx.TextCtrl(panel, size=(500, -1))
        linha2.Add(wx.StaticText(panel, label="Assunto:"), 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 5)
        linha2.Add(self.txt_assunto, 1, wx.ALL | wx.EXPAND, 5)
        sizer.Add(linha2, 0, wx.EXPAND | wx.ALL, 5)

        # Participantes
        participantes_box = wx.StaticBox(panel, label="Participantes (colaboradores ativos)")
        participantes_sizer = wx.StaticBoxSizer(participantes_box, wx.VERTICAL)
        colabs = carregar_colaboradores_ativos()
        self._colabs_ativos = colabs
        nomes_itens = [f"{c.get('nome','')} - {extrair_codigo_colaborador(c)}" for c in colabs]
        self.chk_participantes = wx.CheckListBox(panel, choices=nomes_itens, size=(500, 150))
        participantes_sizer.Add(self.chk_participantes, 0, wx.ALL | wx.EXPAND, 5)
        sizer.Add(participantes_sizer, 0, wx.EXPAND | wx.ALL, 5)

        # Pauta
        pauta_box = wx.StaticBox(panel, label="Pauta da reunião")
        pauta_sizer = wx.StaticBoxSizer(pauta_box, wx.VERTICAL)
        linha_pauta = wx.BoxSizer(wx.HORIZONTAL)
        self.txt_pauta_item = wx.TextCtrl(panel, size=(400, -1))
        btn_add_item = wx.Button(panel, label="Adicionar Item")
        # Novo botão Remover Selecionado
        btn_rem_item = wx.Button(panel, label="Remover Selecionado")
        linha_pauta.Add(wx.StaticText(panel, label="Item da pauta:"), 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 5)
        linha_pauta.Add(self.txt_pauta_item, 1, wx.ALL | wx.EXPAND, 5)
        linha_pauta.Add(btn_add_item, 0, wx.ALL, 5)
        linha_pauta.Add(btn_rem_item, 0, wx.ALL, 5)
        pauta_sizer.Add(linha_pauta, 0, wx.EXPAND | wx.ALL, 5)
        self.lst_pauta = wx.ListBox(panel, size=(600, 120))
        pauta_sizer.Add(self.lst_pauta, 0, wx.ALL | wx.EXPAND, 5)

        btn_pdf_pauta = wx.Button(panel, label="Gerar Pauta (PDF)")
        pauta_sizer.Add(btn_pdf_pauta, 0, wx.ALL, 5)
        sizer.Add(pauta_sizer, 0, wx.EXPAND | wx.ALL, 5)

        # Ata
        ata_box = wx.StaticBox(panel, label="Ata da reunião")
        ata_sizer = wx.StaticBoxSizer(ata_box, wx.VERTICAL)
        self.txt_ata = wx.TextCtrl(panel, style=wx.TE_MULTILINE, size=(600, 200))
        btn_pdf_ata = wx.Button(panel, label="Gerar Ata (PDF)")
        ata_sizer.Add(self.txt_ata, 1, wx.ALL | wx.EXPAND, 5)
        ata_sizer.Add(btn_pdf_ata, 0, wx.ALL, 5)
        sizer.Add(ata_sizer, 1, wx.EXPAND | wx.ALL, 5)

        # Salvamento
        btn_salvar = wx.Button(panel, label="Salvar Reunião")
        sizer.Add(btn_salvar, 0, wx.ALL, 5)

        # Botão Abrir Pasta (Cadastro)
        btn_abrir_pasta_cad = wx.Button(panel, label="Abrir Pasta")
        sizer.Add(btn_abrir_pasta_cad, 0, wx.ALL, 5)

        panel.SetSizer(sizer)

        # Binds
        btn_gerar_protocolo.Bind(wx.EVT_BUTTON, self._gerar_protocolo)
        btn_nova_reuniao.Bind(wx.EVT_BUTTON, self._nova_reuniao)
        btn_add_item.Bind(wx.EVT_BUTTON, self._adicionar_item_pauta)
        # Binding do novo botão
        btn_rem_item.Bind(wx.EVT_BUTTON, self._remover_item_pauta)
        btn_pdf_pauta.Bind(wx.EVT_BUTTON, self._gerar_pdf_pauta)
        btn_pdf_ata.Bind(wx.EVT_BUTTON, self._gerar_pdf_ata)
        btn_salvar.Bind(wx.EVT_BUTTON, self._salvar_reuniao)
        btn_abrir_pasta_cad.Bind(wx.EVT_BUTTON, self._abrir_pasta_cadastro)

    def _gerar_protocolo(self, event):
        ano = datetime.now().year
        protocolo = gerar_numero_protocolo(ano)
        self.txt_protocolo.SetValue(protocolo)

    def _adicionar_item_pauta(self, event):
        item = self.txt_pauta_item.GetValue().strip()
        if not item:
            wx.MessageBox("Informe o item da pauta.", "Aviso", wx.OK | wx.ICON_INFORMATION)
            return
        self.lst_pauta.Append(item)
        self.txt_pauta_item.SetValue("")
        self.txt_pauta_item.SetFocus()

    def _remover_item_pauta(self, event):
        sel = self.lst_pauta.GetSelection()
        if sel == wx.NOT_FOUND:
            wx.MessageBox("Selecione um item da pauta para remover.", "Aviso", wx.OK | wx.ICON_INFORMATION)
            return
        self.lst_pauta.Delete(sel)

    def _coletar_participantes_selecionados(self) -> List[Dict[str, str]]:
        selecionados = []
        for i in range(len(self._colabs_ativos)):
            if self.chk_participantes.IsChecked(i):
                c = self._colabs_ativos[i]
                selecionados.append({
                    "nome": c.get("nome", ""),
                    "codigo": extrair_codigo_colaborador(c)
                })
        return selecionados

    def _get_data_reuniao_str(self) -> str:
        if wxadv and isinstance(self.date_reuniao, wxadv.DatePickerCtrl):
            dt = self.date_reuniao.GetValue()
            try:
                py_dt = datetime(dt.GetYear(), dt.GetMonth()+1, dt.GetDay())
                return py_dt.strftime("%d/%m/%Y")
            except Exception:
                return ""
        else:
            return self.date_reuniao.GetValue().strip()

    def _ensure_pasta_reuniao(self, protocolo: str) -> str:
        pasta = os.path.join(ATAS_PAUTAS_DIR, protocolo)
        os.makedirs(pasta, exist_ok=True)
        return pasta

    def _gerar_pdf_pauta(self, event):
        protocolo = self.txt_protocolo.GetValue().strip()
        if not protocolo:
            wx.MessageBox("Gere o número de protocolo antes de criar o PDF.", "Aviso", wx.OK | wx.ICON_WARNING)
            return
        tipo = self.choice_tipo.GetStringSelection() or "Ordinária"
        assunto = self.txt_assunto.GetValue().strip()
        participantes = self._coletar_participantes_selecionados()
        data_reuniao = self._get_data_reuniao_str()
        itens = [self.lst_pauta.GetString(i) for i in range(self.lst_pauta.GetCount())]

        pasta = self._ensure_pasta_reuniao(protocolo)
        path_pdf = os.path.join(pasta, "Pauta.pdf")

        c = canvas.Canvas(path_pdf, pagesize=A4)
        # Primeiro: fundo Huargos
        draw_background_reuniao(c)
        # Depois: cabeçalho
        draw_header(c)

        # Renderização encapsulada para permitir fallback
        def render_pauta(canvas_obj):
            top_y = A4[1]-50*mm
            canvas_obj.setFont("Helvetica-Bold", 16)
            titulo = "PAUTA"
            w = canvas_obj.stringWidth(titulo, "Helvetica-Bold", 16)
            canvas_obj.drawString((A4[0]-w)/2, top_y, titulo)

            # Linha seguinte: "Reunião (Tipo) - (numero)", à direita "Data: (data atual)"
            canvas_obj.setFont("Helvetica-Bold", 12)
            info_y = top_y - 10*mm
            linha1_esq = f"Reunião {tipo} - {protocolo}"
            canvas_obj.drawString(15*mm, info_y, linha1_esq)
            linha1_dir = f"Data: {datetime.now().strftime('%d/%m/%Y')}"
            wdir = canvas_obj.stringWidth(linha1_dir, "Helvetica-Bold", 12)
            canvas_obj.drawString(A4[0]-15*mm-wdir, info_y, linha1_dir)

            # Texto introdutório
            canvas_obj.setFont("Helvetica", 12)
            y_loc = top_y - 20*mm
            texto_intro = f"Em reunião a ser realizada no dia {data_reuniao} serão discutidos os itens abaixo relacionados:"
            y_loc = draw_wrapped_text_justified(
                canvas_obj,
                texto_intro,
                x=15*mm,
                y=y_loc,
                max_width=A4[0]-30*mm,
                line_height=7*mm,
                bottom_margin=25*mm,
                start_y=top_y,
                font_name="Helvetica",
                font_size=12
            )

            # Lista de pauta
            canvas_obj.setFont("Helvetica", 12)
            for idx, item in enumerate(itens, start=1):
                y_loc = draw_wrapped_text(
                    canvas_obj,
                    f"{idx}. {item}",
                    x=20*mm,
                    y=y_loc,
                    max_width=A4[0]-35*mm,
                    line_height=7*mm,
                    bottom_margin=25*mm,
                    start_y=top_y,
                    font_name="Helvetica",
                    font_size=12
                )
                y_loc -= 3*mm  # espaçamento entre itens

            # Intimação dos participantes
            y_loc -= 7*mm
            canvas_obj.setFont("Helvetica", 12)
            intimacao_base = "Ficam intimados a comparecer nesta data em local escolhido por todos, extraoficialmente: "
            participantes_str = ", ".join([f"{p['nome']} - {p['codigo']}" for p in participantes]) if participantes else ""
            texto_intimacao = intimacao_base + participantes_str if participantes_str else intimacao_base.rstrip()
            y_loc = draw_wrapped_text_justified(
                canvas_obj,
                texto_intimacao,
                x=15*mm,
                y=y_loc,
                max_width=A4[0]-30*mm,
                line_height=7*mm,
                bottom_margin=25*mm,
                start_y=top_y,
                font_name="Helvetica",
                font_size=12
            )

            # Belém/PA, data por extenso
            y_loc -= 12*mm
            canvas_obj.setFont("Helvetica", 12)
            canvas_obj.drawString(15*mm, y_loc, f"Belém/PA, {data_extenso(datetime.now())}.")
            # Assinatura responsável e código do usuário logo abaixo
            y_loc -= 24*mm
            canvas_obj.setFont("Helvetica-Bold", 12)
            canvas_obj.drawString(15*mm, y_loc, self.usuario_nome)
            codigo = getattr(self, "usuario_codigo", "")
            if codigo:
                y_loc -= 6*mm
                canvas_obj.setFont("Helvetica-Bold", 12)
                canvas_obj.drawString(15*mm, y_loc, codigo)

        # Desenha todo o conteúdo
        render_pauta(c)

        # Salva com fallback se houver PermissionError (arquivo aberto/bloqueado)
        try:
            c.save()
            wx.MessageBox(f"Pauta gerada em:\n{path_pdf}", "Sucesso", wx.OK | wx.ICON_INFORMATION)
        except PermissionError:
            alt_name = f"Pauta.pdf"
            alt_path = os.path.join(pasta, alt_name)
            c_alt = canvas.Canvas(alt_path, pagesize=A4)
            draw_background_reuniao(c_alt)
            render_pauta(c_alt)
            c_alt.save()
            wx.MessageBox(
                f"O arquivo 'Pauta.pdf' está em uso.\nFoi salvo como:\n{alt_path}",
                "Aviso", wx.OK | wx.ICON_INFORMATION
            )

    def _gerar_pdf_ata(self, event):
        protocolo = self.txt_protocolo.GetValue().strip()
        if not protocolo:
            wx.MessageBox("Gere o número de protocolo antes de criar o PDF.", "Aviso", wx.OK | wx.ICON_WARNING)
            return
        tipo = self.choice_tipo.GetStringSelection() or "Ordinária"
        texto_ata = self.txt_ata.GetValue().strip()
        if not texto_ata:
            wx.MessageBox("Redija o texto da ata.", "Aviso", wx.OK | wx.ICON_WARNING)
            return
        participantes = self._coletar_participantes_selecionados()
        data_reuniao = self._get_data_reuniao_str()

        pasta = self._ensure_pasta_reuniao(protocolo)
        path_pdf = os.path.join(pasta, "Ata.pdf")

        c = canvas.Canvas(path_pdf, pagesize=A4)
        # Primeiro: fundo Huargos
        draw_background_reuniao(c)
        
        # Renderização encapsulada para permitir fallback
        def render_ata(canvas_obj):
            y_loc = A4[1]-50*mm
            canvas_obj.setFont("Helvetica-Bold", 16)
            titulo = "ATA"
            w = canvas_obj.stringWidth(titulo, "Helvetica-Bold", 16)
            # Corrige: adiciona o texto como 3º argumento
            canvas_obj.drawString((A4[0]-w)/2, y_loc, titulo)
            y_loc -= 10*mm

            canvas_obj.setFont("Helvetica-Bold", 12)
            canvas_obj.drawString(15*mm, y_loc, f"Reunião {tipo} - {protocolo}")
            y_loc -= 10*mm

            canvas_obj.setFont("Helvetica", 12)
            for linha in texto_ata.splitlines():
                if not linha.strip():
                    y_loc -= 7*mm
                    continue
                y_loc = draw_wrapped_text_justified(
                    canvas_obj,
                    linha,
                    x=15*mm,
                    y=y_loc,
                    max_width=A4[0]-30*mm,
                    line_height=7*mm,
                    bottom_margin=25*mm,
                    start_y=A4[1]-50*mm,
                    font_name="Helvetica",
                    font_size=12
                )
            # Local e data + responsável
            y_loc -= 10*mm
            canvas_obj.setFont("Helvetica", 12)
            try:
                dr = datetime.strptime(data_reuniao, "%d/%m/%Y")
                data_texto = data_extenso(dr)
            except Exception:
                data_texto = data_extenso(datetime.now())
            canvas_obj.drawString(15*mm, y_loc, f"Belém/PA, {data_texto}.")

            # Área de participantes (assinaturas)
            if participantes:
                y_loc -= 8*mm
                canvas_obj.setFont("Helvetica-Bold", 12)
                canvas_obj.drawString(15*mm, y_loc, "Participantes presentes:")
                y_loc -= 24*mm

                for p in participantes:
                    canvas_obj.setFont("Helvetica-Bold", 12)
                    canvas_obj.drawString(15*mm, y_loc, p.get("nome", ""))
                    y_loc -= 6*mm
                    if y_loc < 25*mm:
                        canvas_obj.showPage()
                        y_loc = A4[1]-50*mm

                    codigo = p.get("codigo") or p.get("matricula") or ""
                    canvas_obj.setFont("Helvetica-Bold", 11)
                    canvas_obj.drawString(15*mm, y_loc, codigo)
                    y_loc -= 24*mm
                    if y_loc < 25*mm:
                        canvas_obj.showPage()
                        canvas_obj.showPage()
                        draw_background_reuniao(canvas_obj)
                        y_loc = A4[1]-50*mm

        # Desenha todo o conteúdo
        render_ata(c)

        # Salva com fallback se houver PermissionError (arquivo aberto/bloqueado)
        try:
            c.save()
            wx.MessageBox(f"Ata gerada em:\n{path_pdf}", "Sucesso", wx.OK | wx.ICON_INFORMATION)
        except PermissionError:
            alt_name = f"Ata.pdf"
            alt_path = os.path.join(pasta, alt_name)
            c_alt = canvas.Canvas(alt_path, pagesize=A4)
            draw_background_reuniao(c_alt)
            render_ata(c_alt)
            c_alt.save()
            wx.MessageBox(
                f"O arquivo 'Ata.pdf' está em uso.\nFoi salvo como:\n{alt_path}",
                "Aviso", wx.OK | wx.ICON_INFORMATION
            )

    def _abrir_nova_reuniao(self, event):
        # Prepara a aba de cadastro para uma nova reunião e alterna para ela
        try:
            self._nova_reuniao(None)
        except Exception:
            pass
        try:
            # Seleciona a aba "Cadastro"
            self.notebook.SetSelection(1)
        except Exception:
            # Fallback caso self.notebook não esteja acessível
            try:
                nb = self.cadastro_tab.GetParent()
                for i in range(nb.GetPageCount()):
                    if nb.GetPage(i) is self.cadastro_tab:
                        nb.SetSelection(i)
                        break
            except Exception:
                pass

    def _nova_reuniao(self, event):
        # Limpa e prepara o formulário para uma nova reunião
        self.txt_protocolo.SetValue("")
        self.choice_tipo.SetSelection(0)
        if wxadv and isinstance(self.date_reuniao, wxadv.DatePickerCtrl):
            try:
                dt = wx.DateTime.Now()
                self.date_reuniao.SetValue(dt)
            except Exception:
                pass
        else:
            try:
                self.date_reuniao.SetValue(datetime.now().strftime("%d/%m/%Y"))
            except Exception:
                self.date_reuniao.SetValue("")

        self.txt_assunto.SetValue("")
        # Desmarca todos os participantes
        try:
            for i in range(self.chk_participantes.GetCount()):
                self.chk_participantes.Check(i, False)
        except Exception:
            pass

        # Limpa pauta e ata
        self.txt_pauta_item.SetValue("")
        self.lst_pauta.Clear()
        self.txt_ata.SetValue("")

        # Gera automaticamente um novo protocolo
        try:
            self._gerar_protocolo(None)
        except Exception:
            pass

    def _abrir_pasta_cadastro(self, event):
        protocolo = self.txt_protocolo.GetValue().strip()
        if not protocolo:
            wx.MessageBox("Gere o protocolo antes de abrir a pasta.", "Aviso", wx.OK | wx.ICON_WARNING)
            return
        pasta = self._ensure_pasta_reuniao(protocolo)
        if os.path.exists(pasta):
            os.startfile(pasta)
        else:
            wx.MessageBox(f"Pasta não encontrada: {pasta}", "Aviso", wx.OK | wx.ICON_WARNING)

    def _salvar_reuniao(self, event):
        protocolo = self.txt_protocolo.GetValue().strip()
        if not protocolo:
            wx.MessageBox("Gere o protocolo antes de salvar.", "Aviso", wx.OK | wx.ICON_WARNING)
            return
        tipo = self.choice_tipo.GetStringSelection() or "Ordinária"
        assunto = self.txt_assunto.GetValue().strip()
        data_reuniao = self._get_data_reuniao_str()
        participantes = self._coletar_participantes_selecionados()
        pauta_itens = [self.lst_pauta.GetString(i) for i in range(self.lst_pauta.GetCount())]
        pasta = self._ensure_pasta_reuniao(protocolo)
        ata_texto = self.txt_ata.GetValue().strip()

        registro = {
            "protocolo": protocolo,
            "ano": int(protocolo.split(".")[1]) if "." in protocolo else datetime.now().year,
            "tipo": tipo,
            "assunto": assunto,
            "data_reuniao": data_reuniao,
            "participantes": participantes,
            "pauta": pauta_itens,
            "ata": ata_texto,
            "pasta": pasta,
            "criado_por": {"nome": self.usuario_nome, "codigo": self.usuario_codigo},
            "data_criacao": datetime.now().strftime("%d/%m/%Y %H:%M:%S"),
        }
        reunioes = load_json(REUNIOES_JSON)
        # Atualiza se já existir mesmo protocolo
        atualizados = False
        for i, r in enumerate(reunioes):
            if r.get("protocolo") == protocolo:
                reunioes[i] = registro
                atualizados = True
                break
        if not atualizados:
            reunioes.append(registro)
        save_json(REUNIOES_JSON, reunioes)
        wx.MessageBox("Reunião salva com sucesso.", "Sucesso", wx.OK | wx.ICON_INFORMATION)