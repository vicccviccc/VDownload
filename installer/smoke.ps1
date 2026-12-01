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
    if ($p.ExitCode -ne 0) {
        Get-Content $log -Tail 80
        throw "MSI $name failed: $($p.ExitCode)"
    }
}
Invoke-Msi '/i' 'install'
try {
    $python = Join-Path $dest 'runtime\python.exe'
    $pythonw = Join-Path $dest 'runtime\pythonw.exe'
    foreach ($file in @($python, $pythonw, (Join-Path $dest 'launch.pyw'), (Join-Path $dest 'VicDownload.ico'))) {
        if (!(Test-Path $file)) { throw "Missing file: $file" }
    }
    $desktop = [Environment]::GetFolderPath('Desktop')
    $menu = [Environment]::GetFolderPath('Programs')
    $shell = New-Object -ComObject WScript.Shell
    foreach ($folder in @($desktop, $menu)) {
        $link = Join-Path $folder 'VicDownload.lnk'
        if (!(Test-Path $link)) { throw "Missing shortcut: $link" }
        $shortcut = $shell.CreateShortcut($link)
        if ($shortcut.TargetPath -ne $pythonw -or $shortcut.Arguments -notmatch 'launch.pyw') {
            throw "Invalid shortcut: $link"
        }
    }
    foreach ($file in @('runtime-inventory.json','SOURCE-ACCESS.md','THIRD_PARTY\CPython-LICENSE.txt')) {
        if (!(Test-Path (Join-Path $dest $file))) { throw "Missing distribution notice: $file" }
    }
    $inventory = Get-Content (Join-Path $dest 'runtime-inventory.json') -Raw | ConvertFrom-Json
    if ($inventory.packages.name -contains 'mutagen') { throw 'Mutagen was unexpectedly bundled' }
    if ($inventory.packages.Count -ne 12) { throw 'Unexpected package count' }
    # Exercita a interface real já instalada, sem acessar a rede ou instalar ferramentas.
    $env:VICDOWNLOAD_MSI = '1'
    Push-Location $dest
    try {
        & $python -B -c "import sys, yt_dlp, importlib.util; assert importlib.util.find_spec('mutagen') is None; from pathlib import Path; from PySide6.QtWidgets import QApplication; from app import App, configure_application; assert Path(sys.prefix).resolve() == Path(sys.executable).parent.resolve(); q=QApplication([]); configure_application(q); w=App(check_environment=False); w.show(); q.processEvents(); assert w.windowTitle() == 'VicDownload'; assert 'MSI' in w.update_button.text(); w.navigate(1); q.processEvents(); w.close(); print('Installed app OK')"
        if ($LASTEXITCODE -ne 0) { throw 'Installed application test failed' }
    } finally { Pop-Location }
    if (!(Test-Path $sentinel)) { throw 'User data was lost' }
} finally {
    Invoke-Msi '/x' 'uninstall'
}
if (Test-Path (Join-Path $dest 'runtime\python.exe')) { throw 'Runtime not removed' }
foreach ($folder in @([Environment]::GetFolderPath('Desktop'), [Environment]::GetFolderPath('Programs'))) {
    if (Test-Path (Join-Path $folder 'VicDownload.lnk')) { throw 'Shortcut not removed' }
}
if (!(Test-Path $sentinel)) { throw 'User data was deleted' }
Remove-Item $sentinel
Write-Host 'MSI install, runtime, shortcuts, uninstall and data preservation OK'
