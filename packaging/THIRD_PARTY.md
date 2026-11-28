# Componentes de terceiros — pacote experimental

As ferramentas são programas separados, executados como subprocessos.

- FFmpeg e FFprobe: build Gyan 9.1, GPLv3. Binário original: https://github.com/GyanD/codexffmpeg/releases/tag/9.1 ; fonte indicada pelo distribuidor: https://github.com/FFmpeg/FFmpeg/commit/74e4393595 ; bibliotecas e configuração: https://www.gyan.dev/ffmpeg/builds/#libraries . A configuração do binário e a licença original acompanham o pacote.
- Deno 2.9.8: https://github.com/denoland/deno/tree/v2.9.8 ; licença MIT, incluída.
- Python e Tkinter: https://www.python.org/ e https://www.tcl-lang.org/ .
- yt-dlp e EJS: https://github.com/yt-dlp/yt-dlp e https://github.com/yt-dlp/ejs .
- PyInstaller: https://github.com/pyinstaller/pyinstaller (exceção para distribuição dos executáveis gerados).
- Inno Setup: https://jrsoftware.org/isinfo.php .

As versões de pacotes Python são registradas no build; as licenças disponíveis nas metainformações dos pacotes são preservadas. Este pacote é para validação de instalação, não uma release estável. Antes de redistribuição pública, revisar a entrega de código-fonte correspondente completo (inclusive bibliotecas GPL e scripts de build) e avisos de terceiros.
