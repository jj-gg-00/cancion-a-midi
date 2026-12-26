# Editor de MIDI

Editor de piano roll que abre el panel al pulsar **Editar**. Es
[Signal](https://github.com/ryohey/signal), de ryohey (licencia MIT, en
`LICENCIA-signal.txt`), adaptado para funcionar en tu equipo.

No se abre solo: lo sirve el panel desde la carpeta `web`. No necesita instalar nada ni
conexión a internet.

## Qué cambia respecto a Signal

- **Guardar** (o Ctrl+S) escribe el MIDI en el panel.
- Sin analítica, cuentas, nube ni Discord. Los sonidos están incluidos.

## Licencias

- Signal: MIT (`LICENCIA-signal.txt`).
- Librerías que incluye: `web\LICENCIAS.txt`. Las que no traen texto propio usan MIT o
  Apache 2.0, cuyos textos están en ese mismo archivo.
- Sonidos `A320U.sf2` y `A320U_drums.sf2`: © 2005 Milton Paredes, GNU GPL v2 o posterior
  (`LICENCIA-sonidos.txt`). Son archivos independientes, sin modificar.

## Volver a compilarlo

Solo hace falta para pasar a otra versión de Signal. Requiere Git, Python y Node 24.

1. Descarga Signal en una ruta corta y sitúate en la versión probada:
   `git clone https://github.com/ryohey/signal` y
   `git checkout 1fb86f99d15bb863d3812d5b134d5a24de4bdafb`.
2. Aplica los cambios: `python adaptar.py CARPETA_DE_SIGNAL`. Si Signal ha cambiado
   demasiado, se detiene e indica qué parte no encuentra.
3. En la carpeta de Signal: `corepack enable`, `pnpm install --frozen-lockfile` y
   `pnpm exec turbo build "--filter=signal^..."`.
4. En su carpeta `app`: `pnpm exec vite build`. Copia `app\dist` aquí como `web`.
