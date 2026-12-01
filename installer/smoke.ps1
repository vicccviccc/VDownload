$ErrorActionPreference = 'Stop'
$root = (Resolve-Path "$PSScriptRoot/..").Path
$msi = Join-Path $root 'dist\VicDownload-Setup.msi'
$dest = Join-Path $env:LOCALAPPDATA 'Programs\VicDownload'
$data = Join-Path $env:LOCALAPPDATA 'VDownload'
$sentinel = Join-Path $data 'msi-ci-preserve.txt'
New-Item -ItemType Directory -Force $data | Out-Null
Set-Content $sentinel 'preserve'
function Invoke-Msi([string]$verb, [string]$name) {
    $log = Join-Path $root "build-msi\$name.log"
    $p = Start-Process msiexec.exe -ArgumentList "$verb `"$msi`" /qn /norestart /L*v `"$log`"" -Wait -PassThru
    if ($p.ExitCode -ne 0) { Get-Content $log -Tail 80; throw "MSI $name failed: $($p.ExitCode)" }
}
Invoke-Msi '/i' 'install'
try {
    foreach ($file in @('VicDownload.exe','app.py','instalar.bat','LICENSE','THIRD_PARTY_NOTICES.md','requirements-msi.txt','package-inventory.json','VicDownload.ico')) {
        if (!(Test-Path (Join-Path $dest $file))) { throw "Missing file: $file" }
    }
    $inventory = Get-Content (Join-Path $dest 'package-inventory.json') -Raw | ConvertFrom-Json
    if ($inventory.bundled_third_party_runtimes) { throw 'Unexpected bundled runtime' }
    $native = @(Get-ChildItem $dest -Recurse -File | Where-Object { $_.Extension -in '.exe','.dll','.pyd','.whl','.lib' -and $_.FullName -ne (Join-Path $dest 'VicDownload.exe') })
    if ($native.Count) { throw 'Unexpected native binaries in installed payload' }
    foreach ($file in $inventory.files) {
        $path = Join-Path $dest $file.path
        if ((Get-FileHash $path -Algorithm SHA256).Hash.ToLower() -ne $file.sha256) { throw "Invalid hash: $path" }
    }
    $shell = New-Object -ComObject WScript.Shell
    foreach ($folder in @([Environment]::GetFolderPath('Desktop'), [Environment]::GetFolderPath('Programs'))) {
        $link = Join-Path $folder 'VicDownload.lnk'
        if (!(Test-Path $link)) { throw "Missing shortcut: $link" }
        $shortcut = $shell.CreateShortcut($link)
        if ($shortcut.TargetPath -ne (Join-Path $dest 'VicDownload.exe') -or $shortcut.Arguments -ne '') { throw "Invalid shortcut: $link" }
    }
    # Prepara Python e wheels pelos canais externos, sem executar WinGet de ferramentas no CI.
    $launcher = Start-Process (Join-Path $dest 'VicDownload.exe') -ArgumentList '--check-python' -Wait -PassThru
    if ($launcher.ExitCode -ne 0) { throw 'External Python preparation failed' }
    $python = Join-Path $data 'msi-venv\Scripts\python.exe'
    $env:VICDOWNLOAD_MSI = '1'
    Push-Location $dest
    try {
        & $python -B -c "import yt_dlp, importlib.util; assert importlib.util.find_spec('mutagen') is None; from PySide6.QtWidgets import QApplication; from app import App, configure_application, set_windows_app_id; set_windows_app_id(); q=QApplication([]); configure_application(q); w=App(check_environment=False); w.show(); q.processEvents(); assert w.windowTitle() == 'VicDownload'; assert not w.windowIcon().isNull(); assert 'MSI' in w.update_button.text(); w.navigate(1); q.processEvents(); w.close(); print('Installed app OK')"
        if ($LASTEXITCODE -ne 0) { throw 'Installed application test failed' }
    } finally { Pop-Location }
} finally { Invoke-Msi '/x' 'uninstall' }
if (Test-Path (Join-Path $dest 'app.py')) { throw 'App not removed' }
foreach ($folder in @([Environment]::GetFolderPath('Desktop'), [Environment]::GetFolderPath('Programs'))) {
    if (Test-Path (Join-Path $folder 'VicDownload.lnk')) { throw 'Shortcut not removed' }
}
if (!(Test-Path $sentinel)) { throw 'User data was deleted' }
if (!(Test-Path (Join-Path $data 'msi-venv\Scripts\python.exe'))) { throw 'External environment was deleted' }
Remove-Item $sentinel
Write-Host 'MSI install, external Python, shortcuts, uninstall and data preservation OK'
