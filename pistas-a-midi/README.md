# Pistas a MIDI

Convierte en MIDI las pistas que genera `bs-roformer-sw`.

## Uso

Haz doble clic en `convertir.bat`: convierte las canciones nuevas de
`..\bs-roformer-sw\pistas`. El resultado queda en `midis\<nombre de la canción>`,
con un archivo por pista.

```powershell
.\convertir.bat -p piano bass
```

| Opción | Para qué |
| --- | --- |
| `-p piano bass` | Convertir solo esas pistas: `piano`, `bass`, `guitar`, `vocals`, `other` |
| `-o "D:\Midis"` | Guardar en otra carpeta |
| `-r` | Volver a convertir las que ya estaban hechas |

Para una sola canción, pasa la ruta de su carpeta.

## Unir y escuchar

Con el Python del módulo (`env\Scripts\python.exe`):

- `unir.py IZQUIERDA.mid DERECHA.mid SALIDA.mid`: junta dos MIDI, una pista por mano, para Synthesia.
- `simplificar.py piano.mid`: crea `piano.media.mid`, `piano.facil.mid` y `piano.muyfacil.mid`, más fáciles de tocar con una mano.
- `escuchar.py ENTRADA.mid SALIDA.mp3`: genera un audio para oír el MIDI.

## Qué esperar

Hay dos conversores y el módulo elige en cada pista:

- **Transkun:** el más preciso con piano, bajo y guitarra. Con sintetizadores y sonidos
  sostenidos recorta las notas a un instante.
- **Basic Pitch:** siempre en la voz y en «Resto». En las demás pistas se usa cuando las
  notas de Transkun explican mucho menos sonido que las suyas.

La batería no se convierte. En «Resto» suelen mezclarse varios instrumentos, que acaban
juntos en el mismo MIDI.
