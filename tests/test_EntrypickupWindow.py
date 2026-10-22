import time

import pytest, pytest_mock
from PyQt6 import QtCore
from PyQt6.QtGui import QFont, QFontMetrics
from PyQt6.QtWidgets import QWidget, QSizePolicy

from src.controller.ApplicationWindow import ApplicationWindow
from src.controller.EntrypickupWindow import EntrypickupWindow
from src.models.EntrypickupModel import EntrypickupModel
from src.models.MyJson import MyJson
from src.models.SettingsModel import SettingsModel
from tests.fixtures.jsons import *


def test_action_read_rfid_push_button_picked_down(qtbot, mocker):
    mocker.patch('src.chafonrfid.Chafonrfid.Chafonrfid.get_tid', return_value="ABCDEF")
    widget = ApplicationWindow()
    qtbot.mouseClick(widget.ui.entryPickupPushButton, QtCore.Qt.MouseButton.LeftButton)
    qtbot.mouseClick(widget.entrypickupWindow.ui.entryPickdownPushButton, QtCore.Qt.MouseButton.LeftButton)
    mocker.patch('src.controller.ChipControllWindow.EntrypickupModel.get_entry_from_rfid',
                 return_value=entries_pickedup)
    qtbot.mouseClick(widget.entrypickupWindow.ui.readRfidPushButton, QtCore.Qt.MouseButton.LeftButton)
    qtbot.waitUntil(lambda: widget.entrypickupWindow.ui.startnumLineEdit.text() != '', timeout=2000)
    qtbot.mouseClick(widget.entrypickupWindow.ui.entryPickdownPushButton, QtCore.Qt.MouseButton.LeftButton)


def test_action_read_rfid_push_button_picked_up(qtbot, mocker):
    mocker.patch('src.chafonrfid.Chafonrfid.Chafonrfid.get_tid', return_value="ABCDEF")
    widget = ApplicationWindow()

    qtbot.mouseClick(widget.ui.entryPickupPushButton, QtCore.Qt.MouseButton.LeftButton)
    qtbot.mouseClick(widget.entrypickupWindow.ui.entryPickupPushButton, QtCore.Qt.MouseButton.LeftButton)
    mocker.patch('src.controller.ChipControllWindow.EntrypickupModel.get_entry_from_rfid',
                 return_value=entries_pickeddown)
    qtbot.mouseClick(widget.entrypickupWindow.ui.readRfidPushButton, QtCore.Qt.MouseButton.LeftButton)
    qtbot.waitUntil(lambda: widget.entrypickupWindow.ui.startnumLineEdit.text() != '', timeout=2000)
    qtbot.mouseClick(widget.entrypickupWindow.ui.entryPickupPushButton, QtCore.Qt.MouseButton.LeftButton)


def test_action_read_rfid_push_button_picked_up_and_down(qtbot, mocker):
    mocker.patch('src.chafonrfid.Chafonrfid.Chafonrfid.get_tid', return_value="ABCDEF")
    widget = ApplicationWindow()

    qtbot.mouseClick(widget.ui.entryPickupPushButton, QtCore.Qt.MouseButton.LeftButton)
    qtbot.mouseClick(widget.entrypickupWindow.ui.entryPickupPushButton, QtCore.Qt.MouseButton.LeftButton)
    mocker.patch('src.controller.ChipControllWindow.EntrypickupModel.get_entry_from_rfid',
                 return_value=entries_pickeddown)
    qtbot.mouseClick(widget.entrypickupWindow.ui.readRfidPushButton, QtCore.Qt.MouseButton.LeftButton)
    qtbot.waitUntil(lambda: widget.entrypickupWindow.ui.startnumLineEdit.text() != '', timeout=2000)
    qtbot.mouseClick(widget.entrypickupWindow.ui.entryPickupPushButton, QtCore.Qt.MouseButton.LeftButton)
    mocker.patch('src.controller.ChipControllWindow.EntrypickupModel.get_entry_from_rfid',
                 return_value=entries_pickedup)
    qtbot.mouseClick(widget.entrypickupWindow.ui.readRfidPushButton, QtCore.Qt.MouseButton.LeftButton)
    qtbot.waitUntil(lambda: widget.entrypickupWindow.ui.pickedupLineEdit.text() != '', timeout=2000)
    qtbot.mouseClick(widget.entrypickupWindow.ui.entryPickdownPushButton, QtCore.Qt.MouseButton.LeftButton)


def test_action_read_rfid_push_button_empty(qtbot, mocker):
    mocker.patch('src.chafonrfid.Chafonrfid.Chafonrfid.get_tid', return_value="ABCDEF")
    widget = ApplicationWindow()

    qtbot.mouseClick(widget.ui.entryPickupPushButton, QtCore.Qt.MouseButton.LeftButton)
    mocker.patch('src.controller.ChipControllWindow.EntrypickupModel.get_entry_from_rfid',
                 return_value='{}')
    qtbot.mouseClick(widget.entrypickupWindow.ui.readRfidPushButton, QtCore.Qt.MouseButton.LeftButton)
    qtbot.wait(300)


def test_action_read_rfid_push_badformat_result(qtbot, mocker):
    mocker.patch('src.chafonrfid.Chafonrfid.Chafonrfid.get_tid', return_value="ABCDEF")
    widget = ApplicationWindow()

    qtbot.mouseClick(widget.ui.entryPickupPushButton, QtCore.Qt.MouseButton.LeftButton)
    mocker.patch('src.controller.ChipControllWindow.EntrypickupModel.get_entry_from_rfid',
                 return_value=entries_badformat)
    qtbot.mouseClick(widget.entrypickupWindow.ui.readRfidPushButton, QtCore.Qt.MouseButton.LeftButton)
    qtbot.wait(300)
    qtbot.mouseClick(widget.entrypickupWindow.ui.entryPickupPushButton, QtCore.Qt.MouseButton.LeftButton)
    qtbot.mouseClick(widget.entrypickupWindow.ui.entryPickdownPushButton, QtCore.Qt.MouseButton.LeftButton)


def test_close_event(qtbot):
    widget = ApplicationWindow()

    qtbot.mouseClick(widget.ui.entryPickupPushButton, QtCore.Qt.MouseButton.LeftButton)
    widget.entrypickupWindow.close()


def test_resize_text(qtbot):
    widget = ApplicationWindow()

    qtbot.mouseClick(widget.ui.entryPickupPushButton, QtCore.Qt.MouseButton.LeftButton)
    widget.entrypickupWindow.resize(640, 480)
    widget.entrypickupWindow.resize(320, 240)
    widget.entrypickupWindow.resize(160, 80)


def test_clean_fields(qtbot):
    widget = ApplicationWindow()

    qtbot.mouseClick(widget.ui.entryPickupPushButton, QtCore.Qt.MouseButton.LeftButton)
    widget.entrypickupWindow.cleanFields()
    assert widget.entrypickupWindow.ui.startnumLineEdit.text() == ''
    assert widget.entrypickupWindow.ui.distanceLineEdit.text() == ''
    assert widget.entrypickupWindow.ui.firstnameLineEdit.text() == ''
    assert widget.entrypickupWindow.ui.lastnameLineEdit.text() == ''
    assert widget.entrypickupWindow.ui.genderLineEdit.text() == ''
    assert widget.entrypickupWindow.ui.agegroupLineEdit.text() == ''
    assert widget.entrypickupWindow.ui.pickedupLineEdit.text() == ''


def test_action_entry_pickup_push_button(qtbot):
    widget = ApplicationWindow()

    qtbot.mouseClick(widget.ui.entryPickupPushButton, QtCore.Qt.MouseButton.LeftButton)


def test_action_entry_pickdown_push_button(qtbot):
    widget = ApplicationWindow()

    qtbot.mouseClick(widget.ui.entryPickupPushButton, QtCore.Qt.MouseButton.LeftButton)


def test_action_read_rfid_push_button_does_not_block_ui_thread(qtbot, mocker):
    def slow_get_tid(self):
        time.sleep(0.3)
        return "ABCDEF"

    mocker.patch('src.chafonrfid.Chafonrfid.Chafonrfid.get_tid', slow_get_tid)
    mocker.patch('src.controller.ChipControllWindow.EntrypickupModel.get_entry_from_rfid',
                 return_value=entries_pickedup)
    widget = ApplicationWindow()
    qtbot.mouseClick(widget.ui.entryPickupPushButton, QtCore.Qt.MouseButton.LeftButton)

    qtbot.mouseClick(widget.entrypickupWindow.ui.readRfidPushButton, QtCore.Qt.MouseButton.LeftButton)

    assert widget.entrypickupWindow.ui.startnumLineEdit.text() == ''
    qtbot.waitUntil(lambda: widget.entrypickupWindow.ui.startnumLineEdit.text() != '', timeout=2000)


def test_action_read_rfid_push_button_ignores_overlapping_calls_while_reading(qtbot, mocker):
    call_count = {'n': 0}

    def slow_get_tid(self):
        call_count['n'] += 1
        time.sleep(0.3)
        return "ABCDEF"

    mocker.patch('src.chafonrfid.Chafonrfid.Chafonrfid.get_tid', slow_get_tid)
    mocker.patch('src.controller.ChipControllWindow.EntrypickupModel.get_entry_from_rfid',
                 return_value=entries_pickedup)
    widget = ApplicationWindow()
    qtbot.mouseClick(widget.ui.entryPickupPushButton, QtCore.Qt.MouseButton.LeftButton)

    qtbot.mouseClick(widget.entrypickupWindow.ui.readRfidPushButton, QtCore.Qt.MouseButton.LeftButton)
    qtbot.mouseClick(widget.entrypickupWindow.ui.readRfidPushButton, QtCore.Qt.MouseButton.LeftButton)
    qtbot.waitUntil(lambda: widget.entrypickupWindow.ui.startnumLineEdit.text() != '', timeout=2000)

    assert call_count['n'] == 1


def test_close_event_while_read_in_flight_does_not_crash(qtbot, mocker):
    def slow_get_tid(self):
        time.sleep(0.2)
        return "ABCDEF"

    mocker.patch('src.chafonrfid.Chafonrfid.Chafonrfid.get_tid', slow_get_tid)
    widget = ApplicationWindow()
    qtbot.mouseClick(widget.ui.entryPickupPushButton, QtCore.Qt.MouseButton.LeftButton)

    qtbot.mouseClick(widget.entrypickupWindow.ui.readRfidPushButton, QtCore.Qt.MouseButton.LeftButton)
    widget.entrypickupWindow.close()


RFID = "ABCDEF"
READ_ERROR = "Nincs olvasó"
GREEN_STYLE = 'background-color: rgb(138, 226, 52);'
RED_STYLE = 'background-color: rgb(239, 41, 41);'
DIVISOR = 40
CLOSE_BUTTON_DIVISOR = 80
TEXT_FILL_RATIO = 0.6
TEXT_MIN_POINT_SIZE = 10
LABEL_NAMES = ['startNumLabel', 'pickedupLabel', 'lastnameLabel', 'firstnameLabel',
               'distanceLabel', 'genderLabel', 'agegroupLabel']
LINE_EDIT_NAMES = ['startnumLineEdit', 'pickedupLineEdit', 'lastnameLineEdit', 'firstnameLineEdit',
                   'distanceLineEdit', 'genderLineEdit', 'agegroupLineEdit']
FIT_WIDGET_NAMES = ['readRfidPushButton', 'entryPickupPushButton', 'entryPickdownPushButton'] + LABEL_NAMES + LINE_EDIT_NAMES


@pytest.fixture
def window(qtbot, mocker):
    mocker.patch.object(SettingsModel, 'get_auto_maximize_opening_window', return_value=False)
    mocker.patch.object(SettingsModel, 'get_auto_resize_window', return_value=False)
    parent = QWidget()
    qtbot.addWidget(parent)
    yield EntrypickupWindow(parent)


def mock_rfid_read(mocker, rfid, error=None):
    mocker.patch.object(EntrypickupWindow, '_readTidAsync',
                        side_effect=lambda comm_port, on_result: on_result(rfid, error))


def test_maximize_window_when_auto_maximize_enabled(qtbot, mocker):
    mocker.patch.object(SettingsModel, 'get_auto_maximize_opening_window', return_value=True)
    show_maximized = mocker.patch.object(EntrypickupWindow, 'showMaximized')
    parent = QWidget()
    qtbot.addWidget(parent)

    EntrypickupWindow(parent)

    show_maximized.assert_called_once()


def test_init_resize_binds_resize_text_when_auto_resize_enabled(qtbot, mocker):
    mocker.patch.object(SettingsModel, 'get_auto_maximize_opening_window', return_value=False)
    mocker.patch.object(SettingsModel, 'get_auto_resize_window', return_value=True)
    parent = QWidget()
    qtbot.addWidget(parent)

    window = EntrypickupWindow(parent)

    assert window.ui.readRfidPushButton.resizeEvent == window.resizeText
    assert window.ui.closePushButton.resizeEvent == window.resizeText


def test_init_resize_keeps_default_resize_event_when_auto_resize_disabled(window):
    assert window.ui.readRfidPushButton.resizeEvent != window.resizeText


def test_resize_text_sets_font_from_window_width(window):
    window.resize(1200, 800)

    window.resizeText(None)

    expected_size = window.rect().width() // DIVISOR
    assert window.ui.statusBar.font().pointSize() == expected_size
    assert window.ui.closePushButton.font().pointSize() == window.rect().width() // CLOSE_BUTTON_DIVISOR


def text_fits(widget, font, text):
    metrics = QFontMetrics(font)
    return (metrics.horizontalAdvance(text) <= widget.width() * TEXT_FILL_RATIO
            and metrics.height() <= widget.height() * TEXT_FILL_RATIO)


def resize_all(window, names, width, height):
    widgets = [getattr(window.ui, name) for name in names]
    for widget in widgets:
        widget.resize(width, height)
    return widgets


def test_fit_text_point_size_uses_largest_size_that_fills_widget(window):
    button = window.ui.entryPickupPushButton
    button.resize(600, 150)

    size = window._fitTextPointSize(button, fit_width=True)

    font = QFont(button.font())
    font.setPointSize(size)
    assert text_fits(button, font, button.text())
    font.setPointSize(size + 1)
    assert not text_fits(button, font, button.text())


def test_fit_text_point_size_ignores_text_width_when_not_fitting_width(window):
    line_edit = window.ui.lastnameLineEdit
    line_edit.setText('Nagyon hosszú vezetéknév, ami nem férne ki')
    line_edit.resize(200, 150)

    size = window._fitTextPointSize(line_edit, fit_width=False)

    font = QFont(line_edit.font())
    font.setPointSize(size)
    assert text_fits(line_edit, font, '')
    assert size > window._fitTextPointSize(line_edit, fit_width=True)


def test_fit_text_point_size_grows_with_widget(window):
    label = window.ui.startNumLabel
    label.resize(300, 80)
    small_size = window._fitTextPointSize(label, fit_width=True)
    label.resize(900, 240)

    assert window._fitTextPointSize(label, fit_width=True) > small_size


def test_fit_text_point_size_keeps_minimum_size_for_tiny_widget(window):
    label = window.ui.startNumLabel
    label.resize(10, 5)

    assert window._fitTextPointSize(label, fit_width=True) == TEXT_MIN_POINT_SIZE


def test_fit_group_font_uses_smallest_fitting_size(window):
    labels = resize_all(window, LABEL_NAMES, 400, 100)

    font = window._fitGroupFont(labels, fit_width=True)

    assert font.pointSize() == min(window._fitTextPointSize(label, fit_width=True) for label in labels)


@pytest.mark.parametrize('names', [
    ['entryPickupPushButton', 'entryPickdownPushButton'],
    LABEL_NAMES,
    LINE_EDIT_NAMES,
])
def test_resize_text_sets_same_fitted_font_within_group(window, names):
    widgets = resize_all(window, names, 600, 150)

    window.resizeText(None)

    sizes = {widget.font().pointSize() for widget in widgets}
    assert len(sizes) == 1
    assert sizes.pop() > TEXT_MIN_POINT_SIZE


def test_resize_text_line_edits_fill_their_height(window):
    line_edits = resize_all(window, LINE_EDIT_NAMES, 600, 150)

    window.resizeText(None)

    assert line_edits[0].font().pointSize() == window._fitTextPointSize(line_edits[0], fit_width=False)


@pytest.mark.parametrize('widget_name', FIT_WIDGET_NAMES)
def test_fit_widgets_can_shrink_below_font_size_hint(window, widget_name):
    widget = getattr(window.ui, widget_name)

    assert widget.minimumSize().width() > 0
    assert widget.minimumSize().height() > 0


def test_bottom_buttons_are_in_one_row_with_close_on_right(window):
    layout = window.ui.horizontalLayout_buttons

    assert layout.itemAt(0).widget() is window.ui.entryPickupPushButton
    assert layout.itemAt(1).widget() is window.ui.entryPickdownPushButton
    assert layout.itemAt(2).widget() is window.ui.closePushButton


@pytest.mark.parametrize('button_name', ['entryPickupPushButton', 'entryPickdownPushButton'])
def test_pickup_buttons_have_expanding_size_policy(window, button_name):
    policy = getattr(window.ui, button_name).sizePolicy()

    assert policy.horizontalPolicy() == QSizePolicy.Policy.Expanding
    assert policy.verticalPolicy() == QSizePolicy.Policy.Expanding


def test_read_rfid_picked_up_entry_enables_only_pickdown(window, mocker):
    mocker.patch.object(EntrypickupModel, 'get_entry_from_rfid', return_value=entries_pickedup)
    mock_rfid_read(mocker, RFID)

    window.actionReadRfidPushButton()

    assert window.ui.startnumLineEdit.text() == '100'
    assert window.ui.lastnameLineEdit.text() == 'Elek'
    assert window.ui.pickedupLineEdit.text() == 'Felvette'
    assert not window.ui.entryPickupPushButton.isEnabled()
    assert window.ui.entryPickdownPushButton.isEnabled()
    assert window.ui.pickedupLineEdit.styleSheet() == GREEN_STYLE


def test_read_rfid_not_picked_up_entry_enables_only_pickup(window, mocker):
    mocker.patch.object(EntrypickupModel, 'get_entry_from_rfid', return_value=entries_notpickedup)
    mock_rfid_read(mocker, RFID)

    window.actionReadRfidPushButton()

    assert window.ui.startnumLineEdit.text() == '100'
    assert window.ui.pickedupLineEdit.text() == 'Nem vette fel'
    assert window.ui.entryPickupPushButton.isEnabled()
    assert not window.ui.entryPickdownPushButton.isEnabled()
    assert window.ui.pickedupLineEdit.styleSheet() == RED_STYLE


def test_read_rfid_unknown_picked_up_state_cleans_fields(window, mocker):
    mocker.patch.object(EntrypickupModel, 'get_entry_from_rfid', return_value=entries_unknownpickedup)
    mock_rfid_read(mocker, RFID)

    window.actionReadRfidPushButton()

    assert window.ui.startnumLineEdit.text() == ''
    assert not window.ui.entryPickupPushButton.isEnabled()
    assert not window.ui.entryPickdownPushButton.isEnabled()


def test_read_rfid_error_shows_status_and_skips_lookup(window, mocker):
    get_entry = mocker.patch.object(EntrypickupModel, 'get_entry_from_rfid', return_value=entries_pickedup)
    mock_rfid_read(mocker, None, READ_ERROR)

    window.actionReadRfidPushButton()

    assert window.ui.statusBar.text() == READ_ERROR
    get_entry.assert_not_called()
    assert window.ui.startnumLineEdit.text() == ''


def test_read_rfid_shows_model_error(window, mocker):
    mocker.patch.object(EntrypickupModel, 'get_entry_from_rfid', return_value='{}')
    window._EntrypickupWindow__entrypickupModel.error = READ_ERROR
    mock_rfid_read(mocker, RFID)

    window.actionReadRfidPushButton()

    assert window.ui.statusBar.text() == READ_ERROR
    assert window.ui.startnumLineEdit.text() == ''


def test_read_rfid_result_ignored_after_close(window, mocker):
    callbacks = []
    mocker.patch.object(EntrypickupWindow, '_readTidAsync',
                        side_effect=lambda comm_port, on_result: callbacks.append(on_result))
    get_entry = mocker.patch.object(EntrypickupModel, 'get_entry_from_rfid', return_value=entries_pickedup)

    window.show()
    window.actionReadRfidPushButton()
    window.close()
    callbacks[0](RFID, None)

    get_entry.assert_not_called()
    assert window.ui.startnumLineEdit.text() == ''


def test_close_event_shows_parent(window):
    window.show()
    window.close()

    assert window.parent().isVisible()


def test_entry_pickup_without_rfid_cleans_fields(window, mocker):
    update = mocker.patch.object(EntrypickupModel, 'updateEntryPickedUp')
    window.fillFields(MyJson.loads(entries_notpickedup))

    window.actionEntryPickupPushButton()

    update.assert_not_called()
    assert window.ui.startnumLineEdit.text() == ''


def test_entry_pickup_updates_and_refreshes_entry(window, mocker):
    update = mocker.patch.object(EntrypickupModel, 'updateEntryPickedUp')
    get_entry = mocker.patch.object(EntrypickupModel, 'get_entry_from_rfid', return_value=entries_notpickedup)
    mock_rfid_read(mocker, RFID)
    window.actionReadRfidPushButton()
    get_entry.return_value = entries_pickedup

    window.ui.entryPickupPushButton.click()

    update.assert_called_once_with(RFID)
    assert window.ui.pickedupLineEdit.text() == 'Felvette'
    assert window.ui.entryPickdownPushButton.isEnabled()


def test_entry_pickup_bad_format_response_cleans_fields(window, mocker):
    mocker.patch.object(EntrypickupModel, 'updateEntryPickedUp')
    get_entry = mocker.patch.object(EntrypickupModel, 'get_entry_from_rfid', return_value=entries_notpickedup)
    mock_rfid_read(mocker, RFID)
    window.actionReadRfidPushButton()
    get_entry.return_value = entries_badformat

    window.actionEntryPickupPushButton()

    assert window.ui.startnumLineEdit.text() == ''


def test_entry_pickdown_without_rfid_cleans_fields(window, mocker):
    update = mocker.patch.object(EntrypickupModel, 'updateEntryPickedDown')
    window.fillFields(MyJson.loads(entries_pickedup))

    window.actionEntryPickdownPushButton()

    update.assert_not_called()
    assert window.ui.startnumLineEdit.text() == ''


def test_entry_pickdown_updates_refreshes_entry_and_shows_error(window, mocker):
    update = mocker.patch.object(EntrypickupModel, 'updateEntryPickedDown')
    get_entry = mocker.patch.object(EntrypickupModel, 'get_entry_from_rfid', return_value=entries_pickedup)
    mock_rfid_read(mocker, RFID)
    window.actionReadRfidPushButton()
    get_entry.return_value = entries_notpickedup
    window._EntrypickupWindow__entrypickupModel.error = READ_ERROR

    window.ui.entryPickdownPushButton.click()

    update.assert_called_once_with(RFID)
    assert window.ui.pickedupLineEdit.text() == 'Nem vette fel'
    assert window.ui.entryPickupPushButton.isEnabled()
    assert window.ui.statusBar.text() == READ_ERROR


def test_entry_pickdown_bad_format_response_cleans_fields(window, mocker):
    mocker.patch.object(EntrypickupModel, 'updateEntryPickedDown')
    get_entry = mocker.patch.object(EntrypickupModel, 'get_entry_from_rfid', return_value=entries_pickedup)
    mock_rfid_read(mocker, RFID)
    window.actionReadRfidPushButton()
    get_entry.return_value = entries_badformat

    window.actionEntryPickdownPushButton()

    assert window.ui.startnumLineEdit.text() == ''


def test_print_error_message_ignores_non_string(window):
    window.ui.statusBar.setText(READ_ERROR)

    window.printErrorMessage(None)

    assert window.ui.statusBar.text() == READ_ERROR


def fake_model_call(result, error):
    def call(self, rfid):
        self.error = error
        return result

    return call


def open_window_with_read_rfid(qtbot, mocker):
    mocker.patch('src.chafonrfid.Chafonrfid.Chafonrfid.get_tid', return_value="ABCDEF")
    mocker.patch.object(EntrypickupModel, 'get_entry_from_rfid', autospec=True,
                        side_effect=fake_model_call(entries_pickedup, ''))
    widget = ApplicationWindow()
    qtbot.mouseClick(widget.ui.entryPickupPushButton, QtCore.Qt.MouseButton.LeftButton)
    qtbot.mouseClick(widget.entrypickupWindow.ui.readRfidPushButton, QtCore.Qt.MouseButton.LeftButton)
    qtbot.waitUntil(lambda: widget.entrypickupWindow.ui.startnumLineEdit.text() != '', timeout=2000)
    return widget


def test_entry_pickup_shows_update_error(qtbot, mocker):
    widget = open_window_with_read_rfid(qtbot, mocker)
    mocker.patch.object(EntrypickupModel, 'updateEntryPickedUp', autospec=True,
                        side_effect=fake_model_call(None, 'kiadási hiba'))

    widget.entrypickupWindow.actionEntryPickupPushButton()

    assert widget.entrypickupWindow.ui.statusBar.text() == 'kiadási hiba'


def test_entry_pickdown_shows_update_error(qtbot, mocker):
    widget = open_window_with_read_rfid(qtbot, mocker)
    mocker.patch.object(EntrypickupModel, 'updateEntryPickedDown', autospec=True,
                        side_effect=fake_model_call(None, 'visszavételi hiba'))

    widget.entrypickupWindow.actionEntryPickdownPushButton()

    assert widget.entrypickupWindow.ui.statusBar.text() == 'visszavételi hiba'


def test_entry_pickup_success_clears_previous_error(qtbot, mocker):
    widget = open_window_with_read_rfid(qtbot, mocker)
    widget.entrypickupWindow.ui.statusBar.setText('régi hiba')
    mocker.patch.object(EntrypickupModel, 'updateEntryPickedUp', autospec=True,
                        side_effect=fake_model_call({}, ''))

    widget.entrypickupWindow.actionEntryPickupPushButton()

    assert widget.entrypickupWindow.ui.statusBar.text() == ''
