import socket

import pytest

from src.chafonrfid.transport import BaseTransport, MockTransport, TcpTransport


def test_base_transport_cannot_be_instantiated():
    with pytest.raises(NotImplementedError):
        BaseTransport()


def test_mock_transport_reads_sequentially():
    transport = MockTransport([1, 2, 3, 4])
    assert transport.read_bytes(2) == b'\x01\x02'
    assert transport.read() == b'\x03\x04'
    assert transport.read_bytes(1) == b''
    transport.write(b'\x00')
    transport.close()


def test_read_frame_uses_length_prefix():
    transport = MockTransport([2, 0xAA, 0xBB, 0xCC])
    assert transport.read_frame() == bytearray([2, 0xAA, 0xBB])


def test_tcp_transport(mocker):
    sock = mocker.Mock()
    mocker.patch('src.chafonrfid.transport.socket.socket', return_value=sock)
    sock.recv.return_value = b'\x01'

    transport = TcpTransport('10.0.0.1', 6000, timeout=2, auto_connect=True)

    sock.setsockopt.assert_called_once_with(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
    sock.settimeout.assert_called_once_with(2)
    sock.connect.assert_called_once_with(('10.0.0.1', 6000))
    assert transport.read_bytes(5) == b'\x01'
    sock.recv.assert_called_once_with(5)
    transport.write(b'\x02')
    sock.sendall.assert_called_once_with(b'\x02')
    transport.close()
    sock.close.assert_called_once()


def test_tcp_transport_without_auto_connect(mocker):
    sock = mocker.Mock()
    mocker.patch('src.chafonrfid.transport.socket.socket', return_value=sock)
    TcpTransport('10.0.0.1', 6000)
    sock.connect.assert_not_called()
