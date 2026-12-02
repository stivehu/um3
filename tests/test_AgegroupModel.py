
from src.models.AgegroupModel import AgegroupModel
from tests.fixtures.jsons import distances
from src.models.RemoteApiModel import RemoteApiModel
import pytest,pytest_mock


def test_agegroup_empty_model(mocker):
    mocker.patch('src.models.AgegroupModel.RemoteApiModel.sendAjaxRequest', return_value=None)
    agegroupModel = AgegroupModel()
    assert agegroupModel.get_agegroup_names() == []
    assert agegroupModel.get_agegroup_from_index() == -1


def test_agegroup_names_sorted_by_sortid(mocker):
    mocker.patch('src.models.AgegroupModel.RemoteApiModel.sendAjaxRequest', return_value=distances)
    agegroupModel = AgegroupModel()
    assert agegroupModel.get_agegroup_names() == ['7-10 év', '11-14 év', '15-18 év', '19-30 év', '31-40 év',
                                                  '41-50 év',
                                                  '51-60 év', '61 év felettiek']
    assert agegroupModel.get_agegroup_index() == [2, 3, 10, 8, 6, 7, 5, 9]


def test_agegroup_model(mocker):
    mocker.patch('src.models.AgegroupModel.RemoteApiModel.sendAjaxRequest', return_value=distances)
    agegroupModel = AgegroupModel()
    assert agegroupModel.get_agegroup_from_age(42) == 7
    assert agegroupModel.get_agegroup_from_age(7) == 2
    assert agegroupModel.get_agegroup_from_age(8) == 2
    assert agegroupModel.get_agegroup_from_age(9) == 2
    assert agegroupModel.get_agegroup_from_age(10) == 2
    assert agegroupModel.get_agegroup_from_age(61) == 9
    assert agegroupModel.get_agegroup_from_age(62) == 9
    assert agegroupModel.get_agegroup_from_age(6) == None
    assert agegroupModel.get_agegroup_from_age(2) == None
    assert agegroupModel.get_agegroup_from_age(-2) == None


def test_agegroup_model_with_none_minage(mocker):
    open_agegroup = distances + [
        {"id": 11, "name": "Gyerek", "groupedheader_id": 2, "minage": None, "maxage": 6, "sortid": 0}]
    mocker.patch('src.models.AgegroupModel.RemoteApiModel.sendAjaxRequest', return_value=open_agegroup)
    agegroupModel = AgegroupModel()
    assert agegroupModel.get_agegroup_from_age(42) == 7
    assert agegroupModel.get_agegroup_from_age(0) == 11
    assert agegroupModel.get_agegroup_from_age(6) == 11
    assert agegroupModel.get_agegroup_from_age(7) == 2


def test_agegroup_model_with_none_maxage(mocker):
    open_agegroup = distances + [
        {"id": 11, "name": "Szenior", "groupedheader_id": 2, "minage": 62, "maxage": None, "sortid": 9}]
    mocker.patch('src.models.AgegroupModel.RemoteApiModel.sendAjaxRequest', return_value=open_agegroup)
    agegroupModel = AgegroupModel()
    assert agegroupModel.get_agegroup_from_age(42) == 7
    assert agegroupModel.get_agegroup_from_age(61) == 9
    assert agegroupModel.get_agegroup_from_age(200) == 11


def test_get_agegroup_index(mocker):

    mocker.patch('src.models.AgegroupModel.RemoteApiModel.sendAjaxRequest', return_value=distances)
    agegroupModel = AgegroupModel()
    agegroupModel.get_agegroup_names()
    assert agegroupModel.get_agegroup_from_index(7) == 5
    assert agegroupModel.get_agegroup_from_index(2) == 0
    assert agegroupModel.get_agegroup_from_index(10) == 2
    assert agegroupModel.get_agegroup_from_index(1) == -1
    assert agegroupModel.get_agegroup_from_index(11) == -1
    assert agegroupModel.get_agegroup_from_index(-2) == -1


def test_get_agegroup_from_age_returns_none_on_server_error(mocker):
    mocker.patch('src.models.AgegroupModel.RemoteApiModel.sendAjaxRequest', return_value=None)
    agegroupModel = AgegroupModel()
    assert agegroupModel.error == "Server error"
    assert agegroupModel.get_agegroup_from_age(42) is None


def test_agegroup_without_sortid_keeps_server_order(mocker):
    unsorted = [{"id": 5, "name": "B", "minage": 20, "maxage": 30},
                {"id": 4, "name": "A", "minage": 10, "maxage": 19}]
    mocker.patch('src.models.AgegroupModel.RemoteApiModel.sendAjaxRequest', return_value=unsorted)
    agegroupModel = AgegroupModel()
    assert agegroupModel.get_agegroup_names() == ['B', 'A']
    assert agegroupModel.get_agegroup_index() == [5, 4]


def test_agegroup_with_non_list_response_has_no_names(mocker):
    mocker.patch('src.models.AgegroupModel.RemoteApiModel.sendAjaxRequest', return_value=5)
    agegroupModel = AgegroupModel()
    assert agegroupModel.error is None
    assert agegroupModel.get_agegroup_names() == []
    assert agegroupModel.get_agegroup_from_index(5) == -1
