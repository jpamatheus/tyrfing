import wx
import zipfile
import os
import json
from datetime import datetime
from typing import List, Dict, Any, Optional
from wx.lib import scrolledpanel as scrolled

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas
from reportlab.lib import colors
# QR Code PIX e desenho
from reportlab.graphics.barcode import qr
from reportlab.graphics.shapes import Drawing
from reportlab.graphics import renderPDF
import math

SETORES_CODIGO = {
    "Zerotes": 101,
    "Edax": 102,
    "Ordo Draconum": 103,
    "Anansis": 104,
}

SETORES_COLAB_CODIGO = {
    "Zerotes": "MCH0001",
    "Edax": "MCH0002",
    "Ordo Draconum": "MCH0003",
    "Anansis": "MCH0004",
}

BASE_DIR_PROCESSOS = r"C:\Users\Administrador\Huargos\Grupo\Apoio\Jurídico\Processos"
DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "data")
PROCESSOS_JSON = os.path.join(DATA_DIR, "processos.json")
DOCUMENTOS_JSON = os.path.join(DATA_DIR, "documentos.json")


def ensure_storage():
    try:
        os.makedirs(DATA_DIR, exist_ok=True)
    except Exception:
        pass
    if not os.path.exists(PROCESSOS_JSON):
        with open(PROCESSOS_JSON, "w", encoding="utf-8") as f:
            json.dump([], f, ensure_ascii=False, indent=2)
    if not os.path.exists(DOCUMENTOS_JSON):
        with open(DOCUMENTOS_JSON, "w", encoding="utf-8") as f:
            json.dump([], f, ensure_ascii=False, indent=2)


def load_json(path: str) -> Any:
    ensure_storage()
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return []


def save_json(path: str, data: Any) -> None:
    ensure_storage()
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def gerar_numero_processo(setor_julgador: str) -> str:
    """
    Gera número no formato 0000000-00.0000.000.0000
    - primeiros 7 + 2 dígitos baseados em seed de data/hora/microsegundos (com verificação de unicidade)
    - 4 dígitos seguintes: ano
    - 3 dígitos seguintes: código do setor julgador
    - 4 últimos: 0001
    """
    processos = load_json(PROCESSOS_JSON)
    existentes = set(p.get("numero") for p in processos if p.get("numero"))

    def unique_candidate() -> str:
        now = datetime.now()
        seed = int(now.strftime("%y%m%d%H%M%S%f"))  # alta granularidade
        first7 = seed % 10_000_000
        two = (seed // 10_000_000) % 100
        ano = now.year
        setor_code = SETORES_CODIGO.get(setor_julgador, 000)
        ultimo = 1
        numero = f"{first7:07d}-{two:02d}.{ano:04d}.{setor_code:03d}.{ultimo:04d}"
        return numero

    numero = unique_candidate()
    attempts = 0
    while numero in existentes and attempts < 10:
        numero = unique_candidate()
        attempts += 1
    return numero


def gerar_numero_documento(ano: int) -> str:
    """
    Gera número de documento no formato 0000.00000-00
    - 4 primeiros: ano
    - próximo bloco: 5 dígitos + 2 dígitos (baseado em seed com unicidade)
    """
    docs = load_json(DOCUMENTOS_JSON)
    existentes = set(d.get("numero") for d in docs if d.get("numero"))

    def unique_candidate() -> str:
        now = datetime.now()
        seed = int(now.strftime("%y%m%d%H%M%S%f"))
        bloco5 = seed % 100_000
        bloco2 = (seed // 100_000) % 100
        return f"{ano:04d}.{bloco5:05d}-{bloco2:02d}"

    numero = unique_candidate()
    attempts = 0
    while numero in existentes and attempts < 10:
        numero = unique_candidate()
        attempts += 1
    return numero


def criar_pasta_processo(numero: str) -> str:
    pasta = os.path.join(BASE_DIR_PROCESSOS, numero)
    os.makedirs(pasta, exist_ok=True)
    return pasta


def abrir_pasta(path: str):
    try:
        os.startfile(path)
    except Exception as e:
        raise


def draw_header(c: canvas.Canvas, setor: str):
    c.setFont("Times-Roman", 12)
    # Cabeçalho padrão
    c.setFillColor(colors.black)
    # Imagem do setor (opcional)
    img_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "assets", "setores", f"{setor}.png")
    y = A4[1] - 30*mm
    if os.path.exists(img_path):
        try:
            c.drawImage(img_path, 15*mm, y, width=25*mm, height=25*mm, preserveAspectRatio=True, mask='auto')
        except Exception:
            pass
    c.drawString(50*mm, y+20, "Divisão Jurídico-administrativa de Huargos")
    c.drawString(50*mm, y+12, "Tribunal Extrajudicial de Huargos")
    c.line(15*mm, y+5, A4[0]-15*mm, y+5)

# NOVAS CONSTANTES E FUNÇÕES (top-level) PARA PDFs
ASSETS_IMAGES_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "assets", "images")
CABECALHO_IMG = os.path.join(ASSETS_IMAGES_DIR, "CabecalhoJuricico.png")
JURICICO_IMG = os.path.join(ASSETS_IMAGES_DIR, "Juricico.png")
FUNDO_CUSTAS_IMG = os.path.join(ASSETS_IMAGES_DIR, "Fundo_custas.png")

def draw_background_juridico(c: canvas.Canvas, numero_processo: str | None):
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.units import mm
        import os
        ASSETS_IMAGES_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "assets", "images")

        # Escolher arquivo de fundo (fallback .png/.jpg/.jpg1)
        candidatos = ["Juridico-fundo.png", "Juridico-fundo.jpg", "Juridico-fundo1.jpg"]
        fundo = None
        for nome in candidatos:
            p = os.path.join(ASSETS_IMAGES_DIR, nome)
            if os.path.exists(p):
                fundo = p
                break

        page_w, page_h = A4
        if fundo:
            c.drawImage(fundo, 0, 0, width=page_w, height=page_h, preserveAspectRatio=False, mask='auto')

        # Espaço reservado: "Processo n°:" no topo direito conforme gabarito
        c.setFont("Times-Bold", 12)
        label = ""
        # Coordenadas calibradas próximas ao topo direito (ajuste fino conforme seu gabarito)
        x_label = page_w - 75 * mm
        y_label = page_h - 36 * mm
        c.drawString(x_label, y_label, label)
        c.setFont("Times-Roman", 12)
        numero_str = (numero_processo or "").strip()
        x_val = x_label + c.stringWidth(label, "Times-Bold", 12) + 3 * mm
        c.drawString(x_val, y_label, numero_str if numero_str else "-")
    except Exception:
        pass

def draw_right_logo(c: canvas.Canvas):
    try:
        if os.path.exists(JURICICO_IMG):
            page_w, page_h = A4
            c.drawImage(JURICICO_IMG, page_w - 50*mm, page_h - 40*mm, width=35*mm, height=30*mm, preserveAspectRatio=True, mask='auto')
    except Exception:
        pass


# NOVAS CONSTANTES E FUNÇÕES (top-level) PARA PDFs
ASSETS_IMAGES_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "assets", "images")
CABECALHO_IMG = os.path.join(ASSETS_IMAGES_DIR, "CabecalhoJuricico.png")
JURICICO_IMG = os.path.join(ASSETS_IMAGES_DIR, "Juricico.png")

def draw_header_cabecalho(c: canvas.Canvas):
    try:
        # Cabeçalho apenas com a imagem juridico.png centralizada
        c.drawImage(JURICICO_IMG,
                    A4[0]/2 - 30*mm,
                    A4[1] - 30*mm,
                    width=60*mm,
                    height=20*mm,
                    preserveAspectRatio=True,
                    mask='auto')
    except Exception:
        pass
    # Linha separadora abaixo do cabeçalho
    c.setLineWidth(0.5)
    c.line(15*mm, A4[1] - 32*mm, A4[0] - 15*mm, A4[1] - 32*mm)

def draw_right_logo(c: canvas.Canvas):
    try:
        if os.path.exists(JURICICO_IMG):
            page_w, page_h = A4
            c.drawImage(JURICICO_IMG, page_w - 50*mm, page_h - 40*mm, width=35*mm, height=30*mm, preserveAspectRatio=True, mask='auto')
    except Exception:
        pass


class ProcessosPanel(wx.Panel):
    def abrir_processo_por_numero(self, numero: str):
        processos = load_json(PROCESSOS_JSON)
        proc = next((dp for dp in processos if dp.get("numero") == numero), None)
        if not proc:
            wx.MessageBox("Processo não encontrado no armazenamento.", "Erro", wx.OK | wx.ICON_ERROR)
            return

        self.processo_data = proc
        # Define modo leitura com base no último destino e setor do usuário
        trams = proc.get("tramitacoes", [])
        last_dest = trams[-1]["destino"] if trams else ""
        editavel = (last_dest == self.usuario_setor) or (last_dest == "Arquivo" and self.usuario_setor == "Edax")
        self.modo_somente_leitura = not editavel

        # Troca para aba Cadastro e popula campos
        notebook: wx.Notebook = self.GetChildren()[0]
        notebook.SetSelection(1)  # índice 1 = Cadastro
        self._populate_form_from_processo(proc)
        self._aplicar_modo_somente_leitura()

    def _aplicar_modo_somente_leitura(self):
        ro = getattr(self, "modo_somente_leitura", False)
        try:
            # Desabilita campos editáveis; mantém listas apenas para visualização
            for ctrl_name in [
                "choice_setor", "txt_julgador", "choice_classe", "chk_prioridade", "txt_assunto",
                "choice_transito", "date_transito", "txt_valor_causa", "txt_apenso", "txt_prevento",
                "lst_autores", "lst_proc_autores", "lst_reus", "lst_proc_reus",
                "lst_custas", "lst_documentos", "list_audiencias",
                "choice_tram_destino", "txt_tram_datahora", "txt_tram_info",
                "txt_realizacao_aud"
            ]:
                ctrl = getattr(self, ctrl_name, None)
                if ctrl:
                    ctrl.Enable(not ro)
            # Observação: botões não são armazenados como atributos, então
            # o bloqueio será feito nos handlers (no-op quando somente leitura).
        except Exception:
            pass

    def _bloquear_se_somente_leitura(self) -> bool:
        return getattr(self, "modo_somente_leitura", False)

    def _get_numero_processo(self) -> Optional[str]:
        # Tenta obter do registro carregado
        try:
            p = getattr(self, "processo_data", None)
            if p and p.get("numero"):
                return str(p["numero"])
        except Exception:
            pass

        # Tenta obter da lista de pesquisa (primeira coluna)
        try:
            if hasattr(self, "lst_pesquisa"):
                idx = self.lst_pesquisa.GetFirstSelected()
                if idx != -1:
                    numero = self.lst_pesquisa.GetItemText(idx, 0)
                    if numero:
                        return str(numero)
        except Exception:
            pass

        return None

    def _copy_text_to_clipboard(self, text: str) -> bool:
        try:
            # Tenta via wx
            if wx.TheClipboard.Open():
                wx.TheClipboard.SetData(wx.TextDataObject(text))
                wx.TheClipboard.Close()
                return True
        except Exception:
            pass

        # Tenta via pyperclip
        try:
            import pyperclip
            pyperclip.copy(text)
            return True
        except Exception:
            pass

        # Fallback: API Windows via ctypes
        try:
            import ctypes

            CF_UNICODETEXT = 13
            GMEM_MOVEABLE = 0x0002

            kernel32 = ctypes.windll.kernel32
            user32 = ctypes.windll.user32

            size_bytes = (len(text) + 1) * 2  # UTF-16
            hGlobal = kernel32.GlobalAlloc(GMEM_MOVEABLE, size_bytes)
            if not hGlobal:
                return False

            lpwcstr = kernel32.GlobalLock(hGlobal)
            if not lpwcstr:
                return False

            ctypes.memmove(lpwcstr, ctypes.create_unicode_buffer(text), size_bytes)
            kernel32.GlobalUnlock(hGlobal)

            if user32.OpenClipboard(None):
                user32.EmptyClipboard()
                user32.SetClipboardData(CF_UNICODETEXT, hGlobal)
                user32.CloseClipboard()
                # Não liberar hGlobal após SetClipboardData; o Windows assume propriedade
                return True
            else:
                return False
        except Exception:
            return False

    def _convert_dotx_to_docx(self, dotx_path: str, out_docx_path: str) -> None:
        """
        Converte um arquivo .dotx (Template) em .docx (Documento) ajustando o [Content_Types].xml,
        sem depender do Microsoft Word. Isso permite abrir com python-docx para edição.
        """
        import zipfile

        with zipfile.ZipFile(dotx_path, "r") as zin:
            with zipfile.ZipFile(out_docx_path, "w", compression=zipfile.ZIP_DEFLATED) as zout:
                for item in zin.infolist():
                    data = zin.read(item.filename)
                    if item.filename == "[Content_Types].xml":
                        # Substitui o content-type de template para document
                        data = data.replace(
                            b"application/vnd.openxmlformats-officedocument.wordprocessingml.template.main+xml",
                            b"application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"
                        )
                    zout.writestr(item, data)
                    # Substitui {{numero}} em todos os arquivos XML
                    if item.filename.endswith(".xml"):
                        try:
                            data = data.decode("utf-8")
                            if "{{numero}}" in data:
                                data = data.replace("{{numero}}", str(numero))
                            data = data.encode("utf-8")
                        except Exception:
                            pass
                    zout.writestr(item, data)
                    # Substitui {{numero}} em todos os arquivos XML
                    if item.filename.endswith(".xml"):
                        try:
                            data = data.decode("utf-8")
                            if "{{numero}}" in data:
                                data = data.replace("{{numero}}", str(numero))
                            data = data.encode("utf-8")
                        except Exception:
                            pass
                    zout.writestr(item, data)

    def _on_tipo_custa_changed(self, event):
        try:
            tipo = self.choice_tipo_custa.GetStringSelection()
            if not tipo:
                return
            # Base: valor da causa
            valor_causa = self._parse_currency_to_float(self.txt_valor_causa.GetValue())
            perc_map = {"Inicial": 0.10, "Recurso": 0.50, "Pericial": 0.30}
            perc = perc_map.get(tipo, 0.0)
            valor_f = round(valor_causa * perc, 2)
            # Atualiza campo visual com máscara
            self.txt_valor_custa.SetValue(self._format_currency_display(f"{valor_f:.2f}"))
        except Exception as e:
            wx.MessageBox(f"Erro ao calcular valor da custa: {e}", "Erro", wx.OK | wx.ICON_ERROR)

    def _on_pesquisar(self, event):
        # Handler da pesquisa (chama recarregar lista, funcionando tanto para texto quanto mudança do filtro)
        self._carregar_lista_processos()

    def _novo_processo(self, event):
        # Limpa estado interno e UI para iniciar novo cadastro
        self.processo_data = None
        self.custas = []
        self.documentos = []
        self.audiencias = []
        self.tramitacoes = []  # garante estado limpo

        try:
            self.txt_assunto.SetValue("")
            self.txt_julgador.SetValue("")
            self.txt_apenso.SetValue("")
            self.txt_prevento.SetValue("")
            self.txt_data_inicio.SetValue(datetime.now().strftime("%d/%m/%Y"))
            self.chk_prioridade.SetValue(False)
            self.choice_transito.SetSelection(0)
            if hasattr(self.date_transito, "Enable"):
                self.date_transito.Enable(False)

            # Limpa listas de partes
            self.lst_autores.Clear()
            self.lst_proc_autores.Clear()
            self.lst_reus.Clear()
            self.lst_proc_reus.Clear()

            # Limpa listas de custas, documentos, tramitações e audiências
            if hasattr(self, "lst_custas"):
                self.lst_custas.Clear()
            if hasattr(self, "lst_documentos"):
                self.lst_documentos.Clear()
            if hasattr(self, "lst_tramitacoes"):
                self.lst_tramitacoes.Clear()
            if hasattr(self, "list_audiencias"):
                self.list_audiencias.DeleteAllItems()

            # Limpa controles de tramitação
            if hasattr(self, "choice_tram_destino"):
                self.choice_tram_destino.SetSelection(wx.NOT_FOUND)
            if hasattr(self, "txt_tram_datahora"):
                self.txt_tram_datahora.SetValue(datetime.now().strftime("%d/%m/%Y %H:%M"))
            if hasattr(self, "txt_tram_info"):
                self.txt_tram_info.SetValue("")

            # Opcional: limpar o campo de realização ao iniciar novo processo
            if hasattr(self, "txt_realizacao_aud"):
                self.txt_realizacao_aud.SetValue("")

            # Atualiza a lista de audiências com estado limpo
            self._popular_lista_audiencias()
        except Exception:
            pass

        # Troca para aba Cadastro
        notebook: wx.Notebook = self.GetChildren()[0]
        notebook.SetSelection(1)

    def _abrir_modelo_juridico(self, event):
        try:
            # Obtém o número do processo de forma robusta (registro atual ou seleção da lista)
            numero = self._get_numero_processo()
            if not numero:
                wx.MessageBox("Cadastre e salve o processo ou abra um processo existente antes de abrir o modelo jurídico.", "Aviso", wx.OK | wx.ICON_WARNING)
                return

            # Tenta copiar o número imediatamente (independente do fluxo de geração do documento)
            try:
                self._copy_text_to_clipboard(str(numero))
            except Exception:
                pass

            template_path = r"C:\Users\Administrador\Huargos\Grupo\Apoio\Documentos de Impressão\Juridico.dotx"
            if not os.path.exists(template_path):
                wx.MessageBox(f"Modelo jurídico não encontrado:\n{template_path}", "Erro", wx.OK | wx.ICON_ERROR)
                return

            # Tenta usar Word COM primeiro (mais confiável para substituições)
            try:
                import win32com.client as win32
                word = None
                try:
                    word = win32.Dispatch("Word.Application")
                    word.Visible = False

                    # Cria documento baseado no template
                    doc = word.Documents.Add(template_path)

                    # Substitui em todo o conteúdo principal
                    rng = doc.Content
                    find = rng.Find
                    find.ClearFormatting()
                    find.Replacement.ClearFormatting()
                    find.Text = "{{numero}}"
                    find.Replacement.Text = str(numero)
                    find.Replacement.Font.Bold = True
                    find.Replacement.Font.Name = "Times New Roman"
                    find.Replacement.Font.Size = 12
                    # 2 = wdReplaceAll
                    find.Execute(Replace=2)

                    # NOVO: substituir também em shapes (caixas de texto e WordArt) do corpo
                    try:
                        shapes = doc.Shapes
                        for i in range(1, shapes.Count + 1):
                            shp = shapes.Item(i)
                            # Caixas de texto com TextFrame
                            try:
                                if hasattr(shp, "TextFrame") and shp.TextFrame.HasText:
                                    trng = shp.TextFrame.TextRange
                                    tfind = trng.Find
                                    tfind.ClearFormatting()
                                    tfind.Replacement.ClearFormatting()
                                    tfind.Text = "{{numero}}"
                                    tfind.Replacement.Text = str(numero)
                                    tfind.Replacement.Font.Bold = True
                                    tfind.Replacement.Font.Name = "Times New Roman"
                                    tfind.Replacement.Font.Size = 12
                                    tfind.Execute(Replace=2)
                            except Exception:
                                pass
                            # WordArt via TextEffect
                            try:
                                te = shp.TextEffect
                                if hasattr(te, "Text") and ("{{numero}}" in te.Text):
                                    te.Text = te.Text.replace("{{numero}}", str(numero))
                                    # Formatação para WordArt
                                    try:
                                        te.FontName = "Times New Roman"
                                        te.FontSize = 12
                                        te.FontBold = True  # MsoTriState
                                    except Exception:
                                        pass
                            except Exception:
                                pass
                    except Exception:
                        pass

                    # Também substitui em cabeçalhos e rodapés (primário, primeira página, páginas pares)
                    for section in doc.Sections:
                        for hf_type in [1, 2, 3]:  # 1=Primary, 2=FirstPage, 3=EvenPages
                            # Cabeçalhos
                            try:
                                hrng = section.Headers(hf_type).Range
                                hfind = hrng.Find
                                hfind.ClearFormatting()
                                hfind.Replacement.ClearFormatting()
                                hfind.Text = "{{numero}}"
                                hfind.Replacement.Text = str(numero)
                                hfind.Replacement.Font.Bold = True
                                hfind.Replacement.Font.Name = "Times New Roman"
                                hfind.Replacement.Font.Size = 12
                                hfind.Execute(Replace=2)
                                # Shapes (caixas de texto e WordArt) no cabeçalho
                                try:
                                    shapes = section.Headers(hf_type).Range.ShapeRange
                                    for i in range(1, shapes.Count + 1):
                                        shp = shapes.Item(i)
                                        # Caixas de texto
                                        try:
                                            if hasattr(shp, "TextFrame") and shp.TextFrame.HasText:
                                                trng = shp.TextFrame.TextRange
                                                tfind = trng.Find
                                                tfind.ClearFormatting()
                                                tfind.Replacement.ClearFormatting()
                                                tfind.Text = "{{numero}}"
                                                tfind.Replacement.Text = str(numero)
                                                tfind.Replacement.Font.Bold = True
                                                tfind.Replacement.Font.Name = "Times New Roman"
                                                tfind.Replacement.Font.Size = 12
                                                tfind.Execute(Replace=2)
                                        except Exception:
                                            pass
                                        # WordArt
                                        try:
                                            te = shp.TextEffect
                                            if hasattr(te, "Text") and ("{{numero}}" in te.Text):
                                                te.Text = te.Text.replace("{{numero}}", str(numero))
                                                try:
                                                    te.FontName = "Times New Roman"
                                                    te.FontSize = 12
                                                    te.FontBold = True
                                                except Exception:
                                                    pass
                                        except Exception:
                                            pass
                                except Exception:
                                    pass
                            except Exception:
                                pass
                            # Rodapés
                            try:
                                frng = section.Footers(hf_type).Range
                                ffind = frng.Find
                                ffind.ClearFormatting()
                                ffind.Replacement.ClearFormatting()
                                ffind.Text = "{{numero}}"
                                ffind.Replacement.Text = str(numero)
                                ffind.Replacement.Font.Bold = True
                                ffind.Replacement.Font.Name = "Times New Roman"
                                ffind.Replacement.Font.Size = 12
                                ffind.Execute(Replace=2)
                                # Shapes no rodapé (caixas de texto e WordArt)
                                try:
                                    shapes = section.Footers(hf_type).Range.ShapeRange
                                    for i in range(1, shapes.Count + 1):
                                        shp = shapes.Item(i)
                                        # Caixas de texto
                                        try:
                                            if hasattr(shp, "TextFrame") and shp.TextFrame.HasText:
                                                trng = shp.TextFrame.TextRange
                                                tfind = trng.Find
                                                tfind.ClearFormatting()
                                                tfind.Replacement.ClearFormatting()
                                                tfind.Text = "{{numero}}"
                                                tfind.Replacement.Text = str(numero)
                                                tfind.Replacement.Font.Bold = True
                                                tfind.Replacement.Font.Name = "Times New Roman"
                                                tfind.Replacement.Font.Size = 12
                                                tfind.Execute(Replace=2)
                                        except Exception:
                                            pass
                                        # WordArt
                                        try:
                                            te = shp.TextEffect
                                            if hasattr(te, "Text") and ("{{numero}}" in te.Text):
                                                te.Text = te.Text.replace("{{numero}}", str(numero))
                                                try:
                                                    te.FontName = "Times New Roman"
                                                    te.FontSize = 12
                                                    te.FontBold = True
                                                except Exception:
                                                    pass
                                        except Exception:
                                            pass
                                except Exception:
                                    pass
                            except Exception:
                                pass

                    # Salva .docx na pasta do processo
                    pasta = criar_pasta_processo(numero)
                    out_path = os.path.join(pasta, f"Modelo_Juridico_{numero}.docx")
                    doc.SaveAs(out_path)
                    doc.Close(False)
                    word.Quit()

                    os.startfile(out_path)
                    return
                except Exception as e:
                    try:
                        if word:
                            word.Quit()
                    except Exception:
                        pass
                    # Continua para o método python-docx
            except ImportError:
                # pywin32 não disponível, usa python-docx
                pass

            # Fluxo para .dotx via python-docx (conversão e substituição)
            ext = os.path.splitext(template_path)[1].lower()
            if ext == ".dotx":
                try:
                    from docx import Document
                    from docx.shared import Pt
                except ImportError:
                    wx.MessageBox(
                        "Biblioteca 'python-docx' não encontrada.\n"
                        "Para substituir {{numero}} automaticamente a partir do modelo .dotx, instale 'python-docx'.\n"
                        "Abrindo o modelo no Word para edição manual...",
                        "Aviso",
                        wx.OK | wx.ICON_WARNING
                    )
                    os.startfile(template_path)
                    return

                import tempfile
                temp_docx_path = os.path.join(tempfile.gettempdir(), "Juridico_template_convertido.docx")
                try:
                    self._convert_dotx_to_docx(template_path, temp_docx_path)
                except Exception as e:
                    wx.MessageBox(
                        f"Falha ao converter o modelo .dotx para .docx automaticamente:\n{e}\n"
                        "Abrindo o modelo original no Word...",
                        "Erro",
                        wx.OK | wx.ICON_ERROR
                    )
                    os.startfile(template_path)
                    return

                doc = Document(temp_docx_path)
                pasta = criar_pasta_processo(numero)
                out_path = os.path.join(pasta, f"Modelo_Juridico_{numero}.docx")
                doc.save(out_path)
                copied = self._copy_text_to_clipboard(str(numero))
                if copied:
                    wx.MessageBox(
                        "O número do processo foi copiado para a área de transferência.\n"
                        "Abra o documento e use Ctrl+V onde aparecer {{numero}}.",
                        "Informação",
                        wx.OK | wx.ICON_INFORMATION
                    )
                else:
                    wx.MessageBox(
                        f"Não foi possível copiar automaticamente.\n"
                        f"Número do processo: {numero}\n"
                        "Selecione o número acima e pressione Ctrl+C, depois use Ctrl+V no documento.",
                        "Informação",
                        wx.OK | wx.ICON_INFORMATION
                    )
                try:
                    os.remove(temp_docx_path)
                except Exception:
                    pass
                os.startfile(out_path)
                return

            # Fluxo para .docx direto
            try:
                from docx import Document
                from docx.shared import Pt
            except ImportError:
                wx.MessageBox("Biblioteca 'python-docx' não encontrada. Instale para editar o modelo.\nAbrindo o modelo original...", "Aviso", wx.OK | wx.ICON_WARNING)
                os.startfile(template_path)
                return

            doc = Document(template_path)
            pasta = criar_pasta_processo(numero)
            out_path = os.path.join(pasta, f"Modelo_Juridico_{numero}.docx")
            doc.save(out_path)
            copied = self._copy_text_to_clipboard(str(numero))
            if copied:
                wx.MessageBox(
                    "O número do processo foi copiado para a área de transferência.\n"
                    "Abra o documento e use Ctrl+V onde aparecer {{numero}}.",
                    "Informação",
                    wx.OK | wx.ICON_INFORMATION
                )
            else:
                wx.MessageBox(
                    f"Não foi possível copiar automaticamente.\n"
                    f"Número do processo: {numero}\n"
                    "Selecione o número acima e pressione Ctrl+C, depois use Ctrl+V no documento.",
                    "Informação",
                    wx.OK | wx.ICON_INFORMATION
                )
            os.startfile(out_path)
        except Exception as e:
            wx.MessageBox(f"Erro ao abrir/gerar modelo jurídico: {e}", "Erro", wx.OK | wx.ICON_ERROR)

    def _replace_in_docx_zip_advanced(self, docx_path: str, placeholder: str, numero_text: str) -> None:
        """
        Pós-processa o arquivo DOCX como ZIP substituindo {{numero}}:
        - Em WordArt (DrawingML: a:txBody/a:t), mesmo se fragmentado em múltiplos <a:t>
        - Em Caixas de Texto (w:txbxContent/w:t), mesmo se fragmentado em múltiplos <w:t>
        - Em parágrafos gerais (w:p/w:t) para cobrir fragmentação entre runs
        - E por fim, substituição direta em XML para ocorrências contíguas restantes
        """
        import zipfile
        import os
        import xml.etree.ElementTree as ET

        def process_xml(xml_bytes: bytes) -> bytes:
            try:
                root = ET.fromstring(xml_bytes)
            except Exception:
                # Se não conseguir parsear, tenta fallback simples
                s = xml_bytes.decode('utf-8', errors='ignore')
                if placeholder in s:
                    s = s.replace(placeholder, numero_text)
                    return s.encode('utf-8')
                return xml_bytes

            ns = {
                'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main',
                'a': 'http://schemas.openxmlformats.org/drawingml/2006/main',
                'v': 'urn:schemas-microsoft-com:vml',
            }

            changed = False

            # Substituição em WordArt (DrawingML)
            for tx in root.findall('.//a:txBody', ns):
                texts = tx.findall('.//a:t', ns)
                if not texts:
                    continue
                concat = ''.join([t.text or '' for t in texts])
                if placeholder in concat:
                    new_concat = concat.replace(placeholder, numero_text)
                    texts[0].text = new_concat
                    for t in texts[1:]:
                        t.text = ''
                    changed = True

            # Substituição em Caixas de Texto (conteúdo w:txbxContent)
            for tx in root.findall('.//w:txbxContent', ns):
                wts = tx.findall('.//w:t', ns)
                if not wts:
                    continue
                concat = ''.join([wt.text or '' for wt in wts])
                if placeholder in concat:
                    new_concat = concat.replace(placeholder, numero_text)
                    wts[0].text = new_concat
                    for wt in wts[1:]:
                        wt.text = ''
                    changed = True

            # Substituição em parágrafos (para placeholders fragmentados entre múltiplos w:t)
            for para in root.findall('.//w:p', ns):
                wts = para.findall('.//w:t', ns)
                if not wts:
                    continue
                concat = ''.join([wt.text or '' for wt in wts])
                if placeholder in concat:
                    new_concat = concat.replace(placeholder, numero_text)
                    wts[0].text = new_concat
                    for wt in wts[1:]:
                        wt.text = ''
                    changed = True

            if changed:
                try:
                    return ET.tostring(root, encoding='utf-8', xml_declaration=True)
                except Exception:
                    # Se falhar na serialização, faz fallback simples
                    s = xml_bytes.decode('utf-8', errors='ignore')
                    if placeholder in s:
                        s = s.replace(placeholder, numero_text)
                        return s.encode('utf-8')
                    return xml_bytes
            else:
                # Fallback para ocorrências contíguas remanescentes
                s = xml_bytes.decode('utf-8', errors='ignore')
                if placeholder in s:
                    s = s.replace(placeholder, numero_text)
                    return s.encode('utf-8')
                return xml_bytes

        tmp_path = docx_path + ".tmp"
        try:
            with zipfile.ZipFile(docx_path, 'r') as zin, zipfile.ZipFile(tmp_path, 'w', compression=zipfile.ZIP_DEFLATED) as zout:
                for item in zin.infolist():
                    data = zin.read(item.filename)
                    if item.filename.endswith(".xml"):
                        data = process_xml(data)
                    zout.writestr(item, data)
            os.replace(tmp_path, docx_path)
        except Exception:
            try:
                if os.path.exists(tmp_path):
                    os.remove(tmp_path)
            except Exception:
                pass

    def _replace_in_docx_zip(self, docx_path: str, placeholder: str, numero_text: str):
        
        tmp_path = docx_path + ".tmp"
    try:
        with zipfile.ZipFile(docx_path, 'r') as zin, zipfile.ZipFile(tmp_path, 'w', compression=zipfile.ZIP_DEFLATED) as zout:
            for item in zin.infolist():
                data = zin.read(item.filename)
                if item.filename.endswith(".xml"):
                    # Substitui o placeholder em todas as partes XML (corpo, cabeçalhos, rodapés, desenhos/WordArt, caixas de texto)
                    data = data.replace(placeholder.encode('utf-8'), numero_text.encode('utf-8'))
                zout.writestr(item, data)
        # Substitui o arquivo original de forma atômica
        os.replace(tmp_path, docx_path)
    except Exception:
        # Em caso de falha, limpa o temporário se existir
        try:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
        except Exception:
            pass

    def _replace_placeholder_numero(self, doc, placeholder: str, numero_text: str):
        """Substitui {{numero}} com formatação: negrito, Times New Roman, 12, em parágrafos e células de tabelas."""
        try:
            from docx.shared import Pt
        except Exception:
            return

        def format_run(run):
            run.bold = True
            run.font.name = "Times New Roman"
            run.font.size = Pt(12)

        def replace_in_paragraphs(paragraphs) -> bool:
            found_local = False
            for para in paragraphs:
                # Substitui em runs que contenham o placeholder
                for run in para.runs:
                    if placeholder in run.text:
                        run.text = run.text.replace(placeholder, numero_text)
                        format_run(run)
                        found_local = True
                # Se o placeholder estiver dividido entre runs, reconstrói no primeiro run
                full_text = "".join([r.text for r in para.runs])
                if not found_local and placeholder in full_text and para.runs:
                    para.runs[0].text = full_text.replace(placeholder, numero_text)
                    format_run(para.runs[0])
                    for r in para.runs[1:]:
                        r.text = ""
                    found_local = True
            return found_local

        def replace_in_tables(tables) -> bool:
            found_local = False
            for table in tables:
                for row in table.rows:
                    for cell in row.cells:
                        if replace_in_paragraphs(cell.paragraphs):
                            found_local = True
            return found_local

        # Substitui no corpo
        found_body = replace_in_paragraphs(doc.paragraphs)
        found_tables = replace_in_tables(doc.tables)

        # Substitui em cabeçalhos e rodapés de todas as seções
        found_headers = False
        found_footers = False
        for section in doc.sections:
            header = section.header
            footer = section.footer
            if replace_in_paragraphs(header.paragraphs):
                found_headers = True
            try:
                if replace_in_tables(header.tables):
                    found_headers = True
            except Exception:
                pass
            if replace_in_paragraphs(footer.paragraphs):
                found_footers = True
            try:
                if replace_in_tables(footer.tables):
                    found_footers = True
            except Exception:
                pass

        # Fallback: substituição direta no XML (para shapes/SDTs em cabeçalhos/rodapés)
        if not (found_body or found_tables or found_headers or found_footers):
            try:
                for part in doc.part.package.parts:
                    if hasattr(part, "blob") and placeholder.encode() in part.blob:
                        part._blob = part.blob.replace(placeholder.encode(), numero_text.encode())
            except Exception:
                pass

    def _replace_in_xml_parts(self, doc, placeholder: str, numero_text: str):
        """Substitui placeholder diretamente no XML para casos onde está em shapes/controles."""
        try:
            # Acessa as partes XML do documento
            for part in doc.part.package.parts:
                if hasattr(part, 'blob') and placeholder.encode() in part.blob:
                    # Substitui no XML bruto
                    new_blob = part.blob.replace(placeholder.encode(), numero_text.encode())
                    part._blob = new_blob
                    print(f"Substituição XML realizada na parte: {part.partname}")
        except Exception as e:
            print(f"Erro na substituição XML: {e}")

    def _update_assunto_doc_choices(self, event=None):
        try:
            sel = self.choice_doc_protocolo.GetStringSelection()
        except Exception:
            sel = ""
        juizo_options = ["Arquivamento", "Audiência", "Desarquivamento", "Despacho", "Decisão Interlocutória", "Sentença", "Intimação", "Citação", "Certidão"]
        outros_options = ["Inicial", "Contestação", "Recurso", "Pedido Desarquivamento", "Petição Avulsa"]
        opts = juizo_options if sel == "Juízo" else outros_options
        self.choice_doc_assunto.Set(opts)
        if opts:
            self.choice_doc_assunto.SetSelection(0)

    def _cadastrar_audiencia(self, event):
        if self._bloquear_se_somente_leitura():
            return
        p = self.processo_data or {}
        numero_proc = p.get("numero")
        if not numero_proc:
            wx.MessageBox("Cadastre e salve o processo antes de cadastrar audiências.", "Aviso", wx.OK | wx.ICON_WARNING)
            return
        data_hora = self.txt_datahora_aud.GetValue().strip()
        tipo_doc = self.choice_tipo_doc_aud.GetStringSelection() or "Citação"
        if not data_hora:
            wx.MessageBox("Informe a Data/Hora da audiência.", "Aviso", wx.OK | wx.ICON_WARNING)
            return

        # Gera e salva documento (assunto: Citação/Intimação) e adiciona na tabela de documentos
        protocolo_por = "Juízo"
        data_protocolo = datetime.now().strftime("%d/%m/%Y")
        doc = self.adicionar_documento(protocolo_por, tipo_doc, data_protocolo)
        doc_num = doc.get("numero")
        # Atualiza a lista de documentos (UI)
        try:
            self.lst_documentos.Append(f"{doc['numero']} - {doc.get('assunto','')} - {doc.get('protocolo_por','')} - {doc.get('data_protocolo','')}")
        except Exception:
            pass
        # Persiste documentos no processo
        self._persist_documentos()

        # Registra audiência e atualiza tabela de audiências
        aud = {
            "processo_numero": numero_proc,
            "documento_numero": doc_num,
            "documento_tipo": tipo_doc,
            "data_hora": data_hora,
            "status": "Agendada",
            "data_realizacao": "",
            "data_cancelamento": ""
        }
        self.audiencias.append(aud)
        self._popular_lista_audiencias()
        self._persist_audiencias()

    def _popular_lista_audiencias(self):
        self.list_audiencias.DeleteAllItems()
        for i, a in enumerate(self.audiencias):
            idx = self.list_audiencias.InsertItem(i, a.get("data_hora", ""))
            self.list_audiencias.SetItem(idx, 1, a.get("documento_numero", ""))
            self.list_audiencias.SetItem(idx, 2, a.get("documento_tipo", ""))
            self.list_audiencias.SetItem(idx, 3, a.get("status", ""))

    def _get_selected_audiencia_index(self) -> int:
        idx = self.list_audiencias.GetFirstSelected()
        return idx if idx != -1 else -1

    def _marcar_audiencia_realizada(self, event):
        if self._bloquear_se_somente_leitura():
            return
        idx = self._get_selected_audiencia_index()
        if idx < 0 or idx >= len(self.audiencias):
            wx.MessageBox("Selecione uma audiência na lista.", "Aviso", wx.OK | wx.ICON_INFORMATION)
            return
        data_real = self.txt_realizacao_aud.GetValue().strip() or datetime.now().strftime("%d/%m/%Y %H:%M")
        self.audiencias[idx]["status"] = "Realizada"
        self.audiencias[idx]["data_realizacao"] = data_real
        self._popular_lista_audiencias()
        self._persist_audiencias()

    def _remarcar_audiencia(self, event):
        if self._bloquear_se_somente_leitura():
            return
        idx = self._get_selected_audiencia_index()
        if idx < 0 or idx >= len(self.audiencias):
            wx.MessageBox("Selecione uma audiência na lista.", "Aviso", wx.OK | wx.ICON_INFORMATION)
            return
        self.audiencias[idx]["status"] = "Remarcada"

        dlg = wx.TextEntryDialog(self, "Informe nova Data/Hora (dd/mm/aaaa HH:MM):", "Remarcar Audiência", datetime.now().strftime("%d/%m/%Y %H:%M"))
        if dlg.ShowModal() == wx.ID_OK:
            nova_datahora = dlg.GetValue().strip()
            # Gera novo documento para remarcação (Citação/Intimação)
            protocolo_por = "Juízo"
            tipo_doc = self.choice_tipo_doc_aud.GetStringSelection() or "Citação"
            data_protocolo = datetime.now().strftime("%d/%m/%Y")
            doc = self.adicionar_documento(protocolo_por, tipo_doc, data_protocolo)
            doc_num = doc.get("numero")
            # Atualiza a lista de documentos (UI)
            try:
                self.lst_documentos.Append(f"{doc['numero']} - {doc.get('assunto','')} - {doc.get('protocolo_por','')} - {doc.get('data_protocolo','')}")
            except Exception:
                pass
            # Persiste documentos no processo
            self._persist_documentos()

            p = self.processo_data or {}
            numero_proc = p.get("numero", "")
            nova_aud = {
                "processo_numero": numero_proc,
                "documento_numero": doc_num,
                "documento_tipo": tipo_doc,
                "data_hora": nova_datahora,
                "status": "Agendada",
                "data_realizacao": "",
                "data_cancelamento": ""
            }
            self.audiencias.append(nova_aud)
            self._popular_lista_audiencias()
            self._persist_audiencias()
        dlg.Destroy()

    def _cancelar_audiencia(self, event):
        if self._bloquear_se_somente_leitura():
            return
        idx = self._get_selected_audiencia_index()
        if idx < 0 or idx >= len(self.audiencias):
            wx.MessageBox("Selecione uma audiência na lista.", "Aviso", wx.OK | wx.ICON_INFORMATION)
            return
        data_cancel = datetime.now().strftime("%d/%m/%Y %H:%M")
        self.audiencias[idx]["status"] = "Cancelada"
        self.audiencias[idx]["data_cancelamento"] = data_cancel
        self._popular_lista_audiencias()
        self._persist_audiencias()

    def _persist_audiencias(self):
        """Persiste audiências no processos.json para o processo atual"""
        try:
            p = self.processo_data or {}
            numero = p.get("numero")
            if not numero:
                return
            processos = load_json(PROCESSOS_JSON)
            for proc in processos:
                if proc.get("numero") == numero:
                    proc["audiencias"] = self.audiencias.copy()
                    break
            save_json(PROCESSOS_JSON, processos)
        except Exception as e:
            wx.MessageBox(f"Erro ao salvar audiências: {e}", "Erro", wx.OK | wx.ICON_ERROR)

    def _persist_documentos(self):
        """Persiste documentos no processos.json para o processo atual"""
        try:
            p = self.processo_data or {}
            numero = p.get("numero")
            if not numero:
                return
            processos = load_json(PROCESSOS_JSON)
            for proc in processos:
                if proc.get("numero") == numero:
                    proc["documentos"] = self.documentos.copy()
                    break
            save_json(PROCESSOS_JSON, processos)
        except Exception as e:
            wx.MessageBox(f"Erro ao salvar documentos do processo: {e}", "Erro", wx.OK | wx.ICON_ERROR)

    def __init__(self, parent, colaborador_data: Optional[Dict[str, Any]] = None):
        super().__init__(parent)
        ensure_storage()

        self.colaborador_data = colaborador_data or {}
        self.usuario_nome = self.colaborador_data.get("nome") or self.colaborador_data.get("username") or "Usuário"
        self.usuario_setor = self.colaborador_data.get("setor") or ""
        self.usuario_cargo = (self.colaborador_data.get("cargo") or "").lower()

        self.processo_data: Dict[str, Any] = {}
        self.custas: List[Dict[str, Any]] = []
        self.documentos: List[Dict[str, Any]] = []
        self.tramitacoes: List[Dict[str, Any]] = []
        self.audiencias: List[Dict[str, Any]] = []

        sizer = wx.BoxSizer(wx.VERTICAL)
        notebook = wx.Notebook(self)

        # Abas (Pesquisa antes de Cadastro)
        self.pesquisa_tab = wx.Panel(notebook)
        self.cadastro_tab = scrolled.ScrolledPanel(notebook, style=wx.TAB_TRAVERSAL)
        self.cadastro_tab.SetupScrolling(scroll_x=False, scroll_y=True)

        notebook.AddPage(self.pesquisa_tab, "Pesquisa")
        notebook.AddPage(self.cadastro_tab, "Cadastro")

        sizer.Add(notebook, 1, wx.EXPAND | wx.ALL, 5)
        self.SetSizer(sizer)

        self._build_cadastro_ui()
        self._build_pesquisa_ui()

    def _format_currency_display(self, value_str: str) -> str:
        """Converte entrada para formato visual 'R$ #.###,##'."""
        try:
            txt = str(value_str or "").strip()
            txt = txt.replace("R$", "").replace(" ", "")
            if "," in txt:
                # BR: ',' é decimal, '.' é milhar
                txt = txt.replace(".", "")
                txt = txt.replace(",", ".")
            else:
                # '.' é decimal, ',' (se houver) é milhar
                txt = txt.replace(",", "")
            val = float(txt or "0")
        except Exception:
            val = 0.0
        masked = f"{val:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
        return f"R$ {masked}"

    def _parse_currency_to_float(self, value_str: str) -> float:
        """Retorna float padrão 0.00 (ponto) a partir da máscara."""
        try:
            txt = str(value_str or "").strip()
            txt = txt.replace("R$", "").replace(" ", "")
            if "," in txt:
                # BR: ',' é decimal, '.' é milhar
                txt = txt.replace(".", "")
                txt = txt.replace(",", ".")
            else:
                # '.' é decimal, ',' é milhar
                txt = txt.replace(",", "")
            return float(txt or "0")
        except Exception:
            return 0.0

    def _on_valor_causa_blur(self, event):
        self.txt_valor_causa.SetValue(self._format_currency_display(self.txt_valor_causa.GetValue()))
        event.Skip()

    def _toggle_transito_control(self, event):
        is_sim = self.choice_transito.GetStringSelection() == "Sim"
        try:
            self.date_transito.Enable(is_sim)
        except Exception:
            pass

    def _build_cadastro_ui(self):
        pnl = self.cadastro_tab
        main = wx.BoxSizer(wx.VERTICAL)

        # Linha 0: Número do Processo (somente leitura)
        num_line = wx.BoxSizer(wx.HORIZONTAL)
        num_line.Add(wx.StaticText(pnl, label="Número do Processo:"), 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 5)
        self.txt_numero = wx.TextCtrl(pnl, style=wx.TE_READONLY, size=(220, -1))
        num_line.Add(self.txt_numero, 0, wx.ALL, 5)
        main.Add(num_line, 0, wx.EXPAND)

        # Linha 1: Processo apenso e Documento prevento
        line1 = wx.BoxSizer(wx.HORIZONTAL)
        line1.Add(wx.StaticText(pnl, label="Processo Apenso (opcional):"), 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 5)
        self.txt_apenso = wx.TextCtrl(pnl, size=(200, -1))
        line1.Add(self.txt_apenso, 0, wx.ALL, 5)

        line1.AddSpacer(20)
        line1.Add(wx.StaticText(pnl, label="Documento Prevento (opcional):"), 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 5)
        self.txt_prevento = wx.TextCtrl(pnl, size=(200, -1))
        line1.Add(self.txt_prevento, 0, wx.ALL, 5)
        main.Add(line1, 0, wx.EXPAND)

        # Autores e Procuradores
        autores_box = wx.StaticBox(pnl, label="Autores e Procuradores")
        autores_sizer = wx.StaticBoxSizer(autores_box, wx.VERTICAL)
        autores_line = wx.BoxSizer(wx.HORIZONTAL)
        self.lst_autores = wx.ListBox(pnl, size=(300, 90))
        autores_line.Add(self.lst_autores, 0, wx.ALL, 5)
        btn_add_autor = wx.Button(pnl, label="Adicionar Autor")
        btn_del_autor = wx.Button(pnl, label="Remover Autor")
        autores_line_buttons = wx.BoxSizer(wx.VERTICAL)
        autores_line_buttons.Add(btn_add_autor, 0, wx.ALL, 5)
        autores_line_buttons.Add(btn_del_autor, 0, wx.ALL, 5)
        autores_line.Add(autores_line_buttons, 0, wx.ALL, 5)
        autores_sizer.Add(autores_line, 0, wx.EXPAND)

        # Procuradores dos Autores
        proc_box_a = wx.StaticBox(pnl, label="Procuradores dos Autores")
        proc_sizer_a = wx.StaticBoxSizer(proc_box_a, wx.VERTICAL)
        self.lst_proc_autores = wx.ListBox(pnl, size=(300, 90))
        proc_btns_a = wx.BoxSizer(wx.VERTICAL)
        btn_add_proc_a = wx.Button(pnl, label="Adicionar Proc. Autor")
        btn_del_proc_a = wx.Button(pnl, label="Remover Proc. Autor")
        proc_line_a = wx.BoxSizer(wx.HORIZONTAL)
        proc_line_a.Add(self.lst_proc_autores, 0, wx.ALL, 5)
        proc_btns_a.Add(btn_add_proc_a, 0, wx.ALL, 5)
        proc_btns_a.Add(btn_del_proc_a, 0, wx.ALL, 5)
        proc_line_a.Add(proc_btns_a, 0, wx.ALL, 5)
        proc_sizer_a.Add(proc_line_a, 0, wx.EXPAND)

        autores_sizer.Add(proc_sizer_a, 0, wx.EXPAND)
        main.Add(autores_sizer, 0, wx.EXPAND | wx.ALL, 5)

        # Réus e Procuradores
        reus_box = wx.StaticBox(pnl, label="Réus e Procuradores")
        reus_sizer = wx.StaticBoxSizer(reus_box, wx.VERTICAL)

        reus_line = wx.BoxSizer(wx.HORIZONTAL)
        self.lst_reus = wx.ListBox(pnl, size=(300, 90))
        reus_line.Add(self.lst_reus, 0, wx.ALL, 5)
        btn_add_reu = wx.Button(pnl, label="Adicionar Réu")
        btn_del_reu = wx.Button(pnl, label="Remover Réu")
        reus_line_buttons = wx.BoxSizer(wx.VERTICAL)
        reus_line_buttons.Add(btn_add_reu, 0, wx.ALL, 5)
        reus_line_buttons.Add(btn_del_reu, 0, wx.ALL, 5)
        reus_line.Add(reus_line_buttons, 0, wx.ALL, 5)
        reus_sizer.Add(reus_line, 0, wx.EXPAND)

        proc_box_r = wx.StaticBox(pnl, label="Procuradores dos Réus")
        proc_sizer_r = wx.StaticBoxSizer(proc_box_r, wx.VERTICAL)
        self.lst_proc_reus = wx.ListBox(pnl, size=(300, 90))
        proc_btns_r = wx.BoxSizer(wx.VERTICAL)
        btn_add_proc_r = wx.Button(pnl, label="Adicionar Proc. Réu")
        btn_del_proc_r = wx.Button(pnl, label="Remover Proc. Réu")
        proc_line_r = wx.BoxSizer(wx.HORIZONTAL)
        proc_line_r.Add(self.lst_proc_reus, 0, wx.ALL, 5)
        proc_btns_r.Add(btn_add_proc_r, 0, wx.ALL, 5)
        proc_btns_r.Add(btn_del_proc_r, 0, wx.ALL, 5)
        proc_line_r.Add(proc_btns_r, 0, wx.ALL, 5)
        proc_sizer_r.Add(proc_line_r, 0, wx.EXPAND)

        reus_sizer.Add(proc_sizer_r, 0, wx.EXPAND)
        main.Add(reus_sizer, 0, wx.EXPAND | wx.ALL, 5)

        # Setor Julgador e Julgador
        line2 = wx.BoxSizer(wx.HORIZONTAL)
        line2.Add(wx.StaticText(pnl, label="Setor Julgador:"), 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 5)
        self.choice_setor = wx.Choice(pnl, choices=list(SETORES_CODIGO.keys()))
        line2.Add(self.choice_setor, 0, wx.ALL, 5)
        line2.Add(wx.StaticText(pnl, label="Julgador:"), 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 5)
        self.txt_julgador = wx.TextCtrl(pnl, size=(250, -1))
        btn_buscar_julgador = wx.Button(pnl, label="Buscar Julgador")
        line2.Add(self.txt_julgador, 0, wx.ALL, 5)
        line2.Add(btn_buscar_julgador, 0, wx.ALL, 5)
        main.Add(line2, 0, wx.EXPAND)

        # Classe, Prioridade, Assunto
        line3 = wx.BoxSizer(wx.HORIZONTAL)
        line3.Add(wx.StaticText(pnl, label="Classe:"), 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 5)
        self.choice_classe = wx.Choice(pnl, choices=["Procedimento Comum", "Procedimento Extraordinário"])
        line3.Add(self.choice_classe, 0, wx.ALL, 5)
        self.chk_prioridade = wx.CheckBox(pnl, label="Prioridade")
        line3.Add(self.chk_prioridade, 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 5)
        line3.Add(wx.StaticText(pnl, label="Assunto:"), 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 5)
        self.txt_assunto = wx.TextCtrl(pnl, size=(250, -1))
        line3.Add(self.txt_assunto, 1, wx.ALL | wx.EXPAND, 5)
        main.Add(line3, 0, wx.EXPAND)

        # Datas e valor da causa
        line4 = wx.BoxSizer(wx.HORIZONTAL)
        line4.Add(wx.StaticText(pnl, label="Data de Início:"), 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 5)
        self.txt_data_inicio = wx.TextCtrl(pnl, value=datetime.now().strftime("%d/%m/%Y"), style=wx.TE_READONLY, size=(120, -1))
        line4.Add(self.txt_data_inicio, 0, wx.ALL, 5)

        line4.Add(wx.StaticText(pnl, label="Trânsito em Julgado:"), 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 5)
        self.choice_transito = wx.Choice(pnl, choices=["Não", "Sim"])
        self.choice_transito.SetSelection(0)
        line4.Add(self.choice_transito, 0, wx.ALL, 5)

        self.date_transito = (wx.adv.DatePickerCtrl(pnl) if hasattr(wx, "adv") else wx.TextCtrl(pnl, value=""))
        if hasattr(self.date_transito, "Enable"):
            self.date_transito.Enable(False)
        line4.Add(self.date_transito, 0, wx.ALL, 5)

        line4.Add(wx.StaticText(pnl, label="Valor da Causa:"), 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 5)
        self.txt_valor_causa = wx.TextCtrl(pnl, value="R$ 0,00", size=(120, -1))
        self.txt_valor_causa.Bind(wx.EVT_KILL_FOCUS, self._on_valor_causa_blur)
        line4.Add(self.txt_valor_causa, 0, wx.ALL, 5)
        main.Add(line4, 0, wx.EXPAND)

        # Custas
        custas_box = wx.StaticBox(pnl, label="Custas")
        custas_sizer = wx.StaticBoxSizer(custas_box, wx.VERTICAL)
        line_c1 = wx.BoxSizer(wx.HORIZONTAL)
        line_c1.Add(wx.StaticText(pnl, label="Pagador:"), 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 5)
        self.choice_pagador = wx.Choice(pnl, choices=["Autor", "Réu", "Terceiro", "Juízo"])
        line_c1.Add(self.choice_pagador, 0, wx.ALL, 5)
        line_c1.Add(wx.StaticText(pnl, label="Tipo:"), 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 5)
        self.choice_tipo_custa = wx.Choice(pnl, choices=["Inicial", "Recurso", "Pericial"])
        line_c1.Add(self.choice_tipo_custa, 0, wx.ALL, 5)
        self.txt_valor_custa = wx.TextCtrl(pnl, value="R$ 0,00", size=(100, -1))
        self.txt_valor_custa.Bind(wx.EVT_KILL_FOCUS, lambda e: self.txt_valor_custa.SetValue(self._format_currency_display(self.txt_valor_custa.GetValue())))
        line_c1.Add(self.txt_valor_custa, 0, wx.ALL, 5)
        line_c1.Add(wx.StaticText(pnl, label="Vencimento:"), 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 5)
        self.date_venc = wx.adv.DatePickerCtrl(pnl) if hasattr(wx, "adv") else wx.TextCtrl(pnl, value="")
        line_c1.Add(self.date_venc, 0, wx.ALL, 5)
        self.chk_pago = wx.CheckBox(pnl, label="Pago")
        line_c1.Add(self.chk_pago, 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 5)
        line_c1.Add(wx.StaticText(pnl, label="Data Pagamento:"), 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 5)
        self.date_pagamento = wx.adv.DatePickerCtrl(pnl) if hasattr(wx, "adv") else wx.TextCtrl(pnl, value="")
        line_c1.Add(self.date_pagamento, 0, wx.ALL, 5)
        btn_add_custa = wx.Button(pnl, label="Adicionar Custa")
        btn_pdf_custas = wx.Button(pnl, label="Gerar PDF das Custas")
        btn_edit_custa = wx.Button(pnl, label="Editar Pagamento da Custa")
        line_c1.Add(btn_add_custa, 0, wx.ALL, 5)
        line_c1.Add(btn_pdf_custas, 0, wx.ALL, 5)
        line_c1.Add(btn_edit_custa, 0, wx.ALL, 5)
        custas_sizer.Add(line_c1, 0, wx.EXPAND)

        self.lst_custas = wx.ListBox(pnl, size=(600, 100))
        custas_sizer.Add(self.lst_custas, 0, wx.ALL | wx.EXPAND, 5)
        main.Add(custas_sizer, 0, wx.EXPAND | wx.ALL, 5)

        # NOVO: Documentos
        doc_box = wx.StaticBox(pnl, label="Documentos")
        doc_sizer = wx.StaticBoxSizer(doc_box, wx.VERTICAL)
        doc_line = wx.BoxSizer(wx.HORIZONTAL)
        doc_line.Add(wx.StaticText(pnl, label="Protocolo por:"), 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 5)
        self.choice_doc_protocolo = wx.Choice(pnl, choices=["Autor", "Réu", "Terceiro", "Juízo"])
        doc_line.Add(self.choice_doc_protocolo, 0, wx.ALL, 5)
        doc_line.Add(wx.StaticText(pnl, label="Assunto:"), 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 5)
        self.choice_doc_assunto = wx.Choice(pnl, choices=[])
        doc_line.Add(self.choice_doc_assunto, 0, wx.ALL, 5)
        self.choice_doc_protocolo.Bind(wx.EVT_CHOICE, self._update_assunto_doc_choices)
        self._update_assunto_doc_choices(None)
        doc_line.Add(wx.StaticText(pnl, label="Data do Protocolo:"), 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 5)
        self.txt_doc_data = wx.TextCtrl(pnl, value=datetime.now().strftime("%d/%m/%Y"), size=(120, -1))
        doc_line.Add(self.txt_doc_data, 0, wx.ALL, 5)
        btn_cadastrar_doc = wx.Button(pnl, label="Cadastrar Documento")
        doc_line.Add(btn_cadastrar_doc, 0, wx.ALL, 5)
        # Novo: botão para abrir modelo jurídico
        btn_modelo_juridico = wx.Button(pnl, label="Abrir Modelo Jurídico")
        doc_line.Add(btn_modelo_juridico, 0, wx.ALL, 5)
        doc_sizer.Add(doc_line, 0, wx.EXPAND)
        self.lst_documentos = wx.ListBox(pnl, size=(600, 100))
        doc_sizer.Add(self.lst_documentos, 0, wx.ALL | wx.EXPAND, 5)
        main.Add(doc_sizer, 0, wx.EXPAND | wx.ALL, 5)

        # NOVO: Tramitações
        tram_box = wx.StaticBox(pnl, label="Tramitações")
        tram_sizer = wx.StaticBoxSizer(tram_box, wx.VERTICAL)
        self.lst_tramitacoes = wx.ListBox(pnl, size=(600, 100))
        tram_sizer.Add(self.lst_tramitacoes, 0, wx.ALL | wx.EXPAND, 5)

        # NOVO: Controles de tramitação
        tram_controls = wx.BoxSizer(wx.HORIZONTAL)
        tram_controls.Add(wx.StaticText(pnl, label="Destino:"), 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 5)
        # Inclui 'Arquivo' como destino especial de tramitação (arquivamento em Edax)
        self.choice_tram_destino = wx.Choice(pnl, choices=list(SETORES_CODIGO.keys()) + ["Arquivo"])
        tram_controls.Add(self.choice_tram_destino, 0, wx.ALL, 5)
        tram_controls.Add(wx.StaticText(pnl, label="Data/Hora Envio:"), 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 5)
        self.txt_tram_datahora = wx.TextCtrl(pnl, value=datetime.now().strftime("%d/%m/%Y %H:%M"), size=(160, -1))
        tram_controls.Add(self.txt_tram_datahora, 0, wx.ALL, 5)
        tram_controls.Add(wx.StaticText(pnl, label="Informações:"), 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 5)
        self.txt_tram_info = wx.TextCtrl(pnl, size=(250, -1))
        tram_controls.Add(self.txt_tram_info, 1, wx.ALL | wx.EXPAND, 5)
        btn_tramitar = wx.Button(pnl, label="Tramitar")
        tram_controls.Add(btn_tramitar, 0, wx.ALL, 5)
        btn_receber = wx.Button(pnl, label="Marcar Recebimento")
        tram_controls.Add(btn_receber, 0, wx.ALL, 5)
        tram_sizer.Add(tram_controls, 0, wx.EXPAND)

        main.Add(tram_sizer, 0, wx.EXPAND | wx.ALL, 5)

        # Audiências
        aud_box = wx.StaticBox(pnl, label="Audiência")
        aud_sizer = wx.StaticBoxSizer(aud_box, wx.VERTICAL)
        line_a1 = wx.BoxSizer(wx.HORIZONTAL)
        line_a1.Add(wx.StaticText(pnl, label="Assunto:"), 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 5)
        self.choice_assunto_aud = wx.Choice(pnl, choices=["Conciliação", "Instrução e Julgamento", "Classificatória", "Readaptação"])
        line_a1.Add(self.choice_assunto_aud, 0, wx.ALL, 5)
        line_a1.Add(wx.StaticText(pnl, label="Data/Hora (Cadastro):"), 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 5)
        self.txt_datahora_aud = wx.TextCtrl(pnl, value=datetime.now().strftime("%d/%m/%Y %H:%M"), size=(160, -1))
        line_a1.Add(self.txt_datahora_aud, 0, wx.ALL, 5)
        # NOVO: Campo de Data/Hora da Realização (usado ao marcar como realizada e no PDF)
        line_a1.Add(wx.StaticText(pnl, label="Data/Hora (Realização):"), 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 5)
        self.txt_realizacao_aud = wx.TextCtrl(pnl, value=datetime.now().strftime("%d/%m/%Y %H:%M"), size=(160, -1))
        line_a1.Add(self.txt_realizacao_aud, 0, wx.ALL, 5)
        # Tipo de documento gerado (Questionado no momento da criação)
        line_a1.Add(wx.StaticText(pnl, label="Documento:"), 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 5)
        self.choice_tipo_doc_aud = wx.Choice(pnl, choices=["Citação", "Intimação"])
        self.choice_tipo_doc_aud.SetSelection(0)
        line_a1.Add(self.choice_tipo_doc_aud, 0, wx.ALL, 5)
        aud_sizer.Add(line_a1, 0, wx.EXPAND)

        # Lista de audiências cadastradas
        self.list_audiencias = wx.ListCtrl(pnl, style=wx.LC_REPORT | wx.BORDER_SUNKEN, size=(-1, 160))
        self.list_audiencias.AppendColumn("Data/Hora", width=140)
        self.list_audiencias.AppendColumn("Doc Nº", width=100)
        self.list_audiencias.AppendColumn("Tipo Doc", width=100)
        self.list_audiencias.AppendColumn("Status", width=100)
        aud_sizer.Add(self.list_audiencias, 0, wx.ALL | wx.EXPAND, 5)

        # Botões de ação para audiências
        aud_actions = wx.BoxSizer(wx.HORIZONTAL)
        btn_cadastrar_aud = wx.Button(pnl, label="Cadastrar Audiência")
        btn_realizada = wx.Button(pnl, label="Marcar Realizada")
        btn_remarcar = wx.Button(pnl, label="Remarcar")
        btn_cancelar = wx.Button(pnl, label="Cancelar")
        aud_actions.Add(btn_cadastrar_aud, 0, wx.ALL, 5)
        aud_actions.Add(btn_realizada, 0, wx.ALL, 5)
        aud_actions.Add(btn_remarcar, 0, wx.ALL, 5)
        aud_actions.Add(btn_cancelar, 0, wx.ALL, 5)
        aud_sizer.Add(aud_actions, 0, wx.ALL | wx.ALIGN_RIGHT, 5)

        btn_pdf_aud = wx.Button(pnl, label="Gerar PDF dos Termos")
        aud_sizer.Add(btn_pdf_aud, 0, wx.ALL | wx.ALIGN_RIGHT, 5)
        main.Add(aud_sizer, 0, wx.EXPAND | wx.ALL, 5)

        # Ações
        actions = wx.BoxSizer(wx.HORIZONTAL)
        # NOVO: botão Salvar (apenas salvar alterações, sem criar novo processo)
        btn_salvar_apenas = wx.Button(pnl, label="Salvar")
        actions.Add(btn_salvar_apenas, 0, wx.ALL, 5)
        btn_salvar_tramitar = wx.Button(pnl, label="Salvar e Tramitar para Setor Julgador")
        btn_pdf_espelho = wx.Button(pnl, label="Gerar Espelho do Processo (PDF)")
        btn_pdf_cadastro = wx.Button(pnl, label="Gerar Documento de Cadastro (PDF)")
        btn_instancia_superior = wx.Button(pnl, label="Tramitar para Instância Superior (Zerotes)")
        btn_abrir_pasta = wx.Button(pnl, label="Abrir Pasta do Processo")
        actions.Add(btn_salvar_tramitar, 0, wx.ALL, 5)
        actions.Add(btn_pdf_espelho, 0, wx.ALL, 5)
        actions.Add(btn_pdf_cadastro, 0, wx.ALL, 5)
        actions.Add(btn_instancia_superior, 0, wx.ALL, 5)
        actions.Add(btn_abrir_pasta, 0, wx.ALL, 5)
        main.Add(actions, 0, wx.EXPAND)

        pnl.SetSizer(main)

        # Bindings
        btn_add_autor.Bind(wx.EVT_BUTTON, lambda e: self._add_nome_to_list(self.lst_autores, "Autor"))
        btn_del_autor.Bind(wx.EVT_BUTTON, lambda e: self._del_selected_from_list(self.lst_autores))
        btn_add_reu.Bind(wx.EVT_BUTTON, lambda e: self._add_nome_to_list(self.lst_reus, "Réu"))
        btn_del_reu.Bind(wx.EVT_BUTTON, lambda e: self._del_selected_from_list(self.lst_reus))
        btn_add_proc_a.Bind(wx.EVT_BUTTON, lambda e: self._add_nome_to_list(self.lst_proc_autores, "Proc. Autor"))
        btn_del_proc_a.Bind(wx.EVT_BUTTON, lambda e: self._del_selected_from_list(self.lst_proc_autores))
        btn_add_proc_r.Bind(wx.EVT_BUTTON, lambda e: self._add_nome_to_list(self.lst_proc_reus, "Proc. Réu"))
        btn_del_proc_r.Bind(wx.EVT_BUTTON, lambda e: self._del_selected_from_list(self.lst_proc_reus))
        btn_salvar_apenas.Bind(wx.EVT_BUTTON, self._salvar_apenas)

        btn_buscar_julgador.Bind(wx.EVT_BUTTON, self._buscar_julgador)
        self.choice_transito.Bind(wx.EVT_CHOICE, self._toggle_transito_control)
        # NOVO: recalcular valor quando o Tipo for alterado
        self.choice_tipo_custa.Bind(wx.EVT_CHOICE, self._on_tipo_custa_changed)
        btn_add_custa.Bind(wx.EVT_BUTTON, self._add_custa)
        btn_pdf_custas.Bind(wx.EVT_BUTTON, self._gerar_pdf_custas)
        btn_edit_custa.Bind(wx.EVT_BUTTON, self._editar_pagamento_custa)

        # NOVO: Bind dos documentos
        btn_cadastrar_doc.Bind(wx.EVT_BUTTON, self._cadastrar_documento_btn)
        self.lst_documentos.Bind(wx.EVT_LISTBOX_DCLICK, self._abrir_documento_pdf)
        # Novo: bind do botão Abrir Modelo Jurídico
        btn_modelo_juridico.Bind(wx.EVT_BUTTON, self._abrir_modelo_juridico)

        btn_pdf_aud.Bind(wx.EVT_BUTTON, self._gerar_pdf_audiencia)
        # Bindings de audiência
        btn_cadastrar_aud.Bind(wx.EVT_BUTTON, self._cadastrar_audiencia)
        btn_realizada.Bind(wx.EVT_BUTTON, self._marcar_audiencia_realizada)
        btn_remarcar.Bind(wx.EVT_BUTTON, self._remarcar_audiencia)
        btn_cancelar.Bind(wx.EVT_BUTTON, self._cancelar_audiencia)
        btn_salvar_tramitar.Bind(wx.EVT_BUTTON, self._salvar_e_tramitar)
        btn_pdf_espelho.Bind(wx.EVT_BUTTON, self._gerar_pdf_espelho)
        btn_pdf_cadastro.Bind(wx.EVT_BUTTON, self._gerar_pdf_cadastro)
        btn_instancia_superior.Bind(wx.EVT_BUTTON, self._tramitar_superior)
        btn_abrir_pasta.Bind(wx.EVT_BUTTON, self._abrir_pasta_processo)

        # NOVO: bindings de tramitação manual
        btn_tramitar.Bind(wx.EVT_BUTTON, self._tramitar_para_setor)
        btn_receber.Bind(wx.EVT_BUTTON, self._marcar_recebimento_manual)

        # Binding do botão de documentos
        btn_cadastrar_doc.Bind(wx.EVT_BUTTON, self._cadastrar_documento_btn)

    def _build_pesquisa_ui(self):
        pnl = self.pesquisa_tab
        s = wx.BoxSizer(wx.VERTICAL)

        s.Add(wx.StaticText(pnl, label=f"Pesquisando processos do setor: {self.usuario_setor}"), 0, wx.ALL, 5)
        # Barra de pesquisa por número e partes, com filtro de Trânsito
        search_line = wx.BoxSizer(wx.HORIZONTAL)
        search_line.Add(wx.StaticText(pnl, label="Pesquisar (nº processo, autores/réus):"), 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 5)
        self.txt_pesquisa = wx.SearchCtrl(pnl, style=wx.TE_PROCESS_ENTER, size=(300, -1))
        search_line.Add(self.txt_pesquisa, 0, wx.ALL, 5)
        # Filtro de Trânsito
        search_line.Add(wx.StaticText(pnl, label="Trânsito:"), 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 5)
        self.choice_pesq_transito = wx.Choice(pnl, choices=["Todos", "Sim", "Não"])
        self.choice_pesq_transito.SetSelection(0)  # Todos
        search_line.Add(self.choice_pesq_transito, 0, wx.ALL, 5)

        # Filtro por Setor atual (último destino), separando Edax de Arquivo
        search_line.Add(wx.StaticText(pnl, label="Setor atual:"), 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 5)
        setores_list = list(SETORES_CODIGO.keys())
        if "Arquivo" not in setores_list:
            setores_list.append("Arquivo")
        self.choice_pesq_setor = wx.Choice(pnl, choices=["Todos"] + setores_list)
        self.choice_pesq_setor.SetSelection(0)
        search_line.Add(self.choice_pesq_setor, 0, wx.ALL, 5)

        btn_novo = wx.Button(pnl, label="Novo Processo")
        search_line.Add(btn_novo, 0, wx.ALL, 5)
        s.Add(search_line, 0, wx.EXPAND | wx.ALL, 5)

        self.lst_pesquisa = wx.ListCtrl(pnl, style=wx.LC_REPORT, size=(-1, 300))
        self.lst_pesquisa.InsertColumn(0, "Número", width=200)
        self.lst_pesquisa.InsertColumn(1, "Assunto", width=200)
        self.lst_pesquisa.InsertColumn(2, "Classe", width=160)
        self.lst_pesquisa.InsertColumn(3, "Prioridade", width=90)
        self.lst_pesquisa.InsertColumn(4, "Setor Julgador", width=160)
        self.lst_pesquisa.InsertColumn(5, "Trânsito", width=90)
        self.lst_pesquisa.InsertColumn(6, "Recebimento Em", width=160)
        s.Add(self.lst_pesquisa, 1, wx.ALL | wx.EXPAND, 5)

        btns_line = wx.BoxSizer(wx.HORIZONTAL)
        btn_refresh = wx.Button(pnl, label="Atualizar Lista")
        btn_abrir = wx.Button(pnl, label="Abrir Processo Selecionado")
        btns_line.Add(btn_refresh, 0, wx.ALL, 5)
        btns_line.Add(btn_abrir, 0, wx.ALL, 5)

        s.Add(btns_line, 0, wx.ALL | wx.ALIGN_RIGHT, 5)
        pnl.SetSizer(s)

        btn_refresh.Bind(wx.EVT_BUTTON, lambda e: self._carregar_lista_processos())
        btn_abrir.Bind(wx.EVT_BUTTON, self._abrir_processo_selecionado)
        self.lst_pesquisa.Bind(wx.EVT_LIST_ITEM_ACTIVATED, self._abrir_processo_selecionado)
        # Bindings da pesquisa e novo processo
        self.txt_pesquisa.Bind(wx.EVT_TEXT, self._on_pesquisar)
        self.txt_pesquisa.Bind(wx.EVT_TEXT_ENTER, self._on_pesquisar)
        self.choice_pesq_transito.Bind(wx.EVT_CHOICE, self._on_pesquisar)
        self.choice_pesq_setor.Bind(wx.EVT_CHOICE, self._on_pesquisar)
        btn_novo.Bind(wx.EVT_BUTTON, self._novo_processo)

        self._carregar_lista_processos()

    def _carregar_lista_processos(self):
        self.lst_pesquisa.DeleteAllItems()
        processos = load_json(PROCESSOS_JSON)
        filtro = self.txt_pesquisa.GetValue().strip().lower() if hasattr(self, 'txt_pesquisa') else ""
        filtro_transito = (self.choice_pesq_transito.GetStringSelection() if hasattr(self, 'choice_pesq_transito') else "Todos")
        filtro_setor = (self.choice_pesq_setor.GetStringSelection() if hasattr(self, 'choice_pesq_setor') else "Todos")
        idx = 0
        for p in processos:
            trams = p.get("tramitacoes", [])
            destino = trams[-1]["destino"] if trams else ""
            # Aplica filtro por Setor atual (último destino)
            if filtro_setor != "Todos":
                if destino != filtro_setor:
                    continue

            # Filtro por número e nomes das partes (autores/réus)
            if filtro:
                numero = (p.get("numero") or "").lower()
                partes = [str(n).lower() for n in (p.get("autores") or [])] + [str(n).lower() for n in (p.get("reus") or [])]
                if not (filtro in numero or any(filtro in nome for nome in partes)):
                    continue
            # Filtro por Trânsito: Sim/Não/Todos
            has_transito = bool(p.get("data_transito_julgado"))
            if filtro_transito == "Sim" and not has_transito:
                continue
            if filtro_transito == "Não" and has_transito:
                continue

            i = self.lst_pesquisa.InsertItem(idx, p.get("numero", ""))
            self.lst_pesquisa.SetItem(i, 1, p.get("assunto", ""))
            self.lst_pesquisa.SetItem(i, 2, p.get("classe", ""))
            self.lst_pesquisa.SetItem(i, 3, "Sim" if p.get("prioridade") else "Não")
            self.lst_pesquisa.SetItem(i, 4, p.get("setor_julgador", ""))
            self.lst_pesquisa.SetItem(i, 5, "Sim" if has_transito else "Não")
            # Preencher última data de recebimento de tramitação (se houver)
            ultimo_receb = ""
            for t in reversed(trams):
                dr = t.get("data_recebimento")
                if dr:
                    ultimo_receb = dr
                    break
            self.lst_pesquisa.SetItem(i, 6, ultimo_receb)
            idx += 1

    def _buscar_julgador(self, event):
        setor = self.choice_setor.GetStringSelection()
        if not setor:
            wx.MessageBox("Selecione o Setor Julgador primeiro.", "Aviso", wx.OK | wx.ICON_INFORMATION)
            return

        try:
            alvo_codigo = SETORES_COLAB_CODIGO.get(setor)
            if not alvo_codigo:
                wx.MessageBox("Código de colaborador para o setor não encontrado.", "Aviso", wx.OK | wx.ICON_INFORMATION)
                return

            colaboradores_path = os.path.join(DATA_DIR, "colaboradores.json")
            colaboradores = load_json(colaboradores_path)
            encontrado = next((c for c in colaboradores if c.get("codigo") == alvo_codigo), None)
            if encontrado:
                nome = encontrado.get("nome") or encontrado.get("username") or alvo_codigo
                self.txt_julgador.SetValue(nome)
            else:
                wx.MessageBox(f"Colaborador {alvo_codigo} não encontrado em colaboradores.json. Preencha manualmente.", "Aviso", wx.OK | wx.ICON_INFORMATION)
        except Exception as e:
            wx.MessageBox(f"Erro ao buscar julgador: {e}", "Erro", wx.OK | wx.ICON_ERROR)

    def _add_nome_to_list(self, lst: wx.ListBox, rotulo: str):
        dlg = wx.TextEntryDialog(self, f"Informe o nome ({rotulo}):", "Cadastro")
        if dlg.ShowModal() == wx.ID_OK:
            nome = dlg.GetValue().strip()
            if nome:
                lst.Append(nome)
        dlg.Destroy()

    def _del_selected_from_list(self, lst: wx.ListBox):
        sel = lst.GetSelection()
        if sel != wx.NOT_FOUND:
            lst.Delete(sel)

    # NOVO: resolve nomes do pagador conforme tipo selecionado
    def _resolver_pagador_para_custa(self, tipo_pagador: str) -> str | None:
        def _manual_dialog(titulo: str) -> str | None:
            dlg = wx.TextEntryDialog(self, titulo, "Pagador", "")
            if dlg.ShowModal() == wx.ID_OK:
                val = dlg.GetValue().strip()
                dlg.Destroy()
                nomes = [s.strip() for s in val.split(",") if s.strip()]
                return ", ".join(nomes) if nomes else None
            dlg.Destroy()
            return None

        if tipo_pagador == "Autor":
            autores = [self.lst_autores.GetString(i) for i in range(self.lst_autores.GetCount())]
            if autores:
                dlg = wx.MultiChoiceDialog(self, "Selecione o(s) Autor(es) pagador(es):", "Pagador - Autor", autores)
                if dlg.ShowModal() != wx.ID_OK:
                    dlg.Destroy()
                    return None
                idxs = dlg.GetSelections()
                dlg.Destroy()
                selecionados = [autores[i] for i in idxs] if idxs else []
                if not selecionados:
                    wx.MessageBox("Nenhum Autor selecionado. Informe manualmente.", "Aviso", wx.OK | wx.ICON_INFORMATION)
                    return _manual_dialog("Informe o(s) Autor(es) pagador(es) (separe por vírgulas):")
                return ", ".join(selecionados)
            else:
                wx.MessageBox("Não há autores cadastrados. Informe manualmente.", "Aviso", wx.OK | wx.ICON_INFORMATION)
                return _manual_dialog("Informe o(s) Autor(es) pagador(es) (separe por vírgulas):")

        if tipo_pagador == "Réu":
            reus = [self.lst_reus.GetString(i) for i in range(self.lst_reus.GetCount())]
            if reus:
                dlg = wx.MultiChoiceDialog(self, "Selecione o(s) Réu(s) pagador(es):", "Pagador - Réu", reus)
                if dlg.ShowModal() != wx.ID_OK:
                    dlg.Destroy()
                    return None
                idxs = dlg.GetSelections()
                dlg.Destroy()
                selecionados = [reus[i] for i in idxs] if idxs else []
                if not selecionados:
                    wx.MessageBox("Nenhum Réu selecionado. Informe manualmente.", "Aviso", wx.OK | wx.ICON_INFORMATION)
                    return _manual_dialog("Informe o(s) Réu(s) pagador(es) (separe por vírgulas):")
                return ", ".join(selecionados)
            else:
                wx.MessageBox("Não há réus cadastrados. Informe manualmente.", "Aviso", wx.OK | wx.ICON_INFORMATION)
                return _manual_dialog("Informe o(s) Réu(s) pagador(es) (separe por vírgulas):")

        if tipo_pagador == "Juízo":
            setor = self.choice_setor.GetStringSelection()
            if not setor:
                wx.MessageBox("Defina o Setor Julgador para usar como pagador.", "Aviso", wx.OK | wx.ICON_WARNING)
                return None
            return setor

        if tipo_pagador == "Terceiro":
            return _manual_dialog("Informe o(s) nome(s) do pagador (separe múltiplos por vírgulas):")

        return None

    def _add_custa(self, event):
        try:
            pagador_tipo = self.choice_pagador.GetStringSelection()
            tipo = self.choice_tipo_custa.GetStringSelection()

            # NOVO: coletar nomes do pagador conforme tipo
            pagador_nomes = self._resolver_pagador_para_custa(pagador_tipo)
            if pagador_nomes is None:
                return  # usuário cancelou ou faltou informação

            # NOVO: usar o valor já calculado no campo de valor da custa (não recalcular aqui)
            valor_f = self._parse_currency_to_float(self.txt_valor_custa.GetValue())

            venc = self._get_date_from_ctrl(self.date_venc)

            entry = {
                "pagador": pagador_nomes,
                "tipo": tipo,
                "valor": float(f"{valor_f:.2f}"),
                "vencimento": venc,
                "pago": False,
                "data_pagamento": None,
            }
            self.custas.append(entry)
            self.lst_custas.Append(f"{tipo} - {pagador_nomes} - R$ {valor_f:,.2f} - Ven: {venc or ''} - Pago: Não")
        except Exception as e:
            wx.MessageBox(f"Erro ao adicionar custa: {e}", "Erro", wx.OK | wx.ICON_ERROR)

    def _get_date_from_ctrl(self, ctrl):
        # Compatível com wx.adv.DatePickerCtrl ou TextCtrl
        if hasattr(wx, "adv") and isinstance(ctrl, wx.adv.DatePickerCtrl):
            dt = ctrl.GetValue()
            try:
                py_dt = datetime(dt.GetYear(), dt.GetMonth()+1, dt.GetDay())
                return py_dt.strftime("%d/%m/%Y")
            except Exception:
                return None
        else:
            val = ctrl.GetValue().strip()
            return val or None

    def _salvar_e_tramitar(self, event):
        if self._bloquear_se_somente_leitura():
            return
        try:
            setor_julgador = self.choice_setor.GetStringSelection()
            if not setor_julgador:
                wx.MessageBox("Defina o Setor Julgador.", "Aviso", wx.OK | wx.ICON_WARNING)
                return

            # CONFIRMAÇÃO: salvar e tramitar para setor julgador
            dlg = wx.MessageDialog(self,
                                   f"Tem certeza que deseja salvar e tramitar para {setor_julgador}?",
                                   "Confirmação",
                                   wx.YES_NO | wx.NO_DEFAULT | wx.ICON_WARNING)
            res = dlg.ShowModal()
            dlg.Destroy()
            if res != wx.ID_YES:
                return

            numero = gerar_numero_processo(setor_julgador)
            pasta = criar_pasta_processo(numero)

            data_inicio = self.txt_data_inicio.GetValue()
            classe = self.choice_classe.GetStringSelection()
            prioridade = self.chk_prioridade.GetValue()
            assunto = self.txt_assunto.GetValue().strip()
            julgador = self.txt_julgador.GetValue().strip()
            apenso = self.txt_apenso.GetValue().strip() or None
            prevento = self.txt_prevento.GetValue().strip() or None
            transito_choice = self.choice_transito.GetStringSelection()
            transito_julgado = None
            if transito_choice == "Sim":
                transito_julgado = self._get_date_from_ctrl(self.date_transito)

            valor_causa = self._parse_currency_to_float(self.txt_valor_causa.GetValue())

            autores = [self.lst_autores.GetString(i) for i in range(self.lst_autores.GetCount())]
            proc_autores = [self.lst_proc_autores.GetString(i) for i in range(self.lst_proc_autores.GetCount())]
            reus = [self.lst_reus.GetString(i) for i in range(self.lst_reus.GetCount())]
            proc_reus = [self.lst_proc_reus.GetString(i) for i in range(self.lst_proc_reus.GetCount())]

            processo = {
                "numero": numero,
                "pasta": pasta,
                "setor_julgador": setor_julgador,
                "julgador": self.txt_julgador.GetValue().strip(),
                "classe": self.choice_classe.GetStringSelection(),
                "prioridade": self.chk_prioridade.GetValue(),
                "assunto": self.txt_assunto.GetValue().strip(),
                "data_inicio": self.txt_data_inicio.GetValue().strip(),
                "data_transito_julgado": (self._get_date_from_ctrl(self.date_transito) if self.choice_transito.GetStringSelection() == "Sim" else None),
                "valor_causa": self._parse_currency_to_float(self.txt_valor_causa.GetValue()),
                "autores": [self.lst_autores.GetString(i) for i in range(self.lst_autores.GetCount())],
                "procuradores_autores": [self.lst_proc_autores.GetString(i) for i in range(self.lst_proc_autores.GetCount())],
                "reus": [self.lst_reus.GetString(i) for i in range(self.lst_reus.GetCount())],
                "procuradores_reus": [self.lst_proc_reus.GetString(i) for i in range(self.lst_proc_reus.GetCount())],
                "apenso": self.txt_apenso.GetValue().strip() or None,
                "documento_prevento": self.txt_prevento.GetValue().strip() or None,
                "observacao": "",
                "custas": self.custas.copy(),
                "documentos": self.documentos.copy(),
                "audiencias": self.audiencias.copy(),
                "tramitacoes": []
            }

            # Tramitação inicial para setor julgador
            tram = {
                "origem": self.usuario_setor,
                "destino": setor_julgador,
                "informacao": "Cadastro inicial e tramitação ao setor julgador.",
                "data_envio": datetime.now().strftime("%d/%m/%Y %H:%M"),
                "data_recebimento": None,
                "quem_tramitou": self.usuario_nome,
                "quem_recebeu": None  # novo campo
            }
            processo["tramitacoes"].append(tram)

            processos = load_json(PROCESSOS_JSON)
            processos.append(processo)
            save_json(PROCESSOS_JSON, processos)

            wx.MessageBox(f"Processo {numero} cadastrado e tramitado para {setor_julgador}.\nPasta: {pasta}", "Sucesso", wx.OK | wx.ICON_INFORMATION)
            self.processo_data = processo
            # Atualiza campo de número (se existir)
            try:
                if hasattr(self, "txt_numero"):
                    self.txt_numero.SetValue(str(numero))
            except Exception:
                pass
            # Opcional: copiar imediatamente para a área de transferência
            try:
                self._copy_text_to_clipboard(str(numero))
            except Exception:
                pass
            self._carregar_lista_processos()

        except Exception as e:
            wx.MessageBox(f"Erro ao salvar e tramitar: {e}", "Erro", wx.OK | wx.ICON_ERROR)

    def _gerar_pdf_espelho(self, event):
        p = self.processo_data
        if not p or not p.get("numero"):
            wx.MessageBox("Cadastre e salve o processo antes de gerar o espelho.", "Aviso", wx.OK | wx.ICON_WARNING)
            return
        pasta = criar_pasta_processo(p["numero"])
        path = os.path.join(pasta, f"Espelho_{p['numero']}.pdf")

        c = canvas.Canvas(path, pagesize=A4)
        draw_background_juridico(c, p.get("numero"))
        y = A4[1] - 55*mm

        # Helper para quebra de linha simples
        def draw_wrapped(text, x, y, max_w, lh=6*mm, font=("Times-Roman", 12)):
            bottom_margin = 30*mm  # margem segura para não invadir rodapé
            c.setFont(*font)
            words = str(text or "").split()
            line = ""
            for w in words:
                test = (line + " " + w).strip()
                if c.stringWidth(test, font[0], font[1]) <= max_w:
                    line = test
                else:
                    # checa margem antes de desenhar a linha atual
                    if y < bottom_margin:
                        c.showPage()
                        draw_background_juridico(c, p.get("numero"))
                        c.setFont(*font)
                        y = A4[1] - 55*mm
                    c.drawString(x, y, line); y -= lh
                    # checa margem após desenhar
                    if y < bottom_margin:
                        c.showPage()
                        draw_background_juridico(c, p.get("numero"))
                        c.setFont(*font)
                        y = A4[1] - 55*mm
                    line = w
            if line:
                if y < bottom_margin:
                    c.showPage()
                    draw_background_juridico(c, p.get("numero"))
                    c.setFont(*font)
                    y = A4[1] - 55*mm
                c.drawString(x, y, line); y -= lh
                if y < bottom_margin:
                    c.showPage()
                    draw_background_juridico(c, p.get("numero"))
                    c.setFont(*font)
                    y = A4[1] - 55*mm
            return y

        # Título “Consulta de Documentos”
        c.setFont("Times-Bold", 16)
        c.drawCentredString(A4[0]/2, y+6*mm, "Consulta de Documentos")
        y -= 6*mm
        c.setFont("Times-Roman", 12)
        c.drawCentredString(A4[0]/2, y+6*mm, "Nº DO PROTOCOLO")
        y -= 6*mm
        c.setFont("Times-Bold", 14)
        c.drawCentredString(A4[0]/2, y+6*mm, p["numero"])
        y -= 10*mm

        # Dados do Processo
        c.setFont("Times-Bold", 12)
        c.drawString(30*mm, y, "DADOS DO PROCESSO")
        y -= 6*mm
        c.line(30*mm, y, A4[0]-50*mm, y)
        y -= 8*mm
        c.setFont("Times-Roman", 12)

        doc_principal = (p.get("documentos") or [{}])[0].get("numero") or "-"
        idade_dias = "-"
        try:
            dt_inicio = datetime.strptime(p.get("data_inicio"), "%d/%m/%Y")
            idade_dias = (datetime.now() - dt_inicio).days
        except Exception:
            pass

        linhas = [
            ("Documento Principal", doc_principal),
            ("Apenso", p.get("apenso") or ""),
            ("Data de Início", p.get("data_inicio") or ""),
            ("Prevento", ""),
            ("Documento Prevento", p.get("documento_prevento") or ""),
            ("Idade", f"{idade_dias} dias"),
            ("Prioridade", "SIM" if p.get("prioridade") else "NÃO"),
            ("Assunto", p.get("assunto") or ""),
            ("Classe", p.get("classe") or ""),
            ("Comarca", "Belém-Pa"),
            ("Arquivado", "SIM" if p.get("arquivado") else "NÃO" if p.get("arquivado") is not None else ""),
            ("Data de Trânsito", p.get("data_transito_julgado") or ""),
        ]
        for label, val in linhas:
            y = draw_wrapped(f"{label}: {val}", 30*mm, y, A4[0]-50*mm)

        # ENVOLVIDOS: todos autores, réus e procuradores
        y -= 4*mm
        c.setFont("Times-Bold", 12)
        c.drawString(30*mm, y, "ENVOLVIDOS")
        y -= 6*mm
        c.setFont("Times-Bold", 11)
        c.drawString(30*mm, y, "AUTOR")
        c.drawString(A4[0]/2 + 10*mm, y, "RÉU")
        y -= 6*mm
        c.setFont("Times-Roman", 12)
        autores = p.get("autores", [])
        reus = p.get("reus", [])
        max_len = max(len(autores), len(reus))
        for i in range(max_len):
            a = autores[i] if i < len(autores) else ""
            r = reus[i] if i < len(reus) else ""
            c.drawString(30*mm, y, a)
            c.drawString(A4[0]/2 + 10*mm, y, r)
            y -= 6*mm
            if y < 25*mm:
                c.showPage(); draw_header_cabecalho(c); draw_right_logo(c); y = A4[1] - 55*mm

        procs_aut = p.get("procuradores_autores", [])
        procs_reu = p.get("procuradores_reus", [])
        if procs_aut or procs_reu:
            y -= 4*mm
            c.setFont("Times-Bold", 11)
            c.drawString(30*mm, y, "PROC. AUTOR")
            c.drawString(A4[0]/2 + 10*mm, y, "PROC. RÉU")
            y -= 6*mm
            c.setFont("Times-Roman", 12)
            max_len_pr = max(len(procs_aut), len(procs_reu))
            for i in range(max_len_pr):
                pa = procs_aut[i] if i < len(procs_aut) else ""
                pr = procs_reu[i] if i < len(procs_reu) else ""
                c.drawString(30*mm, y, pa)
                c.drawString(A4[0]/2 + 10*mm, y, pr)
                y -= 6*mm
                if y < 25*mm:
                    c.showPage(); draw_header_cabecalho(c); draw_right_logo(c); y = A4[1] - 55*mm

        # Observações
        y -= 8*mm
        c.setFont("Times-Bold", 12)
        c.drawString(30*mm, y, "OUTRAS INFORMAÇÕES")
        y -= 6*mm
        c.setFont("Times-Roman", 12)
        y = draw_wrapped(f"Observação: {p.get('observacao','')}", 30*mm, y, A4[0]-50*mm)

        # Protocolos (Documentos)
        c.setFont("Times-Bold", 12)
        c.drawString(30*mm, y, "PROTOCOLOS")
        y -= 6*mm
        c.setFont("Times-Roman", 12)
        for doc in p.get("documentos", []):
            txt = f"{doc.get('protocolo_por','')}  {doc.get('data_protocolo','')}  {doc.get('assunto','')}  {doc.get('numero','')}"
            y = draw_wrapped(txt, 30*mm, y, A4[0]-50*mm)

        # Tramitações
        y -= 8*mm
        c.setFont("Times-Bold", 12)
        c.drawString(30*mm, y, "TRAMITAÇÃO")
        y -= 6*mm
        c.setFont("Times-Roman", 12)
        for t in p.get("tramitacoes", []):
            txt = (
                f"Origem: {t.get('origem','')} -> Destino: {t.get('destino','')} | "
                f"Envio: {t.get('data_envio','')} | Recebimento: {t.get('data_recebimento','-')} | "
                f"Por: {t.get('quem_tramitou','')} | Info: {t.get('informacao','')}"
            )
            y = draw_wrapped(txt, 30*mm, y, A4[0]-50*mm)

        # Custas
        y -= 8*mm
        c.setFont("Times-Bold", 12)
        c.drawString(30*mm, y, "CUSTAS")
        y -= 6*mm
        c.setFont("Times-Roman", 12)
        for custa in p.get("custas", []):
                tipo = custa.get("tipo", "N/D")
                venc = custa.get("vencimento") or ""
                valor = float(custa.get("valor", 0) or 0)
                status = "Pago" if custa.get("pago") else "Em aberto"
                txt = f"{tipo}  {venc}  R$ {valor:,.2f}  {status}"
                y = draw_wrapped(txt, 30*mm, y, A4[0]-50*mm)

        # Rodapé apenas com data/hora (sem numeração fixa de páginas)
        c.setFont("Times-Roman", 10)
        c.drawString(30*mm, 20*mm, datetime.now().strftime("%d/%m/%Y %H:%M:%S"))

        c.save()
        wx.MessageBox(f"PDF gerado: {path}", "Sucesso", wx.OK | wx.ICON_INFORMATION)

    def _gerar_pdf_cadastro(self, event):
        p = self.processo_data
        if not p or not p.get("numero"):
            wx.MessageBox("Cadastre e salve o processo antes de gerar o documento de cadastro.", "Aviso", wx.OK | wx.ICON_WARNING)
            return
        pasta = criar_pasta_processo(p["numero"])
        path = os.path.join(pasta, f"Cadastro_{p['numero']}.pdf")

        c = canvas.Canvas(path, pagesize=A4)
        draw_background_juridico(c, p.get("numero"))
        c.setFont("Times-Roman", 12)
        y = A4[1] - 50*mm

        # Captura a data/hora da primeira tramitação (botão "Salvar e Tramitar...")
        primeira_tram_dt = None
        try:
            for t in p.get("tramitacoes", []):
                dt = t.get("data_envio")
                if dt:
                    primeira_tram_dt = dt  # formato esperado: "dd/mm/aaaa HH:MM"
                    break
        except Exception:
            primeira_tram_dt = None

        # Helper de quebra automática
        def wrap_value(x, y, text, max_w, lh=7*mm, font=("Times-Roman", 12)):
            c.setFont(*font)
            words = str(text or "-").split()
            line = ""
            for w in words:
                t = (line + " " + w).strip()
                if c.stringWidth(t, font[0], font[1]) <= max_w:
                    line = t
                else:
                    c.drawString(x, y, line); y -= lh
                    line = w
                    if y < 25*mm:
                        c.showPage()
                        draw_background_juridico(c, p.get("numero"))
                        c.setFont(*font)
                        y = A4[1] - 50*mm
            if line:
                c.drawString(x, y, line); y -= lh
            return y

        # Título central "DISTRIBUIÇÃO"
        c.setFont("Times-Bold", 14)
        c.drawCentredString(A4[0]/2, y, "DISTRIBUIÇÃO")
        y -= 10*mm
        c.setFont("Times-Roman", 12)

        # Bloco de campos em duas colunas com quebra
        left_x_label, left_x_val = 30*mm, 70*mm
        right_x_label, right_x_val = 130*mm, 170*mm
        col_w = 100*mm

        def row(label, value, right_label=None, right_value=None):
            nonlocal y
            c.drawString(left_x_label, y, f"{label}:")
            y = wrap_value(left_x_val, y, value, col_w)
            if right_label is not None:
                c.drawString(right_x_label, y + 7*mm, f"{right_label}:")
                y = wrap_value(right_x_val, y + 7*mm, right_value, col_w)

        row("Protocolo", p.get("numero"))
        doc_principal = (p.get("documentos") or [{}])[0].get("numero")
        row("Documento Principal", doc_principal)
        row("Protocolo Apenso", p.get("apenso"))
        row("Prevento", None)
        row("Documento Prevento", p.get("documento_prevento"))
        valor_mask = self._format_currency_display(f"{p.get('valor_causa', 0):.2f}")
        row("Valor da Causa", valor_mask)
        row("Data de Cadastro", p.get("data_inicio"))
        row("Data de Distribuição", p.get("data_inicio"))
        row("Setor Julgador", p.get("setor_julgador"))
        row("Diretor Julgador", p.get("julgador"))

        row("Classe", p.get("classe"))
        row("Assunto", p.get("assunto"))
        row("Prioridade", "SIM" if p.get("prioridade") else "NÃO")
        
        # Linha separadora e títulos "ENVOLVIDOS"
        y -= 3*mm
        c.line(30*mm, y, A4[0]-30*mm, y)
        y -= 7*mm
        c.setFont("Times-Bold", 12)
        c.drawCentredString(A4[0]/2, y, "ENVOLVIDOS")
        y -= 7*mm
        c.setFont("Times-Bold", 11)
        c.drawString(30*mm, y, "AUTOR")
        c.drawString(A4[0]/2 + 10*mm, y, "RÉU")
        y -= 6*mm
        c.setFont("Times-Roman", 12)

        autores = p.get("autores", [])
        reus = p.get("reus", [])
        max_len = max(len(autores), len(reus))
        for i in range(max_len):
            a = autores[i] if i < len(autores) else ""
            r = reus[i] if i < len(reus) else ""
            c.drawString(30*mm, y, a)
            c.drawString(A4[0]/2 + 10*mm, y, r)
            y -= 6*mm
            if y < 25*mm:
                c.showPage(); draw_header_cabecalho(c); c.setFont("Times-Roman", 12); y = A4[1] - 50*mm

        # Rodapé de remessa (usa a data/hora da primeira tramitação, se existir)
        y -= 12*mm
        c.setFont("Times-Roman", 10)
        c.drawCentredString(A4[0]/2, y, "Remessa")
        y -= 6*mm
        c.drawCentredString(A4[0]/2, y, "Nesta data faço remessa dos presentes autos à")
        y -= 6*mm
        c.drawCentredString(A4[0]/2, y, f"DIRETORIA DE {p.get('setor_julgador','').upper()}")
        y -= 6*mm
        c.drawCentredString(A4[0]/2, y, primeira_tram_dt or datetime.now().strftime("%d/%m/%Y %H:%M"))

        c.showPage()
        c.save()

        # Agregar PDFs dos protocolos (se biblioteca de merge estiver disponível)
        merged_ok = False
        try:
            from pypdf import PdfMerger
            merger = PdfMerger()
            merged_ok = True
        except Exception:
            try:
                from PyPDF2 import PdfMerger
                merger = PdfMerger()
                merged_ok = True
            except Exception:
                merged_ok = False

        if merged_ok:
            arquivos = [path]
            # Adiciona PDFs cujo nome é o número do documento (se existirem)
            for doc in p.get("documentos", []):
                num = doc.get("numero")
                if num:
                    doc_pdf = os.path.join(pasta, f"{num}.pdf")
                    if os.path.exists(doc_pdf):
                        arquivos.append(doc_pdf)
            if len(arquivos) > 1:
                for arq in arquivos:
                    try:
                        merger.append(arq)
                    except Exception:
                        pass
                combinado = os.path.join(pasta, f"Cadastro_{p['numero']}_com_protocolos.pdf")
                try:
                    merger.write(combinado)
                    merger.close()
                    wx.MessageBox(f"PDF gerado: {path}\nPDF combinado: {combinado}", "Sucesso", wx.OK | wx.ICON_INFORMATION)
                except Exception:
                    wx.MessageBox(f"PDF gerado: {path}\nFalha ao combinar protocolos.", "Aviso", wx.OK | wx.ICON_WARNING)
            else:
                wx.MessageBox(f"PDF gerado: {path}\nNenhum PDF de protocolo adicional encontrado.", "Sucesso", wx.OK | wx.ICON_INFORMATION)
        else:
            wx.MessageBox("PDF gerado. Para combinar com protocolos, instale 'pypdf' ou 'PyPDF2'.", "Sucesso", wx.OK | wx.ICON_INFORMATION)

    def _gerar_pdf_custas(self, event):
        p = self.processo_data
        if not p or not p.get("numero"):
            wx.MessageBox("Cadastre e salve o processo antes de gerar o PDF das custas.", "Aviso", wx.OK | wx.ICON_WARNING)
            return

        # Seleciona uma custa específica (gerar boleto dessa custa)
        idx_custa = self.lst_custas.GetSelection()
        if idx_custa == wx.NOT_FOUND:
            wx.MessageBox("Selecione uma custa na lista para gerar o boleto (PDF).", "Aviso", wx.OK | wx.ICON_INFORMATION)
            return
        custa = self.custas[idx_custa]
        # ... existing code ...
        # Cria documento automaticamente (Nosso Número)
        doc = self.adicionar_documento("Sistema", "Custas", datetime.now().strftime("%d/%m/%Y"))
        nosso_numero = doc["numero"]
        try:
            self.lst_documentos.Append(f"{doc['numero']} - Custas - Sistema - {doc['data_protocolo']}")
        except Exception:
            pass

        # Configurações (Beneficiário e chave PIX por CPF/CNPJ)
        conf_path = os.path.join(DATA_DIR, "configuracoes.json")
        cfg = load_json(conf_path)
        nome_benef = cfg.get("nome_instituicao", "Huargos")
        cpf_ou_cnpj = cfg.get("cpf") or cfg.get("cnpj") or ""
        endereco_benef = f"{cfg.get('logradouro','')} {cfg.get('numero','')}, {cfg.get('bairro','')} - {cfg.get('cidade','')}/{cfg.get('uf','')} CEP: {cfg.get('cep','')}"
        cidade_benef = cfg.get("cidade", "") or "Belem"

        pasta = criar_pasta_processo(p["numero"])
        path = os.path.join(pasta, f"{nosso_numero}.pdf")

        # Helpers
        def parse_currency(v):
            try:
                return float(str(v).replace("R$", "").replace(".", "").replace(",", ".").strip())
            except Exception:
                return float(v) if isinstance(v, (int, float)) else 0.0

        def fmt(v):
            return f"R$ {v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")

        base_valor = float(custa.get("valor", 0.0))
        multa = 0.0
        juros = 0.0
        venc_str = custa.get("vencimento")
        if venc_str:
            try:
                dt_venc = datetime.strptime(venc_str, "%d/%m/%Y").date()
                hoje = datetime.now().date()
                if hoje > dt_venc:
                    dias = (hoje - dt_venc).days
                    meses = max(1, math.ceil(dias / 30))
                    multa = round(base_valor * 0.02, 2)  # 2% de multa
                    juros = round(base_valor * 0.02 * meses, 2)  # 2% a.m.
            except Exception:
                pass

        def perguntar_valor(titulo, valor_padrao="0,00"):
            dlg = wx.TextEntryDialog(self, f"Informe {titulo} (use vírgula para centavos):", "Custas", valor_padrao)
            res = dlg.ShowModal()
            v = dlg.GetValue() if res == wx.ID_OK else valor_padrao
            dlg.Destroy()
            v = parse_currency(v)
            return max(0.0, v)

        desconto = perguntar_valor("Desconto/Abatimento")
        outras_deducoes = perguntar_valor("Outras Deduções")
        outros_acrescimos = perguntar_valor("Outros Acréscimos")
        valor_cobrado = round(base_valor - desconto - outras_deducoes + outros_acrescimos + multa + juros, 2)

        # Payload PIX (chave = CPF/CNPJ)
        def _crc16(payload: str) -> str:
            polinomio = 0x1021
            resultado = 0xFFFF
            for ch in payload.encode('utf-8'):
                resultado ^= (ch << 8)
                for _ in range(8):
                    if (resultado & 0x8000):
                        resultado = ((resultado << 1) ^ polinomio) & 0xFFFF
                    else:
                        resultado = (resultado << 1) & 0xFFFF
            return f"{resultado:04X}"

        def _tlv(tag: str, valor: str) -> str:
            tam = f"{len(valor):02d}"
            return f"{tag}{tam}{valor}"

        def gerar_payload_pix(chave: str, valor: float, nome: str, cidade: str, referencia: str) -> str:
            chave = ''.join(filter(str.isalnum, chave))
            gui = "br.gov.bcb.pix"
            m_account = _tlv("00", gui) + _tlv("01", chave)
            payload = (
                _tlv("00", "01") +
                _tlv("26", m_account) +
                _tlv("52", "0000") +
                _tlv("53", "986") +
                _tlv("54", f"{valor:.2f}") +
                _tlv("58", "BR") +
                _tlv("59", nome[:25]) +
                _tlv("60", cidade[:15]) +
                _tlv("62", _tlv("05", referencia))
            )
            sem_crc = payload + "6304"
            crc = _crc16(sem_crc)
            return sem_crc + crc

        pix_payload = gerar_payload_pix(cpf_ou_cnpj, valor_cobrado, nome_benef, cidade_benef, nosso_numero)

        c = canvas.Canvas(path, pagesize=A4)

        # Desenha fundo como gabarito integral
        try:
            c.drawImage(FUNDO_CUSTAS_IMG, 0, 0, width=A4[0], height=A4[1], preserveAspectRatio=False, mask='auto')
        except Exception:
            pass

        # Helper para garantir que o texto não ultrapasse o limite do campo
        def place_text(x_mm, y_mm, text, font="Times-Roman", size=10, max_width_mm=None, align="left"):
            if text is None:
                text = ""
            c.setFont(font, size)
            max_w = max_width_mm * mm if max_width_mm else None
            # Ajuste de tamanho para caber
            if max_w:
                w = c.stringWidth(str(text), font, size)
                if w > max_w and w > 0:
                    size = max(7, size * (max_w / w))
                    c.setFont(font, size)
                    w = c.stringWidth(str(text), font, size)
                # Alinhamento à direita quando pedido
                if align == "right":
                    x = x_mm * mm - w
                else:
                    x = x_mm * mm
            else:
                w = c.stringWidth(str(text), font, size)
                x = x_mm * mm if align != "right" else (x_mm * mm - w)
            c.drawString(x, y_mm * mm, str(text))

        # Posições calibradas (em mm) – preenche SOMENTE os campos do gabarito
        left = 20.0
        right = (A4[0] / mm) - 20.0

        # Campo "Valor a Pagar" e "Vencimento" na faixa superior
        place_text(left + 39.0, (A4[1] / mm) - 72.5, fmt(valor_cobrado), font="Times-Bold", size=12, max_width_mm=70.0)
        place_text(left + 35.0, (A4[1] / mm) - 80.0, venc_str or "-", font="Times-Bold", size=12, max_width_mm=35.0)

        # QR Code no quadro à direita
        try:
            qr_widget = qr.QrCodeWidget(pix_payload)
            bounds = qr_widget.getBounds()
            w = bounds[2] - bounds[0]
            h = bounds[3] - bounds[1]
            size_mm = 55.0
            size_pt = size_mm * mm
            d = Drawing(size_pt, size_pt, transform=[size_pt / w, 0, 0, size_pt / h, 0, 0])
            d.add(qr_widget)
            renderPDF.draw(d, c, (right - size_mm + 3.5) * mm, ((A4[1] / mm) - 78.0) * mm)
        except Exception:
            pass

        # Bloco beneficiário (nome e endereço) + CNPJ/CPF + Vencimento – sem rótulos, apenas valores
        place_text(left + 10.5, (A4[1] / mm) - 110.0, endereco_benef, font="Times-Roman", size=7, max_width_mm=88.0)
        place_text(left + 148.0, (A4[1] / mm) - 97.5, venc_str or "-", font="Times-Roman", size=10, max_width_mm=35.0)

        # Pagador
        place_text(left + 10.5, (A4[1] / mm) - 124.0, custa.get("pagador", "-"), font="Times-Roman", size=10, max_width_mm=85.0)

        # Nosso Número (direita, dentro da caixa) e Valor do Documento
        place_text(right - 8.0, (A4[1] / mm) - 123.0, nosso_numero, font="Times-Roman", size=10, max_width_mm=35.0, align="right")
        place_text(right - 13.0, (A4[1] / mm) - 133.0, fmt(base_valor), font="Times-Roman", size=10, max_width_mm=35.0, align="right")

        # Rodapé – data do documento, processo, protocolo (apenas valores)
        place_text(left + 148.0, 110.0, venc_str or "-", font="Times-Roman", size=10, max_width_mm=35.0)
        place_text(left + 10.5, 74.0, datetime.now().strftime('%d/%m/%Y'), font="Times-Roman", size=10, max_width_mm=30.0)
        place_text(left + 31.5, 74.0, p['numero'], font="Times-Roman", size=8.5, max_width_mm=40.0)
        place_text(left + 111.0, 74.0, datetime.now().strftime('%d/%m/%Y'), font="Times-Roman", size=10, max_width_mm=30.0)
        place_text(right - 8.0, 74.0, nosso_numero, font="Times-Roman", size=10, max_width_mm=25.0, align="right")

        # Bloco de totais (apenas valores nas linhas já existentes no gabarito)
        place_text(right - 6.0, 66.0, fmt(base_valor), font="Times-Roman", size=10, max_width_mm=25.0, align="right")
        place_text(right - 6.0, 57.5, fmt(desconto), font="Times-Roman", size=10, max_width_mm=25.0, align="right")
        place_text(right - 6.0, 49.0, fmt(outras_deducoes), font="Times-Roman", size=10, max_width_mm=25.0, align="right")
        place_text(right - 6.0, 41.5, fmt(multa + juros), font="Times-Roman", size=10, max_width_mm=25.0, align="right")
        place_text(right - 6.0, 32.0, fmt(outros_acrescimos), font="Times-Roman", size=10, max_width_mm=25.0, align="right")
        place_text(left + 10.5, 27.0, custa.get("pagador", "-"), font="Times-Roman", size=10, max_width_mm=85.0)
        place_text(right - 6.0, 23.5, fmt(valor_cobrado), font="Times-Bold", size=10, max_width_mm=30.0, align="right")

        c.showPage()
        c.save()
        wx.MessageBox(f"PDF gerado: {path}", "Sucesso", wx.OK | wx.ICON_INFORMATION)

    def _gerar_pdf_audiencia(self, event):
        p = self.processo_data
        if not p or not p.get("numero"):
            wx.MessageBox("Cadastre e salve o processo antes de gerar o PDF dos termos da audiência.", "Aviso", wx.OK | wx.ICON_WARNING)
            return
        pasta = criar_pasta_processo(p["numero"])
        path = os.path.join(pasta, f"Audiencia_{p['numero']}.pdf")

        c = canvas.Canvas(path, pagesize=A4)
        draw_background_juridico(c, p.get("numero"))
        c.setFont("Times-Roman", 12)
        y = A4[1] - 55*mm
        assunto = self.choice_assunto_aud.GetStringSelection()
        c.drawString(20*mm, y, f"Audiência: {assunto}"); y -= 8*mm
        c.drawString(20*mm, y, f"Data/Hora (Cadastro): {self.txt_datahora_aud.GetValue()}"); y -= 7*mm
        realiz = self.txt_realizacao_aud.GetValue().strip() or "-"
        c.drawString(20*mm, y, f"Data/Hora (Realização): {realiz}"); y -= 10*mm
        texto = self.txt_termos_aud.GetValue()
        for line in texto.splitlines():
            c.drawString(20*mm, y, line); y -= 6*mm
            if y < 20*mm:
                # Nova página: reaplica apenas o fundo e reinicia o Y no baseline padrão
                c.showPage()
                draw_background_juridico(c, p.get("numero"))
                c.setFont("Times-Roman", 12)
                y = A4[1] - 55*mm
        c.showPage()
        c.save()
        wx.MessageBox(f"PDF gerado: {path}", "Sucesso", wx.OK | wx.ICON_INFORMATION)

    def _salvar_apenas(self, event):
        if self._bloquear_se_somente_leitura():
            return
        """Salva apenas as alterações do processo atualmente carregado,
        sem gerar novo número de processo e sem tramitar."""
        try:
            p = self.processo_data
            if not p or not p.get("numero"):
                wx.MessageBox("Abra um processo na aba Pesquisa antes de salvar.", "Aviso", wx.OK | wx.ICON_WARNING)
                return

            numero = p["numero"]
            # Coleta campos atuais da UI
            atualizado = dict(p)
            atualizado.update({
                "setor_julgador": self.choice_setor.GetStringSelection(),
                "julgador": self.txt_julgador.GetValue().strip(),
                "classe": self.choice_classe.GetStringSelection(),
                "prioridade": self.chk_prioridade.GetValue(),
                "assunto": self.txt_assunto.GetValue().strip(),
                "data_inicio": self.txt_data_inicio.GetValue().strip(),
                "data_transito_julgado": (self._get_date_from_ctrl(self.date_transito) if self.choice_transito.GetStringSelection() == "Sim" else None),
                "valor_causa": self._parse_currency_to_float(self.txt_valor_causa.GetValue()),
                "autores": [self.lst_autores.GetString(i) for i in range(self.lst_autores.GetCount())],
                "procuradores_autores": [self.lst_proc_autores.GetString(i) for i in range(self.lst_proc_autores.GetCount())],
                "reus": [self.lst_reus.GetString(i) for i in range(self.lst_reus.GetCount())],
                "procuradores_reus": [self.lst_proc_reus.GetString(i) for i in range(self.lst_proc_reus.GetCount())],
                "apenso": self.txt_apenso.GetValue().strip() or None,
                "documento_prevento": self.txt_prevento.GetValue().strip() or None,
                "custas": self.custas.copy(),
                "documentos": self.documentos.copy(),
                "audiencias": self.audiencias.copy(),
            })

            # Atualiza no armazenamento
            processos = load_json(PROCESSOS_JSON)
            for i, proc in enumerate(processos):
                if proc.get("numero") == numero:
                    processos[i] = atualizado
                    break
            else:
                wx.MessageBox("Processo não encontrado no armazenamento.", "Erro", wx.OK | wx.ICON_ERROR)
                return

            save_json(PROCESSOS_JSON, processos)
            self.processo_data = atualizado
            wx.MessageBox(f"Processo {numero} salvo com sucesso.", "Sucesso", wx.OK | wx.ICON_INFORMATION)
            self._carregar_lista_processos()
        except Exception as e:
            wx.MessageBox(f"Erro ao salvar: {e}", "Erro", wx.OK | wx.ICON_ERROR)

    def _editar_pagamento_custa(self, event):
        idx = self.lst_custas.GetSelection()
        if idx == wx.NOT_FOUND:
            wx.MessageBox("Selecione uma custa na lista para editar o pagamento.", "Aviso", wx.OK | wx.ICON_INFORMATION)
            return

        custa = self.custas[idx]
        dlg = wx.Dialog(self, title="Editar Pagamento da Custa")
        s = wx.BoxSizer(wx.VERTICAL)
        chk = wx.CheckBox(dlg, label="Pago")
        chk.SetValue(bool(custa.get("pago")))
        s.Add(chk, 0, wx.ALL, 8)

        date_ctrl = (wx.adv.DatePickerCtrl(dlg) if hasattr(wx, "adv") else wx.TextCtrl(dlg, value=""))
        # Se já pago, tenta carregar data existente
        if chk.GetValue() and isinstance(date_ctrl, wx.TextCtrl) and custa.get("data_pagamento"):
            date_ctrl.SetValue(custa["data_pagamento"])
        s.Add(wx.StaticText(dlg, label="Data de Pagamento:"), 0, wx.ALL, 5)
        s.Add(date_ctrl, 0, wx.ALL, 8)

        btns = dlg.CreateButtonSizer(wx.OK | wx.CANCEL)
        s.Add(btns, 0, wx.ALL | wx.ALIGN_RIGHT, 8)
        dlg.SetSizer(s)

        if dlg.ShowModal() == wx.ID_OK:
            pago = chk.GetValue()
            custa["pago"] = pago
            custa["data_pagamento"] = (self._get_date_from_ctrl(date_ctrl) if pago else None)
            # Atualiza texto da lista
            self.lst_custas.SetString(
                idx,
                f"{custa.get('tipo','N/D')} - {custa.get('pagador','N/D')} - R$ {float(custa.get('valor',0) or 0):,.2f} - Ven: {custa.get('vencimento') or ''} - Pago: {'Sim' if custa.get('pago') else 'Não'}"
            )
        dlg.Destroy()

    def _tramitar_superior(self, event):
        if self._bloquear_se_somente_leitura():
            return
        p = self.processo_data
        if not p or not p.get("numero"):
            wx.MessageBox("Cadastre e salve o processo antes de tramitar para a instância superior.", "Aviso", wx.OK | wx.ICON_WARNING)
            return
        # Se já é Zerotes, não pode ir acima
        if p.get("setor_julgador") == "Zerotes":
            wx.MessageBox("Processos iniciados em Zerotes não possuem instância superior.", "Info", wx.OK | wx.ICON_INFORMATION)
            return

        # Origem baseada na última tramitação: se último destino for 'Arquivo',
        # a nova tramitação deve sair de 'Arquivo'. Apenas Edax pode tramitar dali.
        trams = p.get("tramitacoes") or []
        last_dest = trams[-1]["destino"] if trams else None
        if last_dest == "Arquivo" and self.usuario_setor != "Edax":
            wx.MessageBox("Somente o setor Edax pode tramitar processos arquivados.", "Aviso", wx.OK | wx.ICON_INFORMATION)
            return
        origem = last_dest or self.usuario_setor

        # CONFIRMAÇÃO: tramitar para instância superior (Zerotes) sem criar novo processo
        dlg = wx.MessageDialog(self,
                           "Tem certeza que deseja tramitar para Instância Superior (Zerotes)?",
                           "Confirmação",
                           wx.YES_NO | wx.NO_DEFAULT | wx.ICON_WARNING)
        res = dlg.ShowModal()
        dlg.Destroy()
        if res != wx.ID_YES:
            return

        try:
            tram = {
                "origem": origem,
                "destino": "Zerotes",
                "informacao": "Tramitação para o segundo grau de julgamento",
                "data_envio": datetime.now().strftime("%d/%m/%Y %H:%M"),
                "data_recebimento": None,
                "quem_tramitou": self.usuario_nome,
                "quem_recebeu": None
            }

            p["tramitacoes"] = (p.get("tramitacoes") or []) + [tram]
            self.processo_data = p
            self.tramitacoes = p["tramitacoes"].copy()

            self._persist_tramitacoes()
            self._populate_form_from_processo(p)

            wx.MessageBox("Processo tramitado para Zerotes.", "Sucesso", wx.OK | wx.ICON_INFORMATION)
        except Exception as e:
            wx.MessageBox(f"Erro ao tramitar para instância superior: {e}", "Erro", wx.OK | wx.ICON_ERROR)

    def _abrir_processo_selecionado(self, event):
        idx = self.lst_pesquisa.GetFirstSelected()
        if idx == -1:
            wx.MessageBox("Selecione um processo na lista.", "Aviso", wx.OK | wx.ICON_INFORMATION)
            return
        numero = self.lst_pesquisa.GetItemText(idx, 0)
        processos = load_json(PROCESSOS_JSON)
        proc = next((dp for dp in processos if dp.get("numero") == numero), None)
        if not proc:
            wx.MessageBox("Processo não encontrado no armazenamento.", "Erro", wx.OK | wx.ICON_ERROR)
            return

        self.processo_data = proc
        # Define modo leitura com base no último destino e setor do usuário
        trams = proc.get("tramitacoes", [])
        last_dest = trams[-1]["destino"] if trams else ""
        editavel = (last_dest == self.usuario_setor) or (last_dest == "Arquivo" and self.usuario_setor == "Edax")
        self.modo_somente_leitura = not editavel

        # Troca para aba Cadastro e popula campos
        notebook: wx.Notebook = self.GetChildren()[0]
        notebook.SetSelection(1)  # índice 1 = Cadastro
        self._populate_form_from_processo(proc)
        self._aplicar_modo_somente_leitura()

    def _populate_form_from_processo(self, p: Dict[str, Any]):
        # Preenche campos básicos
        try:
            if hasattr(self, "txt_numero"):
                self.txt_numero.SetValue(str(p.get("numero") or ""))
            # Setor e julgador
            setor = p.get("setor_julgador", "")
            if setor in SETORES_CODIGO.keys():
                self.choice_setor.SetSelection(list(SETORES_CODIGO.keys()).index(setor))
            self.txt_julgador.SetValue(p.get("julgador") or "")

            # Classe, prioridade, assunto
            classe = p.get("classe") or ""
            if classe in ["Procedimento Comum", "Procedimento Extraordinário"]:
                self.choice_classe.SetSelection(["Procedimento Comum", "Procedimento Extraordinário"].index(classe))
            self.chk_prioridade.SetValue(bool(p.get("prioridade")))
            self.txt_assunto.SetValue(p.get("assunto") or "")

            # Datas e valor da causa
            self.txt_data_inicio.SetValue(p.get("data_inicio") or datetime.now().strftime("%d/%m/%Y"))
            if p.get("data_transito_julgado"):
                self.choice_transito.SetSelection(1)  # Sim
                try:
                    self.date_transito.Enable(True)
                except Exception:
                    pass
            else:
                self.choice_transito.SetSelection(0)  # Não
                try:
                    self.date_transito.Enable(False)
                except Exception:
                    pass
            self.txt_valor_causa.SetValue(self._format_currency_display(f"{p.get('valor_causa', 0):.2f}"))

            # Autores e Réus
            self.lst_autores.Clear()
            for a in p.get("autores", []):
                self.lst_autores.Append(a)
            self.lst_proc_autores.Clear()
            for a in p.get("procuradores_autores", []):
                self.lst_proc_autores.Append(a)
            self.lst_reus.Clear()
            for r in p.get("reus", []):
                self.lst_reus.Append(r)
            self.lst_proc_reus.Clear()
            for r in p.get("procuradores_reus", []):
                self.lst_proc_reus.Append(r)

            # Custas e Documentos
            self.custas = p.get("custas", []).copy()
            self.lst_custas.Clear()
            for custa in self.custas:
                tipo = custa.get("tipo", "N/D")
                pagador = custa.get("pagador", "N/D")
                valor = float(custa.get("valor", 0) or 0)
                venc = custa.get("vencimento") or ""
                pago = "Sim" if custa.get("pago") else "Não"
                self.lst_custas.Append(f"{tipo} - {pagador} - R$ {valor:,.2f} - Ven: {venc} - Pago: {pago}")

            self.documentos = p.get("documentos", []).copy()
            self.lst_documentos.Clear()
            for doc in self.documentos:
                self.lst_documentos.Append(f"{doc.get('numero','')} - {doc.get('assunto','')} - {doc.get('protocolo_por','')} - {doc.get('data_protocolo','')}")

            # Carregar audiências
            self.audiencias = p.get("audiencias", []).copy()
            try:
                self._popular_lista_audiencias()
            except Exception:
                pass

            # Carregar tramitações completas
            self.lst_tramitacoes.Clear()
            for t in p.get("tramitacoes", []):
                envio = t.get("data_envio") or ""
                origem = t.get("origem") or ""
                destino = t.get("destino") or ""
                receb = t.get("data_recebimento") or ""
                quem_tram = t.get("quem_tramitou") or "-"
                quem_rec = t.get("quem_recebeu") or "-"
                info = t.get("informacao") or ""
                self.lst_tramitacoes.Append(f"Envio por: {quem_tram} | {envio} | {origem} -> {destino} | Receb por: {quem_rec} | {receb} | {info}")
        except Exception as e:
            wx.MessageBox(f"Erro ao carregar dados do processo: {e}", "Erro", wx.OK | wx.ICON_ERROR)
        # Aplica modo leitura após preencher os campos
        try:
            self._aplicar_modo_somente_leitura()
        except Exception:
            pass

    def _abrir_pasta_processo(self, event):
        if self._bloquear_se_somente_leitura():
            return
        p = self.processo_data
        if not p or not p.get("numero"):
            wx.MessageBox("Cadastre e salve o processo antes de abrir a pasta.", "Aviso", wx.OK | wx.ICON_WARNING)
            return
        pasta = criar_pasta_processo(p["numero"])
        try:
            abrir_pasta(pasta)
        except Exception as e:
            wx.MessageBox(f"Erro ao abrir a pasta: {e}", "Erro", wx.OK | wx.ICON_ERROR)

    # Documentos (4.2)
    def adicionar_documento(self, protocolo_por: str, assunto: str, data_protocolo: str) -> Dict[str, Any]:
        ano = datetime.now().year
        numero_doc = gerar_numero_documento(ano)
        doc = {
            "numero": numero_doc,
            "protocolo_por": protocolo_por,
            "assunto": assunto,
            "data_protocolo": data_protocolo
        }
        self.documentos.append(doc)
        # Persiste separadamente também
        docs = load_json(DOCUMENTOS_JSON)
        docs.append(doc)
        save_json(DOCUMENTOS_JSON, docs)
        return doc

    def _cadastrar_documento_btn(self, event):
        try:
            protocolo_por = self.choice_doc_protocolo.GetStringSelection()
            assunto = self.choice_doc_assunto.GetStringSelection()
            data_protocolo = self.txt_doc_data.GetValue().strip()
            if not protocolo_por or not assunto:
                wx.MessageBox("Informe 'Protocolo por' e 'Assunto' do documento.", "Aviso", wx.OK | wx.ICON_WARNING)
                return
            doc = self.adicionar_documento(protocolo_por, assunto, data_protocolo)
            self.lst_documentos.Append(f"{doc['numero']} - {assunto} - {protocolo_por} - {data_protocolo}")
        except Exception as e:
            wx.MessageBox(f"Erro ao cadastrar documento: {e}", "Erro", wx.OK | wx.ICON_ERROR)

    def _abrir_documento_pdf(self, event):
        # Abre o arquivo PDF do documento selecionado: <numero_do_documento>.pdf na pasta do processo
        try:
            idx = self.lst_documentos.GetSelection()
            if idx == wx.NOT_FOUND:
                wx.MessageBox("Selecione um documento na lista.", "Aviso", wx.OK | wx.ICON_INFORMATION)
                return
            if idx >= len(self.documentos):
                wx.MessageBox("Documento inválido.", "Erro", wx.OK | wx.ICON_ERROR)
                return

            doc = self.documentos[idx]
            doc_num = doc.get("numero")
            if not doc_num:
                wx.MessageBox("Número do documento não encontrado.", "Erro", wx.OK | wx.ICON_ERROR)
                return

            proc_num = (self.processo_data or {}).get("numero")
            if not proc_num:
                wx.MessageBox("Salve o processo antes de abrir o documento.", "Aviso", wx.OK | wx.ICON_WARNING)
                return

            pasta = criar_pasta_processo(proc_num)
            path_pdf = os.path.join(pasta, f"{doc_num}.pdf")
            if not os.path.exists(path_pdf):
                wx.MessageBox(f"Arquivo não encontrado: {path_pdf}", "Aviso", wx.OK | wx.ICON_WARNING)
                return

            os.startfile(path_pdf)
        except Exception as e:
            wx.MessageBox(f"Erro ao abrir o documento: {e}", "Erro", wx.OK | wx.ICON_ERROR)

    def _tramitar_para_setor(self, event):
        if self._bloquear_se_somente_leitura():
            return
        p = self.processo_data
        if not p or not p.get("numero"):
            wx.MessageBox("Cadastre e salve o processo antes de tramitar.", "Aviso", wx.OK | wx.ICON_WARNING)
            return

        destino = self.choice_tram_destino.GetStringSelection() if hasattr(self, "choice_tram_destino") else ""
        if not destino:
            wx.MessageBox("Selecione o setor de destino.", "Aviso", wx.OK | wx.ICON_INFORMATION)
            return

        # Origem baseada na última tramitação: se último destino for 'Arquivo',
        # a nova tramitação deve sair de 'Arquivo'. Apenas Edax pode tramitar dali.
        trams = p.get("tramitacoes") or []
        last_dest = trams[-1]["destino"] if trams else None
        if last_dest == "Arquivo" and self.usuario_setor != "Edax":
            wx.MessageBox("Somente o setor Edax pode tramitar processos arquivados.", "Aviso", wx.OK | wx.ICON_INFORMATION)
            return
        origem = last_dest or self.usuario_setor

        info = self.txt_tram_info.GetValue().strip() if hasattr(self, "txt_tram_info") else ""
        data_envio = (self.txt_tram_datahora.GetValue().strip() if hasattr(self, "txt_tram_datahora") else "") or datetime.now().strftime("%d/%m/%Y %H:%M")

        tram = {
            "origem": origem,
            "destino": destino,  # pode ser 'Arquivo'
            "informacao": (info or "Tramitação registrada manualmente."),
            "data_envio": data_envio,
            "data_recebimento": None,
            "quem_tramitou": self.usuario_nome,
            "quem_recebeu": None
        }

        # Atualiza estado e persiste
        p["tramitacoes"] = (p.get("tramitacoes") or []) + [tram]
        self.processo_data = p
        self.tramitacoes = p["tramitacoes"].copy()
        self._persist_tramitacoes()
        self._populate_form_from_processo(p)

        wx.MessageBox(f"Processo tramitado para {destino}.", "Sucesso", wx.OK | wx.ICON_INFORMATION)

    def _marcar_recebimento_manual(self, event):
        if self._bloquear_se_somente_leitura():
            return
        p = self.processo_data
        if not p or not p.get("numero"):
            wx.MessageBox("Abra um processo e salve antes de marcar recebimento.", "Aviso", wx.OK | wx.ICON_WARNING)
            return

        trams = p.get("tramitacoes") or []
        if not trams:
            wx.MessageBox("Não há tramitações registradas para marcar recebimento.", "Aviso", wx.OK | wx.ICON_INFORMATION)
            return

        last = trams[-1]
        dest = last.get("destino")
        # Permitir recebimento quando (destino == setor do usuário) OU (destino == 'Arquivo' e usuário em Edax)
        allowed = (dest == self.usuario_setor) or (dest == "Arquivo" and self.usuario_setor == "Edax")
        if not allowed:
            wx.MessageBox("Somente o setor de destino atual pode marcar o recebimento.", "Aviso", wx.OK | wx.ICON_INFORMATION)
            return

        last["data_recebimento"] = datetime.now().strftime("%d/%m/%Y %H:%M")
        last["quem_recebeu"] = self.usuario_nome  # grava quem recebeu
        self._persist_tramitacoes()
        self._populate_form_from_processo(p)
        wx.MessageBox("Recebimento marcado com sucesso.", "Sucesso", wx.OK | wx.ICON_INFORMATION)

    def _persist_tramitacoes(self):
        try:
            processos = load_json(PROCESSOS_JSON)
            numero = self.processo_data.get("numero")
            for i, dp in enumerate(processos):
                if dp.get("numero") == numero:
                    processos[i]["tramitacoes"] = self.processo_data.get("tramitacoes", []).copy()
                    save_json(PROCESSOS_JSON, processos)
                    break
        except Exception as e:
            wx.MessageBox(f"Erro ao persistir tramitações: {e}", "Erro", wx.OK | wx.ICON_ERROR)

    # Top-level: constantes e utilitários
    ASSETS_IMAGES_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "assets", "images")
    CABECALHO_IMG = os.path.join(ASSETS_IMAGES_DIR, "CabecalhoJuricico.png")
    JURICICO_IMG = os.path.join(ASSETS_IMAGES_DIR, "Juricico.png")

    def draw_header_cabecalho(c: canvas.Canvas):
        # Cabeçalho com imagem CabecalhoJuricico.png no topo
        try:
            if os.path.exists(CABECALHO_IMG):
                # Largura do A4 em pontos
                page_w, page_h = A4
                img_w = page_w - 30*mm  # margem de 15mm
                c.drawImage(CABECALHO_IMG, 15*mm, page_h - 35*mm, width=img_w, height=25*mm, preserveAspectRatio=True, mask='auto')
            else:
                # Fallback textual se imagem não existir
                c.setFont("Times-Roman", 12)
                c.drawString(20*mm, A4[1] - 25*mm, "Grupo Huargos - Divisão Jurídico-administrativa - Tribunal Extrajudicial")
            c.line(15*mm, A4[1] - 38*mm, A4[0] - 15*mm, A4[1] - 38*mm)
        except Exception:
            pass

    def draw_right_logo(c: canvas.Canvas):
        # Logo no canto superior direito para o Espelho (Juricico.png)
        try:
            if os.path.exists(JURICICO_IMG):
                page_w, page_h = A4
                c.drawImage(JURICICO_IMG, page_w - 50*mm, page_h - 40*mm, width=35*mm, height=30*mm, preserveAspectRatio=True, mask='auto')
        except Exception:
            pass