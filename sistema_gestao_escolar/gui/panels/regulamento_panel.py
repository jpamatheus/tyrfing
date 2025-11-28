# topo do arquivo (imports)
import wx
import os
import json
from datetime import datetime
try:
    import wx.adv as wxadv
except ImportError:
    wxadv = None

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_JUSTIFY, TA_LEFT, TA_RIGHT, TA_CENTER

try:
    from .reunioes_panel import obter_config_instituicao, data_extenso
except Exception:
    obter_config_instituicao = None

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "data")
REGULAMENTO_JSON = os.path.join(DATA_DIR, "regulamento_interno.json")
REGULAMENTO_DIR = r"C:\Users\Administrador\Huargos\Grupo\Apoio\Huargos"
REGULAMENTO_DOCX = os.path.join(REGULAMENTO_DIR, "REGULAMENTO INTERNO.docx")
REGULAMENTO_PDF = os.path.join(REGULAMENTO_DIR, "REGULAMENTO INTERNO.pdf")

REG_DOCS_DIR = r"C:\Users\Administrador\Huargos\Grupo\Apoio\Jurídico"
# Adicionados caminhos para Requisições e Modelos de Word (Setor)
REQ_TEMPLATES_DIR = r"C:\Users\Administrador\Huargos\Grupo\Apoio\Documentos de Impressão"
REQ_PDFS_DIR = os.path.join(REG_DOCS_DIR, "Requisições")

ASSETS_IMAGES_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "assets", "images")
CC_IMG = os.path.join(ASSETS_IMAGES_DIR, "CC.png")

def ensure_storage():
    try:
        os.makedirs(DATA_DIR, exist_ok=True)
        os.makedirs(REG_DOCS_DIR, exist_ok=True)
    except Exception:
        pass
    if not os.path.exists(REGULAMENTO_JSON):
        with open(REGULAMENTO_JSON, "w", encoding="utf-8") as f:
            json.dump({"emendas": [], "requisicoes": [], "memorandos": []}, f, ensure_ascii=False, indent=2)

def load_json(path: str):
    ensure_storage()
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {"emendas": [], "requisicoes": [], "memorandos": []}

def save_json(path: str, data):
    ensure_storage()
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def _get_setor_header_image(setor: str) -> str:
    """Retorna o caminho da imagem de cabeçalho do setor, ou vazio se não existir."""
    if not setor:
        return ""
    # Procura por variações de nome/acentuação e extensões
    candidates = [
        f"{setor} - Cabeçalho.png",
        f"{setor} - Cabecalho.png",
        f"{setor} - Cabeçalho.jpg",
        f"{setor} - Cabecalho.jpg",
        f"{setor} - Cabeçalho.jpeg",
        f"{setor} - Cabecalho.jpeg",
    ]
    for nome in candidates:
        path = os.path.join(ASSETS_IMAGES_DIR, nome)
        if os.path.exists(path):
            return path
    return ""

def draw_footer_regulamento(c: canvas.Canvas):
    """Rodapé com dados da instituição (igual às atas), se disponível."""
    if obter_config_instituicao:
        info = obter_config_instituicao()
        c.setFont("Times-Roman", 10)
        c.drawString(40*mm, 15*mm, f"{info.get('nome','')} - {info.get('endereco','')}") 
        c.drawString(55*mm, 10*mm, f"Telefone: {info.get('telefone','')} | Email: {info.get('email','')}") 
    else:
        # Fallback simples
        c.setFont("Times-Roman", 9)
        c.drawString(40*mm, 12*mm, "Sistema de Gestão Escolar")

def draw_header_regulamento(c: canvas.Canvas, tipo_key: str, setor: str = ""):
    """Desenha o cabeçalho conforme tipo e setor."""
    # Para memorandos e emendas, não desenhar cabeçalho
    if (tipo_key or "").lower() in ("emendas", "memorandos"):
        return

    page_w, page_h = A4
    img_path = _get_setor_header_image(setor)

    if img_path:
        try:
            # Cabeçalho no topo à esquerda
            c.drawImage(img_path, 15*mm, page_h - 50*mm, width=90*mm, height=65*mm, preserveAspectRatio=True, mask='auto')
        except Exception:
            pass

def draw_background_regulamento(c: canvas.Canvas, tipo_key: str, setor: str = "") -> float:
    """Desenha o fundo cobrindo a página e retorna Y inicial do conteúdo dentro das margens do gabarito."""
    page_w, page_h = A4
    img_path = ""
    if (tipo_key or "").lower() == "memorandos":
        candidates = [f"{setor}-fundo.png", f"{setor}-fundo.jpg", f"{setor}-fundo1.jpg"]
        fallback = ["Huargos-fundo.png", "Huargos-fundo.jpg", "Huargos-fundo1.jpg"]
        for nome in candidates:
            p = os.path.join(ASSETS_IMAGES_DIR, nome)
            if os.path.isfile(p):
                img_path = p
                break
        if not img_path:
            for nome in fallback:
                p = os.path.join(ASSETS_IMAGES_DIR, nome)
                if os.path.isfile(p):
                    img_path = p
                    break
    elif (tipo_key or "").lower() == "emendas":
        for nome in ["Huargos-fundo.png", "Huargos-fundo.jpg", "Huargos-fundo1.jpg"]:
            p = os.path.join(ASSETS_IMAGES_DIR, nome)
            if os.path.isfile(p):
                img_path = p
                break

    if img_path:
        try:
            c.drawImage(img_path, 0, 0, width=page_w, height=page_h, preserveAspectRatio=False, mask='auto')
        except Exception:
            pass
    # Ajuste da área útil: começar ~70mm abaixo do topo (mais folgado que 60mm)
    return page_h - 70 * mm

def _draw_paragraph_on_canvas(c: canvas.Canvas, text: str, x: float, y: float, max_width: float, bottom_margin: float, start_y: float, header_tipo_key: str, header_setor: str) -> float:
    if not text:
        return y
    p = Paragraph(text, style)
    w, h = p.wrap(max_width, A4[1])
    if y - h < bottom_margin:
        c.showPage()
        if (header_tipo_key or "").lower() in ("memorandos", "emendas"):
            y = draw_background_regulamento(c, header_tipo_key, header_setor)
            if (header_tipo_key or "").lower() == "emendas":
                # Alinha topo da nova página com a posição do título da 1ª página
                y += 25 * mm
        else:
            draw_header_regulamento(c, tipo_key=header_tipo_key or "emendas", setor=header_setor)
            draw_footer_regulamento(c)
            y = start_y
    p.drawOn(c, x, y - h)
    return y - h

def _render_html_to_pdf(c: canvas.Canvas, html_str: str, x: float, y: float, max_width: float, bottom_margin: float, start_y: float, header_tipo_key: str, header_setor: str) -> float:
    if not html_str:
        return y
    styles = getSampleStyleSheet()
    base = ParagraphStyle("Base", parent=styles["Normal"], fontName="Times-Roman", fontSize=12, leading=14, alignment=TA_JUSTIFY)

    paragraphs = []
    for m in re.finditer(r"<p([^>]*)>(.*?)</p>", html_str, flags=re.IGNORECASE | re.DOTALL):
        attrs = m.group(1) or ""
        content = m.group(2) or ""
        align = TA_JUSTIFY
        if re.search(r'align\s*=\s*"(center|centre)"', attrs, flags=re.IGNORECASE):
            align = TA_CENTER
        elif re.search(r'align\s*=\s*"(right)"', attrs, flags=re.IGNORECASE):
            align = TA_RIGHT
        elif re.search(r'align\s*=\s*"(left)"', attrs, flags=re.IGNORECASE):
            align = TA_LEFT
        else:
            mstyle = re.search(r'style\s*=\s*"[^"]*text-align\s*:\s*(left|center|centre|right|justify)[^"]*"', attrs, flags=re.IGNORECASE)
            if mstyle:
                val = mstyle.group(1).lower()
                if val in ("center", "centre"):
                    align = TA_CENTER
                elif val == "right":
                    align = TA_RIGHT
                elif val == "left":
                    align = TA_LEFT
                else:
                    align = TA_JUSTIFY
        style = ParagraphStyle("P", parent=base, alignment=align)
        paragraphs.append((content, style))

    if not paragraphs:
        paragraphs = [(html_str, base)]

    for content, style in paragraphs:
        p = Paragraph(content, style)
        w, h = p.wrap(max_width, A4[1])
        if y - h < bottom_margin:
            if (header_tipo_key or "").lower() not in ("memorandos", "emendas"):
                draw_footer_regulamento(c)
            c.showPage()
            if (header_tipo_key or "").lower() in ("memorandos", "emendas"):
                y = draw_background_regulamento(c, header_tipo_key, header_setor)
                if (header_tipo_key or "").lower() == "emendas":
                    # Alinha topo da nova página com a posição do título da 1ª página
                    y += 25 * mm
            else:
                draw_header_regulamento(c, tipo_key=header_tipo_key or "emendas", setor=header_setor)
                y = start_y
        p.drawOn(c, x, y - h)
        y -= h

    return y

def draw_wrapped_text_left(c: canvas.Canvas, text: str, x: float, y: float, max_width: float, line_height: float, bottom_margin: float, start_y: float, font_name: str, font_size: int, header_tipo_key: str = None, header_setor: str = "") -> float:
    c.setFont(font_name, font_size)
    words = (text or "").split()
    if not words:
        return y

    line = ""
    for w in words:
        test_line = (line + " " + w).strip()
        if c.stringWidth(test_line, font_name, font_size) <= max_width:
            line = test_line
        else:
            if line:
                c.drawString(x, y, line)
                y -= line_height
                if y < bottom_margin:
                    if (header_tipo_key or "").lower() not in ("memorandos", "emendas"):
                        draw_footer_regulamento(c)
                    c.showPage()
                    if (header_tipo_key or "").lower() in ("memorandos", "emendas"):
                        y = draw_background_regulamento(c, header_tipo_key, header_setor)
                        c.setFont(font_name, font_size)
                        # Alinha topo da nova página com a posição do título da 1ª página
                        y += 25 * mm
                    else:
                        draw_header_regulamento(c, tipo_key=header_tipo_key or "emendas", setor=header_setor)
                        c.setFont(font_name, font_size)
                        y = start_y
            line = w

    if line:
        c.drawString(x, y, line)
        y -= line_height
        if y < bottom_margin:
            if (header_tipo_key or "").lower() not in ("memorandos", "emendas"):
                draw_footer_regulamento(c)
            c.showPage()
            if (header_tipo_key or "").lower() in ("memorandos", "emendas"):
                y = draw_background_regulamento(c, header_tipo_key, header_setor)
                c.setFont(font_name, font_size)
                # Alinha topo da nova página com a posição do título da 1ª página
                y += 25 * mm
            else:
                draw_header_regulamento(c, tipo_key=header_tipo_key or "emendas", setor=header_setor)
                c.setFont(font_name, font_size)
                y = start_y

    return y

def draw_wrapped_text_justified(c: canvas.Canvas, text: str, x: float, y: float, max_width: float, line_height: float, bottom_margin: float, start_y: float, font_name: str, font_size: int, header_tipo_key: str = None, header_setor: str = "") -> float:
    c.setFont(font_name, font_size)
    words = (text or "").split()
    if not words:
        return y

    # Monta linhas dentro de max_width
    lines = []
    line = ""
    for w in words:
        test_line = (line + " " + w).strip()
        if c.stringWidth(test_line, font_name, font_size) <= max_width:
            line = test_line
        else:
            if line:
                lines.append(line)
            line = w
    if line:
        lines.append(line)

    space_w = c.stringWidth(" ", font_name, font_size)

    for i, ln in enumerate(lines):
        is_last = (i == len(lines) - 1)
        if not is_last and " " in ln:
            words_in_ln = ln.split(" ")
            gap_count = len(words_in_ln) - 1
            line_width = sum(c.stringWidth(w, font_name, font_size) for w in words_in_ln) + space_w * gap_count
            extra_space = max_width - line_width
            extra_per_space = (extra_space / gap_count) if gap_count > 0 else 0.0

            cx = x
            for j, w in enumerate(words_in_ln):
                c.drawString(cx, y, w)
                if j < len(words_in_ln) - 1:
                    cx += c.stringWidth(w, font_name, font_size) + space_w + extra_per_space
        else:
            c.drawString(x, y, ln)

        y -= line_height
        if y < bottom_margin:
            if (header_tipo_key or "").lower() not in ("memorandos", "emendas"):
                draw_footer_regulamento(c)
            c.showPage()
            if (header_tipo_key or "").lower() in ("memorandos", "emendas"):
                y = draw_background_regulamento(c, header_tipo_key, header_setor)
                c.setFont(font_name, font_size)
                # Alinha topo da nova página com a posição do título da 1ª página
                y += 25 * mm
            else:
                draw_header_regulamento(c, tipo_key=header_tipo_key or "emendas", setor=header_setor)
                c.setFont(font_name, font_size)
                y = start_y

    return y

# Imports necessários para RichText e DatePicker
import wx.richtext as rt
import io

try:
    import wx.adv as wxadv
except Exception:
    wxadv = None

class RegulamentoPanel(wx.Panel):
    def __init__(self, parent, colaborador_data=None):
        super().__init__(parent)
        ensure_storage()
        self.data_store = load_json(REGULAMENTO_JSON)
        # Autor e setor do usuário logado
        self.colaborador_data = colaborador_data or {}
        self.usuario_nome = self.colaborador_data.get('nome', 'Usuário')
        self.usuario_setor = self.colaborador_data.get('setor', 'Geral')
        # Adicionar campos para uso nos PDFs/assinaturas
        self.usuario_cargo = self.colaborador_data.get('cargo', '')
        self.usuario_funcao = self.colaborador_data.get('funcao', '')
        self.usuario_codigo = self.colaborador_data.get('codigo', '')
        # Inicializar dicionário de controles das abas ANTES de construir a UI
        self.tab_controls = {}  # key -> dict com controls (autor_filtro, data_ini, data_fim, setor_ctrl, lista_ctrl)
        self._build_ui()

    def draw_background_regulamento(c: canvas.Canvas, tipo_key: str, setor: str = "") -> None:
        """Desenha o fundo da página para 'emendas' (Huargos) ou 'memorandos' (setor), cobrindo a página inteira."""
        page_w, page_h = A4
        img_path = ""

        if (tipo_key or "").lower() == "memorandos":
            candidates = [
                f"{setor}-fundo.png",
                f"{setor}-fundo.jpg",
                f"{setor}-fundo1.jpg",
            ]
            fallback = ["Huargos-fundo.png", "Huargos-fundo.jpg", "Huargos-fundo1.jpg"]
            for nome in candidates:
                p = os.path.join(ASSETS_IMAGES_DIR, nome)
                if os.path.isfile(p):
                    img_path = p
                    break
            if not img_path:
                for nome in fallback:
                    p = os.path.join(ASSETS_IMAGES_DIR, nome)
                    if os.path.isfile(p):
                        img_path = p
                        break

        elif (tipo_key or "").lower() == "emendas":
            for nome in ["Huargos-fundo.png", "Huargos-fundo.jpg", "Huargos-fundo1.jpg"]:
                p = os.path.join(ASSETS_IMAGES_DIR, nome)
                if os.path.isfile(p):
                    img_path = p
                    break

        if img_path:
            try:
                c.drawImage(img_path, 0, 0, width=page_w, height=page_h, preserveAspectRatio=False, mask='auto')
            except Exception:
                pass
        
    def _build_ui(self):
        main_sizer = wx.BoxSizer(wx.VERTICAL)

        # Botões para abrir Regulamento Interno (Word e PDF)
        btn_sizer = wx.BoxSizer(wx.HORIZONTAL)
        btn_word = wx.Button(self, label="Abrir Regulamento (Word)")
        btn_pdf = wx.Button(self, label="Abrir Regulamento (PDF)")
        btn_word.Bind(wx.EVT_BUTTON, self._abrir_regulamento_word)
        btn_pdf.Bind(wx.EVT_BUTTON, self._abrir_regulamento_pdf)
        btn_sizer.Add(btn_word, 0, wx.ALL, 5)
        btn_sizer.Add(btn_pdf, 0, wx.ALL, 5)
        main_sizer.Add(btn_sizer, 0, wx.ALL, 5)

        # Notebook com abas: Emendas, Requisições, Memorandos
        self.notebook = wx.Notebook(self)
        self.emendas_tab = self._create_tab("emendas", "Emendas ao Regulamento")
        self.requisicoes_tab = self._create_tab("requisicoes", "Requisições")
        self.memorandos_tab = self._create_tab("memorandos", "Memorandos")

        self.notebook.AddPage(self.emendas_tab, "Emendas")
        self.notebook.AddPage(self.requisicoes_tab, "Requisições")
        self.notebook.AddPage(self.memorandos_tab, "Memorandos")

        main_sizer.Add(self.notebook, 1, wx.EXPAND | wx.ALL, 5)
        self.SetSizer(main_sizer)

    def _create_tab(self, key: str, titulo_label: str) -> wx.Panel:
        panel = wx.Panel(self.notebook)
        sizer = wx.BoxSizer(wx.VERTICAL)

        form_sizer = wx.BoxSizer(wx.VERTICAL)
        # Título
        form_line1 = wx.BoxSizer(wx.HORIZONTAL)
        form_line1.Add(wx.StaticText(panel, label="Título:"), 0, wx.ALIGN_CENTER_VERTICAL | wx.ALL, 5)
        titulo_ctrl = wx.TextCtrl(panel, size=(400, -1))
        form_line1.Add(titulo_ctrl, 1, wx.ALL | wx.EXPAND, 5)
        form_sizer.Add(form_line1, 0, wx.EXPAND)

        # Data
        form_line2 = wx.BoxSizer(wx.HORIZONTAL)
        form_line2.Add(wx.StaticText(panel, label="Data:"), 0, wx.ALIGN_CENTER_VERTICAL | wx.ALL, 5)
        if wxadv:
            data_ctrl = wxadv.DatePickerCtrl(panel)
        else:
            data_ctrl = wx.TextCtrl(panel, value=datetime.now().strftime("%d/%m/%Y"), size=(120, -1))
        form_line2.Add(data_ctrl, 0, wx.ALL, 5)
        form_sizer.Add(form_line2, 0, wx.EXPAND)

        # Autor (preenchido com usuário logado)
        form_line3 = wx.BoxSizer(wx.HORIZONTAL)
        form_line3.Add(wx.StaticText(panel, label="Autor:"), 0, wx.ALIGN_CENTER_VERTICAL | wx.ALL, 5)
        autor_ctrl = wx.TextCtrl(panel, size=(300, -1))
        autor_ctrl.SetValue(self.usuario_nome)
        autor_ctrl.SetEditable(False)  # impedir edição manual
        form_line3.Add(autor_ctrl, 0, wx.ALL, 5)
        form_sizer.Add(form_line3, 0, wx.EXPAND)

        # Campo Setor (apenas para Memorandos e Requisições)
        setor_ctrl = None
        if key in ("requisicoes", "memorandos"):
            form_line3b = wx.BoxSizer(wx.HORIZONTAL)
            form_line3b.Add(wx.StaticText(panel, label="Setor:"), 0, wx.ALIGN_CENTER_VERTICAL | wx.ALL, 5)
            setor_ctrl = wx.TextCtrl(panel, size=(300, -1))
            setor_ctrl.SetValue(self.usuario_setor)
            setor_ctrl.SetEditable(False)  # impedir edição manual
            form_line3b.Add(setor_ctrl, 0, wx.ALL, 5)
            form_sizer.Add(form_line3b, 0, wx.EXPAND)

        # Descrição - RichText + toolbar de formatação
        desc_ctrl = None
        if key != "requisicoes":
            form_line4 = wx.BoxSizer(wx.VERTICAL)
            form_line4.Add(wx.StaticText(panel, label="Descrição:"), 0, wx.ALL, 5)

            fmt_sizer = wx.BoxSizer(wx.HORIZONTAL)
            btn_b = wx.Button(panel, label="B")
            btn_i = wx.Button(panel, label="I")
            btn_u = wx.Button(panel, label="U")
            btn_al = wx.Button(panel, label="⯈")
            btn_ac = wx.Button(panel, label="≡")
            btn_ar = wx.Button(panel, label="⯇")
            btn_aj = wx.Button(panel, label="J")
            fmt_sizer.Add(btn_b, 0, wx.ALL, 2)
            fmt_sizer.Add(btn_i, 0, wx.ALL, 2)
            fmt_sizer.Add(btn_u, 0, wx.ALL, 2)
            fmt_sizer.Add(btn_al, 0, wx.ALL, 2)
            fmt_sizer.Add(btn_ac, 0, wx.ALL, 2)
            fmt_sizer.Add(btn_ar, 0, wx.ALL, 2)
            fmt_sizer.Add(btn_aj, 0, wx.ALL, 2)
            form_line4.Add(fmt_sizer, 0, wx.ALL, 5)

            desc_ctrl = rt.RichTextCtrl(panel, style=wx.VSCROLL | wx.HSCROLL | rt.RE_MULTILINE, size=(600, 150))
            form_line4.Add(desc_ctrl, 1, wx.ALL | wx.EXPAND, 5)
            form_sizer.Add(form_line4, 1, wx.EXPAND)

        # Botões de ação (para todas as abas)
        action_sizer = wx.BoxSizer(wx.HORIZONTAL)
        btn_novo = wx.Button(panel, label="Novo")
        btn_salvar = wx.Button(panel, label="Salvar")
        btn_excluir = wx.Button(panel, label="Excluir Selecionado")
        action_sizer.Add(btn_novo, 0, wx.ALL, 5)
        action_sizer.Add(btn_salvar, 0, wx.ALL, 5)
        action_sizer.Add(btn_excluir, 0, wx.ALL, 5)

        if key == "requisicoes":
            # Substitui Exportar PDF por Gerar Word (Setor)
            btn_word_setor = wx.Button(panel, label="Gerar Word (Setor)")
            action_sizer.Add(btn_word_setor, 0, wx.ALL, 5)
        else:
            # Mantém exportação de PDF nas demais abas
            btn_export_sel = wx.Button(panel, label="Exportar PDF (Selecionado)")
            btn_export_all = wx.Button(panel, label="Exportar PDF (Todos - filtro)")
            action_sizer.Add(btn_export_sel, 0, wx.ALL, 5)
            action_sizer.Add(btn_export_all, 0, wx.ALL, 5)

        # Área de filtro (autor e intervalo de datas) – para todas as abas
        filtro_sizer = wx.StaticBoxSizer(wx.StaticBox(panel, label="Pesquisa e Filtro"), wx.HORIZONTAL)
        filtro_autor = wx.TextCtrl(panel, size=(200, -1))
        filtro_sizer.Add(wx.StaticText(panel, label="Autor:"), 0, wx.ALIGN_CENTER_VERTICAL | wx.ALL, 5)
        filtro_sizer.Add(filtro_autor, 0, wx.ALL, 5)
    
        # Controles de data
        if wxadv:
            filtro_data_ini = wxadv.DatePickerCtrl(panel)
            filtro_data_fim = wxadv.DatePickerCtrl(panel)
            dt_ini = wx.DateTime(); dt_ini.Set(3, 2, 2013)  # 03/03/2013
            filtro_data_ini.SetValue(dt_ini)
            filtro_data_fim.SetValue(wx.DateTime.Now())  # data final padrão: hoje
            filtro_sizer.Add(wx.StaticText(panel, label="De:"), 0, wx.ALIGN_CENTER_VERTICAL | wx.ALL, 5)
            filtro_sizer.Add(filtro_data_ini, 0, wx.ALL, 5)
            filtro_sizer.Add(wx.StaticText(panel, label="Até:"), 0, wx.ALIGN_CENTER_VERTICAL | wx.ALL, 5)
            filtro_sizer.Add(filtro_data_fim, 0, wx.ALL, 5)
        else:
            filtro_data_ini = wx.TextCtrl(panel, value="03/03/2013", size=(120, -1))
            filtro_data_fim = wx.TextCtrl(panel, value=datetime.now().strftime("%d/%m/%Y"), size=(120, -1))  # hoje
            filtro_sizer.Add(wx.StaticText(panel, label="De:"), 0, wx.ALIGN_CENTER_VERTICAL | wx.ALL, 5)
            filtro_sizer.Add(filtro_data_ini, 0, wx.ALL, 5)
            filtro_sizer.Add(wx.StaticText(panel, label="Até:"), 0, wx.ALIGN_CENTER_VERTICAL | wx.ALL, 5)
            filtro_sizer.Add(filtro_data_fim, 0, wx.ALL, 5)
    
        # Botões de filtro (para todas as abas)
        btn_filtrar = wx.Button(panel, label="Filtrar")
        btn_limpar = wx.Button(panel, label="Limpar")
        filtro_sizer.Add(btn_filtrar, 0, wx.ALL, 5)
        filtro_sizer.Add(btn_limpar, 0, wx.ALL, 5)
    
        # Lista de itens cadastrados
        lista_ctrl = wx.ListBox(panel, size=(600, 150))
        # Removido o popular direto para aplicar filtro inicial após registrar os controles
        # self._popular_lista(lista_ctrl, key)
    
        # Bind events
        btn_novo.Bind(
            wx.EVT_BUTTON,
            lambda e, k=key, t=titulo_ctrl, d=desc_ctrl, a=autor_ctrl, dt=data_ctrl, s=setor_ctrl, l=lista_ctrl:
                self._novo_item(k, t, d, a, dt, s, l)
        )
        btn_salvar.Bind(wx.EVT_BUTTON, lambda e, k=key, t=titulo_ctrl, d=desc_ctrl, a=autor_ctrl, dt=data_ctrl, s=setor_ctrl, l=lista_ctrl: self._salvar_item(k, t, d, a, dt, s, l))
        btn_excluir.Bind(wx.EVT_BUTTON, lambda e, k=key, l=lista_ctrl: self._excluir_item(k, l))
        lista_ctrl.Bind(wx.EVT_LISTBOX, lambda e, k=key, l=lista_ctrl, t=titulo_ctrl, d=desc_ctrl, a=autor_ctrl, dt=data_ctrl, s=setor_ctrl: self._carregar_item_selecionado(k, l, t, d, a, dt, s))
        # Duplo clique para abrir PDF (Requisições)
        lista_ctrl.Bind(wx.EVT_LISTBOX_DCLICK, lambda e, k=key, l=lista_ctrl: self._abrir_pdf_item(k, l))
        btn_filtrar.Bind(wx.EVT_BUTTON, lambda e, k=key, l=lista_ctrl: self._aplicar_filtro(k, l))
        btn_limpar.Bind(wx.EVT_BUTTON, lambda e, k=key, l=lista_ctrl, fa=filtro_autor, fi=filtro_data_ini, ff=filtro_data_fim: self._limpar_filtro(k, l, fa, fi, ff))

        if key == "requisicoes":
            btn_word_setor.Bind(wx.EVT_BUTTON, lambda e, k=key, l=lista_ctrl: self._gerar_word_selecionado(k, l))
        else:
            btn_export_sel.Bind(wx.EVT_BUTTON, lambda e, k=key, l=lista_ctrl: self._exportar_pdf_selecionado(k, l))
            btn_export_all.Bind(wx.EVT_BUTTON, lambda e, k=key: self._exportar_pdf_todos_filtrados(k))
    
        # Montar layout
        sizer.Add(form_sizer, 0, wx.EXPAND | wx.ALL, 5)
        sizer.Add(action_sizer, 0, wx.ALL, 5)
        sizer.Add(filtro_sizer, 0, wx.EXPAND | wx.ALL, 5)
        sizer.Add(wx.StaticText(panel, label=f"Itens cadastrados - {titulo_label}"), 0, wx.ALL, 5)
        sizer.Add(lista_ctrl, 1, wx.EXPAND | wx.ALL, 5)

        # Guardar referências dos controles da aba
        self.tab_controls[key] = {
            "titulo_ctrl": titulo_ctrl,
            "desc_ctrl": desc_ctrl,
            "autor_ctrl": autor_ctrl,
            "data_ctrl": data_ctrl,
            "setor_ctrl": setor_ctrl,
            "lista_ctrl": lista_ctrl,
            "filtro_autor": filtro_autor,
            "filtro_data_ini": filtro_data_ini,
            "filtro_data_fim": filtro_data_fim
        }
        # Aplicar filtro inicial com data padrão 03/03/2013
        self._aplicar_filtro(key, lista_ctrl)
    
        panel.SetSizer(sizer)
        return panel

    def _popular_lista(self, lista_ctrl: wx.ListBox, key: str):
        lista_ctrl.Clear()
        items = self.data_store.get(key, [])
        # Aplicar filtro se definido
        filtros = self.tab_controls.get(key, {})
        autor_filt = filtros.get("filtro_autor")
        data_ini_ctrl = filtros.get("filtro_data_ini")
        data_fim_ctrl = filtros.get("filtro_data_fim")

        def parse_date(s: str):
            try:
                return datetime.strptime(s, "%d/%m/%Y")
            except Exception:
                return None

        autor_val = autor_filt.GetValue().strip().lower() if autor_filt else ""
        if wxadv and isinstance(data_ini_ctrl, wxadv.DatePickerCtrl):
            di = data_ini_ctrl.GetValue(); data_ini = datetime(di.GetYear(), di.GetMonth()+1, di.GetDay())
        else:
            data_ini = parse_date(data_ini_ctrl.GetValue().strip()) if data_ini_ctrl else None

        if wxadv and isinstance(data_fim_ctrl, wxadv.DatePickerCtrl):
            df = data_fim_ctrl.GetValue(); data_fim = datetime(df.GetYear(), df.GetMonth()+1, df.GetDay())
        else:
            data_fim = parse_date(data_fim_ctrl.GetValue().strip()) if data_fim_ctrl else None

        # Filtrar
        filtrados = []
        for item in items:
            ok = True
            if autor_val:
                ok = ok and autor_val in (item.get("autor", "").lower())
            if data_ini or data_fim:
                d = parse_date(item.get("data", ""))
                if d:
                    if data_ini and d < data_ini:
                        ok = False
                    if data_fim and d > data_fim:
                        ok = False
                else:
                    ok = False
            if ok:
                filtrados.append(item)

        for item in filtrados:
            titulo = item.get("titulo", "(sem título)")
            data_str = item.get("data", "")
            numero = item.get("numero", "")
            lista_ctrl.Append(f"{data_str} - {numero} - {titulo}")

    def _aplicar_filtro(self, key: str, lista_ctrl: wx.ListBox):
        self._popular_lista(lista_ctrl, key)

    def _limpar_filtro(self, key: str, lista_ctrl: wx.ListBox, filtro_autor, filtro_ini, filtro_fim):
        # Autor vazio
        filtro_autor.SetValue("")
        # Resetar datas para padrões: início 03/03/2013 e fim hoje
        if wxadv and isinstance(filtro_ini, wxadv.DatePickerCtrl):
            dt_ini = wx.DateTime(); dt_ini.Set(3, 2, 2013)  # 03/03/2013
            filtro_ini.SetValue(dt_ini)
        else:
            filtro_ini.SetValue("03/03/2013")
    
        if wxadv and isinstance(filtro_fim, wxadv.DatePickerCtrl):
            filtro_fim.SetValue(wx.DateTime.Now())
        else:
            filtro_fim.SetValue(datetime.now().strftime("%d/%m/%Y"))
    
        self._popular_lista(lista_ctrl, key)

    def _excluir_item(self, key: str, lista_ctrl: wx.ListBox):
        """
        Exclui o item selecionado na lista, com confirmação.
        Identifica o item de forma robusta pelo número (ex.: R-001.2025) exibido na lista.
        """
        idx = lista_ctrl.GetSelection()
        if idx == wx.NOT_FOUND:
            wx.MessageBox("Selecione um item para excluir.", "Aviso", wx.OK | wx.ICON_INFORMATION)
            return

        # Extrai número da string exibida na lista para evitar inconsistências com filtros
        try:
            item_str = lista_ctrl.GetString(idx)
        except Exception:
            item_str = ""
        numero = ""
        titulo_list = ""
        partes = item_str.split(" - ")
        if len(partes) >= 3:
            # Formato esperado: "data - numero - titulo"
            numero = partes[1].strip()
            titulo_list = partes[2].strip()

        lista = self.data_store.get(key, [])
        if not lista:
            wx.MessageBox("Nenhum item encontrado para exclusão.", "Aviso", wx.OK | wx.ICON_INFORMATION)
            return

        # Localiza índice do item no data_store pelo número
        item_index = None
        if numero:
            for i, it in enumerate(lista):
                if (it.get("numero", "") or "").strip() == numero:
                    item_index = i
                    break

        # Fallback: usa o índice da seleção (menos robusto, mas evita travar)
        if item_index is None and 0 <= idx < len(lista):
            item_index = idx

        if item_index is None:
            wx.MessageBox("Item não encontrado para exclusão. Reaplique o filtro e tente novamente.", "Aviso", wx.OK | wx.ICON_INFORMATION)
            return

        item = lista[item_index]
        titulo = item.get("titulo", "")
        numero_real = item.get("numero", "")
        data_str = item.get("data", "")

        # Confirmação
        dlg = wx.MessageDialog(
            self,
            f"Deseja realmente excluir o item?\n\n{data_str} - {numero_real} - {titulo}",
            "Confirmar exclusão",
            style=wx.YES_NO | wx.NO_DEFAULT | wx.ICON_WARNING
        )
        res = dlg.ShowModal()
        dlg.Destroy()
        if res != wx.ID_YES:
            return

        # Remove do armazenamento e salva
        try:
            del lista[item_index]
            self.data_store[key] = lista
            save_json(REGULAMENTO_JSON, self.data_store)
        except Exception as e:
            wx.MessageBox(f"Erro ao excluir o item:\n{e}", "Erro", wx.OK | wx.ICON_ERROR)
            return

        # Atualiza a lista e limpa os campos da aba
        self._popular_lista(lista_ctrl, key)
        lista_ctrl.SetSelection(wx.NOT_FOUND)

        controls = self.tab_controls.get(key, {})
        t = controls.get("titulo_ctrl")
        d = controls.get("desc_ctrl")
        a = controls.get("autor_ctrl")
        s = controls.get("setor_ctrl")
        dt_ctrl = controls.get("data_ctrl")

        if t: t.SetValue("")
        if d: d.Clear()
        if a: a.SetValue(self.usuario_nome)
        if s: s.SetValue(self.usuario_setor)
        if dt_ctrl:
            if wxadv and isinstance(dt_ctrl, wxadv.DatePickerCtrl):
                dt_ctrl.SetValue(wx.DateTime.Now())
            else:
                dt_ctrl.SetValue(datetime.now().strftime("%d/%m/%Y"))

        wx.MessageBox("Item excluído com sucesso.", "Sucesso", wx.OK | wx.ICON_INFORMATION)

    def _novo_item(self, key: str, titulo_ctrl: wx.TextCtrl, desc_ctrl: wx.TextCtrl, autor_ctrl: wx.TextCtrl, data_ctrl, setor_ctrl, lista_ctrl: wx.ListBox):
        titulo_ctrl.SetValue("")
        if desc_ctrl is not None:
            desc_ctrl.SetValue("")
        # Autor e setor sempre do usuário atual
        autor_ctrl.SetValue(self.usuario_nome)
        if setor_ctrl is not None:
            setor_ctrl.SetValue(self.usuario_setor)
        # Resetar data para hoje
        if wxadv and isinstance(data_ctrl, wxadv.DatePickerCtrl):
            data_ctrl.SetValue(wx.DateTime.Now())
        else:
            data_ctrl.SetValue(datetime.now().strftime("%d/%m/%Y"))
        titulo_ctrl.SetFocus()

    def _gerar_numero(self, key: str, data_str: str) -> str:
        """Gera número sequencial por tipo e ano: E-YYYY.NNN / M-YYYY.NNN / R-YYYY.NNN."""
        mapa_prefixo = {"emendas": "E", "memorandos": "M", "requisicoes": "R"}
        prefixo = mapa_prefixo.get(key, "X")
        try:
            ano = datetime.strptime(data_str, "%d/%m/%Y").year
        except Exception:
            ano = datetime.now().year

        existentes = [i.get("numero","") for i in self.data_store.get(key, []) if i.get("numero","").startswith(f"{prefixo}-{ano}")]
        max_n = 0
        for n in existentes:
            try:
                seq = int(n.split(".")[-1])
                max_n = max(max_n, seq)
            except Exception:
                pass
        novo_seq = max_n + 1
        return f"{prefixo}-{ano}.{novo_seq:03d}"

    def _salvar_item(self, key: str, titulo_ctrl: wx.TextCtrl, desc_ctrl: wx.TextCtrl, autor_ctrl: wx.TextCtrl, data_ctrl, setor_ctrl, lista_ctrl: wx.ListBox):
        titulo = titulo_ctrl.GetValue().strip()
        # Para requisições, não há descrição
        if key == "requisicoes" or desc_ctrl is None:
            descricao = ""
            descricao_xml = ""
            descricao_html = ""
        else:
            descricao = desc_ctrl.GetValue().strip()
            # Garantir handlers XML e HTML
            if rt.RichTextBuffer.FindHandlerByType(rt.RICHTEXT_TYPE_XML) is None:
                rt.RichTextBuffer.AddHandler(rt.RichTextXMLHandler())
            if rt.RichTextBuffer.FindHandlerByType(rt.RICHTEXT_TYPE_HTML) is None:
                rt.RichTextBuffer.AddHandler(rt.RichTextHTMLHandler())

            buffer = desc_ctrl.GetBuffer()
            # XML
            xmlhandler = buffer.FindHandlerByType(rt.RICHTEXT_TYPE_XML)
            descricao_xml = ""
            try:
                with io.BytesIO() as stream:
                    xmlhandler.SaveFile(buffer, stream)
                    descricao_xml = stream.getvalue().decode("utf-8", errors="ignore")
            except Exception:
                descricao_xml = ""

            # HTML (sem header/footer)
            htmlhandler = buffer.FindHandlerByType(rt.RICHTEXT_TYPE_HTML)
            try:
                htmlhandler.SetFlags(rt.RICHTEXT_HANDLER_NO_HEADER_FOOTER | rt.RICHTEXT_HANDLER_USE_CSS)
            except Exception:
                pass
            descricao_html = ""
            try:
                with io.BytesIO() as stream:
                    htmlhandler.SaveFile(buffer, stream)
                    descricao_html = stream.getvalue().decode("utf-8", errors="ignore")
            except Exception:
                descricao_html = ""

        autor = self.usuario_nome
        if isinstance(data_ctrl, wxadv.DatePickerCtrl):
            dt = data_ctrl.GetValue()
            data_str = f"{dt.GetDay():02d}/{dt.GetMonth()+1:02d}/{dt.GetYear()}"
        else:
            data_str = data_ctrl.GetValue().strip()

        if not titulo:
            wx.MessageBox("Informe o título.", "Aviso", wx.OK | wx.ICON_INFORMATION)
            return
        # Descrição obrigatória apenas para emendas e memorandos
        if key != "requisicoes" and not descricao:
            wx.MessageBox("Informe a descrição.", "Aviso", wx.OK | wx.ICON_INFORMATION)
            return

        numero = self._gerar_numero(key, data_str)
        setor = self.usuario_setor if key in ("requisicoes", "memorandos") else ""
        novo = {
            "titulo": titulo,
            "descricao": descricao,
            "descricao_xml": descricao_xml,
            "descricao_html": descricao_html,
            "autor": autor,
            "data": data_str,
            "numero": numero,
            "tipo": key,
            "setor": setor,
            "criado_em": datetime.now().isoformat(timespec="seconds")
        }
        lista = self.data_store.get(key, [])
        lista.append(novo)
        self.data_store[key] = lista
        save_json(REGULAMENTO_JSON, self.data_store)
        self._popular_lista(lista_ctrl, key)
        wx.MessageBox(f"Registro salvo com sucesso.\nNúmero: {numero}", "Sucesso", wx.OK | wx.ICON_INFORMATION)

    def _carregar_item_selecionado(self, key: str, lista_ctrl: wx.ListBox, titulo_ctrl: wx.TextCtrl, desc_ctrl: wx.TextCtrl, autor_ctrl: wx.TextCtrl, data_ctrl, setor_ctrl):
        idx = lista_ctrl.GetSelection()
        if idx == wx.NOT_FOUND:
            return
        item = self.data_store.get(key, [])[idx]
        titulo_ctrl.SetValue(item.get("titulo", ""))

        # Apenas carrega descrição se houver controle (não há na aba Requisições)
        if desc_ctrl is not None:
            desc_ctrl.Clear()
            xml_str = item.get("descricao_xml", "") or ""
            html_str = item.get("descricao_html", "") or ""
            text_loaded = False
            if xml_str.strip():
                try:
                    if rt.RichTextBuffer.FindHandlerByType(rt.RICHTEXT_TYPE_XML) is None:
                        rt.RichTextBuffer.AddHandler(rt.RichTextXMLHandler())
                    buffer = desc_ctrl.GetBuffer()
                    xmlhandler = buffer.FindHandlerByType(rt.RICHTEXT_TYPE_XML)
                    with io.BytesIO(xml_str.encode("utf-8", errors="ignore")) as stream:
                        xmlhandler.LoadFile(buffer, stream)
                    if desc_ctrl.GetValue().strip():
                        text_loaded = True
                except Exception:
                    pass
            if not text_loaded and isinstance(html_str, str) and html_str.strip():
                import re
                texto_simples = re.sub(r"<br\s*/?>", "\n", html_str, flags=re.IGNORECASE)
                texto_simples = re.sub(r"<[^>]+>", "", texto_simples)
                desc_ctrl.SetValue(texto_simples.strip())
                text_loaded = True
            if not text_loaded:
                desc_ctrl.SetValue(item.get("descricao", ""))

        autor_ctrl.SetValue(item.get("autor", ""))
        if setor_ctrl:
            setor_ctrl.SetValue(item.get("setor", ""))
        data_str = item.get("data", "")
        if isinstance(data_ctrl, wxadv.DatePickerCtrl):
            try:
                d, m, y = data_str.split("/")
                dt = wx.DateTime()
                dt.Set(int(d), int(m)-1, int(y))
                data_ctrl.SetValue(dt)
            except Exception:
                pass
        else:
            data_ctrl.SetValue(data_str)

    def _exportar_pdf_selecionado(self, key: str, lista_ctrl: wx.ListBox):
        idx = lista_ctrl.GetSelection()
        if idx == wx.NOT_FOUND:
            wx.MessageBox("Selecione um item para exportar.", "Aviso", wx.OK | wx.ICON_INFORMATION)
            return
        item = self.data_store.get(key, [])[idx]
        # Direciona para os geradores específicos
        if key == "emendas":
            self._gerar_pdf_emenda(item)
        elif key == "memorandos":
            self._gerar_pdf_memorando(item)
        else:
            wx.MessageBox("Este tipo não possui exportação de PDF.", "Aviso", wx.OK | wx.ICON_INFORMATION)

    def _exportar_pdf_todos_filtrados(self, key: str):
        # Exporta todos os itens após aplicar filtro atual
        filtros = self.tab_controls.get(key, {})
        lista_ctrl = filtros.get("lista_ctrl")
        if not lista_ctrl:
            return
        mostrados = [lista_ctrl.GetString(i) for i in range(lista_ctrl.GetCount())]
        itens = self.data_store.get(key, [])
        for s in mostrados:
            partes = s.split(" - ")
            numero = partes[1] if len(partes) >= 2 else ""
            item = next((it for it in itens if it.get("numero","") == numero), None)
            if item:
                if key == "emendas":
                    self._gerar_pdf_emenda(item)
                elif key == "memorandos":
                    self._gerar_pdf_memorando(item)
                else:
                    wx.MessageBox("Este tipo não possui exportação de PDF.", "Aviso", wx.OK | wx.ICON_INFORMATION)
        wx.MessageBox("Exportação concluída.", "Sucesso", wx.OK | wx.ICON_INFORMATION)

    def _abrir_regulamento_word(self, event):
        """
        Abre o arquivo do Regulamento Interno em Word, se existir.
        """
        try:
            if os.path.exists(REGULAMENTO_DOCX):
                try:
                    os.startfile(REGULAMENTO_DOCX)
                except Exception as e:
                    wx.MessageBox(f"Erro ao abrir Word: {e}", "Erro", wx.OK | wx.ICON_ERROR)
            else:
                wx.MessageBox(f"Arquivo não encontrado:\n{REGULAMENTO_DOCX}", "Arquivo ausente", wx.OK | wx.ICON_WARNING)
        except Exception as e:
            wx.MessageBox(f"Falha ao processar abertura do Word: {e}", "Erro", wx.OK | wx.ICON_ERROR)

    def _abrir_regulamento_pdf(self, event):
        """
        Abre o arquivo do Regulamento Interno em PDF, se existir.
        """
        try:
            if os.path.exists(REGULAMENTO_PDF):
                try:
                    os.startfile(REGULAMENTO_PDF)
                except Exception as e:
                    wx.MessageBox(f"Erro ao abrir PDF: {e}", "Erro", wx.OK | wx.ICON_ERROR)
            else:
                wx.MessageBox(f"Arquivo não encontrado:\n{REGULAMENTO_PDF}", "Arquivo ausente", wx.OK | wx.ICON_WARNING)
        except Exception as e:
            wx.MessageBox(f"Falha ao processar abertura do PDF: {e}", "Erro", wx.OK | wx.ICON_ERROR)

    def _draw_setor_header_image(self, c, setor: str):
        """Desenha a imagem de cabeçalho do setor no topo e retorna a Y inicial do conteúdo."""
        try:
            import os
            from reportlab.lib.pagesizes import A4
            from reportlab.lib.units import mm
            from reportlab.lib.utils import ImageReader

            base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
            images_dir = os.path.join(base_dir, "assets", "images")
            candidatos = [
                f"{setor} - Cabeçalho.png",
                f"{setor} - Cabecalho.png",
                f"{setor} - Cabeçalho.jpg",
                f"{setor} - Cabecalho.jpg",
                f"{setor} - Cabeçalho.jpeg",
                f"{setor} - Cabecalho.jpeg",
            ]
            img_path = None
            for nome in candidatos:
                p = os.path.join(images_dir, nome)
                if os.path.isfile(p):
                    img_path = p
                    break

            if not img_path:
                # Fallback para o cabeçalho padrão
                draw_header_regulamento(c, tipo_key="memorandos", setor=setor)
                return A4[1] - 50 * mm

            # Desenha exatamente com o mesmo tamanho e posição do cabeçalho de EMENDA
            # (x=15mm, y=page_h - 50mm, width=90mm, height=65mm)
            page_w, page_h = A4
            c.drawImage(
                img_path,
                15 * mm,
                page_h - 50 * mm,
                width=90 * mm,
                height=65 * mm,
                preserveAspectRatio=True,
                mask="auto",
            )

            # Retorna o mesmo Y inicial utilizado nas EMENDAS
            return A4[1] - 50 * mm

        except Exception:
            # Em caso de erro, usa cabeçalho padrão
            draw_header_regulamento(c, tipo_key="memorandos", setor=setor)
            return A4[1] - 50 * mm

    def _draw_paragraph_on_canvas(c, text, x, y, max_width, style, bottom_margin, start_y, header_tipo_key, header_setor):
        from reportlab.platypus import Paragraph
        from reportlab.lib.styles import ParagraphStyle

        # Sanitiza HTML para evitar erros de fonte e tags não suportadas
        sanitized_text = _sanitize_html_for_reportlab(text)

        p = Paragraph(sanitized_text, style)
        w, h = p.wrap(max_width, y)
        if y - h < bottom_margin:
            draw_footer_regulamento(c)
            c.showPage()
            if header_tipo_key == "memorandos":
                # Reaplica cabeçalho com imagem do setor, se aplicável
                try:
                    y = self._draw_setor_header_image(c, header_setor)
                except Exception:
                    draw_header_regulamento(c, tipo_key=header_tipo_key, setor=header_setor)
                    y = start_y
            else:
                draw_header_regulamento(c, tipo_key=header_tipo_key, setor=header_setor)
                y = start_y
            w, h = p.wrap(max_width, y)
        p.drawOn(c, x, y - h)
        y -= h
        return y

    def _gerar_pdf_emenda(self, item: dict):
        # Importes necessários no início da função para evitar UnboundLocalError
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.units import mm
        from reportlab.pdfgen import canvas

        numero = item.get("numero", "")
        data_str = item.get("data", "")
        titulo = item.get("titulo", "")
        autor = item.get("autor", "")
        setor = item.get("setor", "")
        descricao = item.get("descricao", "") or ""

        # Data por extenso
        try:
            dt_pub = datetime.strptime(data_str, "%d/%m/%Y")
        except Exception:
            dt_pub = datetime.now()
        try:
            data_ext = data_extenso(dt_pub)
        except Exception:
            data_ext = dt_pub.strftime("%d de %B de %Y")
        ano = dt_pub.year

        # Saída
        out_dir = os.path.join(REG_DOCS_DIR, "Emendas")
        os.makedirs(out_dir, exist_ok=True)
        path_pdf = os.path.join(out_dir, f"{numero}.pdf")

        c = canvas.Canvas(path_pdf, pagesize=A4)

        # Fundo Huargos (sem cabeçalho/rodapé), com Y inicial mais baixo
        y = draw_background_regulamento(c, tipo_key="emendas", setor="Huargos")

        # Margens mais largas para respeitar o gabarito do fundo
        left_margin = 30 * mm
        right_margin = 30 * mm
        bottom_margin = 25 * mm

        max_width = A4[0] - left_margin - right_margin
        half_width = max_width / 2.0
        start_y_base = y + 20 * mm

        # 1ª Linha: título
        c.setFont("Times-Bold", 12)
        c.drawString(left_margin, y + 20 * mm, f"Emenda ao Regulamento Interno de Huargos nº {numero}")
        y -= -5 * mm

        # 2ª Linha: título (direita)
        c.setFont("Times-Bold", 12)
        c.drawRightString(left_margin + max_width, y, titulo)
        y -= 7 * mm

        # 3ª Linha: publicado
        c.setFont("Times-Bold", 12)
        c.drawRightString(left_margin + max_width, y, f"Publicado em: {data_ext}")
        y -= 10 * mm

        # Intro em meia largura
        cargo = getattr(self, "usuario_funcao", "") or getattr(self, "usuario_cargo", "") or item.get("cargo", "")
        intro_html = f'O <b>{cargo}, {autor}</b>, pelo poder que a ele cabe, vem por meio deste apresentar esta emenda, a qual reza que:'
        ps_intro = ParagraphStyle("IntroEmenda", fontName="Times-Roman", fontSize=12, leading=14, alignment=TA_JUSTIFY)
        p_intro = Paragraph(intro_html, ps_intro)
        w, h = p_intro.wrap(half_width, A4[1])
        if y - h < bottom_margin:
            c.showPage()
            y = draw_background_regulamento(c, tipo_key="emendas", setor="Huargos")
            w, h = p_intro.wrap(half_width, A4[1])
        p_intro.drawOn(c, left_margin, y - h)
        y -= h

        # Espaço
        y -= 14 * mm
        if y < bottom_margin:
            c.showPage()
            y = draw_background_regulamento(c, tipo_key="emendas", setor="Huargos")

        # Corpo — JUSTIFICADO
        c.setFont("Times-Roman", 12)
        for raw_line in (descricao or "").splitlines():
            line = raw_line.strip()
            if not line:
                y -= 7 * mm
                if y < bottom_margin:
                    c.showPage()
                    c.setFont("Times-Roman", 12)
                    y = draw_background_regulamento(c, tipo_key="emendas", setor="Huargos")
                continue

            y = draw_wrapped_text_justified(
                c,
                line,
                x=left_margin,
                y=y,
                max_width=max_width,
                line_height=7 * mm,
                bottom_margin=bottom_margin,
                start_y=start_y_base,
                font_name="Times-Roman",
                font_size=12,
                header_tipo_key="emendas",
                header_setor="Huargos"
            )

        # Salvar sem rodapé e sem assinatura
        c.save()
        wx.MessageBox(f"PDF gerado:\n{path_pdf}", "Sucesso", wx.OK | wx.ICON_INFORMATION)

    def _gerar_pdf_memorando(self, item: dict):
        # Importes necessários no início da função para evitar UnboundLocalError
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.units import mm
        from reportlab.pdfgen import canvas

        numero = item.get("numero", "")
        data_str = item.get("data", "")
        titulo = item.get("titulo", "")
        autor = item.get("autor", "")
        setor = item.get("setor", "")
        descricao = item.get("descricao", "") or ""
        descricao_html = item.get("descricao_html") or ""

        # Data por extenso
        try:
            dt_pub = datetime.strptime(data_str, "%d/%m/%Y")
        except Exception:
            dt_pub = datetime.now()
        try:
            data_ext = data_extenso(dt_pub)
        except Exception:
            data_ext = dt_pub.strftime("%d de %B de %Y")
        ano = dt_pub.year

        # Saída
        out_dir = os.path.join(REG_DOCS_DIR, "Memorandos")
        os.makedirs(out_dir, exist_ok=True)
        path_pdf = os.path.join(out_dir, f"{numero}.pdf")

        c = canvas.Canvas(path_pdf, pagesize=A4)

        # Apenas fundo do setor (sem cabeçalho/rodapé)
        y = draw_background_regulamento(c, tipo_key="memorandos", setor=setor) + 25 * mm
        # Margens ajustadas para memorandos (iguais às emendas)
        left_margin = 30 * mm
        right_margin = 30 * mm
        bottom_margin = 25 * mm
        max_width = A4[0] - left_margin - right_margin
        start_y_base = y

        # Bloco superior: esquerda, labels em negrito
        c.setFont("Times-Bold", 12)
        c.drawString(left_margin, y, "MEMORANDO")
        y -= 7 * mm

        c.setFont("Times-Bold", 12)
        label = "Numero: "
        c.drawString(left_margin, y, label)
        x2 = left_margin + c.stringWidth(label, "Times-Bold", 12)
        c.setFont("Times-Roman", 12)
        c.drawString(x2, y, numero)
        y -= 7 * mm

        c.setFont("Times-Bold", 12)
        label = "Data: "
        c.drawString(left_margin, y, label)
        x2 = left_margin + c.stringWidth(label, "Times-Bold", 12)
        c.setFont("Times-Roman", 12)
        c.drawString(x2, y, data_str)
        y -= 7 * mm

        c.setFont("Times-Bold", 12)
        label = "Assunto: "
        c.drawString(left_margin, y, label)
        x2 = left_margin + c.stringWidth(label, "Times-Bold", 12)
        c.setFont("Times-Roman", 12)
        c.drawString(x2, y, titulo)
        y -= 14 * mm

        # Corpo do memorando: usa rich text (HTML) se existir, preservando negrito/itálico/sublinhado, e em tamanho mais legível
        ps_body = ParagraphStyle("MemorandoBody", fontName="Times-Roman", fontSize=12, leading=15, alignment=TA_LEFT)
        corpo_html = (descricao_html.strip() if isinstance(descricao_html, str) and descricao_html.strip()
                      else (descricao or "").replace("\n", "<br/>"))
        sanitized = self._sanitize_html_for_reportlab(corpo_html)
        p = Paragraph(sanitized, ps_body)
        w, h = p.wrap(max_width, A4[1])
        if y - h < bottom_margin:
            c.showPage()
            y = draw_background_regulamento(c, tipo_key="memorandos", setor=setor)
            # Alinha topo da nova página com a posição do título da 1ª página
            y += 25 * mm
            w, h = p.wrap(max_width, A4[1])
        p.drawOn(c, left_margin, y - h)
        y -= h

        # Espaço de duas linhas
        y -= 14 * mm
        if y < bottom_margin:
            c.showPage()
            y = draw_background_regulamento(c, tipo_key="memorandos", setor=setor)
            # Alinha topo da nova página com a posição do título da 1ª página
            y += 25 * mm

        # "Belém/PA, {data por extenso}"
        c.setFont("Times-Bold", 12)
        c.drawString(left_margin, y, f"Belém/PA, {data_ext}")
        y -= 21 * mm

        if y < bottom_margin:
            c.showPage()
            y = draw_background_regulamento(c, tipo_key="memorandos", setor=setor)

        # Assinatura visível removida — apenas texto
        nome_ass = autor or getattr(self, "usuario_nome", "") or ""
        funcao_ass = getattr(self, "usuario_funcao", "") or getattr(self, "usuario_cargo", "") or ""
        codigo_ass = getattr(self, "usuario_codigo", "") or item.get("codigo", "") or ""

        c.setFont("Times-Bold", 12)
        c.drawString(left_margin, y, nome_ass)
        y -= 7 * mm
        c.drawString(left_margin, y, funcao_ass)
        y -= 7 * mm
        c.drawString(left_margin, y, codigo_ass)
        y -= 7 * mm

        # Salvar sem assinatura
        c.save()

        wx.MessageBox(f"PDF gerado:\n{path_pdf}", "Sucesso", wx.OK | wx.ICON_INFORMATION)

    def _sanitize_html_for_reportlab(self, text: str) -> str:
        try:
            import re
            s = text or ""

            def _map_face(face: str) -> str:
                f = (face or "").strip().lower()
                mapping = {
                    "segoe ui": "Helvetica",
                    "arial": "Helvetica",
                    "calibri": "Helvetica",
                    "verdana": "Helvetica",
                    "tahoma": "Helvetica",
                    "times new roman": "Times-Roman",
                    "times": "Times-Roman",
                    "georgia": "Times-Roman",
                    "courier new": "Courier",
                    "courier": "Courier",
                    "monospace": "Courier",
                    "serif": "Times-Roman",
                    "sans-serif": "Helvetica",
                }
                return mapping.get(f, "Times-Roman")

            # Normaliza fonte
            s = re.sub(r'face="([^"]+)"', lambda m: f'face="{_map_face(m.group(1))}"', s, flags=re.IGNORECASE)

            # Remove estilos inline (inclui font-size de <span style="...">)
            s = re.sub(r'style="[^"]*"', "", s, flags=re.IGNORECASE)

            # Remove atributos de tamanho em tags <font>
            s = re.sub(r'size\s*=\s*"[^"]*"', "", s, flags=re.IGNORECASE)
            s = re.sub(r'size\s*=\s*\d+', "", s, flags=re.IGNORECASE)
            s = re.sub(r'pointsize\s*=\s*"[^\"]*"', "", s, flags=re.IGNORECASE)

            # Converte parágrafos para quebra de linha simples (para evitar blocos com altura excessiva)
            s = re.sub(r'<p[^>]*>', "", s, flags=re.IGNORECASE)
            s = re.sub(r'</p>', '<br/>', s, flags=re.IGNORECASE)

            return s
        except Exception:
            return text or ""
            
    def _gerar_word_selecionado(self, key: str, lista_ctrl: wx.ListBox):
        """
        Abre o modelo Word do setor (.dotx) em REQ_TEMPLATES_DIR para a requisição selecionada.
        """
        if key != "requisicoes":
            wx.MessageBox("Ação disponível apenas na aba Requisições.", "Aviso", wx.OK | wx.ICON_INFORMATION)
            return
        idx = lista_ctrl.GetSelection()
        if idx == wx.NOT_FOUND:
            wx.MessageBox("Selecione uma requisição na lista.", "Aviso", wx.OK | wx.ICON_INFORMATION)
            return
        item = self.data_store.get(key, [])[idx]
        setor = (item.get("setor") or self.usuario_setor or "").strip()
        if not setor:
            wx.MessageBox("Setor não informado no item selecionado.", "Aviso", wx.OK | wx.ICON_INFORMATION)
            return

        template_path = os.path.join(REQ_TEMPLATES_DIR, f"{setor}.dotx")
        if not os.path.isfile(template_path):
            wx.MessageBox(f"Modelo não encontrado:\n{template_path}", "Arquivo ausente", wx.OK | wx.ICON_WARNING)
            return
        try:
            os.startfile(template_path)
        except Exception as e:
            wx.MessageBox(f"Erro ao abrir o modelo do setor:\n{e}", "Erro", wx.OK | wx.ICON_ERROR)

    def _abrir_pdf_item(self, key: str, lista_ctrl: wx.ListBox):
        """
        Abre o PDF correspondente ao item ao dar duplo clique na lista.
        - Emendas/Memorandos: abre {REG_DOCS_DIR}/{Emendas|Memorandos}/{numero}.pdf, gerando se necessário.
        - Requisições: mantém comportamento anterior (abrir a partir de REQ_PDFS_DIR, com busca por nome contendo número).
        """
        idx = lista_ctrl.GetSelection()
        if idx == wx.NOT_FOUND:
            return

        item = self.data_store.get(key, [])[idx]
        numero = (item.get("numero") or "").strip()
        if not numero:
            wx.MessageBox("Número não encontrado no item selecionado.", "Aviso", wx.OK | wx.ICON_INFORMATION)
            return

        if key in ("emendas", "memorandos"):
            subdir = "Emendas" if key == "emendas" else "Memorandos"
            base_dir = os.path.join(REG_DOCS_DIR, subdir)
            pdf_path = os.path.join(base_dir, f"{numero}.pdf")

            candidate_path = None
            if os.path.isfile(pdf_path):
                candidate_path = pdf_path
            else:
                # Fallback: procurar qualquer PDF que contenha o número no nome
                try:
                    for fname in os.listdir(base_dir):
                        if fname.lower().endswith(".pdf") and numero in fname:
                            candidate_path = os.path.join(base_dir, fname)
                            break
                except Exception as e:
                    wx.MessageBox(f"Erro ao listar a pasta de {subdir}:\n{e}", "Erro", wx.OK | wx.ICON_ERROR)
                    return

            # Se ainda não achou, gerar o PDF e tentar abrir
            if not candidate_path:
                try:
                    if key == "emendas":
                        self._gerar_pdf_emenda(item)
                    else:
                        self._gerar_pdf_memorando(item)
                except Exception as e:
                    wx.MessageBox(f"Erro ao gerar PDF:\n{e}", "Erro", wx.OK | wx.ICON_ERROR)
                    return

                if os.path.isfile(pdf_path):
                    candidate_path = pdf_path

            if not candidate_path:
                wx.MessageBox(f"PDF não encontrado para {numero}.\nVerifique a pasta:\n{base_dir}", "Arquivo ausente", wx.OK | wx.ICON_WARNING)
                return

            try:
                os.startfile(candidate_path)
            except Exception as e:
                wx.MessageBox(f"Erro ao abrir PDF:\n{e}", "Erro", wx.OK | wx.ICON_ERROR)
            return

        # Comportamento existente para Requisições
        if key != "requisicoes":
            # Nada a fazer para outras abas
            return

        # Requisições: mantém lógica anterior
        pdf_path = os.path.join(REQ_PDFS_DIR, f"{numero}.pdf")
        candidate_path = None
        if os.path.isfile(pdf_path):
            candidate_path = pdf_path
        else:
            try:
                for fname in os.listdir(REQ_PDFS_DIR):
                    if fname.lower().endswith(".pdf") and numero in fname:
                        candidate_path = os.path.join(REQ_PDFS_DIR, fname)
                        break
            except Exception as e:
                wx.MessageBox(f"Erro ao listar a pasta de requisições:\n{e}", "Erro", wx.OK | wx.ICON_ERROR)
                return

        if not candidate_path:
            wx.MessageBox(f"PDF não encontrado para a requisição {numero}.\n"
                          f"Verifique a pasta:\n{REQ_PDFS_DIR}", "Arquivo ausente", wx.OK | wx.ICON_WARNING)
            return

        try:
            os.startfile(candidate_path)
        except Exception as e:
            wx.MessageBox(f"Erro ao abrir PDF:\n{e}", "Erro", wx.OK | wx.ICON_ERROR)