"""Crea versiones más fáciles de un MIDI, pensadas para tocarlo con una sola mano."""

import argparse
import sys
from pathlib import Path

import numpy as np
import pretty_midi

# nivel: (notas a la vez, segundos mínimos entre golpes, castigo a los saltos)
NIVELES = {"media": (3, 0.12, 0.5), "facil": (2, 0.22, 1.0), "muyfacil": (1, 0.35, 1.5)}
UNA_VOZ = {"bass", "vocals"}
JUNTAS = 0.05   # notas que empiezan con menos diferencia forman un mismo golpe
ALCANCE = 12    # semitonos que abarca la mano
CERCA = 7       # hasta aquí la mano no tiene que saltar
VENTANA = 4.0   # segundos hacia atrás en los que se busca la nota anterior de la línea


def agrupar(notas):
    golpes = []
    for nota in sorted(notas, key=lambda n: (n.start, n.pitch)):
        if golpes and nota.start - golpes[-1][0].start < JUNTAS:
            golpes[-1].append(nota)
        else:
            golpes.append([nota])
    return golpes


def linea_principal(golpes, separacion, castigo, grave):
    """Elige como mucho una nota por golpe: la línea más destacada que la mano puede seguir."""
    mediana = np.median([n.velocity for g in golpes for n in g])
    candidatas = []  # (inicio, nota, golpe, valor)
    for i, golpe in enumerate(golpes):
        extremo = (min if grave else max)(n.pitch for n in golpe)
        for n in golpe:
            valor = min(n.velocity / mediana, 1.5) - 0.35 + 0.3 * min(n.end - n.start, 0.5)
            if n.pitch != extremo:  # la melodía suele ir arriba y el bajo, abajo
                valor -= 0.6
            candidatas.append((golpe[0].start, n, i, valor))
    total, previa, desde = [], [], 0
    for k, (inicio, nota, _, valor) in enumerate(candidatas):
        while candidatas[desde][0] < inicio - VENTANA:
            desde += 1
        # Tras un silencio más largo que la ventana se sigue desde la mejor línea anterior.
        mejor, origen = max(((total[j], j) for j in range(max(0, desde - 40), desde)), default=(0.0, None))
        for j in range(desde, k):
            espera = inicio - candidatas[j][0]
            if espera < separacion:
                break
            salto = max(0, abs(nota.pitch - candidatas[j][1].pitch) - CERCA) / 12
            puntos = total[j] - castigo * salto * max(0.0, 1 - espera)
            if puntos > mejor:
                mejor, origen = puntos, j
        total.append(mejor + valor)
        previa.append(origen)
    k = int(np.argmax(total))
    linea = []
    while k is not None:
        linea.append((candidatas[k][2], candidatas[k][1]))
        k = previa[k]
    return linea[::-1]


def simplificar(notas, nivel, pista=""):
    """Devuelve notas nuevas; las originales no se tocan."""
    if not notas:
        return []
    maximo, separacion, castigo = NIVELES[nivel]
    if pista in UNA_VOZ:
        maximo = 1
    grave = pista == "bass"
    golpes = agrupar(notas)
    linea = linea_principal(golpes, separacion, castigo, grave)
    salida = []
    for i, (golpe, guia) in enumerate(linea):
        elegidas, clases = [guia], {guia.pitch % 12}
        for n in sorted(golpes[golpe], key=lambda n: -n.velocity):
            distancia = n.pitch - guia.pitch if grave else guia.pitch - n.pitch
            if len(elegidas) < maximo and 2 < distancia <= ALCANCE and n.pitch % 12 not in clases:
                elegidas.append(n)
                clases.add(n.pitch % 12)
        # Se suelta antes del golpe siguiente: así nunca hay que sujetar una nota y tocar otra.
        inicio = golpes[golpe][0].start
        limite = golpes[linea[i + 1][0]][0].start if i + 1 < len(linea) else float("inf")
        for n in elegidas:
            salida.append(pretty_midi.Note(n.velocity, n.pitch, inicio, max(min(n.end, limite), inicio + 0.05)))
    return salida


def main():
    parser = argparse.ArgumentParser(description="Crea las versiones media, fácil y muy fácil de un MIDI.")
    parser.add_argument("entrada", type=Path, help="por ejemplo piano.mid; crea piano.media.mid, piano.facil.mid...")
    parser.add_argument("-p", "--pista", help="tipo de pista (piano, bass, guitar, vocals, other); por defecto, el nombre")
    args = parser.parse_args()

    pista = args.pista or args.entrada.stem
    for nivel in NIVELES:
        midi = pretty_midi.PrettyMIDI(str(args.entrada))
        for instrumento in midi.instruments:
            instrumento.notes = simplificar(instrumento.notes, nivel, pista)
        destino = args.entrada.with_name(f"{args.entrada.stem}.{nivel}.mid")
        parcial = destino.with_suffix(".parcial")
        midi.write(str(parcial))
        parcial.replace(destino)
        print(f"{nivel}: {sum(len(i.notes) for i in midi.instruments)} notas")
    return 0


if __name__ == "__main__":
    sys.exit(main())
