"""Genera un MP3 a partir de un MIDI para poder escucharlo."""

import argparse
import sys
from pathlib import Path

import numpy as np
import pretty_midi
import soundfile as sf
import tinysoundfont

FRECUENCIA = 44100
SONIDOS = Path(pretty_midi.__file__).with_name("TimGM6mb.sf2")


def main():
    parser = argparse.ArgumentParser(description="Convierte un MIDI en MP3.")
    parser.add_argument("entrada", type=Path)
    parser.add_argument("salida", type=Path)
    args = parser.parse_args()

    midi = pretty_midi.PrettyMIDI(str(args.entrada))
    sinte = tinysoundfont.Synth(samplerate=FRECUENCIA)
    banco = sinte.sfload(str(SONIDOS))
    eventos = []  # (segundo, orden, función, argumentos)
    for canal, instrumento in enumerate(midi.instruments):
        canal += canal >= 9  # el canal 9 es el de percusión
        sinte.program_select(canal, banco, 0, instrumento.program)
        for nota in instrumento.notes:
            eventos.append((nota.start, 1, sinte.noteon, (canal, nota.pitch, nota.velocity)))
            eventos.append((nota.end, 0, sinte.noteoff, (canal, nota.pitch)))
        for cambio in instrumento.control_changes:
            eventos.append((cambio.time, 0, sinte.control_change, (canal, cambio.number, cambio.value)))
    eventos.sort(key=lambda e: e[:2])

    trozos, posicion = [], 0
    for segundo, _, funcion, argumentos in eventos:
        faltan = int(segundo * FRECUENCIA) - posicion
        if faltan > 0:
            trozos.append(np.frombuffer(bytes(sinte.generate(faltan)), np.float32))
            posicion += faltan
        funcion(*argumentos)
    trozos.append(np.frombuffer(bytes(sinte.generate(2 * FRECUENCIA)), np.float32))
    audio = np.concatenate(trozos).reshape(-1, 2)
    audio = audio * (0.8 / max(np.abs(audio).max(), 1e-6))

    args.salida.parent.mkdir(parents=True, exist_ok=True)
    parcial = args.salida.with_suffix(".parcial")
    sf.write(parcial, audio, FRECUENCIA, format="MP3")
    parcial.replace(args.salida)
    return 0


if __name__ == "__main__":
    sys.exit(main())
