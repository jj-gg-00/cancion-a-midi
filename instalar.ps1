# Instala todo lo necesario dentro de esta carpeta. Se puede repetir: solo hace lo que falte.
param(
    [string]$Modulo,        # instalar solo una carpeta, p. ej. yt-dlp-audio
    [switch]$Cpu,           # no usar la tarjeta gráfica aunque la haya
    [switch]$Reparar,       # volver a instalar aunque ya esté hecho
    [switch]$Actualizar,    # poner al día yt-dlp, que deja de funcionar cuando YouTube cambia
    [switch]$SinAcceso      # no crear el acceso directo del escritorio
)
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
$base = $PSScriptRoot
$herramientas = Join-Path $base 'herramientas'
$uv = Join-Path $herramientas 'uv.exe'

$uvUrl = 'https://github.com/astral-sh/uv/releases/download/0.14.0/uv-x86_64-pc-windows-msvc.zip'
$uvHuella = '4599e5fcab7f4eb1c1524c2ead0a95f825971b5d32015cdc22477193b4b7e27f'
$modeloUrl = 'https://github.com/nomadkaraoke/python-audio-separator/releases/download/model-configs/'
$modeloArchivos = [ordered]@{
    'BS-Roformer-SW.yaml' = 'b558996f1e25eb48798bd6502505a5de94c4f966d6edfb1a0420f06cc40b501a'
    'BS-Roformer-SW.ckpt' = '24e7d35ee9c64415673d3fd33e06a67cac2c103c5df6267ba1576459c775916e'
}
# "torch" es la edición de PyTorch con la que se probó cada módulo en tarjetas NVIDIA recientes.
$modulos = [ordered]@{
    'yt-dlp-audio'   = @{ python = '3.13'; prueba = 'import yt_dlp, imageio_ffmpeg' }
    'bs-roformer-sw' = @{ python = '3.13'; torch = 'cu132'; prueba = 'import torch, imageio_ffmpeg; from audio_separator.separator import Separator' }
    'pistas-a-midi'  = @{ python = '3.11'; torch = 'cu130'; prueba = 'import logging; logging.disable(50); import torch, transkun, moduleconf, tinysoundfont, basic_pitch.inference' }
}

function Titulo($texto) { Write-Host "`n== $texto" -ForegroundColor Cyan }

function Ejecutar($programa, [string[]]$argumentos) {
    & $programa @argumentos
    if ($LASTEXITCODE) { throw "Falló: $(Split-Path $programa -Leaf) $($argumentos[0..1] -join ' ')" }
}

function Bajar($url, $destino, $huella) {
    if ((Test-Path $destino) -and (Get-FileHash $destino).Hash -eq $huella) { return }
    $parcial = "$destino.parcial"
    # curl viene con Windows. Continúa la descarga si se cortó antes.
    & "$env:SystemRoot\System32\curl.exe" -L --fail --retry 5 --retry-delay 3 -C - --progress-bar -o $parcial $url
    if ($LASTEXITCODE) { throw "No se pudo descargar $url. Revisa la conexión y vuelve a abrir instalar.bat." }
    if ((Get-FileHash $parcial).Hash -ne $huella) {
        Remove-Item $parcial
        throw "La descarga de $(Split-Path $destino -Leaf) no es la esperada. Vuelve a abrir instalar.bat."
    }
    Move-Item $parcial $destino -Force
}

function Preparar-Uv {
    if (Test-Path $uv) { return }
    Titulo 'Herramienta de instalación (uv)'
    New-Item -ItemType Directory -Force $herramientas | Out-Null
    $zip = Join-Path $herramientas 'uv.zip'
    Bajar $uvUrl $zip $uvHuella
    Expand-Archive $zip $herramientas -Force
    Remove-Item $zip
}

function Preparar-VisualC {
    # PyTorch lo necesita y un Windows recién instalado puede no traerlo.
    $faltan = 'msvcp140.dll', 'vcruntime140.dll', 'vcruntime140_1.dll' | Where-Object { -not (Test-Path "$env:SystemRoot\System32\$_") }
    if (-not $faltan) { return }
    Titulo 'Componentes de Visual C++ (Windows pedirá permiso)'
    $exe = Join-Path $herramientas 'vc_redist.x64.exe'
    & "$env:SystemRoot\System32\curl.exe" -L --fail --retry 5 --progress-bar -o $exe 'https://aka.ms/vs/17/release/vc_redist.x64.exe'
    if ($LASTEXITCODE) { throw 'No se pudieron descargar los componentes de Visual C++.' }
    $firma = Get-AuthenticodeSignature $exe
    if ($firma.Status -ne 'Valid' -or $firma.SignerCertificate.Subject -notmatch 'O=Microsoft Corporation') { throw 'El instalador de Visual C++ no está firmado por Microsoft.' }
    $proceso = Start-Process $exe -ArgumentList '/install', '/passive', '/norestart' -Verb RunAs -Wait -PassThru
    if ($proceso.ExitCode -notin 0, 1638, 3010) { throw "Visual C++ no se instaló (código $($proceso.ExitCode))." }
    Remove-Item $exe
}

function Elegir-Grafica {
    # exacta: versiones probadas con NVIDIA | auto: NVIDIA antigua | cpu: sin NVIDIA
    if ($Cpu) { return 'cpu' }
    $smi = Get-Command nvidia-smi -ErrorAction SilentlyContinue
    if ($smi) {
        # Sin Select-Object -First: cortaría el programa y parecería que ha fallado.
        $datos = @(& $smi.Source --query-gpu=driver_version,compute_cap --format=csv,noheader)[0]
        if ($LASTEXITCODE -eq 0 -and $datos -match '^(\d+)[\d.]*, *(\d+\.\d+)') {
            if ([int]$Matches[1] -ge 580 -and [double]::Parse($Matches[2], [cultureinfo]::InvariantCulture) -ge 7.5) { return 'exacta' }
            return 'auto'
        }
    }
    if (Get-CimInstance Win32_VideoController | Where-Object Name -match 'NVIDIA') {
        $script:avisoControlador = $true
        return 'exacta'
    }
    return 'cpu'
}

function Instalar-Modulo($nombre, $grafica) {
    $carpeta = Join-Path $base $nombre
    $marca = Join-Path $carpeta 'instalado.ok'
    if ((Test-Path $marca) -and -not $Reparar) { Write-Host "$nombre`: ya estaba instalado."; return }
    Titulo "Instalando $nombre"
    $datos = $modulos[$nombre]
    $python = Join-Path $carpeta 'env\Scripts\python.exe'
    Remove-Item $marca -ErrorAction SilentlyContinue
    Ejecutar $uv @('venv', '-q', '--clear', '--python', $datos.python, '--python-preference', 'only-managed', "$carpeta\env")
    $pip = @('pip', 'install', '--python', $python)
    $versiones = Join-Path $carpeta 'versiones.txt'
    if (-not $datos.torch) {
        Ejecutar $uv ($pip + @('-r', "$carpeta\requirements.txt"))
    } elseif ($grafica -eq 'auto') {
        Ejecutar $uv ($pip + @('--torch-backend=auto', '-r', "$carpeta\requirements.txt"))
        # Sin dependencias: piden TensorFlow y un compilador que aquí no hacen falta.
        if ($nombre -eq 'pistas-a-midi') { Ejecutar $uv ($pip + @('--no-deps', 'basic-pitch==0.4.0', 'transkun==2.0.1')) }
    } else {
        $edicion = $datos.torch
        if ($grafica -eq 'cpu') {
            $edicion = 'cpu'
            $sinGrafica = Join-Path $carpeta 'versiones-cpu.tmp'
            Get-Content $versiones | Where-Object { $_ -notmatch '^(nvidia|cuda)-' } | Set-Content $sinGrafica -Encoding ascii
            $versiones = $sinGrafica
        }
        Ejecutar $uv ($pip + @('--no-deps', '--only-binary', ':all:', "--torch-backend=$edicion", '-r', $versiones))
        if ($grafica -eq 'cpu') { Remove-Item $sinGrafica }
    }
    Write-Host 'Comprobando...'
    Ejecutar $python @('-W', 'ignore', '-c', $datos.prueba)
    Set-Content $marca 'ok' -Encoding ascii
}

function Bajar-Modelo {
    $carpeta = Join-Path $base 'bs-roformer-sw\modelos'
    New-Item -ItemType Directory -Force $carpeta | Out-Null
    foreach ($archivo in $modeloArchivos.Keys) {
        $destino = Join-Path $carpeta $archivo
        if ((Test-Path $destino) -and (Get-FileHash $destino).Hash -eq $modeloArchivos[$archivo]) { continue }
        Titulo "Modelo para separar pistas: $archivo"
        Bajar ($modeloUrl + $archivo) $destino $modeloArchivos[$archivo]
    }
}

function Crear-Acceso {
    $shell = New-Object -ComObject WScript.Shell
    $acceso = $shell.CreateShortcut((Join-Path ([Environment]::GetFolderPath('Desktop')) 'Panel de audio.lnk'))
    $acceso.TargetPath = Join-Path $base 'panel-audio\abrir.bat'
    $acceso.WorkingDirectory = Join-Path $base 'panel-audio'
    $acceso.IconLocation = "$env:SystemRoot\System32\imageres.dll,103"
    $acceso.Save()
}

try {
    if (-not [Environment]::Is64BitOperatingSystem) { throw 'Hace falta Windows de 64 bits.' }
    if ($base.Length -gt 80) { throw "La ruta de esta carpeta es demasiado larga y Windows daría errores.`nMuévela a un sitio más corto, como $env:USERPROFILE\panel-audio." }
    if ($Modulo -and -not $modulos.Contains($Modulo)) { throw "Módulo desconocido: $Modulo" }
    $env:UV_PYTHON_INSTALL_DIR = Join-Path $herramientas 'python'
    $env:UV_PYTHON_INSTALL_REGISTRY = '0'
    $env:UV_PYTHON_INSTALL_BIN = '0'
    $env:UV_NO_CONFIG = '1'
    $cachePropia = -not $env:UV_CACHE_DIR
    if ($cachePropia) { $env:UV_CACHE_DIR = Join-Path $herramientas 'cache' }

    if ($Actualizar) {
        Preparar-Uv
        Ejecutar $uv @('pip', 'install', '--upgrade', '--python', "$base\yt-dlp-audio\env\Scripts\python.exe", '-r', "$base\yt-dlp-audio\requirements.txt")
        exit 0
    }

    $pendientes = @(if ($Modulo) { $Modulo } else { $modulos.Keys }) | Where-Object { $Reparar -or -not (Test-Path "$base\$_\instalado.ok") }
    $libres = [math]::Floor((Get-PSDrive $base.Substring(0, 1)).Free / 1GB)
    if (($pendientes | Where-Object { $modulos[$_].torch }) -and $libres -lt 20) { throw "Hacen falta unos 20 GB libres durante la instalación y quedan $libres." }

    if ($pendientes) {
        Preparar-Uv
        Preparar-VisualC
        $grafica = Elegir-Grafica
        Write-Host ('Tarjeta gráfica: ' + @{ exacta = 'NVIDIA'; auto = 'NVIDIA (modelo o controlador antiguo)'; cpu = 'no se usa; separar será bastante más lento' }[$grafica])
        Write-Host 'Se descargan varios GB. Puedes seguir usando el equipo.'
        foreach ($nombre in $pendientes) { Instalar-Modulo $nombre $grafica }
    }
    if (-not $Modulo -or $Modulo -eq 'bs-roformer-sw') { Bajar-Modelo }
    if ($cachePropia -and (Test-Path $env:UV_CACHE_DIR)) { Remove-Item $env:UV_CACHE_DIR -Recurse -Force -ErrorAction SilentlyContinue }
    if (-not $Modulo -and -not $SinAcceso) { Crear-Acceso }

    Titulo 'Todo listo'
    if (-not $Modulo) { Write-Host $(if ($SinAcceso) { 'Abre panel-audio\abrir.bat.' } else { 'Abre "Panel de audio" desde el escritorio.' }) }
    if ($avisoControlador) {
        Write-Host "Tienes una tarjeta NVIDIA sin controlador. Instálalo desde Windows Update o nvidia.com para que`nseparar vaya rápido; no hace falta repetir esta instalación." -ForegroundColor Yellow
    }
    exit 0
} catch {
    Write-Host "`nNo se pudo completar la instalación.`n$($_.Exception.Message)" -ForegroundColor Red
    Write-Host 'Lo ya instalado se conserva: al volver a abrir instalar.bat, sigue donde se quedó.'
    exit 1
}
