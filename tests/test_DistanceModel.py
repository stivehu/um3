import datetime
from unittest.mock import patch, Mock

from src.models.DistanceModel import DistanceModel


def test_distance_model():
    distanceModel = DistanceModel()
    datetime_mock = Mock(wraps=datetime.datetime)
    datetime_mock.now.return_value = datetime.datetime(2020, 1, 1)
    with patch('datetime.datetime', new=datetime_mock):
        assert distanceModel.get_age_from_birthday('1978-02-05') == 42
        assert distanceModel.get_age_from_birthday('1900-02-05') == 120


distances = [{"id": 3, "name": "5 km"}, {"id": 4, "name": "10 km"}]


def test_distance_names_and_index(mocker):
    mocker.patch('src.models.DistanceModel.RemoteApiModel.sendAjaxRequest', return_value=distances)
    distanceModel = DistanceModel()
    assert distanceModel.error is None
    assert distanceModel.get_distance_names() == ["5 km", "10 km"]
    assert distanceModel.get_distance_index() == [3, 4]


def test_distance_server_error(mocker):
    mocker.patch('src.models.DistanceModel.RemoteApiModel.sendAjaxRequest', return_value=None)
    distanceModel = DistanceModel()
    assert distanceModel.error == "Server error"
    assert distanceModel.get_distance_names() == []
    assert distanceModel.get_distance_index() is None


def test_distance_non_list_response(mocker):
    mocker.patch('src.models.DistanceModel.RemoteApiModel.sendAjaxRequest', return_value=5)
    distanceModel = DistanceModel()
    assert distanceModel.get_distance_names() == []
    assert distanceModel.get_distance_index() == []
