import os
import re
import asyncio
import logging
import tempfile
from pathlib import Path

import yt_dlp
from dotenv import load_dotenv
from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    filters,
    ContextTypes,
)

load_dotenv()
TOKEN = os.environ["BOT_TOKEN"]

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

YOUTUBE_URL_RE = re.compile(
    r"(https?://)?(www\.)?(youtube\.com/watch\?v=|youtu\.be/)[\w\-]+"
)
MAX_FILE_SIZE_MB = 50


def is_youtube_url(text: str) -> bool:
    return bool(YOUTUBE_URL_RE.search(text))


def build_ydl_opts(output_path: str, progress_hook) -> dict:
    return {
        "format": "bestaudio/best",
        "outtmpl": output_path,
        "quiet": True,
        "no_warnings": True,
        "progress_hooks": [progress_hook],
        "postprocessors": [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": "192",
            }
        ],
    }


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(
        "Hola! Envíame el nombre de una canción o un enlace de YouTube "
        "y te mando el MP3.\n\n"
        "— Construido por Buildex Group"
    )


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user_input = update.message.text.strip()

    if is_youtube_url(user_input):
        query = user_input
    else:
        query = f"scsearch1:{user_input}"

    status_msg = await update.message.reply_text("Buscando...")

    loop = asyncio.get_event_loop()
    last_edit = {"percent": -1}

    def progress_hook(d):
        if d["status"] != "downloading":
            return
        try:
            downloaded = d.get("downloaded_bytes") or 0
            total = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
            if total == 0:
                return
            percent = int(downloaded / total * 100)
            milestone = (percent // 20) * 20
            if milestone > last_edit["percent"]:
                last_edit["percent"] = milestone
                bar = "▓" * (milestone // 10) + "░" * (10 - milestone // 10)
                text = f"Descargando...\n{bar} {milestone}%"
                asyncio.run_coroutine_threadsafe(
                    status_msg.edit_text(text), loop
                ).result(timeout=5)
        except Exception:
            pass

    with tempfile.TemporaryDirectory() as tmp_dir:
        output_template = str(Path(tmp_dir) / "%(title)s.%(ext)s")
        ydl_opts = build_ydl_opts(output_template, progress_hook)

        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(query, download=True)
                if "entries" in info:
                    info = info["entries"][0]

            mp3_files = list(Path(tmp_dir).glob("*.mp3"))
            if not mp3_files:
                await status_msg.edit_text("No se pudo convertir el audio.")
                return

            mp3_path = mp3_files[0]
            file_size_mb = mp3_path.stat().st_size / (1024 * 1024)

            if file_size_mb > MAX_FILE_SIZE_MB:
                await status_msg.edit_text(
                    f"El archivo es demasiado grande ({file_size_mb:.1f} MB). "
                    f"Límite: {MAX_FILE_SIZE_MB} MB."
                )
                return

            title = info.get("title", mp3_path.stem)
            artist = info.get("uploader", "Desconocido")
            duration = info.get("duration")

            await status_msg.edit_text(f"Enviando: {title}...")

            with open(mp3_path, "rb") as audio_file:
                await update.message.reply_audio(
                    audio=audio_file,
                    title=title,
                    performer=artist,
                    duration=duration,
                    caption="— Construido por Buildex Group",
                )

            await status_msg.delete()

        except yt_dlp.utils.DownloadError as e:
            logger.error("yt-dlp error: %s", e)
            await status_msg.edit_text(
                "No encontré esa canción. Intenta con otro nombre o un enlace de YouTube."
            )
        except Exception as e:
            logger.exception("Unexpected error: %s", e)
            await status_msg.edit_text("Ocurrió un error inesperado. Intenta de nuevo.")


def main() -> None:
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    logger.info("Bot iniciado.")
    app.run_polling()


if __name__ == "__main__":
    main()
