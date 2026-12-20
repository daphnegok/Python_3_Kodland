import sqlite3
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator, List, Optional, Union


@dataclass(frozen=True)
class Task:
    """Veritabanındaki tek bir görevi temsil eden veri sınıfı."""

    id: int
    description: str
    completed: bool


class TaskDatabase:
    """SQLite tabanlı görev yönetimi veritabanı işlemlerini yönetir."""

    def __init__(self, db_path: Union[str, Path] = "tasks.db") -> None:
        self.db_path = str(db_path)
        self._init_db()

    @contextmanager
    def _get_connection(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def _init_db(self) -> None:
        with self._get_connection() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS tasks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    description TEXT NOT NULL,
                    completed INTEGER NOT NULL DEFAULT 0
                )
                """
            )

    @staticmethod
    def _validate_task_id(task_id: int) -> int:
        if isinstance(task_id, bool) or not isinstance(task_id, int) or task_id <= 0:
            raise ValueError("Task ID must be a positive integer.")
        return task_id

    def add_task(self, description: str) -> int:
        """Yeni bir görev ekler ve oluşturulan görevin ID değerini döndürür."""
        if not isinstance(description, str) or not description.strip():
            raise ValueError("Task description must be a non-empty string.")

        cleaned_description = description.strip()
        with self._get_connection() as conn:
            cursor = conn.execute(
                "INSERT INTO tasks (description, completed) VALUES (?, 0)",
                (cleaned_description,),
            )
            return int(cursor.lastrowid)

    def delete_task(self, task_id: int) -> bool:
        """Belirtilen ID'ye sahip görevi siler. Silindiyse True, bulunamadıysa False döndürür."""
        self._validate_task_id(task_id)
        with self._get_connection() as conn:
            cursor = conn.execute(
                "DELETE FROM tasks WHERE id = ?",
                (task_id,),
            )
            return cursor.rowcount > 0

    def get_tasks(self) -> List[Task]:
        """Tüm görevleri ID sırasına göre döndürür."""
        with self._get_connection() as conn:
            cursor = conn.execute(
                "SELECT id, description, completed FROM tasks ORDER BY id ASC"
            )
            rows = cursor.fetchall()
            return [
                Task(
                    id=row["id"],
                    description=row["description"],
                    completed=bool(row["completed"]),
                )
                for row in rows
            ]

    def get_task(self, task_id: int) -> Optional[Task]:
        """Belirtilen ID'ye sahip tek bir görevi döndürür; yoksa None döner."""
        self._validate_task_id(task_id)
        with self._get_connection() as conn:
            cursor = conn.execute(
                "SELECT id, description, completed FROM tasks WHERE id = ?",
                (task_id,),
            )
            row = cursor.fetchone()
            if row is None:
                return None
            return Task(
                id=row["id"],
                description=row["description"],
                completed=bool(row["completed"]),
            )

    def complete_task(self, task_id: int) -> bool:
        """Görevi tamamlandı olarak işaretler. Güncellendiyse True, bulunamadıysa False döndürür."""
        self._validate_task_id(task_id)
        with self._get_connection() as conn:
            cursor = conn.execute(
                "UPDATE tasks SET completed = 1 WHERE id = ?",
                (task_id,),
            )
            return cursor.rowcount > 0


def format_tasks_message(tasks: List[Task]) -> str:
    """Görev listesini Discord mesaj formatına dönüştürür."""
    if not tasks:
        return "You have no tasks."

    lines = ["Here is the list of tasks."]
    for task in tasks:
        status_icon = "✅" if task.completed else "❎"
        lines.append(f"{task.id}: {task.description} (Completed: {status_icon})")
    return "\n".join(lines)