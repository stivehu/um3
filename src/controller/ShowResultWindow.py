from time import monotonic

from PyQt6.QtCore import QEvent, Qt, QTimer, QUrl
from PyQt6.QtWidgets import QApplication, QDialog, QWidget

from src.controller.WindowMixin import RfidReaderMixin, ResizeFontMixin
from src.models.ResultModel import ResultModel
from src.models.SettingsModel import SettingsModel
from src.views.showresult.showresult import Ui_Form


MS_PER_SECOND = 1000


class ShowResultWindow(QDialog, RfidReaderMixin, ResizeFontMixin):
    def __init__(self, parent=None):
        super(ShowResultWindow, self).__init__(parent)
        self.ui = Ui_Form()
        self.ui.setupUi(self)
        self.__shown_rfid = None
        self.__shown_since = None
        self.__blocked_rfid = None
        self.__blocked_until = None
        self.__reading_rfid = False
        self.__read_worker = None
        self.__closing = False
        self.__resultModel = ResultModel()
        self.__settings = SettingsModel()
        self.connectSignalsSlots()
        self.initResize()
        self.initTimer()
        self.maximizeWindow()
        self.showResultList()

    def connectSignalsSlots(self):
        self.ui.closePushButton.clicked.connect(self.close)
        self.ui.fullScreenPushButton.toggled.connect(self.setFullScreen)

    def setFullScreen(self, enabled):
        self.ui.fullScreenPushButton.setVisible(not enabled)
        self.ui.closePushButton.setVisible(not enabled)
        if enabled:
            QApplication.instance().installEventFilter(self)
            self.setWindowState(self.windowState() | Qt.WindowState.WindowFullScreen)
        else:
            QApplication.instance().removeEventFilter(self)
            self.setWindowState(self.windowState() & ~Qt.WindowState.WindowFullScreen)

    # a QWebEngineView a saját gyerek widgetjének adja az egéreseményeket, ezért alkalmazásszinten
    # figyeljük a dupla kattintást
    def eventFilter(self, obj, event):
        if event.type() == QEvent.Type.MouseButtonDblClick and self.__isOwnWidget(obj):
            self.ui.fullScreenPushButton.setChecked(False)
            return True
        return super().eventFilter(obj, event)

    def __isOwnWidget(self, obj):
        return isinstance(obj, QWidget) and (obj is self or self.isAncestorOf(obj))

    def initTimer(self):
        self.timer = QTimer()
        self.timer.timeout.connect(self.scanrfid)
        self.timer.start(self.__settings.get_chipcontroll_interval())

    def maximizeWindow(self):
        if self.__settings.get_auto_maximize_opening_window() == True:
            self.showMaximized()

    def resizeText(self, event):
        font = self._resizeFont()
        self.ui.statusBar.setFont(font)
        self.ui.closePushButton.setFont(font)
        self.ui.fullScreenPushButton.setFont(font)

    def initResize(self):
        if self.__settings.get_auto_resize_window():
            self.ui.statusBar.resizeEvent = self.resizeText
            self.ui.closePushButton.resizeEvent = self.resizeText
            self.ui.fullScreenPushButton.resizeEvent = self.resizeText

    def scanrfid(self):
        if self.__reading_rfid:
            return
        self.__reading_rfid = True
        self.__read_worker = self._readTidAsync(self.__settings.get_comm_port(), self.__onRfidRead)

    def __onRfidRead(self, rfid, error):
        self.__reading_rfid = False
        self.__read_worker = None
        if self.__closing:
            return
        self.ui.statusBar.setText(error)
        self.handleRfid(rfid)

    def handleRfid(self, rfid):
        now = monotonic()
        if rfid is None:
            if self.__shown_rfid is not None and self.__shownFor(now) >= self.__minDisplaySeconds():
                self.showResultList()
            return
        if rfid == self.__blocked_rfid and now < self.__blocked_until:
            return
        if rfid != self.__shown_rfid:
            self.showScoreboard(rfid)
            return
        shown_for = self.__shownFor(now)
        if shown_for >= self.__maxDisplaySeconds():
            self.__blocked_rfid = rfid
            self.__blocked_until = now + shown_for
            self.showResultList()

    def __shownFor(self, now):
        return now - self.__shown_since

    def __minDisplaySeconds(self):
        return self.__settings.get_chipcontroll_wait_after_read() / MS_PER_SECOND

    def __maxDisplaySeconds(self):
        return self.__settings.get_show_result_max_display_time() / MS_PER_SECOND

    def showResultList(self):
        self.__shown_rfid = None
        self.__shown_since = None
        self.ui.webView.setUrl(QUrl(self.__resultModel.get_result_url()))

    def showScoreboard(self, rfid):
        self.__shown_rfid = rfid
        self.__shown_since = monotonic()
        self.ui.webView.setUrl(QUrl(self.__resultModel.get_scoreboard_url(rfid)))

    def closeEvent(self, event):
        self.__closing = True
        QApplication.instance().removeEventFilter(self)
        self.timer.stop()
        if self.__read_worker is not None and self.__read_worker.isRunning():
            self.__read_worker.wait(6000)
        self.parent().show()
        self.close()
