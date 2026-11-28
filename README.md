# VDownload 2.1

[![Licença MIT](https://img.shields.io/badge/licen%C3%A7a-MIT-b2acd0)](LICENSE)

Aplicativo desktop em Python para baixar vídeos ou áudio do YouTube quando autorizado. Interface feita com Tkinter e baseada no [design do Figma](https://www.figma.com/design/IUDsW72Rh4VusCWsoogI4N?node-id=1-2).

## Instalação automática no Windows (BAT)

1. Clique em **Code → Download ZIP** e extraia todos os arquivos em uma pasta fixa (não execute de dentro do ZIP).
2. Clique duas vezes em `instalar.bat`. O script verifica Python 3.10+, instala Python 3.12, FFmpeg/FFprobe e Deno pelo WinGet se estiverem ausentes e instala o yt-dlp e suas bibliotecas pelo pip em `.venv`.
3. Confirme eventuais solicitações dos instaladores oficiais. Ao concluir, o VDownload abre automaticamente.
4. Nas próximas vezes, clique em `abrir.bat`. Para atualizar o yt-dlp, execute `instalar.bat` novamente.

Os arquivos BAT são texto aberto, não executáveis empacotados. Não desativam o Defender nem alteram sua política de segurança. O script não exige administrador por padrão, mas instaladores de dependências podem solicitar elevação. Se WinGet não estiver disponível, instale o [App Installer](https://apps.microsoft.com/detail/9nblggh4nns1) ou siga os passos manuais abaixo. Caso uma ferramenta não seja localizada após a instalação, feche o terminal e execute o BAT novamente. Não mova a pasta do projeto depois de criar `.venv`; se precisar movê-la, recrie o ambiente virtual.

Comandos opcionais: `instalar.bat --preparar` instala sem abrir o programa; `instalar.bat --verificar` apenas verifica as dependências, sem instalar nada.

## Executar manualmente no Windows

Requer Python 3.10+, FFmpeg e Deno. Se já instalou as duas ferramentas na versão anterior, não precisa instalar novamente.

```powershell
winget install --id Gyan.FFmpeg -e --source winget
winget install --id DenoLand.Deno -e --source winget
```

Reabra o terminal e confira se as dependências estão disponíveis:

```powershell
python --version
ffmpeg -version
ffprobe -version
deno --version
```

Se algum comando não for reconhecido, verifique a instalação e o PATH do Windows.

Caso ainda não tenha o projeto, faça o download pelo botão **Code → Download ZIP** e extraia os arquivos, ou clone com Git:

```powershell
git clone https://github.com/vicccviccc/VDownload.git
cd VDownload
```

Execute os seguintes comandos na pasta do projeto:

```powershell
python -m pip install -U -r requirements.txt
python app.py
```

## Opções

- MP4: até 2160p, dependendo dos formatos disponíveis. A resolução é um limite máximo.
- FPS: automático, 30 (inclui 29,97) ou 60 (inclui 59,94). As opções explícitas não interpolam quadros nem retornam automaticamente outra taxa; se não houver formato compatível, escolha outra resolução ou Automático.
- MP3: 128, 192 ou 320 kbps. O seletor de FPS fica desativado.
- Pasta de destino, progresso por etapa, velocidade e tempo restante.

Se ocorrer HTTP 403, atualize a biblioteca com `python -m pip install -U "yt-dlp[default]"`. Use apenas conteúdo cujo download seja autorizado.

## Novidades da versão 2.1

- Preferências de formato, resolução, FPS e pasta são salvas localmente.
- Histórico dos últimos 100 downloads concluídos, com opção de reutilizar links ou apagar o histórico.
- Cancelamento cooperativo durante o download. Uma operação de rede ou conversão já em andamento pode precisar terminar antes de responder ao cancelamento. Arquivos parciais podem permanecer para retomada.
- Download automático opcional de novos links copiados do YouTube. A opção começa desligada em cada sessão e exige confirmação. O aplicativo ignora o link que já estava copiado ao ativar a função e não enfileira links copiados durante outro download.

Os dados são gravados apenas no computador: em `%LOCALAPPDATA%/VDownload` no Windows ou `~/.local/share/VDownload` no Linux (respeitando `XDG_DATA_HOME`). A área de transferência só é monitorada quando a opção está ativa; textos que não sejam links válidos não são guardados nem enviados. Use somente conteúdo autorizado.

## Testes

```powershell
python -m unittest discover -s tests -v
```

Os testes unitários não baixam vídeos reais. A interface e os downloads da versão 2.1 ainda precisam de validação manual no Windows e Linux.

## Estrutura do projeto

- `instalar.bat` e `abrir.bat`: preparação e inicialização no Windows.
- `app.py`: interface gráfica e controle dos eventos.
- `downloader.py`: validação, formatos e integração com yt-dlp.
- `storage.py`: preferências e histórico em JSON.
- `clipboard_watch.py`: identificação de novos links copiados.
- `tests/`: testes unitários que não dependem do YouTube.

## Licença e uso responsável

O código próprio do VDownload é disponibilizado sob a [licença MIT](LICENSE). Consulte os [avisos de terceiros](THIRD_PARTY_NOTICES.md) para informações sobre as dependências, que mantêm suas respectivas licenças.

Utilize o aplicativo apenas para conteúdo cujo download seja autorizado pelo titular dos direitos ou permitido pela legislação aplicável, respeitando os termos da plataforma. O VDownload é um projeto independente, sem afiliação com o YouTube ou o Google.
