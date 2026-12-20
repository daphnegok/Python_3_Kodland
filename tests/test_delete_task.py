import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest
from database import TaskDatabase


@pytest.fixture
def db(tmp_path: Path) -> TaskDatabase:
    """Her test için izole bir geçici SQLite veritabanı oluşturur."""
    return TaskDatabase(tmp_path / "test_tasks.db")


def test_delete_existing_task_success(db: TaskDatabase) -> None:
    task_id = db.add_task("first_task")

    assert db.delete_task(task_id) is True
    assert db.get_task(task_id) is None
    assert db.get_tasks() == []


def test_delete_one_task_keeps_others_and_autoincrement(db: TaskDatabase) -> None:
    id1 = db.add_task("task_one")
    id2 = db.add_task("task_two")

    assert db.delete_task(id2) is True

    id3 = db.add_task("task_three")
    assert id3 == 3
    remaining_ids = [task.id for task in db.get_tasks()]
    assert remaining_ids == [id1, id3]


def test_delete_nonexistent_task_returns_false(db: TaskDatabase) -> None:
    db.add_task("existing_task")
    assert db.delete_task(999) is False


def test_delete_same_task_twice_returns_false_on_second_attempt(db: TaskDatabase) -> None:
    task_id = db.add_task("temp_task")

    assert db.delete_task(task_id) is True
    assert db.delete_task(task_id) is False


@pytest.mark.parametrize("invalid_id", [0, -1, -99, "1", None, True])
def test_delete_task_invalid_id_raises_value_error(
    db: TaskDatabase, invalid_id: object
) -> None:
    with pytest.raises(ValueError):
        db.delete_task(invalid_id)  # type: ignore[arg-type]