"""Consulta e atualização assistida, sem privilégios elevados."""
import sys
import platform
import shutil
import subprocess
from importlib.metadata import version, PackageNotFoundError


def installed_version(package):
    try:
        return version(package)
    except PackageNotFoundError:
        return None


def tool_version(name):
    executable = shutil.which(name.lower())
    if not executable:
        return None
    try:
        result = subprocess.run([executable, '--version' if name == 'Deno' else '-version'],
                                capture_output=True, text=True, timeout=8, check=True,
                                creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        line = result.stdout.splitlines()[0]
        parts = line.split()
        return parts[1 if name == 'Deno' else 2][:50]
    except (OSError, subprocess.SubprocessError, IndexError):
        return None


def versions():
    return {'Python': platform.python_version(),
            'FFmpeg': tool_version('FFmpeg'), 'FFprobe': tool_version('FFprobe'),
            'Deno': tool_version('Deno'), 'yt-dlp': installed_version('yt-dlp')}


def update_ytdlp():
    # Atualiza somente a biblioteca dentro do ambiente Python em uso.
    result = subprocess.run([sys.executable, '-m', 'pip', 'install', '--upgrade', 'yt-dlp[default]'],
                            capture_output=True, text=True, timeout=180,
                            creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    if result.returncode:
        raise RuntimeError((result.stderr or result.stdout or 'Falha no pip.')[-1800:])
    return versions()
