"""Discord komutları için çevrimdışı, pytest tabanlı testler.

Komut callback'leri sahte bir Discord context nesnesiyle doğrudan çağrılır.
"""

from __future__ import annotations

import asyncio
import os
from pathlib import Path
from typing import Any
from unittest.mock import AsyncMock

import pytest

# bot.py içe aktarılırken gerçek proje dizininde veritabanı oluşturulmasını önle.
os.environ.setdefault("DATABASE_NAME", ":memory:")

import bot as bot_module  # noqa: E402
from database import TaskDatabase  # noqa: E402


class FakeTyping:
    """ctx.typing() için asenkron context manager taklidi."""

    async def __aenter__(self) -> "FakeTyping":
        return self

    async def __aexit__(self, exc_type: Any, exc: Any, traceback: Any) -> bool:
        return False


class FakeContext:
    """Discord komutlarının ihtiyaç duyduğu minimum context arayüzü."""

    def __init__(self) -> None:
        self.send = AsyncMock()

    def typing(self) -> FakeTyping:
        return FakeTyping()


@pytest.fixture

def db(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TaskDatabase:
    """Her test için ayrı bir SQLite veritabanı kullanır."""
    test_db = TaskDatabase(tmp_path / "discord_command_tests.db")
    monkeypatch.setattr(bot_module, "db", test_db)
    return test_db


def run_async(coro: Any) -> Any:
    """Asenkron komut callback'lerini pytest-asyncio olmadan çalıştırır."""
    return asyncio.run(coro)


def test_add_task_command_success(db: TaskDatabase) -> None:
    ctx = FakeContext()

    run_async(bot_module.add_task_command.callback(ctx, description="Prepare report"))

    tasks = db.get_tasks()
    assert len(tasks) == 1
    assert tasks[0].description == "Prepare report"
    ctx.send.assert_awaited_once()
    assert "Task added" in ctx.send.await_args.args[0]


def test_add_task_command_rejects_empty_description(db: TaskDatabase) -> None:
    ctx = FakeContext()

    run_async(bot_module.add_task_command.callback(ctx, description="   "))

    assert db.get_tasks() == []
    ctx.send.assert_awaited_once()
    assert "description" in ctx.send.await_args.args[0].lower()


def test_delete_task_command_success(db: TaskDatabase) -> None:
    task_id = db.add_task("Remove obsolete document")
    ctx = FakeContext()

    run_async(bot_module.delete_task_command.callback(ctx, task_id=task_id))

    assert db.get_task(task_id) is None
    assert "deleted" in ctx.send.await_args.args[0].lower()


def test_delete_task_command_when_task_does_not_exist(db: TaskDatabase) -> None:
    ctx = FakeContext()

    run_async(bot_module.delete_task_command.callback(ctx, task_id=999))

    assert "not found" in ctx.send.await_args.args[0].lower()


def test_show_tasks_command_displays_saved_tasks(db: TaskDatabase) -> None:
    task_id = db.add_task("Review pull request")
    ctx = FakeContext()

    run_async(bot_module.show_tasks_command.callback(ctx))

    sent_message = ctx.send.await_args.args[0]
    assert f"{task_id}: Review pull request" in sent_message
    assert "❎" in sent_message


def test_show_tasks_command_displays_empty_state(db: TaskDatabase) -> None:
    ctx = FakeContext()

    run_async(bot_module.show_tasks_command.callback(ctx))

    assert "no tasks" in ctx.send.await_args.args[0].lower()


def test_complete_task_command_success(db: TaskDatabase) -> None:
    task_id = db.add_task("Finish unit tests")
    ctx = FakeContext()

    run_async(bot_module.complete_task_command.callback(ctx, task_id=task_id))

    task = db.get_task(task_id)
    assert task is not None and task.completed is True
    assert "completed" in ctx.send.await_args.args[0].lower()


def test_complete_task_command_when_task_does_not_exist(db: TaskDatabase) -> None:
    ctx = FakeContext()

    run_async(bot_module.complete_task_command.callback(ctx, task_id=999))

    assert "not found" in ctx.send.await_args.args[0].lower()


def test_celebrate_command_rejects_incomplete_task(db: TaskDatabase) -> None:
    task_id = db.add_task("Task not finished yet")
    ctx = FakeContext()

    run_async(bot_module.celebrate_command.callback(ctx, task_id=task_id))

    assert "not completed" in ctx.send.await_args.args[0].lower()
    assert ctx.send.await_count == 1


def test_celebrate_command_rejects_unknown_task(db: TaskDatabase) -> None:
    ctx = FakeContext()

    run_async(bot_module.celebrate_command.callback(ctx, task_id=404))

    assert "not found" in ctx.send.await_args.args[0].lower()


def test_celebrate_command_sends_generated_image(
    db: TaskDatabase, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    task_id = db.add_task("Deliver project milestone")
    assert db.complete_task(task_id) is True

    image_path = tmp_path / "celebration.png"
    image_path.write_bytes(b"fake-png-content")
    monkeypatch.setattr(
        bot_module, "generate_celebration_image", lambda _task_id, _description: image_path
    )
    ctx = FakeContext()

    run_async(bot_module.celebrate_command.callback(ctx, task_id=task_id))

    ctx.send.assert_awaited_once()
    assert "Congratulations" in ctx.send.await_args.args[0]
    assert ctx.send.await_args.kwargs["file"].filename == image_path.name


def test_celebrate_command_reports_image_generation_error(
    db: TaskDatabase, monkeypatch: pytest.MonkeyPatch
) -> None:
    task_id = db.add_task("Generate achievement badge")
    assert db.complete_task(task_id) is True

    def raise_generation_error(_task_id: int, _description: str) -> Path:
        raise RuntimeError("Simulated Reve API failure")

    monkeypatch.setattr(
        bot_module, "generate_celebration_image", raise_generation_error
    )
    ctx = FakeContext()

    run_async(bot_module.celebrate_command.callback(ctx, task_id=task_id))

    assert "could not generate" in ctx.send.await_args.args[0].lower()
    assert "Simulated Reve API failure" in ctx.send.await_args.args[0]
