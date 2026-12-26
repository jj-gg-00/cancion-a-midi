# Canción a MIDI (song to MIDI)

Turn a song into MIDI you can play on the piano, from a panel in your browser. Everything runs on
your own computer.

> The interface and the installer are in Spanish. This guide gives the button names with their
> meaning.

![Panel showing a song's stems, their MIDI files and the two-hand merge](docs/panel.jpg)

- **Split** a song into piano, bass, guitar, vocals, drums and other.
- **Transcribe** every stem to MIDI, except the drums.
- **Compare** a stem's audio and MIDI at the same point of the song.
- **Simplify** parts that are hard to play, with three levels.
- **Edit** the notes in the built-in piano roll.
- **Merge** two stems into one MIDI with one hand each, ready for Synthesia or any program that
  reads MIDI.

## Requirements

- 64-bit Windows 10 or 11, and an internet connection to install.
- About 20 GB free while installing; it takes about 9 GB afterwards.
- Recommended: an NVIDIA card with 4 GB or more. On an RTX 3050 laptop, splitting takes almost as
  long as the song itself; without a card, roughly 6 times the song's length.

You don't need Python or anything else beforehand.

## Install

1. Click **Code → Download ZIP** and extract it to a short path, such as
   `C:\Users\YOUR_USER\cancion-a-midi`.
2. Double-click `instalar.bat`. If Windows doesn't recognize the file, click **More info → Run
   anyway**.
3. Open **Panel de audio** from the desktop.

If the installation is interrupted, open `instalar.bat` again: it picks up where it left off.

| Option | What it does |
| --- | --- |
| `instalar.bat -Cpu` | Don't use the graphics card |
| `instalar.bat -Reparar` | Reinstall everything |
| `instalar.bat -Actualizar` | Update yt-dlp if downloads stop working |

To uninstall, delete the folder and the shortcut. Nothing else on the system changes, except for
the Visual C++ components if they were missing.

## Use

Paste a link into the panel and click **Procesar** (process), or copy your own audio into
`yt-dlp-audio\descargas` and click **Separar en pistas** (split into stems). The rest is explained in
[panel-audio](panel-audio/README.md).

Piano, bass and guitar give the best results. With synthesizers or several instruments mixed
together, treat the MIDI as a starting point.

## How it's built

Each folder is a module that also works on its own:

| Folder | What it does | Built on |
| --- | --- | --- |
| [`yt-dlp-audio`](yt-dlp-audio/README.md) | Downloads the audio | [yt-dlp](https://github.com/yt-dlp/yt-dlp) |
| [`bs-roformer-sw`](bs-roformer-sw/README.md) | Splits it into stems | [audio-separator](https://github.com/nomadkaraoke/python-audio-separator), BS-RoFormer SW |
| [`pistas-a-midi`](pistas-a-midi/README.md) | Transcribes, simplifies and merges | [Transkun](https://github.com/Yujia-Yan/Skipping-The-Frame-Level), [Basic Pitch](https://github.com/spotify/basic-pitch) |
| [`editor-midi`](editor-midi/README.md) | Piano roll | [Signal](https://github.com/ryohey/signal) |
| [`panel-audio`](panel-audio/README.md) | Controls everything | Python, no libraries |

The panel only accepts connections from your own computer.

## Responsible use

Only download and transform music you have the right to use, and follow each site's terms. This
project contains no songs.

## License

The code in this repository is [MIT](LICENSE). The editor includes Signal (MIT) and GPL-licensed
sounds; see [`editor-midi`](editor-midi/README.md#licenses). The other programs and the model are
downloaded during installation, each under its own license. The license of the BS-RoFormer SW
weights is unclear: check it before any commercial use.

Not affiliated with Synthesia, YouTube or any of the projects mentioned.
