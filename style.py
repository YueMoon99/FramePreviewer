"""FramePreviewer studio palette, vector glyphs and shared controls."""
from qt import C, G, W, Qt, Svg

MINT = '#65e0bb'
INK = '#101918'
TEXT = '#d8dee5'
MUTED = '#98a2b0'

STYLE = '''
QLabel, QAbstractButton, QComboBox, QAbstractSpinBox, QLineEdit, QMenu, QToolTip {
    font-family: 'Segoe UI', 'Microsoft YaHei UI', 'PingFang SC', sans-serif;
    font-size: 13px; color: #e3e8ee;
}
QDialog, QMessageBox, QMenu, QFrame#bar, QFrame#dock, QFrame#keys { background: #1c2026; }
QFrame#bar { background:#202024; border-bottom:1px solid #2e2e34; }
QFrame#dock, QFrame#keys { border-top: 1px solid #30353d; }
QFrame#rule { background: #373c45; }
QLabel#brand { color:#ececee; font-size: 13px; font-weight: 500; }
QLabel#title { font-size: 21px; font-weight: 600; color: #f0f4f7; }
QLabel#muted { color: #9ca7b5; font-size: 12px; }
QLabel#ram { color: #75cbb1; font-size: 12px; }
QLabel#info { color: #aab5c2; font-size: 13px; }
QLabel#mono, QLabel#position, QLabel#key { font: 13px 'Consolas', 'Menlo', monospace; color: #adb8c6; }
QLabel#position { font-size: 17px; color: #73e6c4; font-weight: 600; }
QLabel#key { background:#292e36; border:1px solid #404750; border-radius:4px; padding: 2px 6px; color:#cad1dc; }
QPushButton { border: 1px solid transparent; border-radius: 6px; padding: 0px 9px; background: transparent; }
QPushButton#tool, QPushButton#close, QPushButton#play { padding:0; }
QPushButton#subtle { background: #292f37; border: 1px solid #393f49; }
QPushButton:hover, QPushButton#subtle:hover { background:#353c46; color:white; }
QPushButton:pressed, QPushButton#subtle:pressed { background:#404755; }
QPushButton:disabled { color:#727986; }
QPushButton#close:hover { background:#bf3548; }
QPushButton#primary, QPushButton#play { background:#65e0bb; color:#101918; font-weight:600; }
QPushButton#play { border-radius:19px; }
QPushButton#primary:hover, QPushButton#play:hover { background:#88f0d1; }
QPushButton#primary:pressed, QPushButton#play:pressed { background:#4ac6a2; }
QPushButton#primary:disabled { background:#2d383b; color:#8b9c9f; }
QPushButton:focus { border-color:#68d6b8; }
QPushButton#version, QPushButton#star {
    border:none; padding:0 2px; background:transparent; font-size:11px; text-align:left;
}
QPushButton#version { color:#92929d; }
QPushButton#version:hover { color:#ececee; }
QPushButton#version[hasUpdate="true"], QPushButton#version[hasUpdate="true"]:hover { color:#5dcaa5; }
QPushButton#star { padding:0 6px; color:#c9a227; }
QPushButton#star:hover { color:#e8c14a; }
QComboBox, QSpinBox, QDoubleSpinBox, QLineEdit {
    padding: 3px 6px; min-height: 22px; background:#272d35; border:1px solid #383f4a;
    border-radius:5px; selection-background-color:#296858;
}
QComboBox { padding-right:20px; }
QComboBox::drop-down { width:20px; border:none; }
QComboBox::down-arrow { image:none; border:none; }
QComboBox:hover, QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus { border-color:#619e90; }
QComboBox QLineEdit, QAbstractSpinBox QLineEdit { background:transparent; border:none; padding:0; min-height:0; }
QComboBox QAbstractItemView, QMenu, QToolTip {
    color:#e4e9ef; background:#262c34; border:1px solid #3a424f; padding:4px;
    selection-background-color:#375951; selection-color:white; outline:0;
}
QMenu::item { padding:7px 24px 7px 12px; border-radius:4px; }
QMenu::item:selected { background:#34534e; }
QMenu::item:disabled { color:#747f8d; }
QMenu::separator { height:1px; background:#3c424c; margin:4px; }
QCheckBox { spacing:8px; }
QCheckBox::indicator { width:16px; height:16px; }
QCheckBox::indicator:unchecked { background:#262c34; border:1px solid #788494; border-radius:4px; }
QCheckBox::indicator:unchecked:hover { border-color:#65e0bb; }
QCheckBox::indicator:checked { background:#65e0bb; border:1px solid #65e0bb; border-radius:4px; }
QProgressBar { color:#e3e9ef; height:10px; border:none; background:#323941; text-align:center; }
QProgressBar::chunk { background:#3b8a77; }
'''

# Original 24-unit line glyphs, rasterized at 3x for high-DPI screens.
PATHS = {
    'open': 'M3 17V5Q3 4 4 4H9L12 7H19Q20 7 20 8V10 M3 19L6 11H22L19 20H3Z',
    'refresh': 'M20 10a8 8 0 1 0 -1 7M20 4v6h-6',
    'clear': 'M4 6h16M9 6V3h6v3M6 6l1 15h10l1-15M10 10v7m4-7v7',
    'focus': 'M9 4H4v5m11-5h5v5M4 15v5h5m11-5v5h-5M9 12h6',
    'export': 'M12 16V3m-5 5 5-5 5 5M4 14v6h16v-6',
    'min': 'M5 12h14', 'max': 'M5 5h14v14H5Z', 'close': 'M5 5l14 14M5 19 19 5',
    'restore': 'M5 8h11v11H5ZM8 5h11v11', 'down': 'M6 9l6 6 6-6',
    'more': 'M4 12h.2m7.8 0h.2m7.8 0h.2',
    'play': 'M7 4L20 12 7 20Z', 'pause': 'M6 5h4v14H6ZM14 5h4v14h-4Z',
    'first': 'M5 5v14M18 5 9 12l9 7Z', 'last': 'M19 5v14M6 5l9 7-9 7Z',
    'prev': 'M16 5l-8 7 8 7', 'next': 'M8 5l8 7-8 7',
    'in': 'M14 4H7v16h7M11 12h10m-4-4 4 4-4 4',
    'out': 'M10 4h7v16h-7M3 12h10m-4-4 4 4-4 4',
    'reset': 'M8 4H4v16h4M16 4h4v16h-4M9 12h6',
    'frames': 'M3 7h15v13H3ZM6 4h15v13',
    'help': 'M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0M9 9a3 3 0 1 1 4 3c-1 .5-1 1-1 2M12 17h.1',
    'globe': 'M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0M2 12h20M12 2C6 7 6 17 12 22C18 17 18 7 12 2Z',
    'fit': 'M8 4H4v4m12-4h4v4M4 16v4h4m12-4v4h-4M8 9h8v6H8Z',
}
LOGO = '''<svg viewBox="0 0 32 32" width="32" height="32" xmlns="http://www.w3.org/2000/svg">
<path d="M2 9L6 5V27L2 23Z" fill="#367963"/><path d="M8 6L12 2V30L8 26Z" fill="#4baf92"/>
<path d="M14 3Q14 1 16 2L31 15Q32 16 31 17L16 30Q14 31 14 29Z" fill="#65e0bb"/>
<path d="M18 11L24 16L18 21Z" fill="#152c26"/></svg>'''
# A short strip of consecutive exposures, not a placeholder for user material.
STRIP = '''<svg viewBox="0 0 210 96" width="210" height="96" xmlns="http://www.w3.org/2000/svg">
<g stroke-width="1.4"><rect x="6" y="19" width="84" height="58" rx="6" fill="#151f21" stroke="#2c5148" transform="rotate(-9 48 48)"/>
<rect x="120" y="19" width="84" height="58" rx="6" fill="#151f21" stroke="#2c5148" transform="rotate(9 162 48)"/>
<g stroke="#3a7466" fill="#192f2b"><rect x="29" y="15" width="88" height="66" rx="6" transform="rotate(-5 73 48)"/>
<rect x="93" y="15" width="88" height="66" rx="6" transform="rotate(5 137 48)"/></g>
<rect x="51" y="10" width="108" height="76" rx="7" fill="#14312c" stroke="#68dbb6"/></g>
<path d="M52 63L77 40L104 62L130 35L158 58V76Q158 85 151 85H59Q52 85 52 77Z" fill="#275c50"/>
<path d="M52 72L79 53L117 74L143 55L158 67V78Q158 85 151 85H59Q52 85 52 78Z" fill="#3a8e78"/>
<circle cx="134" cy="25" r="6" fill="#65e0bb"/><path d="M97 33L121 48L97 63Z" fill="#acf9de"/>
</svg>'''


def vector(svg, w, h):
    pix = G.QPixmap(3 * w, 3 * h)
    pix.fill(Qt.GlobalColor.transparent)
    painter = G.QPainter(pix)
    Svg.QSvgRenderer(svg.encode()).render(painter)
    painter.end()
    pix.setDevicePixelRatio(3)
    return pix


def icon(name, color=TEXT):
    if name == 'logo':
        return G.QIcon(vector(LOGO, 64, 64))
    weight = 4 if name == 'more' else 1.8
    fill = color if name in ('play', 'pause') else 'none'
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="24" height="24">'
           f'<path d="{PATHS[name]}" fill="{fill}" stroke="{color}" stroke-width="{weight}" '
           'stroke-linecap="round" stroke-linejoin="round"/></svg>')
    return G.QIcon(vector(svg, 24, 24))


def label(text='', role=''):
    item = W.QLabel(text)
    item.setObjectName(role)
    item.setTextFormat(Qt.TextFormat.PlainText)
    return item


def button(glyph, action, role='tool', text='', size=32):
    b = W.QPushButton(text)
    b.setObjectName(role)
    b.setFixedHeight(size)
    if role in ('tool', 'close', 'play'):
        b.setFixedWidth(size)
    if glyph:
        b.setIcon(icon(glyph, INK if role in ('primary', 'play') else TEXT))
        b.setIconSize(C.QSize(18, 18))
    b.setFocusPolicy(Qt.FocusPolicy.TabFocus)
    b.setCursor(Qt.CursorShape.PointingHandCursor)
    b.setAutoDefault(False)
    b.clicked.connect(action)
    return b


def row(parent=None, margins=(0, 0, 0, 0), space=6):
    layout = W.QHBoxLayout(parent)
    layout.setContentsMargins(*margins)
    layout.setSpacing(space)
    return layout


def rule():
    line = W.QFrame()
    line.setObjectName('rule')
    line.setFixedSize(1, 18)
    return line


class Choice(W.QComboBox):
    def __init__(self, width, items=()):
        super().__init__()
        self.setFixedWidth(width)
        self.addItems(list(items))
        self.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.arrow = icon('down', MUTED)
        self.setView(W.QListView())

    def paintEvent(self, event):
        super().paintEvent(event)
        painter = G.QPainter(self)
        self.arrow.paint(painter, self.width() - 20, (self.height() - 14) // 2, 14, 14)
        painter.end()
