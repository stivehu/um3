import pytest
from PyQt6.QtWidgets import QPushButton

from src.controller.ApplicationWindow import ApplicationWindow
from src.models.SettingsModel import SettingsModel
from tests.acceptance.conftest import CHIP_ELEK

MAIN_WINDOW_BUTTONS = ['localEntrypushButton', 'preEntryPushButton', 'entryPickupPushButton',
                       'chipControllPushButton', 'inTheBoxesPushButton', 'showResultPushButton',
                       'sendresultPushButton', 'rfidPushButton', 'settingPushButton', 'timesyncPushButton',
                       'exitPushButton']


@pytest.fixture
def open_main_window(um_conf, rfid_reader, qtbot):
    def _open_main_window(**um_conf_values):
        um_conf.set(**um_conf_values)
        window = ApplicationWindow()
        window.show()
        return window
    return _open_main_window


def enabled_flag(button):
    return '%sEnabled' % button


def test_read_chip_copies_tid_to_clipboard(main_window, rfid_reader, monkeypatch, click, wait_until):
    clipboard = []
    monkeypatch.setattr('src.controller.ApplicationWindow.pyperclip.copy', clipboard.append)
    rfid_reader.place(CHIP_ELEK)

    click(main_window.ui.rfidPushButton)
    wait_until(lambda: main_window.ui.rfidLineEdit.text() == CHIP_ELEK)

    assert clipboard == [CHIP_ELEK]


@pytest.mark.parametrize('button, window_attribute', [
    ('entryPickupPushButton', 'entrypickupWindow'),
    ('chipControllPushButton', 'chipControllWindow'),
    ('localEntrypushButton', 'localentry'),
    ('preEntryPushButton', 'preentry'),
    ('sendresultPushButton', 'sendresultWindow'),
    ('settingPushButton', 'settingsWindow'),
    ('inTheBoxesPushButton', 'showInTheBoxes'),
    ('showResultPushButton', 'showResultWindow'),
])
def test_child_window_replaces_main_window_until_closed(main_window, click, button, window_attribute):
    click(getattr(main_window.ui, button))
    child = getattr(main_window, window_attribute)

    assert child.isVisible()
    assert not main_window.isVisible()

    child.close()

    assert main_window.isVisible()


def test_all_main_window_buttons_are_usable_by_default(main_window):
    assert [button for button in MAIN_WINDOW_BUTTONS if not getattr(main_window.ui, button).isEnabled()] == []


@pytest.mark.parametrize('button', MAIN_WINDOW_BUTTONS)
def test_button_disabled_in_um_conf_is_greyed_out(open_main_window, button):
    window = open_main_window(**{enabled_flag(button): False})

    assert not getattr(window.ui, button).isEnabled()
    assert [other for other in MAIN_WINDOW_BUTTONS if other != button and not getattr(window.ui, other).isEnabled()] == []


def test_disabled_settings_button_does_not_open_settings(open_main_window, click):
    window = open_main_window(**{enabled_flag('settingPushButton'): False})

    click(window.ui.settingPushButton)

    assert window.isVisible()
    assert not hasattr(window, 'settingsWindow')


def test_disabled_exit_button_does_not_close_the_desk(open_main_window, click):
    window = open_main_window(**{enabled_flag('exitPushButton'): False})

    click(window.ui.exitPushButton)

    assert window.isVisible()


def test_every_main_window_button_can_be_disabled_in_um_conf(main_window):
    # egy később felvett gomb se maradjon ki a tiltható gombok közül
    buttons = {button.objectName() for button in main_window.findChildren(QPushButton)}

    assert buttons == set(SettingsModel.MAIN_WINDOW_BUTTONS)
