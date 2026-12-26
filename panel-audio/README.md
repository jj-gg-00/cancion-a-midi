# Audio panel

Controls the whole process from the browser: download, split into stems, convert to MIDI, simplify,
edit and merge two MIDI files. The interface is in Spanish; each button is translated here.

## Use

Open **Panel de audio** from the desktop, or double-click `abrir.bat`. Keep that window open while
you use it; closing it stops everything.

1. Paste a YouTube link and click **Procesar** (process). You can add more links: they run one at a
   time. To use your own audio, copy it into `..\yt-dlp-audio\descargas` and click **Separar en
   pistas** (split into stems).
2. Listen to each stem's **Audio** or **MIDI**. Switching between them keeps your place in the song.
   The bottom bar shows how many notes play at each moment: click it to jump there. In merged files,
   green on top is the right hand and blue below is the left.
3. If a stem isn't useful, click **Eliminar** (delete): its audio and MIDI go to the Recycle Bin.
4. If a part is hard to play, choose a level: **Media** (medium), **Fácil** (easy) or **Muy fácil**
   (very easy). The chosen level is the one you hear, download and merge.
5. Tick two stems. The lower one goes to the left hand (blue) and the other to the right (green);
   **Intercambiar** swaps them.
6. Click **Unir para Synthesia** (merge) and then **Abrir en Synthesia** (open), which appears if
   Synthesia is installed. **Descargar** downloads the file for any other program.

You can add deleted stems back from the same song, which means splitting it again, or restore them
from the Recycle Bin.

## Edit a MIDI

Click **Editar** on a stem or a merged MIDI to open it in a piano roll. When you finish, click
**Guardar** (save, top right) or press Ctrl+S.

- **The original is never changed.** For a stem, an **Editada** (edited) version appears next to the
  levels. For a merged MIDI, a copy marked "(edición)" is created.
- Merged files don't change when you edit their stems: merge them again.
- If an edited version already exists, you can continue with it or start over; the old one goes to
  the Recycle Bin.
- The editor's grid doesn't match the song's beat, because the MIDI follows the recording's real
  timing. To move notes freely, turn off snapping (the note button, top right).

## Levels

Each level is designed for **one hand**, because each stem becomes one hand when you merge.

| Level | Notes at once | Minimum time between strikes |
| --- | --- | --- |
| Media | 3 | 0.12 s |
| Fácil | 2 | 0.22 s |
| Muy fácil | 1 | 0.35 s |

The most prominent line is kept, and jumps and passing notes are removed. Bass and vocals always end
up with one note at a time.

## Where everything is

| What | Folder |
| --- | --- |
| Songs | `..\yt-dlp-audio\descargas` |
| Stems | `..\bs-roformer-sw\pistas` |
| MIDI for each stem | `..\pistas-a-midi\midis` |
| Merged MIDI | `uniones` |
| MIDI editor | `..\editor-midi` |

The `escucha` folder holds the audio of MIDI files you have already played. You can delete it.

## Colors in Synthesia

MIDI files don't store colors. The merged file has one track per hand, which Synthesia normally
recognizes by itself. If it gets them wrong, open the song's "Hands, Colors, and Instruments"
settings, choose the hand for each track and click "Auto Color".
