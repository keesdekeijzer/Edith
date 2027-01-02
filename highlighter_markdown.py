from PyQt6.QtCore import QRegularExpression, QRegularExpression, QSettings, Qt
from PyQt6.QtGui import QFont, QSyntaxHighlighter, QTextCursor, QTextCharFormat, QColor, QTextCharFormat
import themes

class MarkdownHighlighter(QSyntaxHighlighter):
    def __init__(self, document, theme=None):
        super().__init__(document)

        self.settings = QSettings("Edith", "Edith Markdown Editor")
        darkmode = self.settings.value("darkmode", "light", type=str)
        #print("darkmode:", darkmode)

        if darkmode == "dark":
            self.theme = theme or themes.DARK_HIGHLIGHTER_THEME
        else:
            self.theme = theme or themes.LIGHT_HIGHLIGHTER_THEME


        self.rules = []

        # Headings
        heading_format = self._fmt_bg(self.theme['heading'], bg=self.theme['heading_bg'], bold=True)
        self.rules.append((QRegularExpression(r'^(#{1,6} .+)$'), heading_format))

        # Bold
        bold_format = self._fmt(self.theme['bold'], bold=True)
        self.rules.append((QRegularExpression(r'(\*\*(.*?)\*\*)'), bold_format))
        self.rules.append((QRegularExpression(r'__(.*?)__'), bold_format))

        # Italic
        italic_format = self._fmt(self.theme['italic'], italic=True)
        self.rules.append((QRegularExpression(r'(\*(.*?)\*)'), italic_format))
        self.rules.append((QRegularExpression(r'_(.*?)_'), italic_format))

        # Strikethrough
        strike_format = self._fmt(self.theme['strike'], strike=True)
        self.rules.append((QRegularExpression(r'(~~(.*?)~~)'), strike_format))

        # Inline code
        code_format = self._fmt(self.theme['code'], italic=True)
        self.rules.append((QRegularExpression(r'(`(.*?)`)'), code_format))

        # Links        
        link_text_format = self._fmt(self.theme['link_text'], underline=True)
        link_url_format = self._fmt(self.theme['link_url'], underline=True)
        self.rules.append((QRegularExpression(r'(\[(.*?)\]\((.*?)\))'), link_url_format))
        self.rules.append((QRegularExpression(r'(\[(.*?)\])'), link_text_format))

        # Frontmatter
        frontmatter_format = self._fmt_bg(self.theme['frontmatter'], bg=self.theme['frontmatter_bg'], italic=True)
        self.in_frontmatter = False

        # Lists
        list_format = self._fmt(self.theme['heading'], italic=True)
        self.rules.append((QRegularExpression(r'^(\s*[-*+] .+)$'), list_format))
        self.rules.append((QRegularExpression(r'^(\s*\d+\. .+)$'), list_format))

    def _fmt(self, color, bold=False, italic=False, underline=False, strike=False):
        fmt = QTextCharFormat()
        fmt.setForeground(QColor(color))
        if bold:
            fmt.setFontWeight(QFont.Weight.Bold)
        #fmt.setFontWeight(QTextCharFormat.fontWeight.Bold if bold else QTextCharFormat.fontWeight.Normal)
        fmt.setFontItalic(italic)
        fmt.setUnderlineStyle(QTextCharFormat.UnderlineStyle.SingleUnderline if underline else QTextCharFormat.UnderlineStyle.NoUnderline)
        fmt.setFontStrikeOut(strike)
        return fmt

    def _fmt_bg(self, color, bg="#FFFFFF", bold=False, italic=False, underline=False, strike=False):
        fmt = QTextCharFormat()
        fmt.setForeground(QColor(color))
        if bg:
            fmt.setBackground(QColor(bg))
        if bold:
            fmt.setFontWeight(QFont.Weight.Bold)
        fmt.setFontItalic(italic)
        fmt.setUnderlineStyle(QTextCharFormat.UnderlineStyle.SingleUnderline if underline else QTextCharFormat.UnderlineStyle.NoUnderline)
        fmt.setFontStrikeOut(strike)
        return fmt
    
    def highlightBlock(self, text):
        current_block = self.currentBlock()

        # Frontmatter handling
        if text.strip() == '---':
            self.in_frontmatter = not self.in_frontmatter
        if self.in_frontmatter and current_block.blockNumber() < 10:
            self.setFormat(0, len(text), self._fmt_bg(self.theme['frontmatter'], bg=self.theme['frontmatter_bg'], italic=True))
            return

        # Normale regels
        for pattern, fmt in self.rules:
            it = pattern.globalMatch(text)
            while it.hasNext():
                match = it.next()
                start, length = match.capturedStart(1), match.capturedLength(1)
                self.setFormat(start, length, fmt)


