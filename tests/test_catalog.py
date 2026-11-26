import pytest
import json
from datetime import date
from src.models import Detail
from src.catalog import Catalog
from src.errors import (
	InvalidValidationError,
	DuplicateIdError,
	NotFoundError,
	UnsupportedVersionFormat,
	BitenFileError,
	NothingToUndo
)

def test_valid_detail():
	detail = Detail("1", "Лопатка турбины", "Двигатель", 2023, "Титан", 150)
	assert detail.id == "1"

def test_invalid_detail():
	with pytest.raises(InvalidValidationError):
		Detail("", "Лопатка", "Двигатель", 2023, "Титан", 150)

def test_duplicate_id():
	cat = Catalog()
	det = Detail("1", "Лопатка турбины", "Двигатель", 2023, "Титан", 150)
	cat.add(det)
	with pytest.raises(DuplicateIdError):
		cat.add(det)

def test_json_roundtrip(tmp_path):
    file_path = tmp_path / "catalog.json"
    cat = Catalog()
    cat.add(Detail("3", "Лопатка", "Двигатель", 2023, "Титан", 150))
    cat.save_to_json(file_path)

    new_cat = Catalog()
    new_cat.load_from_json(file_path)

    assert len(new_cat) == 1
    assert new_cat.get("3").name == "Лопатка"


def test_atomic_load_on_error(tmp_path):
    cat = Catalog()
    original_detail = Detail("1", "Винт", "Шасси", 2020, "Сталь", 10)
    cat.add(original_detail)

    bad_file = tmp_path / "bad.json"
    bad_file.write_text('{"format_version": 1, "items": [{"id": "2"}]}')

    with pytest.raises(BitenFileError):
        cat.load_from_json(bad_file)

    assert len(cat) == 1
    assert cat.get("1").name == "Винт"


def test_remove_detail():
	cat = Catalog()
	det = Detail("1", "Винт", "Шасси", 2020, "Сталь", 10)
	cat.add(det)

	cat.remove("1")

	assert len(cat) == 0
	assert "1" not in cat


def test_find_by_name():
	cat = Catalog()
	det = Detail("1", "Лопатка турбины", "Двигатель", 2023, "Титан", 150)
	cat.add(det)

	assert cat.find_by_name("ЛОПАТКА") == [det]
	assert cat.find_by_name("Винт") == []


def test_find_by_category():
	cat = Catalog()
	det = Detail("1", "Винт", "Шасси", 2020, "Сталь", 10)
	cat.add(det)

	assert cat.find_by_category("Шасси") == [det]
	assert cat.find_by_category("Двигатель") == []


def test_negative_usage_days():
	with pytest.raises(InvalidValidationError):
		Detail("1", "Винт", "Шасси", 2020, "Сталь", -1)


def test_future_year():
	with pytest.raises(InvalidValidationError):
		Detail("1", "Винт", "Шасси", date.today().year + 1, "Сталь", 0)


def test_get_missing_detail():
	cat = Catalog()
	with pytest.raises(NotFoundError):
		cat.get("missing")


def test_remove_missing_detail():
	cat = Catalog()
	with pytest.raises(NotFoundError):
		cat.remove("missing")


def test_unsupported_json_version(tmp_path):
	file_path = tmp_path / "catalog.json"
	file_path.write_text('{"format_version": 2, "items": []}', encoding="utf-8")

	with pytest.raises(UnsupportedVersionFormat):
		Catalog().load_from_json(file_path)


def test_duplicate_ids_in_json(tmp_path):
	file_path = tmp_path / "catalog.json"
	detail = {
		"id": "1", "name": "Винт", "category": "Шасси",
		"year": 2020, "material": "Сталь", "inUseDays": 10
	}
	file_path.write_text(json.dumps({"format_version": 1, "items": [detail, detail]}), encoding="utf-8")

	with pytest.raises(DuplicateIdError):
		Catalog().load_from_json(file_path)

def test_operation_order():
	cat = Catalog()
	det1 = Detail("1", "Винт", "Шасси", 2020, "Сталь", 10)
	det2 = Detail("2", "Крыло", "Шасси", 2021, "Титан", 15)

	cat.add(det1)
	cat.add(det2)
	assert [x.id for x in cat] == ['1', '2']


def test_undo_add_and_remove():
	cat = Catalog()
	det = Detail("1", "Винт", "Шасси", 2020, "Сталь", 10)
	cat.add(det)
	cat.remove(det.id)

	cat.undo()
	assert cat.get(det.id) == det
	assert cat.find_by_category("Шасси") == [det]
	cat.undo()
	assert det.id not in cat
	assert cat.find_by_category("Шасси") == []
	with pytest.raises(NothingToUndo):
		cat.undo()


def test_undo_load(tmp_path):
	cat = Catalog()
	det = Detail("1", "Винт", "Шасси", 2020, "Сталь", 10)
	cat.add(det)
	file_path = tmp_path / "catalog.json"
	file_path.write_text('{"format_version": 1, "items": []}', encoding="utf-8")

	cat.load_from_json(file_path)
	assert len(cat) == 0
	cat.undo()
	assert cat.get(det.id) == det
	assert cat.find_by_category("Шасси") == [det]
	cat.undo()
	assert len(cat) == 0


def test_failed_operation_does_not_change_undo_history():
	cat = Catalog()
	det = Detail("1", "Винт", "Шасси", 2020, "Сталь", 10)
	cat.add(det)
	with pytest.raises(DuplicateIdError):
		cat.add(det)

	cat.undo()
	assert len(cat) == 0
	with pytest.raises(NothingToUndo):
		cat.undo()


def test_readonly_catalog_search_and_updates():
	cat = Catalog()
	det = Detail("1", "Винт", "Шасси", 2020, "Сталь", 10)
	cat.add(det)
	readonly = cat.as_readonly()

	assert readonly.get("1") == det
	assert readonly.find_by_category("Шасси") == [det]
	assert readonly.find_by_name("ВИНТ") == [det]
	assert len(readonly) == 1
	assert "1" in readonly
	assert list(readonly) == [det]
	cat.remove("1")
	assert len(readonly) == 0
	assert "1" not in readonly


def test_readonly_rejects_changes(tmp_path):
	cat = Catalog()
	det = Detail("1", "Винт", "Шасси", 2020, "Сталь", 10)
	cat.add(det)
	readonly = cat.as_readonly()

	with pytest.raises(PermissionError):
		readonly.add(det)
	with pytest.raises(PermissionError):
		readonly.remove(det.id)
	with pytest.raises(PermissionError):
		readonly.load_from_json(tmp_path / "catalog.json")
	with pytest.raises(PermissionError):
		readonly.undo()
	assert list(cat) == [det]


def test_readonly_details_do_not_change_catalog():
	cat = Catalog()
	det = Detail("1", "Винт", "Шасси", 2020, "Сталь", 10)
	cat.add(det)
	readonly = cat.as_readonly()

	readonly.get(det.id).category = "Двигатель"
	readonly.find_by_category("Шасси")[0].name = "Другая деталь"
	readonly.find_by_name("Винт")[0].id = "2"
	next(iter(readonly)).material = "Титан"
	assert cat.get("1") == det
	assert (det.id, det.name, det.category, det.material) == ("1", "Винт", "Шасси", "Сталь")
	assert cat.find_by_category("Шасси") == [det]

