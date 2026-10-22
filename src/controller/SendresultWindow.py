import datetime

from PyQt6.QtCore import QTimer, QCoreApplication
from PyQt6.QtWidgets import (QDialog)

from src.Timesync.src.TimeClient import TimeClient
from src.controller.WindowMixin import RfidReaderMixin, ResizeFontMixin
from src.models.EntrypickupModel import EntrypickupModel
from src.models.MyJson import MyJson
from src.models.OfflineResultModel import OfflineResultModel
from src.models.SettingsModel import SettingsModel
from src.views.sendresult.sendresult import Ui_sendresultForm


class SendresultWindow(QDialog, RfidReaderMixin, ResizeFontMixin):
    ERROR_STATUS_STYLE = "font-weight: bold; color: red"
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
        self.ui.distanceLabel.setFont(font)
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
        self.ui.statusBar.setText(error)
        self.__rfid = rfid
        if self.__offline:
            if self.__rfid is not None:
                self.saveOffline(self.__rfid)
            return
        entry = None
        if self.__rfid is not None:
            entry = MyJson.loads(self.__entrypickupModel.create_entry_timestamp_from_rfid(self.__rfid))
        if EntrypickupModel.checkFormat(entry):
            self.fillFields(entry)
        # else:
        #     self.cleanFields()

    def fillFields(self, entry: dict):
        self.ui.startnumLineEdit.setText(str(entry['startnum']))
        self.ui.firstnameLineEdit.setText(entry['firstname'])
        self.ui.lastnameLineEdit.setText(entry['lastname'])
        self.ui.timestampLineEdit.setText(entry['timestamp'])

    def saveOffline(self, rfid):
        try:
            row = self.__offlineResultModel.append(rfid, datetime.datetime.now())
        except OSError as e:
            self.ui.statusBar.setStyleSheet(self.ERROR_STATUS_STYLE)
            self.ui.statusBar.setText(QCoreApplication.translate("Form", "Offline save failed: %s") % e)
            return
        self.__offline_saved_count += 1
        self.ui.startnumLineEdit.clear()
        self.ui.firstnameLineEdit.clear()
        self.ui.lastnameLineEdit.clear()
        self.ui.rfidLineEdit.setText(row['rfid'])
        self.ui.timestampLineEdit.setText(row['timestamp'])
        self.ui.statusBar.setStyleSheet("")
        self.ui.statusBar.setText(QCoreApplication.translate("Form", "Offline saved: %s (%d rows)")
                                  % (self.__offlineResultModel.file_name, self.__offline_saved_count))

    def closeEvent(self, event):
        self.__closing = True
        self.timer.stop()
        if self.__read_worker is not None and self.__read_worker.isRunning():
            self.__read_worker.wait(6000)
        self.parent().show()
        self.close()
