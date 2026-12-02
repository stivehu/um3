import json
import os

import pytest

from src.models.EntrypickupModel import EntrypickupModel


def test_check_format():
    fixture_path = os.path.join(os.path.dirname(__file__), "fixtures", "entries-pickedup.json")
    with open(fixture_path) as json_file:
        okresult = json.load(json_file)
        assert EntrypickupModel.checkFormat(okresult) == True
    badresult = okresult
    for removeitem in {"distance", "startnum", "firstname", "lastname", "gender", "agegroup", "pickedUp",
                       "pickedupstate"}:
        badresult.pop(removeitem, None)
        assert EntrypickupModel.checkFormat(badresult) == False
    assert EntrypickupModel.checkFormat(None) == False


def _fake_send_with_error(error):
    def fake_send(self, link, *args):
        self.error = error
        return {'link': link}
    return fake_send


@pytest.mark.parametrize("method, args, url_part", [
    ('get_entry_from_rfid', ('ABC',), 'view-by-rfid?rfid=ABC'),
    ('create_entry_timestamp_from_rfid', ('ABC', 'uuid-1'), 'create-timestamp-from-rfid?rfid=ABC&event_uuid=uuid-1'),
    ('updateEntryPickedUp', ('ABC',), 'update-by-rfid?rfid=ABC&state=up'),
    ('updateEntryPickedDown', ('ABC',), 'update-by-rfid?rfid=ABC&state=down'),
])
def test_requests_use_url_and_copy_error(mocker, method, args, url_part):
    mocker.patch('src.models.EntrypickupModel.RemoteApiModel.sendAjaxRequest', _fake_send_with_error("IO error"))
    model = EntrypickupModel()
    result = getattr(model, method)(*args)
    assert url_part in result['link']
    assert model.error == "IO error"


def test_check_format_rejects_non_dict():
    assert EntrypickupModel.checkFormat([]) is False
    assert EntrypickupModel.checkFormat('{"startnum": 1}') is False
