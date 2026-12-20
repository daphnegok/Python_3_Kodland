import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest
from database import TaskDatabase


@pytest.fixture
def db(tmp_path: Path) -> TaskDatabase:
    """Her test için izole bir geçici SQLite veritabanı oluşturur."""
    return TaskDatabase(tmp_path / "test_tasks.db")


def test_add_single_task_success(db: TaskDatabase) -> None:
    task_id = db.add_task("another_task")

    assert task_id == 1
    task = db.get_task(task_id)
    assert task is not None
    assert task.description == "another_task"
    assert task.completed is False


def test_add_multiple_tasks_increments_ids(db: TaskDatabase) -> None:
    first_id = db.add_task("first_task")
    second_id = db.add_task("second_task")
    third_id = db.add_task("third_task")

    assert (first_id, second_id, third_id) == (1, 2, 3)
    assert len(db.get_tasks()) == 3


def test_add_task_strips_surrounding_whitespace(db: TaskDatabase) -> None:
    task_id = db.add_task("   Prepare sprint report   ")
    task = db.get_task(task_id)

    assert task is not None
    assert task.description == "Prepare sprint report"


def test_add_task_handles_special_characters_safely(db: TaskDatabase) -> None:
    special_desc = "Robert'); DROP TABLE tasks;-- & Türkçe görev"
    task_id = db.add_task(special_desc)
    task = db.get_task(task_id)

    assert task is not None
    assert task.description == special_desc


@pytest.mark.parametrize("invalid_description", ["", "   ", "\n\t  ", None, 123])
def test_add_task_invalid_description_raises_value_error(
    db: TaskDatabase, invalid_description: object
) -> None:
    with pytest.raises(ValueError):
        db.add_task(invalid_description)  # type: ignore[arg-type]