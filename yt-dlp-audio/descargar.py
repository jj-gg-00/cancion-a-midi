"""Descarga el audio de videos de YouTube con yt-dlp."""

import argparse
import shutil
import sys
from pathlib import Path

import imageio_ffmpeg
import yt_dlp

CARPETA = Path(__file__).resolve().parent


def buscar_deno():
    """YouTube exige un motor de JavaScript; usamos el deno instalado en .venv."""
    local = Path(sys.executable).with_name("deno.exe" if sys.platform == "win32" else "deno")
    return str(local) if local.exists() else shutil.which("deno")


def crear_opciones(formato, salida, lista):
    procesos = [
        {"key": "FFmpegExtractAudio", "preferredcodec": formato, "preferredquality": "0"},
        {"key": "FFmpegMetadata"},
    ]
    opciones = {
        "format": "bestaudio[ext=m4a]/bestaudio/best" if formato == "m4a" else "bestaudio/best",
        "outtmpl": str(salida / "%(title)s [%(id)s].%(ext)s"),
        "noplaylist": not lista,
        "ignoreerrors": "only_download" if lista else False,
        "windowsfilenames": True,
        "ffmpeg_location": imageio_ffmpeg.get_ffmpeg_exe(),
        "postprocessors": procesos,
    }
    deno = buscar_deno()
    if deno:
        opciones["js_runtimes"] = {"deno": {"path": deno}}
    return opciones


def main():
    parser = argparse.ArgumentParser(description="Descarga audio de YouTube.")
    parser.add_argument("urls", nargs="*", help="una o varias URL (si no pones ninguna, se pregunta)")
    parser.add_argument("-f", "--formato", choices=["mp3", "m4a", "opus", "wav"], default="mp3")
    parser.add_argument("-o", "--salida", type=Path, default=CARPETA / "descargas",
                        help="carpeta de destino (por defecto: descargas)")
    parser.add_argument("-l", "--lista", action="store_true", help="descargar la lista de reproducción completa")
    args = parser.parse_args()

    urls = args.urls or input("Pega la URL del video: ").split()
    if not urls:
        parser.error("no has indicado ninguna URL")

    try:
        with yt_dlp.YoutubeDL(crear_opciones(args.formato, args.salida, args.lista)) as ydl:
            codigo = 0
            for url in urls:
                info = ydl.extract_info(url)
                if not info:
                    codigo = 1
                    continue
                for video in info.get("entries") or [info]:
                    for archivo in (video or {}).get("requested_downloads") or []:
                        # Línea fija para que otros programas sepan qué se ha descargado.
                        print(f"ARCHIVO: {archivo['filepath']}", flush=True)
    except yt_dlp.utils.DownloadError:
        return 1  # yt-dlp ya ha mostrado el error

    if codigo == 0:
        print(f"\nListo. Audio guardado en: {args.salida.resolve()}")
    return codigo


if __name__ == "__main__":
    sys.exit(main())
