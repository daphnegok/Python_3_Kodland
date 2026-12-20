import asyncio
import base64
import logging
import os
from pathlib import Path

import discord
import requests
from discord.ext import commands
from dotenv import load_dotenv

from database import TaskDatabase, format_tasks_message

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("task_manager_bot")

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / os.getenv("DATABASE_NAME", "tasks.db")
IMAGES_DIR = BASE_DIR / "images"
IMAGES_DIR.mkdir(parents=True, exist_ok=True)

DISCORD_TOKEN = os.getenv("DISCORD_TOKEN")
REVE_API_KEY = os.getenv("REVE_API_KEY")
REVE_API_URL = os.getenv("REVE_API_URL", "https://api.reve.com/v1/image/create")

db = TaskDatabase(DB_PATH)

intents = discord.Intents.default()
intents.message_content = True

bot = commands.Bot(command_prefix="!", intents=intents)


def generate_celebration_image(task_id: int, description: str) -> Path:
    """Reve API kullanarak tamamlanan görev için kutlama posteri/rozeti üretir."""
    if not REVE_API_KEY:
        raise RuntimeError(
            "REVE_API_KEY is missing. Please add REVE_API_KEY to your .env file."
        )

    prompt = (
        f"A vibrant celebratory achievement badge and mini poster for completing "
        f"the task: '{description}'. Modern flat vector illustration, golden star "
        f"and trophy motif, festive confetti, clean badge layout."
    )

    headers = {
        "Authorization": f"Bearer {REVE_API_KEY}",
        "Accept": "application/json",
        "Content-Type": "application/json",
    }
    payload = {
        "prompt": prompt,
        "aspect_ratio": "1:1",
        "version": "latest",
    }

    response = requests.post(
        REVE_API_URL,
        headers=headers,
        json=payload,
        timeout=60,
    )
    response.raise_for_status()

    content_type = response.headers.get("Content-Type", "")
    if "image/" in content_type:
        image_bytes = response.content
    else:
        data = response.json()
        if data.get("content_violation"):
            raise ValueError("Image could not be generated due to content policy.")

        if "image" in data and data["image"]:
            image_bytes = base64.b64decode(data["image"])
        elif "data" in data and data["data"] and "b64_json" in data["data"][0]:
            image_bytes = base64.b64decode(data["data"][0]["b64_json"])
        elif "url" in data and data["url"]:
            img_resp = requests.get(data["url"], timeout=30)
            img_resp.raise_for_status()
            image_bytes = img_resp.content
        else:
            raise RuntimeError("Unexpected response format from Reve API.")

    output_path = IMAGES_DIR / f"celebrate_task_{task_id}.png"
    output_path.write_bytes(image_bytes)
    return output_path


@bot.event
async def on_ready() -> None:
    logger.info("Logged in as %s (ID: %s)", bot.user, bot.user.id if bot.user else "N/A")


@bot.command(name="add_task")
async def add_task_command(ctx: commands.Context, *, description: str = "") -> None:
    """Açıklaması verilen yeni bir görev ekler: !add_task <description>"""
    if not description or not description.strip():
        await ctx.send("Please provide a task description. Usage: !add_task <description>")
        return

    db.add_task(description)
    await ctx.send("Task added! To list all tasks use !show_tasks")


@bot.command(name="delete_task")
async def delete_task_command(ctx: commands.Context, task_id: int) -> None:
    """Belirtilen ID'ye sahip görevi siler: !delete_task <task_id>"""
    try:
        deleted = db.delete_task(task_id)
    except ValueError as exc:
        await ctx.send(str(exc))
        return

    if deleted:
        await ctx.send(f"Task {task_id} deleted.")
    else:
        await ctx.send(f"Task {task_id} not found.")


@bot.command(name="show_tasks")
async def show_tasks_command(ctx: commands.Context) -> None:
    """Tüm görevlerin listesini gösterir: !show_tasks"""
    tasks = db.get_tasks()
    message = format_tasks_message(tasks)

    if len(message) <= 2000:
        await ctx.send(message)
        return

    chunk = ""
    for line in message.splitlines(keepends=True):
        if len(chunk) + len(line) > 2000:
            await ctx.send(chunk.rstrip("\n"))
            chunk = ""
        chunk += line
    if chunk:
        await ctx.send(chunk.rstrip("\n"))


@bot.command(name="complete_task")
async def complete_task_command(ctx: commands.Context, task_id: int) -> None:
    """Belirtilen görevi tamamlandı olarak işaretler: !complete_task <task_id>"""
    try:
        completed = db.complete_task(task_id)
    except ValueError as exc:
        await ctx.send(str(exc))
        return

    if completed:
        await ctx.send(f"Task {task_id} marked as completed.")
    else:
        await ctx.send(f"Task {task_id} not found.")


@bot.command(name="celebrate")
async def celebrate_command(ctx: commands.Context, task_id: int) -> None:
    """Tamamlanan bir görev için Reve API ile kutlama görseli üretip paylaşır: !celebrate <task_id>"""
    try:
        task = db.get_task(task_id)
    except ValueError as exc:
        await ctx.send(str(exc))
        return

    if task is None:
        await ctx.send(f"Task {task_id} not found.")
        return

    if not task.completed:
        await ctx.send(
            f"Task {task_id} is not completed yet. Complete it first with !complete_task {task_id}"
        )
        return

    async with ctx.typing():
        try:
            image_path = await asyncio.to_thread(
                generate_celebration_image, task.id, task.description
            )
        except requests.HTTPError as exc:
            logger.exception("Reve API HTTP error for task %s", task_id)
            await ctx.send(
                f"Failed to generate celebration badge (API HTTP error: {exc.response.status_code})."
            )
            return
        except Exception as exc:
            logger.exception("Celebration image generation error for task %s", task_id)
            await ctx.send(f"Could not generate celebration image: {exc}")
            return

    await ctx.send(
        f"🎉 Congratulations on completing task #{task.id}: **{task.description}**!",
        file=discord.File(str(image_path), filename=image_path.name),
    )


@bot.event
async def on_command_error(ctx: commands.Context, error: commands.CommandError) -> None:
    if isinstance(error, commands.CommandNotFound):
        return
    if isinstance(error, commands.MissingRequiredArgument):
        await ctx.send(
            f"Missing argument: `{error.param.name}`. Usage: `!{ctx.command.name} <{error.param.name}>`"
        )
        return
    if isinstance(error, commands.BadArgument):
        await ctx.send("Invalid argument. Please enter a valid numeric `task_id`.")
        return

    logger.exception("Unhandled command error", exc_info=error)
    await ctx.send("An unexpected error occurred while executing the command.")


def main() -> None:
    if not DISCORD_TOKEN:
        raise RuntimeError(
            "DISCORD_TOKEN is not set. Create a .env file and add your DISCORD_TOKEN."
        )
    bot.run(DISCORD_TOKEN)


if __name__ == "__main__":
    main()