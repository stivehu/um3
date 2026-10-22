import pytest, pytest_mock

from PyQt6 import QtCore
from PyQt6.QtWidgets import QMessageBox, QSizePolicy

import src.models.EnrtyModel
from src.chafonrfid.Chafonrfid import Chafonrfid
from src.controller.ApplicationWindow import ApplicationWindow
from src.models.EnrtyModel import EntryModel
from src.models.EntrypickupModel import EntrypickupModel
from src.models.RemoteApiModel import RemoteApiModel
from tests.fixtures.jsons import entry_save_result, distances


def test_resize_text(qtbot, mocker):
    widget = ApplicationWindow()
    mocker.patch('src.models.RemoteApiModel.RemoteApiModel.sendAjaxRequest', return_value=distances)
    qtbot.mouseClick(widget.ui.localEntrypushButton, QtCore.Qt.MouseButton.LeftButton)
    widget.localentry.resize(640, 480)
    widget.localentry.resize(320, 240)
    widget.localentry.resize(160, 80)


BUTTON_NAMES = ['readRfidPushButton', 'newPushButton', 'savePushButton', 'closePushButton']


def test_resize_text_makes_buttons_font_smaller_than_other_text(qtbot, mocker):
    mocker.patch('src.models.RemoteApiModel.RemoteApiModel.sendAjaxRequest', return_value=distances)
    widget = ApplicationWindow()
    qtbot.mouseClick(widget.ui.localEntrypushButton, QtCore.Qt.MouseButton.LeftButton)
    widget.localentry.resize(1600, 1200)

    widget.localentry.resizeText(None)

    ui = widget.localentry.ui
    close_size = ui.closePushButton.font().pointSize()
    for name in BUTTON_NAMES:
        assert getattr(ui, name).font().pointSize() == close_size
    assert close_size < ui.lastnameLineEdit.font().pointSize()


@pytest.mark.parametrize('button_name', BUTTON_NAMES)
def test_buttons_have_small_fixed_size_policy(qtbot, mocker, button_name):
    mocker.patch('src.models.RemoteApiModel.RemoteApiModel.sendAjaxRequest', return_value=distances)
    widget = ApplicationWindow()
    qtbot.mouseClick(widget.ui.localEntrypushButton, QtCore.Qt.MouseButton.LeftButton)

    policy = getattr(widget.localentry.ui, button_name).sizePolicy()

    assert policy.horizontalPolicy() == QSizePolicy.Policy.Fixed
    assert policy.verticalPolicy() == QSizePolicy.Policy.Fixed


def test_bottom_buttons_are_right_aligned(qtbot, mocker):
    mocker.patch('src.models.RemoteApiModel.RemoteApiModel.sendAjaxRequest', return_value=distances)
    widget = ApplicationWindow()
    qtbot.mouseClick(widget.ui.localEntrypushButton, QtCore.Qt.MouseButton.LeftButton)
    ui = widget.localentry.ui
    layout = ui.horizontalLayout_10

    assert layout.itemAt(0).spacerItem() is not None
    assert layout.itemAt(1).widget() is ui.newPushButton
    assert layout.itemAt(2).widget() is ui.savePushButton
    assert layout.itemAt(3).widget() is ui.closePushButton


def test_close_event(qtbot, mocker):
    widget = ApplicationWindow()
    mocker.patch('src.models.RemoteApiModel.RemoteApiModel.sendAjaxRequest', return_value=distances)
    qtbot.mouseClick(widget.ui.localEntrypushButton, QtCore.Qt.MouseButton.LeftButton)
    widget.localentry.close()


def test_action_read_rfid_push_button(qtbot, mocker):
    widget = ApplicationWindow()
    mocker.patch('src.models.RemoteApiModel.RemoteApiModel.sendAjaxRequest', return_value=distances)
    qtbot.mouseClick(widget.ui.localEntrypushButton, QtCore.Qt.MouseButton.LeftButton)
    mocker.patch('src.controller.ApplicationWindow.Chafonrfid.get_tid', return_value="GENATED_RFID")
    qtbot.mouseClick(widget.localentry.ui.readRfidPushButton, QtCore.Qt.MouseButton.LeftButton)
    qtbot.waitUntil(lambda: widget.localentry.ui.rfidLineEdit.text() == 'GENATED_RFID', timeout=2000)


def test_action_new_push_button(qtbot,mocker):
    widget = ApplicationWindow()
    qtbot.mouseClick(widget.ui.localEntrypushButton, QtCore.Qt.MouseButton.LeftButton)
    mocker.patch('PyQt6.QtWidgets.QMessageBox.exec', return_value=QMessageBox.StandardButton.Ok)
    qtbot.mouseClick(widget.localentry.ui.newPushButton, QtCore.Qt.MouseButton.LeftButton)
    all_field_is_empty(widget)


def fill_fields():
    self.ui.startnumLineEdit.setText('100')
    self.ui.distanceLineEdit.setText('')
    self.ui.birthdayDateEdit.setDate(QDate(1800, 1, 1))
    self.ui.agegroupLineEdit.setText(None)
    self.ui.lastnameLineEdit.setText(None)
    self.ui.firstnameLineEdit.setText(None)
    self.ui.genderComboBox.setCurrentIndex(-1)
    self.ui.settlementLineEdit.setText(None)



def test_get_items():
    inputvar = [{'id': 1, 'name': '2,5 km', 'starttime': None, 'startlen': None, 'laplen': None, 'stoptime': None,
                 'started': False, 'followUpStart': False, 'lengthbase': False},
                {'id': 2, 'name': '5 km', 'starttime': None, 'startlen': None, 'laplen': None, 'stoptime': None,
                 'started': False, 'followUpStart': False, 'lengthbase': False},
                {'id': 3, 'name': '10 km', 'starttime': None, 'startlen': None, 'laplen': None, 'stoptime': None,
                 'started': False, 'followUpStart': False, 'lengthbase': False}]
    result = []
    for distance in inputvar:
        result.append(distance['name'])


def test_birthday_change(qtbot,mocker):
    widget = ApplicationWindow()
    mocker.patch('src.models.RemoteApiModel.RemoteApiModel.sendAjaxRequest', return_value=distances)
    qtbot.mouseClick(widget.ui.localEntrypushButton, QtCore.Qt.MouseButton.LeftButton)
    widget.localentry.ui.birthdayDateEdit.setDateTime(QtCore.QDateTime(QtCore.QDate(1978, 2, 8), QtCore.QTime(0, 0, 0)))
    assert widget.localentry.ui.agegroupComboBox.currentIndex() == 5
    young_birth_year = QtCore.QDate.currentDate().year() - 3
    widget.localentry.ui.birthdayDateEdit.setDateTime(QtCore.QDateTime(QtCore.QDate(young_birth_year, 2, 8), QtCore.QTime(0, 0, 0)))
    assert widget.localentry.ui.agegroupComboBox.currentIndex() == -1


def test_action_save_push_button(qtbot,mocker):
    widget = ApplicationWindow()
    mocker.patch('src.models.RemoteApiModel.RemoteApiModel.sendAjaxRequest', return_value=distances)
    qtbot.mouseClick(widget.ui.localEntrypushButton, QtCore.Qt.MouseButton.LeftButton)
    widget.localentry.ui.startnumLineEdit.setText("100")
    widget.localentry.ui.distanceComboBox.setCurrentIndex(2)
    widget.localentry.ui.birthdayDateEdit.setDateTime(QtCore.QDateTime(QtCore.QDate(1978, 2, 8), QtCore.QTime(0, 0, 0)))
    widget.localentry.ui.lastnameLineEdit.setText('Teszt')
    widget.localentry.ui.firstnameLineEdit.setText('Elek')
    widget.localentry.ui.genderComboBox.setCurrentIndex(2)
    widget.localentry.ui.settlementLineEdit.setText("Békéscsaba")
    widget.localentry.ui.rfidLineEdit.setText('ABG3652AE')
    mocker.patch('src.models.EnrtyModel.EntryModel.create_new_entry', return_value=entry_save_result)
    sent_data = widget.localentry.get_entry_field()
    qtbot.mouseClick(widget.localentry.ui.savePushButton, QtCore.Qt.MouseButton.LeftButton)
    result = widget.localentry.newentry
    assert result == sent_data


def all_field_is_empty(widget):
    assert widget.localentry.ui.startnumLineEdit.text() == ''
    assert widget.localentry.ui.distanceComboBox.currentIndex() == -1
    assert widget.localentry.ui.birthdayDateEdit.text() == '1800-01-01'
    assert widget.localentry.ui.agegroupComboBox.currentIndex() == -1
    assert widget.localentry.ui.lastnameLineEdit.text() == ''
    assert widget.localentry.ui.firstnameLineEdit.text() == ''
    assert widget.localentry.ui.genderComboBox.currentIndex() == -1
    assert widget.localentry.ui.settlementLineEdit.text() == ''
    assert widget.localentry.ui.rfidLineEdit.text() == ''


def test_check_dependies_keeps_invalid_combobox_highlighted(qtbot, mocker):
    widget = ApplicationWindow()
    mocker.patch('src.models.RemoteApiModel.RemoteApiModel.sendAjaxRequest', return_value=distances)
    qtbot.mouseClick(widget.ui.localEntrypushButton, QtCore.Qt.MouseButton.LeftButton)
    widget.localentry.ui.startnumLineEdit.setText("100")
    widget.localentry.ui.lastnameLineEdit.setText('Teszt')
    widget.localentry.ui.firstnameLineEdit.setText('Elek')
    widget.localentry.ui.settlementLineEdit.setText('Békéscsaba')
    widget.localentry.ui.rfidLineEdit.setText('ABG3652AE')
    widget.localentry.ui.distanceComboBox.setCurrentIndex(0)
    widget.localentry.ui.agegroupComboBox.setCurrentIndex(0)
    widget.localentry.ui.genderComboBox.setCurrentIndex(-1)
    result = widget.localentry._LocalentryWindow__check_dependies()
    assert result == False
    assert 'rgb(239, 0, 0)' in widget.localentry.ui.genderComboBox.styleSheet()


def test_clean_fields(qtbot):
    widget = ApplicationWindow()
    qtbot.mouseClick(widget.ui.localEntrypushButton, QtCore.Qt.MouseButton.LeftButton)
    widget.localentry.cleanFields()
    all_field_is_empty(widget)


def fill_valid_entry(widget):
    widget.localentry.ui.startnumLineEdit.setText("100")
    widget.localentry.ui.distanceComboBox.setCurrentIndex(2)
    widget.localentry.ui.birthdayDateEdit.setDateTime(QtCore.QDateTime(QtCore.QDate(1978, 2, 8), QtCore.QTime(0, 0, 0)))
    widget.localentry.ui.lastnameLineEdit.setText('Teszt')
    widget.localentry.ui.firstnameLineEdit.setText('Elek')
    widget.localentry.ui.genderComboBox.setCurrentIndex(2)
    widget.localentry.ui.settlementLineEdit.setText("Békéscsaba")
    widget.localentry.ui.rfidLineEdit.setText('ABG3652AE')


def test_save_clears_previous_error_from_status(qtbot, mocker):
    widget = ApplicationWindow()
    mocker.patch('src.models.RemoteApiModel.RemoteApiModel.sendAjaxRequest', return_value=distances)
    qtbot.mouseClick(widget.ui.localEntrypushButton, QtCore.Qt.MouseButton.LeftButton)
    fill_valid_entry(widget)
    mocker.patch('src.models.EnrtyModel.EntryModel.create_new_entry', return_value=None)
    mocker.patch('src.models.EnrtyModel.EntryModel.get_error_messages', return_value=['Szerver hiba'])
    qtbot.mouseClick(widget.localentry.ui.savePushButton, QtCore.Qt.MouseButton.LeftButton)
    assert widget.localentry.ui.statusBarLabel.text() == 'Szerver hiba'
    widget.localentry.ui.lastnameLineEdit.setText('')
    qtbot.mouseClick(widget.localentry.ui.savePushButton, QtCore.Qt.MouseButton.LeftButton)
    assert widget.localentry.ui.statusBarLabel.text() == ''


def test_new_push_button_clears_error_from_status(qtbot, mocker):
    widget = ApplicationWindow()
    qtbot.mouseClick(widget.ui.localEntrypushButton, QtCore.Qt.MouseButton.LeftButton)
    widget.localentry.ui.statusBarLabel.setText('Szerver hiba')
    mocker.patch('PyQt6.QtWidgets.QMessageBox.exec', return_value=QMessageBox.StandardButton.Ok)
    qtbot.mouseClick(widget.localentry.ui.newPushButton, QtCore.Qt.MouseButton.LeftButton)
    assert widget.localentry.ui.statusBarLabel.text() == ''
