import hashlib
import hmac

import pytest

from src.Timesync.src.TimeServer import CLIENT_TIMEOUT_SECONDS, TimeServer

PASSWORD = 'kozos-jelszo'


def test_run_accepts_multiple_clients_sequentially(mocker):
    fake_listen_socket = mocker.Mock()
    mocker.patch('src.Timesync.src.TimeServer.socket.socket', return_value=fake_listen_socket)

    first_conn = mocker.Mock()
    first_conn.recv.side_effect = [b'ping', b'']

    fake_listen_socket.accept.side_effect = [
        (first_conn, ('127.0.0.1', 1)),
        OSError('stop'),
    ]

    server = TimeServer(password=PASSWORD)

    with pytest.raises(OSError):
        server.run()

    assert fake_listen_socket.accept.call_count == 2


def test_answer_is_signed_with_password(mocker):
    fake_listen_socket = mocker.Mock()
    mocker.patch('src.Timesync.src.TimeServer.socket.socket', return_value=fake_listen_socket)
    mocker.patch('src.Timesync.src.TimeServer.time.time', return_value=2000.5)
    conn = mocker.Mock()
    conn.recv.side_effect = [b'1000.0 a1b2c3', b'']
    fake_listen_socket.accept.side_effect = [(conn, ('127.0.0.1', 1)), OSError('stop')]
    server = TimeServer(password=PASSWORD)

    with pytest.raises(OSError):
        server.run()

    message = '2000.5 1000.0 a1b2c3'
    signature = hmac.new(PASSWORD.encode(), message.encode(), hashlib.sha256).hexdigest()
    conn.sendall.assert_called_once_with(f'{message} {signature}'.encode())


def test_server_without_password_does_not_start(mocker):
    socket_mock = mocker.patch('src.Timesync.src.TimeServer.socket.socket')

    with pytest.raises(ValueError):
        TimeServer()

    socket_mock.assert_not_called()


@pytest.mark.parametrize('error', [ConnectionResetError(104, 'Connection reset by peer'), TimeoutError('timed out')])
def test_broken_client_connection_does_not_stop_the_server(mocker, error):
    # egy LAN-ról nyitva hagyott vagy eldobott kapcsolat ne állítsa le a pultok szinkronját
    fake_listen_socket = mocker.Mock()
    mocker.patch('src.Timesync.src.TimeServer.socket.socket', return_value=fake_listen_socket)
    broken_conn = mocker.Mock()
    broken_conn.recv.side_effect = error
    next_conn = mocker.Mock()
    next_conn.recv.side_effect = [b'1000.0 a1b2c3', b'']
    fake_listen_socket.accept.side_effect = [(broken_conn, ('10.0.0.66', 1)), (next_conn, ('10.0.0.2', 1)),
                                             OSError('stop')]
    server = TimeServer(password=PASSWORD)

    with pytest.raises(OSError):
        server.run()

    broken_conn.settimeout.assert_called_once_with(CLIENT_TIMEOUT_SECONDS)
    broken_conn.close.assert_called_once()
    next_conn.sendall.assert_called_once()
    next_conn.close.assert_called_once()
