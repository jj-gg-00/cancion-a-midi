# Download audio from YouTube

Double-click `descargar.bat`, paste the URL and press Enter. The audio is saved as mp3 in the
`descargas` folder. The first run installs whatever is missing (needs internet).

From PowerShell:

```powershell
.\descargar.bat "https://www.youtube.com/watch?v=ID"
```

| Option | What it does |
| --- | --- |
| `-f m4a` | Another format: `mp3` (default), `m4a`, `opus`, `wav` |
| `-o "D:\Music"` | Save to another folder |
| `-l` | Download the whole playlist |

If the URL contains `&` and fails from the console, double-click the file and paste it there.

## If it stops working

YouTube changes often. Update yt-dlp:

```powershell
.\descargar.bat --actualizar
```

## What gets installed

Python 3.13, yt-dlp, FFmpeg and Deno, all inside this folder and `..\herramientas`. Your system's
Python and PATH are left alone.
