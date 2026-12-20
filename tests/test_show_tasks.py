import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest
from database import TaskDatabase, format_tasks_message


@pytest.fixture
def db(tmp_path: Path) -> TaskDatabase:
    """Her test için izole bir geçici SQLite veritabanı oluşturur."""
    return TaskDatabase(tmp_path / "test_tasks.db")


def test_show_tasks_when_empty(db: TaskDatabase) -> None:
    tasks = db.get_tasks()

    assert tasks == []
    assert format_tasks_message(tasks) == "You have no tasks."


def test_show_tasks_with_incomplete_and_completed_tasks(db: TaskDatabase) -> None:
    id1 = db.add_task("first_task")
    id2 = db.add_task("another_task")
    db.complete_task(id2)

    tasks = db.get_tasks()

    assert len(tasks) == 2
    assert tasks[0].id == id1 and tasks[0].completed is False
    assert tasks[1].id == id2 and tasks[1].completed is True

    expected_output = (
        "Here is the list of tasks.\n"
        "1: first_task (Completed: ❎)\n"
        "2: another_task (Completed: ✅)"
    )
    assert format_tasks_message(tasks) == expected_output


def test_get_task_nonexistent_returns_none(db: TaskDatabase) -> None:
    assert db.get_task(404) is None


@pytest.mark.parametrize("invalid_id", [0, -5, "abc", None, False])
def test_get_task_invalid_id_raises_value_error(
    db: TaskDatabase, invalid_id: object
) -> None:
    with pytest.raises(ValueError):
        db.get_task(invalid_id)  # type: ignore[arg-type]


def test_database_invalid_directory_raises_operational_error(tmp_path: Path) -> None:
    invalid_db_path = tmp_path / "missing_folder" / "tasks.db"
    with pytest.raises(sqlite3.OperationalError):
        TaskDatabase(invalid_db_path)