"""Panel local que controla el flujo: descargar, separar, pasar a MIDI, simplificar y unir."""

import ctypes
import hashlib
import json
import mimetypes
import os
import re
import subprocess
import sys
import threading
import time
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, unquote, urlparse

CARPETA = Path(__file__).resolve().parent
MODULOS = CARPETA.parent
PUERTO = 8765

DESCARGADOR = MODULOS / "yt-dlp-audio"
SEPARADOR = MODULOS / "bs-roformer-sw"
CONVERSOR = MODULOS / "pistas-a-midi"
EDITOR = MODULOS / "editor-midi" / "web"
DESCARGAS = DESCARGADOR / "descargas"
PISTAS = SEPARADOR / "pistas"
MIDIS = CONVERSOR / "midis"
UNIONES = CARPETA / "uniones"
ESCUCHA = CARPETA / "escucha"
SYNTHESIA = [Path(os.environ[v]) / "Synthesia" / "Synthesia.exe"
             for v in ("ProgramFiles(x86)", "ProgramFiles") if v in os.environ]

NOMBRES = {"piano": "Piano", "bass": "Bajo", "guitar": "Guitarra",
           "vocals": "Voz", "other": "Resto", "drums": "Batería"}
SIN_MIDI = {"drums"}
NIVELES = {"media": "media", "facil": "fácil", "muyfacil": "muy fácil"}
EDITADO = "editado"  # la versión retocada a mano: no se regenera nunca
ETIQUETAS = {**NIVELES, EDITADO: "editado"}
UNION_EDITADA = " (edición)"
MAXIMO_MIDI = 20_000_000
EXT_PISTA = (".flac", ".wav", ".mp3")
AUDIO = {".mp3", ".m4a", ".opus", ".wav", ".flac", ".ogg", ".webm"}
YOUTUBE = {"youtube.com", "www.youtube.com", "m.youtube.com", "music.youtube.com", "youtu.be"}


class ErrorUsuario(Exception):
    """Fallo que se muestra tal cual en el panel."""


# ---------------------------------------------------------------- canciones

def clave(nombre):
    return hashlib.sha1(nombre.encode()).hexdigest()[:12]


def buscar(carpeta, nombre, extensiones):
    for extension in extensiones:
        ruta = carpeta / f"{nombre}{extension}"
        if ruta.is_file():
            return ruta
    return None


_leidos = {}


def leer_midi(ruta):
    """Pistas con notas de un MIDI, sin librerías externas: [(nombre, [(inicio, fin, altura)])]."""
    marca = (str(ruta), ruta.stat().st_mtime_ns)
    if marca in _leidos:
        return _leidos[marca]
    datos, i, pistas, tempos = ruta.read_bytes(), 14, [], {0: 500000}
    por_negra = int.from_bytes(datos[12:14], "big")

    def variable():
        nonlocal i
        valor = 0
        while True:
            valor = valor << 7 | datos[i] & 0x7F
            i += 1
            if not datos[i - 1] & 0x80:
                return valor

    while i + 8 <= len(datos):
        fin = i + 8 + int.from_bytes(datos[i + 4:i + 8], "big")
        es_pista, i, estado, pulso = datos[i:i + 4] == b"MTrk", i + 8, 0, 0
        nombre, notas, sonando = "", [], {}
        while es_pista and i < fin:
            pulso += variable()
            if datos[i] & 0x80:
                estado = datos[i]
                i += 1
            if estado in (0xFF, 0xF0, 0xF7):
                tipo = datos[i] if estado == 0xFF else None
                i += estado == 0xFF
                largo = variable()
                if tipo == 0x51:
                    tempos[pulso] = int.from_bytes(datos[i:i + largo], "big")
                elif tipo == 0x03:
                    nombre = datos[i:i + largo].decode("utf-8", "replace")
                i += largo
                continue
            if estado >> 4 in (8, 9):
                altura = datos[i]
                if estado >> 4 == 9 and datos[i + 1]:
                    sonando.setdefault(altura, []).append(pulso)
                elif sonando.get(altura):
                    notas.append((sonando[altura].pop(0), pulso, altura))
            i += 1 if estado >> 4 in (0xC, 0xD) else 2
        if notas:
            pistas.append((nombre, notas))
        i = fin

    cambios, segundos, anterior = [], 0.0, 0
    for pulso in sorted(tempos):
        segundos += (pulso - anterior) * cambios[-1][2] if cambios else 0
        cambios.append((pulso, segundos, tempos[pulso] / 1e6 / por_negra))
        anterior = pulso

    def a_segundos(pulso):
        desde, base, ritmo = next(c for c in reversed(cambios) if c[0] <= pulso)
        return base + (pulso - desde) * ritmo

    _leidos[marca] = [(n, [(a_segundos(a), a_segundos(b), h) for a, b, h in notas]) for n, notas in pistas]
    return _leidos[marca]


def resumen_midi(ruta):
    """(número de notas, altura media)."""
    alturas = [altura for _, notas in leer_midi(ruta) for _, _, altura in notas]
    return len(alturas), sum(alturas) / len(alturas) if alturas else 0


PASO = 0.5  # segundos que resume cada valor de densidad


def densidad(midi):
    """Por cada pista del MIDI, cuántas notas suenan en cada medio segundo."""
    pistas = []
    for nombre, notas in leer_midi(midi):
        cuenta = [0] * (int(max(fin for _, fin, _ in notas) / PASO) + 1)
        for inicio, fin, _ in notas:
            for k in range(int(inicio / PASO), max(int(inicio / PASO), int((fin - 0.01) / PASO)) + 1):
                cuenta[k] += 1
        mano = {"Left Hand": "izq", "Right Hand": "der"}.get(nombre)
        pistas.append({"mano": mano, "notas": cuenta})
    return {"paso": PASO, "pistas": pistas}


def nombres_canciones():
    fechas = {}
    if DESCARGAS.is_dir():
        for p in DESCARGAS.iterdir():
            if p.suffix.lower() in AUDIO:
                fechas[p.stem] = p.stat().st_mtime
    for raiz in (PISTAS, MIDIS):
        if raiz.is_dir():
            for p in raiz.iterdir():
                if p.is_dir() and not p.name.startswith("."):
                    fechas[p.name] = max(fechas.get(p.name, 0), p.stat().st_mtime)
    return sorted(fechas, key=fechas.get, reverse=True)


def nombre_de(id_cancion):
    for nombre in nombres_canciones():
        if clave(nombre) == id_cancion:
            return nombre
    raise ErrorUsuario("Esa canción ya no existe.")


def describir(nombre):
    pistas = []
    for pista, visible in NOMBRES.items():
        audio = buscar(PISTAS / nombre, pista, EXT_PISTA)
        midi = buscar(MIDIS / nombre, pista, (".mid",))
        if not (audio or midi):
            continue
        dato = {"id": pista, "nombre": visible, "audio": bool(audio), "midi": bool(midi),
                "admite_midi": pista not in SIN_MIDI,
                "vacia": bool(buscar(MIDIS / nombre, pista, (".vacia",)))}
        if midi:
            dato["notas"], dato["altura"] = resumen_midi(midi)
            dato["niveles"] = {n: resumen_midi(r)[0] for n in NIVELES if vigente(r := midi_simple(midi, n), midi)}
            if (editado := midi_simple(midi, EDITADO)).is_file():
                dato["niveles"][EDITADO] = resumen_midi(editado)[0]
        pistas.append(dato)
    carpeta = UNIONES / nombre
    uniones = sorted(carpeta.glob("*.mid"), key=lambda p: p.stat().st_mtime, reverse=True) if carpeta.is_dir() else []
    return {
        "id": clave(nombre),
        "nombre": re.sub(r" \[[\w-]{11}\]$", "", nombre),
        "original": bool(buscar_original(nombre)),
        "pistas": pistas,
        "uniones": [{"archivo": u.name, "nombre": u.stem.rsplit(" - ", 1)[-1]} for u in uniones],
    }


def buscar_original(nombre):
    return buscar(DESCARGAS, nombre, sorted(AUDIO))


def midi_simple(midi, nivel):
    return midi.with_name(f"{midi.stem}.{nivel}.mid")


def vigente(simple, midi):
    """Una versión simplificada deja de valer si el MIDI original se ha vuelto a convertir."""
    return simple.is_file() and simple.stat().st_mtime_ns >= midi.stat().st_mtime_ns


# ---------------------------------------------------------------- procesos

def python_de(modulo):
    python = modulo / "env" / "Scripts" / "python.exe"
    if not python.is_file():
        raise ErrorUsuario(f"Falta instalar el módulo {modulo.name}: abre instalar.bat.")
    return str(python)


ENTORNO = {**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUNBUFFERED": "1"}


class Trabajo:
    ETAPAS = (("descargar", "Descargar"), ("separar", "Separar"), ("midi", "MIDI"))
    _contador = 0

    def __init__(self, pistas, url=None, nombre=None):
        Trabajo._contador += 1
        self.id = Trabajo._contador
        self.pistas, self.url, self.nombre = pistas, url, nombre
        self.estado = "en cola"
        self.etapas = {e: "pendiente" for e, _ in self.ETAPAS}
        if nombre:
            self.etapas["descargar"] = "omitida"
        if not self.con_midi():
            self.etapas["midi"] = "omitida"
        self.avance = None
        self.mensaje = ""
        self.avisos = []
        self.proceso = None
        self.cancelado = False

    def con_midi(self):
        return [p for p in self.pistas if p not in SIN_MIDI]

    def como_dato(self):
        return {
            "id": self.id, "estado": self.estado, "avance": self.avance, "mensaje": self.mensaje,
            "titulo": re.sub(r" \[[\w-]{11}\]$", "", self.nombre) if self.nombre else self.url,
            "pistas": [NOMBRES[p] for p in self.pistas], "avisos": self.avisos,
            "cancion": clave(self.nombre) if self.nombre else None,
            "etapas": [{"id": e, "nombre": n, "estado": self.etapas[e]} for e, n in self.ETAPAS],
        }

    def ejecutar(self):
        self.estado = "en marcha"
        try:
            if self.url:
                self.etapa("descargar", self.descargar)
            self.etapa("separar", self.separar)
            if self.con_midi():
                self.etapa("midi", self.convertir)
            self.estado = "hecho"
        except ErrorUsuario as error:
            self.estado, self.mensaje = "error", str(error)
        except Exception as error:
            self.estado, self.mensaje = "error", f"Fallo inesperado: {error}"
        if self.cancelado:
            self.estado, self.mensaje = "cancelado", ""
        self.avance = None

    def etapa(self, id_etapa, funcion):
        if self.cancelado:
            raise ErrorUsuario("")
        self.etapas[id_etapa], self.avance = "en marcha", None
        try:
            funcion()
        except Exception:
            self.etapas[id_etapa] = "error"
            raise
        self.etapas[id_etapa] = "hecha"

    def lanzar(self, orden, al_leer):
        """Ejecuta un módulo y pasa cada línea (también las barras de progreso) a `al_leer`."""
        self.proceso = subprocess.Popen(orden, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                        stderr=subprocess.STDOUT, env=ENTORNO)
        if self.cancelado:  # se canceló justo mientras arrancaba
            matar(self.proceso)
        resto, errores = b"", []
        while True:
            trozo = self.proceso.stdout.read1(4096)
            if not trozo:
                break
            *lineas, resto = re.split(rb"[\r\n]+", resto + trozo)
            for linea in lineas:
                texto = linea.decode("utf-8", "replace").strip()
                if "ERROR" in texto:
                    errores.append(re.sub(r"\x1b\[[\d;]*m", "", texto).split("ERROR", 1)[1].strip(" :"))
                al_leer(texto)
        codigo = self.proceso.wait()
        if self.cancelado:
            raise ErrorUsuario("")
        if codigo:
            raise ErrorUsuario(errores[-1] if errores else f"El módulo terminó con el código {codigo}.")

    def descargar(self):
        def leer(texto):
            if m := re.match(r"\[download\]\s+([\d.]+)%", texto):
                self.avance = float(m[1])
            elif texto.startswith("[ExtractAudio]"):
                self.avance, self.mensaje = None, "Convirtiendo a mp3"
            elif texto.startswith("ARCHIVO: "):
                self.nombre = Path(texto[9:]).stem

        self.mensaje = "Descargando de YouTube"
        self.lanzar([python_de(DESCARGADOR), str(DESCARGADOR / "descargar.py"), "--", self.url], leer)
        if not self.nombre:
            raise ErrorUsuario("La descarga terminó sin dejar ningún archivo.")

    def separar(self):
        faltan = [p for p in self.pistas if not buscar(PISTAS / self.nombre, p, EXT_PISTA)]
        if not faltan:
            return
        original = buscar_original(self.nombre)
        if not original:
            raise ErrorUsuario("No está el audio original de esta canción en la carpeta de descargas.")
        cargado = False

        def leer(texto):
            nonlocal cargado
            if re.match(r"\[\d+/\d+\] ", texto):
                cargado, self.mensaje = True, "Separando pistas"
            elif cargado and (m := re.match(r"(\d+)%\|", texto)):
                self.avance = float(m[1])

        self.mensaje = "Cargando el modelo"
        self.lanzar([python_de(SEPARADOR), str(SEPARADOR / "separar.py"), str(original), "-p", *faltan], leer)

    def convertir(self):
        pistas = self.con_midi()
        hechas = 0

        def leer(texto):
            nonlocal hechas
            m = re.match(r"(?:ERROR en )?(\w+): (.+)", texto)
            if not m or m[1] not in pistas:
                return
            hechas += 1
            self.avance = 100 * hechas / len(pistas)
            if "notas (" not in m[2] and "ya estaba" not in m[2]:
                self.avisos.append(f"{NOMBRES[m[1]]}: {m[2]}")

        self.mensaje = "Convirtiendo a MIDI"
        self.lanzar([python_de(CONVERSOR), str(CONVERSOR / "convertir.py"), str(PISTAS / self.nombre), "-p", *pistas], leer)

    def cancelar(self):
        self.cancelado = True
        if self.estado == "en cola":
            self.estado = "cancelado"
        elif self.proceso and self.proceso.poll() is None:
            matar(self.proceso)


def matar(proceso):
    # /T: el Python del entorno y ffmpeg son procesos hijos del que lanzamos.
    subprocess.run(["taskkill", "/T", "/F", "/PID", str(proceso.pid)], capture_output=True)


trabajos = []
aviso_cola = threading.Condition()


def atender_cola():
    """Un trabajo cada vez: la GPU no tiene memoria para dos."""
    while True:
        with aviso_cola:
            while not (siguiente := next((t for t in trabajos if t.estado == "en cola"), None)):
                aviso_cola.wait()
        siguiente.ejecutar()


def encolar(datos):
    pistas = [p for p in NOMBRES if p in datos["pistas"]] if "pistas" in datos else list(NOMBRES)
    if not pistas:
        raise ErrorUsuario("Marca al menos una pista.")
    if datos.get("cancion"):
        trabajo = Trabajo(pistas, nombre=nombre_de(datos["cancion"]))
    else:
        url = str(datos.get("url") or "").strip()
        partes = urlparse(url if "://" in url else f"https://{url}")
        if partes.scheme not in ("http", "https") or partes.hostname not in YOUTUBE:
            raise ErrorUsuario("Pega un enlace de YouTube.")
        # Solo el video, aunque el enlace venga de una lista.
        video = parse_qs(partes.query).get("v")
        trabajo = Trabajo(pistas, url=f"https://www.youtube.com/watch?v={quote(video[0])}" if video else partes.geturl())
    with aviso_cola:
        trabajos.append(trabajo)
        aviso_cola.notify()
    return trabajo.como_dato()


# ---------------------------------------------------------------- MIDI

candado_escucha = threading.Lock()
candado_simple = threading.Lock()


def ejecutar_corto(orden):
    r = subprocess.run(orden, stdin=subprocess.DEVNULL, capture_output=True, env=ENTORNO)
    if r.returncode:
        lineas = r.stderr.decode("utf-8", "replace").strip().splitlines()
        raise ErrorUsuario(lineas[-1] if lineas else "No se pudo completar.")


def ruta_mp3(midi):
    marca = f"{midi}|{midi.stat().st_mtime_ns}"
    return ESCUCHA / f"{clave(marca)}.mp3"


def mp3_de(midi):
    destino = ruta_mp3(midi)
    with candado_escucha:
        if not destino.exists():
            ejecutar_corto([python_de(CONVERSOR), str(CONVERSOR / "escuchar.py"), str(midi), str(destino)])
    return destino


def midi_de(nombre, pista, nivel="original"):
    """MIDI de una pista en el nivel pedido; crea las versiones simplificadas si faltan."""
    if pista not in NOMBRES or nivel not in ("original", *ETIQUETAS):
        raise ErrorUsuario("Pista o nivel desconocido.")
    midi = buscar(MIDIS / nombre, pista, (".mid",))
    if not midi:
        raise ErrorUsuario("Esa pista no tiene MIDI.")
    if nivel == "original":
        return midi
    simple = midi_simple(midi, nivel)
    if nivel == EDITADO:
        if not simple.is_file():
            raise ErrorUsuario("Esa pista no tiene versión editada.")
        return simple
    with candado_simple:
        if not vigente(simple, midi):
            ejecutar_corto([python_de(CONVERSOR), str(CONVERSOR / "simplificar.py"), str(midi)])
    return simple


def simplificar(datos):
    midi_de(nombre_de(datos.get("cancion")), datos.get("pista"), datos.get("nivel"))
    return {}


def a_la_papelera(rutas):
    """Papelera de Windows, para que un borrado por error tenga vuelta atrás."""
    class Operacion(ctypes.Structure):
        _fields_ = [("hwnd", ctypes.c_void_p), ("wFunc", ctypes.c_uint), ("pFrom", ctypes.c_wchar_p),
                    ("pTo", ctypes.c_wchar_p), ("fFlags", ctypes.c_ushort), ("fAnyOperationsAborted", ctypes.c_int),
                    ("hNameMappings", ctypes.c_void_p), ("lpszProgressTitle", ctypes.c_wchar_p)]

    borrar, sin_ventanas_y_reversible = 3, 0x0004 | 0x0010 | 0x0040 | 0x0400
    lista = ctypes.create_unicode_buffer("\0".join(map(str, rutas)) + "\0")
    operacion = Operacion(wFunc=borrar, pFrom=ctypes.cast(lista, ctypes.c_wchar_p), fFlags=sin_ventanas_y_reversible)
    ctypes.windll.shell32.SHFileOperationW(ctypes.byref(operacion))
    if any(r.exists() for r in rutas):
        raise ErrorUsuario("No se ha podido eliminar: algún programa está usando la pista. Ciérralo y vuelve a probar.")


def eliminar(datos):
    nombre, pista = nombre_de(datos.get("cancion")), datos.get("pista")
    if pista not in NOMBRES:
        raise ErrorUsuario("Pista desconocida.")
    if any(t.nombre == nombre and t.estado in ("en cola", "en marcha") for t in trabajos):
        raise ErrorUsuario("Esta canción se está procesando. Espera a que termine para eliminar pistas.")
    midis = [r for sufijo in ("", *(f".{n}" for n in ETIQUETAS)) if (r := buscar(MIDIS / nombre, pista + sufijo, (".mid",)))]
    audio = buscar(PISTAS / nombre, pista, EXT_PISTA)
    vacia = buscar(MIDIS / nombre, pista, (".vacia",))
    rutas = [r for r in (audio, vacia, *midis) if r]
    escuchas = [ruta_mp3(m) for m in midis]
    if rutas:
        a_la_papelera(rutas)
    for mp3 in escuchas:  # se puede volver a generar
        try:
            mp3.unlink(missing_ok=True)
        except OSError:
            pass
    return {}


def unir(datos):
    nombre = nombre_de(datos.get("cancion"))
    manos = [datos.get("izquierda"), datos.get("derecha")]
    if len(set(manos)) != 2 or not all(m in NOMBRES for m in manos):
        raise ErrorUsuario("Marca dos pistas distintas.")
    niveles = [(datos.get("niveles") or {}).get(m, "original") for m in manos]
    midis = [midi_de(nombre, m, n) for m, n in zip(manos, niveles)]
    partes = [f"{NOMBRES[m]} {ETIQUETAS[n]}" if n in ETIQUETAS else NOMBRES[m] for m, n in zip(manos, niveles)]
    titulo = describir(nombre)["nombre"][:80].strip()
    destino = UNIONES / nombre / f"{titulo} - {partes[0]} + {partes[1]}.mid"
    ejecutar_corto([python_de(CONVERSOR), str(CONVERSOR / "unir.py"), *map(str, midis), str(destino)])
    return {"archivo": destino.name}


def buscar_union(nombre, id_union):
    carpeta = UNIONES / nombre
    return next((p for p in carpeta.glob("*.mid") if clave(p.name) == id_union), None) if carpeta.is_dir() else None


def copiar_entero(origen, destino):
    parcial = destino.with_suffix(".parcial")
    parcial.write_bytes(origen.read_bytes())
    parcial.replace(destino)


def editar(datos):
    """Prepara la versión editada (el original no se toca) y devuelve la dirección del editor."""
    if not (EDITOR / "edit.html").is_file():
        raise ErrorUsuario("Falta instalar el editor de MIDI.")
    nombre = nombre_de(datos.get("cancion"))
    if datos.get("union"):
        union = buscar_union(nombre, datos["union"])
        if not union:
            raise ErrorUsuario("Ese MIDI unido ya no existe.")
        editado = union if union.stem.endswith(UNION_EDITADA) else union.with_name(f"{union.stem}{UNION_EDITADA}.mid")
        if not editado.exists():
            copiar_entero(union, editado)
        archivo, titulo = f"union/{clave(nombre)}/{clave(editado.name)}", editado.stem
    else:
        pista, nivel = datos.get("pista"), datos.get("nivel") or "original"
        origen = midi_de(nombre, pista, nivel)
        editado = midi_simple(midi_de(nombre, pista), EDITADO)
        if datos.get("de_nuevo") and nivel != EDITADO and editado.exists():
            a_la_papelera([editado])
        if not editado.exists():
            copiar_entero(origen, editado)
        archivo, titulo = f"midi/{clave(nombre)}/{pista}.{EDITADO}", f"{describir(nombre)['nombre']} - {NOMBRES[pista]}"
    return {"abrir": f"/editor/edit.html?open={quote('/archivo/' + archivo)}&nombre={quote(titulo)}"}


def guardar_editado(partes, contenido):
    """Solo se puede escribir sobre versiones editadas que ya existen."""
    tipo, id_cancion, que = partes
    ruta = archivo_pedido(partes) if tipo in ("union", "midi") else None
    if not ruta or not (que.endswith(f".{EDITADO}") if tipo == "midi" else ruta.stem.endswith(UNION_EDITADA)):
        raise ErrorUsuario("Ese archivo no se puede editar.")
    parcial = ruta.with_suffix(".parcial")
    parcial.write_bytes(contenido)
    try:
        if contenido[:4] != b"MThd":
            raise ValueError
        leer_midi(parcial)
    except (ValueError, IndexError):
        parcial.unlink()
        raise ErrorUsuario("El editor ha enviado un MIDI dañado; se conserva el anterior.")
    parcial.replace(ruta)
    return {}


def archivo_del_editor(ruta):
    """Archivo de la carpeta del editor, sin poder salir de ella."""
    archivo = (EDITOR / unquote(ruta.removeprefix("/editor/"))).resolve()
    return archivo if archivo.is_file() and archivo.is_relative_to(EDITOR.resolve()) else None


def synthesia():
    return next((p for p in SYNTHESIA if p.is_file()), None)


def abrir_en_synthesia(datos):
    union = buscar_union(nombre_de(datos.get("cancion")), datos.get("union"))
    if not union:
        raise ErrorUsuario("Ese MIDI unido ya no existe.")
    programa = synthesia()
    if not programa:
        raise ErrorUsuario("No encuentro Synthesia en este equipo.")
    # Independiente del panel: cerrar el panel no cierra Synthesia.
    subprocess.Popen([str(programa), str(union)], cwd=programa.parent, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                     stderr=subprocess.DEVNULL, creationflags=subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP)
    return {}


def archivo_pedido(partes):
    """Ruta en disco de /archivo/<tipo>/<canción>/<qué>. Nunca usa nombres del cliente como ruta."""
    tipo, id_cancion, que = partes
    nombre = nombre_de(id_cancion)
    if tipo in ("union", "union-audio"):
        ruta = buscar_union(nombre, que)
        return mp3_de(ruta) if ruta and tipo == "union-audio" else ruta
    que, _, nivel = que.partition(".")
    if que not in NOMBRES and que != "original":
        return None
    if tipo == "audio":
        return buscar_original(nombre) if que == "original" else buscar(PISTAS / nombre, que, EXT_PISTA)
    if tipo not in ("midi", "midi-audio"):
        return None
    midi = midi_de(nombre, que, nivel or "original")
    return mp3_de(midi) if tipo == "midi-audio" else midi


def densidad_pedida(partes):
    """Densidad de lo que suena en /archivo/<tipo>/...; vacía si no tiene MIDI."""
    tipo, id_cancion, que = partes
    if tipo == "audio":
        nombre = nombre_de(id_cancion)
        midi = buscar(MIDIS / nombre, que, (".mid",)) if que in NOMBRES else None
    else:
        midi = archivo_pedido([{"union-audio": "union", "midi-audio": "midi"}.get(tipo, ""), id_cancion, que])
    return densidad(midi) if midi else {"paso": PASO, "pistas": []}


def nombre_descarga(midi):
    pista, _, nivel = midi.stem.partition(".")
    return f"{midi.parent.name} - {NOMBRES[pista]}{' ' + ETIQUETAS[nivel] if nivel else ''}.mid"


def abrir_carpeta(datos):
    nombre = nombre_de(datos.get("cancion"))
    carpetas = {"pistas": PISTAS, "midis": MIDIS, "uniones": UNIONES}
    if datos.get("carpeta") not in carpetas:
        raise ErrorUsuario("Carpeta desconocida.")
    ruta = carpetas[datos["carpeta"]] / nombre
    if not ruta.is_dir():
        raise ErrorUsuario("Esa carpeta todavía no existe.")
    os.startfile(ruta)
    return {}


def cancelar(datos):
    for trabajo in trabajos:
        if trabajo.id == datos.get("id") and trabajo.estado in ("en cola", "en marcha"):
            trabajo.cancelar()
    return {}


def quitar_terminados(_):
    trabajos[:] = [t for t in trabajos if t.estado in ("en cola", "en marcha")]
    return {}


ACCIONES = {"/api/trabajos": encolar, "/api/cancelar": cancelar, "/api/unir": unir,
            "/api/simplificar": simplificar, "/api/eliminar": eliminar, "/api/editar": editar,
            "/api/synthesia": abrir_en_synthesia,
            "/api/abrir": abrir_carpeta, "/api/limpiar": quitar_terminados}


# ---------------------------------------------------------------- web

def estado():
    canciones = [describir(n) for n in nombres_canciones()]
    for cancion in canciones:
        for union in cancion["uniones"]:
            union["id"] = clave(union["archivo"])
    return {"panel": "flujo-audio", "canciones": canciones, "synthesia": bool(synthesia()),
            "pistas": [{"id": p, "nombre": n, "admite_midi": p not in SIN_MIDI} for p, n in NOMBRES.items()],
            "trabajos": [t.como_dato() for t in trabajos]}


class Peticion(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *_):
        pass

    def permitido(self):
        """Solo este equipo y esta página: otras webs abiertas no pueden dar órdenes al panel."""
        locales = {f"127.0.0.1:{PUERTO}", f"localhost:{PUERTO}"}
        origen = self.headers.get("Origin")
        return self.headers.get("Host") in locales and (not origen or origen.split("://")[-1] in locales)

    def responder(self, codigo, datos, tipo="application/json; charset=utf-8"):
        cuerpo = datos if isinstance(datos, bytes) else json.dumps(datos, ensure_ascii=False).encode()
        self.send_response(codigo)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(cuerpo)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(cuerpo)

    def do_GET(self):
        if not self.permitido():
            return self.responder(403, {"error": "No permitido"})
        ruta = urlparse(self.path).path
        try:
            if ruta == "/":
                return self.responder(200, (CARPETA / "index.html").read_bytes(), "text/html; charset=utf-8")
            if ruta == "/api/estado":
                return self.responder(200, estado())
            if ruta.startswith("/editor/") and (archivo := archivo_del_editor(ruta)):
                return self.enviar_archivo(archivo, descargar=False)
            partes = ruta.strip("/").split("/")
            if len(partes) == 4 and partes[0] == "archivo":
                archivo = archivo_pedido(partes[1:])
                if archivo:
                    return self.enviar_archivo(archivo, descargar=partes[1] in ("midi", "union"))
            if len(partes) == 4 and partes[0] == "densidad":
                return self.responder(200, densidad_pedida(partes[1:]))
            self.responder(404, {"error": "No encontrado"})
        except ErrorUsuario as error:
            self.responder(400, {"error": str(error)})
        except ConnectionError:
            self.close_connection = True  # el navegador cortó: normal al cambiar de pista

    def do_POST(self):
        partes = urlparse(self.path).path.strip("/").split("/")
        if self.permitido() and len(partes) == 4 and partes[0] == "guardar" and self.headers.get_content_type() == "audio/midi":
            return self.guardar(partes[1:])
        if not self.permitido() or self.headers.get_content_type() != "application/json":
            return self.responder(403, {"error": "No permitido"})
        accion = ACCIONES.get(self.path)
        if not accion:
            return self.responder(404, {"error": "No encontrado"})
        try:
            datos = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
            self.responder(200, accion(datos))
        except ErrorUsuario as error:
            self.responder(400, {"error": str(error)})
        except (ValueError, AttributeError, TypeError):
            self.responder(400, {"error": "Petición no válida"})

    def guardar(self, partes):
        largo = int(self.headers.get("Content-Length") or 0)
        if not 0 < largo <= MAXIMO_MIDI:
            self.close_connection = True
            return self.responder(400, {"error": "Tamaño de archivo no válido."})
        contenido = self.rfile.read(largo)
        try:
            self.responder(200, guardar_editado(partes, contenido))
        except ErrorUsuario as error:
            self.responder(400, {"error": str(error)})
        except OSError as error:
            self.responder(500, {"error": f"No se pudo escribir el archivo: {error}"})

    def enviar_archivo(self, ruta, descargar):
        total = ruta.stat().st_size
        inicio, fin = 0, total - 1
        rango = re.fullmatch(r"bytes=(\d*)-(\d*)", self.headers.get("Range") or "")
        if rango and (rango[1] or rango[2]):
            if rango[1]:
                inicio = int(rango[1])
                fin = min(int(rango[2]), fin) if rango[2] else fin
            else:
                inicio = max(0, total - int(rango[2]))
            if inicio > fin:
                self.send_response(416)
                self.send_header("Content-Range", f"bytes */{total}")
                self.send_header("Content-Length", "0")
                return self.end_headers()
        self.send_response(206 if rango else 200)
        # Explícitos: en Windows el registro puede dar un tipo equivocado para .js y el navegador lo rechaza.
        tipos = {".html": "text/html; charset=utf-8", ".js": "text/javascript", ".css": "text/css", ".svg": "image/svg+xml",
                 ".mid": "audio/midi", ".flac": "audio/flac", ".mp3": "audio/mpeg"}
        self.send_header("Content-Type", tipos.get(ruta.suffix) or mimetypes.guess_type(ruta.name)[0] or "application/octet-stream")
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(fin - inicio + 1))
        self.send_header("Cache-Control", "no-store")
        if rango:
            self.send_header("Content-Range", f"bytes {inicio}-{fin}/{total}")
        if descargar:
            nombre = ruta.name if ruta.parent.parent == UNIONES else nombre_descarga(ruta)
            self.send_header("Content-Disposition", f"attachment; filename*=UTF-8''{quote(nombre)}")
        self.end_headers()
        with ruta.open("rb") as f:
            f.seek(inicio)
            quedan = fin - inicio + 1
            while quedan and (trozo := f.read(min(1 << 18, quedan))):
                self.wfile.write(trozo)
                quedan -= len(trozo)


class Servidor(ThreadingHTTPServer):
    allow_reuse_address = False  # en Windows permitiría abrir dos paneles en el mismo puerto
    daemon_threads = True


def main():
    direccion = f"http://127.0.0.1:{PUERTO}/"
    abrir = "--sin-navegador" not in sys.argv
    try:
        servidor = Servidor(("127.0.0.1", PUERTO), Peticion)
    except OSError:
        try:
            with urllib.request.urlopen(f"{direccion}api/estado", timeout=5) as r:
                ya_abierto = json.load(r).get("panel") == "flujo-audio"
        except (OSError, ValueError):
            ya_abierto = False
        if not ya_abierto:
            print(f"Otro programa está usando el puerto {PUERTO}.")
            return 1
        print("El panel ya estaba abierto.")
        if abrir:
            webbrowser.open(direccion)
        return 0
    threading.Thread(target=atender_cola, daemon=True).start()
    print(f"Panel abierto en {direccion}\nDeja esta ventana abierta mientras lo uses. Para salir, ciérrala.")
    if abrir:
        webbrowser.open(direccion)
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        pass
    for trabajo in list(trabajos):
        trabajo.cancelar()
    time.sleep(0.2)
    return 0


if __name__ == "__main__":
    sys.exit(main())
