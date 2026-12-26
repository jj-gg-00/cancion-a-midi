# Descargar audio de YouTube

## Uso

Haz doble clic en `descargar.bat`, pega la URL y pulsa Intro.
El audio se guarda en mp3 en la carpeta `descargas`.

La primera vez instala lo que falte (necesita internet).

Desde PowerShell:

```powershell
.\descargar.bat "https://www.youtube.com/watch?v=ID"
```

| Opción | Para qué |
| --- | --- |
| `-f m4a` | Otro formato: `mp3` (por defecto), `m4a`, `opus`, `wav` |
| `-o "D:\Musica"` | Guardar en otra carpeta |
| `-l` | Descargar la lista de reproducción completa |

Si la URL lleva `&` y falla desde la consola, usa el doble clic y pégala ahí.

## Si deja de funcionar

YouTube cambia a menudo. Actualiza yt-dlp:

```powershell
.\descargar.bat --actualizar
```

## Qué se instala

Python 3.13, yt-dlp, FFmpeg y Deno, todo dentro de esta carpeta y de `..\herramientas`,
sin cambiar el Python del sistema ni el PATH.
