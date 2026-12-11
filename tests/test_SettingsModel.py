import os
import sys

import pytest, pytest_mock
from src.models.SettingsModel import SettingsModel


@pytest.fixture(autouse=True)
def isolated_conf(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv('LOCALAPPDATA', str(tmp_path / 'localappdata'))


@pytest.fixture
def on_windows(mocker, tmp_path):
    mocker.patch.object(sys, 'platform', 'win32')
    return tmp_path / 'localappdata' / 'um3' / 'um.conf'


def test_config_is_saved_to_localappdata_on_windows(on_windows):
    SettingsModel().set_server_ip('10.0.0.1').save_config()

    assert on_windows.exists()
    assert not os.path.exists('um.conf')
    assert SettingsModel().get_server_ip() == '10.0.0.1'


def test_legacy_config_is_moved_to_localappdata_on_windows(on_windows):
    with open('um.conf', 'w') as config_file:
        config_file.write('[DEFAULT]\nserverip = 10.0.0.2\n')

    settings = SettingsModel()

    assert settings.get_server_ip() == '10.0.0.2'
    assert on_windows.exists()
    assert not os.path.exists('um.conf')


def test_legacy_config_is_copied_when_it_cannot_be_moved(on_windows, mocker):
    with open('um.conf', 'w') as config_file:
        config_file.write('[DEFAULT]\nserverip = 10.0.0.3\n')
    mocker.patch('src.models.SettingsModel.shutil.move', side_effect=PermissionError)

    settings = SettingsModel()

    assert settings.get_server_ip() == '10.0.0.3'
    assert on_windows.exists()


def test_existing_localappdata_config_wins_over_legacy(on_windows):
    on_windows.parent.mkdir(parents=True)
    on_windows.write_text('[DEFAULT]\nserverip = 10.0.0.4\n')
    with open('um.conf', 'w') as config_file:
        config_file.write('[DEFAULT]\nserverip = 10.0.0.5\n')

    assert SettingsModel().get_server_ip() == '10.0.0.4'
    assert os.path.exists('um.conf')


def test_config_stays_in_working_directory_on_linux(mocker):
    mocker.patch.object(sys, 'platform', 'linux')

    SettingsModel().save_config()

    assert os.path.exists('um.conf')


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


def test_time_sync_password_is_empty_by_default():
    assert SettingsModel().get_time_sync_password() == ''


def test_time_sync_password_is_saved_and_read_back():
    SettingsModel().set_time_sync_password('id%o-jelszo').save_config()

    assert SettingsModel().get_time_sync_password() == 'id%o-jelszo'


def test_all_main_window_buttons_are_enabled_by_default():
    settings = SettingsModel()

    assert all(settings.is_main_window_button_enabled(button) for button in SettingsModel.MAIN_WINDOW_BUTTONS)


def test_main_window_button_flags_are_written_to_um_conf():
    SettingsModel().save_config()

    with open('um.conf') as config_file:
        content = config_file.read()
    for button in SettingsModel.MAIN_WINDOW_BUTTONS:
        assert '%senabled = True' % button.lower() in content


@pytest.mark.parametrize('value, enabled', [
    ('False', False),
    ('false', False),
    ('no', False),
    ('0', False),
    ('True', True),
    ('yes', True),
    # elgépelt érték: inkább tiltott maradjon, mint hogy a pult el se induljon
    ('nemtom', False),
])
def test_main_window_button_flag_is_read_from_um_conf(value, enabled):
    with open('um.conf', 'w') as config_file:
        config_file.write('[DEFAULT]\nsettingPushButtonEnabled = %s\n' % value)

    settings = SettingsModel()

    assert settings.is_main_window_button_enabled('settingPushButton') is enabled
    assert settings.is_main_window_button_enabled('timesyncPushButton') is True
