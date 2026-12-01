# Distribuição MSI (experimental, Windows x64)

O instalador usa WiX 4.0.6 e Windows Installer. O aplicativo permanece em Python, com runtime local e bibliotecas instaladas por pip durante o build. Não usa PyInstaller, não cria serviços, não configura execução automática, não modifica o PATH persistente nem desabilita proteções. O MSI é instalado por usuário e não assinado.

FFmpeg/FFprobe e Deno são externos: o primeiro início oferece instalação via WinGet somente se estiverem ausentes e com consentimento. A desinstalação remove os arquivos rastreados pelo MSI e atalhos; mantém histórico, preferências, downloads e ferramentas compartilhadas. O runtime do MSI é atualizado pelo próximo MSI, não por pip dentro da instalação. A versão BAT mantém a atualização existente.

## Licenças e inventário

O código próprio do VicDownload permanece MIT. Os componentes de terceiros conservam suas licenças. O perfil MSI fixa todas as versões em requirements-msi.txt e exclui Mutagen (GPL-2.0-or-later), pois o aplicativo não incorpora miniaturas aos arquivos de mídia. A prévia visual do vídeo continua disponível. FFmpeg e Deno continuam externos.

O diretório THIRD_PARTY contém os avisos originais extraídos dos wheels instalados, seus metadados e o aviso do Python. O arquivo runtime-inventory.json registra versões, hashes dos wheels, fontes e pendências; SOURCE-ACCESS.md reúne as URLs por versão e os resultados das verificações de acesso durante a compilação. Os textos GPLv3/LGPLv3 são obtidos do GNU e incluídos quando verificados. A revisão considera também as obrigações próprias de bibliotecas como certifi (MPL) e componentes nativos do Qt e CPython, não apenas a licença MIT do projeto.

Qt/PySide6 e Shiboken são bibliotecas separadas e substituíveis. Não há restrição contratual adicional à engenharia reversa para depurar alterações nas bibliotecas LGPL. Para usar uma compilação modificada compatível, feche o aplicativo e substitua os módulos/bibliotecas correspondentes no runtime local instalado, preservando a ABI e os plugins compatíveis; o código Python e os scripts de montagem estão no repositório. O Windows Installer pode restaurar arquivos em uma reparação.

**Distribuição pública:** a GPLv3 seção 6(d) permite indicar fontes em outro servidor com acesso equivalente, mas o distribuidor continua responsável por assegurar a disponibilidade do código-fonte correspondente completo. Os links oficiais não provam por si só que todos os binários e seus scripts de build correspondem exatamente aos arquivos de origem. Antes de publicar, verificar o inventário, licenças, fontes, componentes nativos e documentação de compilação da versão exata, e disponibilizar as instruções junto ao download. Se não for possível confirmar, não distribuir o MSI que inclui esses binários. A versão por código-fonte/BAT continua uma alternativa sem redistribuir os wheels pelo repositório.

Referências: https://www.qt.io/development/open-source-lgpl-obligations ; https://www.gnu.org/licenses/lgpl-3.0.html ; https://www.gnu.org/licenses/gpl-3.0.html ; https://github.com/yt-dlp/yt-dlp/tree/2026.11.23 .
