from PySide6.QtWidgets import QLayout,QFrame,QLabel,QVBoxLayout
from PySide6.QtCore import *
from PySide6.QtGui import QImageReader,QPixmap



class FlowLayout(QLayout):
    def __init__(self, parent=None, margin=0, h_spacing=12, v_spacing=12):
        super().__init__(parent)
        self._items, self._m, self._hs, self._vs = [], margin, h_spacing, v_spacing

    def addItem(self, item): self._items.append(item)
    def count(self): return len(self._items)
    def itemAt(self, i): return self._items[i] if 0 <= i < len(self._items) else None
    def takeAt(self, i):
        return self._items.pop(i) if 0 <= i < len(self._items) else None
    def expandingDirections(self): return Qt.Orientations(Qt.Orientation(0))
    def hasHeightForWidth(self): return True
    def heightForWidth(self, w): return self._layout(QRect(0, 0, w, 0), True)
    def setGeometry(self, r): super().setGeometry(r); self._layout(r, False)
    def sizeHint(self): return self.minimumSize()
    def minimumSize(self):
        s = QSize()
        for it in self._items: s = s.expandedTo(it.minimumSize())
        return s + QSize(2 * self._m, 2 * self._m)

    def _layout(self, rect, test_only):
        x, y, line_h = self._m, self._m, 0
        for it in self._items:
            w = it.widget()
            if w:
                hint = it.sizeHint()
                next_x = x + hint.width() + self._hs
                if next_x - self._hs > rect.right() and line_h > 0:
                    x, y, line_h = self._m, y + line_h + self._vs, 0
                    next_x = x + hint.width() + self._hs
                if not test_only: it.setGeometry(QRect(QPoint(x, y), hint))
                x, line_h = next_x, max(line_h, hint.height())
        return y + line_h - rect.y() + self._m

class CategoryCard(QFrame):
    category_clicked=Signal(int,str,int)
    def __init__(self, label,title,count,cover_path):
        super().__init__()
        self.label=label
        self.title=title
        self.count=count
        self.setObjectName("CategoryCard")
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        self.cover=QLabel();
        self.cover.setFixedSize(150, 100)
        self.cover.setPixmap(load_thumb(cover_path,150,100))

        self.label_title=QLabel(title)
        self.label_count=QLabel(self.tr("%n photo(s)","",count))

        layout=QVBoxLayout(self)
        layout.addWidget(self.cover, alignment=Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.label_title, alignment=Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.label_count, alignment=Qt.AlignmentFlag.AlignCenter)
    def  mousePressEvent(self, event):

        if event.button()==Qt.MouseButton.LeftButton:

            self.category_clicked.emit(self.label,self.title,self.count)
        return super().mousePressEvent(event)
def load_thumb(path, w, h):
    reader = QImageReader(path)
    reader.setAutoTransform(True)
        
    reader.setScaledSize(QSize(w, h))
    img=reader.read()
    if img.isNull():
        return QPixmap()
    return QPixmap.fromImage(img)


