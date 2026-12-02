from unittest.mock import MagicMock

import serial.serialutil

from src.chafonrfid.Chafonrfid import Chafonrfid
from src.chafonrfid.response import G2_TAG_INVENTORY_STATUS_COMPLETE, G2_TAG_INVENTORY_STATUS_MORE_FRAMES


def test_get_tid_read_timeout_closes_port(mocker):
    transport = MagicMock()
    transport.read_frame.side_effect = TimeoutError('Nem érkezett válasz a soros porton (timeout)')
    mocker.patch.object(Chafonrfid, 'open_port', return_value=transport)

    chafon = Chafonrfid()
    result = chafon.get_tid()

    assert result is None
    assert chafon.error == "olvasási hiba"
    transport.close.assert_called_once()



def _frame(status, *epcs):
    frame = MagicMock()
    frame.result_status = status
    frame.get_tag.return_value = [MagicMock(epc=bytes.fromhex(epc)) for epc in epcs]
    return frame


def _patch_frames(mocker, *frames):
    transport = MagicMock()
    mocker.patch.object(Chafonrfid, 'open_port', return_value=transport)
    mocker.patch('src.chafonrfid.Chafonrfid.G2InventoryResponseFrame18', side_effect=list(frames))
    return transport


def test_open_port_returns_none_on_serial_exception(mocker):
    mocker.patch('src.chafonrfid.Chafonrfid.SerialTransport', side_effect=serial.serialutil.SerialException())
    assert Chafonrfid('/dev/nincs').open_port() is None


def test_get_tid_without_port_sets_error(mocker):
    mocker.patch.object(Chafonrfid, 'open_port', return_value=None)
    chafon = Chafonrfid()
    assert chafon.get_tid() is None
    assert chafon.error == "olvasási hiba"


def test_get_tid_single_tag_returns_uppercase_epc(mocker):
    transport = _patch_frames(mocker, _frame(G2_TAG_INVENTORY_STATUS_COMPLETE, 'e2003412ab'))
    chafon = Chafonrfid()
    assert chafon.get_tid() == 'E2003412AB'
    assert chafon.error is None
    transport.write.assert_called_once()
    transport.close.assert_called_once()


def test_get_tid_reads_all_frames_while_more_frames(mocker):
    _patch_frames(mocker,
                  _frame(G2_TAG_INVENTORY_STATUS_MORE_FRAMES),
                  _frame(G2_TAG_INVENTORY_STATUS_COMPLETE, 'abcd'))
    assert Chafonrfid().get_tid() == 'ABCD'


def test_get_tid_multiple_tags_sets_error(mocker):
    _patch_frames(mocker, _frame(G2_TAG_INVENTORY_STATUS_COMPLETE, 'abcd', 'ef01'))
    chafon = Chafonrfid()
    assert chafon.get_tid() is None
    assert chafon.error == "Több chip!"


def test_get_tid_no_tag_returns_none_without_error(mocker):
    _patch_frames(mocker, _frame(G2_TAG_INVENTORY_STATUS_COMPLETE))
    chafon = Chafonrfid()
    assert chafon.get_tid() is None
    assert chafon.error is None
