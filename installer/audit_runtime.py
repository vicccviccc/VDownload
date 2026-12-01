"""Inventário do MSI: artefatos de origem, licenças e fontes por versão.

Links de fontes são verificados por acesso HTTP, não constituem prova de
correspondência bit a bit com os binários do fornecedor.
"""
import hashlib
import json
import re
import shutil
import sys
from importlib.metadata import distributions
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]


def canonical(name):
    return re.sub(r'[-_.]+', '-', name).lower()


def fetch_json(url):
    with urlopen(Request(url, headers={'User-Agent': 'VicDownload-license-audit/1'}), timeout=30) as response:
        return json.load(response)


def reachable(url):
    # Lê só o começo do arquivo. Não baixa centenas de MB de Qt a cada build.
    try:
        req = Request(url, headers={'Range': 'bytes=0-511', 'User-Agent': 'VicDownload-license-audit/1'})
        with urlopen(req, timeout=30) as response:
            head = response.read(512)
            if not head or b'<html' in head.lower() or b'<!doctype html' in head.lower():
                return False
            return response.status in (200, 206)
    except (OSError, ValueError) as exc:
        print('Fonte não confirmada:', url, str(exc)[:300], flush=True)
        return False


def sha256(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024*1024), b''):
            h.update(chunk)
    return h.hexdigest()


def make_inventory(stage, target, wheelhouse):
    out = stage / 'THIRD_PARTY'
    out.mkdir()
    wheels = {canonical(p.name.split('-')[0]): p for p in wheelhouse.glob('*.whl')}
    entries = []
    issues = []
    pyver = '.'.join(map(str, sys.version_info[:3]))
    sources = [{'component': 'CPython', 'version': pyver,
                'url': f'https://www.python.org/ftp/python/{pyver}/Python-{pyver}.tar.xz'}]
    shutil.copy2(stage / 'runtime' / 'LICENSE.txt', out / 'CPython-LICENSE.txt')
    # Os textos normativos completos acompanham os binários, não apenas links.
    for name in ('GPL-3.0', 'LGPL-3.0'):
        url = f'https://www.gnu.org/licenses/{name.lower().replace("-3.0", "-3.0")}.txt'
        try:
            with urlopen(Request(url, headers={'User-Agent': 'VicDownload-license-audit/1'}), timeout=30) as response:
                data = response.read(100_000)
            if b'GNU' not in data[:2000] or len(data) < 7000 or b'<html' in data[:500].lower():
                raise ValueError('texto de licença inesperado')
            (out / (name + '.txt')).write_bytes(data)
        except (OSError, ValueError) as exc:
            issues.append(f'Texto integral {name}: {exc}')
    for dist in sorted(distributions(path=[str(target)]), key=lambda d: canonical(d.metadata['Name'])):
        name, ver = dist.metadata['Name'], dist.version
        key = canonical(name)
        if key == 'mutagen':
            raise RuntimeError('Mutagen não pode integrar este perfil MSI')
        wheel = wheels.get(key)
        if not wheel:
            raise RuntimeError(f'Wheel não identificado: {name}')
        folder = out / key
        folder.mkdir()
        # Preserva também METADATA, que contém os identificadores e avisos declarados.
        md = dist.read_text('METADATA')
        if md:
            (folder / 'METADATA.txt').write_text(md, encoding='utf-8')
        copied = []
        for file in dist.files or ():
            parts = file.parts
            base = file.name.lower()
            if not (any(p.lower() in ('licenses','license','licences') for p in parts)
                    or re.match(r'^(licen[cs]e|copying|notice|copyright|unlicense)([._-]|$)', base)):
                continue
            src = Path(dist.locate_file(file)).resolve()
            if not src.is_file() or not src.is_relative_to(target.resolve()):
                continue
            dst = folder / Path(*parts)
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
            copied.append(dst.relative_to(out).as_posix())
        if not copied:
            issues.append(f'{name} {ver}: nenhum arquivo de licença identificado no wheel; revisar fontes.')
        license_expression = dist.metadata.get('License-Expression') or dist.metadata.get('License') or ''
        entry = {'name':name,'version':ver,'license_metadata':license_expression,
                 'wheel':wheel.name,'wheel_sha256':sha256(wheel),'license_files':copied}
        if key in ('pyside6-essentials','shiboken6'):
            sources.append({'component':name,'version':ver,
                            'url':f'https://download.qt.io/official_releases/QtForPython/pyside6/PySide6-{ver}-src/pyside-setup-everywhere-src-{ver}.tar.xz'})
            if key == 'pyside6-essentials':
                major_minor = '.'.join(ver.split('.')[:2])
                sources.append({'component':'Qt (bibliotecas e módulos)','version':ver,
                                'url':f'https://download.qt.io/official_releases/qt/{major_minor}/{ver}/single/qt-everywhere-src-{ver}.tar.xz'})
        else:
            try:
                info = fetch_json(f'https://pypi.org/pypi/{key}/{ver}/json')
                src = next((x for x in info['urls'] if x['packagetype'] == 'sdist'), None)
                if src:
                    sources.append({'component':name,'version':ver,'url':src['url'],
                                    'sha256':src['digests']['sha256']})
                else:
                    issues.append(f'{name} {ver}: sdist não encontrado; identificar fonte oficial.')
                published = next((x for x in info['urls'] if x['filename'] == wheel.name), None)
                if not published or published['digests']['sha256'] != entry['wheel_sha256']:
                    issues.append(f'{name} {ver}: hash do wheel não confirmado pelo PyPI.')
            except (OSError, ValueError, KeyError) as exc:
                issues.append(f'{name} {ver}: consulta PyPI não confirmada ({exc})')
        entries.append(entry)
    status_cache = {}
    for src in sources:
        url = src['url']
        if url not in status_cache:
            status_cache[url] = reachable(url)
        src['accessible_at_build'] = status_cache[url]
        if not src['accessible_at_build']:
            issues.append('Fonte não confirmada: ' + src['component'] + ' ' + src['version'])
    inventory = {'python':sys.version,'packages':entries,'source_archives':sources,
                 'automated_review_issues':issues,
                 'manual_review_required':[
                     'Confirmar correspondência completa dos arquivos-fonte, scripts de compilação e componentes de terceiros dos wheels Qt/PySide6/Shiboken.',
                     'Revisar licenças dos módulos e ferramentas Qt incluídos, dependências nativas do CPython e DLLs do runtime Microsoft.',
                     'Manter as fontes acessíveis enquanto o pacote for distribuído; verificar o conteúdo do MSI final.'
                 ]}
    (stage / 'runtime-inventory.json').write_text(json.dumps(inventory,ensure_ascii=False,indent=2),encoding='utf-8')
    lines = ['# Fontes e licenças do MSI', '',
             'Inventário gerado na compilação. Os arquivos de licença e metadados estão em THIRD_PARTY/.',
             'Os links abaixo são para os arquivos de origem por versão; acessibilidade HTTP não garante correspondência integral com a compilação do fornecedor.',
             '', '## Arquivos-fonte', '']
    for src in sources:
        lines.append(f"- {src['component']} {src['version']}: {src['url']} — acesso {'confirmado' if src['accessible_at_build'] else 'não confirmado'}")
    lines += ['', '## Pendências automáticas', ''] + (['- '+i for i in issues] or ['- Nenhuma pendência automática identificada.'])
    lines += ['', '## Verificação manual ainda necessária', ''] + ['- '+i for i in inventory['manual_review_required']]
    (stage / 'SOURCE-ACCESS.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    print('LICENSE_AUDIT: '+json.dumps({'packages':len(entries),'sources':len(sources),'issues':issues},ensure_ascii=True), flush=True)
    if issues:
        print('Pacote de teste: não publicar como distribuição revisada.', flush=True)
