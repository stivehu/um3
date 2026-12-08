import base64
import datetime
import re

import pytest

from src.Timesync.src.TimeClient import TimeClient
from tests.acceptance.fake_server import FakeTimeServer

SERVER_TIME = 1767225600.0
TIME_SERVER_HOST = '127.0.0.1'
UNRESOLVABLE_SERVER = 'idomero.invalid'
TIME_SYNC_PASSWORD = 'kozos-idoszinkron-jelszo'
OTHER_PASSWORD = 'tamado-jelszava'


@pytest.fixture
def time_server(monkeypatch):
    server = FakeTimeServer(SERVER_TIME, TIME_SYNC_PASSWORD)
    server.start()
    # a TimeClient a 99-es (privilegizált) portot használja, a teszt szerver szabad porton fut
    monkeypatch.setattr(TimeClient.__init__, '__defaults__', ('localhost', server.port, ''))
    yield server
    server.stop()


@pytest.fixture
def um_conf(um_conf, time_server, request):
    um_conf.set(serverip=getattr(request, 'param', TIME_SERVER_HOST), timesyncpassword=TIME_SYNC_PASSWORD)
    return um_conf


@pytest.fixture
def system_clock(monkeypatch):
    # a rendszeridőt állító parancsot (sudo date / PowerShell Set-Date) soha nem futtatjuk le
    commands = []
    monkeypatch.setattr('src.Timesync.src.TimeClient.os.system', commands.append)
    monkeypatch.setattr(TimeClient, 'last_synced_at', None)
    return commands


POWERSHELL_TIME_FORMAT = '%Y-%m-%d %H:%M:%S'


def _decode_powershell(encoded):
    return base64.b64decode(encoded).decode('utf-16-le')


def commanded_time(command):
    # Linuxon `sudo date -s @<epoch>`, Windowson kétszeresen kódolt PowerShell Set-Date
    if command.startswith('powershell'):
        outer_script = _decode_powershell(command.split()[-1])
        inner_script = _decode_powershell(re.search(r"'-EncodedCommand','([^']+)'", outer_script).group(1))
        local_time = re.search(r"Set-Date -Date '([^']+)'", inner_script).group(1)
        return datetime.datetime.strptime(local_time, POWERSHELL_TIME_FORMAT).timestamp()
    return int(re.search(r'@(\d+)', command).group(1))


def status_message(main_window):
    return main_window.ui.statusbar.currentMessage()


def test_clock_is_set_to_server_time(main_window, system_clock, click):
    click(main_window.ui.timesyncPushButton)

    assert status_message(main_window).startswith('Kapott idő:')
    assert len(system_clock) == 1
    assert commanded_time(system_clock[0]) == SERVER_TIME


def test_offline_result_window_shows_last_clock_sync(main_window, system_clock, um_conf, click):
    um_conf.set(resultsendmode='offline')
    click(main_window.ui.timesyncPushButton)

    click(main_window.ui.sendresultPushButton)

    assert 'Last clock sync:' in main_window.sendresultWindow.windowTitle()


def test_stopped_time_server_is_reported(main_window, system_clock, time_server, click):
    time_server.stop()

    click(main_window.ui.timesyncPushButton)

    assert status_message(main_window) == 'Connection Refused Error'
    assert system_clock == []
    assert TimeClient.last_synced_at is None


@pytest.mark.parametrize('um_conf', [UNRESOLVABLE_SERVER], indirect=True)
def test_mistyped_server_address_is_reported(main_window, system_clock, click):
    click(main_window.ui.timesyncPushButton)

    assert status_message(main_window).startswith('Connection error')
    assert system_clock == []
    assert main_window.isVisible()


def test_not_answering_time_server_does_not_freeze_the_desk(main_window, system_clock, time_server, click):
    time_server.answering = False

    click(main_window.ui.timesyncPushButton)

    assert status_message(main_window).startswith('Connection error')
    assert system_clock == []


def test_time_server_closing_without_answer_is_reported(main_window, system_clock, time_server, click):
    time_server.answering = False
    time_server.hold_seconds = 0

    click(main_window.ui.timesyncPushButton)

    assert status_message(main_window) == 'Invalid answer from the time server'
    assert system_clock == []


@pytest.mark.parametrize('um_conf', [UNRESOLVABLE_SERVER], indirect=True)
def test_time_sync_uses_server_address_just_set_in_settings(main_window, system_clock, qtbot, click):
    click(main_window.ui.settingPushButton)
    settings = main_window.settingsWindow
    settings.ui.serverIpLineEdit.clear()
    qtbot.keyClicks(settings.ui.serverIpLineEdit, TIME_SERVER_HOST)
    click(settings.ui.savePushButton)
    click(settings.ui.closePushButton)

    click(main_window.ui.timesyncPushButton)

    assert status_message(main_window).startswith('Kapott idő:')
    assert len(system_clock) == 1


@pytest.mark.parametrize('server_time', ['inf', 'nan'])
def test_invalid_time_from_server_is_rejected(main_window, system_clock, time_server, click, server_time):
    # a 99-es porton bárki válaszolhat a hálózaton: a hibás válasz ne állítsa le a pultot
    time_server.server_time = server_time

    click(main_window.ui.timesyncPushButton)

    assert status_message(main_window) == 'Invalid answer from the time server'
    assert system_clock == []
    assert TimeClient.last_synced_at is None


def test_time_server_with_other_password_is_rejected(main_window, system_clock, time_server, click):
    # a LAN-on bárki elindíthat egy időszervert: a pult csak a közös jelszót ismerőnek hisz
    time_server.password = OTHER_PASSWORD

    click(main_window.ui.timesyncPushButton)

    assert status_message(main_window) == 'Time server authentication failed'
    assert system_clock == []
    assert TimeClient.last_synced_at is None


def test_time_sync_without_password_in_um_conf_is_refused(main_window, system_clock, um_conf, click):
    um_conf.set(timesyncpassword='')

    click(main_window.ui.timesyncPushButton)

    assert status_message(main_window) == 'No time sync password set'
    assert system_clock == []
    assert TimeClient.last_synced_at is None
