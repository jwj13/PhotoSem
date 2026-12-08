import sys
import os

from gui.main_window import MainWindow
from gui import qss 
from PySide6.QtWidgets import QApplication


if __name__ == "__main__":
    app = QApplication(sys.argv)
    win = MainWindow()
    app.setStyleSheet(qss.GLOBAL_QSS)
    
    win.show()
    sys.exit(app.exec())
    


