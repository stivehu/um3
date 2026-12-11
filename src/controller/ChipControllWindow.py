from PyQt6.QtCore import QTimer
from PyQt6.QtWidgets import (QDialog)

from src.controller.WindowMixin import CloseOnEscapeMixin, RfidReaderMixin, ResizeFontMixin
from src.models.EntrypickupModel import EntrypickupModel
from src.models.MyJson import MyJson
from src.models.SettingsModel import SettingsModel
from src.views.chipcontroll.chipcontroll import Ui_Form


class ChipControllWindow(CloseOnEscapeMixin, QDialog, RfidReaderMixin, ResizeFontMixin):
    def __init__(self, parent=None):
        super(ChipControllWindow, self).__init__(parent)
        self.ui = Ui_Form()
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
        if self.__settings.get_auto_maximize_opening_window() == True:
            self.showMaximized()

    def resizeText(self, event):
        font = self._resizeFont()
        self.ui.startnumLineEdit.setFont(font)
        self.ui.genderLabel.setFont(font)
        self.ui.startNumLabel.setFont(font)
        self.ui.firstnameLabel.setFont(font)
        self.ui.firstnameLineEdit.setFont(font)
        self.ui.agegroupLineEdit.setFont(font)
        self.ui.lastnameLineEdit.setFont(font)
        self.ui.genderLineEdit.setFont(font)
        self.ui.pickedupLabel.setFont(font)
        self.ui.pickedupLineEdit.setFont(font)
        self.ui.lastnameLabel.setFont(font)
        self.ui.distanceLabel.setFont(font)
        self.ui.distanceLineEdit.setFont(font)
        self.ui.agegroupLabel.setFont(font)
        self.ui.statusBar.setFont(font)
        self.ui.closePushButton.setFont(self._resizeCloseButtonFont())

    def initResize(self):
        if self.__settings.get_auto_resize_window():
            self.ui.startnumLineEdit.resizeEvent = self.resizeText
            self.ui.genderLabel.resizeEvent = self.resizeText
            self.ui.startNumLabel.resizeEvent = self.resizeText
            self.ui.firstnameLabel.resizeEvent = self.resizeText
            self.ui.firstnameLineEdit.resizeEvent = self.resizeText
            self.ui.agegroupLineEdit.resizeEvent = self.resizeText
            self.ui.lastnameLineEdit.resizeEvent = self.resizeText
            self.ui.genderLineEdit.resizeEvent = self.resizeText
            self.ui.pickedupLabel.resizeEvent = self.resizeText
            self.ui.pickedupLineEdit.resizeEvent = self.resizeText
            self.ui.lastnameLabel.resizeEvent = self.resizeText
            self.ui.distanceLabel.resizeEvent = self.resizeText
            self.ui.distanceLineEdit.resizeEvent = self.resizeText
            self.ui.agegroupLabel.resizeEvent = self.resizeText
            self.ui.statusBar.resizeEvent = self.resizeText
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
        if error is not None:
            self.ui.statusBar.setText(error)
        else:
            self.ui.statusBar.setText(None)
        self.__rfid = rfid
        entry = None
        if self.__rfid is not None:
            entry = MyJson.loads(self.__entrypickupModel.get_entry_from_rfid(self.__rfid))
            if self.__entrypickupModel.error:
                self.ui.statusBar.setText(self.__entrypickupModel.error)
        if EntrypickupModel.checkFormat(entry):
            self.fillFields(entry)
        else:
            self.cleanFields()

    def fillFields(self, entry: dict):
        self.ui.distanceLineEdit.setText(entry['distance'])
        self.ui.startnumLineEdit.setText(str(entry['startnum']))
        self.ui.firstnameLineEdit.setText(entry['firstname'])
        self.ui.lastnameLineEdit.setText(entry['lastname'])
        self.ui.genderLineEdit.setText(entry['gender'])
        self.ui.agegroupLineEdit.setText(entry['agegroup'])
        self.ui.pickedupLineEdit.setText(entry['pickedupstate'])
        if str(entry['pickedUp']) == 'True':
            self.ui.distanceLineEdit.parent().setStyleSheet(None)
        else:
            self.ui.distanceLineEdit.parent().setStyleSheet('background-color: rgb(239, 41, 41);')  # piros
        self.timer.stop()
        self.timer.singleShot(self.__settings.get_chipcontroll_wait_after_read(), self.restore_timer)

    def restore_timer(self):
        # az olvasás utáni szünet a bezárás után is lejárhat: a bezárt ablak ne olvasson tovább
        if self.__closing:
            return
        self.timer.stop()
        self.timer.start(self.__settings.get_chipcontroll_interval())

    def cleanFields(self):
        self.ui.startnumLineEdit.setText(None)
        self.ui.distanceLineEdit.setText(None)
        self.ui.firstnameLineEdit.setText(None)
        self.ui.lastnameLineEdit.setText(None)
        self.ui.genderLineEdit.setText(None)
        self.ui.agegroupLineEdit.setText(None)
        self.ui.pickedupLineEdit.setText(None)
        self.ui.distanceLineEdit.parent().setStyleSheet(None)

    def closeEvent(self, event):
        self.__closing = True
        self.timer.stop()
        if self.__read_worker is not None and self.__read_worker.isRunning():
            self.__read_worker.wait(6000)
        self.parent().show()
        self.close()
