"""Une dos MIDI en uno para Synthesia: una pista por mano."""

import argparse
import sys
from pathlib import Path

import pretty_midi


def leer_mano(ruta, nombre):
    mano = pretty_midi.Instrument(program=0, name=nombre)
    for instrumento in pretty_midi.PrettyMIDI(str(ruta)).instruments:
        mano.notes += instrumento.notes
        mano.control_changes += [c for c in instrumento.control_changes if c.number == 64]
    return mano


def main():
    parser = argparse.ArgumentParser(description="Une dos MIDI, uno por mano.")
    parser.add_argument("izquierda", type=Path)
    parser.add_argument("derecha", type=Path)
    parser.add_argument("salida", type=Path)
    args = parser.parse_args()

    midi = pretty_midi.PrettyMIDI()
    # Con solo dos pistas, Synthesia reconoce las manos: derecha en verde, izquierda en azul.
    midi.instruments = [leer_mano(args.derecha, "Right Hand"), leer_mano(args.izquierda, "Left Hand")]
    args.salida.parent.mkdir(parents=True, exist_ok=True)
    parcial = args.salida.with_suffix(".parcial")
    midi.write(str(parcial))
    parcial.replace(args.salida)
    print(f"MIDI unido en: {args.salida}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
