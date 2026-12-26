# Split songs into stems (BS-RoFormer SW)

Extracts 6 stems from each song: vocals, drums, bass, guitar, piano and other.

Double-click `separar.bat` to split the new songs in `..\yt-dlp-audio\descargas`. The stems go to
`pistas\<song name>`. You can also drag songs or folders onto `separar.bat`.

| Option | What it does |
| --- | --- |
| `-p piano bass` | Keep only these stems: `vocals`, `drums`, `bass`, `guitar`, `piano`, `other` |
| `-f mp3` | Output format: `flac` (default), `wav`, `mp3` |
| `-o "D:\Stems"` | Save to another folder |
| `-r` | Split songs again even if they were already done |

## Notes

- On an RTX 3050 Laptop (4 GB) it takes almost as long as the song.
- The folder takes several GB, plus your stems.
- `versiones.txt` pins the tested versions; `requirements.txt` is used with older NVIDIA cards.
- The license of the model weights is unclear: check it before any commercial use.
