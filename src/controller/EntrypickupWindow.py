from PyQt6.QtGui import QFont, QFontMetrics
from PyQt6.QtWidgets import QDialog

from src.controller.WindowMixin import CloseOnEscapeMixin, RfidReaderMixin, ResizeFontMixin
from src.models.EntrypickupModel import EntrypickupModel
from src.models.MyJson import MyJson
from src.models.SettingsModel import SettingsModel
from src.views.entrypickup.entrypickup import Ui_Form

TEXT_FILL_RATIO = 0.6
TEXT_MIN_POINT_SIZE = 10
TEXT_MAX_POINT_SIZE = 200
LABEL_NAMES = ['startNumLabel', 'pickedupLabel', 'lastnameLabel', 'firstnameLabel',
               'distanceLabel', 'genderLabel', 'agegroupLabel']
LINE_EDIT_NAMES = ['startnumLineEdit', 'pickedupLineEdit', 'lastnameLineEdit', 'firstnameLineEdit',
                   'distanceLineEdit', 'genderLineEdit', 'agegroupLineEdit']


class EntrypickupWindow(CloseOnEscapeMixin, QDialog, RfidReaderMixin, ResizeFontMixin):
    def __init__(self, parent=None):
        super(EntrypickupWindow, self).__init__(parent)
        self.ui = Ui_Form()
        self.ui.setupUi(self)
        self.connectSignalsSlots()
        self.__rfid = None
        self.__reading_rfid = False
        self.__read_worker = None
        self.__closing = False
        self.__entrypickupModel = EntrypickupModel()
        self.__settings = SettingsModel()
        self.initResize()
        self.maximizeWindow()


    def maximizeWindow(self):
        if self.__settings.get_auto_maximize_opening_window() == True:
            self.showMaximized()

    def connectSignalsSlots(self):
        self.ui.readRfidPushButton.clicked.connect(self.actionReadRfidPushButton)
        self.ui.entryPickupPushButton.clicked.connect(self.actionEntryPickupPushButton)
        self.ui.entryPickdownPushButton.clicked.connect(self.actionEntryPickdownPushButton)
        self.ui.closePushButton.clicked.connect(self.close)

    def actionEntryPickupPushButton(self):
        if self.__rfid is not None:
            self.__entrypickupModel.updateEntryPickedUp(self.__rfid)
            update_error = self.__entrypickupModel.error
            entry = MyJson.loads(self.__entrypickupModel.get_entry_from_rfid(self.__rfid))
            self.printUpdateErrorMessage(update_error)
        else:
            self.cleanFields()
            return
        if EntrypickupModel.checkFormat(entry):
            self.fillFields(entry)
        else:
            self.cleanFields()

    def printErrorMessage(self, error):
        if (isinstance(error, str)):
            self.ui.statusBar.setText(error)

    def printUpdateErrorMessage(self, update_error):
        if update_error:
            self.printErrorMessage(update_error)
        else:
            self.printErrorMessage(self.__entrypickupModel.error)

    def actionEntryPickdownPushButton(self):
        if self.__rfid is not None:
            self.__entrypickupModel.updateEntryPickedDown(self.__rfid)
            update_error = self.__entrypickupModel.error
            entry = MyJson.loads(self.__entrypickupModel.get_entry_from_rfid(self.__rfid))
            self.printUpdateErrorMessage(update_error)
        else:
            self.cleanFields()
            return
        if EntrypickupModel.checkFormat(entry):
            self.fillFields(entry)
        else:
            self.cleanFields()

    def actionReadRfidPushButton(self):
        # A soros port olvasása (SerialTransport timeout=5s, több frame is
        # lehet) másodpercekig blokkolhatna a GUI szálon -- ezért háttérszálon
        # fut (_readTidAsync), az actionReadRfidPushButton csak elindítja és
        # azonnal visszatér.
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
            self.printErrorMessage(self.__entrypickupModel.error)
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
            self.ui.entryPickupPushButton.setDisabled(True)
            self.ui.entryPickdownPushButton.setEnabled(True)
            self.ui.pickedupLineEdit.setStyleSheet('background-color: rgb(138, 226, 52);')  # zöld
        elif str(entry['pickedUp']) == 'False':
            self.ui.entryPickupPushButton.setEnabled(True)
            self.ui.entryPickdownPushButton.setDisabled(True)
            self.ui.pickedupLineEdit.setStyleSheet('background-color: rgb(239, 41, 41);')  # piros
        else:
            self.cleanFields()

    def cleanFields(self):
        self.ui.startnumLineEdit.setText(None)
        self.ui.distanceLineEdit.setText(None)
        self.ui.firstnameLineEdit.setText(None)
        self.ui.lastnameLineEdit.setText(None)
        self.ui.genderLineEdit.setText(None)
        self.ui.agegroupLineEdit.setText(None)
        self.ui.pickedupLineEdit.setText(None)
        self.ui.entryPickupPushButton.setStyleSheet(None)
        self.ui.entryPickdownPushButton.setStyleSheet(None)
        self.ui.pickedupLineEdit.setStyleSheet(None)
        self.ui.entryPickdownPushButton.setDisabled(True)
        self.ui.entryPickupPushButton.setDisabled(True)

    def initResize(self):
        if self.__settings.get_auto_resize_window():
            self.ui.readRfidPushButton.resizeEvent = self.resizeText
            self.ui.entryPickupPushButton.resizeEvent = self.resizeText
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
            self.ui.entryPickdownPushButton.resizeEvent = self.resizeText
            self.ui.statusBar.resizeEvent = self.resizeText
            self.ui.closePushButton.resizeEvent = self.resizeText

    def resizeText(self, event):
        self.ui.statusBar.setFont(self._resizeFont())
        self.ui.readRfidPushButton.setFont(self._fitGroupFont([self.ui.readRfidPushButton], fit_width=True))
        pickup_buttons = [self.ui.entryPickupPushButton, self.ui.entryPickdownPushButton]
        pickup_buttons_font = self._fitGroupFont(pickup_buttons, fit_width=True)
        for button in pickup_buttons:
            button.setFont(pickup_buttons_font)
        labels = [getattr(self.ui, name) for name in LABEL_NAMES]
        labels_font = self._fitGroupFont(labels, fit_width=True)
        for label in labels:
            label.setFont(labels_font)
        # A szövegmezők tartalma változik, ezért csak a magasságukat töltik ki.
        line_edits = [getattr(self.ui, name) for name in LINE_EDIT_NAMES]
        line_edits_font = self._fitGroupFont(line_edits, fit_width=False)
        for line_edit in line_edits:
            line_edit.setFont(line_edits_font)
        self.ui.closePushButton.setFont(self._resizeCloseButtonFont())

    def _fitGroupFont(self, widgets, fit_width):
        font = QFont(widgets[0].font())
        font.setPointSize(min(self._fitTextPointSize(widget, fit_width) for widget in widgets))
        return font

    def _fitTextPointSize(self, widget, fit_width):
        font = QFont(widget.font())
        text = widget.text() if fit_width else ''
        available_width = widget.width() * TEXT_FILL_RATIO
        available_height = widget.height() * TEXT_FILL_RATIO
        fitting_size = TEXT_MIN_POINT_SIZE
        for candidate_size in range(TEXT_MIN_POINT_SIZE, TEXT_MAX_POINT_SIZE + 1):
            font.setPointSize(candidate_size)
            metrics = QFontMetrics(font)
            if metrics.horizontalAdvance(text) > available_width or metrics.height() > available_height:
                break
            fitting_size = candidate_size
        return fitting_size

    def closeEvent(self, event):
        self.__closing = True
        if self.__read_worker is not None and self.__read_worker.isRunning():
            self.__read_worker.wait(6000)
        self.parent().show()
        self.close()
