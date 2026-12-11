import datetime

from PyQt6.QtCore import QTimer, QCoreApplication
from PyQt6.QtWidgets import (QDialog)

from src.Timesync.src.TimeClient import TimeClient
from src.controller.WindowMixin import CloseOnEscapeMixin, RfidReaderMixin, ResizeFontMixin
from src.models.EntrypickupModel import EntrypickupModel
from src.models.MyJson import MyJson
from src.models.OfflineResultModel import OfflineResultModel
from src.models.SettingsModel import SettingsModel
from src.views.sendresult.sendresult import Ui_sendresultForm


class SendresultWindow(CloseOnEscapeMixin, QDialog, RfidReaderMixin, ResizeFontMixin):
    ERROR_STATUS_STYLE = "font-weight: bold; color: red"
    WARNING_STATUS_STYLE = "font-weight: bold; color: #b58900"
    OFFLINE_TITLE_STYLE = "QGroupBox::title { color: red; font-weight: bold }"
    SYNC_TIME_FORMAT = '%Y-%m-%d %H:%M:%S'

    def __init__(self, parent=None):
        super(SendresultWindow, self).__init__(parent)
        self.ui = Ui_sendresultForm()
        self.ui.setupUi(self)
        self.__rfid = None
        self.__reading_rfid = False
        self.__read_worker = None
        self.__closing = False
        self.__entrypickupModel = EntrypickupModel()
        self.__settings = SettingsModel()
        self.__offline = self.__settings.get_result_send_mode() == SettingsModel.RESULT_SEND_MODE_OFFLINE
        self.__offlineResultModel = OfflineResultModel(self.__settings.get_offline_result_file())
        self.__offline_saved_count = 0
        self.__failed_send_count = 0
        # az utolsó leolvasás eredménye (pl. fájlírási hiba): az üres olvasások ne töröljék
        self.__result_status = ("", "")
        self.initMode()
        self.connectSignalsSlots()
        self.initResize()
        self.initTimer()
        self.maximizeWindow()

    def initMode(self):
        self.ui.rfidLabel.setVisible(self.__offline)
        self.ui.rfidLineEdit.setVisible(self.__offline)
        if not self.__offline:
            return
        title = QCoreApplication.translate("Form", "OFFLINE mode, results are saved to file only") + " — " \
            + self.lastTimesyncText()
        self.setWindowTitle(title)
        self.ui.resultGroupBox.setTitle(title)
        self.ui.resultGroupBox.setStyleSheet(self.OFFLINE_TITLE_STYLE)

    @staticmethod
    def lastTimesyncText():
        if TimeClient.last_synced_at is None:
            return QCoreApplication.translate("Form", "The clock is not synchronized")
        return QCoreApplication.translate("Form", "Last clock sync: %s") \
            % TimeClient.last_synced_at.strftime(SendresultWindow.SYNC_TIME_FORMAT)

    def connectSignalsSlots(self):
        self.ui.closePushButton.clicked.connect(self.close)

    def initTimer(self):
        self.timer = QTimer()
        self.timer.timeout.connect(self.scanrfid)

        self.timer.start(self.__settings.get_chipcontroll_interval())

    def maximizeWindow(self):
        if self.__settings.get_auto_maximize_opening_window():
            self.showMaximized()

    def resizeText(self, event):
        font = self._resizeFont()
        self.ui.startnumLineEdit.setFont(font)
        self.ui.startNumLabel.setFont(font)
        self.ui.firstnameLabel.setFont(font)
        self.ui.firstnameLineEdit.setFont(font)
        self.ui.lastnameLabel.setFont(font)
        self.ui.lastnameLineEdit.setFont(font)
        self.ui.timestampLineEdit.setFont(font)
        self.ui.timestampLabel.setFont(font)
        self.ui.rfidLineEdit.setFont(font)
        self.ui.rfidLabel.setFont(font)
        self.ui.statusBar.setFont(font)
        self.ui.closePushButton.setFont(self._resizeCloseButtonFont())

    def initResize(self):
        if self.__settings.get_auto_resize_window():
            self.ui.startnumLineEdit.resizeEvent = self.resizeText
            self.ui.startNumLabel.resizeEvent = self.resizeText
            self.ui.firstnameLabel.resizeEvent = self.resizeText
            self.ui.firstnameLineEdit.resizeEvent = self.resizeText
            self.ui.lastnameLineEdit.resizeEvent = self.resizeText
            self.ui.lastnameLabel.resizeEvent = self.resizeText
            self.ui.statusBar.resizeEvent = self.resizeText
            self.ui.timestampLineEdit.resizeEvent = self.resizeText
            self.ui.timestampLabel.resizeEvent = self.resizeText
            self.ui.rfidLineEdit.resizeEvent = self.resizeText
            self.ui.rfidLabel.resizeEvent = self.resizeText
            self.ui.closePushButton.resizeEvent = self.resizeText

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
        self.__rfid = rfid
        if self.__rfid is None:
            if error is not None:
                self.setStatus("", error)
            else:
                self.setStatus(*self.__result_status)
            return
        self.setResultStatus("", "")
        # előbb a fájlba, hogy szakadó hálózatnál is utólag feltölthető legyen
        row = self.saveToFile(self.__rfid)
        if not self.__offline:
            self.sendOnline(self.__rfid, row)

    def fillFields(self, entry: dict):
        self.ui.startnumLineEdit.setText(str(entry['startnum']))
        self.ui.firstnameLineEdit.setText(entry['firstname'])
        self.ui.lastnameLineEdit.setText(entry['lastname'])
        self.ui.timestampLineEdit.setText(entry['timestamp'])

    def setStatus(self, style, text):
        self.ui.statusBar.setStyleSheet(style)
        self.ui.statusBar.setText(text)

    def setResultStatus(self, style, text):
        self.__result_status = (style, text)
        self.setStatus(style, text)

    def saveToFile(self, rfid):
        read_at = datetime.datetime.now()
        try:
            row = self.__offlineResultModel.append(rfid, read_at)
        except OSError as e:
            self.setResultStatus(self.ERROR_STATUS_STYLE,
                                 QCoreApplication.translate("Form", "Saving to file failed: %s") % e)
            return None
        if self.__offline:
            self.showOfflineSaved(row, self.__offlineResultModel.daily_file_name(read_at))
        return row

    def showOfflineSaved(self, row, file_name):
        self.__offline_saved_count += 1
        self.ui.startnumLineEdit.clear()
        self.ui.firstnameLineEdit.clear()
        self.ui.lastnameLineEdit.clear()
        self.ui.rfidLineEdit.setText(row['rfid'])
        self.ui.timestampLineEdit.setText(row['timestamp'])
        self.setResultStatus("", QCoreApplication.translate("Form", "Offline saved: %s (%d rows)")
                             % (file_name, self.__offline_saved_count))

    def sendOnline(self, rfid, row):
        event_uuid = None if row is None else row['event_uuid']
        entry = MyJson.loads(self.__entrypickupModel.create_entry_timestamp_from_rfid(rfid, event_uuid))
        if entry is None:
            self.__failed_send_count += 1
            # a fájlírási hiba a súlyosabb, azt nem írjuk felül
            if row is not None:
                self.setResultStatus(self.WARNING_STATUS_STYLE,
                                     QCoreApplication.translate("Form",
                                                                "Server not reachable, saved to file (%d failed)")
                                     % self.__failed_send_count)
            return
        if EntrypickupModel.checkFormat(entry):
            self.fillFields(entry)
            return
        # ismeretlen chip: a szerver rögzíti az olvasást, de nevező nélkül ("Not exists entry"),
        # ne maradjon kint az előző futó
        self.cleanFields()
        if row is not None:
            self.setResultStatus(self.WARNING_STATUS_STYLE, entry.get('message', ''))

    def cleanFields(self):
        self.ui.startnumLineEdit.clear()
        self.ui.firstnameLineEdit.clear()
        self.ui.lastnameLineEdit.clear()
        self.ui.timestampLineEdit.clear()

    def closeEvent(self, event):
        self.__closing = True
        self.timer.stop()
        if self.__read_worker is not None and self.__read_worker.isRunning():
            self.__read_worker.wait(6000)
        self.parent().show()
        self.close()
