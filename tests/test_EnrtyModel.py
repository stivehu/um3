from src.models.EnrtyModel import EntryModel


def test_check_id_is_exists_true(mocker):
    mocker.patch('src.models.EnrtyModel.RemoteApiModel.sendAjaxRequest', return_value={'id': 1})
    entryModel = EntryModel()
    assert entryModel.check_id_is_exists('rfid', 1) is True


def test_check_id_is_exists_false(mocker):
    mocker.patch('src.models.EnrtyModel.RemoteApiModel.sendAjaxRequest', return_value=None)
    entryModel = EntryModel()
    assert entryModel.check_id_is_exists('rfid', 1) is None
    assert entryModel.errors == "Id not exists"


def test_get_error_messages_no_error():
    entryModel = EntryModel()
    assert entryModel.get_error_messages() == []


def test_get_error_messages_with_remote_error():
    entryModel = EntryModel()
    entryModel._EntryModel__remoteApi.error = "Szerver hiba"
    assert entryModel.get_error_messages() == ["Szerver hiba"]


def test_create_new_entry_strips_internal_fields(mocker):
    send = mocker.patch('src.models.EnrtyModel.RemoteApiModel.sendAjaxRequest',
                        return_value={'id': 7, 'rfid2': 'X', 'fragment': 'f', 'startnum': '100'})
    entryModel = EntryModel()
    assert entryModel.create_new_entry({'startnum': '100'}) == {'startnum': '100'}
    assert send.call_args.args[1:] == ('post', {'startnum': '100'})


def test_create_new_entry_returns_none_on_error(mocker):
    mocker.patch('src.models.EnrtyModel.RemoteApiModel.sendAjaxRequest', return_value=None)
    assert EntryModel().create_new_entry({}) is None


def test_setinthebox_sends_request_only_for_existing_id(mocker):
    send = mocker.patch('src.models.EnrtyModel.RemoteApiModel.sendAjaxRequest', return_value={'id': 1})
    EntryModel().setinthebox('startnum', 100)
    assert send.call_count == 2
    assert 'setinthebox?mode=startnum&id=100' in send.call_args.args[0]


def test_setinthebox_skips_unknown_id(mocker):
    send = mocker.patch('src.models.EnrtyModel.RemoteApiModel.sendAjaxRequest', return_value=None)
    entryModel = EntryModel()
    entryModel.setinthebox('rfid', 'ABC')
    assert send.call_count == 1
    assert entryModel.errors == "Id not exists"


def test_read_entry_from_startnum_copies_status_code(mocker):
    def fake_send(self, link, *args):
        self.status_code = 404
        return None
    mocker.patch('src.models.EnrtyModel.RemoteApiModel.sendAjaxRequest', fake_send)
    entryModel = EntryModel()
    assert entryModel.read_entry_from_startnum(100) is None
    assert entryModel.status_code == 404


def test_update_rfid_from_startnum_copies_status_and_error(mocker):
    def fake_send(self, link, *args):
        self.status_code = 401
        self.error = "Unauthorized"
        return None
    mocker.patch('src.models.EnrtyModel.RemoteApiModel.sendAjaxRequest', fake_send)
    entryModel = EntryModel()
    assert entryModel.update_rfid_from_startnum(100, 'ABC') is None
    assert entryModel.status_code == 401
    assert entryModel.error == "Unauthorized"


def test_checkentryResult():
    entryModel = EntryModel()
    ok = {'response': {'firstname': 'Elek', 'lastname': 'Teszt', 'distance': '10 km'}}
    assert entryModel.checkentryResult(ok) is True
    assert entryModel.checkentryResult(None) is False
    assert entryModel.checkentryResult({}) is False
    assert entryModel.checkentryResult({'response': {'firstname': 'Elek', 'lastname': 'Teszt'}}) is False


def test_loginSite_builds_login_form(mocker):
    login = mocker.patch('src.models.EnrtyModel.RemoteApiModel.login', return_value=True)
    assert EntryModel().loginSite('user', 'secret') is True
    login.assert_called_once_with({'login-form[login]': 'user', 'login-form[password]': 'secret'})
