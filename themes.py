from PyQt6.QtGui import QFont, QSyntaxHighlighter, QTextCursor, QTextCharFormat, QColor, QTextCharFormat


LIGHT_THEME = {
    "background": "#FFFFFF",
    "foreground": "#000000",
    "line_highlight": "#F0F0F0",
    "line_number_bg": "#E0E0E0",
    "line_number_text": "#131FA5",
}

DARK_THEME = {
    "background": "#1E1E1E",
    "foreground": "#D4D4D4",
    "line_highlight": "#2D2D2D",
    "line_number_bg": "#2D2D2D",
    "line_number_text": "#D4D4D4",
}

# highlighter themes

LIGHT_HIGHLIGHTER_THEME = {
    'heading': QColor('#ff6347'),  # Tomato
                'bold': QColor('#1e90ff'),    # DodgerBlue
                'italic': QColor('#32cd32'),  # LimeGreen
                'strike': QColor('#8b0000'),  # DarkRed
                'code': QColor('#ffa500'),    # Orange
                'link_text': QColor('#0000ff'),  # Blue
                'link_url': QColor('#0000cd'),   # MediumBlue
                'frontmatter': QColor("#AF0BAF"),  # Purple
                'frontmatter_bg': QColor("#F5E2F5")  # Light Purple Background
}

DARK_HIGHLIGHTER_THEME = {
    'heading': QColor('#ff6347'),  # Tomato
                'bold': QColor('#1e90ff'),    # DodgerBlue
                'italic': QColor('#32cd32'),  # LimeGreen
                'strike': QColor('#8b0000'),  # DarkRed
                'code': QColor('#ffa500'),    # Orange
                'link_text': QColor('#0000ff'),  # Blue
                'link_url': QColor('#0000cd'),   # MediumBlue
                'frontmatter': QColor("#AF0BAF"),  # Purple
                'frontmatter_bg': QColor("#D8C3D8")  # Light Purple Background
}