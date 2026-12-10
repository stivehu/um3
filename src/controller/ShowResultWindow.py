from time import monotonic

from PyQt6 import sip
from PyQt6.QtCore import QEvent, Qt, QThread, QTimer, pyqtSignal
from PyQt6.QtGui import QBrush, QColor, QFontMetrics
from PyQt6.QtWidgets import QApplication, QDialog, QHeaderView, QTableWidgetItem, QWidget

from src.controller.WindowMixin import RfidReaderMixin, ResizeFontMixin
from src.models.ResultModel import ResultModel, result_row_cells, scoreboard_detail_text
from src.models.SettingsModel import SettingsModel
from src.views.showresult.showresult import Ui_Form


MS_PER_SECOND = 1000
RESULT_COLUMNS = ['Absz', 'Kcs. hely', 'Kcs', 'Rajtszám', 'Név', 'Össz idő', 'Táv']
NAME_COLUMN = 4
NO_RESULT_TEXT = 'Nincs megjeleníthető eredmény'
# a lista folyamatosan, pixelenként gördül; a beolvasott futóhoz gyorsabban, majd megáll
SCROLL_TICK_MS = 40
SCROLL_STEP_PX = 2
SEEK_STEP_PX = 24
# ennél messzebbi futóhoz előbb ugrik, csak az utolsó képernyőnyit gördíti
SEEK_JUMP_SCREENS = 1
# a lista végén ennyit áll, majd frissít és elölről kezdi
END_PAUSE_MS = 5000
# a chip levétele után ennyi idővel gördül tovább a lista
RESUME_AFTER_REMOVAL_SECONDS = 3.0
VISIBLE_ROWS = 15
MIN_ROW_HEIGHT = 20
ROW_FONT_RATIO = 0.55
HEADER_BRUSH = QBrush(QColor('#4CAF50'))
HEADER_TEXT_BRUSH = QBrush(QColor('white'))
HIGHLIGHT_BRUSH = QBrush(QColor('#FFE082'))
FETCH_WAIT_ON_CLOSE_MS = 6000
MIN_DETAIL_POINT_SIZE = 8

# a futó lekérdezéseket az ablaktól függetlenül életben tartjuk: ha a főablakkal együtt az ablak is
# törlődik, a még futó QThread megsemmisítése ("Destroyed while thread is still running") abort()-tal állna le
_running_fetch_workers = []


class ResultFetchWorker(QThread):
    """Egy ResultModel-lekérdezést futtat háttérszálon, hogy a lassú vagy elérhetetlen
    timing szerver ne fagyassza le a kijelzőt."""
    fetched = pyqtSignal(object, object)

    def __init__(self, fetch, parent=None):
        super().__init__(parent)
        self.__fetch = fetch

    def run(self):
        data, error = self.__fetch()
        self.fetched.emit(data, error)


class ShowResultWindow(QDialog, RfidReaderMixin, ResizeFontMixin):
    def __init__(self, parent=None):
        super(ShowResultWindow, self).__init__(parent)
        self.ui = Ui_Form()
        self.ui.setupUi(self)
        self.__detail_point_size = self.ui.detailLabel.font().pointSize()
        self.__shown_rfid = None
        self.__shown_since = None
        self.__removed_since = None
        self.__blocked_rfid = None
        self.__blocked_until = None
        self.__reading_rfid = False
        self.__read_worker = None
        self.__fetching_board = False
        self.__board = None
        self.__row_by_runner = {}
        self.__distance_by_row = []
        self.__runner = None
        self.__highlighted_row = None
        self.__seek_value = None
        self.__holding = False
        self.__closing = False
        self.__resultModel = ResultModel()
        self.__settings = SettingsModel()
        self.initResultTable()
        self.connectSignalsSlots()
        self.initResize()
        self.initTimer()
        self.maximizeWindow()
        self.__refreshBoard()

    @property
    def focused_rfid(self):
        return self.__shown_rfid

    def isHolding(self):
        return self.__holding

    def highlightedRow(self):
        return self.__highlighted_row

    def initResultTable(self):
        table = self.ui.resultTable
        table.setColumnCount(len(RESULT_COLUMNS))
        table.setHorizontalHeaderLabels(RESULT_COLUMNS)
        header = table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(NAME_COLUMN, QHeaderView.ResizeMode.Stretch)
        table.verticalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Fixed)
        table.verticalHeader().setMinimumSectionSize(MIN_ROW_HEIGHT)
        table.verticalScrollBar().valueChanged.connect(self.__updateDistanceLabel)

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

    # a táblázat a saját viewportjának adja az egéreseményeket, ezért alkalmazásszinten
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
        self.scrollTimer = QTimer()
        self.scrollTimer.timeout.connect(self.scrollStep)
        self.endPauseTimer = QTimer()
        self.endPauseTimer.setSingleShot(True)
        self.endPauseTimer.timeout.connect(self.__restartList)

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

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.__resizeRows()
        self.__fitDetailFont()

    # a sorok magassága és betűmérete a kijelzőhöz igazodik: VISIBLE_ROWS sor fér ki egyszerre
    def __resizeRows(self):
        table = self.ui.resultTable
        row_height = max(MIN_ROW_HEIGHT, table.viewport().height() // VISIBLE_ROWS)
        font = table.font()
        font.setPixelSize(max(1, int(row_height * ROW_FONT_RATIO)))
        table.setFont(font)
        table.verticalHeader().setDefaultSectionSize(row_height)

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
            if self.__shown_rfid is None:
                return
            if self.__removed_since is None:
                self.__removed_since = now
            elif now - self.__removed_since >= RESUME_AFTER_REMOVAL_SECONDS:
                self.resumeScrolling()
            return
        if rfid == self.__blocked_rfid and now < self.__blocked_until:
            return
        if rfid != self.__shown_rfid:
            self.showRunner(rfid)
            return
        self.__removed_since = None
        shown_for = now - self.__shown_since
        if shown_for >= self.__maxDisplaySeconds():
            self.__blocked_rfid = rfid
            self.__blocked_until = now + shown_for
            self.resumeScrolling()

    def __maxDisplaySeconds(self):
        return self.__settings.get_show_result_max_display_time() / MS_PER_SECOND

    # a lista tovább gördül, amíg a futó adatai megérkeznek, utána odagördül hozzá és megáll
    def showRunner(self, rfid):
        self.__shown_rfid = rfid
        self.__shown_since = monotonic()
        self.__removed_since = None
        self.__clearRunner()
        self.__startScrolling()
        self.__fetchAsync(lambda: self.__resultModel.fetch_scoreboard(rfid),
                          lambda data, error: self.__onScoreboardFetched(rfid, data, error))

    def resumeScrolling(self):
        self.__shown_rfid = None
        self.__shown_since = None
        self.__removed_since = None
        self.__clearRunner()
        self.__startScrolling()

    def __clearRunner(self):
        self.__runner = None
        self.__seek_value = None
        self.__holding = False
        self.__setHighlight(None)
        self.__setDetailText('')

    def __startScrolling(self):
        self.endPauseTimer.stop()
        self.scrollTimer.start(SCROLL_TICK_MS)

    def __hold(self):
        self.__holding = True
        self.__seek_value = None
        self.scrollTimer.stop()
        self.endPauseTimer.stop()

    def scrollStep(self):
        if self.__holding:
            return
        scroll_bar = self.ui.resultTable.verticalScrollBar()
        if self.__seek_value is not None:
            # átméretezéskor a sormagasság és a görgetési tartomány is változik
            self.__seek_value = self.__centeredScrollValue(self.__highlighted_row)
            distance = self.__seek_value - scroll_bar.value()
            jump_limit = self.ui.resultTable.viewport().height() * SEEK_JUMP_SCREENS
            if abs(distance) > jump_limit:
                scroll_bar.setValue(self.__seek_value - (jump_limit if distance > 0 else -jump_limit))
                return
            if abs(distance) <= SEEK_STEP_PX:
                scroll_bar.setValue(self.__seek_value)
                self.__hold()
                return
            scroll_bar.setValue(scroll_bar.value() + (SEEK_STEP_PX if distance > 0 else -SEEK_STEP_PX))
            return
        if scroll_bar.value() >= scroll_bar.maximum():
            self.scrollTimer.stop()
            self.endPauseTimer.start(END_PAUSE_MS)
            return
        scroll_bar.setValue(scroll_bar.value() + SCROLL_STEP_PX)

    def __restartList(self):
        if self.__closing or self.__runner is not None:
            return
        self.__refreshBoard()

    def __refreshBoard(self):
        if self.__fetching_board:
            return
        self.__fetching_board = True
        self.__fetchAsync(self.__resultModel.fetch_result_board, self.__onBoardFetched)

    def __onBoardFetched(self, board, error):
        self.__fetching_board = False
        if board is None:
            self.ui.statusBar.setText(error)
            if self.__board is None:
                self.ui.eventLabel.setText(error)
        else:
            self.__board = board
            self.__renderBoard()
        if self.__runner is not None:
            self.__focusRunner()
            return
        if self.__shown_rfid is None:
            self.ui.resultTable.verticalScrollBar().setValue(0)
            self.__startScrolling()

    def __visibleDistances(self):
        return [distance for distance in self.__board['distances'] if distance['rows']]

    def __renderBoard(self):
        table = self.ui.resultTable
        self.__highlighted_row = None
        self.__row_by_runner = {}
        self.__distance_by_row = []
        table.setRowCount(0)
        self.ui.eventLabel.setText(self.__board.get('eventName') or '')
        distances = self.__visibleDistances()
        if not distances:
            self.__addSpanningRow(NO_RESULT_TEXT, '')
        for distance in distances:
            self.__addSpanningRow(distance['name'], distance['name'])
            for position, row in enumerate(distance['rows'], start=1):
                self.__addRunnerRow(distance['name'], row, position)
        self.__resizeRows()
        self.__updateDistanceLabel()

    # a futam fejléce kigördül, ezért a legfelső látható sor futamát a tábla fölött is kiírjuk
    def __updateDistanceLabel(self):
        top_row = self.ui.resultTable.rowAt(0)
        if 0 <= top_row < len(self.__distance_by_row):
            self.ui.distanceLabel.setText(self.__distance_by_row[top_row])
        else:
            self.ui.distanceLabel.setText('')

    def __addSpanningRow(self, text, distance_name):
        table = self.ui.resultTable
        row_index = table.rowCount()
        table.insertRow(row_index)
        item = QTableWidgetItem(text)
        font = item.font()
        font.setBold(True)
        item.setFont(font)
        item.setBackground(HEADER_BRUSH)
        item.setForeground(HEADER_TEXT_BRUSH)
        table.setItem(row_index, 0, item)
        table.setSpan(row_index, 0, 1, len(RESULT_COLUMNS))
        self.__distance_by_row.append(distance_name)

    def __addRunnerRow(self, distance_name, row, position):
        table = self.ui.resultTable
        row_index = table.rowCount()
        table.insertRow(row_index)
        for column, text in enumerate(result_row_cells(row, position)):
            table.setItem(row_index, column, QTableWidgetItem(text))
        if row.get('team'):
            table.item(row_index, NAME_COLUMN).setToolTip(row.get('firstname') or '')
        self.__row_by_runner[(distance_name, str(row.get('startnum')))] = row_index
        self.__distance_by_row.append(distance_name)

    def __onScoreboardFetched(self, rfid, data, error):
        if rfid != self.__shown_rfid:
            return
        if data is None:
            self.__setDetailText(error)
            self.__hold()
            return
        self.__runner = data
        self.__setDetailText(scoreboard_detail_text(data))
        self.__focusRunner()

    def __focusRunner(self):
        row = self.__row_by_runner.get((self.__runner.get('distanceName'), str(self.__runner.get('startnum'))))
        self.__setHighlight(row)
        if row is None:
            self.__hold()
            return
        self.__holding = False
        self.__seek_value = self.__centeredScrollValue(row)
        self.__startScrolling()

    def __setDetailText(self, text):
        self.ui.detailLabel.setText(text)
        self.__fitDetailFont()

    # a hosszú helyezés-sor nagy betűvel kilógna az ablakból: addig kicsinyít, amíg a tábla szélességébe fér
    def __fitDetailFont(self):
        label = self.ui.detailLabel
        lines = label.text().split('\n')
        available = self.ui.resultTable.width()
        font = label.font()
        font.setPointSize(self.__detail_point_size)
        while font.pointSize() > MIN_DETAIL_POINT_SIZE and \
                max(QFontMetrics(font).horizontalAdvance(line) for line in lines) > available:
            font.setPointSize(font.pointSize() - 1)
        label.setFont(font)

    def __centeredScrollValue(self, row):
        table = self.ui.resultTable
        scroll_bar = table.verticalScrollBar()
        row_top = table.rowViewportPosition(row) + scroll_bar.value()
        value = row_top - (table.viewport().height() - table.rowHeight(row)) // 2
        return max(scroll_bar.minimum(), min(scroll_bar.maximum(), value))

    def __setHighlight(self, row):
        if self.__highlighted_row is not None:
            self.__paintRow(self.__highlighted_row, QBrush())
        self.__highlighted_row = row
        if row is not None:
            self.__paintRow(row, HIGHLIGHT_BRUSH)

    def __paintRow(self, row, brush):
        table = self.ui.resultTable
        for column in range(table.columnCount()):
            item = table.item(row, column)
            if item is not None:
                item.setBackground(brush)

    def __fetchAsync(self, fetch, on_fetched):
        worker = ResultFetchWorker(fetch)
        _running_fetch_workers.append(worker)

        def _unregister():
            if worker in _running_fetch_workers:
                _running_fetch_workers.remove(worker)

        # a főablakkal együtt (closeEvent nélkül) törölt ablakhoz is megérkezhet a válasz
        def _on_fetched(data, error):
            if not self.__closing and not sip.isdeleted(self):
                on_fetched(data, error)

        worker.fetched.connect(_on_fetched)
        worker.finished.connect(_unregister)
        worker.finished.connect(worker.deleteLater)
        worker.start()

    # Esc-re a QDialog csak elrejtené az ablakot, az időzítők a háttérben futnának tovább
    def reject(self):
        self.close()

    def closeEvent(self, event):
        self.__closing = True
        QApplication.instance().removeEventFilter(self)
        self.timer.stop()
        self.scrollTimer.stop()
        self.endPauseTimer.stop()
        if self.__read_worker is not None and self.__read_worker.isRunning():
            self.__read_worker.wait(6000)
        for worker in list(_running_fetch_workers):
            worker.wait(FETCH_WAIT_ON_CLOSE_MS)
        self.parent().show()
        self.close()
