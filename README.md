# Canción a MIDI

Convierte una canción en MIDI para tocarla al piano, desde un panel en tu navegador. Todo se
procesa en tu equipo.

*English summary [below](#english).*

![Panel con las pistas de una canción, sus MIDI y la unión para dos manos](docs/panel.jpg)

- **Separa** la canción en piano, bajo, guitarra, voz, batería y resto.
- **Convierte** cada pista en MIDI, menos la batería.
- **Compara** el audio y el MIDI de cada pista en el mismo punto de la canción.
- **Simplifica** lo que sea difícil de tocar, con tres niveles.
- **Edita** las notas en un piano roll incluido.
- **Une** dos pistas en un MIDI con una mano en cada una, listo para Synthesia o cualquier
  programa que lea MIDI.

## Qué necesitas

- Windows 10 u 11 de 64 bits y conexión a internet para instalar.
- Unos 20 GB libres durante la instalación; después ocupa unos 9 GB.
- Recomendable: tarjeta NVIDIA con 4 GB o más. En un portátil con RTX 3050, separar tarda casi lo que
  dura la canción; sin tarjeta, unas 6 veces más de lo que dura.

No hace falta tener Python ni nada más instalado.

## Instalar

1. Pulsa **Code → Download ZIP** y extráelo en una ruta corta, como `C:\Users\TU_USUARIO\cancion-a-midi`.
2. Haz doble clic en `instalar.bat`. Si Windows avisa de que no conoce el archivo, pulsa **Más
   información → Ejecutar de todas formas**.
3. Abre **Panel de audio** desde el escritorio.

Si la instalación se corta, vuelve a abrir `instalar.bat`: sigue donde se quedó.

| Opción | Para qué |
| --- | --- |
| `instalar.bat -Cpu` | No usar la tarjeta gráfica |
| `instalar.bat -Reparar` | Instalar todo de nuevo |
| `instalar.bat -Actualizar` | Actualizar yt-dlp si las descargas dejan de funcionar |

Para desinstalar, borra la carpeta y el acceso directo. No cambia nada más del sistema, salvo
los componentes de Visual C++ si faltaban.

## Usar

Pega un enlace en el panel, o copia tu propio audio en `yt-dlp-audio\descargas` y pulsa **Separar
en pistas**. El resto está explicado en [panel-audio](panel-audio/README.md).

Los mejores resultados salen con piano, bajo y guitarra. Con sintetizadores o varios instrumentos
mezclados, el MIDI es orientativo.

## Cómo está hecho

Cada carpeta es un módulo que también funciona por separado:

| Carpeta | Qué hace | Se apoya en |
| --- | --- | --- |
| [`yt-dlp-audio`](yt-dlp-audio/README.md) | Descarga el audio | [yt-dlp](https://github.com/yt-dlp/yt-dlp) |
| [`bs-roformer-sw`](bs-roformer-sw/README.md) | Separa en pistas | [audio-separator](https://github.com/nomadkaraoke/python-audio-separator), BS-RoFormer SW |
| [`pistas-a-midi`](pistas-a-midi/README.md) | Convierte, simplifica y une | [Transkun](https://github.com/Yujia-Yan/Skipping-The-Frame-Level), [Basic Pitch](https://github.com/spotify/basic-pitch) |
| [`editor-midi`](editor-midi/README.md) | Piano roll | [Signal](https://github.com/ryohey/signal) |
| [`panel-audio`](panel-audio/README.md) | Lo controla todo | Python, sin librerías |

El panel solo acepta conexiones de tu propio equipo.

## Uso responsable

Descarga y transforma solo música que tengas derecho a usar, y respeta las condiciones de cada
sitio. Este proyecto no incluye canciones.

## Licencia

El código de este repositorio es [MIT](LICENSE). El editor incluye Signal (MIT) y sonidos con
licencia GPL; los detalles están en [`editor-midi`](editor-midi/README.md#licencias). El resto de
programas y el modelo se descargan al instalar, cada uno con su licencia. La de los pesos de
BS-RoFormer SW no está clara: compruébala antes de un uso comercial.

No tiene relación con Synthesia, YouTube ni los proyectos mencionados.

## English

A local, browser-based panel for Windows that turns a song into MIDI: it splits the audio into
stems, transcribes each one, simplifies hard parts, lets you edit the notes in a piano roll, and
merges two stems into a two-hand file for Synthesia or any MIDI player. The interface is in Spanish.

Download the ZIP, extract it to a short path and run `instalar.bat`; nothing else is required. It
needs about 20 GB free while installing. An NVIDIA card is recommended, and `instalar.bat -Cpu`
runs without one. Only use music you have the rights to.
