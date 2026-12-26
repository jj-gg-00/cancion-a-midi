# Panel de audio

Controla todo el flujo desde el navegador: descargar de YouTube, separar en pistas,
pasar a MIDI, simplificar, editar y unir dos MIDI para Synthesia.

## Uso

Abre «Panel de audio» desde el escritorio, o haz doble clic en `abrir.bat`. Deja esa ventana abierta mientras lo uses; al cerrarla se
detiene todo.

1. Pega un enlace de YouTube y pulsa **Procesar**. Se guardan todas las pistas. Puedes
   añadir más enlaces: se hacen de uno en uno. Para usar un audio tuyo, cópialo en
   `..\yt-dlp-audio\descargas` y pulsa **Separar en pistas**.
2. En cada pista, escucha el **Audio** o el **MIDI**. Al cambiar de una a otra se mantiene
   el punto de la canción, para poder compararlas.
   La barra de abajo dibuja cuántas notas suenan en cada momento: haz clic donde veas
   barras altas para ir directo. En los MIDI unidos, verde arriba es la derecha y azul
   abajo, la izquierda.
3. Si una pista no aporta, pulsa **Eliminar**: su audio y su MIDI van a la papelera.
4. Si es difícil de tocar, elige un nivel: **Media**, **Fácil** o **Muy fácil**. El MIDI que
   escuchas, descargas y unes es el del nivel elegido.
5. Marca dos casillas. La pista más grave va a la mano izquierda (azul) y la otra a la
   derecha (verde); **Intercambiar** las cambia.
6. Pulsa **Unir para Synthesia** y, en el resultado, **Abrir en Synthesia** (aparece si está
   instalado). También puedes descargar el archivo o abrir su carpeta. Cada vez se abre una ventana nueva de Synthesia.

Las pistas eliminadas se pueden volver a añadir desde la misma canción, pero hay que
separarla otra vez. También puedes restaurarlas desde la papelera de Windows.

## Editar un MIDI

Pulsa **Editar** en una pista o en un MIDI unido: se abre en otra pestaña con un piano roll.
Al terminar pulsa **Guardar** (arriba a la derecha) o Ctrl+S.

- **El original no se toca.** En una pista se crea una versión **Editada**, que aparece junto
  a los niveles y pasa a ser la elegida. Parte del nivel que tuvieras puesto.
- En un MIDI unido se crea otro con el mismo nombre y «(edición)».
- Una unión ya hecha no cambia al editar sus pistas: vuelve a unirlas.
- Si ya había una versión editada, puedes seguir con ella o empezar otra; la anterior va a la
  papelera.
- La cuadrícula del editor no coincide con el compás de la canción, porque los MIDI siguen el
  tiempo real de la grabación. Para mover notas con libertad, desactiva el ajuste a la
  cuadrícula (el botón de la nota, arriba a la derecha).

## Niveles

Cada nivel está pensado para **una sola mano**, porque al unir dos pistas cada una es una mano.

| Nivel | Notas a la vez | Tiempo mínimo entre golpes |
| --- | --- | --- |
| Media | 3 | 0,12 s |
| Fácil | 2 | 0,22 s |
| Muy fácil | 1 | 0,35 s |

Se conserva la línea más destacada (la aguda, o la grave en el bajo) y se quitan saltos y
notas de paso. Bajo y voz siempre quedan a una nota. El MIDI original no se modifica.

## Dónde queda todo

| Qué | Carpeta |
| --- | --- |
| Canciones | `..\yt-dlp-audio\descargas` |
| Pistas | `..\bs-roformer-sw\pistas` |
| MIDI de cada pista | `..\pistas-a-midi\midis` |
| MIDI unidos | `uniones` |
| Editor de MIDI | `..\editor-midi` |

La carpeta `escucha` guarda los audios de los MIDI ya escuchados. Se puede borrar.

## Colores en Synthesia

Un MIDI no guarda colores. El archivo unido lleva una pista por mano, y con dos pistas
Synthesia reconoce las manos sola. Si alguna vez se equivoca: ajustes de la canción,
"Hands, Colors, and Instruments", elige la mano de cada pista y pulsa "Auto Color".
