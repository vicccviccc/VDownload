$ErrorActionPreference = 'Stop'
Set-Location (Split-Path -Parent $PSScriptRoot)
function Invoke-Checked([scriptblock] $Command) {
    & $Command
    if ($LASTEXITCODE -ne 0) { throw "Comando falhou: $LASTEXITCODE" }
}
function Download-Verified($Url, $Path, $Sha256) {
    Invoke-WebRequest -Uri $Url -OutFile $Path
    if ((Get-FileHash $Path -Algorithm SHA256).Hash -ne $Sha256) {
        throw "SHA256 incorreto: $Path"
    }
}
New-Item -ItemType Directory -Force build | Out-Null
Invoke-Checked { python -m pip install -r requirements.txt pyinstaller pillow }
Invoke-Checked { python packaging/make_icon.py }
Invoke-Checked { python -m PyInstaller --noconfirm --clean --onedir --windowed --name VDownload --icon build/vdownload.ico --collect-all yt_dlp --collect-all yt_dlp_ejs --recursive-copy-metadata yt-dlp app.py }

$target = (Resolve-Path dist/VDownload).Path
$tools = Join-Path $target 'tools'
$notices = Join-Path $target 'third-party'
New-Item -ItemType Directory -Force $tools, $notices | Out-Null

Download-Verified 'https://github.com/GyanD/codexffmpeg/releases/download/9.1/ffmpeg-9.1-essentials_build.zip' 'build/ffmpeg.zip' 'b9bbbb3acece000cbeec994f856649354e52c773807841e78908374b24d658fd'
Download-Verified 'https://github.com/denoland/deno/releases/download/v2.9.8/deno-x86_64-pc-windows-msvc.zip' 'build/deno.zip' 'cba84b26e0df5ae7f74fc66b86a95b866872a86292ebd84fa1e959927edd93bf'
Expand-Archive build/ffmpeg.zip build/ffmpeg -Force
Expand-Archive build/deno.zip build/deno -Force
foreach ($name in 'ffmpeg.exe', 'ffprobe.exe') {
    $exe = Get-ChildItem build/ffmpeg -Filter $name -Recurse -File | Select-Object -First 1
    if (-not $exe) { throw "Ausente: $name" }
    Copy-Item $exe.FullName $tools
}
Copy-Item build/deno/deno.exe $tools
$license = Get-ChildItem build/ffmpeg -Recurse -File | Where-Object { $_.Name -match '^LICENSE(\..+)?$' } | Select-Object -First 1
if (-not $license) { throw 'Licenca FFmpeg ausente' }
Copy-Item $license.FullName (Join-Path $notices 'FFmpeg-LICENSE.txt')
Invoke-WebRequest -Uri 'https://raw.githubusercontent.com/denoland/deno/v2.9.8/LICENSE.md' -OutFile (Join-Path $notices 'Deno-LICENSE.md')
Copy-Item packaging/THIRD_PARTY.md $notices
$pythonLicense = Join-Path (python -c "import sys; print(sys.base_prefix)") 'LICENSE.txt'
if (Test-Path $pythonLicense) { Copy-Item $pythonLicense (Join-Path $notices 'Python-LICENSE.txt') }
python -m pip freeze | Out-File (Join-Path $notices 'python-build-packages.txt') -Encoding utf8
& (Join-Path $tools 'ffmpeg.exe') -buildconf 2>&1 | Out-File (Join-Path $notices 'FFmpeg-buildconf.txt') -Encoding utf8
if ($LASTEXITCODE -ne 0) { throw 'ffmpeg -buildconf falhou' }

$iscc = Join-Path ${env:ProgramFiles(x86)} 'Inno Setup 6\ISCC.exe'
if (-not (Test-Path $iscc)) { throw 'Inno Setup 6 nao encontrado no runner' }
Invoke-Checked { & $iscc packaging/installer.iss }

$installer = (Resolve-Path build/installer/VDownload-Setup.exe).Path
$size = (Get-Item $installer).Length
$hash = (Get-FileHash $installer -Algorithm SHA256).Hash.ToLower()
"$hash  VDownload-Setup.exe" | Set-Content build/installer/SHA256.txt -Encoding ascii
"Installer: $size bytes ($([math]::Round($size / 1MB, 2)) MiB)" | Tee-Object -FilePath build/installer/size.txt
