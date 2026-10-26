import pytest
from PyQt6 import QtCore
from PyQt6.QtWidgets import QFileDialog

from src.controller.ApplicationWindow import ApplicationWindow
from src.controller.SettingsWindow import SettingsWindow
from src.models.SettingsModel import SettingsModel


@pytest.fixture(autouse=True)
def isolated_conf(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)


def test_setting_window(qtbot):
    widget = ApplicationWindow()
    qtbot.mouseClick(widget.ui.settingPushButton, QtCore.Qt.MouseButton.LeftButton)
    qtbot.mouseClick(widget.settingsWindow.ui.savePushButton, QtCore.Qt.MouseButton.LeftButton)


def test_result_send_defaults_shown(qtbot):
    window = SettingsWindow()
    assert window.ui.onlineResultSendModeRadioButton.isChecked()
    assert not window.ui.offlineResultSendModeRadioButton.isChecked()
    assert window.ui.offlineResultFileLineEdit.text() == 'offline-results.csv'


def test_result_file_editable_in_online_mode(qtbot):
    window = SettingsWindow()
    assert window.ui.onlineResultSendModeRadioButton.isChecked()
    assert window.ui.offlineResultFileLineEdit.isEnabled()
    assert window.ui.offlineResultFileBrowsePushButton.isEnabled()
    assert 'YYYY-MM-DD' in window.ui.offlineResultFileLabel.text()


def test_saved_offline_settings_shown(qtbot):
    SettingsModel() \
        .set_result_send_mode(SettingsModel.RESULT_SEND_MODE_OFFLINE) \
        .set_offline_result_file('/data/race.csv') \
        .save_config()
    window = SettingsWindow()
    assert window.ui.offlineResultSendModeRadioButton.isChecked()
    assert not window.ui.onlineResultSendModeRadioButton.isChecked()
    assert window.ui.offlineResultFileLineEdit.text() == '/data/race.csv'


def test_save_writes_offline_settings(qtbot):
    window = SettingsWindow()
    window.ui.offlineResultSendModeRadioButton.setChecked(True)
    window.ui.offlineResultFileLineEdit.setText('/data/race.csv')
    qtbot.mouseClick(window.ui.savePushButton, QtCore.Qt.MouseButton.LeftButton)
    saved = SettingsModel()
    assert saved.get_result_send_mode() == SettingsModel.RESULT_SEND_MODE_OFFLINE
    assert saved.get_offline_result_file() == '/data/race.csv'


def test_save_writes_online_mode(qtbot):
    SettingsModel().set_result_send_mode(SettingsModel.RESULT_SEND_MODE_OFFLINE).save_config()
    window = SettingsWindow()
    window.ui.onlineResultSendModeRadioButton.setChecked(True)
    qtbot.mouseClick(window.ui.savePushButton, QtCore.Qt.MouseButton.LeftButton)
    assert SettingsModel().get_result_send_mode() == SettingsModel.RESULT_SEND_MODE_ONLINE


def test_browse_sets_chosen_file(qtbot, mocker):
    dialog = mocker.patch.object(QFileDialog, 'getSaveFileName', return_value=('/data/chosen.csv', 'CSV (*.csv)'))
    window = SettingsWindow()
    qtbot.mouseClick(window.ui.offlineResultFileBrowsePushButton, QtCore.Qt.MouseButton.LeftButton)
    assert window.ui.offlineResultFileLineEdit.text() == '/data/chosen.csv'
    assert dialog.call_args.args[2] == 'offline-results.csv'
    assert dialog.call_args.kwargs['options'] == QFileDialog.Option.DontConfirmOverwrite


def test_browse_cancel_keeps_file(qtbot, mocker):
    mocker.patch.object(QFileDialog, 'getSaveFileName', return_value=('', ''))
    window = SettingsWindow()
    qtbot.mouseClick(window.ui.offlineResultFileBrowsePushButton, QtCore.Qt.MouseButton.LeftButton)
    assert window.ui.offlineResultFileLineEdit.text() == 'offline-results.csv'
