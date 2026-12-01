# VicDownload 3.0.1

[![Licença MIT](https://img.shields.io/badge/licen%C3%A7a-MIT-b2acd0)](LICENSE)

## Instalador MSI experimental (Windows x64)

O pacote de teste é gerado pelo workflow [Instalador MSI](https://github.com/vicccviccc/VDownload/actions/workflows/msi.yml). O MSI é instalado por usuário, usa o runtime Python local e abre sem console pelos atalhos. FFmpeg e Deno são reutilizados ou oferecidos pelo WinGet no primeiro início. O pacote de teste não substitui a versão BAT. A instalação foi relatada como bem-sucedida pelo mantenedor em seu notebook; ainda são necessárias validação em outros computadores e revisão das licenças antes de distribuição pública.

> [!WARNING]
> **Aviso de segurança:** o instalador MSI ainda não possui assinatura digital própria. O Windows SmartScreen pode exibir avisos de reputação ou de editor desconhecido; uma detecção do Microsoft Defender é uma situação diferente e deve ser investigada. A ausência de assinatura não prova que uma detecção seja um falso positivo. Baixe somente o artefato oficial deste repositório, confira o SHA-256 do MSI com o arquivo `SHA256SUMS.txt` incluído no ZIP e faça uma verificação com o antivírus atualizado. Mantenha as proteções ativadas. Se houver bloqueio ou detecção, não execute o arquivo: informe o nome da detecção e a versão do pacote em uma issue para análise. A versão BAT continua disponível como alternativa.

As atualizações do MSI devem utilizar um pacote mais recente; a atualização do yt-dlp pelo pip permanece disponível na versão BAT. Consulte [a documentação de distribuição](installer/DISTRIBUTION.md).

## Instalação automática no Windows (BAT)

1. Clique em **Code → Download ZIP** e extraia todos os arquivos em uma pasta fixa (não execute de dentro do ZIP).
2. Clique duas vezes em `instalar.bat`. O script verifica Python 3.10+, instala Python 3.12, FFmpeg/FFprobe e Deno pelo WinGet se estiverem ausentes e instala o PySide6, yt-dlp e suas bibliotecas pelo pip em `.venv`.
3. Confirme eventuais solicitações dos instaladores oficiais. Ao concluir, o VicDownload abre automaticamente.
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

## Novidades da versão 3.0.1

- Área de trabalho central com largura máxima e rolagem vertical em janelas compactas. As quatro abas se adaptam à largura lógica do Qt, inclusive em monitores grandes e com escala de exibição.
- Prévia de tamanho estável, título completo ao passar o mouse, cartões de altura natural e colunas que se reorganizam em janelas estreitas.
- Transições de aba, interruptores, realce de botões e barra de progresso com animações leves. A opção **Reduzir animações** em Configurações desativa as transições.

## Novidades da versão 3.0

- Interface PySide6 com quatro telas, paleta violeta, ícones originais do Figma e a marca VicDownload.
- Prévia de título, canal, duração e miniatura, consultada em segundo plano ao informar o link.
- Histórico pesquisável por título ou canal, filtro de áudio/vídeo, paginação, estatísticas baseadas nos registros locais e reutilização de links. Registros anteriores não têm tamanho e miniatura, por isso esses dados podem ficar indisponíveis.
- Painel de dependências com versões reais de Python, FFmpeg, FFprobe, Deno e yt-dlp. A atualização opcional do yt-dlp usa o pip do ambiente atual e exige confirmação e reinício. Para atualizar ferramentas do sistema, use o WinGet ou o gerenciador de pacotes; Python não é substituído enquanto está em execução.
- Preferências de notificação e abertura de pasta ao concluir. A notificação depende do suporte à bandeja do sistema.
- Estados distintos de análise, espera, download de vídeo/áudio, processamento, conclusão, cancelamento e erro. O progresso é da etapa atual, não uma estimativa fictícia do processo completo.

## Funcionalidades preservadas da versão 2.1

- Preferências de formato, resolução, FPS e pasta são salvas localmente.
- Histórico dos últimos 100 downloads concluídos, com opção de reutilizar links ou apagar o histórico.
- Cancelamento cooperativo durante o download. Uma operação de rede ou conversão já em andamento pode precisar terminar antes de responder ao cancelamento. Arquivos parciais podem permanecer para retomada.
- Download automático opcional de novos links copiados do YouTube. A opção começa desligada em cada sessão e exige confirmação. O aplicativo ignora o link que já estava copiado ao ativar a função e não enfileira links copiados durante outro download.

Os dados são gravados apenas no computador: em `%LOCALAPPDATA%/VDownload` no Windows ou `~/.local/share/VDownload` no Linux (respeitando `XDG_DATA_HOME`). O diretório antigo é mantido intencionalmente para preservar histórico e preferências do VDownload. A área de transferência só é monitorada quando a opção está ativa; textos que não sejam links válidos não são guardados nem enviados. Use somente conteúdo autorizado.

## Linux

Use Python 3.10+, FFmpeg, FFprobe e Deno no PATH. No Ubuntu/Debian, instale também as bibliotecas gráficas necessárias ao Qt (por exemplo, `libegl1`, `libgl1`, `libxkbcommon-x11-0` e `libxcb-cursor0`). O projeto instala apenas PySide6-Essentials, suficiente para a interface, sem os módulos WebEngine ou PDF.

## Testes

```powershell
python -m unittest discover -s tests -v
```

Os testes de geometria verificam as quatro abas em tamanhos lógicos equivalentes a HD, Full HD, QHD e 4K com escalas Qt simuladas de 100%, 125%, 150% e 200%, conforme o tamanho mínimo da janela. Os testes unitários e de interface automatizados usam dados simulados e não baixam vídeos reais. A validação em um computador físico com downloads autorizados continua recomendada.

## Estrutura do projeto

- `instalar.bat` e `abrir.bat`: preparação e inicialização no Windows.
- `app.py`: interface gráfica e controle dos eventos.
- `downloader.py`: validação, formatos e integração com yt-dlp.
- `storage.py`: preferências e histórico em JSON.
- `dependencies.py`: consulta de versões e atualização assistida do yt-dlp.
- `assets/`: vetores originais exportados do Figma.
- `clipboard_watch.py`: identificação de novos links copiados.
- `tests/`: testes unitários que não dependem do YouTube.

## Licença e uso responsável

O código próprio do VicDownload é disponibilizado sob a [licença MIT](LICENSE). Consulte os [avisos de terceiros](THIRD_PARTY_NOTICES.md) para informações sobre as dependências, que mantêm suas respectivas licenças.

Utilize o aplicativo apenas para conteúdo cujo download seja autorizado pelo titular dos direitos ou permitido pela legislação aplicável, respeitando os termos da plataforma. O VicDownload é um projeto independente, sem afiliação com o YouTube ou o Google.
