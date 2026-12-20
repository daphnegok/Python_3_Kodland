import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest
from database import TaskDatabase


@pytest.fixture
def db(tmp_path: Path) -> TaskDatabase:
    """Her test için izole bir geçici SQLite veritabanı oluşturur."""
    return TaskDatabase(tmp_path / "test_tasks.db")


def test_complete_existing_task_success(db: TaskDatabase) -> None:
    task_id = db.add_task("another_task")

    assert db.complete_task(task_id) is True
    task = db.get_task(task_id)
    assert task is not None
    assert task.completed is True


def test_complete_task_does_not_modify_other_tasks(db: TaskDatabase) -> None:
    id1 = db.add_task("task_one")
    id2 = db.add_task("task_two")

    assert db.complete_task(id1) is True

    task1 = db.get_task(id1)
    task2 = db.get_task(id2)
    assert task1 is not None and task1.completed is True
    assert task2 is not None and task2.completed is False


def test_complete_nonexistent_task_returns_false(db: TaskDatabase) -> None:
    assert db.complete_task(999) is False


def test_complete_deleted_task_returns_false(db: TaskDatabase) -> None:
    task_id = db.add_task("temporary_task")
    db.delete_task(task_id)

    assert db.complete_task(task_id) is False


@pytest.mark.parametrize("invalid_id", [0, -3, "3", None, True])
def test_complete_task_invalid_id_raises_value_error(
    db: TaskDatabase, invalid_id: object
) -> None:
    with pytest.raises(ValueError):
        db.complete_task(invalid_id)  # type: ignore[arg-type]