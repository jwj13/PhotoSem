# gui/qss.py
from string import Template

# ── 调色板：只改这里就能换主题 ──────────────────────────
BG      = "#1e1f22"   # 主背景
PANEL   = "#252629"   # 侧栏 / 顶栏 / 状态栏
CARD    = "#2b2d31"   # 卡片 / 按钮 / 输入框
CARD_H  = "#34363b"   # 卡片 hover
LINE    = "#33363b"   # 边框
SPLIT   = "#2f3136"   # 分隔线 / item hover
SCROLL  = "#3a3d42"   # 滚动条滑块
ACCENT  = "#4f8cff"   # 强调色（选中 / 聚焦 / 进度）
TEXT    = "#e8eaed"   # 主文字
MUTED   = "#9aa0a6"   # 次要文字
WHITE   = "#ffffff"

_T = Template("""
/* ══════════ 全局 ══════════ */
* {
    font-family: "Microsoft YaHei UI", "Microsoft YaHei", sans-serif;
    font-size: 13px;
    color: $TEXT;
}
QMainWindow, QDialog { background-color: $BG; }
QWidget { outline: none; }

/* ══════════ 输入类控件 ══════════ */
QLineEdit, QTextEdit, QPlainTextEdit {
    background-color: $CARD;
    border: 1px solid $LINE;
    border-radius: 6px;
    padding: 6px 10px;
    selection-background-color: $ACCENT;
    selection-color: $WHITE;
}
QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus { border-color: $ACCENT; }
QLineEdit:disabled { color: $MUTED; background-color: $PANEL; }

/* ══════════ 列表 / 视图兜底 ══════════ */
QListWidget, QListView, QTreeView, QTableView {
    background-color: $BG;
    border: none;
    outline: none;
}
QListWidget::item { border-radius: 6px; }
QListWidget::item:hover { background-color: $SPLIT; }
QListWidget::item:selected { background-color: $ACCENT; color: $WHITE; }

/* ══════════ 按钮 ══════════ */
QPushButton {
    background-color: $CARD;
    border: 1px solid $LINE;
    border-radius: 6px;
    padding: 8px 12px;
}
QPushButton:hover { background-color: $CARD_H; border-color: $ACCENT; }
QPushButton:pressed { background-color: $PANEL; }
QPushButton:disabled { color: $MUTED; border-color: $LINE; }

/* ══════════ 左侧栏 ══════════ */
#sidebar {
    background-color: $PANEL;
    border-right: 1px solid $SPLIT;
}
#list_func {
    background: transparent;
    border: none;
}
#list_func::item {
    height: 44px;
    border-radius: 8px;
    margin: 2px 6px;
    padding-left: 12px;
}
#list_func::item:hover { background-color: $SPLIT; }
#list_func::item:selected {
    background-color: $ACCENT;
    color: $WHITE;
    font-weight: bold;
}
#lbl_source { color: $MUTED; font-size: 12px; }

/* ══════════ 分隔条 ══════════ */
QSplitter::handle { background-color: $SPLIT; width: 3px; }
QSplitter::handle:hover { background-color: $ACCENT; }

/* ══════════ 分类卡片 ══════════ */
#CategoryCard {
    background-color: $CARD;
    border: 1px solid $LINE;
    border-radius: 12px;
}
#CategoryCard:hover {
    background-color: #303238;
    border-color: $ACCENT;
}

/* ══════════ 滚动区 ══════════ */
QScrollArea { border: none; background: transparent; }
QScrollArea > QWidget > QWidget { background: transparent; }
#flow_container { background-color: $BG; }
#flow_scroll { background-color: $BG; border: none; }

/* ══════════ 滚动条 ══════════ */
QScrollBar:vertical { background: $BG; width: 10px; margin: 2px; }
QScrollBar::handle:vertical {
    background: $SCROLL; border-radius: 5px; min-height: 30px;
}
QScrollBar::handle:vertical:hover { background: $ACCENT; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: transparent; }

QScrollBar:horizontal { background: $BG; height: 10px; margin: 2px; }
QScrollBar::handle:horizontal {
    background: $SCROLL; border-radius: 5px; min-width: 30px;
}
QScrollBar::handle:horizontal:hover { background: $ACCENT; }
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal { width: 0; }
QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal { background: transparent; }

/* ══════════ 照片网格 ══════════ */
#photo_grid {
    background-color: $BG;
    border: none;
}
#photo_grid::item {
    border: 4px solid transparent;
    border-radius: 6px;
    background: transparent;
}
#photo_grid::item:hover { border-color: $ACCENT; background: transparent; }
#photo_grid::item:selected { border-color: $ACCENT; background: transparent; }

/* ══════════ 结果页顶栏 ══════════ */
#flow_header {
    background-color: $PANEL;
    border-bottom: 1px solid $SPLIT;
}
#flow_header_time { color: $TEXT; font-size: 13px; }
#flow_header_summary { color: $MUTED; font-size: 12px; }

/* ══════════ 详情页 ══════════ */
#detail_title { font-size: 18px; font-weight: bold; color: $TEXT; }
#detail_count { color: $MUTED; font-size: 13px; }
#btn_back {
    background-color: $CARD;
    border: 1px solid $LINE;
    border-radius: 6px;
    padding: 6px 14px;
}
#btn_back:hover { background-color: $CARD_H; border-color: $ACCENT; }

/* ══════════ 搜索 ══════════ */
#search_edit {
    background-color: $CARD;
    border: 1px solid $LINE;
    border-radius: 8px;
    padding: 8px 12px;
}
#search_edit:focus { border-color: $ACCENT; }

/* ══════════ 路径管理对话框 ══════════ */
#path_list {
    background-color: $PANEL;
    border: 1px solid $LINE;
    border-radius: 8px;
    padding: 4px;
}
#path_list::item { height: 32px; border-radius: 6px; padding-left: 8px; }
#path_list::item:hover { background-color: $SPLIT; }
#path_list::item:selected { background-color: $ACCENT; color: $WHITE; }

/* ══════════ 状态栏 / 进度条 ══════════ */
QStatusBar {
    background-color: $PANEL;
    border-top: 1px solid $SPLIT;
}
QStatusBar::item { border: none; }
QStatusBar QLabel { color: $MUTED; font-size: 12px; }

QProgressBar {
    background-color: $CARD;
    border: none;
    border-radius: 4px;
    min-height: 8px;
    max-height: 8px;
    min-width: 140px;
    text-align: center;
    color: transparent;
}
QProgressBar::chunk { background-color: $ACCENT; border-radius: 4px; }

/* ══════════ 提示 / 弹窗 ══════════ */
QToolTip {
    background-color: $CARD;
    color: $TEXT;
    border: 1px solid $LINE;
    border-radius: 4px;
    padding: 4px 6px;
}
QMessageBox { background-color: $BG; }
QMessageBox QLabel { color: $TEXT; }
""")

GLOBAL_QSS = _T.substitute(
    BG=BG, PANEL=PANEL, CARD=CARD, CARD_H=CARD_H, LINE=LINE,
    SPLIT=SPLIT, SCROLL=SCROLL, ACCENT=ACCENT,
    TEXT=TEXT, MUTED=MUTED, WHITE=WHITE,
)