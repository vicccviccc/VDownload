"""Teste local do pacote instalado, sem acessar o YouTube."""
import json
import subprocess
import sys
import tempfile
import traceback
from pathlib import Path
from downloader import bundled_tools, dependency_path, missing_dependencies, make_options


def self_test(report_path):
    report = {}
    try:
        from app import App
        from yt_dlp import YoutubeDL
        from yt_dlp.version import __version__
        import yt_dlp_ejs
        report['yt_dlp'] = __version__
        report['ejs'] = bool(yt_dlp_ejs.__file__)
        assert not missing_dependencies(), missing_dependencies()
        assert bundled_tools() is not None, 'Esperado um executável empacotado.'
        for tool, args in [('ffmpeg', ['-version']), ('ffprobe', ['-version']),
                           ('deno', ['eval', 'console.log("Deno OK")'])]:
            path = Path(dependency_path(tool)).resolve()
            assert path.parent == bundled_tools().resolve(), path
            result = subprocess.run([str(path), *args], capture_output=True, text=True,
                                    check=True, timeout=45,
                                    creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
            report[tool] = result.stdout.splitlines()[0]
        with tempfile.TemporaryDirectory() as temp:
            opts = make_options(temp, 'MP4', '1080p', None, None)
            assert opts['ffmpeg_location'] == str(bundled_tools())
            assert opts['js_runtimes']['deno']['path'] == dependency_path('deno')
            with YoutubeDL(opts) as downloader:
                assert downloader.get_info_extractor('Youtube')
            sample = str(Path(temp) / 'sample.mp4')
            subprocess.run([dependency_path('ffmpeg'), '-v', 'error', '-f', 'lavfi',
                            '-i', 'color=c=black:s=64x64:d=1', '-c:v', 'mpeg4', sample],
                           check=True, timeout=45,
                           creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
            subprocess.run([dependency_path('ffprobe'), '-v', 'error', sample],
                           check=True, timeout=45,
                           creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        app = App()
        app.update_idletasks()
        app.withdraw()
        report['tkinter'] = app.tk.call('info', 'patchlevel')
        app.destroy()
        report['ok'] = True
    except Exception:
        report['ok'] = False
        report['error'] = traceback.format_exc()
    Path(report_path).write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding='utf-8')
    return 0 if report['ok'] else 1
