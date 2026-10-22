from PyQt6.QtCore import QTimer
from PyQt6.QtWidgets import (QDialog)

from src.controller.WindowMixin import RfidReaderMixin, ResizeFontMixin
from src.models.EntrypickupModel import EntrypickupModel
from src.models.MyJson import MyJson
from src.models.SettingsModel import SettingsModel
from src.views.sendresult.sendresult import Ui_sendresultForm


class SendresultWindow(QDialog, RfidReaderMixin, ResizeFontMixin):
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
        self.connectSignalsSlots()
        self.initResize()
        self.initTimer()
        self.maximizeWindow()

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

    def closeEvent(self, event):
        self.__closing = True
        self.timer.stop()
        if self.__read_worker is not None and self.__read_worker.isRunning():
            self.__read_worker.wait(6000)
        self.parent().show()
        self.close()
