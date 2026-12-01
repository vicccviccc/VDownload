# Distribuição MSI (Windows x64, experimental)

O MSI contém apenas o código, scripts, launcher gráfico próprio compilado para .NET Framework do Windows, recursos gráficos e documentação do VicDownload, sob MIT. Não inclui o runtime .NET. Não empacota Python, Qt/PySide6/Shiboken, wheels, DLLs do Visual C++, FFmpeg ou Deno. WiX e Qt são ferramentas usadas no build; não são distribuídos como runtimes do aplicativo. A instalação é por usuário, com atalhos na área de trabalho e menu Iniciar.

Na primeira abertura, o atalho executa VicDownload.exe, que usa o script de preparação em segundo plano sem terminal visível e exibe uma janela de progresso se necessário. O launcher e a janela Qt compartilham o AppUserModelID VicDownload.Desktop. O script verifica ferramentas existentes e, quando necessário, usa WinGet para instalar Python, FFmpeg e Deno, e pip/PyPI para preparar um ambiente virtual exclusivo em %LOCALAPPDATA%/VDownload/msi-venv com as versões indicadas em requirements-msi.txt. O usuário não precisa instalar Python manualmente quando WinGet estiver disponível. É necessária internet na preparação inicial, e podem aparecer solicitações dos instaladores oficiais. Depois de preparado, o aplicativo abre sem reinstalar dependências quando as verificações passam. Caso falte WinGet, instale o App Installer pela Microsoft Store ou siga o README. Se a versão do runtime Visual C++ exigida pelo Qt não estiver presente, use o instalador oficial da Microsoft: https://learn.microsoft.com/cpp/windows/latest-supported-vc-redist . O VicDownload não redistribui esse runtime.

A desinstalação remove os arquivos e atalhos do MSI, preserva histórico, preferências, downloads, ferramentas compartilhadas e o ambiente virtual externo. Para excluir apenas esse ambiente, após desinstalar, remova a pasta msi-venv (não a pasta VDownload inteira). O perfil BAT continua separado.

## Licenças

A licença MIT refere-se exclusivamente ao conteúdo próprio. As dependências são obtidas dos distribuidores originais e conservam as licenças e avisos que acompanham suas distribuições. Consulte THIRD_PARTY_NOTICES.md. O MSI não redistribui os binários nem bundles JavaScript dessas dependências, inclusive meriyah e astring do yt-dlp-ejs. O arquivo package-inventory.json identifica os arquivos instalados e seus hashes; SHA256SUMS.txt verifica o MSI baixado.

O MSI é experimental e não assinado. Mantenha as proteções de segurança ativas; não execute se houver detecção de malware.
