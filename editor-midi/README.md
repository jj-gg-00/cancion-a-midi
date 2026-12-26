# MIDI editor

The piano roll that opens when you click **Editar** in the panel. It is
[Signal](https://github.com/ryohey/signal), by ryohey (MIT license, in `LICENCIA-signal.txt`),
adapted to run on your computer.

It doesn't open by itself: the panel serves it from the `web` folder. It needs no installation and
no internet connection.

## What differs from Signal

- **Guardar** (save) or Ctrl+S writes the MIDI back to the panel.
- No analytics, accounts, cloud or Discord. The sounds are included.

## Licenses

- Signal: MIT (`LICENCIA-signal.txt`).
- Bundled libraries: `web\LICENCIAS.txt`. Those without their own text use MIT or Apache 2.0, both
  included in that file.
- `A320U.sf2` and `A320U_drums.sf2` sounds: © 2005 Milton Paredes, GNU GPL v2 or later
  (`LICENCIA-sonidos.txt`). They are separate, unmodified files.

## Rebuild it

Only needed to move to another version of Signal. Requires Git, Python and Node 24.

1. Clone Signal into a short path and check out the tested version:
   `git clone https://github.com/ryohey/signal` and
   `git checkout 1fb86f99d15bb863d3812d5b134d5a24de4bdafb`.
2. Apply the changes: `python adaptar.py SIGNAL_FOLDER`. If Signal has changed too much, it stops and
   shows which part it can't find.
3. In Signal's folder: `corepack enable`, `pnpm install --frozen-lockfile` and
   `pnpm exec turbo build "--filter=signal^..."`.
4. In its `app` folder: `pnpm exec vite build`. Copy `app\dist` here as `web`.
