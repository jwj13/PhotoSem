import sys
import os
from PySide6.QtWidgets import *
from PySide6.QtCore import *
from PySide6.QtGui import QIcon,QImageReader,QPixmap
from pathlib import Path
from gui import flow_card, workers,viewer
from core import utils
import numpy as np

class MainWindow(QMainWindow):

    def __init__(self):
        super().__init__()
        #main window init
        self.resize(1250, 800)
        self.setWindowTitle(self.tr("PhotoSem"))
        self.lang="zh_CN"
        #en_US

        #   attribute init
        self.settings = QSettings("jwo", "PhotoSem")
        
        self.paths = self.settings.value("paths", [], type=list)
        self.photo_paths=None
        self.labels=None
        self.worker=None
        self.loaders={}
        self.f1_time=None
        self.page_results = None


        self.loading_icon = QIcon(self._load_square_icon("image/loading.gif"))

        n=20
        self.slot_time = [-1] * n
        self.slot_keys=[None] * n
        self.pool_time=0

        self.image_viewer=viewer.ImageViewer()

        #  centra：split left and right 
        splitter = QSplitter(Qt.Horizontal)
        splitter.setObjectName("main_split")
        splitter.setChildrenCollapsible(False)
        splitter.setStretchFactor(0, 0) 
        splitter.setStretchFactor(1, 1) 
        self.setCentralWidget(splitter)

        #  left sidebar 
        sidebar = QWidget()
        sidebar.setMaximumWidth(280)
        sidebar.setObjectName("sidebar") 
        left = QVBoxLayout(sidebar)
        left.setContentsMargins(12, 12, 12, 12)
        #self.tr()
        self.list_func = QListWidget()
        self.list_func.setObjectName("list_func")
        func_names=[self.tr("Auto grouping"),self.tr("Similar photos"),self.tr("Text search"),self.tr("People"),self.tr("Cleanup")]
        self.list_func.addItems(func_names)
        for i in range(self.list_func.count()):
            self.list_func.item(i).setTextAlignment(Qt.AlignmentFlag.AlignCenter)
        self.list_func.setFixedHeight(len(func_names) * 48 + 8)
        

        self.btn_run = QPushButton(self.tr("Start analysis"))
        self.btn_run.clicked.connect(self.start_analysis)
        self.btn_set = QPushButton(self.tr("Set photo source"))
        self.btn_par = QPushButton(self.tr("Parameter settings"))
        self.path_stat=QLabel(self.tr("Photo source not added"))
        self.path_stat.setObjectName("lbl_source")
        self._refresh_source_label()
        self.path_stat.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        left.addWidget(self.list_func)
        left.addStretch(1)
        left.addWidget(self.path_stat)
        left.addWidget(self.btn_set)
        left.addWidget(self.btn_run)
        left.addWidget(self.btn_par)
        splitter.addWidget(sidebar)


        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText(self.tr("search: enter keywords"))
        self.result_list = QListWidget()
        # self.result_list.itemDoubleClicked.connect(self._open_search_item)
        self.result_list.setViewMode(QListView.ViewMode.IconMode)
        self.result_list.setIconSize(QSize(120, 120))
        self.result_list.setGridSize(QSize(128, 128))
        self.result_list.setResizeMode(QListView.ResizeMode.Adjust)
        self.result_list.setMovement(QListView.Movement.Static)
        self.result_list.setUniformItemSizes(True)
        self.result_list.setObjectName("photo_grid")     
        self.search_edit.setObjectName("search_edit")    
        self.result_list.itemClicked.connect(self.on_list_item_clicked)


        self.search_timer = QTimer(self)
        self.search_timer.setSingleShot(True)
        self.search_timer.setInterval(300)
        self.search_timer.timeout.connect(self._do_search)
        self.search_edit.textChanged.connect(lambda _: self.search_timer.start())

        self._gen = 0
        self._search_worker = None
        self._search_loader = None
        self._retired = set()      # QThreads kept alive until they really finish


        #  right stack page 
        self.stack = QStackedWidget()
        page0 = QWidget()
        layout0 = QVBoxLayout(page0)
        layout0.addWidget(QLabel(self.tr("There are currently no analysis results or related functions that are not yet complete.\n    Please begin analysis."),alignment=Qt.AlignmentFlag.AlignCenter))
        self.stack.addWidget(page0)
        for i, text in enumerate(func_names):
            page = QWidget()
            lay = QVBoxLayout(page)
            if i == 2:                                  # Text search
                lay.addWidget(self.search_edit)
                lay.addWidget(self.result_list, 1)
            else:
                if i not in [0, 2]:                          # Auto grouping and Similar photos have their own pages
                    lay.addWidget(QLabel(text+self.tr(" function is not yet implemented."),alignment=Qt.AlignmentFlag.AlignCenter))
                lay.addStretch(1)
            
            self.stack.addWidget(page)


        splitter.addWidget(self.stack)

        #  signal for left button change right page 
        self.list_func.currentRowChanged.connect(self._jump_to_stack)

        # status bar 
        self.statusBar().showMessage(self.tr("Ready."))
        # progress bar to show anaysis %
        self.progress = QProgressBar()
        self.progress.setMaximumWidth(200)
        self.progress.hide()
        self.statusBar().addPermanentWidget(self.progress)
        #other init
        self.list_func.setCurrentRow(0)
        self.btn_set.clicked.connect(self.open_path_manager)

       
        self._warmup = workers.WarmupWorker()
        self._warmup.done.connect(lambda m: self.statusBar().showMessage(m))
        QTimer.singleShot(0, self._warmup.start)      

        

        self.cluster_analysis(True)

       

# path manager function
    def open_path_manager(self):
        dlg=QDialog(self)
        dlg.setObjectName("path_dialog")
        dlg.setWindowTitle(self.tr("Manage photo sources"))
        dlg.resize(500,400)

        layout=QVBoxLayout(dlg)
        listw=QListWidget() 
        listw.setObjectName("path_list")
        listw.addItems(self.paths)
        layout.addWidget(listw)
        btn_row=QHBoxLayout()
        btn_add_dir = QPushButton(self.tr("Add folder"))
        btn_add_files = QPushButton(self.tr("Add photo"))
        btn_del = QPushButton(self.tr("Delete selected"))
        btn_row.addWidget(btn_add_dir)
        btn_row.addWidget(btn_add_files)
        btn_row.addWidget(btn_del)
        layout.addLayout(btn_row)
        listw.setUniformItemSizes(True)
        
        btn_ok = QPushButton(self.tr("Save"))
        btn_ok.clicked.connect(dlg.accept)

        layout.addWidget(btn_ok)

        btn_add_dir.clicked.connect(lambda: self.add_path(listw,"dir"))
        btn_add_files.clicked.connect(lambda: self.add_path(listw,"files"))
        btn_del.clicked.connect(lambda: self.delete_path(listw) )
                
        
        dlg.exec()
        self._save_and_refresh()
    def add_path(self,list_widget:QListWidget,type):
        if type=="dir":
            folder = QFileDialog.getExistingDirectory(self, self.tr("Select folder"))
            if folder and folder not in self.paths: 
                self.paths.append(folder)
                list_widget.addItem(folder)
                
        else:
            files,_=QFileDialog.getOpenFileNames(self,self.tr("Select photos"),"",self.tr("Image (*.png *.jpg *.jpeg *.bmp *.webp *.tiff *.gif)"))
            for f in files:
                if f not in self.paths:
                    self.paths.append(f)
                    list_widget.addItem(f) 
    def delete_path(self,list_widget:QListWidget):
        for item in list_widget.selectedItems():
            self.paths.remove(item.text())
            list_widget.takeItem(list_widget.row(item))    
    def _save_and_refresh(self):
        self.settings.setValue("paths", self.paths)
        self._refresh_source_label()


    def _refresh_source_label(self):
        if self.paths:
            self.path_stat.setText(self.tr("%n source(s) added","",len(self.paths)))
        else:
            self.path_stat.setText(self.tr("No photo sources added"))


# # stack widget controll
#     def _jump_to_stack(self):
#         index=self.list_func.currentRow()
#         if self.labels is not None and index==0:
#             self.stack.setCurrentIndex(index+1)
#         else:
#             self.stack.setCurrentIndex(0)

    def _jump_to_stack(self):
        row = self.list_func.currentRow()
        if row == 0 and self.page_results is not None:
            self.stack.setCurrentWidget(self.page_results)
        else:
            self.stack.setCurrentIndex(row + 1)
    def _take_stack_index(self,page_key):


        exist=False
        target_index = -1
        oldest_time = float('inf')
        oldest_index = -1
        for i in range(len(self.slot_keys)):
            if self.slot_keys[i]==page_key:
                target_index=i
                exist=True
                break
            if self.slot_time [i]<oldest_time:
                oldest_time=self.slot_time [i]
                oldest_index=i
        if exist:
            self.slot_time [target_index] = self.pool_time
        
        else:
            #delete old
            target_index = oldest_index
            old_key = self.slot_keys[target_index]
            if old_key is not None:
                self._cancel_loader(old_key)
            self.slot_time [target_index] = self.pool_time
            self.slot_keys[target_index] = page_key

        self.pool_time+=1
        return target_index+self.list_func.count()+1,exist
    def _check_stack_index(self, key):
      
        return key in self.slot_keys
    def _clear_func_stack(self,func_key):

        for i,key in enumerate(self.slot_keys):
            if not key.startswith(func_key):
                continue
            self.slot_time [i]=-1
            self.slot_keys[i]="delete"

# click start analysis and call the function
    def start_analysis(self):
        if self.list_func.currentRow()==0:
            self.cluster_analysis()



# stat bar reset
    def _restore_idle(self):
        self.progress.hide()
        self.btn_run.setEnabled(True)
        self.statusBar().showMessage(self.tr("Ready."))
        if self.worker is not None:
            self._retire(self.worker)
        self.worker = None

        
# start cluster
    def cluster_analysis(self,read_only=False):
        if not self.paths:
            return
        if self.worker and self.worker.isRunning():
            return
        
        self.worker = workers.ClusterWorker(self.paths, force_retrain=False,read_only=read_only)
        self.worker.progress.connect(self._on_progress)
        self.worker.result_ready.connect(self._on_finished)
        self.worker.failed.connect(self._on_failed)
        if read_only:
            self.worker.start()
            return
        self.btn_run.setEnabled(False)
        self.progress.show()
        self.statusBar().showMessage(self.tr("Preparing..."))
        self.worker.start()
    def _on_progress(self, val: int, msg: str):
        self.progress.setValue(val)          
        self.statusBar().showMessage(msg) 
    def _on_finished(self,pathlist,labels,time):
        self._restore_idle()
        self.photo_paths=pathlist
        self.labels=labels
        self.f1_time=time
        if time is None:
            return
        self._build_category_cards()
    def _on_failed(self,err):
        self._restore_idle()
        QMessageBox.critical(self, self.tr("Error"), err)
    def _build_category_cards(self):
        container = QWidget()
        container.setObjectName("flow_container")
        flow = flow_card.FlowLayout(container, margin=16)
        
        scroll = QScrollArea()
        scroll.setObjectName("flow_scroll")
        scroll.setWidget(container)
        scroll.setWidgetResizable(True)
        values, first_idx, counts = np.unique(self.labels, return_index=True, return_counts=True)
        for lab,i,c in zip(values,first_idx,counts):
            title = self.tr("Uncategorized") if lab < 0 else self.tr("Category {}").format(int(lab))
            card=flow_card.CategoryCard(int(lab),title,c,self.photo_paths[i])
            card.category_clicked.connect(self._show_category)
            flow.addWidget(card)

        header =QWidget()
        header.setObjectName("flow_header")
        h =QHBoxLayout(header)
        h.setContentsMargins(20, 14, 20, 14)
        h.setSpacing(12)
        time_text = self.tr("Last analyzed: {0}").format(
            utils.timeFormat(self.f1_time, self.lang)
        ) if self.f1_time else self.tr("Never analyzed")
        time_label = QLabel(time_text)
        time_label.setObjectName("flow_header_time")
        h.addWidget(time_label)

        h.addStretch(1)

        summary=QLabel(self.tr("{0} categories | {1} photos").format(len(counts),len(self.labels)))
        summary.setObjectName("flow_header_summary")
        h.addWidget(summary)
        page = QWidget()
        v =  QVBoxLayout(page)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(0)
        v.addWidget(header)
        v.addWidget(scroll, 1)
        old = self.stack.widget(1)
        if old is not None:
            self.stack.removeWidget(old)
            old.deleteLater()


        self.stack.insertWidget(1,page)
        self._jump_to_stack()
    def _show_category(self,category,title,count):
        key="f1:"+str(category)
        stack_index,exist=self._take_stack_index(key)
        if(exist):
            self.stack.setCurrentIndex(stack_index)
            return
        
        category_paths=self.photo_paths[self.labels==category]

        container=QWidget()
        layout=QVBoxLayout(container)
        header = QHBoxLayout()
        btn_back = QPushButton(self.tr("← Back"))
        btn_back.setObjectName("btn_back")
        btn_back.clicked.connect(lambda: self.stack.setCurrentIndex(1))  
        header.addWidget(btn_back)
        title_label=QLabel(title)
        title_label.setObjectName("detail_title")
        header.addWidget(title_label)   
        header.addStretch(1)
        count_label=QLabel(self.tr("%n photo(s) total", "", count))
        count_label.setObjectName("detail_count")
        header.addWidget(count_label)  
        
        listw = QListWidget()
        listw.setObjectName("photo_grid")
        listw.setViewMode(QListView.ViewMode.IconMode)
        listw.setIconSize(QSize(120, 120))
        listw.setGridSize(QSize(128, 128))
        listw.setResizeMode(QListView.ResizeMode.Adjust)
        listw.setUniformItemSizes(True) 
        listw.setMovement(QListView.Movement.Static)
        
        # listw.setItemDelegate(FlowCard.PhotoGridDelegate(listw))   # 或 FlowCard.PhotoGridDelegate(listw)
        # listw.setMouseTracking(True)   # 必须开，否则 State_MouseOver 不触发，hover 无效
        loading_icon=self.loading_icon
        
        for _ in category_paths:
            item = QListWidgetItem()
            item.setIcon(loading_icon)
            item.setText("")
            listw.addItem(item)
        listw.paths=category_paths
        listw.itemClicked.connect(self.on_list_item_clicked)
        layout.addLayout(header)
        layout.addWidget(listw)
        old_widget = self.stack.widget(stack_index)
        if old_widget is not None:
            self.stack.removeWidget(old_widget)
            old_widget.deleteLater() 
        self.stack.insertWidget(stack_index,container)
        self.stack.setCurrentIndex(stack_index)
        if key not in self.loaders:
            self._start_thumb_loader(key,category_paths,listw)
    
    def on_list_item_clicked(self,item: QListWidgetItem):
        listw=self.sender()
        paths=listw.paths
        index=listw.row(item)
        self.image_viewer.open_images(paths,index)
        self.image_viewer.show()

    def _retire(self, thread):
        """Keep a reference to a QThread until it has actually stopped.

        Dropping the last Python reference to a still-running QThread makes
        Qt destroy the C++ object while the thread is alive, which aborts the
        process with "QThread: Destroyed while thread is still running".
        """
        if not thread.isRunning():
            thread.deleteLater()
            return
        self._retired.add(thread)
        thread.finished.connect(lambda t=thread: self._forget(t))

    def _forget(self, thread):
        self._retired.discard(thread)
        thread.deleteLater()

    def _do_search(self):
        text = self.search_edit.text().strip()
        if not text:
            return
        self._gen += 1
        old = self._search_worker
        if old is not None:
            self._retire(old)          # stop + keep alive until finished
        w = workers.SearchWorker(text, self._gen,size=120)
        w.done.connect(self._on_search_done)
        w.failed.connect(lambda m: self.statusBar().showMessage(m))
        self._search_worker = w          
        w.start()

    def _on_search_done(self, gen, paths, scores):
        if gen != self._gen:            
            return
        self._fill_result_list(paths, scores)

    def _fill_result_list(self, paths, scores):
        self.result_list.clear()
        self._search_paths = list(paths)
        for p, s in zip(paths, scores):
            item = QListWidgetItem(self.loading_icon, "")
            item.setData(Qt.UserRole, p)
            item.setToolTip(f"{os.path.basename(p)}\nSimilarity {s:.3f}")
            self.result_list.addItem(item)
        
        self.result_list.paths=paths
            
        self._start_search_thumbs(paths, self._gen)
    def _start_search_thumbs(self, paths, gen):
        old = self._search_loader
        if old is not None:
            old.requestInterruption()
            self._retire(old)
        loader = workers.ThumbLoader(f"search:{gen}", paths)
        loader.thumb_ready.connect(self._on_search_thumb)
        loader.finished.connect(lambda l=loader: self._on_loader_done(l))
        self._search_loader = loader
        loader.start()

    def _on_loader_done(self, loader):
        if self._search_loader is loader:
            self._search_loader = None

    def _on_search_thumb(self, key, index, img):
        if key != f"search:{self._gen}":       
            return
        if img is None or img.isNull() or index >= self.result_list.count():
            return
        self.result_list.item(index).setIcon(QIcon(QPixmap.fromImage(img)))

# square icon loader
    def _load_square_icon(self,path,display_size=120):
        reader = QImageReader(path)
        reader.setAutoTransform(True)

        size = reader.size()
        if not size.isValid():
            return QIcon()
        scale=(display_size+1)/min(size.width(),size.height())
        target_w=max(1,int(size.width()*scale))
        target_h=max(1,int(size.height()*scale))

        reader.setScaledSize(QSize(target_w, target_h))
        img = reader.read()
        if img.isNull():
            return QIcon()
        side=min(img.width(),img.height())
        x=(img.width()-side)//2
        y=(img.height()-side)//2
        return QIcon(QPixmap.fromImage(img.copy(x,y,side,side)))
    
    def _start_thumb_loader(self, key, paths, listw):
        loader=workers.ThumbLoader(key,paths)
        self.loaders[key]=loader
        loader.thumb_ready.connect( 
            lambda key, index, img, lw=listw,wk=loader: self._on_thumb_ready(wk,lw, key, index, img)
        )
        loader.batch_finished.connect(
            lambda key,wk=loader: self._on_thumb_done(wk,key)
        )
        loader.start()

    def _on_thumb_ready(self,loader,listw,key,index,img):
        if self.loaders.get(key) is not loader:
            return
        if not self._check_stack_index(key):
            loader.requestInterruption()
            return
        if index >= listw.count() or img is None or img.isNull():
            return
        listw.item(index).setIcon(QIcon(QPixmap.fromImage(img)))

    def _on_thumb_done(self,loader,key):
        if self.loaders.get(key) is loader:
            del self.loaders[key]
        self._retire(loader)

    def _cancel_loader(self, key):

        loader = self.loaders.pop(key, None)
        if loader is not None:
            loader.requestInterruption()
            self._retire(loader)

    def closeEvent(self, event):
        """Stop every worker before the widgets (and their threads) go away."""
        threads = [self._search_worker, self._search_loader,
                   getattr(self, "worker", None)]
        threads += list(self._retired)
        threads += list(self.loaders.values())

        for t in threads:
            if t is not None:
                t.requestInterruption()
        for t in threads:
            if t is not None and t.isRunning():
                t.wait(3000)

        super().closeEvent(event)
   
