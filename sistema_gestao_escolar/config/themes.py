import wx

# Temas do Sistema

DARK_THEME = {
    'background': '#2C3E50',
    'surface': '#34495E',
    'primary': '#3498DB',
    'secondary': '#E74C3C',
    'text': '#ECF0F1',
    'text_secondary': '#BDC3C7',
    'border': '#7F8C8D',
    'success': '#27AE60',
    'warning': '#F39C12',
    'error': '#E74C3C'
}

LIGHT_THEME = {
    'background': '#FFFFFF',
    'surface': '#F8F9FA',
    'primary': '#007BFF',
    'secondary': '#6C757D',
    'text': '#212529',
    'text_secondary': '#6C757D',
    'border': '#DEE2E6',
    'success': '#28A745',
    'warning': '#FFC107',
    'error': '#DC3545'
}

def apply_dark_theme(window):
    """Aplica tema escuro a uma janela"""
    try:
        # Cor de fundo principal
        window.SetBackgroundColour(wx.Colour(44, 62, 80))  # #2C3E50
        
        # Aplicar recursivamente aos filhos
        def apply_to_children(parent):
            for child in parent.GetChildren():
                if isinstance(child, wx.Panel):
                    child.SetBackgroundColour(wx.Colour(52, 73, 94))  # #34495E
                elif isinstance(child, wx.TextCtrl):
                    if not child.IsEditable():
                        child.SetBackgroundColour(wx.Colour(127, 140, 141))  # #7F8C8D
                    else:
                        child.SetBackgroundColour(wx.Colour(236, 240, 241))  # #ECF0F1
                        child.SetForegroundColour(wx.Colour(44, 62, 80))  # #2C3E50
                elif isinstance(child, wx.StaticText):
                    child.SetForegroundColour(wx.Colour(236, 240, 241))  # #ECF0F1
                elif isinstance(child, wx.Button):
                    child.SetBackgroundColour(wx.Colour(52, 152, 219))  # #3498DB
                    child.SetForegroundColour(wx.Colour(255, 255, 255))
                
                # Aplicar recursivamente
                if hasattr(child, 'GetChildren'):
                    apply_to_children(child)
        
        apply_to_children(window)
        window.Refresh()
        
    except Exception as e:
        print(f"Erro ao aplicar tema escuro: {e}")