from PySide6.QtCore import QThread, Signal ,QSize
import core.photo_controller as photo_controller
from core.utils import  load_image_paths
import numpy as np
import time

class ClusterWorker(QThread):
    progress = Signal(int, str)
    result_ready  = Signal(object, object,str)
    failed = Signal(str)
    def __init__(self,  paths, force_retrain=False,read_only=False):
        super().__init__()
        self.paths=paths
        self.force_retrain=force_retrain
        self.read_only=read_only
        if not read_only :
            self.msg_map = {
                "Too few images to cluster":               self.tr("Too few images to cluster"),
                "Computing image hashes":                  self.tr("Computing image hashes"),
                "Extracting image features {0}/{1}":       self.tr("Extracting image features {0}/{1}"),
                "Loading existing data from database":     self.tr("Loading existing data from database"),
                "Start extracting image features":         self.tr("Start extracting image features"),
                "Saving image features":                   self.tr("Saving image features"),
                "Loading model":                           self.tr("Loading model"),
                "Computing with existing model":           self.tr("Computing with existing model"),
                "Saving computed results":                 self.tr("Saving computed results"),
                "Performing UMAP dimensionality reduction": self.tr("Performing UMAP dimensionality reduction"),
                "Clustering with HDBSCAN":                 self.tr("Clustering with HDBSCAN"),
                "Saving results":                          self.tr("Saving results"),
                "Done":                                    self.tr("Done"),
            }

    def run(self):
        if (self.read_only):
            photo_paths,labels,f1_tiem=photo_controller.get_last_label()
            if photo_paths:
                self.result_ready.emit(np.array(photo_paths), labels,f1_tiem)
            return
        
        t1 = time.time()
        def progress_cb(percent: int, msg: str,*args):
            text=self.msg_map.get(msg,msg)
            if args:
                text=text.format(*args)
            self.progress.emit(percent, text)
        photo_paths=[]
        for f in self.paths:
            load_image_paths(f,photo_paths)

        labels,f1_tiem= photo_controller.analyze(
                photo_paths,
                progress_callback=lambda p, m: self.progress.emit(p, m),
                cancel_callback=self.isInterruptionRequested,
            )
        t2 = time.time()
        print(f"Duration: {t2-t1:.2f}s")
        if labels is None:
            self.progress.emit(100, "Canceled")
            return
        progress_cb(100,"Done")
        self.result_ready.emit(np.array(photo_paths), labels,f1_tiem)

from PySide6.QtGui import QImageReader,QImage
class ThumbLoader(QThread):

    thumb_ready=Signal(str,int,object)
    batch_finished= Signal(object)
    def __init__(self, key,paths,side=120,parent=None):
        super().__init__(parent)
        self.key=key
        self.paths=paths
        self.side=side
        self.seg_done=None
    def run(self):
        for i,path in enumerate(self.paths):
            if self.isInterruptionRequested():
                break
            img=self._load(path,self.side)
            self.thumb_ready.emit(self.key,i,img)
            QThread.msleep(2)
        self.batch_finished.emit(self.key)

    @staticmethod
    def _load(path,side):
        reader = QImageReader(path)
        reader.setAutoTransform(True)

        size = reader.size()
        if not size.isValid():
            return QImage()
        scale=(side+1)/min(size.width(),size.height())
        target_w=max(1,int(size.width()*scale))
        target_h=max(1,int(size.height()*scale))

        reader.setScaledSize(QSize(target_w, target_h))
        img = reader.read()
        if img.isNull():
            return QImage()
        side=min(img.width(),img.height())
        x=(img.width()-side)//2
        y=(img.height()-side)//2
        return img.copy(x,y,side,side)



class SearchWorker(QThread):
    done   = Signal(int, object, object)     # gen, paths, scores
    failed = Signal(str)

    def __init__(self, text, gen, size=120):
        super().__init__()
        self.text = text
        self.gen = gen
        self.size = size

    def run(self):
        try:
            s=time.time()
            hits = photo_controller.search_by_text(self.text, k=self.size)
            paths = photo_controller.hash_to_path([h for h, _ in hits])
            self.done.emit(self.gen, paths, [s for _, s in hits])
            e=time.time()
            print(f"SearchWorker done in {(e-s)*1000:.2f}ms")
        except Exception as e:
            self.failed.emit(str(e))


class WarmupWorker(QThread):
    done = Signal(str)

    def run(self):
        try:
            photo_controller._search_matrix()      # 34 MB 特征
            photo_controller.extractor.clip         # 触发 CLIP 加载
            self.done.emit(self.tr("Search index ready"))
        except Exception as e:
            self.done.emit(self.tr("Warmup failed: {0}").format(e))