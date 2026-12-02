import base64
import datetime
import hashlib
import hmac
import re
import socket

import pytest

from src.Timesync.src.TimeClient import CONNECTION_TIMEOUT_SECONDS, MAX_ROUND_TRIP_SECONDS, TimeClient

PASSWORD = 'kozos-jelszo'
OTHER_PASSWORD = 'tamado-jelszava'
NONCE = 'a1b2c3'
OLD_NONCE = 'egy-korabbi-keres-nonce-a'


@pytest.fixture(autouse=True)
def fixed_nonce(mocker):
    mocker.patch('src.Timesync.src.TimeClient.secrets.token_hex', return_value=NONCE)


def _signed_answer(server_time, request_time, password=PASSWORD, nonce=NONCE):
    message = f'{server_time} {request_time} {nonce}'
    signature = hmac.new(password.encode(), message.encode(), hashlib.sha256).hexdigest()
    return f'{message} {signature}'.encode()


def _decode_powershell_command(command):
    encoded = re.search(r'-EncodedCommand[\'",\s]*([A-Za-z0-9+/=]+)', command).group(1)
    return base64.b64decode(encoded).decode('utf-16-le')


def test_run_compensates_half_round_trip_delay(mocker):
    client = TimeClient(password=PASSWORD)
    fake_socket = mocker.Mock()
    fake_socket.recv.return_value = _signed_answer('1000.3', '1000.0')
    mocker.patch('src.Timesync.src.TimeClient.socket.socket', return_value=fake_socket)
    mocker.patch('src.Timesync.src.TimeClient.time.time', side_effect=[1000.0, 1000.4])
    set_time_mock = mocker.patch.object(client, 'set_time')

    client.run()

    set_time_mock.assert_called_once_with(pytest.approx(1000.5))


def test_set_time_on_windows_requests_uac_elevation_and_sets_date(mocker):
    client = TimeClient(password=PASSWORD)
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
    client = TimeClient(password=PASSWORD)
    mocker.patch('src.Timesync.src.TimeClient.sys.platform', 'linux')
    system_mock = mocker.patch('src.Timesync.src.TimeClient.os.system')

    client.set_time(1700000000)

    command = system_mock.call_args.args[0]
    assert 'sudo date' in command
    assert 'powershell' not in command


def test_run_records_last_synced_at_on_success(mocker):
    mocker.patch.object(TimeClient, 'last_synced_at', None)
    client = TimeClient(password=PASSWORD)
    fake_socket = mocker.Mock()
    fake_socket.recv.return_value = _signed_answer('1000.3', '1000.0')
    mocker.patch('src.Timesync.src.TimeClient.socket.socket', return_value=fake_socket)
    mocker.patch('src.Timesync.src.TimeClient.time.time', return_value=1000.0)
    mocker.patch.object(client, 'set_time')

    client.run()

    assert isinstance(TimeClient.last_synced_at, datetime.datetime)


def test_run_keeps_last_synced_at_on_connection_refused(mocker):
    mocker.patch.object(TimeClient, 'last_synced_at', None)
    client = TimeClient(password=PASSWORD)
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
    client = TimeClient(password=PASSWORD)
    fake_socket = mocker.Mock()
    fake_socket.connect.side_effect = error
    mocker.patch('src.Timesync.src.TimeClient.socket.socket', return_value=fake_socket)

    client.run()

    assert TimeClient.last_synced_at is None
    assert client.error == "Connection error: %s" % error


def test_run_sets_connection_timeout(mocker):
    client = TimeClient(password=PASSWORD)
    fake_socket = mocker.Mock()
    fake_socket.recv.return_value = _signed_answer('1000.3', '1000.0')
    mocker.patch('src.Timesync.src.TimeClient.socket.socket', return_value=fake_socket)
    mocker.patch('src.Timesync.src.TimeClient.time.time', return_value=1000.0)
    mocker.patch.object(client, 'set_time')

    client.run()

    fake_socket.settimeout.assert_called_once_with(CONNECTION_TIMEOUT_SECONDS)


def test_run_reports_empty_answer(mocker):
    mocker.patch.object(TimeClient, 'last_synced_at', None)
    client = TimeClient(password=PASSWORD)
    fake_socket = mocker.Mock()
    fake_socket.recv.return_value = b''
    mocker.patch('src.Timesync.src.TimeClient.socket.socket', return_value=fake_socket)
    set_time_mock = mocker.patch.object(client, 'set_time')

    client.run()

    set_time_mock.assert_not_called()
    assert TimeClient.last_synced_at is None
    assert client.error == "Invalid answer from the time server"


def test_run_sends_request_time_with_nonce(mocker):
    client = TimeClient(password=PASSWORD)
    fake_socket = mocker.Mock()
    fake_socket.recv.return_value = _signed_answer('1000.3', '1000.0')
    mocker.patch('src.Timesync.src.TimeClient.socket.socket', return_value=fake_socket)
    mocker.patch('src.Timesync.src.TimeClient.time.time', return_value=1000.0)
    mocker.patch.object(client, 'set_time')

    client.run()

    fake_socket.sendall.assert_called_once_with(b'1000.0 ' + NONCE.encode())


def test_run_without_password_does_not_connect(mocker):
    mocker.patch.object(TimeClient, 'last_synced_at', None)
    client = TimeClient()
    socket_mock = mocker.patch('src.Timesync.src.TimeClient.socket.socket')
    set_time_mock = mocker.patch.object(client, 'set_time')

    client.run()

    socket_mock.assert_not_called()
    set_time_mock.assert_not_called()
    assert TimeClient.last_synced_at is None
    assert client.error == "No time sync password set"


@pytest.mark.parametrize('answer', [
    _signed_answer('1000.3', '1000.0', password=OTHER_PASSWORD),
    # egy korábbi kérésre adott, jól aláírt válasz visszajátszása
    _signed_answer('1000.3', '1000.0', nonce=OLD_NONCE),
    # régi, aláírás nélküli időszerver: csak visszaküldi a kérést
    b'1000.3 1000.0 ' + NONCE.encode(),
    b'1000.3 1000.0 ' + NONCE.encode() + ' árvíztűrő'.encode(),
], ids=['other-password', 'replayed', 'unsigned', 'non-ascii-signature'])
def test_run_rejects_unauthenticated_answer(mocker, answer):
    mocker.patch.object(TimeClient, 'last_synced_at', None)
    client = TimeClient(password=PASSWORD)
    fake_socket = mocker.Mock()
    fake_socket.recv.return_value = answer
    mocker.patch('src.Timesync.src.TimeClient.socket.socket', return_value=fake_socket)
    mocker.patch('src.Timesync.src.TimeClient.time.time', return_value=1000.0)
    set_time_mock = mocker.patch.object(client, 'set_time')

    client.run()

    set_time_mock.assert_not_called()
    assert TimeClient.last_synced_at is None
    assert client.error == "Time server authentication failed"


def test_run_rejects_answer_delayed_on_the_network(mocker):
    # a hálózaton visszatartott, de hiteles válasz az RTT felével elállítaná az órát
    mocker.patch.object(TimeClient, 'last_synced_at', None)
    client = TimeClient(password=PASSWORD)
    fake_socket = mocker.Mock()
    fake_socket.recv.return_value = _signed_answer('1000.3', '1000.0')
    mocker.patch('src.Timesync.src.TimeClient.socket.socket', return_value=fake_socket)
    mocker.patch('src.Timesync.src.TimeClient.time.time', side_effect=[1000.0, 1000.0 + MAX_ROUND_TRIP_SECONDS + 0.1])
    set_time_mock = mocker.patch.object(client, 'set_time')

    client.run()

    set_time_mock.assert_not_called()
    assert TimeClient.last_synced_at is None
    assert client.error == "Time server answered too slowly"
