"""Gera XML WiX com componentes MSI rastreáveis, sem ações customizadas."""
from pathlib import Path
import hashlib
import uuid
import xml.etree.ElementTree as ET
import argparse

ROOT = Path(__file__).resolve().parents[1]
NS = 'http://wixtoolset.org/schemas/v4/wxs'
UI = 'http://wixtoolset.org/schemas/v4/wxs/ui'
ET.register_namespace('', NS)
ET.register_namespace('ui', UI)
UPGRADE = '0b1f62ac-9b37-46d0-b674-27a52f05cd76'


def el(parent, name, **attrs):
    return ET.SubElement(parent, '{'+NS+'}'+name, attrs)


def token(prefix, value):
    return prefix + hashlib.sha256(value.casefold().encode()).hexdigest()[:28]


def guid(value):
    return str(uuid.uuid5(uuid.UUID(UPGRADE), value.casefold()))


def generate(stage, output, version):
    root = ET.Element('{'+NS+'}Wix')
    package = el(root, 'Package', Name='VicDownload', Manufacturer='VicDownload',
                 Version=version, UpgradeCode=UPGRADE, Scope='perUser', Language='1033')
    el(package, 'MajorUpgrade', DowngradeErrorMessage='A newer version of VicDownload is already installed.',
       Schedule='afterInstallInitialize')
    el(package, 'MediaTemplate', EmbedCab='yes')
    el(package, 'Icon', Id='AppIcon', SourceFile=str(stage / 'VicDownload.ico'))
    el(package, 'Property', Id='ARPPRODUCTICON', Value='AppIcon')
    el(package, 'Property', Id='ARPNOMODIFY', Value='1')
    el(package, 'Property', Id='ARPURLINFOABOUT', Value='https://github.com/vicccviccc/VDownload')
    feature = el(package, 'Feature', Id='Complete', Title='VicDownload', Level='1')
    local = el(package, 'StandardDirectory', Id='LocalAppDataFolder')
    programs = el(local, 'Directory', Id='UserPrograms', Name='Programs')
    install = el(programs, 'Directory', Id='INSTALLFOLDER', Name='VicDownload')
    dirs = {Path('.'): install}
    for path in sorted(stage.rglob('*')):
        if not path.is_dir():
            continue
        relative = path.relative_to(stage)
        dirs[relative] = el(dirs[relative.parent], 'Directory',
                            Id=token('D', relative.as_posix()), Name=relative.name)
    # Uma unidade de instalação por pasta: atualizações maiores removem a versão antiga.
    # KeyPath HKCU para componentes sob o perfil do usuário (ICE38).
    for relative, directory in dirs.items():
        cid = token('C', relative.as_posix())
        comp = el(directory, 'Component', Id=cid, Guid=guid(relative.as_posix()))
        el(comp, 'RegistryValue', Root='HKCU', Key=r'Software\VicDownload\Installer\Components',
           Name=cid, Value='1', Type='integer', KeyPath='yes')
        el(comp, 'RemoveFolder', Id=token('R', relative.as_posix()), On='uninstall')
        el(feature, 'ComponentRef', Id=cid)
        for path in sorted((stage / relative).iterdir()):
            if path.is_file():
                rel = path.relative_to(stage).as_posix()
                el(comp, 'File', Id=token('F', rel), Source=str(path), Name=path.name)
    menu = el(package, 'StandardDirectory', Id='ProgramMenuFolder')
    comp = el(menu, 'Component', Id='StartMenuShortcut', Guid=guid('shortcut-start'))
    el(comp, 'Shortcut', Id='AppStart', Name='VicDownload', Description='VicDownload',
       Target='[#'+token('F','runtime/pythonw.exe')+']', Arguments='-B "[INSTALLFOLDER]launch.pyw"',
       WorkingDirectory='INSTALLFOLDER', Icon='AppIcon')
    el(comp, 'RegistryValue', Root='HKCU', Key=r'Software\VicDownload\Installer',
       Name='StartMenu', Value='1', Type='integer', KeyPath='yes')
    el(feature, 'ComponentRef', Id='StartMenuShortcut')
    desktop = el(package, 'StandardDirectory', Id='DesktopFolder')
    comp = el(desktop, 'Component', Id='DesktopShortcut', Guid=guid('shortcut-desktop'))
    el(comp, 'Shortcut', Id='AppDesktop', Name='VicDownload', Description='VicDownload',
       Target='[#'+token('F','runtime/pythonw.exe')+']', Arguments='-B "[INSTALLFOLDER]launch.pyw"',
       WorkingDirectory='INSTALLFOLDER', Icon='AppIcon')
    el(comp, 'RegistryValue', Root='HKCU', Key=r'Software\VicDownload\Installer',
       Name='Desktop', Value='1', Type='integer', KeyPath='yes')
    el(feature, 'ComponentRef', Id='DesktopShortcut')
    ET.SubElement(package, '{'+UI+'}WixUI', {'Id':'WixUI_Minimal'})
    el(package, 'WixVariable', Id='WixUILicenseRtf', Value=str(output.parent / 'license.rtf'))
    ET.indent(root, space='  ')
    ET.ElementTree(root).write(output, encoding='utf-8', xml_declaration=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--version', required=True)
    args = parser.parse_args()
    build = ROOT / 'build-msi'
    license_text = (ROOT / 'LICENSE').read_text(encoding='utf-8')
    escaped = license_text.replace('\\','\\\\').replace('{','\\{').replace('}','\\}').replace('\n','\\par\n')
    (build / 'license.rtf').write_text(r'{\rtf1\ansi\deff0{\fonttbl{\f0 Segoe UI;}}\fs20 ' + escaped + '}', encoding='ascii', errors='replace')
    generate(build / 'payload', build / 'package.wxs', args.version)
