@echo off
setlocal DisableDelayedExpansion
title VicDownload - Preparacao
cd /d "%~dp0" || goto :falha
if not exist "app.py" goto :arquivos
if not exist "requirements.txt" goto :arquivos
set "MODO=%~1"
set "VENV_DIR=%~dp0.venv"
set "REQ_FILE=requirements.txt"
if /i "%MODO%"=="--msi" goto :perfil_msi
if /i "%MODO%"=="--verificar-msi" goto :perfil_msi
if /i "%MODO%"=="--preparar-msi" goto :perfil_msi
if /i "%MODO%"=="--preparar-python-msi" goto :perfil_msi
goto :perfil_pronto

:perfil_msi
set "VICDOWNLOAD_MSI=1"
set "VENV_DIR=%LOCALAPPDATA%\VDownload\msi-venv"
set "REQ_FILE=requirements-msi.txt"

:perfil_pronto
set "VENV_PY=%VENV_DIR%\Scripts\python.exe"
call :atualizar_path

if /i "%MODO%"=="--verificar" goto :verificar
if /i "%MODO%"=="--abrir" goto :abrir
if /i "%MODO%"=="--msi" goto :verificar_msi
if /i "%MODO%"=="--verificar-msi" goto :verificar
if /i "%MODO%"=="--preparar-msi" goto :preparar
if /i "%MODO%"=="--preparar-python-msi" goto :preparar
if not "%MODO%"=="" if /i not "%MODO%"=="--preparar" goto :falha
goto :preparar

:verificar_msi
call :verificar_dependencias
if errorlevel 1 goto :preparar
goto :executar_msi

:preparar
echo.
echo ==== VicDownload - instalacao de dependencias ====
echo O script usa WinGet e PyPI. Nao altera as configuracoes do antivirus.
echo O Python e as ferramentas existentes serao reutilizados quando possivel.
echo.

call :python_venv
if not errorlevel 1 goto :pacotes
call :encontrar_python
if not errorlevel 1 goto :criar_venv
echo [1/4] Instalando Python 3.12...
call :instalar Python.Python.3.12
if errorlevel 1 goto :falha
call :atualizar_path
call :encontrar_python
if errorlevel 1 goto :reabrir

:criar_venv
echo Criando ambiente virtual local...
%PY_CMD% -m venv "%VENV_DIR%"
if errorlevel 1 goto :falha
call :python_venv
if errorlevel 1 goto :falha

:pacotes
echo [2/4] Instalando ou atualizando bibliotecas Python...
"%VENV_PY%" -m pip install --upgrade -r "%REQ_FILE%"
if errorlevel 1 goto :falha
if /i "%MODO%"=="--preparar-python-msi" goto :sucesso

echo [3/4] Verificando FFmpeg e FFprobe...
ffmpeg -version >nul 2>&1
if errorlevel 1 goto :instalar_ffmpeg
ffprobe -version >nul 2>&1
if not errorlevel 1 goto :deno

:instalar_ffmpeg
call :instalar Gyan.FFmpeg
if errorlevel 1 goto :falha
call :atualizar_path

:deno
echo [4/4] Verificando Deno...
deno --version >nul 2>&1
if not errorlevel 1 goto :concluir
call :instalar DenoLand.Deno
if errorlevel 1 goto :falha
call :atualizar_path

:concluir
call :verificar_dependencias
if errorlevel 1 goto :reabrir
echo.
echo Tudo pronto!
if /i "%MODO%"=="--preparar" goto :sucesso
if /i "%MODO%"=="--preparar-msi" goto :sucesso
if /i "%MODO%"=="--msi" goto :executar_msi
goto :executar

:verificar
call :verificar_dependencias
if errorlevel 1 goto :falha
echo Dependencias verificadas.
goto :sucesso

:abrir
call :verificar_dependencias
if errorlevel 1 (
    echo Execute instalar.bat primeiro.
    goto :falha
)

:executar
echo Abrindo VicDownload...
"%VENV_PY%" app.py
if errorlevel 1 goto :falha
goto :sucesso

:executar_msi
echo Abrindo VicDownload...
start "" /D "%~dp0" "%VENV_DIR%\Scripts\pythonw.exe" -B "%~dp0app.py"
if errorlevel 1 goto :falha
goto :sucesso

:python_venv
if not exist "%VENV_PY%" exit /b 1
"%VENV_PY%" -c "import sys, pip; sys.exit(0 if sys.version_info >= (3, 10) else 1)" >nul 2>&1
exit /b %errorlevel%

:encontrar_python
set "PY_CMD="
where py.exe >nul 2>&1
if errorlevel 1 goto :python_direto
call :testar_python py -3.12
if defined PY_CMD exit /b 0
call :testar_python py -3
if defined PY_CMD exit /b 0

:python_direto
if exist "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" call :testar_python "%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
if defined PY_CMD exit /b 0
for /f "delims=" %%P in ('where python.exe 2^>nul') do if not defined PY_CMD call :python_candidato "%%P"
if defined PY_CMD exit /b 0
exit /b 1

:python_candidato
rem Ignora o alias que abre a Microsoft Store, mas nao executaveis reais.
if /i "%~1"=="%LOCALAPPDATA%\Microsoft\WindowsApps\python.exe" exit /b 1
call :testar_python "%~1"
exit /b %errorlevel%

:testar_python
%* -c "import sys, venv, ensurepip; sys.exit(0 if sys.version_info >= (3, 10) else 1)" >nul 2>&1
if errorlevel 1 exit /b 1
set PY_CMD=%*
exit /b 0

:instalar
where winget.exe >nul 2>&1
if errorlevel 1 (
    echo WinGet nao encontrado. Instale o App Installer pela Microsoft Store.
    echo Alternativa: siga a instalacao manual no README.
    exit /b 1
)
winget install --id "%~1" --exact --source winget --accept-source-agreements
exit /b %errorlevel%

:atualizar_path
rem Le o PATH persistido apos o WinGet, sem modificar o registro.
for /f "delims=" %%P in ('powershell.exe -NoProfile -NonInteractive -Command "$p = $env:Path + ';' + [Environment]::ExpandEnvironmentVariables([Environment]::GetEnvironmentVariable('Path','Machine') + ';' + [Environment]::GetEnvironmentVariable('Path','User')); $seen = @{}; $out = foreach ($item in ($p -split ';')) { if ($item -and -not $seen.ContainsKey($item)) { $seen[$item] = 1; $item } }; $out -join ';'"') do set "PATH=%%P"
exit /b 0

:verificar_dependencias
call :python_venv
if errorlevel 1 exit /b 1
"%VENV_PY%" -c "from downloader import missing_dependencies; import yt_dlp; from PySide6.QtWidgets import QApplication; missing = missing_dependencies(); print('\n'.join(missing)); raise SystemExit(bool(missing))"
if errorlevel 1 exit /b 1
ffmpeg -version >nul 2>&1
if errorlevel 1 exit /b 1
ffprobe -version >nul 2>&1
if errorlevel 1 exit /b 1
deno --version >nul 2>&1
exit /b %errorlevel%

:arquivos
echo Extraia o ZIP completo e execute este arquivo na pasta do projeto.
goto :falha

:reabrir
echo Uma dependencia ainda nao foi encontrada.
echo Feche esta janela e execute instalar.bat novamente para atualizar o PATH.
echo Se continuar falhando, confira os passos manuais do README.
goto :falha

:falha
echo.
echo Nao foi possivel concluir. Confira a mensagem acima.
if /i not "%MODO%"=="--preparar" if /i not "%MODO%"=="--verificar" if /i not "%MODO%"=="--preparar-python-msi" if /i not "%MODO%"=="--preparar-msi" if /i not "%MODO%"=="--verificar-msi" pause
exit /b 1

:sucesso
exit /b 0
