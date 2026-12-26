"""Convierte pistas separadas en archivos MIDI."""

import argparse
import logging
import sys
import tempfile
import warnings
from pathlib import Path

warnings.filterwarnings("ignore")
logging.disable(logging.WARNING)

import numpy as np
import pretty_midi
import soundfile as sf
import soxr

CARPETA = Path(__file__).resolve().parent
ENTRADA = CARPETA.parent / "bs-roformer-sw" / "pistas"
# Instrumento General MIDI y rango de notas razonable de cada pista.
PISTAS = {
    "piano": (0, 21, 108),
    "bass": (33, 23, 67),
    "guitar": (25, 36, 88),
    "vocals": (52, 40, 84),
    "other": (4, 24, 103),  # piano eléctrico: se oyen bien tanto notas cortas como largas
}
SILENCIO_DB = -60
# Transkun es más preciso con piano y cuerda pulsada, pero con sintetizadores y sonidos
# sostenidos recorta las notas a un instante. Se usa solo si sus notas explican al menos
# esta parte del sonido que explican las de Basic Pitch.
MINIMO_TRANSKUN = 0.6
FRECUENCIA_ESPECTRO, SALTO, NOTA_BASE = 22050, 512, 24

_modelos = {}


def cargar_transkun():
    if "transkun" not in _modelos:
        import moduleconf
        import torch
        import transkun

        pesos = Path(transkun.__file__).parent / "pretrained"
        conf = moduleconf.parseFromFile(str(pesos / "2.0.conf"))["Model"]
        aparato = "cuda" if torch.cuda.is_available() else "cpu"
        if aparato == "cpu":
            print("  AVISO: no se detecta la GPU; en CPU tardará más.")
        modelo = conf.module.TransKun(conf=conf.config).to(aparato)
        datos = torch.load(pesos / "2.0.pt", map_location=aparato)
        modelo.load_state_dict(datos.get("best_state_dict", datos.get("state_dict")), strict=False)
        modelo.eval()
        _modelos["transkun"] = (modelo, aparato)
    return _modelos["transkun"]


def con_transkun(audio, frecuencia):
    """Devuelve (notas, pedal); cada nota es (inicio, fin, altura, fuerza)."""
    import torch

    modelo, aparato = cargar_transkun()
    audio = soxr.resample(audio, frecuencia, modelo.fs)
    with torch.no_grad():
        eventos = modelo.transcribe(torch.from_numpy(audio).to(aparato), discardSecondHalf=False)
    notas = [(e.start, e.end, e.pitch, e.velocity) for e in eventos if e.pitch > 0]
    pedal = [(e.start, e.end) for e in eventos if e.pitch == -64]
    return notas, pedal


def con_basic_pitch(audio, frecuencia, minimo, maximo, duracion_minima):
    from basic_pitch import ICASSP_2022_MODEL_PATH
    from basic_pitch.inference import Model, run_inference
    from basic_pitch.note_creation import model_output_to_notes

    if "basic" not in _modelos:
        _modelos["basic"] = Model(ICASSP_2022_MODEL_PATH)
    with tempfile.TemporaryDirectory() as carpeta:
        ruta = Path(carpeta) / "audio.wav"
        sf.write(ruta, audio, frecuencia)
        salida = run_inference(ruta, _modelos["basic"])
    _, notas = model_output_to_notes(
        salida, onset_thresh=0.6, frame_thresh=0.4, min_note_len=duracion_minima,
        min_freq=pretty_midi.note_number_to_hz(minimo - 0.5),
        max_freq=pretty_midi.note_number_to_hz(maximo + 0.5),
        include_pitch_bends=False, melodia_trick=True,
    )
    return [(float(n[0]), float(n[1]), int(n[2]), round(float(n[3]) * 127)) for n in notas]


def sin_armonicos(notas):
    """Quita las notas que solo son un armónico de otra más fuerte que suena a la vez."""
    notas = sorted(notas)
    limpias = []
    for i, nota in enumerate(notas):
        vecinas = notas[max(0, i - 40):i + 40]
        if not any(nota[2] - otra[2] in (12, 19, 24, 28) and nota[3] < 0.8 * otra[3]
                   and otra[0] - 0.06 <= nota[0] < otra[1] for otra in vecinas):
            limpias.append(nota)
    return limpias


def espectro(audio, frecuencia):
    import librosa

    mono = soxr.resample(audio.mean(axis=1), frecuencia, FRECUENCIA_ESPECTRO)
    return np.abs(librosa.cqt(mono, sr=FRECUENCIA_ESPECTRO, hop_length=SALTO,
                              fmin=librosa.midi_to_hz(NOTA_BASE), n_bins=84)) ** 2


def parte_explicada(notas, energia):
    """Qué parte (0 a 1) del sonido de la pista cubren las notas y sus armónicos."""
    cubierto = np.zeros(energia.shape, bool)
    for inicio, fin, altura, _ in notas:
        a = int(inicio * FRECUENCIA_ESPECTRO / SALTO)
        b = max(int(fin * FRECUENCIA_ESPECTRO / SALTO), a + 2)
        for armonico in (0, 12, 19, 24, 28, 31):
            fila = altura - NOTA_BASE + armonico
            if 0 <= fila < len(energia):
                cubierto[max(0, fila - 1):fila + 2, a:b] = True
    return float(energia[cubierto].sum() / max(energia.sum(), 1e-12))


def transcribir(nombre, audio, frecuencia):
    """Devuelve (notas, pedal, conversor usado)."""
    _, minimo, maximo = PISTAS[nombre]
    if nombre == "vocals":
        return con_basic_pitch(audio, frecuencia, minimo, maximo, 11), [], "Basic Pitch"
    basic = sin_armonicos(con_basic_pitch(audio, frecuencia, minimo, maximo, 8))
    if nombre == "other":
        return basic, [], "Basic Pitch"
    notas, pedal = con_transkun(audio, frecuencia)
    notas = [n for n in notas if minimo <= n[2] <= maximo]
    energia = espectro(audio, frecuencia)
    if parte_explicada(notas, energia) < MINIMO_TRANSKUN * parte_explicada(basic, energia):
        return basic, [], "Basic Pitch"
    return notas, pedal if nombre == "piano" else [], "Transkun"


def guardar_midi(ruta, nombre, notas, pedal):
    midi = pretty_midi.PrettyMIDI()
    instrumento = pretty_midi.Instrument(program=PISTAS[nombre][0], name=nombre)
    ultima = {}
    for inicio, fin, altura, fuerza in sorted(notas):
        anterior = ultima.get(altura)
        if anterior and anterior.end > inicio:  # la misma tecla no puede sonar dos veces a la vez
            anterior.end = inicio
        nota = pretty_midi.Note(int(np.clip(fuerza, 1, 127)), int(altura), float(inicio),
                                float(max(fin, inicio + 0.03)))
        instrumento.notes.append(nota)
        ultima[altura] = nota
    instrumento.notes = [n for n in instrumento.notes if n.end > n.start]
    for inicio, fin in pedal:
        instrumento.control_changes += [pretty_midi.ControlChange(64, 127, float(inicio)),
                                        pretty_midi.ControlChange(64, 0, float(fin))]
    midi.instruments.append(instrumento)
    parcial = ruta.with_suffix(".parcial")
    midi.write(str(parcial))
    parcial.replace(ruta)


def marcar_vacia(vacia, final):
    vacia.parent.mkdir(parents=True, exist_ok=True)
    vacia.touch()
    final.unlink(missing_ok=True)


def convertir_cancion(cancion, destino, nombres, repetir):
    fallos = 0
    for nombre in nombres:
        origen = next(iter(cancion.glob(f"{nombre}.*")), None)
        final = destino / f"{nombre}.mid"
        if origen is None:
            print(f"  {nombre}: no existe la pista")
            continue
        vacia = final.with_suffix(".vacia")  # marca de que ya se miró y no tiene notas
        if (final.exists() or vacia.exists()) and not repetir:
            print(f"  {nombre}: ya estaba hecha")
            continue
        try:
            audio, frecuencia = sf.read(origen, dtype="float32", always_2d=True)
            if np.abs(audio).max(initial=0) < 10 ** (SILENCIO_DB / 20):
                print(f"  {nombre}: la pista está en silencio", flush=True)
                marcar_vacia(vacia, final)
                continue
            notas, pedal, conversor = transcribir(nombre, audio, frecuencia)
            if not notas:
                print(f"  {nombre}: no se han encontrado notas", flush=True)
                marcar_vacia(vacia, final)
                continue
            destino.mkdir(parents=True, exist_ok=True)
            guardar_midi(final, nombre, notas, pedal)
            vacia.unlink(missing_ok=True)
            print(f"  {nombre}: {len(notas)} notas ({conversor})", flush=True)
        except Exception as error:  # una pista mala no debe parar las demás
            fallos += 1
            print(f"  ERROR en {nombre}: {error}", flush=True)
    return fallos


def main():
    parser = argparse.ArgumentParser(description="Convierte pistas en MIDI.")
    parser.add_argument("canciones", nargs="*", type=Path,
                        help="carpetas de canción (por defecto: todas las del separador)")
    parser.add_argument("-p", "--pistas", nargs="+", choices=list(PISTAS), default=list(PISTAS),
                        help="qué pistas convertir (por defecto: todas menos la batería)")
    parser.add_argument("-o", "--salida", type=Path, default=CARPETA / "midis")
    parser.add_argument("-r", "--repetir", action="store_true",
                        help="volver a convertir las que ya estaban hechas")
    args = parser.parse_args()

    canciones = args.canciones
    if not canciones and ENTRADA.is_dir():
        canciones = sorted(p for p in ENTRADA.iterdir() if p.is_dir() and not p.name.startswith("."))
    if not canciones:
        print(f"No hay canciones separadas en: {ENTRADA}")
        return 0

    fallos = 0
    for numero, cancion in enumerate(canciones, 1):
        cancion = cancion.resolve()
        print(f"\n[{numero}/{len(canciones)}] {cancion.name}", flush=True)
        if not cancion.is_dir():
            fallos += 1
            print("  ERROR: no existe la carpeta")
            continue
        destino = args.salida.resolve() / cancion.name
        fallos += convertir_cancion(cancion, destino, args.pistas, args.repetir)
        print(f"MIDI en: {destino}", flush=True)
    return 1 if fallos else 0


if __name__ == "__main__":
    sys.exit(main())
