# Avisos de terceiros / Third-party notices

A licença MIT deste repositório se aplica ao código e à documentação próprios do VicDownload, não aos componentes de terceiros.

## Dependências da versão atual

| Componente | Licença | Fonte oficial |
| --- | --- | --- |
| Python (CPython) | Python Software Foundation License, com avisos adicionais | [Licenças do Python](https://docs.python.org/3/license.html) |
| PySide6 (Qt for Python), Qt Core/Gui/Widgets/SVG | LGPLv3/GPLv3 ou licença comercial, conforme a distribuição | [Licenciamento do Qt for Python](https://doc.qt.io/qtforpython-6/licenses.html) |
| yt-dlp (pacote PyPI) | Unlicense | [Licença](https://github.com/yt-dlp/yt-dlp/blob/master/LICENSE) |
| yt-dlp-ejs (quando instalado pelo extra default) | Unlicense, MIT e ISC | [Projeto e licenças](https://github.com/yt-dlp/ejs) |
| FFmpeg e FFprobe (builds Gyan instalados pelo WinGet) | GPLv3, conforme o distribuidor | [Builds e informações](https://www.gyan.dev/ffmpeg/builds/) · [Código-fonte](https://github.com/FFmpeg/FFmpeg) · [Licenciamento](https://ffmpeg.org/legal.html) |
| Deno | MIT, com avisos de terceiros | [Licença](https://github.com/denoland/deno/blob/main/LICENSE.md) |

O WinGet é uma ferramenta externa do Windows e não acompanha o código-fonte do VicDownload. O script BAT usa o WinGet e o pip para obter dependências de seus respectivos canais de distribuição. O repositório principal não inclui os binários dessas ferramentas.

O extra `yt-dlp[default]` pode instalar outras bibliotecas Python. Como as versões não estão fixadas, a lista efetiva e suas licenças podem variar. Consulte as informações de licença das versões instaladas e seus arquivos de licença; use `.venv\Scripts\python.exe -m pip list` no Windows para identificar os pacotes presentes.

Se futuramente houver distribuição de executáveis empacotados, será necessário revisar as licenças e os avisos de todos os componentes efetivamente incluídos, inclusive as obrigações relativas ao código-fonte correspondente das dependências copyleft. A licença MIT do VicDownload não substitui essas obrigações.

PySide6 é obtido pelo pip como biblioteca externa e não é incorporado ao código MIT. Em futuras distribuições, preserve os avisos e cumpra as condições de licenciamento do Qt e demais dependências; a distribuição atual por código-fonte e BAT não empacota os binários.

Todos os nomes e marcas de terceiros pertencem aos respectivos titulares. O VicDownload não é afiliado ao YouTube, Google ou aos projetos de dependências.
