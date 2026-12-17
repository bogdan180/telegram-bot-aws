import gzip
import logging
import os
from base64 import b64decode
from datetime import datetime
from io import StringIO

from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

from nure.schedule import read_outlook_calendar_csv

TELEGRAM_API_KEY = os.environ["TELEGRAM_API_KEY"]
TIMETABLE_CSV_GZIP = os.environ["TIMETABLE_CSV_GZIP"]

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO
)
logging.getLogger("httpx").setLevel(logging.WARNING)

with StringIO(gzip.decompress(b64decode(TIMETABLE_CSV_GZIP, validate=True)).decode("utf-8")) as schedule_file:
    schedule = read_outlook_calendar_csv(schedule_file)


def schedule_reply(value: str) -> str:
    try:
        date = datetime.strptime(value.strip(), "%d.%m.%Y").strftime("%d.%m.%Y")
    except ValueError:
        return "Введіть дійсну дату у форматі ДД.ММ.РРРР, наприклад 17.12.2026."

    events = sorted(
        (event for event in schedule if event.start_date == date),
        key=lambda event: event.start_time,
    )
    if not events:
        return f"На {date} у розкладі групи КІУКІ-23-7 занять немає."

    lessons = "\n".join(
        f"{event.start_time[:5]}–{event.end_time[:5]} — {event.title}"
        for event in events
    )
    return f"Розклад КІУКІ-23-7 на {date}\n\n{lessons}"


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.effective_message.reply_text(
        "Вітаю! Це розклад групи КІУКІ-23-7. "
        "Надішліть дату у форматі ДД.ММ.РРРР, наприклад 17.12.2026."
    )


async def find_schedule(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.effective_message.reply_text(schedule_reply(update.effective_message.text))


application = Application.builder().token(TELEGRAM_API_KEY).build()
application.add_handler(CommandHandler("start", start))
application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, find_schedule))
