import pytest
from PyQt6.QtWidgets import QDialogButtonBox, QFileDialog

from tests.acceptance.conftest import CHIP_ELEK, UNREACHABLE_SERVER


def open_settings(main_window, click):
    click(main_window.ui.settingPushButton)
    return main_window.settingsWindow


def save_and_close(settings, click):
    click(settings.ui.savePushButton)
    click(settings.ui.closePushButton)


def test_server_address_fixed_in_settings_is_used_by_desk_windows(main_window, rfid_reader, race_server, um_conf,
                                                                  qtbot, click, wait_until):
    um_conf.set(serverip=UNREACHABLE_SERVER)
    settings = open_settings(main_window, click)
    settings.ui.serverIpLineEdit.clear()
    qtbot.keyClicks(settings.ui.serverIpLineEdit, race_server.address)
    save_and_close(settings, click)

    click(main_window.ui.chipControllPushButton)
    rfid_reader.place(CHIP_ELEK)

    wait_until(lambda: main_window.chipControllWindow.ui.startnumLineEdit.text() == '101')
    assert um_conf.get('serverip') == race_server.address


@pytest.mark.parametrize('button, window_attribute', [
    ('entryPickupPushButton', 'entrypickupWindow'),
    ('chipControllPushButton', 'chipControllWindow'),
    ('sendresultPushButton', 'sendresultWindow'),
])
def test_auto_maximize_opens_desk_windows_maximized(main_window, um_conf, click, click_indicator, button,
                                                    window_attribute):
    settings = open_settings(main_window, click)
    click_indicator(settings.ui.autoMaximizeOpeningWindowCheckBox)
    save_and_close(settings, click)

    click(getattr(main_window.ui, button))

    assert um_conf.get('automaximizeopeningwindow') == 'True'
    assert getattr(main_window, window_attribute).isMaximized()


def choose_file(file_name):
    def _choose(dialog):
        dialog.selectFile(file_name)
        dialog.findChild(QDialogButtonBox).button(QDialogButtonBox.StandardButton.Save).click()
    return _choose


def test_offline_result_file_chosen_with_browse_is_saved(main_window, um_conf, tmp_path, click, on_modal):
    # a Qt fájldialógus Windows alatt is perjeles útvonalat ad vissza
    chosen_file = (tmp_path / 'verseny.csv').as_posix()
    settings = open_settings(main_window, click)

    on_modal(QFileDialog, choose_file(chosen_file))
    click(settings.ui.offlineResultFileBrowsePushButton)
    save_and_close(settings, click)

    assert settings.ui.offlineResultFileLineEdit.text() == chosen_file
    assert um_conf.get('offlineresultfile') == chosen_file


@pytest.mark.parametrize('typed_interval', ['', 'egy mp', '1,5'])
def test_invalid_interval_does_not_break_desk_windows(main_window, rfid_reader, um_conf, qtbot, click, wait_until,
                                                      typed_interval):
    settings = open_settings(main_window, click)
    settings.ui.chipcontrollIntervalLineEdit.clear()
    qtbot.keyClicks(settings.ui.chipcontrollIntervalLineEdit, typed_interval)
    save_and_close(settings, click)

    click(main_window.ui.chipControllPushButton)
    rfid_reader.place(CHIP_ELEK)

    wait_until(lambda: main_window.chipControllWindow.ui.startnumLineEdit.text() == '101')
    assert um_conf.get('chipcontrollinterval').isdigit()


def test_saving_settings_keeps_button_locks_and_time_sync_password(main_window, um_conf, click):
    um_conf.set(timesyncpushbuttonenabled=False, timesyncpassword='kozos-idoszinkron-jelszo')
    settings = open_settings(main_window, click)

    save_and_close(settings, click)

    assert um_conf.get('timesyncpushbuttonenabled') == 'False'
    assert um_conf.get('timesyncpassword') == 'kozos-idoszinkron-jelszo'
