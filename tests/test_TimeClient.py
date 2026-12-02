import base64
import datetime
import re
import socket

import pytest

from src.Timesync.src.TimeClient import CONNECTION_TIMEOUT_SECONDS, TimeClient


def _decode_powershell_command(command):
    encoded = re.search(r'-EncodedCommand[\'",\s]*([A-Za-z0-9+/=]+)', command).group(1)
    return base64.b64decode(encoded).decode('utf-16-le')


def test_run_compensates_half_round_trip_delay(mocker):
    client = TimeClient()
    fake_socket = mocker.Mock()
    fake_socket.recv.return_value = b'1000.3 1000.0'
    mocker.patch('src.Timesync.src.TimeClient.socket.socket', return_value=fake_socket)
    mocker.patch('src.Timesync.src.TimeClient.time.time', side_effect=[1000.0, 1000.6])
    set_time_mock = mocker.patch.object(client, 'set_time')

    client.run()

    set_time_mock.assert_called_once_with(pytest.approx(1000.6))


def test_set_time_on_windows_requests_uac_elevation_and_sets_date(mocker):
    client = TimeClient()
    mocker.patch('src.Timesync.src.TimeClient.sys.platform', 'win32')
    system_mock = mocker.patch('src.Timesync.src.TimeClient.os.system')

    client.set_time(1700000000)

    command = system_mock.call_args.args[0]
    assert 'sudo' not in command
    assert 'powershell' in command

    outer_script = _decode_powershell_command(command)
    assert 'Start-Process' in outer_script
    assert '-Verb RunAs' in outer_script

    inner_script = _decode_powershell_command(outer_script)
    expected_local_time = datetime.datetime.fromtimestamp(1700000000).strftime('%Y-%m-%d %H:%M:%S')
    assert f"Set-Date -Date '{expected_local_time}'" in inner_script


def test_set_time_on_linux_uses_sudo_date(mocker):
    client = TimeClient()
    mocker.patch('src.Timesync.src.TimeClient.sys.platform', 'linux')
    system_mock = mocker.patch('src.Timesync.src.TimeClient.os.system')

    client.set_time(1700000000)

    command = system_mock.call_args.args[0]
    assert 'sudo date' in command
    assert 'powershell' not in command


def test_run_records_last_synced_at_on_success(mocker):
    mocker.patch.object(TimeClient, 'last_synced_at', None)
    client = TimeClient()
    fake_socket = mocker.Mock()
    fake_socket.recv.return_value = b'1000.3 1000.0'
    mocker.patch('src.Timesync.src.TimeClient.socket.socket', return_value=fake_socket)
    mocker.patch.object(client, 'set_time')

    client.run()

    assert isinstance(TimeClient.last_synced_at, datetime.datetime)


def test_run_keeps_last_synced_at_on_connection_refused(mocker):
    mocker.patch.object(TimeClient, 'last_synced_at', None)
    client = TimeClient()
    fake_socket = mocker.Mock()
    fake_socket.connect.side_effect = ConnectionRefusedError
    mocker.patch('src.Timesync.src.TimeClient.socket.socket', return_value=fake_socket)

    client.run()

    assert TimeClient.last_synced_at is None
    assert client.error == "Connection Refused Error"


@pytest.mark.parametrize('error', [socket.gaierror(-2, 'Name or service not known'), TimeoutError('timed out'),
                                   OSError(101, 'Network is unreachable')])
def test_run_reports_connection_errors(mocker, error):
    mocker.patch.object(TimeClient, 'last_synced_at', None)
    client = TimeClient()
    fake_socket = mocker.Mock()
    fake_socket.connect.side_effect = error
    mocker.patch('src.Timesync.src.TimeClient.socket.socket', return_value=fake_socket)

    client.run()

    assert TimeClient.last_synced_at is None
    assert client.error == "Connection error: %s" % error


def test_run_sets_connection_timeout(mocker):
    client = TimeClient()
    fake_socket = mocker.Mock()
    fake_socket.recv.return_value = b'1000.3 1000.0'
    mocker.patch('src.Timesync.src.TimeClient.socket.socket', return_value=fake_socket)
    mocker.patch.object(client, 'set_time')

    client.run()

    fake_socket.settimeout.assert_called_once_with(CONNECTION_TIMEOUT_SECONDS)


def test_run_reports_empty_answer(mocker):
    mocker.patch.object(TimeClient, 'last_synced_at', None)
    client = TimeClient()
    fake_socket = mocker.Mock()
    fake_socket.recv.return_value = b''
    mocker.patch('src.Timesync.src.TimeClient.socket.socket', return_value=fake_socket)
    set_time_mock = mocker.patch.object(client, 'set_time')

    client.run()

    set_time_mock.assert_not_called()
    assert TimeClient.last_synced_at is None
    assert client.error == "Invalid answer from the time server"
