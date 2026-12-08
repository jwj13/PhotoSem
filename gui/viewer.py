from PySide6.QtWidgets import *
from PySide6.QtCore import Qt,QRect,QFileInfo,QSize,QEvent,QPoint
from PySide6.QtGui import QPixmap,QMovie,QImage, QImageReader ,QWheelEvent,QShortcut,QKeySequence
import numpy as np
import subprocess
import os
import sys


class ImageViewer(QDialog):
    MIN_ZOOM = 0.1  
    MAX_ZOOM = 10.0
    def __init__(self,  parent =None):
        super().__init__(parent)
        self.setWindowFlag(Qt.WindowType.WindowMaximizeButtonHint)
        self.paths=[]
        self.index=0
        self.orig_img = None
        self.zoom = 1
        self.is_gif = False
        self.orig_w = 0
        self.orig_h = 0
        self.resize(1040, 750)

        self._last_pos=None
        

        self.scroll_area = QScrollArea(self)
        self.scroll_area.setWidgetResizable(False)
        self.scroll_area.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.scroll_area.setMinimumSize(640, 360)
        self.image = QLabel(self.scroll_area)
        self.image.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.scroll_area.setWidget(self.image)

        self.scroll_area.viewport().installEventFilter(self)
        self.image.installEventFilter(self)
        

        self.V_layout=QVBoxLayout(self)
        self.V_layout.addWidget(self.scroll_area,1)

        self.tool_bar = QWidget(self)
        self.H_layout = QHBoxLayout(self.tool_bar)
        self.file_name = QToolButton()
        self.file_name.setText("null")
        self.file_name.setToolButtonStyle(Qt.ToolButtonTextOnly) 
        
        self.file_name.setMaximumWidth(260)
        self.file_name.setToolTip("")
        self.file_name.clicked.connect(self.on_file_name_clicked)
        self.H_layout.addWidget(self.file_name,1)
        
        self.H_layout.addStretch(1)
        self.btn_prev = QPushButton("◀")
        self.file_index = QLabel("null")
        self.btn_next = QPushButton("▶")
        self.file_index.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.btn_prev.clicked.connect(self.on_prev_clicked)
        self.btn_next.clicked.connect(self.on_next_clicked)
        self.H_layout.addWidget(self.btn_prev)
        self.H_layout.addWidget(self.file_index)
        self.H_layout.addWidget(self.btn_next)

        self.H_layout.addStretch(1)
        self.btn_zoom_out = QPushButton("−")
        self.zoom_label = QLabel("100%")
        self.btn_zoom_in = QPushButton("＋")
        self.btn_zoom_reset = QPushButton("⌖")
        self.btn_fit = QPushButton(self.tr("Fit window"))       
        self.btn_fullscreen = QPushButton("⛶")       
        self.zoom_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.btn_zoom_out.clicked.connect(self.on_zoon_out_clicked)
        self.btn_zoom_in.clicked.connect(self.on_zoon_in_clicked)
        self.btn_zoom_reset.clicked.connect(self.on_dot2dot_clicked)
        self.btn_fit.clicked.connect(self.on_fit_clicked)
        self.btn_fullscreen.clicked.connect(self.toggle_fullscreem)

        

        self.H_layout.addWidget(self.btn_zoom_out)
        self.H_layout.addWidget(self.zoom_label)
        self.H_layout.addWidget(self.btn_zoom_in)
        self.H_layout.addWidget(self.btn_zoom_reset)
        self.H_layout.addWidget(self.btn_fit)
        self.H_layout.addWidget(self.btn_fullscreen)
        self.V_layout.addWidget(self.tool_bar)

        fm = self.zoom_label.fontMetrics()
        self.zoom_label.setFixedWidth(fm.horizontalAdvance("1000%") + 12)
        fm2 = self.file_index.fontMetrics()
        self.file_index.setFixedWidth(fm2.horizontalAdvance("999/999") + 12)

        QShortcut(QKeySequence("F11"),self,self.toggle_fullscreem)
        QShortcut(QKeySequence("space"),self,self.on_next_clicked)
        QShortcut(QKeySequence("right"),self,self.on_next_clicked)
        QShortcut(QKeySequence("left"),self,self.on_prev_clicked)
        QShortcut(QKeySequence("shift+space"),self,self.on_prev_clicked)
        

    def open_images(self,paths,index):
        self.paths=list(paths)
        self.index=index
    
        self.load_image()

    def load_image(self):
        if not self.paths or self.index<0 or self.index>len(self.paths)-1:
            return
        if isinstance(self.orig_img, QMovie) and self.orig_img.state() == QMovie.MovieState.Running:
            self.orig_img.stop()
        path=self.paths[self.index]
        if path.lower().endswith("gif"):
            mv=QMovie(path)
            if(not mv.isValid()):
                return
            mv.jumpToFrame(0)
            if mv.currentImage().isNull():
                return
            self.orig_img= mv
            self.is_gif=True
            self.orig_w=mv.currentImage().width()
            self.orig_h=mv.currentImage().height()
            self.orig_img.start() 

        else:
            pm=QPixmap(path)
            if pm.isNull():
                return
            self.orig_img= pm
            self.orig_w=pm.width()
            self.orig_h=pm.height()

            
        self.file_name.setText(QFileInfo(path).fileName())
        self.file_name.setToolTip(path)
        self.file_index.setText(f"{self.index + 1} / {len(self.paths)}")
        if self.orig_w<self.scroll_area.width() and self.orig_h<self.scroll_area.height():
            self.on_dot2dot_clicked()
        else:
            self.on_fit_clicked()  
        self.raise_() 
        

    
    def on_file_name_clicked(self):
        if not self.paths:
            return
        path=self.paths[self.index]
        if os.path.exists(path):
            reveal_in_file_manager(path)

    def on_prev_clicked(self):
        if not self.paths:
            return
        self.index=max(0,self.index-1)
        self.load_image()

    def on_next_clicked(self):
        if not self.paths:
            return
        self.index=min(len(self.paths)-1,self.index+1)
        self.load_image()

    def on_zoon_out_clicked(self):
        if self.orig_img is None:
            return 
        old=self.zoom
        if self.zoom<=1:
            self.zoom=max(self.MIN_ZOOM,self.zoom-0.1)
        else:
            self.zoom=max(1,self.zoom-0.25)
        self.refresh_image(old)

    def on_zoon_in_clicked(self):
        if self.orig_img is None:
            return 
        old=self.zoom
        if self.zoom>=1:
            self.zoom=min(self.MAX_ZOOM,self.zoom+0.25)
        else:
            self.zoom=min(1,self.zoom+0.1)
        self.refresh_image(old)

    def on_dot2dot_clicked(self):
        if self.orig_img is None:
            return 

        old=self.zoom
        self.zoom=1
        self.refresh_image(old)
        

    def on_fit_clicked(self):
        if self.orig_img is None:
            return 
        old=self.zoom
        scorll_size=self.scroll_area.size()
        ratio=min((scorll_size.height()-1)/self.orig_h,(scorll_size.width()-1)/self.orig_w)
        self.zoom= max(self.MIN_ZOOM,min(self.MAX_ZOOM,ratio))
        self.refresh_image(old)

    def toggle_fullscreem(self):
        if self.isFullScreen():
            self.showNormal()
        else:
            self.showFullScreen()
        

    def refresh_image(self,old_zoom,x=None,y=None):
        self.zoom_label.setText(f"{self.zoom*100:.0f}%")
        h_scroll=self.scroll_area.horizontalScrollBar()
        v_scroll=self.scroll_area.verticalScrollBar()
        w = max(1, int(self.orig_w * self.zoom))
        h = max(1, int(self.orig_h * self.zoom))
        if(isinstance(self.orig_img,QPixmap)):
            self.image.setPixmap(self.orig_img.scaled(w,h,Qt.AspectRatioMode.KeepAspectRatio,Qt.TransformationMode.SmoothTransformation))
        else:
            self.image.setMovie(self.orig_img)
            self.orig_img.setScaledSize(QSize(w, h))
            if self.orig_img.state() != QMovie.MovieState.Running:
                self.orig_img.start()
        ratio=self.zoom/old_zoom
        if x is None:
            x=self.scroll_area.width()/2
            y=self.scroll_area.height()/2
        h_scroll.setValue(h_scroll.value()*(ratio)+x*(ratio-1))
        v_scroll.setValue(v_scroll.value()*(ratio)+y*(ratio-1))  

        self.image.setFixedSize(w, h)   
        self.image.update() 
    
    def eventFilter(self, watched, event):
        et= event.type()
        if et== QEvent.Type.Wheel:
            mods = event.modifiers()
            pixel=event.pixelDelta()
            if pixel.y()!=0 or pixel.x()!=0:
                print(1)
                return False
            if mods & Qt.KeyboardModifier.ControlModifier:
                vbar=self.scroll_area.verticalScrollBar()
                step=vbar.singleStep()
                delta = event.angleDelta().y()
                
                vbar.setValue(vbar.value() - step*delta/20)
                
                return True
            elif mods & Qt.KeyboardModifier.ShiftModifier:
                hbar=self.scroll_area.horizontalScrollBar()
                step=hbar.singleStep()
                delta = event.angleDelta().y()
                
                hbar.setValue(hbar.value() - step*delta/20)
                
                return True
            else:
                if self.orig_img is None:
                    return False
                
                mouse_pos = self.scroll_area.viewport().mapFromGlobal(event.globalPosition().toPoint())
                delta = event.angleDelta().y()
                old=self.zoom
                if delta==0:
                    return 
                self.zoom= max(self.MIN_ZOOM,min(self.MAX_ZOOM,self.zoom*(1+0.09*delta/120)))
                if self.image==watched:
                    self.refresh_image(old,x=mouse_pos.x(),y=mouse_pos.y())
                else:
                    self.refresh_image(old)
                return True
        elif watched == self.image:
            if et == QEvent.Type.MouseButtonPress:
                if event.button() ==Qt.MouseButton.LeftButton:
                    self._last_pos=event.position().toPoint()
                    self.image.setCursor(Qt.CursorShape.ClosedHandCursor)

                    return True
            elif et == QEvent.Type.MouseMove:
                if self._last_pos is not None and event.buttons()& Qt.MouseButton.LeftButton:
                    delta=event.position().toPoint()-self._last_pos
                    hbar = self.scroll_area.horizontalScrollBar()
                    vbar = self.scroll_area.verticalScrollBar()
                    hbar.setValue(hbar.value() - delta.x())
                    vbar.setValue(vbar.value() - delta.y())

                    return True
            elif et == QEvent.Type.MouseButtonRelease:
                if event.button()== Qt.MouseButton.LeftButton:
                    self._last_pos= None
                    self.image.unsetCursor()

                    return True
        return super().eventFilter(watched, event)
        
    

    
        


def reveal_in_file_manager(file_path):
    file_path=os.path.abspath(file_path)
    if not os.path.exists(file_path):
        return
    if sys.platform == 'win32':
        subprocess.Popen(f'explorer /select,"{file_path}"')
    elif sys.platform == 'darwin':
        subprocess.Popen(['open','-R',file_path])
    elif sys.platform.startswith('linux'):
        subprocess.Popen(['xdg-open', os.path.dirname(file_path)])







