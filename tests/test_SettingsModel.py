import sys

import pytest, pytest_mock
from src.models.SettingsModel import SettingsModel


@pytest.fixture(autouse=True)
def isolated_conf(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)


def test_settings_model():
    settings = SettingsModel()
    assert settings.get_server_ip() == '192.168.0.115'
    assert settings.get_chipcontroll_interval() == 1000
    assert settings.get_chipcontroll_wait_after_read() == 1500
    assert settings.get_show_result_max_display_time() == 30000
    assert settings.get_auto_maximize_opening_window() == False
    assert settings.get_auto_resize_window() == False


def test_settings_on_win32(mocker):
    mocker.patch.object(sys, 'platform', 'win32')
    settings = SettingsModel()
    assert settings.get_comm_port() == 'COM3'


def test_settings_on_linux(mocker):
    mocker.patch.object(sys, 'platform', 'linux')
    settings = SettingsModel()
    assert settings.get_comm_port() == '/dev/ttyUSB0'


def test_settings_model_setters():
    settings = SettingsModel()
    settings.set_server_ip("192.168.50.10")
    assert settings.get_server_ip() == "192.168.50.10"
    assert settings.get_server_ip() != "192.168.0.115"

    settings.set_chipcontroll_interval(2000)
    assert settings.get_chipcontroll_interval() == 2000

    settings.set_chipcontroll_wait_after_read(3000)
    assert settings.get_chipcontroll_wait_after_read() == 3000

    settings.set_show_result_max_display_time(45000)
    assert settings.get_show_result_max_display_time() == 45000

    settings.set_auto_maximize_opening_window(False)
    assert settings.get_auto_maximize_opening_window() == False

    settings.set_auto_maximize_opening_window(True)
    assert settings.get_auto_maximize_opening_window() == True

    settings.set_auto_resize_window(False)
    assert settings.get_auto_resize_window() == False

    settings.set_auto_resize_window(True)
    assert settings.get_auto_resize_window() == True

    settings.set_comm_port('COM1')
    assert settings.get_comm_port() == 'COM1'


def test_save_config():
    settings = SettingsModel()
    settings \
        .set_server_ip("192.168.5.10") \
        .set_chipcontroll_interval(2500) \
        .set_chipcontroll_wait_after_read(3500) \
        .set_show_result_max_display_time(20000) \
        .set_auto_maximize_opening_window(False) \
        .set_auto_resize_window(False) \
        .set_comm_port('COM9')
    settings.save_config()
    savedsettings = SettingsModel()
    assert savedsettings.get_server_ip() == "192.168.5.10"
    assert savedsettings.get_chipcontroll_interval() == 2500
    assert savedsettings.get_chipcontroll_wait_after_read() == 3500
    assert savedsettings.get_show_result_max_display_time() == 20000
    assert savedsettings.get_auto_maximize_opening_window() == False
    assert savedsettings.get_auto_resize_window() == False
    assert savedsettings.get_comm_port() == 'COM9'


def test_get_entry_site_username_default_is_bool_false():
    settings = SettingsModel()
    assert settings.get_entry_site_username() == False


def test_get_entry_site_password_default_is_bool_false():
    settings = SettingsModel()
    assert settings.get_entry_site_password() == False


def test_entry_site_username_setter_getter_roundtrip():
    settings = SettingsModel()
    settings.set_entry_site_username("racer1").set_entry_site_password("secret")
    assert settings.get_entry_site_username() == "racer1"
    assert settings.get_entry_site_password() == "secret"


def test_result_send_defaults():
    settings = SettingsModel()
    assert settings.get_result_send_mode() == SettingsModel.RESULT_SEND_MODE_ONLINE
    assert settings.get_offline_result_file() == 'offline-results.csv'


def test_result_send_setters_are_fluent():
    settings = SettingsModel()
    result = settings \
        .set_result_send_mode(SettingsModel.RESULT_SEND_MODE_OFFLINE) \
        .set_offline_result_file('/tmp/race.csv')
    assert result is settings
    assert settings.get_result_send_mode() == SettingsModel.RESULT_SEND_MODE_OFFLINE
    assert settings.get_offline_result_file() == '/tmp/race.csv'


def test_result_send_save_config():
    SettingsModel() \
        .set_result_send_mode(SettingsModel.RESULT_SEND_MODE_OFFLINE) \
        .set_offline_result_file('D:\\results\\race.csv') \
        .save_config()
    savedsettings = SettingsModel()
    assert savedsettings.get_result_send_mode() == SettingsModel.RESULT_SEND_MODE_OFFLINE
    assert savedsettings.get_offline_result_file() == 'D:\\results\\race.csv'


def test_password_with_percent_sign_is_saved_and_read_back():
    SettingsModel().set_entry_site_password('ti%tok').save_config()

    assert SettingsModel().get_entry_site_password() == 'ti%tok'
