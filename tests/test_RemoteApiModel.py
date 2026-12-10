import json

import pytest, pytest_mock

import src.models.SettingsModel
import requests

from src.models.RemoteApiModel import LOGIN_TIMEOUT_SECONDS, NO_CSRF_TOKEN_ERROR, RemoteApiModel
from src.models.SettingsModel import SettingsModel


def test_get_update_picking_bad_url():
    remoteApi = RemoteApiModel()
    assert None == remoteApi.get_update_pickeding_url('ABCEFG', "bad")


def test_get_agegroup_link(mocker):
    mocker.patch('src.models.SettingsModel.SettingsModel.get_server_ip', return_value="192.168.0.115")
    # SettingsModel.get_server_ip = MagicMock(return_value='192.168.0.115')
    remoteApiModel = RemoteApiModel()
    assert remoteApiModel.get_agegroup_link() == 'http://192.168.0.115/api/category/agegroup-index'


def test_get_update_pickeding_url(mocker):
    mocker.patch('src.models.SettingsModel.SettingsModel.get_server_ip', return_value="192.168.0.115")
    remoteApiModel = RemoteApiModel()
    assert remoteApiModel.get_update_pickeding_url('ABCED',
                                                   'up') == 'http://192.168.0.115/api/entry/update-by-rfid?rfid=ABCED&state=up'
    assert remoteApiModel.get_update_pickeding_url('ABCED',
                                                   'down') == 'http://192.168.0.115/api/entry/update-by-rfid?rfid=ABCED&state=down'
    assert remoteApiModel.get_update_pickeding_url('ABCED',
                                                   'down') == 'http://192.168.0.115/api/entry/update-by-rfid?rfid=ABCED&state=down'
    assert remoteApiModel.get_update_pickeding_url('ABCED', None) == None


def test_create_entry_timestamp_from_rfid_without_event_uuid(mocker):
    mocker.patch('src.models.SettingsModel.SettingsModel.get_server_ip', return_value="192.168.0.115")
    remoteApiModel = RemoteApiModel()
    assert remoteApiModel.create_entry_timestamp_from_rfid('ABCED') == \
           'http://192.168.0.115/api/entry/create-timestamp-from-rfid?rfid=ABCED'


def test_create_entry_timestamp_from_rfid_with_event_uuid(mocker):
    mocker.patch('src.models.SettingsModel.SettingsModel.get_server_ip', return_value="192.168.0.115")
    remoteApiModel = RemoteApiModel()
    assert remoteApiModel.create_entry_timestamp_from_rfid('ABCED', '3f2c9a4e-1b7d-4c2a-9e5f-0a1b2c3d4e5f') == \
           'http://192.168.0.115/api/entry/create-timestamp-from-rfid?rfid=ABCED' \
           '&event_uuid=3f2c9a4e-1b7d-4c2a-9e5f-0a1b2c3d4e5f'


def test_get_distance_data_url(mocker):
    mocker.patch('src.models.SettingsModel.SettingsModel.get_server_ip', return_value="192.168.0.115")
    remoteApiModel = RemoteApiModel()
    assert remoteApiModel.get_distance_data_url() == 'http://192.168.0.115/entry/get-distance-data'


def test_get_event_data_url(mocker):
    mocker.patch('src.models.SettingsModel.SettingsModel.get_server_ip', return_value="192.168.0.115")
    remoteApiModel = RemoteApiModel()
    assert remoteApiModel.get_event_data_url() == 'http://192.168.0.115/api/otherdata/view?id=1'


def test_sendAjaxRequest_returns_none_on_json_decode_error(mocker):
    mocker.patch('src.models.SettingsModel.SettingsModel.get_server_ip', return_value="192.168.0.115")
    remoteApiModel = RemoteApiModel()
    fake_response = mocker.Mock()
    fake_response.status_code = 200
    fake_response.json.side_effect = json.JSONDecodeError("msg", "doc", 0)
    mocker.patch.object(remoteApiModel._RemoteApiModel__session, 'get', return_value=fake_response)

    result = remoteApiModel.sendAjaxRequest('http://192.168.0.115/api/entry/create', 'get')

    assert result is None
    assert remoteApiModel.error == "Server error"


def test_sendAjaxRequest_handles_null_body_on_error_response(mocker):
    mocker.patch('src.models.SettingsModel.SettingsModel.get_server_ip', return_value="192.168.0.115")
    remoteApiModel = RemoteApiModel()
    fake_response = mocker.Mock()
    fake_response.status_code = 401
    fake_response.text = "null"
    mocker.patch.object(remoteApiModel._RemoteApiModel__session, 'get', return_value=fake_response)

    result = remoteApiModel.sendAjaxRequest('http://192.168.0.115/api/entry/view-from-startnum?startnum=1', 'get')

    assert result is None
    assert remoteApiModel.status_code == 401


def test_sendAjaxRequest_returns_none_on_io_error(mocker):
    mocker.patch('src.models.SettingsModel.SettingsModel.get_server_ip', return_value="192.168.0.115")
    remoteApiModel = RemoteApiModel()
    mocker.patch.object(remoteApiModel._RemoteApiModel__session, 'get', side_effect=IOError())

    result = remoteApiModel.sendAjaxRequest('http://192.168.0.115/api/entry/create', 'get')

    assert result is None
    assert remoteApiModel.error == "IO error"


def test_sendAjaxRequest_clears_previous_error_on_success(mocker):
    mocker.patch('src.models.SettingsModel.SettingsModel.get_server_ip', return_value="192.168.0.115")
    remoteApiModel = RemoteApiModel()
    mocker.patch.object(remoteApiModel._RemoteApiModel__session, 'get', side_effect=IOError())
    remoteApiModel.sendAjaxRequest('http://192.168.0.115/api/entry/view-from-rfid?rfid=ABCDEF', 'get')
    assert remoteApiModel.error == "IO error"
    fake_response = mocker.Mock()
    fake_response.status_code = 200
    fake_response.json.return_value = {}
    mocker.patch.object(remoteApiModel._RemoteApiModel__session, 'get', return_value=fake_response)

    remoteApiModel.sendAjaxRequest('http://192.168.0.115/api/entry/view-from-rfid?rfid=ABCDEF', 'get')

    assert remoteApiModel.error == ''


def _response(mocker, status_code, content=b'', reason='', json_body=None):
    response = mocker.Mock()
    response.status_code = status_code
    response._content = content
    response.reason = reason
    response.json.return_value = json_body
    return response


LOGIN_PAGE = b'<html><head><meta name="csrf-token" content="tok123"></head></html>'


def test_login_success_posts_csrf_token(mocker):
    mocker.patch('src.models.SettingsModel.SettingsModel.get_entry_site_url', return_value="http://entry")
    remoteApiModel = RemoteApiModel()
    session = remoteApiModel._RemoteApiModel__session
    mocker.patch.object(session, 'get', side_effect=[_response(mocker, 200, LOGIN_PAGE), _response(mocker, 200)])
    post = mocker.patch.object(session, 'post')

    assert remoteApiModel.login({'login-form[login]': 'u'}) is True
    post.assert_called_once_with('http://entry/myuser/login',
                                 data={'login-form[login]': 'u', '_csrf': 'tok123', 'ajax': 'login-form'},
                                 timeout=LOGIN_TIMEOUT_SECONDS)


def test_login_rejected_sets_error(mocker):
    mocker.patch('src.models.SettingsModel.SettingsModel.get_entry_site_url', return_value="http://entry")
    remoteApiModel = RemoteApiModel()
    session = remoteApiModel._RemoteApiModel__session
    mocker.patch.object(session, 'get', side_effect=[_response(mocker, 200, LOGIN_PAGE),
                                                     _response(mocker, 302, reason='Found')])
    mocker.patch.object(session, 'post')

    assert remoteApiModel.login({}) is False
    assert remoteApiModel.error == 'Found'
    assert remoteApiModel.status_code == 302


def test_login_page_unavailable_sets_error(mocker):
    mocker.patch('src.models.SettingsModel.SettingsModel.get_entry_site_url', return_value="http://entry")
    remoteApiModel = RemoteApiModel()
    mocker.patch.object(remoteApiModel._RemoteApiModel__session, 'get',
                        return_value=_response(mocker, 503, reason='Service Unavailable'))

    assert remoteApiModel.login({}) is False
    assert remoteApiModel.error == 'Service Unavailable'
    assert remoteApiModel.status_code == 503


def test_login_network_error_returns_false(mocker):
    mocker.patch('src.models.SettingsModel.SettingsModel.get_entry_site_url', return_value="http://entry")
    remoteApiModel = RemoteApiModel()
    mocker.patch.object(remoteApiModel._RemoteApiModel__session, 'get',
                        side_effect=requests.exceptions.ConnectTimeout())

    assert remoteApiModel.login({}) is False
    assert remoteApiModel.error == 'IO error'
    assert remoteApiModel.status_code == 0


@pytest.mark.parametrize('page', [b'<html><body>Karbantartas</body></html>',
                                  b'<html><head><meta name="csrf-token"></head></html>'])
def test_login_page_without_csrf_token_returns_false(mocker, page):
    mocker.patch('src.models.SettingsModel.SettingsModel.get_entry_site_url', return_value="http://entry")
    remoteApiModel = RemoteApiModel()
    session = remoteApiModel._RemoteApiModel__session
    mocker.patch.object(session, 'get', return_value=_response(mocker, 200, page))
    post = mocker.patch.object(session, 'post')

    assert remoteApiModel.login({}) is False
    assert remoteApiModel.error == NO_CSRF_TOKEN_ERROR
    post.assert_not_called()


@pytest.mark.parametrize("mode", ['put', 'post'])
def test_sendAjaxRequest_put_and_post(mocker, mode):
    mocker.patch('src.models.SettingsModel.SettingsModel.get_server_ip', return_value="192.168.0.115")
    remoteApiModel = RemoteApiModel()
    send = mocker.patch.object(remoteApiModel._RemoteApiModel__session, mode,
                               return_value=_response(mocker, 201, json_body={'id': 1}))

    assert remoteApiModel.sendAjaxRequest('http://x/api', mode, {'a': 1}) == {'id': 1}
    assert remoteApiModel.status_code == 201
    send.assert_called_once()


def test_sendAjaxRequest_error_message_from_body(mocker):
    mocker.patch('src.models.SettingsModel.SettingsModel.get_server_ip', return_value="192.168.0.115")
    remoteApiModel = RemoteApiModel()
    response = _response(mocker, 422)
    response.text = '{"message": "Hibás rajtszám"}'
    mocker.patch.object(remoteApiModel._RemoteApiModel__session, 'get', return_value=response)

    assert remoteApiModel.sendAjaxRequest('http://x/api') is None
    assert remoteApiModel.error == "Hibás rajtszám"
    assert remoteApiModel.status_code == 422


def test_sendAjaxRequest_empty_success_body_is_not_an_error(mocker):
    remoteApiModel = RemoteApiModel()
    response = _response(mocker, 200)
    response.content = b''
    response.json.side_effect = json.JSONDecodeError("Expecting value", "", 0)
    mocker.patch.object(remoteApiModel._RemoteApiModel__session, 'get', return_value=response)

    assert remoteApiModel.sendAjaxRequest('http://x/api/entry/update-by-rfid?rfid=A&state=up') is None
    assert remoteApiModel.error == ''
    assert remoteApiModel.status_code == 200


def test_sendAjaxRequest_keeps_redirect_status_with_empty_body(mocker):
    remoteApiModel = RemoteApiModel()
    response = _response(mocker, 302)
    response.text = ''
    mocker.patch.object(remoteApiModel._RemoteApiModel__session, 'get', return_value=response)

    assert remoteApiModel.sendAjaxRequest('http://x/api/entry/view-from-startnum?startnum=1') is None
    assert remoteApiModel.error == ''
    assert remoteApiModel.status_code == 302


def test_sendAjaxRequest_keeps_not_found_status_with_html_body(mocker):
    remoteApiModel = RemoteApiModel()
    response = _response(mocker, 404)
    response.text = '<html><body><h1>404 Not Found</h1></body></html>'
    mocker.patch.object(remoteApiModel._RemoteApiModel__session, 'get', return_value=response)

    assert remoteApiModel.sendAjaxRequest('http://x/api/entry/view-from-startnum?startnum=999') is None
    assert remoteApiModel.error == ''
    assert remoteApiModel.status_code == 404


def test_sendAjaxRequest_joins_validation_error_messages(mocker):
    remoteApiModel = RemoteApiModel()
    response = _response(mocker, 422)
    response.text = json.dumps([{'field': 'startnum', 'message': 'Startnum "101" has already been taken.'},
                                {'field': 'rfid', 'message': 'Rfid "ABC" has already been taken.'}])
    mocker.patch.object(remoteApiModel._RemoteApiModel__session, 'post', return_value=response)

    assert remoteApiModel.sendAjaxRequest('http://x/api/entry/create', 'post', {}) is None
    assert remoteApiModel.error == 'Startnum "101" has already been taken.\nRfid "ABC" has already been taken.'
    assert remoteApiModel.status_code == 422


def test_sendAjaxRequest_io_error_does_not_keep_previous_status_code(mocker):
    # a hívók a status_code alapján döntenek (pl. "Saved"): hálózati hibánál ne maradjon meg az előző 200
    mocker.patch('src.models.SettingsModel.SettingsModel.get_server_ip', return_value="192.168.0.115")
    remoteApiModel = RemoteApiModel()
    mocker.patch.object(remoteApiModel._RemoteApiModel__session, 'get',
                        return_value=_response(mocker, 200, content=b'{}', json_body={}))
    remoteApiModel.sendAjaxRequest('http://192.168.0.115/api/entry/listinthebox', 'get')
    mocker.patch.object(remoteApiModel._RemoteApiModel__session, 'get', side_effect=IOError())

    remoteApiModel.sendAjaxRequest('http://192.168.0.115/api/entry/listinthebox', 'get')

    assert remoteApiModel.status_code != 200
