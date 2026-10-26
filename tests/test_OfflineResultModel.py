import csv
import datetime
import uuid

from src.models.OfflineResultModel import OfflineResultModel

READ_TIME = datetime.datetime(2026, 10, 22, 10, 15, 3, 123456)
NEXT_DAY_READ_TIME = datetime.datetime(2026, 10, 23, 0, 0, 1)


def read_lines(path):
    with open(path, newline='', encoding='utf-8') as file:
        return list(csv.reader(file))


def test_append_writes_header_once(tmp_path):
    model = OfflineResultModel(str(tmp_path / 'offline-results.csv'))
    path = tmp_path / 'offline-results-2026-10-22.csv'

    model.append('E2000017A', READ_TIME)
    model.append('E2000017B', READ_TIME)

    lines = read_lines(path)
    assert lines[0] == ['event_uuid', 'rfid', 'timestamp']
    assert len(lines) == 3
    assert lines.count(['event_uuid', 'rfid', 'timestamp']) == 1


def test_append_writes_header_into_existing_empty_file(tmp_path):
    path = tmp_path / 'offline-results-2026-10-22.csv'
    path.write_text('')

    OfflineResultModel(str(tmp_path / 'offline-results.csv')).append('E2000017A', READ_TIME)

    assert read_lines(path)[0] == ['event_uuid', 'rfid', 'timestamp']


def test_append_keeps_existing_rows(tmp_path):
    path = tmp_path / 'offline-results.csv'
    first = OfflineResultModel(str(path)).append('E2000017A', READ_TIME)

    second = OfflineResultModel(str(path)).append('E2000017B', READ_TIME)

    lines = read_lines(tmp_path / 'offline-results-2026-10-22.csv')
    assert lines[1] == [first['event_uuid'], 'E2000017A', '2026-10-22 10:15:03.123456']
    assert lines[2] == [second['event_uuid'], 'E2000017B', '2026-10-22 10:15:03.123456']


def test_append_generates_unique_uuid_per_row(tmp_path):
    model = OfflineResultModel(str(tmp_path / 'offline-results.csv'))

    rows = [model.append('E2000017A', READ_TIME) for _ in range(3)]

    uuids = [row['event_uuid'] for row in rows]
    assert len(set(uuids)) == 3
    for value in uuids:
        assert str(uuid.UUID(value)) == value


def test_append_returns_written_row_in_expected_format(tmp_path):
    row = OfflineResultModel(str(tmp_path / 'offline-results.csv')).append('E2000017A', READ_TIME)

    assert row['rfid'] == 'E2000017A'
    assert row['timestamp'] == '2026-10-22 10:15:03.123456'
    assert read_lines(tmp_path / 'offline-results-2026-10-22.csv')[1] == [row['event_uuid'], row['rfid'], row['timestamp']]


def test_append_syncs_to_disk(tmp_path, mocker):
    fsync_mock = mocker.patch('src.models.OfflineResultModel.os.fsync')

    OfflineResultModel(str(tmp_path / 'offline-results.csv')).append('E2000017A', READ_TIME)

    fsync_mock.assert_called_once()


def test_daily_file_name_inserts_read_date_before_extension(tmp_path):
    model = OfflineResultModel(str(tmp_path / 'offline-results.csv'))

    assert model.daily_file_name(READ_TIME) == str(tmp_path / 'offline-results-2026-10-22.csv')


def test_daily_file_name_adds_csv_extension_when_missing(tmp_path):
    model = OfflineResultModel(str(tmp_path / 'offline-results'))

    assert model.daily_file_name(READ_TIME) == str(tmp_path / 'offline-results-2026-10-22.csv')


def test_append_does_not_write_base_file(tmp_path):
    OfflineResultModel(str(tmp_path / 'offline-results.csv')).append('E2000017A', READ_TIME)

    assert not (tmp_path / 'offline-results.csv').exists()


def test_append_starts_new_file_with_header_on_date_change(tmp_path):
    model = OfflineResultModel(str(tmp_path / 'offline-results.csv'))

    model.append('E2000017A', READ_TIME)
    next_day = model.append('E2000017B', NEXT_DAY_READ_TIME)

    assert len(read_lines(tmp_path / 'offline-results-2026-10-22.csv')) == 2
    assert read_lines(tmp_path / 'offline-results-2026-10-23.csv') == [
        ['event_uuid', 'rfid', 'timestamp'],
        [next_day['event_uuid'], 'E2000017B', '2026-10-23 00:00:01.000000'],
    ]
