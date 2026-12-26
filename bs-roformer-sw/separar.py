"""Separa canciones en 6 pistas con BS-RoFormer SW."""

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

import imageio_ffmpeg

CARPETA = Path(__file__).resolve().parent
ENTRADA = CARPETA.parent / "yt-dlp-audio" / "descargas"
MODELO = "BS-Roformer-SW.ckpt"
PISTAS = ["vocals", "drums", "bass", "guitar", "piano", "other"]
EXTENSIONES = {".mp3", ".m4a", ".opus", ".wav", ".flac", ".ogg", ".webm"}


def preparar_ffmpeg():
    """audio-separator busca 'ffmpeg' en el PATH: le damos el de imageio-ffmpeg."""
    carpeta = CARPETA / "bin"
    destino = carpeta / ("ffmpeg.exe" if sys.platform == "win32" else "ffmpeg")
    if not destino.exists():
        carpeta.mkdir(exist_ok=True)
        shutil.copy(imageio_ffmpeg.get_ffmpeg_exe(), destino)
    os.environ["PATH"] = str(carpeta) + os.pathsep + os.environ["PATH"]


def esta_hecha(carpeta, nombres):
    return all(any(carpeta.glob(f"{nombre}.*")) for nombre in nombres)


def buscar_canciones(rutas, salida, repetir, nombres):
    canciones = []
    for ruta in rutas:
        if ruta.is_dir():
            canciones += sorted(p for p in ruta.iterdir() if p.suffix.lower() in EXTENSIONES)
        elif ruta.is_file():
            canciones.append(ruta)
        else:
            print(f"No existe: {ruta}")
    if repetir:
        return canciones
    return [c for c in canciones if not esta_hecha(salida / c.stem, nombres)]


def crear_separador(temporal, formato):
    import torch
    from audio_separator.separator import Separator

    if not torch.cuda.is_available():
        print("AVISO: no se detecta la GPU; en CPU tardará mucho más.")
    separador = Separator(
        model_file_dir=str(CARPETA / "modelos"),
        output_dir=str(temporal),
        output_format=formato.upper(),
        use_soundfile=True,
        use_autocast=torch.cuda.is_available(),  # menos memoria de vídeo; en CPU solo frena
    )
    separador.load_model(model_filename=MODELO)
    return separador


def separar(separador, cancion, temporal, salida, nombres):
    shutil.rmtree(temporal, ignore_errors=True)
    temporal.mkdir(parents=True)
    # Pasamos antes a WAV: con un MP3 de entrada, la librería intenta guardar
    # el FLAC con el formato del MP3 y falla al final.
    entrada = salida / ".entrada.wav"
    subprocess.run(
        ["ffmpeg", "-loglevel", "error", "-y", "-i", str(cancion),
         "-vn", "-ar", "44100", "-ac", "2", "-c:a", "pcm_s16le", str(entrada)],
        check=True,
    )
    try:
        separador.separate(str(entrada))
    finally:
        entrada.unlink(missing_ok=True)

    pistas = list(temporal.iterdir())
    if not pistas:
        raise RuntimeError("el modelo no ha generado ninguna pista")

    destino = salida / cancion.stem
    # Los nombres salen como "cancion_(Vocals)_BS-Roformer-SW.flac".
    for pista in pistas:
        nombre = pista.stem.rsplit("_(", 1)[-1].split(")")[0].lower()
        if nombre in nombres:
            pista.rename(temporal / f"{nombre}{pista.suffix}")
        else:
            pista.unlink()
    # Las pistas solo aparecen en la carpeta final cuando están completas.
    destino.mkdir(exist_ok=True)
    for pista in temporal.iterdir():
        for vieja in destino.glob(f"{pista.stem}.*"):
            vieja.unlink()
        pista.rename(destino / pista.name)
    return destino


def main():
    parser = argparse.ArgumentParser(description="Separa canciones en pistas.")
    parser.add_argument("rutas", nargs="*", type=Path,
                        help="canciones o carpetas (por defecto: las descargas de yt-dlp)")
    parser.add_argument("-p", "--pistas", nargs="+", choices=PISTAS, default=PISTAS,
                        help="qué pistas guardar (por defecto: todas)")
    parser.add_argument("-o", "--salida", type=Path, default=CARPETA / "pistas")
    parser.add_argument("-f", "--formato", choices=["flac", "wav", "mp3"], default="flac")
    parser.add_argument("-r", "--repetir", action="store_true",
                        help="volver a separar las que ya estaban hechas")
    args = parser.parse_args()

    salida = args.salida.resolve()
    canciones = buscar_canciones(args.rutas or [ENTRADA], salida, args.repetir, args.pistas)
    if not canciones:
        print(f"No hay canciones nuevas que separar en: {', '.join(map(str, args.rutas or [ENTRADA]))}")
        return 0

    preparar_ffmpeg()
    salida.mkdir(parents=True, exist_ok=True)
    temporal = salida / ".temporal"
    separador = crear_separador(temporal, args.formato)

    fallos = 0
    for numero, cancion in enumerate(canciones, 1):
        print(f"\n[{numero}/{len(canciones)}] {cancion.name}")
        try:
            print(f"Pistas en: {separar(separador, cancion.resolve(), temporal, salida, args.pistas)}")
        except Exception as error:  # una canción mala no debe parar las demás
            fallos += 1
            print(f"ERROR: {error}")
    shutil.rmtree(temporal, ignore_errors=True)
    return 1 if fallos else 0


if __name__ == "__main__":
    sys.exit(main())
