"""Adapta el código de Signal (github.com/ryohey/signal, licencia MIT) para usarlo desde el panel.

Uso: python adaptar.py CARPETA_DE_SIGNAL
Probado con la versión 1fb86f99d15bb863d3812d5b134d5a24de4bdafb.
"""

import re
import shutil
import sys
from pathlib import Path

raiz = Path(sys.argv[1])


def cambiar(archivo, *cambios):
    ruta = raiz / archivo
    texto = ruta.read_text(encoding="utf-8")
    for viejo, nuevo in cambios:
        if texto.count(viejo) != 1:
            sys.exit(f"{archivo}: no encuentro (o está repetido) lo que hay que cambiar:\n{viejo}")
        texto = texto.replace(viejo, nuevo)
    ruta.write_text(texto, encoding="utf-8", newline="\n")


# 1. Nada sale a internet: fuera analítica, fuentes remotas, informes de errores y caché propia.
pagina = raiz / "app/edit.html"
html = pagina.read_text(encoding="utf-8")
html = re.sub(r"  <!-- Global site tag.*?(?=  <link rel=\"icon\")", "", html, flags=re.S)
html = re.sub(r"  <!-- PWA -->.*?(?=</head>)", "", html, flags=re.S)
html = html.replace("<title>signal</title>", "<title>Editor de MIDI</title>").replace('href="/favicon.svg"', 'href="/editor/favicon.svg"')
assert "google" not in html
pagina.write_text(html, encoding="utf-8", newline="\n")
for sobra in (raiz / "app/public").iterdir():
    if sobra.is_file() and sobra.name not in ("favicon.svg", "cursor-pencil.svg"):
        sobra.unlink()
(raiz / "app/src/index.tsx").write_text('''import { createRoot } from "react-dom/client"
import { App } from "./components/App/App"

const rootElement = document.querySelector("#root")

if (rootElement === null) {
  throw new Error("Root element '#root' was not found")
}

createRoot(rootElement).render(<App />)
''', encoding="utf-8", newline="\n")
cambiar("app/vite.config.mts",
        ('''          auth: path.resolve(__dirname, "auth.html"),
          community: path.resolve(__dirname, "community.html"),
''', ""),
        ("minify: false,\n      sourcemap: true,", "minify: true,\n      sourcemap: false,"),
        ('publicDir: "public",', 'base: "/editor/",\n    publicDir: "public",'))
sonidos = raiz / "app/public/sonidos"
sonidos.mkdir(exist_ok=True)
for nombre in ("A320U.sf2", "A320U_drums.sf2"):
    shutil.copy(raiz / "electron/assets/soundfonts" / nombre, sonidos)
cambiar("packages/core/src/repositories/SoundFontRepository.ts",
        ("https://cdn.jsdelivr.net/gh/ryohey/signal@4569a31/public/A320U.sf2", "/editor/sonidos/A320U.sf2"))
cambiar("app/src/services/initServices.ts",
        ("https://cdn.jsdelivr.net/gh/ryohey/signal@6959f35/public/A320U_drums.sf2", "/editor/sonidos/A320U_drums.sf2"))

tema = raiz / "app/src/theme/Theme.ts"
tema.write_text(tema.read_text(encoding="utf-8").replace("Avenir, Lato", "'Segoe UI', sans-serif").replace("Roboto Mono, monospace", "Consolas, monospace"),
                encoding="utf-8", newline="\n")

# Al compilar se reúnen las licencias de todas las librerías que acaban dentro del editor.
cambiar("app/vite.config.mts",
        ('import path from "path"\n', 'import fs from "fs"\nimport path from "path"\n'),
        ("""      {
        name: "rewrite-path",""", """      {
        name: "licencias",
        generateBundle() {
          const textos = new Map<string, string>()
          for (const id of this.getModuleIds()) {
            const m = id.replace(/\\\\/g, "/").match(/^\\0?(.*\\/node_modules\\/(?:@[^/]+\\/)?[^/?]+)\\//)
            if (!m || !fs.existsSync(`${m[1]}/package.json`)) continue
            const p = JSON.parse(fs.readFileSync(`${m[1]}/package.json`, "utf8"))
            const archivos = fs.readdirSync(m[1]).filter((f) => /^(licen[cs]e|copying|notice)/i.test(f))
            const autor = typeof p.author === "string" ? p.author : (p.author?.name ?? "")
            textos.set(`${p.name} ${p.version}`, [
              `${p.name} ${p.version} - ${p.license ?? "?"}${autor ? ` - ${autor}` : ""}`,
              ...archivos.map((f) => fs.readFileSync(`${m[1]}/${f}`, "utf8").trim()),
            ].join("\\n\\n"))
          }
          this.emitFile({
            type: "asset",
            fileName: "LICENCIAS.txt",
            source: [...textos.keys()].sort().map((k) => textos.get(k)).join(`\\n\\n${"-".repeat(80)}\\n\\n`),
          })
        },
      },
      {
        name: "rewrite-path","""))

# 2. Fuera la cuenta y la nube, que necesitan los servidores de Signal.
cambiar("app/src/components/Navigation/Navigation.tsx",
        ('import Forum from "mdi-react/ForumIcon"\n', ""),
        ('import { UserButton } from "./UserButton"\n', 'import { SaveButton } from "./SaveButton"\n'),
        ('''
          <Tab>
            <Forum style={IconStyle} />
            <TabTitle>
              <a
                href="https://discord.gg/XQxzNdDJse"
                target="_blank"
                rel="noreferrer"
              >
                Discord
              </a>
            </TabTitle>
          </Tab>
''', ""),
        ("\n      <UserButton />\n", "\n      <SaveButton />\n"))
cambiar("app/src/components/Navigation/FileMenuButton.tsx",
        ('''      {user === null && (
        <>
          <MenuDivider />
          <MenuItem
            onClick={() => {
              setOpenSignInDialog(true)
            }}
          >
            <CloudOutlined style={{ marginRight: "0.5em" }} />
            <Localized name="please-sign-up" />
          </MenuItem>
        </>
      )}

''', ""),
        ('import CloudOutlined from "mdi-react/CloudOutlineIcon"\n', ""),
        ('import { useRootView } from "../../hooks/useRootView"\n', ""),
        ("  const { setOpenSignInDialog } = useRootView()\n", ""))

# 3. Abrir desde el panel y guardar en él. Para Signal es un archivo abierto más.
(raiz / "app/src/helpers/panelFile.ts").write_text('''// El panel abre el editor con ?open=/archivo/midi/<cancion>/<pista>
export const isPanelFile = (url: string) => url.startsWith("/archivo/")

export const readPanelFile = async (url: string) => {
  const response = await fetch(url)
  if (!response.ok) {
    throw new Error((await response.json()).error)
  }
  return await response.arrayBuffer()
}

// Lo justo de FileSystemFileHandle para que "Save" escriba en el panel
export const createPanelFileHandle = (url: string, name: string) =>
  ({
    kind: "file",
    name,
    createWritable: async () => {
      let data: BodyInit
      return {
        write: async (contents: BodyInit) => {
          data = contents
        },
        close: async () => {
          const response = await fetch(url.replace("/archivo/", "/guardar/"), {
            method: "POST",
            headers: { "Content-Type": "audio/midi" },
            body: data,
          })
          if (!response.ok) {
            throw new Error((await response.json()).error)
          }
        },
      }
    },
  }) as unknown as FileSystemFileHandle
''', encoding="utf-8", newline="\n")
(raiz / "app/src/components/Navigation/SaveButton.tsx").write_text('''import ContentSave from "mdi-react/ContentSaveIcon"
import type { FC } from "react"
import { useSongFile } from "../../hooks/useSongFile"
import { useSongSelector } from "../../hooks/useSongSelector"
import { IconStyle, Tab, TabTitle } from "./Navigation"

export const SaveButton: FC = () => {
  const isFromPanel = useSongSelector((song) => song.fileHandle !== null)
  const isSaved = useSongSelector((song) => song.isSaved)
  const { saveSong } = useSongFile()

  if (!isFromPanel) {
    return null
  }
  return (
    <Tab onClick={saveSong} className={isSaved ? undefined : "active"}>
      <ContentSave style={IconStyle} />
      <TabTitle>{isSaved ? "Guardado" : "Guardar"}</TabTitle>
    </Tab>
  )
}
''', encoding="utf-8", newline="\n")
cambiar("app/src/components/OnInit/OnInit.tsx",
        ('import { getCloudSongId, getExternalMidiUrl } from "../../helpers/songUrl"\n',
         'import {\n  createPanelFileHandle,\n  isPanelFile,\n  readPanelFile,\n} from "../../helpers/panelFile"\n'
         'import { getCloudSongId, getExternalMidiUrl } from "../../helpers/songUrl"\n'),
        ('import { useLoadSongFromExternalMidiFile } from "../../features/cloud-file/hooks/cloudSong"\n', ""),
        ("  const loadSongFromExternalMidiFile = useLoadSongFromExternalMidiFile()\n", ""),
        ('''        const song = await loadSongFromExternalMidiFile(midiUrl)
        setSong(song)
''', '''        if (!isPanelFile(midiUrl)) {
          throw new Error("Este editor solo abre archivos del panel.")
        }
        const name =
          new URL(href).searchParams.get("nombre") ?? "Editor de MIDI"
        const song = songFromArrayBuffer(await readPanelFile(midiUrl))
        song.name = name
        song.fileHandle = createPanelFileHandle(midiUrl, `${name}.mid`)
        song.isSaved = true
        setSong(song)
'''))
cambiar("app/src/actions/file.ts",
        ('    alert("unable to save file")', '    alert(`No se ha podido guardar. ${(e as Error).message}`)'))
# Ctrl+S guarda en el panel aunque el navegador no sepa escribir archivos por su cuenta.
cambiar("app/src/hooks/useGlobalKeyboardShortcut.tsx",
        ("""  const handleSave = async () => {
    if (authUser) {""", """  const handleSave = async () => {
    if (songStore.song.fileHandle !== null) {
      await saveSong()
    } else if (authUser) {"""))
print("Signal adaptado.")
