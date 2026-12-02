from src.models.GenderModel import GenderModel

genders = [{"id": 1, "name": "Férfi"}, {"id": 2, "name": "Nő"}]


def test_gender_names_and_index(mocker):
    mocker.patch('src.models.GenderModel.RemoteApiModel.sendAjaxRequest', return_value=genders)
    genderModel = GenderModel()
    assert genderModel.error is None
    assert genderModel.get_gender_names() == ["Férfi", "Nő"]
    assert genderModel.get_gender_index() == [1, 2]


def test_gender_server_error(mocker):
    mocker.patch('src.models.GenderModel.RemoteApiModel.sendAjaxRequest', return_value=None)
    genderModel = GenderModel()
    assert genderModel.error == "Server error"
    assert genderModel.get_gender_names() == []
    assert genderModel.get_gender_index() is None


def test_gender_non_list_response(mocker):
    mocker.patch('src.models.GenderModel.RemoteApiModel.sendAjaxRequest', return_value=5)
    genderModel = GenderModel()
    assert genderModel.get_gender_names() == []
    assert genderModel.get_gender_index() == []
