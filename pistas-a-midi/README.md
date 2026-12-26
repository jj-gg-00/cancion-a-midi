# Stems to MIDI

Turns the stems made by `bs-roformer-sw` into MIDI.

Double-click `convertir.bat` to convert the new songs in `..\bs-roformer-sw\pistas`. The result goes
to `midis\<song name>`, one file per stem.

```powershell
.\convertir.bat -p piano bass
```

| Option | What it does |
| --- | --- |
| `-p piano bass` | Convert only these stems: `piano`, `bass`, `guitar`, `vocals`, `other` |
| `-o "D:\Midis"` | Save to another folder |
| `-r` | Convert again even if it was already done |

For a single song, pass the path to its folder.

## Merge, simplify and listen

With the module's Python (`env\Scripts\python.exe`):

- `unir.py LEFT.mid RIGHT.mid OUTPUT.mid`: merges two MIDI files, one track per hand.
- `simplificar.py piano.mid`: creates `piano.media.mid`, `piano.facil.mid` and `piano.muyfacil.mid`,
  which are easier to play with one hand.
- `escuchar.py INPUT.mid OUTPUT.mp3`: renders the MIDI to audio.

## What to expect

There are two transcribers, and the module picks one for each stem:

- **Transkun:** the most accurate for piano, bass and guitar. It cuts synthesizers and sustained
  sounds down to an instant.
- **Basic Pitch:** always used for vocals and "other". For the remaining stems, it is used when
  Transkun's notes explain much less of the sound.

Drums are not converted. "Other" often mixes several instruments, which end up in the same MIDI.
