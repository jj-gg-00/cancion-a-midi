# Separar canciones en pistas (BS-RoFormer SW)

Saca 6 pistas de cada canción: voz, batería, bajo, guitarra, piano y resto.

## Uso

Haz doble clic en `separar.bat`: separa las canciones nuevas de
`..\yt-dlp-audio\descargas`. Las pistas quedan en `pistas\<nombre de la canción>`.

También puedes arrastrar canciones o carpetas sobre `separar.bat`.

```powershell
.\separar.bat
```

| Opción | Para qué |
| --- | --- |
| `-p piano bass` | Guardar solo esas pistas: `vocals`, `drums`, `bass`, `guitar`, `piano`, `other` |
| `-f mp3` | Formato de salida: `flac` (por defecto), `wav`, `mp3` |
| `-o "D:\Pistas"` | Guardar en otra carpeta |
| `-r` | Volver a separar las que ya estaban hechas |

## Notas

- En una RTX 3050 Laptop (4 GB) tarda casi lo que dura la canción.
- La carpeta ocupa varios GB, además de tus `pistas`.
- `versiones.txt` fija las versiones probadas; `requirements.txt` se usa con tarjetas NVIDIA antiguas.
- La licencia de los pesos del modelo no está clara: compruébala antes de un uso comercial.
